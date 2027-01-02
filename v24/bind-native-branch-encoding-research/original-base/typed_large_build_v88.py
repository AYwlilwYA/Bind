#!/usr/bin/env python3
"""V37 V33 ABI-compatible typed schema5 two-bank native AOT with frozen V37 join fix. Full separate checker.
Fresh matching C++ runtime objects, no old Value/Function layout or host grants.
"""
from __future__ import annotations
import argparse,copy,importlib.util,json,os,struct,subprocess,sys,tempfile,time
from pathlib import Path
# Fixed installed original compiler components; this version changes only runtime identity.
BASE_COMPONENT=Path(__file__).resolve().parent.parent/'bind-v37-restored-large-typed-native/component'
sys.path.insert(0,str(BASE_COMPONENT))
import module_build as V
import stable_module_build as S
import stable_encoder as E
import shared_link as link
import large_module_build as L
need=V.need;sha=V.sha
MAX_SOURCE=L.MAX_SOURCE;MAX_IR=L.MAX_IR;MAX_FUNCTIONS=L.MAX_FUNCTIONS;MAX_TOTAL_OPS=L.MAX_TOTAL_OPS;MAX_REGION_OPS=L.MAX_REGION_OPS
MAX_PARTITION_BYTES=L.MAX_PARTITION_BYTES;MAX_LINK_INPUT_BYTES=L.MAX_LINK_INPUT_BYTES;MAX_ELF_BYTES=L.MAX_ELF_BYTES
partitions=L.partitions
PROFILE='bounded-typed-v33-two-bank-v1'
MARKER='bind_host_large_typed_plan_ir_sha256'
V33_KIT_SHA='006d9265e158eac10e25f53b08e40972f52958bc3a86bde40cdca0756d9e9856'
PREVIOUS_KIT_SHA='a5a998406bde2bbc393c25295e775a0d91e8e85d7e36098819d62e4eab23c41f'
PREVIOUS_KIT='bind-native-v84-diagnostic-alloc-next/manifest.json'
PREVIOUS_VM='bind-native-v84-diagnostic-alloc-next/vm.o'
EFFECTIVE_KIT_SHA='2a1447139544aee16ab36afef1a720455165fd801ebcbc76dabf2cc3ea28fa61'
EFFECTIVE_KIT='bind-native-v88-primitive-scratch-next/manifest.json'
SPECIAL_VM='bind-native-v88-primitive-scratch-next/vm.o'
IMPLEMENTATION='typed-v88-primitive-scratch-v1'
V33_CORE='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
V33_EMITTER='294087944828383e43177b5ac0eab8dfe3e00d1eba1bc16b2ad370cf94b12819'
DRIVER='b67debba3501a47966dba276e6d847b4f695f05d253af4d30a90d0535e19c129'
COMPONENT_PINS={'direct_host.py': '294087944828383e43177b5ac0eab8dfe3e00d1eba1bc16b2ad370cf94b12819', 'large_module_build.py': 'd72b59834693d4203c93f8a18306267fee3a98a5409151972dc461c8d65b944d', 'stable_module_build.py': '42c68590048a4825495215fa41c6bd541935a6403b88e70f1a67699f57d4f332', 'stable_encoder.py': 'b2d82d67968245721852043e5c2bfd893720bea8dc93e7151668051997699f49', 'shared_link.py': '02910d40ee5646b56a7f4620dafb1d2f3e938541cf5b640d1d7ae58761ee4d4c', 'region_cache.py': 'd3b52c11066bd61cfcc1779a632e8c7dc9fc5288985e712ebc0589096d3c8599', 'module_build.py': '829138bf3502602dce1796b0ac3b041a2c7758d79a8054ddf07e07d4298bd5e5'}
def verify_components():
    here=BASE_COMPONENT
    need(all(link.file_sha(here/n)==h for n,h in COMPONENT_PINS.items()),'E_ENGINE','exact typed/old compiler component differs')
CPP_NAMES={'digest','digest_bridge','emit_v5','event_bridge','ffi','frontend','heap','java_provider','json','linker','load_v5','scheduler','selfhost_ir','stdlib_cpp_provider','value_ops','vm'}
C_NAMES={'c_provider','event_provider','stdlib_host','provider','sqlite_provider','sqlite_manifest'}
def path_for(root,typed,rel):
    p=typed/rel
    if not p.exists():p=root/rel
    need(not Path(rel).is_absolute()and p.is_file()and (p.resolve().is_relative_to(typed)or p.resolve().is_relative_to(root)),'E_ENGINE','exact runtime source path missing '+rel)
    return p
def verify_kit(root,typed):
    p=typed/'bind-native-v37-flow-fix-next/kit/manifest.json';need(link.file_sha(p)==V33_KIT_SHA,'E_ENGINE','exact V37 V33-ABI-compatible kit manifest differs')
    k=link.parse(p.read_bytes());need(k['schema']=='bind-public-shared-native-link-kit-v2' and k['core_sha256']==V33_CORE,'E_ENGINE','exact V37 independent checked runtime required')
    for rel,h in k['files'].items():need(link.file_sha(path_for(root,typed,rel))==h,'E_ENGINE','exact V33 kit file differs '+rel)
    for f,v in (k['toolchain']|k['system_link_inputs']).items():
        p=Path(f);need(p.is_file()and str(p.resolve())==v['resolved']and link.file_sha(p)==v['sha256'],'E_ENGINE','locked actual linker/toolchain input differs '+f)
    original=k
    p=path_for(root,typed,PREVIOUS_KIT);need(link.file_sha(p)==PREVIOUS_KIT_SHA,'E_ENGINE','exact previous V84 specialization manifest differs')
    previous=link.parse(p.read_bytes());want=copy.deepcopy(original)
    oldvm='bind-native-v33-typed-exits-runtime-kit/shared/vm.o'
    need(want['runtime_objects'].count(oldvm)==1,'E_ENGINE','original VM runtime identity differs')
    want['runtime_objects']=[PREVIOUS_VM if x==oldvm else x for x in want['runtime_objects']]
    for n in ('vm.o','vm.cpp','PATCH-vm-diagnostic-literal.diff'):
        rel='bind-native-v84-diagnostic-alloc-next/'+n
        want['files'][rel]=link.file_sha(path_for(root,typed,rel))
    want['runtime_specialization']=previous['runtime_specialization']
    need(previous==want and previous['runtime_specialization']['original_kit_sha256']==V33_KIT_SHA and previous['runtime_specialization']['original_vm_object_sha256']==original['files'][oldvm] and previous['runtime_specialization']['new_vm_object_sha256']==previous['files'][PREVIOUS_VM],'E_ENGINE','previous V84 may replace only the exact VM link object')
    for rel,h in previous['files'].items():need(link.file_sha(path_for(root,typed,rel))==h,'E_ENGINE','exact previous V84 kit file differs '+rel)
    p=path_for(root,typed,EFFECTIVE_KIT);need(link.file_sha(p)==EFFECTIVE_KIT_SHA,'E_ENGINE','exact current V88 specialization manifest differs')
    k=link.parse(p.read_bytes());want=copy.deepcopy(previous)
    need(want['runtime_objects'].count(PREVIOUS_VM)==1,'E_ENGINE','previous VM runtime identity differs')
    want['runtime_objects']=[SPECIAL_VM if x==PREVIOUS_VM else x for x in want['runtime_objects']]
    for n in ('vm.o','vm.cpp','PATCH-v87-primitive-argument-scratch.diff'):
        rel='bind-native-v88-primitive-scratch-next/'+n
        want['files'][rel]=link.file_sha(path_for(root,typed,rel))
    want['runtime_specialization']=k['runtime_specialization']
    need(k==want and k['runtime_specialization']['original_kit_sha256']==V33_KIT_SHA and k['runtime_specialization']['original_vm_object_sha256']==original['files'][oldvm] and k['runtime_specialization']['previous_kit_sha256']==PREVIOUS_KIT_SHA and k['runtime_specialization']['previous_vm_object_sha256']==previous['files'][PREVIOUS_VM] and k['runtime_specialization']['new_vm_object_sha256']==k['files'][SPECIAL_VM],'E_ENGINE','current specialization may replace only the previous exact VM link object')
    for rel,h in k['files'].items():need(link.file_sha(path_for(root,typed,rel))==h,'E_ENGINE','exact effective kit input differs '+rel)
    return k
def fresh_runtime(root,typed,kit,build):
    core=build/'bind-core-typed-exits';driver=build/'host_driver.o'
    need(link.file_sha(core)==V33_CORE and link.file_sha(driver)==DRIVER,'E_ENGINE','fresh exact rebuilt V33 core/new typed driver differ')
    objects=[];seen=set();cseen=set()
    for rel in kit['runtime_objects']:
        n=Path(rel).stem
        if n in CPP_NAMES:
            need((rel.startswith('bind-native-v33-typed-exits-runtime-kit/shared/') or rel=='bind-native-v37-flow-fix-runtime-kit/shared/load_v5.o' or rel==SPECIAL_VM),'E_ENGINE','old C++ layout object forbidden')
            p=build/(n+'.o');seen.add(n)
        else:
            need(n in C_NAMES,'E_ENGINE','unknown runtime object input');p=path_for(root,typed,rel);cseen.add(n)
        need(link.file_sha(p)==kit['files'][rel],'E_ENGINE','fresh ABI runtime object differs '+rel);objects.append(p)
    need(seen==CPP_NAMES and cseen==C_NAMES,'E_ENGINE','runtime TU coverage differs')
    return core,driver,objects
def load_v33_emitter(root):
    here=BASE_COMPONENT;emitter=here/'direct_host.py';need(link.file_sha(emitter)==V33_EMITTER,'E_ENGINE','exact V33 direct machine emitter differs')
    sys.path.insert(0,str(root/'bind-freestanding-i386-probe/src'))
    # Existing V34 region algorithm imports exact V33 emitter; V33 historical
    # code loop is unchanged (only small-profile typed-exit admission changed).
    spec=importlib.util.spec_from_file_location('direct_host',emitter);old=importlib.util.module_from_spec(spec);sys.modules['direct_host']=old;spec.loader.exec_module(old)
    spec=importlib.util.spec_from_file_location('_typed33_regions',here/'region_cache.py');rc=importlib.util.module_from_spec(spec);spec.loader.exec_module(rc)
    need(rc.old is old,'E_ENGINE','wrong actual emitter ABI')
    return rc

def validate_typed(old,ir):
    need(set(ir)==S.SCHEMA5 and ir['schema']==5 and ir['source_schema']==1 and ir['imports']==[]and ir['constraints']==[]and ir['atomic_regions']==[],'E_SCOPE','large typed profile requires exact pure ordinary schema5, no imports/guards/atomic')
    fs=ir['functions'];need(0<len(fs)<=MAX_FUNCTIONS and sum(len(f['code'])for f in fs)<=MAX_TOTAL_OPS,'E_RESOURCE','typed large function/operation bound')
    need(len(link.canon(ir))<=MAX_IR,'E_RESOURCE','typed large checked IR byte bound')
    need([f['index']for f in fs]==list(range(len(fs)))and type(ir['entry'])is int and 0<=ir['entry']<len(fs),'E_PIN','actual checked dense function table differs')
    ids=[f['id']for f in fs];need(len(set(ids))==len(ids)and len({E.region_symbol(i)for i in ids})==len(ids),'E_PIN','unique checked stable DefID required')
    width=old.v5_native_width_requirements(fs);need(width is not None,'E_SCOPE','V33 native typed value shape unsupported')
    allowed=(old.OPS-{'closure','invoke','foreign_call'})|{'variant','match'}|(old.WIDTH_OPS if width else set())
    forbidden=old.ASYNC_PRIMS|old.STATE_PRIMS|{'alloc','read','write','context_id'}
    for f in fs:
        exits=f['exits'];returns=f['returns'];typed=len(exits)>=2 and isinstance(returns,dict)and set(returns)=={'sum'}and sorted(returns['sum'])==exits
        need(f['effect_mask']==0 and f['may_pause']is False and f['requires_atomic']is False and(exits==['value']or typed),'E_SCOPE','large typed exact complete ordinary exit table or pure value required')
        code=f['code'];need(0<len(code)<=MAX_REGION_OPS and [i['pc']for i in code]==list(range(len(code))),'E_RESOURCE','typed region PC/operation bound')
        for i in code:
            op=i['op'];need(op in allowed,'E_SCOPE','typed pure opcode denied '+op)
            if op=='prim':need(type(i['a'])is int and 0<=i['a']<len(old.PRIMS)and old.PRIMS[i['a']]==i['primitive']and i['primitive']not in forbidden,'E_SCOPE','typed pure primitive denied')
            if op=='call':need(type(i['a'])is int and 0<=i['a']<len(fs),'E_PIN','checked typed call target outside Program')
            if op=='match':
                targets=[a['target_pc']for a in i['arms']]
                need(bool(targets)and targets==sorted(set(targets))and all(i['pc']<n<i['a']<=len(code)for n in targets),'E_PIN','typed native match local target witness invalid')
    if len(fs)<=old.MAX_FUNCTIONS and sum(len(f['code'])for f in fs)<=old.MAX_OPS and len(link.canon(ir))<=old.MAX_IR_BYTES:old.validate(ir)
class TypedObjects(S.StableObjects):
    def dispatch(self,ir):
        text=bytearray();rel=[]
        for f in ir['functions']:
            text.extend(bytes.fromhex('4881fe')+struct.pack('<I',f['index'])+bytes.fromhex('0f84'))
            rel.append((len(text),E.region_symbol(f['id']),4));text.extend(bytes(4))
        text.extend(bytes.fromhex('41544989fc4c89e7e8'));rel.append((len(text),'bind_host_invalid',4));text.extend(bytes.fromhex('00000000415cc3'))
        raw=link.canon(ir);h=link.digest(raw).encode();ro=bytearray(raw+b'\0'+h+b'\0');rd=[('bind_host_ir',0,len(raw)+1),('bind_host_ir_sha256',len(raw)+1,len(h)+1)]
        if self.old.v5_width_ir(ir):rd.append(('bind_host_width_plan_ir_sha256',len(ro),65));ro.extend(h+b'\0')
        rd.append((MARKER,len(ro),65));ro.extend(h+b'\0')
        while len(ro)%4:ro.append(0)
        for f in ir['functions']:rd.append((E.index_symbol(f['id']),len(ro),4));ro.extend(struct.pack('<I',f['index']))
        self.last_dispatch=(bytes(text),rel);return E.elf_part(text,[('bind_host_dispatch',0,len(text))],rel,ro,rd)
    def generate(self,source,ir):
        validate_typed(self.old,ir);fs=ir['functions'];ids=[f['id']for f in fs];gates=self.old.gates_for(ir)
        need(gates==self.old.V5_GATES+(('integer_site',)if self.old.v5_width_ir(ir)else()),'E_SCOPE','typed profile only exact V33 pure/width gate table')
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
        need(size==65 and im.bytes_at(addr,size,'data')==h.encode()+b'\0','E_LINK','typed large profile marker differs')
        audit['typed_large_profile_marker_sha256']=h;return audit

def build(root,typed,kit,mods,source,ir,tr,core,driver,runtime,work):
    timers={}
    def timed(k,f):
        t=time.perf_counter()
        try:return f()
        finally:timers[k]=time.perf_counter()-t
    need(timed('verify_v33_kit_before',lambda:verify_kit(root,typed))==kit,'E_ENGINE','exact V33 kit differs')
    ip=work/'checked-ir.json';raw=link.canon(ir);ip.write_bytes(raw);h=link.digest(raw)
    need(tr['source_sha256']==sha(source)and tr['checked_ir_sha256']==h and tr.get('independent_transport_verified')is True,'E_PIN','actual fresh checked source/IR differs')
    q,_=timed('independent_full_check_ir',lambda:link.call([core,'check-ir',ip,'--expect-ir-sha',h],work,'E_TARGET_UNSUPPORTED'))
    independent=link.parse(q);need(independent.get('ok')is True and independent.get('independent_transport_verified')is True and independent.get('checked_ir_sha256')==h and independent.get('checked_ir_raw_sha256')==h,'E_PIN','actual full independent typed IR reload differs')
    dispatch,objects,rows=timed('partition_object_generation',lambda:mods.generate(source,ir))
    dp=work/'dispatch.o';dp.write_bytes(dispatch);paths=[]
    for i,(_,d)in enumerate(objects.items()):
        p=work/f'partition-{i:02d}.o';p.write_bytes(d);paths.append(p)
    exe=work/'program.elf';arc=path_for(root,typed,kit['archive']);need(kit['link_tail']==['-ldl'],'E_ENGINE','exact V33 link tail required')
    argv=[kit['compiler'],*kit['flags'],'-o',exe,driver,dp,*paths,*runtime,arc,*kit['link_tail']]
    rawtrace,_=timed('link_new_typed_profile',lambda:link.call(argv,work,'E_LINK'));trace=rawtrace.decode().splitlines()
    expected=[driver.resolve(),dp.resolve(),*[p.resolve()for p in paths],*[p.resolve()for p in runtime],arc.resolve()]
    actual=[];systems=set()
    for line in trace:
        p=Path(line.strip())
        if p.resolve()in expected:actual.append(p.resolve())
        else:need(str(p)in kit['system_link_inputs'],'E_ENGINE','unlocked actual typed link input');systems.add(str(p))
    need(actual==expected and systems==set(kit['system_link_inputs']),'E_PIN','actual fresh V33 object link input order/set differs')
    binary=exe.read_bytes();need(len(binary)<=MAX_ELF_BYTES,'E_RESOURCE','typed large bounded executable bytes')
    audit=timed('linked_image_audit',lambda:mods.audit(binary,ir))
    need(timed('verify_v33_kit_after',lambda:verify_kit(root,typed))==kit and fresh_runtime(root,typed,kit,driver.parent)==(core,driver,runtime)and link.file_sha(ip)==h and link.file_sha(dp)==link.digest(dispatch)and all(link.file_sha(p)==r['object_sha256']for p,r in zip(paths,rows)),'E_PIN','actual checked typed linkage changed')
    return binary,{'schema':'bind-large-typed-compatible-v37-native-v1','profile':PROFILE,'source_sha256':sha(source),'checked_ir_sha256':h,'checked_ir_bytes':len(raw),'function_count':len(ir['functions']),'instructions':sum(len(f['code'])for f in ir['functions']),'partition_count':len(rows),'partitions':rows,'partition_hits':sum(r['hit']for r in rows),'encoded_regions':sum(r['encoded_regions']for r in rows),'reused_regions':sum(r['reused_regions']for r in rows),'exact_compat_v37_kit_sha256':V33_KIT_SHA,'effective_native_runtime_kit_sha256':EFFECTIVE_KIT_SHA,'native_runtime_implementation':IMPLEMENTATION,'fresh_new_driver_sha256':DRIVER,'fresh_v33_abi_compatible_runtime_sha256':{p.name:link.file_sha(p)for p in runtime if p.stem in CPP_NAMES},'independent_check':independent,'actual_link_input_trace':trace,'linked_image_audit':audit,'typed_exit_functions':[f['id']for f in ir['functions']if len(f['exits'])>1],'managed_width':mods.old.v5_width_ir(ir),'executable_sha256':link.digest(binary),'timings':timers,'old_public_guard_unchanged':True,'no_interpreted_native_fallback':True},dispatch,objects

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--release-root',type=Path,required=True);p.add_argument('--typed-delta',type=Path,required=True);p.add_argument('--fresh-runtime-build',type=Path,required=True);p.add_argument('--source',type=Path,action='append',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    verify_components();self_pin=link.file_sha(__file__)
    root=a.release_root.resolve();typed=a.typed_delta.resolve();runtime_build=a.fresh_runtime_build.resolve();kit=verify_kit(root,typed);core,driver,runtime=fresh_runtime(root,typed,kit,runtime_build)
    rc=load_v33_emitter(root);env={'target':PROFILE,'core_sha256':V33_CORE,'exact_compat_v37_kit_sha256':V33_KIT_SHA,'effective_native_runtime_kit_sha256':EFFECTIVE_KIT_SHA,'native_runtime_implementation':IMPLEMENTATION,'fresh_driver_sha256':DRIVER,'emitter_sha256':V33_EMITTER,'runtime_sha256':{str(x):link.file_sha(x)for x in runtime},'toolchain':kit['toolchain'],'system_link_inputs':kit['system_link_inputs'],'link_flags':kit['flags'],'compiler_component_sha256':self_pin,'compiler_dependency_pins':COMPONENT_PINS,'schema':'pure ordinary verified typed schema5'}
    mods=TypedObjects(rc,kit,env)
    need(1<=len(a.source)<=4,'E_RESOURCE','bounded one to four sources');out=a.output.absolute();need(not os.path.lexists(out)and out.parent.is_dir(),'E_OUTPUT','new output directory required');out.mkdir();results=[]
    for j,path in enumerate(a.source):
        start=time.perf_counter();target=out/f'build-{j:02d}.elf'
        try:
            source=V.read(path);need(len(link.canon(source))<=MAX_SOURCE and V.bundle_eligible(source)and all(not m.get('imports')for p in source['packages']for m in [p,*p.get('modules',{}).values()]),'E_SCOPE','exact ordinary typed bundle, no source host imports')
            with tempfile.TemporaryDirectory(prefix='bind-v36-typed-aot-')as td:
                work=Path(td);p=work/'source.json';p.write_bytes(link.canon(source));t=time.perf_counter()
                q=subprocess.run([core,'translate',p,'--expect-source-sha',sha(source)],capture_output=True,timeout=120);trtime=time.perf_counter()-t
                need(len(q.stdout)<=MAX_IR+2*1024*1024,'E_RESOURCE','actual typed translation response bound');tr=link.parse(q.stdout)
                need(q.returncode==0 and tr.get('ok')is True and tr.get('checked_ir_serializable')is True and tr.get('independent_transport_verified')is True and isinstance(tr.get('ir'),dict),tr.get('code','E_SCOPE'),'actual V37 compatible whole source rejection: '+str(tr.get('message','no checked IR')))
                binary,r,disp,objects=build(root,typed,kit,mods,source,tr['ir'],tr,core,driver,runtime,work)
                verify_components();need(link.file_sha(__file__)==self_pin,'E_ENGINE','typed compiler component changed during build')
                with target.open('xb')as f:f.write(binary)
                target.chmod(0o755)
                if j==0:
                    od=out/'first-linked-partitions';od.mkdir();(od/'dispatch.o').write_bytes(disp)
                    for n,(_,d)in enumerate(objects.items()):(od/f'partition-{n:02d}.o').write_bytes(d)
                r['translation_seconds']=trtime;receipt={'ok':True,'status':'actual_large_typed_native_module_link','build':r}
        except (link.SharedNativeError,ValueError,KeyError,RuntimeError,OSError)as e:
            receipt={'ok':False,'status':'rejected_no_artifact','code':getattr(e,'code','E_INPUT'),'error':str(e)};need(not target.exists(),'E_PIN','rejected build must not have output')
        receipt['total_seconds']=time.perf_counter()-start;(out/f'build-{j:02d}.json').write_bytes(link.canon(receipt)+b'\n');results.append({'ok':receipt['ok'],'status':receipt['status'],'seconds':receipt['total_seconds']})
    print(json.dumps({'ok':all(x['ok']for x in results),'builds':results,'profile':PROFILE}))
    return 0 if all(x['ok']for x in results)else 1
if __name__=='__main__':
    try:raise SystemExit(main())
    except (link.SharedNativeError,ValueError,KeyError,RuntimeError,OSError)as e:
        print(json.dumps({'ok':False,'code':getattr(e,'code','E_INPUT'),'error':str(e)}));raise SystemExit(1)
