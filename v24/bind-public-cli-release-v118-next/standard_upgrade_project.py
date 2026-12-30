"""Versioned internal standard adapter with explicit lock revision support.
Original Project/CAS, old locked adapter and all history untouched.
"""
import copy,json,subprocess,tempfile
from pathlib import Path
from flat_profile import need,Error,sha,canon,file_sha,pin
import standard_locked_project as oldp
import standard_locked_import as locks
import standard_direct_large as direct
import standard_lock_upgrade as upgrade
PROFILE='standard-0.1-workbench-direct-large-lock-revision'
class Engine(oldp.Engine):
    def __init__(self,policy,core,core_sha,cli=None):
        super().__init__(policy,core,core_sha);self.cli=Path(cli or Path(__file__).resolve().parent/'bind').resolve();root=self.cli.parent.parent
        extras={'standard_upgrade_project':Path(__file__).resolve(),'standard_lock_upgrade':Path(upgrade.__file__).resolve(),'upgrade_native_helper':root/'bind-native-v37-flow-fix-next/shared_native_compile.py','upgrade_native_kit':root/'bind-native-v37-flow-fix-next/kit/manifest.json'}
        self.components.update(extras);self.pins.update({k:file_sha(v)for k,v in extras.items()});self.verify_pins()
    def native_gate(self,s,p,g,artifact=None):
        wire=self.lower(s);rev=p['revision'];ck=g['checked'];dig=ck['checked_ir_sha256'];tr=self.call(wire,rev,'translate');ir=tr['ir'];need(ir['schema']==5 and sha(ir)==dig and tr['checked_ir_sha256']==dig,'E_SCOPE','initial lock transaction native proof exact ordinary schema5 only')
        root=ck['entry'];need(all(c['entry']==root for c in self.policy.doc['cases']),'E_SCOPE','all independent cases evaluate same exact root')
        def actual(cmd):
            q=subprocess.run(list(map(str,cmd)),capture_output=True,timeout=180);x=json.loads(q.stdout)
            if q.returncode or not x.get('ok'):
                e=Error(x.get('code','E_ENGINE'),x.get('message',x.get('error','actual native/IR gate refused')));e.evidence=x;raise e
            return x
        with tempfile.TemporaryDirectory(prefix='standard-lock-native-gate-')as td:
            w=Path(td);source=w/'source.json';source.write_bytes(canon(wire));portable=w/'checked.json';portable.write_bytes(canon(ir));exe=w/'app.elf'
            check=actual([self.core,'check-ir',portable,'--expect-ir-sha',dig]);need(check['independent_transport_verified']and check['checked_ir_sha256']==dig,'E_PIN','actual detached independent checked transport')
            compiled=actual([self.cli,'compile','--source',source,'--core',self.core,'--core-sha256',self.core_sha,'--target','x86_64','--emit','shared-native-executable','--output',exe]);eh=file_sha(exe)
            need(exe.read_bytes()[:4]==b'\x7fELF'and compiled['executable_sha256']==eh and compiled['checked_ir_sha256']==dig and compiled['runtime_abi']['interpreter_fallback'] is False and compiled['runtime_abi']['build_time_grants']==[],'E_PIN','actual exact native artifact no fallback/grants')
            results=[]
            for i,c in enumerate(self.policy.doc['cases']):
                f=w/f'args-{i}.json';f.write_bytes(canon(c['args']));opts=['--args-file',f,'--budget',15000000,'--revision',rev]
                irrun=actual([self.core,'run-ir',portable,'--expect-ir-sha',dig,*opts]);native=actual([exe,*opts]);vm=g['cases'][i]['actual']
                need(native['native_regions']>0 and all(x['checked_ir_sha256']==dig and x['revision']==rev and x['independent_transport_verified']is True and x['value']==c['expected'] and x['steps']==vm['steps'] and x['effect_mask']==0 for x in (irrun,native,vm)),'E_VALIDATOR','independent IR/direct native diverges from original business case')
                results.append({'id':c['id'],'args_sha256':sha(c['args']),'expected_sha256':sha(c['expected']),'independent_ir':irrun,'native':native})
            if artifact is not None:
                a=Path(artifact);need(not a.exists(),'E_OUTPUT','new private native artifact staging');a.write_bytes(exe.read_bytes())
        self.verify_pins()
        return {'checked_ir':check,'compile':{k:v for k,v in compiled.items()if k not in ('executable','manifest','manifest_sha256')},'elf_sha256':eh,'cases':results,'build_time_grants':[]}
    def verify(self,s,p,artifact=None):
        g=super().verify(s,p);ev=self.native_gate(s,p,g,artifact=artifact);return {**g,'native_upgrade_gate':ev}
class Profile(oldp.LockedDirectProfile):
    def __init__(self,policy,core=direct.bn.CORE,core_sha=direct.bn.CORE_SHA,cli=None):
        self.policy=policy;self.engine=Engine(policy,core,core_sha,cli);self.initial_lock_provenance=None
    def initialize(self,s):
        need(s['types']=={}and s['role_scope']==[],'E_SCOPE','initial upgrade-capable ordinary pure scope only')
        g,r=super().initialize(s);return g,{**r,'lock_revision_origin_sha256':sha(r['library_lock_provenance']),'lock_revisions':[]}
    def verify_snapshot(self,s):
        super().verify_snapshot(s);r=s['relation_report'];history=r['lock_revisions'];need(type(history)is list and len(history)<256,'E_STORE','bounded explicit lock revision record')
        cur=r['lock_revision_origin_sha256'];lastrev=0
        for row in history:
            need(row['before_provenance_sha256']==cur and row['draft_sha256']==sha(row['draft'])and row['after_provenance_sha256']==row['draft']['candidate_lock_provenance_sha256'] and row['base_program']==row['draft']['base_program'] and row['base_program']['store_id']==s['store_id'] and lastrev<row['base_program']['revision']<s['revision'] and row['approved_spec_sha256']==self.policy.hash,'E_STORE','exact prior lock revision/approval chain')
            cur=row['after_provenance_sha256'];lastrev=row['base_program']['revision']
        need(cur==sha(r['library_lock_provenance']),'E_LIBRARY_LOCK','current lock does not derive from explicit formation/upgrade chain')
        g=s['gate'];ev=g['native_upgrade_gate'];dig=g['checked']['checked_ir_sha256'];need(ev['checked_ir']['checked_ir_sha256']==dig==ev['compile']['checked_ir_sha256']and ev['compile']['executable_sha256']==ev['elf_sha256']and ev['build_time_grants']==[] and len(ev['cases'])==len(self.policy.doc['cases']),'E_PIN','stored actual independent/native gate evidence')
        for c,n,v in zip(self.policy.doc['cases'],ev['cases'],g['cases']):
            need(c['id']==n['id']==v['id']and n['args_sha256']==sha(c['args'])and n['expected_sha256']==sha(c['expected']) and n['native']['native_regions']>0 and all(x['checked_ir_sha256']==dig and x['revision']==s['revision']and x['value']==c['expected'] and x['steps']==v['actual']['steps']and x['effect_mask']==0 for x in (n['independent_ir'],n['native'],v['actual'])),'E_PIN','stored native/IR actual original policy case evidence')
    def plan(self,s,req):
        prior=s['relation_report']
        if req.get('op')!='standard_lock_upgrade_v1':
            b,p,r=super().plan(s,req);need(b['types']=={}and b['role_scope']==[],'E_SCOPE','initial ordinary lock revision scope excludes roles');r.pop('preview_token',None);r.update(lock_revision_origin_sha256=prior['lock_revision_origin_sha256'],lock_revisions=copy.deepcopy(prior['lock_revisions']));r['preview_token']=sha(r);return b,p,r
        upgrade.exact(req,('op','design','draft_sha256'));b,nr,proof,draft=upgrade.design(s,req['design']);need(req['draft_sha256']==sha(draft),'E_STALE','exact displayed lock upgrade draft hash required')
        p=self.engine.prepare(b,s['revision']+1);lineage=copy.deepcopy(prior['lock_revisions']);lineage.append({'base_program':pin(s),'draft':draft,'draft_sha256':sha(draft),'before_provenance_sha256':sha(prior['library_lock_provenance']),'after_provenance_sha256':sha(proof),'approved_spec_sha256':self.policy.hash})
        # Store a digest and exact explicit mapping/audit, never a second
        # executable replacement package in the relation report.
        r={'schema':'bind-flat-preview-v1','editor_profile':direct.PROFILE,'program':pin(s),'request':{'op':'standard_lock_upgrade_v1','design_sha256':sha(req['design']),'draft_sha256':req['draft_sha256']},'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':draft,'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':nr,'library_lock_provenance':proof,'lock_revision_origin_sha256':prior['lock_revision_origin_sha256'],'lock_revisions':lineage};r['preview_token']=sha(r);return b,p,r
def query(s,req):
    if req.get('relation')=='standard-lock-upgrade-draft':
        direct.bn.exact(req,('relation','design'),('max_bytes',));_,_,_,draft=upgrade.design(s,req['design']);out={'ok':True,'program':pin(s),'draft':draft,'draft_sha256':sha(draft)};need(len(canon(out))+1<=req.get('max_bytes',65536),'E_BUDGET','bounded explicit lock upgrade draft');return out
    out=oldp.query(s,req)
    if req.get('relation')=='standard-project':out['lock_revision_origin_sha256']=s['relation_report']['lock_revision_origin_sha256'];out['lock_revision_count']=len(s['relation_report']['lock_revisions']);out['lock_revision_digests']=[r['draft_sha256']for r in s['relation_report']['lock_revisions']]
    need(len(canon(out))+1<=req.get('max_bytes',65536),'E_BUDGET','bounded exact lock revision projection');return out

def compile_authority(args,*,Workspace,exact_config,read_json,publish_files):
    config=exact_config(args.workspace);need(config['edit_profile']==PROFILE and args.pin is not None,'E_PIN','exact upgrade-capable authority')
    w=Workspace(config)
    try:
        current=read_json(args.pin);s=w.read(current,args.historical);eng=w.impl.profile.engine;need(type(w.impl.profile)is Profile,'E_ENGINE','actual same original lock revision Profile')
        p=eng.prepare(s['source'],s['revision'])
        with tempfile.TemporaryDirectory(prefix='standard-lock-publish-')as td:
            elf=Path(td)/'native.elf';g=eng.verify(s['source'],p,artifact=elf);need(sha(g)==sha(s['gate'])and w.read(current,args.historical)==s and file_sha(elf)==g['native_upgrade_gate']['elf_sha256'],'E_GATE','fresh exact original policy and real ELF evidence before publish')
            out=args.output.absolute();manifest=args.manifest.absolute()if args.manifest else Path(str(out)+'.manifest.json')
            receipt={'schema':'bind-standard-lock-revision-native-v1','program':current,'artifact_sha256':file_sha(elf),'checked_ir_sha256':g['checked']['checked_ir_sha256'],'approved_spec_sha256':eng.policy.hash,'fresh_gate_sha256':sha(g),'native_gate':g['native_upgrade_gate'],'actual_wire_schema':5,'grant_source':'none_from_library_lock','build_time_grants':[]}
            publish_files([(out,elf.read_bytes(),0o755),(manifest,canon(receipt)+b'\n')]);return {'ok':True,'program':current,'artifact':str(out),'artifact_sha256':receipt['artifact_sha256'],'manifest':str(manifest),'manifest_sha256':file_sha(manifest),'checked_ir_sha256':receipt['checked_ir_sha256'],'approved_spec_sha256':receipt['approved_spec_sha256'],'native_case_count':len(g['cases']),'actual_wire_schema':5},0
    finally:w.close()
