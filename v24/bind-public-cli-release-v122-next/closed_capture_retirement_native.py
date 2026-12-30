"""Trusted, proof-gated native link for exact local data root only.
This does not change the existing V37 public detached build guard.
"""
import json,os,sys,re,tempfile,shutil,subprocess,importlib.util
from pathlib import Path
from flat_profile import need,sha,canon,file_sha,Error
import standard_closed_capture_retirement_project as local
from standard_local_closed_project import BUDGET

ROOT=Path(local.direct.__file__).resolve().parent.parent
OLD='bind-native-v37-flow-fix-next/shared_native_compile.py'
OLD_SHA='f36983f4e02ec4b98d5c2abc9d96f34f24079b221ac94b8529f89c16710502b9'

def exact_helper():
    p=ROOT/OLD
    need(p.is_file() and file_sha(p)==OLD_SHA,'E_ENGINE','exact original V37 helper required')
    spec=importlib.util.spec_from_file_location('closed_data_v37_link_helpers',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m

WRAPPER=r'''// Trusted option boundary only, no Bind application computation.
#include <cstdio>
#include <cstring>
#include <string>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#include "ir.hpp"
#include "canonical_identity.hpp"
// Reuse exact linked runtime parser/identity serialization. The only
// local validation is the proof's concrete external data type/size domain.
static bool data_value(const bind::Json& x,const bind::Json& t,unsigned depth=0){
    if(depth>32)return false;
    if(t.is_text()){
        const auto& k=t.as_text();
        return k=="i64"?x.is_int():k=="bool"?x.is_bool():k=="unit"?x.is_null():k=="text"?x.is_text()&&x.as_text().size()<=65536:false;
    }
    if(!t.is_object()||t.as_object().size()!=1)return false;
    const auto& [k,v]=*t.as_object().begin();
    if(k=="list"){
        if(!x.is_array()||x.as_array().size()>16384)return false;
        for(const auto& i:x.as_array())if(!data_value(i,v,depth+1))return false;
        return true;
    }
    if(k=="record"){
        if(!v.is_object()||!x.is_object()||x.as_object().size()!=v.as_object().size())return false;
        for(const auto& [name,ty]:v.as_object())if(!x.contains(name)||!data_value(x.at(name),ty,depth+1))return false;
        return true;
    }
    return false;
}
static bool checked_arguments(std::string& raw){
    try{
        auto x=bind::parse(raw);auto schema=bind::parse(ROOT_TYPES);
        if(!x.is_object()||x.as_object().size()!=schema.as_object().size())return false;
        for(const auto& [name,ty]:schema.as_object())if(!x.contains(name)||!data_value(x.at(name),ty))return false;
        raw=bind::identity_dump(x,bind::IdentityProfile::PublicV1);
        return raw.size()<=1048576;
    }catch(...){return false;}
}
extern "C" int __real_main(int,char**);
extern "C" int __wrap_main(int n,char** a){
    bool args=false, revision=false, root=false, budget=false;
    int file_slot=-1,arg_slot=-1;
    for(int i=1;i<n;++i){
        const char* opt=a[i];
        if(i+1>=n) goto deny;
        const char* value=a[++i];
        if(!std::strcmp(opt,"--args")||!std::strcmp(opt,"--args-file")){
            if(args || std::strlen(value)>1048576)goto deny;
            args=true;arg_slot=i;if(!std::strcmp(opt,"--args-file"))file_slot=i;
        }else if(!std::strcmp(opt,"--entry")){
            if(root||std::strcmp(value,ROOT_ID))goto deny;
            root=true;
        }else if(!std::strcmp(opt,"--budget")){
            if(budget||std::strcmp(value,"15000000"))goto deny;
            budget=true;
        }else if(!std::strcmp(opt,"--revision")){
            if(revision||std::strcmp(value,ROOT_REVISION))goto deny;
            revision=true;
        }else goto deny;
    }
    // Always forward fixed default budget, regardless of old driver defaults.
    {
        char* v[16];if(n>9)goto deny;
        std::string snapshot;
        // No filesystem operation until every option was admitted. Explicit
        // caller argument file only, not a graph-supplied path/provider.
        if(file_slot>=0){
            // O_PATH does not activate devices/FIFOs. Verify exact regular
            // inode before opening a read descriptor to that pinned inode.
            int handle=open(a[file_slot],O_PATH|O_CLOEXEC|O_NOFOLLOW);
            if(handle<0)goto deny;
            struct stat opened{},first{},last{};
            if(fstat(handle,&opened)!=0 || !S_ISREG(opened.st_mode) || opened.st_size<0 || opened.st_size>1048576){close(handle);goto deny;}
            char fdpath[64];
            std::snprintf(fdpath,sizeof fdpath,"/proc/self/fd/%d",handle);
            int fd=open(fdpath,O_RDONLY|O_CLOEXEC|O_NONBLOCK);
            close(handle);
            if(fd<0)goto deny;
            bool good=fstat(fd,&first)==0 && S_ISREG(first.st_mode) && first.st_dev==opened.st_dev && first.st_ino==opened.st_ino && first.st_size==opened.st_size && first.st_ctim.tv_sec==opened.st_ctim.tv_sec && first.st_ctim.tv_nsec==opened.st_ctim.tv_nsec && first.st_mtim.tv_sec==opened.st_mtim.tv_sec && first.st_mtim.tv_nsec==opened.st_mtim.tv_nsec;
            char chunk[4096];
            while(good){
                ssize_t got=read(fd,chunk,sizeof chunk);
                if(got<0){good=false;break;}
                if(!got)break;
                if(snapshot.size()+got>1048576 || std::memchr(chunk,0,got)){good=false;break;}
                snapshot.append(chunk,got);
            }
            good=good && fstat(fd,&last)==0 && first.st_dev==last.st_dev && first.st_ino==last.st_ino && first.st_size==last.st_size && first.st_ctim.tv_sec==last.st_ctim.tv_sec && first.st_ctim.tv_nsec==last.st_ctim.tv_nsec && first.st_mtim.tv_sec==last.st_mtim.tv_sec && first.st_mtim.tv_nsec==last.st_mtim.tv_nsec && snapshot.size()==static_cast<size_t>(last.st_size);
            close(fd);
            if(!good)goto deny;
        }
        if(file_slot<0)snapshot=arg_slot>=0?a[arg_slot]:"{}";
        if(!checked_arguments(snapshot))goto type_deny;
        for(int i=0;i<n;++i)v[i]=a[i];
        if(arg_slot>=0){v[arg_slot-1]=const_cast<char*>("--args");v[arg_slot]=snapshot.data();}
        else {v[n++]=const_cast<char*>("--args");v[n++]=snapshot.data();}
        if(!budget){v[n++]=const_cast<char*>("--budget");v[n++]=const_cast<char*>("15000000");}
        if(!revision){v[n++]=const_cast<char*>("--revision");v[n++]=const_cast<char*>(ROOT_REVISION);}
        v[n++]=const_cast<char*>("--heap-objects");v[n++]=const_cast<char*>("65536");
        v[n]=nullptr;return __real_main(n,v);
    }
type_deny:
    std::fputs("{\"ok\":false,\"code\":\"E_TYPE\",\"message\":\"exact bounded concrete data arguments required\"}\n",stdout);
    return 1;
deny:
    std::fputs("{\"ok\":false,\"code\":\"E_SCOPE\",\"message\":\"exact local closed data root and bounded arguments only\"}\n",stdout);
    return 1;
}
'''

def build(eng,source,prepared,gate,work):
    # No user-provided IR/proof as authority; same actual fresh engine Gate.
    need(type(eng)is local.Engine and eng.pins.get('closed_capture_retirement_native_adapter')==file_sha(__file__) and gate==eng.verify(source,prepared),'E_GATE','actual fresh local closed data Gate required')
    old=exact_helper();kit=old.verify_kit(ROOT);p=prepared;ir=p['ir'];ih=sha(ir)
    need(eng.core_sha==old.EXACT_CORE==kit['core_sha256'] and p['proof']['checked_ir_sha256']==ih and ir['schema']==1 and p['proof']['root_effect_ceiling']==129 and len(canon(ir))<=1024*1024,'E_PIN','same proved bounded local checked schema1 transport')
    need(shutil.disk_usage(work).free>=75*1024**2,'E_RESOURCE','reserved workspace floor before native link')
    src=work/'ir.json';obj=work/'regions.o';em=work/'machine.json';exe=work/'native.elf';wrapper=work/'root_wrapper.cpp';wo=work/'root_wrapper.o'
    need(all(not f.exists()for f in (src,obj,em,exe,wrapper,wo)),'E_OUTPUT','new native scratch only')
    src.write_bytes(canon(ir))
    cp,_=old.call([eng.core,'check-ir',src,'--expect-ir-sha',ih,'--revision',str(p['revision'])],work,'E_TARGET_UNSUPPORTED')
    ic=old.parse(cp);need(ic==p['independent'],'E_PIN','exact freshly independently checked actual IR')
    script=('import sys,json,pathlib;sys.path.insert(0,sys.argv[1]);from direct_host import generate;'
            'p=pathlib.Path(sys.argv[2]);raw,obj,m=generate(json.loads(p.read_bytes()));'
            'assert raw==p.read_bytes();pathlib.Path(sys.argv[3]).write_bytes(obj);'
            'pathlib.Path(sys.argv[4]).write_text(json.dumps(m,sort_keys=True))')
    old.call([sys.executable,'-I','-B','-c',script,(ROOT/kit['emitter']).parent,src,obj,em],work,'E_TARGET_UNSUPPORTED')
    m=old.parse(em.read_bytes());machine=obj.read_bytes()
    need(len(machine)<=8*1024**2 and m['object_sha256']==file_sha(obj) and m['checked_ir_sha256']==ih and m['static_native_entries']==len(ir['functions']) and 'native_resource_plan_ir_sha256'not in m,'E_PIN','exact native table identity')
    old.elf_header(machine,1)
    root=p['proof']['root'];need(re.fullmatch(r'[A-Za-z0-9_.:@-]{1,256}',root)is not None,'E_SCOPE','bounded exact root wrapper identifier')
    need(type(p['revision'])is int and 1<=p['revision']<=2**31-1,'E_PIN','bounded exact accepted revision')
    wrapper.write_text('#define ROOT_REVISION '+json.dumps(str(p['revision']))+'\n#define ROOT_ID '+json.dumps(root)+'\n#define ROOT_TYPES '+json.dumps(canon(p['proof']['root_data_types']).decode('utf8'),ensure_ascii=False)+'\n'+WRAPPER)
    inc=ROOT/'bind-v37-restored-large-typed-native/source/include'
    headers={'ir.hpp':'8eb0296ecfa79261aeee3908bc4e764f32a6a9bdf89ca26e073b397c86176d98','canonical_identity.hpp':'6f6f7c70e331792c61e5dbb2cba15477c073d4aa6e6b57cc19e71f0836a8a890'}
    need(all(file_sha(inc/f)==h for f,h in headers.items()) and kit['files'].get('bind-native-v33-typed-exits-runtime-kit/shared/json.o')=='294f78c8c0a4163fbdee08d69277d054d89099ce07373efca89a266531c0edc1','E_ENGINE','exact existing runtime JSON parser and ABI headers')
    old.call([kit['compiler'],'-std=c++20','-O2','-fPIE','-I',inc,'-c',wrapper,'-o',wo],work,'E_LINK')
    old.elf_header(wo.read_bytes(),1)
    need(kit.get('link_tail')==['-ldl'],'E_ENGINE','unchanged exact link tail')
    linker=[kit['compiler'],*kit['flags'],'-Wl,--wrap=main','-o',exe,ROOT/kit['driver'],wo,obj,*[ROOT/f for f in kit['runtime_objects']],ROOT/kit['archive'],*kit['link_tail']]
    need(shutil.disk_usage(work).free>=70*1024**2,'E_RESOURCE','reserved floor before link')
    trace,stderr=old.call(linker,work,'E_LINK')
    expected=[(ROOT/kit['driver']).resolve(),wo.resolve(),obj.resolve(),*[(ROOT/f).resolve()for f in kit['runtime_objects']],(ROOT/kit['archive']).resolve()]
    found=[];systems=set()
    for line in trace.decode().splitlines():
        path=Path(line.strip())
        if path.resolve() in expected:found.append(path.resolve())
        else:
            need(str(path) in kit['system_link_inputs'],'E_ENGINE','unexpected actual linker input: '+str(path));systems.add(str(path))
    need(found==expected and systems==set(kit['system_link_inputs']),'E_PIN','exact actual linker input order/set')
    binary=exe.read_bytes();old.verify_pie(binary)
    need(old.verify_kit(ROOT)==kit and file_sha(eng.core)==eng.core_sha and file_sha(src)==ih and file_sha(obj)==m['object_sha256'],'E_PIN','native dependencies changed')
    need(shutil.disk_usage(work).free>=64*1024**2,'E_RESOURCE','workspace reserve')
    return exe,{'schema':'bind-local-closed-data-link-v1','actual_native_manifest':m,'checked_ir_sha256':ih,'actual_independent_check':ic,'proof_sha256':sha(p['proof']),'runtime_kit_sha256':old.KIT_SHA,'core_sha256':eng.core_sha,'typed_input_parser':'exact existing linked Json parser + PublicV1 identity + proof data shape','parser_header_sha256':headers,'root_wrapper_source_sha256':file_sha(wrapper),'root_wrapper_object_sha256':file_sha(wo),'actual_link_input_trace':trace.decode().splitlines(),'link_command':[str(x)for x in linker],'link_stderr':stderr.decode(),'artifact_sha256':file_sha(exe),'allowed_root':root,'no_interpreted_fallback':True}

def invoke(args,*,Workspace,exact_config,read_json,cli,publish_files):
    """Same current public project compile; all real cases before publish."""
    config=exact_config(args.workspace)
    need(config.get('local_closed_data_engine_sha256')==file_sha(local.__file__) and not getattr(args,'cache',False) and not getattr(args,'historical',False) and not getattr(args,'single_image',False),'E_SCOPE','current exact local closed data root only, no cache or historical compile')
    out=args.output.absolute();manifest=(args.manifest or Path(str(out)+'.manifest.json')).absolute()
    need(out.resolve()!=manifest.resolve() and not os.path.lexists(out) and not os.path.lexists(manifest) and out.parent.is_dir() and manifest.parent.is_dir(),'E_OUTPUT','new distinct ELF and manifest paths')
    ws=Workspace(config,write=False)
    cli=Path(cli).resolve();clih=file_sha(cli)
    try:
        need(type(ws.impl.profile)is local.Profile,'E_ENGINE','same exact local closed data profile')
        pp=read_json(args.pin);snap=ws.read(pp,False);eng=ws.impl.profile.engine
        source=snap['source'];prepared=eng.prepare(source,pp['revision'])
        need(getattr(args,'entry',None) in (None,prepared['proof']['root']),'E_SCOPE','exact closed data root only')
        gate=eng.verify(source,prepared)
        need(gate==snap['gate'],'E_GATE','fresh original independent gate differs')
        with tempfile.TemporaryDirectory(prefix='bind-local-closed-native-')as td:
            w=Path(td);elf,link=build(eng,source,prepared,gate,w);eh=file_sha(elf)
            cases=[]
            for j,c in enumerate(eng.policy.doc['cases']):
                a=w/f'case-{j}.json';a.write_bytes(canon(c['args']))
                z=subprocess.run([str(elf),'--args-file',str(a),'--entry',c['entry'],'--budget',BUDGET,'--revision',str(pp['revision'])],capture_output=True,timeout=120)
                n=json.loads(z.stdout);v=gate['cases'][j]['actual']
                need(z.returncode==0 and n.get('ok')is True and n.get('mode')=='native_direct_shared_activation' and n.get('requested_mode')=='native-required' and n.get('status')=='returned' and n.get('reason')=='value' and n.get('entry')==c['entry'] and n.get('revision')==pp['revision'] and n.get('checked_ir_sha256')==n.get('checked_ir_raw_sha256')==prepared['proof']['checked_ir_sha256'] and n.get('effect_mask')==129 and n.get('requires_atomic') is False and n.get('may_pause')is True and n.get('independent_transport_verified')is True and n.get('host_admission',{}).get('profiles')==[] and n.get('host_admission',{}).get('default_deny')is True and type(n.get('native_regions'))is int and n['native_regions']>0 and n.get('steps')==v['steps'] and n.get('managed_gc')==v['managed_gc'] and canon(n['value'])==canon(c['expected']) and file_sha(a)==sha(c['args']) and file_sha(elf)==eh,'E_GATE','actual native independent original case differs: '+c['id'])
                cases.append({'id':c['id'],'entry':c['entry'],'expected_sha256':sha(c['expected']),'args_sha256':sha(c['args']),'actual_sha256':sha(n['value']),'actual':n})
            need(ws.read(pp,False)==snap and file_sha(cli)==clih and file_sha(elf)==eh,'E_STALE','actual accepted source/target changed before publication')
            eng.verify_pins()
            data=elf.read_bytes();receipt={'schema':'bind-local-closed-data-workspace-native-v1','program':pp,'source_sha256':sha(source),'transport_source_sha256':prepared['proof']['transport_source_sha256'],'checked_ir_sha256':prepared['proof']['checked_ir_sha256'],'core_sha256':eng.core_sha,'approved_spec_sha256':eng.policy.hash,'stored_gate_sha256':sha(snap['gate']),'fresh_gate_sha256':sha(gate),'artifact_sha256':eh,'native_case_receipts':cases,'native_transport_manifest':link,'not_all_inputs_proved':True,'scope':'existing Bind 0.1 bounded closed local data with exact original independent gates; no external grant, no fallback, no editor migration'}
            r=canon(receipt)+b'\n'
            need(min(shutil.disk_usage(out.parent).free,shutil.disk_usage(manifest.parent).free)>=64*1024**2+len(data)+len(r),'E_RESOURCE','reserved publication floor')
            publish_files([(out,data,0o755),(manifest,r)])
            need(file_sha(out)==eh,'E_OUTPUT','published ELF matches actual verified result')
            return {'ok':True,'status':'compiled_local_closed_data_native','program':pp,'artifact':str(out),'artifact_sha256':eh,'manifest':str(manifest),'manifest_sha256':file_sha(manifest),'checked_ir_sha256':receipt['checked_ir_sha256'],'native_case_count':len(cases),'actual_wire_schema':1,'approved_spec_sha256':eng.policy.hash,'gate_cache_used':False},0
    finally:ws.close()
