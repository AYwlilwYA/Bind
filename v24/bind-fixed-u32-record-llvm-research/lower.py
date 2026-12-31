"""Source-only closed immutable fixed-u32 record schema5 lowering, O2 research target.
Requires genuine original independent check-ir evidence supplied by reviewed outer transport.
No compiler invocation, machine proof, authority, host or source reconstruction here.
"""
from pathlib import Path as P
import hashlib,json,os,re,stat,sys,types
H=lambda b:hashlib.sha256(b).hexdigest()
C=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def need(x,m):
    if not x:raise ValueError(m)
def strict(b):
    def pairs(ps):
        d={}
        for k,v in ps:need(k not in d,'duplicate JSON');d[k]=v
        return d
    return json.loads(b,object_pairs_hook=pairs,parse_constant=lambda x:need(False,'nonfinite JSON'))
U32=('int',32,False);I64=('int',64,True);BOOL=('bool',);TEXT=('text',)
def leafs(t,depth=0,prefix=()):
    need(depth<=3,'record nesting bound')
    if t==U32:return [(prefix,32)]
    need(t[0]=='record' and t[1] and len(t[1])<=8 and [n for n,_ in t[1]]==sorted({n for n,_ in t[1]}),'fixed canonical U32 record only')
    out=[]
    for n,child in t[1]:
        need(type(n)is str and 0<len(n.encode())<=64 and '\x00'not in n,'bounded literal field')
        out.extend(leafs(child,depth+1,prefix+(n,)))
    need(1<=len(out)<=8 and len({p for p,_ in out})==len(out),'bounded unique flattened leaves')
    return out
def lanes(t):
    if t==I64:return [((),64)]
    if t==BOOL:return [((),1)]
    if t==TEXT:return []
    return leafs(t)
def dtype(t):return ('i'+str(t[1]))if t[0]=='int'else 'i1'if t==BOOL else None
def check_fact(x):
    t,k=x;lanes(t)
    need((t==TEXT and type(k)is str and 0<len(k.encode())<=64 and '\x00'not in k)or(t!=TEXT and k is None),'exact literal text fact, no dynamic key')
def pathrows(t):return [{'path':list(p),'bits':w,'offset_bytes':4*i}for i,(p,w)in enumerate(leafs(t))]
def private_depth(edges,entry):
    seen=set()
    def visit(i,active):
        need(i not in active and len(active)<8,'closed bounded call DAG')
        seen.add(i)
        return 1+max((visit(j,active|{i})for j in sorted(edges[i])),default=0)
    depth=visit(entry,set());need(seen==set(range(len(edges)))and depth<=8,'all functions reachable and bounded')
    return depth
def admission(ir,tc):
    fs=ir['functions'];entry=ir['entry']
    need(type(fs)is list and 1<=len(fs)<=8 and all(type(f)is dict and type(f.get('code'))is list for f in fs) and sum(len(f['code'])for f in fs)<=1024,'bounded fixed record scope')
    sig,pf,edges=tc.inspect_ir(ir)
    depth=private_depth(edges,entry)
    for j,f in enumerate(fs):
        p=pf[j];ps,ret=sig[j];need(1<=len(ps)<=4 and all(len(leafs(t))<=2 for _,t in ps),'packed one carrier per port')
        leafs(ret);need(not p['unreachable']and p['reachable']==len(f['code'])and sum(z['op']=='end'for z in f['code'])==1,'one reachable single value exit')
        need(len(f['locals'])<=128 and p['max_stack']<=32,'bounded original typed stack/local shape')
        for states in (p['states'],p['post']):
            for st,loc in states.values():
                for fact in st:check_fact(fact)
                for fact in loc:
                    if fact is not None:check_fact(fact)
        for pc,z in enumerate(f['code']):
            st,loc=p['states'][pc];out,_=p['post'][pc];op=z['op']
            if op=='const':need(out[-1][0]in(I64,BOOL,TEXT),'exact admitted literal')
            elif op=='const_int':need(out[-1][0]==U32,'exact U32 literal')
            elif op in ('load','bind','record','call','end'):pass
            elif op=='prim':
                q=z['primitive'];xs=st[-z['b']:]
                if q=='eq':need(len(xs)==2 and xs[0][0]==xs[1][0]and xs[0][0]in(I64,U32,BOOL),'exact admitted scalar eq')
                elif q in ('get','put'):
                    need(len(xs)==(2 if q=='get'else 3)and xs[0][0][0]=='record'and xs[1][0]==TEXT and xs[1][1]in dict(xs[0][0][1]),'exact literal record field only')
                else:need(False,'unsupported primitive '+q)
            elif op=='int_binary':need(st[-1][0]==U32 and z['overflow']=='wrap'and z['operator']in('add','sub'),'exact U32 wrap add/sub')
            elif op=='int_compare':need(len(st)>=2 and st[-2][0]==st[-1][0]==U32 and z['operator']in('gt','eq'),'exact U32 unsigned gt/eq')
            elif op=='bit_unary':need(st[-1][0]==U32 and z['operator']=='not','exact U32 not')
            elif op in('jump','jump_false'):need(z['a']>pc,'backedge outside first record scope')
            else:need(False,'unsupported opcode '+op+' at '+z['path'])
    return sig,pf,edges,depth
class Emitter:
    def __init__(self,ir,sig,pf,edges,depth,ih):
        self.ir=ir;self.fs=ir['functions'];self.entry=ir['entry'];self.sig=sig;self.pf=pf;self.edges=edges;self.depth=depth;self.ih=ih
        self.sym='bind_'+H(self.fs[self.entry]['id'].encode())[:24];self.lines=['target triple = "x86_64-unknown-linux-gnu"'];self.proof=[];self.fnproof=[]
    def emit(self,line):self.lines.append(line)
    def args(self,j):return ', '.join(['ptr %out','ptr %fuel']+[f'i64 %arg{k}'for k in range(len(self.sig[j][0]))])
    def root(self):
        j=self.entry;n=len(leafs(self.sig[j][1]));E=self.emit
        E(f'define i32 @{self.sym}({self.args(j)}) {{');E('entry:')
        E(f' %scratch = alloca [{n} x i32], align 4')
        for l in (' %op = ptrtoint ptr %out to i64',' %fp = ptrtoint ptr %fuel to i64',' %on = icmp eq i64 %op, 0',' %fn = icmp eq i64 %fp, 0',' %oa = and i64 %op, 3',' %fa = and i64 %fp, 3',' %oba = icmp ne i64 %oa, 0',' %fba = icmp ne i64 %fa, 0',f' %oe = add i64 %op, {4*n}',' %fe = add i64 %fp, 4',' %ow = icmp ult i64 %oe, %op',' %fw = icmp ult i64 %fe, %fp',' %l = icmp ult i64 %op, %fe',' %r = icmp ult i64 %fp, %oe',' %overlap = and i1 %l, %r',' %badn = or i1 %on, %fn',' %bada = or i1 %oba, %fba',' %badw = or i1 %ow, %fw',' %badna = or i1 %badn, %bada',' %badwo = or i1 %badw, %overlap',' %bad0 = or i1 %badna, %badwo'):E(l)
        bad='%bad0'
        for k,(_,t)in enumerate(self.sig[j][0]):
            if len(leafs(t))==1:
                E(f' %invalid{k} = icmp ugt i64 %arg{k}, 4294967295');E(f' %badarg{k} = or i1 {bad}, %invalid{k}');bad=f'%badarg{k}'
        E(f' br i1 {bad}, label %invalid, label %go');E('invalid:');E(' ret i32 3');E('go:')
        a=', '.join(['ptr %scratch','ptr %fuel']+[f'i64 %arg{k}'for k in range(len(self.sig[j][0]))])
        E(f' %status = call i32 @closed_{j}({a})');E(' %ok = icmp eq i32 %status, 0');E(' br i1 %ok, label %commit, label %fail');E('fail:');E(' ret i32 %status');E('commit:')
        for k in range(n):
            E(f' %cs{k} = getelementptr i32, ptr %scratch, i64 {k}');E(f' %cv{k} = load i32, ptr %cs{k}, align 4')
        for k in range(n):
            E(f' %co{k} = getelementptr i32, ptr %out, i64 {k}');E(f' store i32 %cv{k}, ptr %co{k}, align 4')
        E(' ret i32 0');E('}')
    def function(self,j):
        f=self.fs[j];p=self.pf[j];E=self.emit;ps,ret=self.sig[j];storage={};spec=[]
        def add(kind,index,t):
            for path,w in lanes(t):
                key=(kind,index,t,path)
                if key not in storage:
                    name='%slot'+str(len(spec));storage[key]=name;spec.append((key,w,name))
        for k,t in sorted(p['slottypes'].items()):add('local',k,t)
        for states in (p['states'],p['post']):
            for pc in sorted(states):
                for k,(t,_)in enumerate(states[pc][0]):add('stack',k,t)
        scratch=max((len(leafs(self.sig[k][1]))for k in self.edges[j]),default=0)
        modeled=8*len(spec)+((4*scratch+7)//8)*8
        need(len(spec)<=512 and modeled<=4096,'bounded typed lane layout')
        E(f'define internal i32 @closed_{j}({self.args(j)}) {{');E('entry:')
        for _,w,name in spec:E(f' {name} = alloca i{w}, align {max(1,w//8)}')
        if scratch:E(f' %childout = alloca [{scratch} x i32], align 4')
        for k,(slot,t)in enumerate(ps):
            for m,(path,w)in enumerate(leafs(t)):
                need(w==32,'packed U32 leaf')
                val=f'%arg{k}'
                if m:E(f' %unpack{k}_{m} = lshr i64 {val}, {32*m}');val=f'%unpack{k}_{m}'
                E(f' %port{k}_{m} = trunc i64 {val} to i32')
                E(f' store i32 %port{k}_{m}, ptr {storage[("local",slot,t,path)]}, align 4')
        E(' br label %tick0');E('budget:');E(' ret i32 2')
        for pc,z in enumerate(f['code']):
            st,loc=p['states'][pc];post,_=p['post'][pc];n=len(st);op=z['op'];a=z['a'];b=z['b'];seq=0;reads=[];writes=[];mapping={}
            def val(line):
                nonlocal seq
                seq+=1;name=f'%v{pc}_{seq}';E(f' {name} = {line}');return name
            def gather(kind,k,t):
                out={}
                for path,w in lanes(t):
                    name=storage[(kind,k,t,path)]
                    out[path]=val(f'load i{w}, ptr {name}, align {max(1,w//8)}')
                    reads.append({'kind':kind,'slot':k,'path':list(path),'bits':w,'storage':name})
                return out
            def scatter(kind,k,t,vs):
                need(set(vs)=={q for q,_ in lanes(t)},'exact result lanes')
                for path,w in lanes(t):
                    name=storage[(kind,k,t,path)]
                    E(f' store i{w} {vs[path]}, ptr {name}, align {max(1,w//8)}')
                    writes.append({'kind':kind,'slot':k,'path':list(path),'bits':w,'storage':name})
            def take(k):need(0<=k<n,'bounded operand');return gather('stack',k,st[k][0])
            def push(v):need(post,'exact result stack');scatter('stack',len(post)-1,post[-1][0],v)
            def pack(v,t):
                vals=[v[path]for path,_ in leafs(t)]
                need(1<=len(vals)<=2,'packed call port lanes')
                low=val(f'zext i32 {vals[0]} to i64')
                if len(vals)==1:return low
                high=val(f'zext i32 {vals[1]} to i64')
                x=val(f'shl i64 {high}, 32');return val(f'or i64 {low}, {x}')
            E(f'tick{pc}:');E(f' %fuel{pc} = load volatile i32, ptr %fuel, align 4');E(f' %zero{pc} = icmp eq i32 %fuel{pc}, 0');E(f' br i1 %zero{pc}, label %budget, label %op{pc}');E(f'op{pc}:');E(f' %dec{pc} = sub i32 %fuel{pc}, 1');E(f' store volatile i32 %dec{pc}, ptr %fuel, align 4')
            terminal=False
            if op=='const':
                t=post[-1][0];v=z['literal'];push({}if t==TEXT else {():str(int(v))})
                if t==TEXT:mapping={'static_key':v}
            elif op=='const_int':push({():str(int(z['literal']['bits_hex'],16))})
            elif op=='load':push(gather('local',a,loc[a][0]))
            elif op=='bind':scatter('local',a,st[-1][0],take(n-1))
            elif op=='record':
                vals=[take(n-a+k)for k in range(a)];out={}
                for field,v in zip(z['literal'],vals,strict=True):
                    for path,x in v.items():out[(field,)+path]=x
                mapping={'constructor_order':z['literal']};push(out)
            elif op=='prim':
                if z['primitive']=='eq':
                    l=take(n-2)[()];r=take(n-1)[()];t=dtype(st[-1][0]);need(t is not None,'scalar equality')
                    push({():val(f'icmp eq {t} {l}, {r}')})
                elif z['primitive']=='get':
                    key=st[n-1][1];record=take(n-2)
                    mapping={'field':key,'immutable':True};push({path[1:]:x for path,x in record.items()if path[0]==key})
                elif z['primitive']=='put':
                    key=st[n-2][1];record=take(n-3);replacement=take(n-1)
                    out={path:x for path,x in record.items()if path[0]!=key}
                    out.update({(key,)+path:x for path,x in replacement.items()})
                    mapping={'field':key,'immutable':True};push(out)
                else:need(False,'unexpected primitive')
            elif op in ('int_binary','int_compare','bit_unary'):
                if op=='bit_unary':l=take(n-1)[()];push({():val(f'xor i32 {l}, 4294967295')})
                else:
                    l=take(n-2)[()];r=take(n-1)[()]
                    if op=='int_compare':
                        pred={'gt':'ugt','eq':'eq'}[z['operator']];push({():val(f'icmp {pred} i32 {l}, {r}')})
                    else:push({():val(f'{z["operator"]} i32 {l}, {r}')})
            elif op=='call':
                args=[take(n-b+k)for k in range(b)];ordered=[None]*b;types2=self.sig[a][0]
                for v,k in zip(args,z['edges'],strict=True):
                    need(ordered[k] is None,'unique original port edge');ordered[k]=pack(v,types2[k][1])
                need(all(x is not None for x in ordered),'complete actual ordered ports')
                ar=', '.join(['ptr %childout','ptr %fuel']+[f'i64 {v}'for v in ordered])
                rc=val(f'call i32 @closed_{a}({ar})');good=val(f'icmp eq i32 {rc}, 0')
                E(f' br i1 {good}, label %childok{pc}, label %childfail{pc}');E(f'childfail{pc}:');E(f' ret i32 {rc}');E(f'childok{pc}:')
                out={}
                for k,(path,w)in enumerate(leafs(self.sig[a][1])):
                    ptr=val(f'getelementptr i32, ptr %childout, i64 {k}');out[path]=val(f'load i32, ptr {ptr}, align 4')
                mapping={'target_index':a,'stable_port_edges':z['edges'],'private_scratch':True};push(out)
            elif op=='jump':E(f' br label %tick{a}');terminal=True
            elif op=='jump_false':
                cond=take(n-1)[()];E(f' br i1 {cond}, label %tick{pc+1}, label %tick{a}');terminal=True
            elif op=='end':
                out=take(n-1);need(set(out)=={path for path,_ in leafs(ret)},'exact complete return lanes')
                for k,(path,w)in enumerate(leafs(ret)):
                    ptr=val(f'getelementptr i32, ptr %out, i64 {k}');E(f' store i32 {out[path]}, ptr {ptr}, align 4')
                mapping={'private_complete_output':pathrows(ret)};E(' ret i32 0');terminal=True
            else:need(False,'unadmitted checked opcode')
            if not terminal:E(f' br label %tick{pc+1}')
            succ=[]if op=='end'else [a]if op=='jump'else [pc+1,a]if op=='jump_false'else [pc+1]
            self.proof.append({'function_index':j,'function_id':f['id'],'pc':pc,'path':z['path'],'op':op,'instruction':z,'stack_before':st,'stack_after':post,'successors':succ,'lane_reads':reads,'lane_writes':writes,'mapping':mapping,'tick':'volatile load/check/store'})
        E('}')
        self.fnproof.append({'function_index':j,'function_id':f['id'],'local_lane_layout':[{'kind':k[0],'slot':k[1],'type':k[2],'path':list(k[3]),'bits':w,'storage':name}for k,w,name in spec],'private_child_scratch_lanes':scratch,'modeled_alloca_bytes_rounded_each_lane_to_8':modeled})
    def run(self):
        self.root()
        for j in range(len(self.fs)):self.function(j)
        need(len(self.proof)==sum(len(f['code'])for f in self.fs),'exact whole original PC coverage')
        def frame(j):
            b=self.fnproof[j]['modeled_alloca_bytes_rounded_each_lane_to_8']
            return ((b+7)//8)*8+32+max((frame(k)for k in self.edges[j]),default=0)
        total=frame(self.entry)+((4*len(leafs(self.sig[self.entry][1]))+7)//8)*8+32
        need(total<=4096,'modeled transitive allocation budget; actual machine proof separate')
        j=self.entry;f=self.fs[j];ports=[]
        for port,(slot,t)in zip(f['ports'],self.sig[j][0],strict=True):
            ports.append({'port_id':port['id'],'slot':slot,'descriptor':port['type'],'carrier':'i64','fields':[{'path':list(path),'bits':32,'lsb':32*i}for i,(path,w)in enumerate(leafs(t))],'unused_high_bits_zero':len(leafs(t))==1})
        proof={'scope':'detached_pure_checked_fixed_u32_record_schema5','ir_sha256':self.ih,'entry':j,'symbol':self.sym,'static_max_depth':self.depth,'modeled_transitive_bytes_not_machine_proof':total,'ops':self.proof,'functions':self.fnproof,'abi':{'ports':ports,'out_lane_bytes':4,'out_fields':pathrows(self.sig[j][1]),'fuel':'u32','status':{'success':0,'budget':2,'invalid_carriers':3},'caller_valid_accessible_aligned_disjoint_precondition':True,'no_concurrent_observation':True,'general_c_abi':False,'public_output_commit_after_success':True},'machine_proof_complete':False}
        return ('\n'.join(self.lines)+'\n').encode(),C(proof)+b'\n'
def capture(p,cap):
    p=p.absolute();t=p.lstat()
    def identity(x):return (x.st_dev,x.st_ino,x.st_mode,x.st_nlink,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
    need(p.resolve(strict=True)==p and stat.S_ISREG(t.st_mode) and t.st_nlink==1 and 0<t.st_size<=cap,'bounded exact source file')
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,'rb')as f:
        need(identity(os.fstat(f.fileno()))==identity(t),'exact open identity')
        data=f.read(t.st_size+1);need(len(data)==t.st_size and identity(os.fstat(f.fileno()))==identity(t),'complete exact read')
    need(identity(p.lstat())==identity(t) and p.resolve(strict=True)==p,'exact post-read identity')
    return data
def main():
    need(len(sys.argv)==3 and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and not sys.flags.optimize,'isolated detached lowering')
    dep=P(sys.argv[1]);expected=sys.argv[2];need(re.fullmatch('[0-9a-f]{64}',expected)and dep.resolve()==dep and stat.S_ISREG(dep.lstat().st_mode),'exact input identity')
    db=capture(dep,128*1024);need(H(db)=='59cb5807ba19ecdd085bd4822bdb73db45c8b1498b3431899930d20b5ab5a4bc','exact previously reviewed typed CFG')
    mod=types.ModuleType('_pinned_typed_cfg');mod.__file__=str(dep);exec(compile(db,str(dep),'exec'),mod.__dict__)
    raw=capture(P('checked.json'),2*(1<<20));need(H(raw)==expected,'exact checked IR pin');ir=strict(raw);need(C(ir)==raw,'canonical checked IR')
    ck=strict(capture(P('check-ir.json'),256*1024));need(ck['ok']is True and ck['checked_ir_serializable']is True and ck['mode']=='interpreted' and ck['steps']==0 and 'host_admission' not in ck and ck['status']=='checked'and ck['source_kind']=='checked_ir_only'and ck['independent_transport_verified']is True and ck['revision']==1 and ck['revision_scope']=='caller_runtime_label_not_store_authority'and ck['effect_mask']==0 and ck['requires_atomic']is False and ck['may_pause']is False and ck['input_schema']==5 and ck['input_raw_sha256']==ck['checked_ir_sha256']==ck['checked_ir_raw_sha256']==expected,'exact original independent checked receipt')
    fs=ir['functions'];root=fs[ir['entry']];need(ck['functions']==len(fs)and ck['entry']==root['id']and ck['returns']==root['returns']and ck['exits']==root['exits']and ck['type_params']==[] and [(p['id'],p['type'])for p in ck['ports']]==[(p['id'],p['type'])for p in root['ports']],'exact checked root/port receipt')
    sig,pf,edges,depth=admission(ir,mod);ll,proof=Emitter(ir,sig,pf,edges,depth,expected).run()
    need(len(ll)<=2*(1<<20)and len(proof)<=8*(1<<20),'bounded emitted source and proof')
    for p,b in ((P('input.ll'),ll),(P('lower-proof.json'),proof)):
        with p.open('xb')as f:f.write(b)
    print(json.dumps({'ok':True,'scope':'detached_pure_checked_fixed_u32_record_schema5','ir_sha256':expected,'llvm_ir_sha256':H(ll),'proof_sha256':H(proof),'machine_proof_complete':False},sort_keys=True,separators=(',',':')))
if __name__=='__main__':main()
