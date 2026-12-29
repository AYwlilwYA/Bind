"""Independent checked schema4 AMD64 emitter with exact nontrapping fuel spans.
No transformed IR, arithmetic/branch/call semantics or new language primitive.
"""
from pathlib import Path
import argparse,sys
H=Path(__file__).resolve().parents[1];R=H.parent
sys.path.insert(0,str(R/'bind-native-mixed-next/src'))
import direct_mixed as old
from direct_mixed import MixedFrame,Code,elf64,align,u32,rawsha,canon,sym,need,STATUSES,MAX_PORTS,Reject,decode_checked_ir,numeric

# Strictly no-trap only, after the unchanged verifier has independently
# proved initialized local/stack shape and operand types. Checked arithmetic,
# division, casts, variable shifts, calls, control and end always keep their
# original individual tick. No source/effect/permission optimization.
def safe(ins):
    op=ins['op']
    return (op in ('const','const_int','load','bind','unbind','pop','dup','int_compare','bit_binary','bit_unary')
            or op=='prim' and ins['primitive'] in ('and','or','not','eq','ne','lt','le','gt','ge'))

def fuel_groups(code,states):
    live=set(states)
    # Only a genuine checked backedge makes this a loop optimization.
    branches=[i for i in code if i['pc']in live and i['op']in ('jump','jump_false')]
    if not any(i['a']<=i['pc'] for i in branches):return {}
    entries={0}|{i['a']for i in branches}
    groups={};span=[]
    def flush():
        if len(span)>=2:groups[span[0]]=len(span)
        span.clear()
    for ins in code:
        pc=ins['pc']
        if pc not in live or not safe(ins):flush();continue
        if span and(pc!=span[-1]+1 or pc in entries or len(span)==32):flush()
        span.append(pc)
    flush()
    need(all(all(k in live and safe(code[k]) for k in range(start,start+n))and not(entries&set(range(start+1,start+n)))
             for start,n in groups.items()),'exact safe span/CFG witness')
    return groups

class CoalescedFrame(MixedFrame):
    def tick_group(self,n):
        need(2<=n<=32,'bounded fuel span')
        c=self.c;self.mem('488b8d',self.fuelp)
        # cmp dword [rcx],n ; jae enough. Unsigned u32 fuel exactly.
        c.out('8339',bytes([n]));enough=c.gensym();c.cond('83',enough)
        # Original per-instruction charging would consume all remaining
        # fuel before aborting. No externally visible pure local/stack
        # intermediate state and no out-result writes, even via caller.
        c.out('c70100000000');c.jmp(self.trap('budget'))
        c.label(enough);c.out('8329',bytes([n])) # sub dword [rcx],n
    def emit(self,states):
        c=self.c;self.enter();groups=fuel_groups(self.f['code'],states)
        internal={j for pc,n in groups.items()for j in range(pc+1,pc+n)}
        for ins in self.f['code']:
            pc=ins['pc']
            if pc not in states:continue
            types,_=states[pc];h=len(types);op=ins['op'];a=ins['a']
            c.label(self.label(pc))
            if pc in groups:self.tick_group(groups[pc])
            elif pc not in internal:self.tick()
            # Exact original operation encoding below.
            if op=='const':self.imm(int(ins['literal']));self.store(self.stk(h))
            elif op=='prim' and ins['primitive'] in ('and','or','not'):
                k=ins['primitive']
                if k=='not':self.load(self.stk(h-1));c.out('83f001');self.store(self.stk(h-1))
                else:self.load(self.stk(h-2));self.mem('2385' if k=='and' else '0b85',self.stk(h-1));self.store(self.stk(h-2))
            elif numeric(c,ins,types,self.stk,self.prefix):pass
            elif op=='load':self.load(self.local(a));self.store(self.stk(h))
            elif op=='bind':self.load(self.stk(h-1));self.store(self.local(a))
            elif op in ('pop','unbind'):pass
            elif op=='dup':self.load(self.stk(h-1));self.store(self.stk(h))
            elif op=='jump':c.jmp(self.label(a))
            elif op=='jump_false':self.load(self.stk(h-1));c.out('85c0');c.cond('84',self.label(a))
            elif op=='call':self.call(ins,h)
            elif op=='end':self.end(h)
            else:raise ValueError('unimplemented mixed instruction '+op)
        for k,status in STATUSES.items():c.label(self.trap(k));c.out('b8',u32(status),'c9c3')
        c.label(self.trap('propagate'));c.out('c9c3')
        return groups

def build(raw,target):
    need(target=='x86_64','schema4 direct native target AMD64 only')
    p,(states,peaks,bound)=decode_checked_ir(raw,'amd64');fs=p['functions']
    need(all(len(f['ports'])<=MAX_PORTS for f in fs),'scalar ABI port bound')
    c=Code();entries=[];proof={}
    for f,st,peak in zip(fs,states,peaks):
        while len(c.b)%16:c.out('90')
        start=len(c.b);groups=CoalescedFrame(c,target,f,peak).emit(st);entries.append((sym(f['id']),start,len(c.b)-start))
        if groups:proof[f['id']]=[{'start_pc':pc,'exact_fuel_count':n,'opcodes':[f['code'][k]['op']for k in range(pc,pc+n)]}for pc,n in groups.items()]
    text=c.finish();obj=elf64(text,entries,c.reloc)
    paths=[Path(__file__),*[R/'bind-native-mixed-next/src'/n for n in ('direct_mixed.py','mixed_admission.py','mixed_numeric.py')],*[R/'bind-native-scalar-next/src'/n for n in ('direct_typed.py','typed_admission.py','abi64.py')],*[R/'bind-machine-core-probe/src'/n for n in ('typed32.py','x86_operands.py')],*[R/'bind-freestanding-i386-probe/src'/n for n in ('i386.py','x86_64.py')]]
    return obj,{'schema':4,'target':'x86_64-direct-mixed-scalar','abi':'bind-x86_64-checked-carrier-v2','ir_raw_sha256':rawsha(raw),'object_sha256':rawsha(obj),'producer_sources_sha256':{str(p.relative_to(R)):rawsha(p.read_bytes())for p in paths},'text_bytes':len(text),'relocations':len(c.reloc),'static_max_internal_stack_bytes':bound,'symbols':{f['id']:{'symbol':n,'ports':[p['id']for p in f['ports']],'types':[p['type']for p in f['ports']],'returns':f['returns'],'offset':at,'size':size}for f,(n,at,size)in zip(fs,entries)},'entry':fs[p['entry']]['id'],'fuel_coalescing':{'schema':'bind-schema4-loop-fuel-spans-v1','unchanged_checked_ir':True,'only_verified_nontrapping_straight_line_spans':True,'fuel_exhaustion_consumes_all_remaining':True,'checked_arithmetic_control_call_end_tick_unchanged':True,'spans':proof}}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('target');ap.add_argument('ir',type=Path);ap.add_argument('object',type=Path);ap.add_argument('manifest',type=Path);a=ap.parse_args()
    try:
        need(not a.object.exists()and not a.manifest.exists(),'refuse overwrite')
        obj,m=build(a.ir.read_bytes(),a.target)
        with a.object.open('xb')as f:f.write(obj)
        with a.manifest.open('x')as f:f.write(canon(m)+'\n')
        print(canon({'ok':True,**m}))
    except (ValueError,KeyError,TypeError,IndexError,Reject) as e:
        print(canon({'ok':False,'code':'E_TARGET_MIXED_SCALAR','message':str(e)}));raise SystemExit(1)
if __name__=='__main__':main()
