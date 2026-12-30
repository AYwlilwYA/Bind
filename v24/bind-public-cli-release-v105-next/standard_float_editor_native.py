"""Exact accepted Bind 0.1 pure Float native build. Original all-case Gate."""
from pathlib import Path
import json,os,sys,subprocess,tempfile,shutil
from flat_profile import need,sha,canon,file_sha,Error
import standard_float_project as f
import standard_float_editor_project as e

def invoke(args,*,Workspace,exact_config,read_json,cli,publish_files):
    c=exact_config(args.workspace)
    need(c['core_sha256']==f.CORE_SHA and c['writable'] and c.get(e.FIELD)==file_sha(e.__file__) and not args.historical and not getattr(args,'cache',False)and not getattr(args,'single_image',False),'E_SCOPE','exact fresh accepted Float root; no history/cache/single-image alias')
    out=args.output.absolute();manifest=(args.manifest or Path(str(out)+'.manifest.json')).absolute()
    need(out.resolve()!=manifest.resolve() and not os.path.lexists(out)and not os.path.lexists(manifest)and out.parent.is_dir()and manifest.parent.is_dir(),'E_OUTPUT','new distinct ELF and manifest')
    ws=Workspace(c,write=False);clih=file_sha(cli)
    try:
        pp=read_json(args.pin);snap=ws.read(pp,False);eng=ws.impl.engine
        need(type(ws.impl.profile)in (e.Profile,e.LockedProfile) and type(eng)is e.Engine,'E_ENGINE','same accepted actual Float implementation')
        s=snap['source'];p=eng.prepare(s,pp['revision']);gate=eng.verify(s,p)
        need(gate==snap['gate']and getattr(args,'entry',None)in (None,p['root']),'E_GATE','fresh original approved Float Gate and root')
        with tempfile.TemporaryDirectory(prefix='bind-ordinary-float-native-')as td:
            w=Path(td);ip=w/'checked-ir.json';ip.write_bytes(canon(p['ir']))
            env={k:v for k,v in os.environ.items()if k not in ('PYTHONPATH','PYTHONHOME','PYTHONSTARTUP')};env.update(PYTHONNOUSERSITE='1',PYTHONDONTWRITEBYTECODE='1')
            z=subprocess.run([sys.executable,'-I','-B',str(e.BUILDER),str(ip),td,f.MANIFEST_SHA,p['root'],str(pp['revision'])],capture_output=True,timeout=180,env=env)
            r=json.loads(z.stdout);need(z.returncode==0 and r.get('ok')is True,r.get('code','E_LINK'),r.get('message','actual Float native link refused'))
            link=r['receipt'];elf=w/'program.elf';eh=file_sha(elf);ih=p['projection']['checked_ir_sha256']
            need(link['artifact_sha256']==eh and link['checked_ir_sha256']==ih and link['actual_independent_check']==p['independent'] and link['compiler_core_sha256']==eng.core_sha and link['root']==p['root'] and link['revision']==pp['revision'],'E_PIN','same actual independent Float link')
            cases=[]
            for j,case in enumerate(eng.policy.doc['cases']):
                a=w/f'case-{j}.json';a.write_bytes(canon(case['args']))
                q=subprocess.run([str(elf),'--args-file',str(a),'--entry',p['root'],'--revision',str(pp['revision']),'--budget',f.BUDGET],capture_output=True,timeout=120)
                n=json.loads(q.stdout);v=gate['cases'][j]['actual']
                need(q.returncode==0 and n.get('ok')is True and n.get('mode')=='native_direct_shared_activation' and n.get('requested_mode')=='native-required' and n.get('status')=='returned' and n.get('native_float_plan')=='same_shared_checked_float_kernel_v1'and n.get('reason')=='value' and n.get('entry')==p['root'] and n.get('revision')==pp['revision'] and n.get('checked_ir_sha256')==n.get('checked_ir_raw_sha256')==ih and n.get('effect_mask')==0 and n.get('requires_atomic')is False and n.get('may_pause')is False and n.get('independent_transport_verified')is True and n.get('host_admission',{}).get('profiles')==[] and n.get('host_admission',{}).get('default_deny')is True and type(n.get('native_regions'))is int and n['native_regions']>0 and n['steps']==v['steps'] and n['peak_frames']==v['peak_frames'] and canon(n['value'])==canon(case['expected']) and file_sha(a)==sha(case['args']) and file_sha(elf)==eh,'E_GATE','actual native independent Float case differs: '+case['id'])
                cases.append({'id':case['id'],'entry':p['root'],'args_sha256':sha(case['args']),'expected_sha256':sha(case['expected']),'actual_sha256':sha(n['value']),'actual':n})
            need(ws.read(pp,False)==snap and file_sha(cli)==clih and file_sha(elf)==eh,'E_STALE','authority or native artifact changed before publication')
            eng.verify_pins();f.runtime_manifest();data=elf.read_bytes()
            receipt={'schema':'bind-ordinary-pure-float-workspace-native-v1','program':pp,'source_sha256':sha(s),'transport_source_sha256':sha(p['transport']),'checked_ir_sha256':ih,'core_sha256':eng.core_sha,'approved_spec_sha256':eng.policy.hash,'stored_gate_sha256':sha(snap['gate']),'fresh_gate_sha256':sha(gate),'artifact_sha256':eh,'native_case_receipts':cases,'native_transport_manifest':link,'not_all_inputs_proved':True,'scope':'ordinary pure Float single accepted Bind 0.1 root, exact policy/lock, no host, no fallback'}
            raw=canon(receipt)+b'\n';need(min(shutil.disk_usage(out.parent).free,shutil.disk_usage(manifest.parent).free)>=64*1024**2+len(data)+len(raw),'E_RESOURCE','reserved output floor')
            publish_files([(out,data,0o755),(manifest,raw)]);need(file_sha(out)==eh,'E_OUTPUT','actual verified ELF published')
            return {'ok':True,'status':'compiled_ordinary_pure_float_native','program':pp,'artifact':str(out),'artifact_sha256':eh,'manifest':str(manifest),'manifest_sha256':file_sha(manifest),'checked_ir_sha256':ih,'native_case_count':len(cases),'actual_wire_schema':5,'approved_spec_sha256':eng.policy.hash,'gate_cache_used':False},0
    finally:ws.close()
