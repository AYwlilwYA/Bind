"""Process-local function machine-region reuse for exact checked pure graphs.
The original direct emitter remains the frozen default. This candidate
extracts its existing per-region instruction encoding, with the same Code,
gate table and ELF builder; local branch fixups are resolved before assembly.
"""
from __future__ import annotations
import collections,hashlib,json,sys,time
from pathlib import Path
import direct_host as old
from direct_host import Code,need,u32,WIDTH_OPS,ASYNC_OPS,ATOMIC_OPS,ASYNC_PRIMS
MAX_REGIONS=256
MAX_CACHE_BYTES=8*1024*1024
EXCLUDED={'closure','invoke','foreign_call','spawn','emit','wait','join','atomic_begin','atomic_end'}

def eligible(p):
    return p.get('schema') in (1,5) and not p.get('imports') and not p.get('constraints') and not p.get('atomic_regions') and all(
        f.get('effect_mask')==0 and not f.get('requires_atomic') and not f.get('may_pause') and
        all(i.get('op') not in EXCLUDED for i in f['code']) for f in p['functions'])

def emit_fragment(p,f,gates):
    # Copied from the exact prior encode loop (no new opcode semantics).
    c=Code();v5=p['schema']==5;async_=old.scheduler_ir(p);resources=old.resource_ir(p)
    def gate(name,*args):
        c.out('4c89e7') # mov rdi,r12 (Region*)
        for index,value in enumerate(args):
            c.out(('be','ba')[index],u32(value)) # esi,edx static operands
        c.call(gates.index(name))
    index=f['index'];L=lambda pc:f'f{index}:{pc}'
    c.label(L('entry'))
    # SysV rsp aligned before C call; preserve r12 across gates.
    c.out('4154','4989fc')
    gate('pc')
    for i in f['code']:
        c.out('4881f8',u32(i['pc']));c.cond('84',L(i['pc']))
    c.jmp(L('invalid'))
    def success_to_next(name,*args):
        gate(name,*args);c.out('85c0');c.cond('85',L('exit'))
    for i in f['code']:
        pc=i['pc'];a=i['a'];b=i['b'];op=i['op'];c.label(L(pc))
        gate('tick',pc);c.out('85c0');c.cond('84',L('exit'))
        if op in ('const','const_int'):success_to_next('constant',pc)
        elif op in WIDTH_OPS:
            # Actual exact type/operator/policy live in the prepared
            # Program. Machine control emits only static site PC.
            success_to_next('integer_site',pc)
        elif op=='list':success_to_next('list',pc)
        elif op=='record':success_to_next('record',pc)
        elif op in ('load','bind','unbind'):success_to_next(op,a)
        elif op in ('dup','pop'):success_to_next(op)
        elif op=='prim':
            if v5 or resources or (async_ and i['primitive'] in ASYNC_PRIMS):
                # 0 continue; 1 exception/2 real Scheduler pause both
                # return immediately to the common activation driver.
                success_to_next('primitive_site',pc)
            else:success_to_next('primitive',a,b)
        elif op in ASYNC_OPS|ATOMIC_OPS:
            # Actual typed prepared site will suspend the current frame;
            # no locally fabricated result, event or child activation.
            gate(op+'_site',pc);c.jmp(L('exit'));continue
        elif op=='variant':success_to_next('variant_site',pc)
        elif op=='match':
            gate('match_site',pc)
            # UINT32_MAX is a caught-terminal-exception sentinel,
            # never a checked target. A real match already set f.pc
            # and bound the actual payload in the common kernel.
            c.out('83f8ff');c.cond('84',L('exit'))
            for arm in i['arms']:
                target=arm['target_pc'];c.out('3d',u32(target));c.cond('84',L(target))
            gate('invalid_match');c.jmp(L('exit'));continue
        elif op=='jump':
            success_to_next('jump',a);c.jmp(L(a));continue
        elif op=='jump_false':
            gate('condition');c.out('83f802');c.cond('83',L('exit')) # >=2 = caught failure
            c.out('85c0');c.cond('85',L(pc+1))
            success_to_next('jump',a);c.jmp(L(a));continue
        elif op=='closure':
            success_to_next('closure',a,pc)
        elif op=='invoke':
            gate('invoke',pc);c.jmp(L('exit'));continue
        elif op in ('call','foreign_call'):
            gate(('resource_foreign_site' if resources else 'foreign') if op=='foreign_call' else 'call',a,pc)
            c.jmp(L('exit'));continue # actual activation/pause boundary
        elif op=='end':
            gate('end',a);c.jmp(L('exit'));continue
        else:raise AssertionError(op)
    # Verifier allows one-past dead jumps. A reachable invalid state
    # fails, not success/fallback.
    c.label(L(len(f['code'])));c.label(L('invalid'));gate('invalid')
    c.label(L('exit'));c.out('415c','c3')
    return c.finish(),tuple(c.reloc)

class RegionCache:
    def __init__(self,kit,core_sha,kit_sha):
        self.regions=collections.OrderedDict();self.bytes=0;self.last={}
        self.environment={'target':'linux-amd64-direct-native-regions-v1','abi':kit['native_code_abi'],
            'cache_emitter_sha256':old.sha(Path(__file__).read_bytes()),
            'frozen_emitter_sha256':old.sha(Path(old.__file__).read_bytes()),
            'core_sha256':core_sha,'runtime_kit_sha256':kit_sha,'runtime_driver_sha256':kit['files'][kit['driver']],
            'linker_sha256':kit['toolchain'],'system_link_inputs':kit['system_link_inputs'],
            'link_flags':kit['flags'],'approved_rules_scope':'ordinary source only; independent workspace/constraints excluded',
            'python':sys.version}
    def get(self,k,p,f,gates):
        hit=k in self.regions
        if hit:
            text,relocs=self.regions.pop(k);self.regions[k]=(text,relocs)
        else:
            text,relocs=emit_fragment(p,f,gates)
            need(len(text)<=MAX_CACHE_BYTES,'single region cache bound')
            self.regions[k]=(text,relocs);self.bytes+=len(text)
            while len(self.regions)>MAX_REGIONS or self.bytes>MAX_CACHE_BYTES:
                _,(gone,_)=self.regions.popitem(last=False);self.bytes-=len(gone)
        return text,relocs,hit
    def generate(self,p):
        # No independently checked admission shortcuts: caller performs
        # fresh source translation and independent IR load on every build.
        start=time.perf_counter();raw=old.canonical(p)
        need(len(raw)<=old.MAX_IR_BYTES,'checked IR byte bound')
        old.validate(p);need(eligible(p),'cache only ordinary pure direct calls')
        fs=p['functions'];gates=old.gates_for(p)
        # Full per-function descriptor (implementation, typed signature,
        # instructions, ordered edges, dense indices). Transitive closure
        # includes every actual direct callee and cycles. No dynamic target
        # is assumed: such a profile was refused before touching cache.
        fhash={f['index']:old.sha(old.canonical(f)) for f in fs}
        dependencies={}
        for f in fs:
            target={i['a'] for i in f['code'] if i['op']=='call'}
            need(all(type(k)is int and 0<=k<len(fs) for k in target),'invalid checked call target')
            dependencies[f['index']]=target
        context=old.sha(old.canonical({'global_checked_metadata':{k:v for k,v in p.items() if k!='functions'},
             'gate_ordinals':list(gates),'environment':self.environment}))
        keys={};closures={}
        for f in fs:
            i=f['index'];seen=set();todo=[i]
            while todo:
                k=todo.pop()
                if k in seen:continue
                seen.add(k);todo+=list(dependencies[k]-seen)
            closures[i]=sorted(seen)
            keys[i]=old.sha(old.canonical({'global_key':context,'function_index':i,
                           'transitive_checked_implementations':[(k,fs[k]['id'],fhash[k]) for k in sorted(seen)]}))
        c=Code();entries=[]
        for f in fs:
            c.out('4881fe',u32(f['index']));c.cond('84',f"f{f['index']}:entry")
        c.out('4154','4989fc','4c89e7');c.call(gates.index('invalid'));c.out('415c','c3')
        dispatch_size=len(c.b);hits=[];misses=[]
        for f in fs:
            i=f['index']
            while len(c.b)%16:c.out('90')
            start_region=len(c.b);c.label(f"f{i}:entry")
            text,relocs,hit=self.get(keys[i],p,f,gates)
            c.out(text);c.reloc.extend((start_region+at,g) for at,g in relocs)
            entries.append((f'bind_host_region_{i}',start_region,len(text)))
            (hits if hit else misses).append({'def_id':f['id'],'key_sha256':keys[i],
                 'transitive_dependencies':[fs[k]['id'] for k in closures[i]],'region_sha256':old.sha(text)})
        text=c.finish();entries=[('bind_host_dispatch',0,dispatch_size)]+entries
        width=old.v5_width_ir(p)
        artifact=old.elf(text,entries,c.reloc,raw,old.sha(raw),gates,async_plan=False,width_plan=width,resource_plan=False)
        self.last={'hit_count':len(hits),'miss_count':len(misses),'hits':hits,'misses':misses,
          'cache_entries':len(self.regions),'cache_bytes':self.bytes,'context_sha256':context,'seconds':time.perf_counter()-start,
          'scope':'process-local immutable region bytes and relocations; full new dispatch/IR/object and exact link on each build'}
        manifest={'checked_ir_sha256':old.sha(raw),'object_sha256':old.sha(artifact),'text_bytes':len(text),
              'relocations':len(c.reloc),'static_native_entries':len(entries)-1,
              'symbols':[{'symbol':n,'offset':o,'size':s}for n,o,s in entries],
              'gate_symbols':['bind_host_'+k for k in gates],
              'abi':'shared-activation-nativeframe-static-amd64-v1','primitive_implementation':'shared_native_value_kernel',
              **({'schema5_managed_width':'shared_checked_integer_kernel_v1','native_width_plan_ir_sha256':old.sha(raw),
                  'strict_prepared_site_consumption':True} if width else {})}
        return raw,artifact,manifest
