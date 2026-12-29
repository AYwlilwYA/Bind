#!/usr/bin/env python3
"""Explicit V35 bounded pure module AOT, not the frozen 64-entry public driver.
Full independent existing source checker and IR loader remain mandatory.
Partition native objects, exact stable DefID links, separate 2x64 native banks.
"""
from __future__ import annotations
import argparse,collections,copy,hashlib,json,os,shutil,struct,subprocess,tempfile,time
from pathlib import Path
import module_build as V
import stable_module_build as S
import stable_encoder as E
import shared_link as link
need=V.need;sha=V.sha
MAX_SOURCE=8*1024*1024
MAX_IR=4*1024*1024
MAX_FUNCTIONS=128
MAX_TOTAL_OPS=32768
MAX_REGION_OPS=4096
MAX_PARTITION_FUNCTIONS=32
MAX_PARTITION_OPS=4096
MAX_PARTITIONS=32
MAX_PARTITION_BYTES=1024*1024
MAX_LINK_INPUT_BYTES=16*1024*1024
MAX_ELF_BYTES=32*1024*1024
PROFILE='bounded-pure-two-bank-v1'
MARKER='bind_host_large_module_plan_ir_sha256'
COMPONENT_PINS={'build_large_driver.py': 'b81b2244a46139469c52297f7a20c554817a0212d2804b9a8da00423924e55fe', 'module_build.py': '829138bf3502602dce1796b0ac3b041a2c7758d79a8054ddf07e07d4298bd5e5', 'region_cache.py': 'd3b52c11066bd61cfcc1779a632e8c7dc9fc5288985e712ebc0589096d3c8599', 'shared_link.py': '02910d40ee5646b56a7f4620dafb1d2f3e938541cf5b640d1d7ae58761ee4d4c', 'stable_encoder.py': 'b2d82d67968245721852043e5c2bfd893720bea8dc93e7151668051997699f49', 'stable_module_build.py': '42c68590048a4825495215fa41c6bd541935a6403b88e70f1a67699f57d4f332'}
def verify_components():
    here=Path(__file__).resolve().parent
    need(all(link.file_sha(here/n)==h for n,h in COMPONENT_PINS.items()),'E_ENGINE','exact new and historical compiler component differs')
def validate_large(old,ir):
    """New restrictive native *capability* admission, after actual whole IR.
    Not a replacement source/type checker. Original runtime guard remains
    independent and its 64-entry profile is unchanged.
    """
    need(set(ir)==S.SCHEMA1 and ir['schema']==1 and ir['imports']==[],'E_SCOPE','large profile only exact lossless ordinary schema1 no imports')
    fs=ir['functions'];need(isinstance(fs,list)and 0<len(fs)<=MAX_FUNCTIONS,'E_RESOURCE','new explicit bounded function banks exhausted')
    need(sum(len(f['code'])for f in fs)<=MAX_TOTAL_OPS,'E_RESOURCE','new explicit total operation bound')
    need(len(link.canon(ir))<=MAX_IR,'E_RESOURCE','new explicit checked IR byte bound')
    need([f['index']for f in fs]==list(range(len(fs)))and type(ir['entry'])is int and 0<=ir['entry']<len(fs),'E_PIN','checked actual dense table invalid')
    ids=[f['id']for f in fs];need(len(set(ids))==len(ids)and len({E.region_symbol(i)for i in ids})==len(ids),'E_PIN','unique stable DefID required')
    allowed=old.OPS-{'closure','invoke','foreign_call'}
    forbidden=old.ASYNC_PRIMS|old.STATE_PRIMS|{'alloc','read','write','context_id'}
    for f in fs:
        need(f['requires_atomic']is False and f['may_pause']is False and f['effect_mask']==0 and f['exits']==['value'],'E_SCOPE','large profile requires pure non-pausing ordinary values')
        code=f['code'];need(0<len(code)<=MAX_REGION_OPS and [i['pc']for i in code]==list(range(len(code))),'E_RESOURCE','new explicit individual region bound or PC table')
        for i in code:
            op=i['op'];need(op in allowed,'E_SCOPE','large pure opcode unsupported: '+op)
            if op=='call':need(type(i['a'])is int and 0<=i['a']<len(fs),'E_PIN','checked static call outside whole Program')
            if op=='prim':need(type(i['a'])is int and 0<=i['a']<len(old.PRIMS)and old.PRIMS[i['a']]==i['primitive']and i['primitive']not in forbidden,'E_SCOPE','large pure primitive denied')
    # When this scope fits original bounds, explicitly verify original
    # admission too. Never change old constants or try old resolver for
    # over-limit code; new actual driver has independent restrictive gate.
    if len(fs)<=old.MAX_FUNCTIONS and sum(len(f['code'])for f in fs)<=old.MAX_OPS and len(link.canon(ir))<=old.MAX_IR_BYTES:old.validate(ir)
def partitions(s,ir):
    fs=ir['functions'];groups=V.owners(s,ir);out=[]
    for pkg,indices in groups.items():
        chunk=[];ops=0;part=0
        for i in sorted(indices,key=lambda i:fs[i]['id']):
            k=len(fs[i]['code']);need(k<=MAX_PARTITION_OPS,'E_RESOURCE','one checked region exceeds partition resource bound')
            if chunk and (len(chunk)==MAX_PARTITION_FUNCTIONS or ops+k>MAX_PARTITION_OPS):
                out.append((pkg,part,chunk,ops));part+=1;chunk=[];ops=0
            chunk.append(i);ops+=k
        if chunk:out.append((pkg,part,chunk,ops))
    need(0<len(out)<=MAX_PARTITIONS and sorted(i for _,_,xs,_ in out for i in xs)==list(range(len(fs))),'E_RESOURCE','partition count bound or exact checked coverage failed')
    return out
class LargeObjects(S.StableObjects):
    def dispatch(self,ir):
        text=bytearray();rel=[]
        for f in ir['functions']:
            text.extend(bytes.fromhex('4881fe')+struct.pack('<I',f['index'])+bytes.fromhex('0f84'))
            rel.append((len(text),E.region_symbol(f['id']),4));text.extend(bytes(4))
        text.extend(bytes.fromhex('41544989fc4c89e7e8'));rel.append((len(text),'bind_host_invalid',4));text.extend(bytes.fromhex('00000000415cc3'))
        raw=link.canon(ir);h=link.digest(raw).encode()
        ro=bytearray(raw+b'\0'+h+b'\0');rd=[('bind_host_ir',0,len(raw)+1),('bind_host_ir_sha256',len(raw)+1,len(h)+1)]
        rd.append((MARKER,len(ro),65));ro.extend(h+b'\0')
        while len(ro)%4:ro.append(0)
        for f in ir['functions']:
            rd.append((E.index_symbol(f['id']),len(ro),4));ro.extend(struct.pack('<I',f['index']))
        self.last_dispatch=(bytes(text),rel)
        return E.elf_part(text,[('bind_host_dispatch',0,len(text))],rel,ro,rd)
    def generate(self,source,ir):
        validate_large(self.old,ir);fs=ir['functions'];ids=[f['id']for f in fs];gates=self.old.gates_for(ir)
        need(gates==self.old.GATES,'E_SCOPE','large profile only original pure gate table')
        hashes={f['id']:sha(S.descriptor(f,ids))for f in fs};deps={f['id']:{ids[k['a']]for k in f['code']if k['op']=='call'}for f in fs}
        meta={k:v for k,v in ir.items()if k not in ('functions','entry')};meta['entry_definition_id']=ids[ir['entry']]
        context=sha({'global_checked_metadata':meta,'gate_ordinals':list(gates),'environment':self.env})
        def closure(members):
            seen=set();todo=list(members)
            while todo:
                q=todo.pop()
                if q in seen:continue
                seen.add(q);todo.extend(deps[q]-seen)
            return seen
        keys={q:sha({'context':context,'stable_definition':q,'transitive_checked_implementations':[(r,hashes[r])for r in sorted(closure([q]))]})for q in ids}
        objects={};rows=[];self.last_regions={}
        for pkg,part,indices,ops in partitions(source,ir):
            member_ids=[ids[i]for i in indices];seen=closure(member_ids);name=pkg+'#partition-'+str(part)
            key=sha({'context':context,'declared_package_coordinate':pkg,'partition_members':member_ids,'transitive_checked_implementations':[(q,hashes[q])for q in sorted(seen)]})
            hit=key in self.cache
            if hit:data,symbols,regions=self.cache.pop(key);self.cache[key]=(data,symbols,regions);encoded=0
            else:
                data,symbols,regions,encoded=self.module(ir,indices,gates,keys);self.cache[key]=(data,symbols,regions);self.bytes+=len(data)+sum(len(r['text'])for r in regions.values())
                while len(self.cache)>V.MAX_MODULE_CACHE or self.bytes>V.MAX_MODULE_BYTES:
                    _,(d,_,rr)=self.cache.popitem(last=False);self.bytes-=len(d)+sum(len(x['text'])for x in rr.values())
            link.elf_header(data,1);need(len(data)<=MAX_PARTITION_BYTES and not set(self.last_regions)&set(regions),'E_RESOURCE','native partition byte bound/duplicate region')
            self.last_regions.update(regions);objects[name]=data
            rows.append({'partition':name,'declared_package':pkg,'partition_index':part,'functions':len(indices),'instructions':ops,'key_sha256':key,'object_sha256':link.digest(data),'bytes':len(data),'hit':hit,'function_ids':member_ids,'region_symbols':symbols,'transitive_implementation_ids':sorted(seen),'encoded_regions':encoded,'reused_regions':len(regions)-encoded})
        need(len(self.last_regions)==len(fs),'E_PIN','complete generated checked functions required')
        dispatch=self.dispatch(ir);need(sum(len(d)for d in objects.values())+len(dispatch)<=MAX_LINK_INPUT_BYTES,'E_RESOURCE','combined new machine-object budget')
        return dispatch,objects,rows
    def audit(self,binary,ir):
        audit=super().audit(binary,ir);im=S.Image(binary);addr,size=im.symbol(MARKER);h=link.digest(link.canon(ir))
        need(size==65 and im.bytes_at(addr,size,'data')==h.encode()+b'\0','E_LINK','explicit new profile marker differs')
        audit['large_profile_marker_sha256']=h;return audit

def build(root,kit,mods,source,ir,tr,driver,driver_sha,work):
    timers={}
    def timed(k,f):
        t=time.perf_counter()
        try:return f()
        finally:timers[k]=time.perf_counter()-t
    core=root/kit['core'];need(timed('verify_original_kit_before',lambda:link.verify_kit(root))==kit and link.file_sha(driver)==driver_sha,'E_ENGINE','exact original kit or new private driver differs')
    ip=work/'checked-ir.json';raw=link.canon(ir);ip.write_bytes(raw);h=link.digest(raw)
    need(tr['source_sha256']==sha(source)and tr['checked_ir_sha256']==h and tr.get('independent_transport_verified')is True,'E_PIN','actual new full translation pin differs')
    p,_=timed('independent_full_check_ir',lambda:link.call([core,'check-ir',ip,'--expect-ir-sha',h],work,'E_TARGET_UNSUPPORTED'))
    i=link.parse(p);need(i.get('ok')is True and i.get('independent_transport_verified')is True and i.get('checked_ir_sha256')==h and i.get('checked_ir_raw_sha256')==h,'E_PIN','actual independent full checked IR differs')
    dispatch,objects,rows=timed('partition_object_generation',lambda:mods.generate(source,ir))
    dp=work/'dispatch.o';dp.write_bytes(dispatch);paths=[]
    for j,(_,obj)in enumerate(objects.items()):
        p=work/f'partition-{j:02d}.o';p.write_bytes(obj);paths.append(p)
    exe=work/'program.elf';need(kit['link_tail']==['-ldl'],'E_ENGINE','exact original linker flags/tail required')
    argv=[kit['compiler'],*kit['flags'],'-o',exe,driver,dp,*paths,*[root/f for f in kit['runtime_objects']],root/kit['archive'],*kit['link_tail']]
    rawtrace,_=timed('link_new_profile',lambda:link.call(argv,work,'E_LINK'));trace=rawtrace.decode().splitlines()
    expected=[driver.resolve(),dp.resolve(),*[p.resolve()for p in paths],*[(root/f).resolve()for f in kit['runtime_objects']],(root/kit['archive']).resolve()]
    found=[];systems=set()
    for line in trace:
        p=Path(line.strip())
        if p.resolve()in expected:found.append(p.resolve())
        else:need(str(p)in kit['system_link_inputs'],'E_ENGINE','unlocked system link input');systems.add(str(p))
    need(found==expected and systems==set(kit['system_link_inputs']),'E_PIN','new driver/partition/old runtime link order/set differs')
    binary=exe.read_bytes();need(len(binary)<=MAX_ELF_BYTES,'E_RESOURCE','new bounded executable bytes')
    audit=timed('linked_image_audit',lambda:mods.audit(binary,ir))
    need(timed('verify_original_kit_after',lambda:link.verify_kit(root))==kit and link.file_sha(driver)==driver_sha and link.file_sha(ip)==h and link.file_sha(dp)==link.digest(dispatch)and all(link.file_sha(p)==r['object_sha256']for p,r in zip(paths,rows)),'E_PIN','actual checked native linkage inputs changed')
    return binary,{'schema':'bind-large-bounded-pure-module-v1','profile':PROFILE,'source_sha256':sha(source),'checked_ir_sha256':h,'checked_ir_bytes':len(raw),'function_count':len(ir['functions']),'instructions':sum(len(f['code'])for f in ir['functions']),'partition_count':len(rows),'partitions':rows,'partition_hits':sum(r['hit']for r in rows),'encoded_regions':sum(r['encoded_regions']for r in rows),'reused_regions':sum(r['reused_regions']for r in rows),'original_kit_sha256':link.KIT_SHA,'new_driver_sha256':driver_sha,'independent_check':i,'actual_link_input_trace':trace,'linked_image_audit':audit,'executable_sha256':link.digest(binary),'timings':timers,'old_public_guard_unchanged':True,'no_interpreted_native_fallback':True},dispatch,objects

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--release-root',type=Path,required=True);p.add_argument('--source',type=Path,action='append',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    verify_components();self_pin=link.file_sha(__file__)
    root=a.release_root.resolve();cli=root/'bind-public-cli-release-v26-next/bind';kit,core,base=V.load_components(root,cli)
    need(1<=len(a.source)<=4,'E_RESOURCE','bounded one to four sources')
    out=a.output.absolute();need(not os.path.lexists(out)and out.parent.is_dir(),'E_OUTPUT','new output directory required');out.mkdir()
    import build_large_driver as D
    results=[]
    with tempfile.TemporaryDirectory(prefix='bind-large-profile-driver-')as td:
        driver,manifest=D.build_driver(root,kit,Path(td));driver_sha=manifest['driver_sha256']
        (out/'driver-build.json').write_bytes(link.canon(manifest)+b'\n')
        env={**base.env,'target':PROFILE,'new_large_driver_sha256':driver_sha,'actual_driver_source_manifest_sha256':sha(manifest['source_sha256']),'profile_component_sha256':self_pin,'profile_dependency_pins':COMPONENT_PINS}
        mods=LargeObjects(base.rc,kit,env)
        for n,path in enumerate(a.source):
            start=time.perf_counter();target=out/f'build-{n:02d}.elf'
            try:
                s=V.read(path);need(len(link.canon(s))<=MAX_SOURCE and V.bundle_eligible(s),'E_SCOPE','new pure profile ordinary exact bounded bundle source only')
                need(all(not m.get('imports')for pkg in s['packages']for m in [pkg,*pkg.get('modules',{}).values()]),'E_SCOPE','large pure profile denies all source-declared host imports')
                with tempfile.TemporaryDirectory(prefix='bind-large-profile-build-')as tmp:
                    work=Path(tmp);src=work/'source.json';src.write_bytes(link.canon(s));t=time.perf_counter()
                    rp=subprocess.run([core,'translate',src,'--expect-source-sha',sha(s)],capture_output=True,timeout=120)
                    trans=time.perf_counter()-t;need(len(rp.stdout)<=MAX_IR+2*1024*1024,'E_RESOURCE','checked translation response exceeded bound')
                    tr=link.parse(rp.stdout)
                    need(rp.returncode==0 and tr.get('ok')is True and tr.get('independent_transport_verified')is True and tr.get('checked_ir_serializable')is True and isinstance(tr.get('ir'),dict),tr.get('code','E_SCOPE'),'actual whole source checker rejected: '+str(tr.get('message','no independent checked transport')))
                    binary,r,disp,objects=build(root,kit,mods,s,tr['ir'],tr,driver,driver_sha,work)
                    verify_components();need(link.file_sha(__file__)==self_pin,'E_ENGINE','new compiler components changed during build')
                    with target.open('xb')as f:f.write(binary)
                    target.chmod(0o755)
                    if n==0:
                        od=out/'first-linked-partitions';od.mkdir();(od/'dispatch.o').write_bytes(disp)
                        for j,(_,data)in enumerate(objects.items()):(od/f'partition-{j:02d}.o').write_bytes(data)
                    r['translation_seconds']=trans
                    receipt={'ok':True,'status':'actual_large_native_module_link','build':r}
            except (link.SharedNativeError,ValueError,KeyError,OSError,RuntimeError)as e:
                receipt={'ok':False,'status':'rejected_no_artifact','code':getattr(e,'code','E_INPUT'),'error':str(e)}
                need(not target.exists(),'E_PIN','rejected build must have no output')
            receipt['total_seconds']=time.perf_counter()-start
            (out/f'build-{n:02d}.json').write_bytes(link.canon(receipt)+b'\n');results.append({'ok':receipt['ok'],'status':receipt['status'],'seconds':receipt['total_seconds']})
    print(json.dumps({'ok':all(x['ok']for x in results),'builds':results,'profile':PROFILE}))
    return 0 if all(x['ok']for x in results)else 1
if __name__=='__main__':
    try:raise SystemExit(main())
    except (link.SharedNativeError,ValueError,RuntimeError,KeyError,OSError)as e:
        print(json.dumps({'ok':False,'code':getattr(e,'code','E_INPUT'),'error':str(e)}));raise SystemExit(1)
