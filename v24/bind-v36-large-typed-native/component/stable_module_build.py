#!/usr/bin/env python3
"""V34 stable-ID module AOT: checked index table + real PIE PC32 relocations.
Whole source translation, independent IR reload, kit and original limits remain.
Only trusted process-local checked native templates/ELF module objects reused.
"""
from __future__ import annotations
import argparse,bisect,collections,json,os,struct,subprocess,tempfile,time
from pathlib import Path
import module_build as V
import shared_link as link
import stable_encoder as S
need=V.need;sha=V.sha
V30_SHA='829138bf3502602dce1796b0ac3b041a2c7758d79a8054ddf07e07d4298bd5e5'
PINS={'module_build.py':V30_SHA,'region_cache.py':V.REGION_SHA,'shared_link.py':V.LINK_SHA}
SCHEMA1={'schema','entry','functions','imports'}
SCHEMA5=SCHEMA1|{'source_schema','constraints','atomic_regions'}

def eligible(rc,ir):
    return rc.eligible(ir) and set(ir)==(SCHEMA1 if ir['schema']==1 else SCHEMA5)

def descriptor(f,ids):
    # Checked source descriptors are not mutated; only direct call rows
    # need fresh objects. Avoid deep-copying every literal or local PC row.
    x={k:v for k,v in f.items()if k not in ('index','code')};code=[]
    for i in f['code']:
        if i['op']=='call':
            need(type(i['a'])is int and 0<=i['a']<len(ids),'E_PIN','bad direct call index in checked descriptor')
            code.append({**i,'a':ids[i['a']]})
        else:code.append(i)
    x['code']=code;return x

class Image:
    # Only trusted linker-produced ELF64 image; read complete symbol/segment
    # bounds nevertheless, not a persistent cache loader.
    def __init__(self,b):
        self.b=b;link.verify_pie(b)
        phoff=struct.unpack_from('<Q',b,32)[0];ents,n=struct.unpack_from('<HH',b,54)
        self.loads=[]
        for i in range(n):
            typ,flags,off,va,_,filesz,memsz,_=struct.unpack_from('<IIQQQQQQ',b,phoff+i*ents)
            if typ==1:self.loads.append((va,va+filesz,off,flags))
        shoff=struct.unpack_from('<Q',b,40)[0];sents,sn,ss=struct.unpack_from('<HHH',b,58)
        need(sents==64 and 0<sn<=4096 and shoff+sn*sents<=len(b),'E_LINK','invalid linked section bounds')
        sec=[struct.unpack_from('<IIQQQQIIQQ',b,shoff+i*sents)for i in range(sn)]
        def sr(s):
            off,size=s[4:6];need(off+size<=len(b),'E_LINK','invalid linked section size');return b[off:off+size]
        syms=[s for s in sec if s[1]==2];need(len(syms)==1,'E_LINK','exact linked symbol table required')
        s=syms[0];need(s[9]==24 and 0<=s[6]<len(sec),'E_LINK','invalid linked symtab')
        strings=sr(sec[s[6]]);symbols=sr(s);need(len(symbols)%24==0,'E_LINK','malformed linked symbols')
        self.symbols={}
        for j in range(0,len(symbols),24):
            ni,info,vis,section,addr,size=struct.unpack_from('<IBBHQQ',symbols,j)
            if section==0 or info>>4 not in (1,2)or ni>=len(strings):continue
            end=strings.find(b'\0',ni);need(end>=0,'E_LINK','unterminated symbol')
            name=strings[ni:end].decode('ascii',errors='ignore')
            if name.startswith(('bind_host_','bind_stable_')):
                need(name not in self.symbols,'E_LINK','duplicate linked native symbol')
                self.symbols[name]=(addr,size)
        self.dynamic_relocations=[]
        for s in sec:
            if s[1]==4 and s[2]&2:
                raw=sr(s);need(s[9]==24 and len(raw)%24==0,'E_LINK','invalid dynamic reloc table')
                self.dynamic_relocations.extend(struct.unpack_from('<Q',raw,j)[0]for j in range(0,len(raw),24))
        self.dynamic_relocations.sort()
    def symbol(self,name):
        need(name in self.symbols,'E_LINK','linked native symbol missing '+name)
        return self.symbols[name]
    def bytes_at(self,addr,size,kind):
        hit=[(off+addr-va,flags)for va,end,off,flags in self.loads if va<=addr and addr+size<=end]
        need(len(hit)==1 and size>0,'E_LINK','native object bytes not in one file-backed segment')
        off,flags=hit[0];need(not flags&2 and bool(flags&1)==(kind=='code')and flags&4,'E_LINK','native object table/region not immutable expected load segment')
        j=bisect.bisect_left(self.dynamic_relocations,addr);need(j==len(self.dynamic_relocations) or self.dynamic_relocations[j]>=addr+size,'E_LINK','runtime relocation could alter verified template or table')
        return self.b[off:off+size]
    def template(self,name,raw,relocs):
        addr,size=self.symbol(name);need(size==len(raw),'E_LINK','native region size differs')
        x=bytearray(raw)
        for at,s,k in relocs:
            target,_=self.symbol(s);disp=target-(addr+at+4)
            need(-(1<<31)<=disp<1<<31,'E_LINK','native relative relocation overflow')
            struct.pack_into('<i',x,at,disp)
        actual=self.bytes_at(addr,size,'code')
        need(actual==x,'E_LINK','actual linked region differs from proven stable template '+name)
        return link.digest(actual)

class StableObjects(V.ModuleObjects):
    def __init__(self,rc,kit,env):
        super().__init__(rc,kit,env);self.last_regions={};self.last_dispatch=None
        self.region_cache=collections.OrderedDict();self.region_bytes=0
        self.linked_cache=collections.OrderedDict();self.linked_bytes=0
    def module(self,ir,indices,gates,region_keys):
        text=bytearray();defs=[];rel=[];regions={};encoded=0
        for i in indices:
            f=ir['functions'][i];name=S.region_symbol(f['id'])
            while len(text)%16:text.append(0x90)
            at=len(text)
            key=region_keys[f['id']]
            if key in self.region_cache:
                reg=self.region_cache.pop(key);self.region_cache[key]=reg
            else:
                plain,pltrel,none=S.emit_relocated(self.rc,ir,f,gates,False)
                frozen,oldrel=self.rc.emit_fragment(ir,f,gates)
                need(plain==frozen and pltrel==oldrel and not none,'E_PIN','original immediate mode differs from frozen emitter')
                body,plt,idx=S.emit_relocated(self.rc,ir,f,gates,True)
                need([name for _,name,_ in idx]==[S.index_symbol(ir['functions'][k['a']]['id'])for k in f['code']if k['op']=='call']and len(plt)==len(oldrel),'E_PIN','symbolic emitter changed direct gate count or target')
                # Direct PC32 readonly load is the sole encoding variation.
                need(all(body[off-2:off]==b'\x8b\x35'and body[off:off+4]==bytes(4)for off,_,k in idx),'E_PIN','unexpected index load opcode')
                need([j for _,j in plt]==[j for _,j in oldrel],'E_PIN','symbolic emitter changed gate order')
                rr=[(off,'bind_host_'+gates[k],4)for off,k in plt]+list(idx)
                reg={'def_id':f['id'],'text':body,'relocations':rr,'frozen_immediate_sha256':link.digest(frozen),'old_gate_count':len(oldrel)}
                self.region_cache[key]=reg;self.region_bytes+=len(body);encoded+=1
                while len(self.region_cache)>256 or self.region_bytes>8*1024*1024:
                    _,gone=self.region_cache.popitem(last=False);self.region_bytes-=len(gone['text'])
            need(reg['def_id']==f['id'],'E_PIN','stable function template identity differs')
            body=reg['text'];rr=reg['relocations']
            text.extend(body);defs.append((name,at,len(body)));rel.extend((at+off,n,k)for off,n,k in rr);regions[name]=reg
        artifact=S.elf_part(text,defs,rel);return artifact,[n for n,_,_ in defs],regions,encoded
    def dispatch(self,ir):
        text=bytearray();rel=[]
        for f in ir['functions']:
            text.extend(bytes.fromhex('4881fe')+struct.pack('<I',f['index'])+bytes.fromhex('0f84'))
            rel.append((len(text),S.region_symbol(f['id']),4));text.extend(bytes(4))
        text.extend(bytes.fromhex('41544989fc4c89e7e8'));rel.append((len(text),'bind_host_invalid',4));text.extend(bytes.fromhex('00000000415cc3'))
        raw=link.canon(ir);h=link.digest(raw).encode()
        ro=bytearray(raw+b'\0'+h+b'\0');rd=[('bind_host_ir',0,len(raw)+1),('bind_host_ir_sha256',len(raw)+1,len(h)+1)]
        if self.old.v5_width_ir(ir):
            rd.append(('bind_host_width_plan_ir_sha256',len(ro),len(h)+1));ro.extend(h+b'\0')
        while len(ro)%4:ro.append(0)
        for f in ir['functions']:
            name=S.index_symbol(f['id']);rd.append((name,len(ro),4));ro.extend(struct.pack('<I',f['index']))
        self.last_dispatch=(bytes(text),rel)
        return S.elf_part(text,[('bind_host_dispatch',0,len(text))],rel,ro,rd)
    def generate(self,source,ir):
        need(eligible(self.rc,ir),'E_SCOPE','only exact ordinary pure stable module profile')
        self.old.validate(ir);need(len(link.canon(ir))<=self.old.MAX_IR_BYTES,'E_PIN','original IR byte bound')
        fs=ir['functions'];ids=[f['id']for f in fs];need(len(set(ids))==len(ids)and len({S.region_symbol(x)for x in ids})==len(ids)and len({S.index_symbol(x)for x in ids})==len(ids),'E_PIN','nonunique stable definitions')
        need([f['index']for f in fs]==list(range(len(fs))),'E_PIN','actual dense function index table malformed')
        groups=V.owners(source,ir);gates=self.old.gates_for(ir)
        hashes={f['id']:sha(descriptor(f,ids))for f in fs}
        deps={f['id']:{ids[k['a']]for k in f['code']if k['op']=='call'}for f in fs}
        meta={k:v for k,v in ir.items()if k not in ('functions','entry')};meta['entry_definition_id']=ids[ir['entry']]
        context=sha({'global_checked_metadata':meta,'gate_ordinals':list(gates),'environment':self.env})
        def closure(members):
            seen=set();todo=list(members)
            while todo:
                q=todo.pop()
                if q in seen:continue
                seen.add(q);todo.extend(deps[q]-seen)
            return seen
        region_keys={q:sha({'context':context,'stable_definition':q,'transitive_checked_implementations':[(r,hashes[r])for r in sorted(closure([q]))]})for q in ids}
        objects={};rows=[];self.last_regions={}
        for pkg,indices in groups.items():
            indices=sorted(indices,key=lambda i:ids[i]);members=[ids[i]for i in indices]
            seen=closure(members)
            key=sha({'context':context,'package_coordinate':pkg,'module_members':members,
                     'transitive_checked_implementations':[(q,hashes[q])for q in sorted(seen)]})
            hit=key in self.cache
            if hit:
                data,symbols,regions=self.cache.pop(key);self.cache[key]=(data,symbols,regions);encoded=0
            else:
                data,symbols,regions,encoded=self.module(ir,indices,gates,region_keys);self.cache[key]=(data,symbols,regions);self.bytes+=len(data)+sum(len(r['text'])for r in regions.values())
                while len(self.cache)>V.MAX_MODULE_CACHE or self.bytes>V.MAX_MODULE_BYTES:
                    _,(d,_,rr)=self.cache.popitem(last=False);self.bytes-=len(d)+sum(len(x['text'])for x in rr.values())
            link.elf_header(data,1);need(not set(self.last_regions)&set(regions),'E_PIN','duplicate owned region')
            self.last_regions.update(regions);objects[pkg]=data
            rows.append({'package':pkg,'key_sha256':key,'object_sha256':link.digest(data),'bytes':len(data),'hit':hit,
                        'function_ids':members,'region_symbols':symbols,'transitive_implementation_ids':sorted(seen),
                        'direct_index_loads':sum(k==2 for x in regions.values()for _,_,k in x['relocations']),
                        'cold_frozen_immediate_comparisons':encoded,'encoded_regions':encoded,'reused_regions':len(regions)-encoded})
        dispatch=self.dispatch(ir);link.elf_header(dispatch,1)
        return dispatch,objects,rows
    def audit(self,binary,ir):
        im=Image(binary);raw=link.canon(ir);h=link.digest(raw)
        for name,want in (('bind_host_ir',raw+b'\0'),('bind_host_ir_sha256',h.encode()+b'\0')):
            addr,size=im.symbol(name);need(size==len(want)and im.bytes_at(addr,size,'data')==want,'E_LINK','linked checked IR data differs')
        if self.old.v5_width_ir(ir):
            addr,size=im.symbol('bind_host_width_plan_ir_sha256');need(size==65 and im.bytes_at(addr,size,'data')==h.encode()+b'\0','E_LINK','linked managed width marker mismatch')
        table={};count=0;verified={}
        for f in ir['functions']:
            name=S.index_symbol(f['id']);addr,size=im.symbol(name)
            need(size==4 and im.bytes_at(addr,size,'data')==struct.pack('<I',f['index']),'E_LINK','actual linked index table differs from checked IR')
            table[f['id']]=f['index']
            n=S.region_symbol(f['id']);reg=self.last_regions[n];need(reg['def_id']==f['id'],'E_PIN','wrong stable cached region')
            need([name for _,name,k in reg['relocations']if k==2]==[S.index_symbol(ir['functions'][row['a']]['id'])for row in f['code']if row['op']=='call'],'E_PIN','cached direct operand witnesses differ from new checked callees')
            verified[f['id']]=im.template(n,reg['text'],reg['relocations'])
            count+=sum(k==2 for _,_,k in reg['relocations'])
        dispatch=im.template('bind_host_dispatch',*self.last_dispatch)
        need(len(verified)==len(self.last_regions),'E_LINK','linked region coverage differs')
        return {'actual_linked_readonly_index_table':table,'index_table_sha256':sha(table),'verified_linked_region_sha256':verified,
                'verified_dispatch_sha256':dispatch,'direct_index_loads':count,'full_embedded_checked_ir_sha256':h,
                'immutable_readonly_index_and_checked_ir_segments':True,'no_dynamic_relocation_within_verified_regions_or_data':True}

def build(root,kit,modules,source,ir,tr,work):
    timers={}
    def timed(k,f):
        t=time.perf_counter()
        try:return f()
        finally:timers[k]=time.perf_counter()-t
    core=root/kit['core']
    need(timed('verify_kit_before',lambda:link.verify_kit(root))==kit,'E_ENGINE','exact native kit differs')
    ip=work/'checked-ir.json';raw=link.canon(ir);ip.write_bytes(raw);h=link.digest(raw)
    need(len(raw)<=modules.old.MAX_IR_BYTES and tr['checked_ir_sha256']==h and tr['source_sha256']==sha(source)and tr.get('independent_transport_verified')is True,'E_PIN','fresh whole-source exact checked IR required')
    p,_=timed('independent_check_ir',lambda:link.call([core,'check-ir',ip,'--expect-ir-sha',h],work,'E_TARGET_UNSUPPORTED'))
    independent=link.parse(p);need(independent.get('ok')is True and independent.get('independent_transport_verified')is True and independent.get('checked_ir_sha256')==h and independent.get('checked_ir_raw_sha256')==h,'E_PIN','fresh independent IR reload differs')
    dispatch,objects,rows=timed('module_object_generation',lambda:modules.generate(source,ir))
    link_key=sha({'checked_ir_sha256':h,'dispatch_sha256':link.digest(dispatch),'ordered_module_objects':[(k,link.digest(v))for k,v in objects.items()],'environment':modules.env})
    cache_hit=link_key in modules.linked_cache
    if cache_hit:
        binary,trace,expected_hash=modules.linked_cache.pop(link_key)
        modules.linked_cache[link_key]=(binary,trace,expected_hash)
        need(link.digest(binary)==expected_hash,'E_PIN','process-local linked binary differs')
        timers['link']=0.0
    else:
        dp=work/'dispatch.o';dp.write_bytes(dispatch);paths=[]
        for i,(_,data)in enumerate(objects.items()):
            p=work/f'module-{i:02d}.o';p.write_bytes(data);paths.append(p)
        exe=work/'program.elf'
        need(kit.get('link_tail')==['-ldl'],'E_ENGINE','exact original link tail required')
        argv=[kit['compiler'],*kit['flags'],'-o',exe,root/kit['driver'],dp,*paths,*[root/f for f in kit['runtime_objects']],root/kit['archive'],*kit['link_tail']]
        rawtrace,_=timed('link',lambda:link.call(argv,work,'E_LINK'));trace=rawtrace.decode().splitlines()
        expected=[(root/kit['driver']).resolve(),dp.resolve(),*[p.resolve()for p in paths],*[(root/f).resolve()for f in kit['runtime_objects']],(root/kit['archive']).resolve()]
        found=[];systems=set()
        for line in trace:
            path=Path(line.strip())
            if path.resolve()in expected:found.append(path.resolve())
            else:need(str(path)in kit['system_link_inputs'],'E_ENGINE','unlocked actual link input');systems.add(str(path))
        need(found==expected and systems==set(kit['system_link_inputs']),'E_PIN','actual link input order/set differs')
        need(link.file_sha(dp)==link.digest(dispatch)and all(link.file_sha(p)==m['object_sha256']for p,m in zip(paths,rows)),'E_PIN','actual linked object changed')
        binary=exe.read_bytes();expected_hash=link.digest(binary)
    audit=timed('linked_image_audit',lambda:modules.audit(binary,ir))
    need(timed('verify_kit_after',lambda:link.verify_kit(root))==kit and link.file_sha(core)==kit['core_sha256'] and link.file_sha(ip)==h,'E_PIN','actual checked/native dependencies changed during build')
    # Only fully linked and audited bytes, kept inside this trusted process.
    if not cache_hit:
        modules.linked_cache[link_key]=(binary,trace,expected_hash);modules.linked_bytes+=len(binary)
        while len(modules.linked_cache)>3 or modules.linked_bytes>12*1024*1024:
            _,(gone,_,_)=modules.linked_cache.popitem(last=False);modules.linked_bytes-=len(gone)
    return binary,{'schema':'bind-stable-defid-module-build-v1','source_sha256':sha(source),'checked_ir_sha256':h,'checked_ir_bytes':len(raw),
                  'functions':len(ir['functions']),'instructions':sum(len(f['code'])for f in ir['functions']), 'timings':timers,'modules':rows,
                  'module_count':len(rows),'object_hits':sum(m['hit']for m in rows),'object_misses':sum(not m['hit']for m in rows),
                  'encoded_regions':sum(m['encoded_regions']for m in rows),'reused_regions':sum(m['reused_regions']for m in rows),
                  'dispatch_object_sha256':link.digest(dispatch),'independent_check':independent,'runtime_kit_sha256':link.KIT_SHA,
                  'executable_sha256':expected_hash,'link_key_sha256':link_key,'link_cache_hit':cache_hit,'new_link_invoked':not cache_hit,
                  'actual_link_input_trace':trace if not cache_hit else None,'prior_verified_link_input_trace':trace if cache_hit else None,
                  'linked_image_audit':audit,'interpreter_fallback':False,'checked_existing_bounds_unchanged':True,
                  'cache_scope':'process-local exact stable module and region objects, additionally proven exact linked bytes; fresh independent whole check and image audit mandatory'},dispatch,objects

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--release-root',type=Path,required=True);a.add_argument('--public-cli',type=Path,required=True)
    a.add_argument('--source',type=Path,action='append',required=True);a.add_argument('--output',type=Path,required=True);x=a.parse_args()
    here=Path(__file__).resolve().parent
    need(all(link.file_sha(here/k)==v for k,v in PINS.items()),'E_ENGINE','frozen V30 component differs')
    root=x.release_root.resolve();cli=x.public_cli.resolve();kit,core,base=V.load_components(root,cli)
    env={**base.env,'target':'linux-amd64-stable-defid-module-region-v1','stable_module_encoder_sha256':link.file_sha(S.__file__),'stable_module_tool_sha256':link.file_sha(__file__),'target_operand':'checked readonly PC-relative index table'}
    mods=StableObjects(base.rc,kit,env)
    need(1<=len(x.source)<=8,'E_RESOURCE','bounded one to eight revisions');out=x.output.absolute()
    need(not os.path.lexists(out)and out.parent.is_dir(),'E_OUTPUT','new output directory required');out.mkdir();results=[]
    for n,path in enumerate(x.source):
        start=time.perf_counter();s=V.read(path);h=sha(s);target=out/f'build-{n:02d}.elf'
        with tempfile.TemporaryDirectory(prefix='bind-stable-module-')as tmp:
            work=Path(tmp);snapshot=work/'source.json';snapshot.write_bytes(link.canon(s));t=time.perf_counter()
            rp=subprocess.run([core,'translate',snapshot,'--expect-source-sha',h],capture_output=True,timeout=60);trtime=time.perf_counter()-t;d=link.parse(rp.stdout);ir=d.get('ir')
            reason=None
            if rp.returncode or not d.get('ok')or not d.get('checked_ir_serializable')or not d.get('independent_transport_verified')or not isinstance(ir,dict):reason='actual source translation unavailable'
            elif not V.bundle_eligible(s)or not eligible(mods.rc,ir):reason='outside exact stable module cache scope'
            elif len(link.canon(ir))>mods.old.MAX_IR_BYTES or len(ir['functions'])>mods.old.MAX_FUNCTIONS or sum(len(f['code'])for f in ir['functions'])>mods.old.MAX_OPS:reason='existing full native bound, original public CLI decides'
            if reason:
                need(link.file_sha(cli)==V.PUBLIC_SHA,'E_ENGINE','exact fallback public CLI differs')
                p=subprocess.run([cli,'compile','--source',snapshot,'--target','x86_64','--emit','shared-native-executable','-o',target],capture_output=True,timeout=120,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
                r=link.parse(p.stdout);need(link.file_sha(cli)==V.PUBLIC_SHA,'E_ENGINE','fallback CLI changed');receipt={'ok':p.returncode==0 and r.get('ok')is True,'status':'original_full_compile_fallback','reason':reason,'receipt':r}
            else:
                binary,r,disp,objects=build(root,kit,mods,s,ir,d,work)
                need(link.file_sha(here/'module_build.py')==V30_SHA and link.file_sha(S.__file__)==env['stable_module_encoder_sha256']and link.file_sha(__file__)==env['stable_module_tool_sha256'],'E_ENGINE','prototype changed during build')
                with target.open('xb')as f:f.write(binary)
                target.chmod(0o755)
                if n<2:
                    od=out/f'linked-objects-{n:02d}';od.mkdir();(od/'dispatch.o').write_bytes(disp)
                    for i,(_,data)in enumerate(objects.items()):(od/f'module-{i:02d}.o').write_bytes(data)
                receipt={'ok':True,'status':'actual_stable_module_link','build':r}
            receipt['translation_seconds']=trtime;receipt['total_seconds']=time.perf_counter()-start
            (out/f'build-{n:02d}.json').write_bytes(link.canon(receipt)+b'\n');results.append({'ok':receipt['ok'],'status':receipt['status'],'seconds':receipt['total_seconds']})
    print(json.dumps({'ok':all(x['ok']for x in results),'builds':results,'scope':'stable-ID native module reuse with actual read-only checked index loads; full new checked IR and original limits'}))
    return 0 if all(x['ok']for x in results)else 1
if __name__=='__main__':
    try:raise SystemExit(main())
    except (link.SharedNativeError,ValueError,KeyError,RuntimeError,OSError)as e:
        print(json.dumps({'ok':False,'code':getattr(e,'code','E_INPUT'),'error':str(e)}));raise SystemExit(1)
