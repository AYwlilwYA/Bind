#!/usr/bin/env python3
"""New explicit pure source-only package-region AMD64 link experiment.
Whole-source translation and independent IR reload still mandatory.
No external cache reads, no policy/limit changes, no default replacement.
"""
from __future__ import annotations
import argparse,collections,hashlib,importlib.util,json,os,stat,struct,subprocess,sys,tempfile,time
from pathlib import Path
import shared_link as link

PUBLIC_SHA='195ae8ec75d5cbe77f6529b3760b5d2745ee995c8b3e21628c20746837139025'
FROZEN_HELPER_SHA='aca478f5bfe962a700dc7596745abe34729aa6dfccd3274620139e27c2db15f1'
REGION_SHA='d3b52c11066bd61cfcc1779a632e8c7dc9fc5288985e712ebc0589096d3c8599'
LINK_SHA='02910d40ee5646b56a7f4620dafb1d2f3e938541cf5b640d1d7ae58761ee4d4c'
MAX_MODULE_CACHE=64
MAX_MODULE_BYTES=8*1024*1024

def need(x,code,msg):link.need(x,code,msg)
def sha(x):return link.digest(link.canon(x))
def read(path):
    fd=os.open(path,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        s=os.fstat(fd);need(stat.S_ISREG(s.st_mode) and s.st_size<=64*1024*1024,'E_RESOURCE','bounded ordinary source file required')
        with os.fdopen(fd,'rb',closefd=False) as f:b=f.read(64*1024*1024+1)
        need(len(b)<=64*1024*1024,'E_RESOURCE','source too large');return link.parse(b)
    finally:os.close(fd)

def elf_part(text,defs,relocs,ro=b'',rodefs=()):
    """ELF64 ET_REL, same AMD64 PLT32 gate relocation as frozen emitter.
    A module contains only region code, undefined fixed gates and a GNU-stack
    note. The single dispatcher object holds complete checked Program and
    relocations to global region symbols; no duplicate Program authority.
    """
    strings=bytearray(b'\0');symbols=bytearray(24);indices={}
    def sym(name,typ,section,at,size):
        need(name not in indices,'E_PIN','duplicate object symbol')
        offset=len(strings);strings.extend(name.encode()+b'\0')
        symbols.extend(struct.pack('<IBBHQQ',offset,0x10|typ,0,section,at,size))
        indices[name]=len(symbols)//24-1
    for n,at,size in defs:sym(n,2,1,at,size)
    for n,at,size in rodefs:sym(n,1,2,at,size)
    for n in sorted({n for _,n in relocs}):sym(n,2,0,0,0)
    text=bytearray(text)
    need(all(type(at)is int and 0<=at<=len(text)-4 for at,_ in relocs) and len({at for at,_ in relocs})==len(relocs),'E_PIN','invalid object relocations')
    for at,_ in relocs:text[at:at+4]=bytes(4)
    rel=b''.join(struct.pack('<QQq',at,(indices[n]<<32)|4,-4) for at,n in relocs)
    names=b'\0.text\0.rodata\0.rela.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0'
    sections=[('',0,0,b'',0,0,0,0),('.text',1,6,text,0,0,16,0),
      ('.rodata',1,2,ro,0,0,16,0),('.rela.text',4,0,rel,4,1,8,24),
      ('.symtab',2,0,symbols,5,1,8,24),('.strtab',3,0,strings,0,0,1,0),
      ('.shstrtab',3,0,names,0,0,1,0),('.note.GNU-stack',1,0,b'',0,0,1,0)]
    align=lambda n,a:(n+a-1)//a*a
    body=bytearray(64);headers=[]
    for name,typ,flags,data,li,info,al,ent in sections:
        if not typ:headers.append(bytes(64));continue
        at=align(len(body),al);body.extend(bytes(at-len(body)));body.extend(data)
        headers.append(struct.pack('<IIQQQQIIQQ',names.index(name.encode()+b'\0'),typ,flags,0,at,len(data),li,info,al,ent))
    shoff=align(len(body),8);body.extend(bytes(shoff-len(body)));body.extend(b''.join(headers))
    ident=b'\x7fELF'+bytes([2,1,1,0])+bytes(8)
    body[:64]=struct.pack('<16sHHIQQQIHHHHHH',ident,1,62,1,0,0,shoff,0,64,0,0,64,len(sections),6)
    return bytes(body)

def bundle_eligible(source):
    # Do not infer that an unrecognized declaration or metadata has no
    # guard/authorization semantics. Leave every such source to the old CLI.
    if not isinstance(source,dict) or set(source)!={'schema','entry','packages'} or source.get('schema')!='bind-bundle-v1':
        return False
    if not isinstance(source['packages'],list):
        return False
    for pkg in source['packages']:
        if not isinstance(pkg,dict) or not set(pkg)<={'id','version','exports','defs','modules','imports'}:
            return False
        ms=pkg.get('modules',{})
        if not isinstance(ms,dict) or any(not isinstance(m,dict) or not set(m)<={'defs','imports','exports'} for m in ms.values()):
            return False
    return True

def owners(source,ir):
    """Use actual declared exact bundle coordinates/definition IDs, not a
    filesystem path, namespace guess, or ordinal-based module ownership."""
    need(bundle_eligible(source),'E_SCOPE','explicit ordinary bundle source required')
    defs={}
    for pkg in source['packages']:
        coordinate=pkg['id']+'@'+pkg['version']
        need(not pkg.get('constraints'),'E_SCOPE','guarded package is outside module cache profile')
        for m in [pkg,*pkg.get('modules',{}).values()]:
            need(not m.get('constraints'),'E_SCOPE','guarded module is outside prototype')
            for id in m.get('defs',{}):
                q=coordinate+'::'+id
                need(q not in defs,'E_PIN','duplicate declared function identity')
                defs[q]=coordinate
    groups=collections.defaultdict(list)
    for f in ir['functions']:
        need(f['id'] in defs,'E_PIN','checked function lacks exact package owner')
        groups[defs[f['id']]].append(f['index'])
    return dict(sorted(groups.items()))

class ModuleObjects:
    def __init__(self,rc,kit,environment):
        self.rc=rc;self.old=rc.old;self.kit=kit;self.env=environment
        self.cache=collections.OrderedDict();self.bytes=0
    def module(self,ir,indices,gates):
        text=bytearray();defs=[];rel=[]
        for i in indices:
            while len(text)%16:text.append(0x90)
            start=len(text);body,relocs=self.rc.emit_fragment(ir,ir['functions'][i],gates)
            text.extend(body);defs.append((f'bind_host_region_{i}',start,len(body)))
            rel.extend((start+offset,'bind_host_'+gates[k]) for offset,k in relocs)
        return elf_part(text,defs,rel),[n for n,_,_ in defs]
    def dispatch(self,ir,gates):
        text=bytearray();rel=[]
        for f in ir['functions']:
            # Same dense-ID test as original; only branch target is now an
            # ordinary link-time relocation to a module-defined symbol.
            text.extend(bytes.fromhex('4881fe')+struct.pack('<I',f['index'])+bytes.fromhex('0f84'))
            rel.append((len(text),f"bind_host_region_{f['index']}"));text.extend(bytes(4))
        text.extend(bytes.fromhex('41544989fc4c89e7e8'))
        rel.append((len(text),'bind_host_invalid'));text.extend(bytes.fromhex('00000000415cc3'))
        raw=link.canon(ir);h=link.digest(raw).encode()
        ro=raw+b'\0'+h+b'\0';rd=[('bind_host_ir',0,len(raw)+1),('bind_host_ir_sha256',len(raw)+1,len(h)+1)]
        if self.old.v5_width_ir(ir):
            rd.append(('bind_host_width_plan_ir_sha256',len(ro),len(h)+1));ro+=h+b'\0'
        return elf_part(text,[('bind_host_dispatch',0,len(text))],rel,ro,rd)
    def generate(self,source,ir):
        need(self.rc.eligible(ir),'E_SCOPE','only pure direct module cache profile')
        self.old.validate(ir)
        need(len(link.canon(ir))<=self.old.MAX_IR_BYTES,'E_PIN','existing checked IR bound')
        fs=ir['functions'];groups=owners(source,ir);gates=self.old.gates_for(ir)
        hashes={f['index']:sha(f) for f in fs}
        deps={f['index']:{i['a'] for i in f['code'] if i['op']=='call'} for f in fs}
        need(all(all(type(j)is int and 0<=j<len(fs)for j in x)for x in deps.values()),'E_PIN','checked call target outside Program')
        context=sha({'global_checked_metadata':{k:v for k,v in ir.items() if k!='functions'},
                    'gate_ordinals':list(gates),'environment':self.env})
        objects={};rows=[]
        for pkg,indices in groups.items():
            seen=set();todo=indices.copy()
            while todo:
                i=todo.pop()
                if i in seen:continue
                seen.add(i);todo.extend(deps[i]-seen)
            key=sha({'context':context,'package_coordinate':pkg,'module_members':indices,
                     'transitive_checked_implementations':[(i,fs[i]['id'],hashes[i])for i in sorted(seen)]})
            hit=key in self.cache
            if hit:
                data,symbols=self.cache.pop(key);self.cache[key]=(data,symbols)
            else:
                data,symbols=self.module(ir,indices,gates);self.cache[key]=(data,symbols);self.bytes+=len(data)
                while len(self.cache)>MAX_MODULE_CACHE or self.bytes>MAX_MODULE_BYTES:
                    _,(d,_)=self.cache.popitem(last=False);self.bytes-=len(d)
            link.elf_header(data,1);objects[pkg]=data
            rows.append({'package':pkg,'key_sha256':key,'object_sha256':link.digest(data),'bytes':len(data),
                'hit':hit,'function_ids':[fs[i]['id']for i in indices],'region_symbols':symbols,
                'transitive_implementation_ids':[fs[i]['id']for i in sorted(seen)]})
        dispatch=self.dispatch(ir,gates);link.elf_header(dispatch,1)
        return dispatch,objects,rows

def load_components(root,cli):
    need(cli.is_relative_to(root) and link.file_sha(cli)==PUBLIC_SHA,'E_ENGINE','exact original public CLI required for fallback')
    here=Path(__file__).resolve().parent
    need(link.file_sha(here/'region_cache.py')==REGION_SHA and link.file_sha(link.__file__)==LINK_SHA,'E_ENGINE','prototype dependency changed')
    need(link.file_sha(root/'bind-native-v19-gc-resource-next/shared_native_compile.py')==FROZEN_HELPER_SHA,'E_ENGINE','frozen original link helper changed')
    kit=link.verify_kit(root);core=root/kit['core']
    need(link.file_sha(core)==kit['core_sha256']==link.EXACT_CORE,'E_ENGINE','exact core required')
    sys.path.insert(0,str((root/kit['emitter']).parent))
    spec=importlib.util.spec_from_file_location('_trusted_module_regions',here/'region_cache.py')
    rc=importlib.util.module_from_spec(spec);spec.loader.exec_module(rc)
    need(Path(rc.old.__file__).resolve()==(root/kit['emitter']).resolve() and link.file_sha(rc.old.__file__)==kit['files'][kit['emitter']],'E_ENGINE','actual frozen emitter differs')
    env={'module_tool_sha256':link.file_sha(__file__),'region_encoder_sha256':REGION_SHA,'checked_link_verifier_sha256':LINK_SHA,
         'fallback_public_sha256':PUBLIC_SHA,'kit_sha256':link.KIT_SHA,'core_sha256':link.EXACT_CORE,
         'original_driver_sha256':kit['files'][kit['driver']],'toolchain':kit['toolchain'],'system_link_inputs':kit['system_link_inputs'],
         'link_flags':kit['flags'],'target':'linux-amd64-module-region-object-v1','abi':kit['native_code_abi'],
         'approval_scope':'no stored workspace/constraints or host authority','python':sys.version}
    return kit,core,ModuleObjects(rc,kit,env)

def build(root,kit,core,modules,source,ir,translation,work):
    timers={}
    def timed(k,f):
        t=time.perf_counter()
        try:return f()
        finally:timers[k]=time.perf_counter()-t
    need(timed('verify_kit_before',lambda:link.verify_kit(root))==kit,'E_ENGINE','exact native kit differs')
    ip=work/'checked-ir.json';raw=link.canon(ir);ip.write_bytes(raw);h=link.digest(raw)
    need(len(raw)<=1024*1024 and translation['checked_ir_sha256']==h and translation['source_sha256']==sha(source) and
         translation.get('independent_transport_verified') is True,'E_PIN','exact checked IR admission required')
    p,_=timed('independent_check_ir',lambda:link.call([core,'check-ir',ip,'--expect-ir-sha',h],work,'E_TARGET_UNSUPPORTED'))
    independent=link.parse(p);need(independent.get('ok') is True and independent.get('independent_transport_verified') is True and
       independent.get('checked_ir_sha256')==h and independent.get('checked_ir_raw_sha256')==h,'E_PIN','actual independent IR reload differs')
    dispatch,objects,rows=timed('module_object_generation',lambda:modules.generate(source,ir))
    dispatch_path=work/'dispatch.o';dispatch_path.write_bytes(dispatch);paths=[]
    for i,(pkg,data) in enumerate(objects.items()):
        p=work/f'module-{i:02d}.o';p.write_bytes(data);paths.append(p)
    exe=work/'program.elf'
    need(kit.get('link_tail')==['-ldl'],'E_ENGINE','exact original link tail required')
    argv=[kit['compiler'],*kit['flags'],'-o',exe,root/kit['driver'],dispatch_path,*paths,
        *[root/f for f in kit['runtime_objects']],root/kit['archive'],*kit['link_tail']]
    trace,stderr=timed('link',lambda:link.call(argv,work,'E_LINK'))
    expected=[(root/kit['driver']).resolve(),dispatch_path.resolve(),*[p.resolve() for p in paths],
        *[(root/f).resolve()for f in kit['runtime_objects']],(root/kit['archive']).resolve()]
    found=[];systems=set()
    for line in trace.decode().splitlines():
        path=Path(line.strip())
        if path.resolve() in expected:found.append(path.resolve())
        else:need(str(path) in kit['system_link_inputs'],'E_ENGINE','unlocked actual system linker input');systems.add(str(path))
    need(found==expected and systems==set(kit['system_link_inputs']),'E_PIN','actual module link input order/set differs')
    binary=exe.read_bytes();link.verify_pie(binary)
    need(timed('verify_kit_after',lambda:link.verify_kit(root))==kit and link.file_sha(core)==kit['core_sha256'] and link.file_sha(ip)==h and
        link.file_sha(dispatch_path)==link.digest(dispatch) and all(link.file_sha(p)==m['object_sha256'] for p,m in zip(paths,rows)),
        'E_PIN','actual checked/native/module dependencies changed during link')
    return binary,{'schema':'bind-module-region-build-v1','source_sha256':sha(source),'checked_ir_sha256':h,'checked_ir_bytes':len(raw),
        'functions':len(ir['functions']),'instructions':sum(len(f['code'])for f in ir['functions']),
        'timings':timers,'modules':rows,'module_count':len(rows),'object_hits':sum(m['hit']for m in rows),
        'object_misses':sum(not m['hit']for m in rows),'dispatch_object_sha256':link.digest(dispatch),
        'independent_check':independent,'runtime_kit_sha256':link.KIT_SHA,'executable_sha256':link.digest(binary),
        'actual_link_input_trace':trace.decode().splitlines(),'link_stdout_scope':'exact driver, one dispatch object, one per-package object, original runtime objects/archive/system input set',
        'interpreter_fallback':False,'checked_existing_bounds_unchanged':True,
        'cache_scope':'trusted process-local freshly emitted module bytes; no persistent input cache or partial IR/check authority'},dispatch,objects

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--release-root',type=Path,required=True);p.add_argument('--public-cli',type=Path,required=True)
    p.add_argument('--source',type=Path,action='append',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();root=a.release_root.resolve();cli=a.public_cli.resolve()
    kit,core,modules=load_components(root,cli)
    need(1<=len(a.source)<=8,'E_RESOURCE','bounded one to eight revisions')
    out=a.output.absolute();need(not os.path.lexists(out) and out.parent.is_dir(),'E_OUTPUT','new output directory required');out.mkdir()
    results=[]
    for n,path in enumerate(a.source):
        start=time.perf_counter();s=read(path);h=sha(s)
        target=out/f'build-{n:02d}.elf'
        with tempfile.TemporaryDirectory(prefix='bind-module-build-')as tmp:
            work=Path(tmp);snapshot=work/'source.json';snapshot.write_bytes(link.canon(s))
            t=time.perf_counter();rp=subprocess.run([core,'translate',snapshot,'--expect-source-sha',h],capture_output=True,timeout=60)
            translation_seconds=time.perf_counter()-t;d=link.parse(rp.stdout);ir=d.get('ir')
            reason=None
            if rp.returncode or not d.get('ok') or not d.get('checked_ir_serializable') or not d.get('independent_transport_verified') or not isinstance(ir,dict):
                reason='actual source translation unavailable'
            elif not bundle_eligible(s) or not modules.rc.eligible(ir):
                reason='outside pure explicit bundle/module cache profile'
            elif len(link.canon(ir))>modules.old.MAX_IR_BYTES or len(ir['functions'])>modules.old.MAX_FUNCTIONS or sum(len(f['code'])for f in ir['functions'])>modules.old.MAX_OPS:
                reason='existing full native bound, original public CLI decides'
            if reason:
                need(link.file_sha(cli)==PUBLIC_SHA,'E_ENGINE','exact full fallback CLI differs')
                rp=subprocess.run([cli,'compile','--source',snapshot,'--target','x86_64','--emit','shared-native-executable','-o',target],
                    capture_output=True,timeout=120,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
                r=link.parse(rp.stdout);need(link.file_sha(cli)==PUBLIC_SHA,'E_ENGINE','full fallback CLI changed')
                receipt={'ok':rp.returncode==0 and r.get('ok') is True,'status':'original_full_compile_fallback','reason':reason,'receipt':r}
            else:
                binary,r,dispatch,objects=build(root,kit,core,modules,s,ir,d,work)
                with target.open('xb') as f:f.write(binary)
                target.chmod(0o755)
                # Retain the actual first-linked object artifacts as inspectable
                # evidence only. Subsequent modules always come from trusted
                # in-memory generation, never from these output files.
                if n==0:
                    od=out/'first-linked-objects';od.mkdir();(od/'dispatch.o').write_bytes(dispatch)
                    for i,(_,data) in enumerate(objects.items()):(od/f'module-{i:02d}.o').write_bytes(data)
                receipt={'ok':True,'status':'actual_module_link','build':r}
            receipt['translation_seconds']=translation_seconds;receipt['total_seconds']=time.perf_counter()-start
            (out/f'build-{n:02d}.json').write_bytes(link.canon(receipt)+b'\n')
            results.append({'ok':receipt['ok'],'status':receipt['status'],'seconds':receipt['total_seconds']})
    print(json.dumps({'ok':all(x['ok']for x in results),'builds':results,'scope':'explicit experimental pure bundle module artifacts; original caps, whole checked Program and no external cache reads'}))
    return 0 if all(x['ok']for x in results)else 1
if __name__=='__main__':
    try:raise SystemExit(main())
    except (link.SharedNativeError,ValueError,KeyError,RuntimeError,OSError)as e:
        print(json.dumps({'ok':False,'code':getattr(e,'code','E_INPUT'),'error':str(e)}));raise SystemExit(1)
