"""Admission/profile adapter for the existing Project authority (not a store)."""
from __future__ import annotations
import copy,json,subprocess,sys,tempfile,uuid,os
from pathlib import Path
HERE=Path(__file__).resolve().parents[1];ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'bind-flat-authority-next/src'))
from relations import Project,Error,need,canon,sha,file_sha,at,semantic_nodes
sys.path.insert(0,str(ROOT/'bind-program-authority-bridge/src'))
import constraint_approval as approval
CORE=ROOT/'bind-unified-generics-next/build-combined/bind-core'
CORE_SHA='41cdf8fdfedb1267eda7953d8047ab46cb9082b59be3429c83dba10ee7903864'
PROFILE='bind-workspace-flat-revision-v1'
POLICY='bind-approved-flat-workspace-v1'
PIN_FIELDS={'store_id','revision','snapshot_sha256','source_sha256','source_schema'}
def pin(s):
    return {'store_id':s['store_id'],'revision':s['revision'],'snapshot_sha256':sha(s),'source_sha256':sha(s['source']),'source_schema':s['source']['schema']}
def source_profile(s):
    need(isinstance(s,dict) and type(s.get('schema')) is int and s['schema'] in (1,2),'E_PENDING','flat ordinary source schema1 or closed typed32 schema2 only')
    if s['schema']==2:
        need(set(s)=={'schema','entry','defs'} and isinstance(s['defs'],dict) and s.get('entry')in s['defs'],'E_PENDING','typed32 source must be closed and constraint-free; no graph guard/profile stripping or host imports')
        return {}
    need(set(s)<= {'schema','entry','defs','constraints'} and {'schema','entry','defs'}<=set(s),'E_PENDING','flat schema1 ordinary source only; no foreign/import/layout authority in this profile')
    need(isinstance(s['defs'],dict) and s.get('entry') in s['defs'],'E_SCHEMA','entry DefID missing')
    cs=s.get('constraints',{});need(isinstance(cs,dict),'E_SCHEMA','constraint map required')
    need(all(isinstance(r,dict) and r.get('boundary') in ('enter','return') for r in cs.values()),'E_PENDING','state/commit constraints require the actual cell registry and approval/write scope integration')
    return cs

class FlatPolicy:
    """Exact host-selected immutable policy; no source grant / reapproval API."""
    def __init__(self,doc,expected_sha):
        self.doc=copy.deepcopy(doc);self.hash=sha(self.doc)
        need(self.hash==expected_sha,'E_POLICY','host approved policy digest differs')
        need(set(doc)=={'schema','revision','ordinary_rule_pins','cases','provenance'} and doc['schema']==POLICY and type(doc['revision']) is int and doc['revision']>0,'E_POLICY','invalid host policy')
        need(isinstance(doc['provenance'],str) and bool(doc['provenance']),'E_POLICY','approval provenance required')
        m=doc['ordinary_rule_pins']
        need(m is None or (isinstance(m,dict) and m.get('schema')=='bind-approved-constraint-pins-v1' and isinstance(m.get('rules'),dict) and bool(m['rules'])),'E_POLICY','invalid independently pinned ordinary constraint manifest')
        if m is not None:
            for id,row in m['rules'].items():
                need(isinstance(row,dict) and isinstance(row.get('rule'),dict) and row['rule'].get('constraint_id')==id and sha(row['rule'])==row.get('rule_sha256'),'E_POLICY','approved rule identity or content pin differs')
        cases=doc['cases']
        need(isinstance(cases,list) and bool(cases) and len(cases)<=256,'E_POLICY','explicit bounded independent positive execution cases required')
        ids=set()
        for c in cases:
            need(isinstance(c,dict) and set(c)=={'id','entry','args','expected'} and isinstance(c['id'],str) and bool(c['id']) and c['id'] not in ids and isinstance(c['entry'],str) and bool(c['entry']) and isinstance(c['args'],dict),'E_POLICY','invalid independent case')
            ids.add(c['id'])
    def verify(self):need(sha(self.doc)==self.hash,'E_POLICY','independent approved policy changed')
    def impact(self,p):
        self.verify();m=self.doc['ordinary_rule_pins']
        if m is None:return {'schema':'bind-constraint-approval-impact-v1','candidate_source_sha256':p['source_sha256'],'rows':[{'constraint_id':i,'status':'local_unapproved_rule'}for i in sorted(p['rows'])],'pending_approval':False,'admission':'program-local constraints; no independent rule approval'}
        return approval.compare_approved(m,sha(m),p)

class FlatEngine:
    def __init__(self,policy,core,core_sha):
        self.policy=policy;self.core=Path(core).resolve();self.core_sha=core_sha
        self.components={'profile_adapter':Path(__file__).resolve(),'project_cas':Path(sys.modules['relations'].__file__).resolve(),'approval_projection':Path(approval.__file__).resolve(),'constraint_metadata':Path(sys.modules['constraint_view'].__file__).resolve()}
        self.pins={'core_sha256':core_sha,**{k:file_sha(p) for k,p in self.components.items()}}
        self.verify_pins()
    def verify_pins(self):
        self.policy.verify()
        need(self.core.is_file() and file_sha(self.core)==self.core_sha and all(file_sha(p)==self.pins[k] for k,p in self.components.items()),'E_ENGINE','trusted core/profile component changed; explicit migration/approval required')
    def call(self,source,revision,command,*,entry=None,args=None,require_ok=True):
        self.verify_pins();source_profile(source)
        with tempfile.TemporaryDirectory(prefix='flat-admission-',dir=HERE) as work:
            f=Path(work)/'source.json';f.write_bytes(canon(source));source_sha=sha(source)
            cmd=[str(self.core),command,str(f),'--expect-source-sha',source_sha,'--revision',str(revision)]
            if entry is not None:cmd+=['--entry',entry]
            if command=='run':
                a=Path(work)/'args.json';a.write_bytes(canon(args));cmd+=['--args-file',str(a),'--mode','interpreted','--budget','15000000']
            try:r=subprocess.run(cmd,capture_output=True,timeout=30)
            except subprocess.TimeoutExpired as e:raise Error('E_TIMEOUT','actual core deadline; no publish') from e
        self.verify_pins()
        need(len(r.stdout)<=64*1024**2,'E_RESOURCE','actual core response too large')
        x=json.loads(r.stdout)
        need(isinstance(x,dict) and type(x.get('ok')) is bool and (r.returncode==0)==x['ok'],'E_ENGINE','actual core response invalid')
        need(x.get('source_sha256')==source_sha and x.get('revision')==revision,'E_PIN','actual core not bound to candidate source/revision')
        if require_ok and not x['ok']:
            e=Error(x.get('code','E_ADMISSION'),x.get('message','actual core rejected candidate'));e.evidence={'candidate_source_sha256':source_sha,'actual_core':x};raise e
        if x['ok']:
            need(x.get('entry')==(entry or source['entry']),'E_PIN','actual core entry differs')
            need(x.get('effect_mask')==0 and x.get('requires_atomic') is False,'E_PENDING','only proved effect-free ordinary roots are admitted; no host/dynamic/state/atomic authority')
        return x
    def prepare(self,source,revision):
        bindings=source_profile(source)
        # Same checker lowers and validates the whole source. The selected
        # entry's effect evidence is exact, even if not a configured case.
        check=self.call(source,revision,'check')
        checked={'ok':True,'program':{'source_sha256':sha(source)},'engine':{'sha256':self.core_sha},'core':check}
        if source['schema']==2:
            need(self.policy.doc['ordinary_rule_pins'] is None,'E_RECONFIRM','schema2 has no admitted ordinary guard profile; never strip approved constraints')
            need(check.get('checked_ir_serializable') is True and check.get('independent_transport_verified') is True and isinstance(check.get('checked_ir_sha256'),str) and not check.get('constraints'),'E_PENDING','actual lossless typed32 checked IR admission required')
            proj={'source_sha256':sha(source),'engine_sha256':self.core_sha,'checked_receipt_sha256':sha(checked),'rows':{}}
        else:proj=approval.projection(source,checked)
        need(set(proj['rows'])==set(bindings),'E_PIN','checked constraint coverage differs')
        impact=self.policy.impact(proj)
        return {'check':check,'projection':proj,'impact':impact,'revision':revision,'source_sha256':sha(source)}
    def verify(self,source,prepared):
        rev=prepared['revision'];need(prepared['source_sha256']==sha(source),'E_PIN','actual candidate preparation differs')
        approval.require_approved(prepared['impact'])
        checked=prepared['check'];case_evidence=[];observed=set();rows=source_profile(source)
        expected_roots={c['entry'] for c in self.policy.doc['cases']}
        need(source['entry'] in expected_roots,'E_PENDING','entry requires an independently selected executable case')
        for c in self.policy.doc['cases']:
            need(c['entry'] in source['defs'],'E_RECONFIRM','approved case root removed')
            root_check=checked if c['entry']==source['entry'] else self.call(source,rev,'check',entry=c['entry'])
            need(canon(root_check.get('constraints',[]))==canon(checked.get('constraints',[])),'E_PIN','case root guard admission differs')
            run=self.call(source,rev,'run',entry=c['entry'],args=c['args'])
            need(canon(run.get('constraints',[]))==canon(checked.get('constraints',[])),'E_PIN','check and execution guard metadata differ')
            if source['schema']==2:
                need(run.get('checked_ir_serializable') is True and run.get('independent_transport_verified') is True and run.get('checked_ir_sha256')==root_check.get('checked_ir_sha256')==checked.get('checked_ir_sha256'),'E_PIN','actual typed32 execution differs from checked IR identity')
            if rows:
                rr=run.get('constraint_receipts')
                need(isinstance(rr,dict) and rr.get('active') is False and rr.get('omitted')==0 and type(rr.get('completed')) is int and rr['completed']==len(rr.get('rows',[])),'E_PENDING','complete actual guard execution receipt required')
                for r in rr['rows']:
                    id=r.get('id');need(id in rows and r.get('program_revision')==rev and r.get('revision')==rows[id]['revision'] and r.get('target')==rows[id]['target'] and r.get('predicate')==rows[id]['predicate'] and r.get('boundary')==rows[id]['boundary'] and r.get('status')=='passed','E_PIN','actual guard receipt differs from exact approved candidate')
                    observed.add(id)
            if canon(run.get('value'))!=canon(c['expected']):
                e=Error('E_VALIDATOR','independent case value differs: '+c['id']);e.evidence={'case':c['id'],'expected':c['expected'],'actual':run.get('value'),'candidate_source_sha256':sha(source),'core':run};raise e
            case_evidence.append({'id':c['id'],'entry':c['entry'],'args_sha256':sha(c['args']),'expected_sha256':sha(c['expected']),'actual_sha256':sha(run['value']),'actual':run})
        need(set(rows)==observed,'E_PENDING','one or more source constraints have no actual successful configured observation; this cannot be published as tested')
        self.verify_pins()
        return {'mode':'actual_constraint_aware_source_vm','status':'tested','program_sha':sha(source),'spec_sha':self.policy.hash,'pins':self.pins,'checked':checked,'projection':prepared['projection'],'approval_impact':prepared['impact'],'cases':case_evidence,'observed_guards':sorted(observed),'not_all_inputs_proved':True,
            'ordinary_constraints':{'schema':'bind-constraint-candidate-admission-v1','source_sha256':sha(source),'binding_sha256':sha(rows),'runtime_admission':'same_program_constraint_aware_runtime_and_required_execution_passed','checked':{'ok':True,'program':{'source_sha256':sha(source)},'engine':{'sha256':self.core_sha},'core':checked}}}

def replace_expr(source,req):
    # Only actual semantic expression positions inside an existing stable
    # definition. Array routes are revision-relative and hash-guarded.
    need(isinstance(req,dict) and set(req)=={'op','definition_id','relative_path','old_node_sha','value'} and req['op']=='replace_expr','E_EDIT','exact replace_expr request only; approval metadata is not editable')
    id=req['definition_id'];need(isinstance(id,str) and id in source['defs'],'E_REFERENCE','unknown stable DefID')
    route=req['relative_path'];need(isinstance(route,list) and 1<=len(route)<=192 and all(type(k) in (int,str) and (type(k)is str or k>=0) for k in route),'E_EDIT','invalid revision-relative expression route')
    fn=source['defs'][id]
    if source['schema']==2:
        # Reuse the existing common source projection, which already knows
        # exact typed operation/edge positions. No arbitrary JSON navigation.
        from experiments.object_view import semantic_nodes as common_nodes
        nodes=common_nodes(fn,strict=True)
    else:nodes=semantic_nodes(fn)
    actual=next((n for p,k,n in nodes if k=='expr' and list(p)==route),None)
    need(actual is not None and sha(actual)==req['old_node_sha'],'E_STALE','exact expression path/fingerprint changed')
    need(isinstance(req['value'],dict) and isinstance(req['value'].get('op'),str),'E_EDIT','ordinary Bind expression required')
    proposed=copy.deepcopy(source);parent=at(proposed['defs'][id],route[:-1]);parent[route[-1]]=copy.deepcopy(req['value'])
    return proposed,{'definition_id':id,'relative_path':route,'old_node_sha':sha(actual),'new_node_sha':sha(req['value'])}

class FlatProfile:
    def __init__(self,policy,core=CORE,core_sha=CORE_SHA):
        self.policy=policy;self.engine=FlatEngine(policy,core,core_sha)
    def source(self,s):return s['source']
    def snapshot(self,source,rev,id,parent,receipt,report):
        return {'schema':PROFILE,'store_id':id,'revision':rev,'parent':parent,'status':'unpublished_workspace','source':source,'approved_spec_sha':self.policy.hash,'engine_pins':self.engine.pins,'relation_report':report,'gate':receipt}
    def verify_snapshot(self,s):
        need(set(s)=={'schema','store_id','revision','parent','status','source','approved_spec_sha','engine_pins','relation_report','gate'} and s['schema']==PROFILE and s['status']=='unpublished_workspace','E_STORE','not a flat source profile')
        source=s['source'];source_profile(source);gate=s['gate']
        need(gate['status']=='tested' and gate['program_sha']==sha(source) and gate['spec_sha']==self.policy.hash and gate['pins']==self.engine.pins and gate['checked']['revision']==s['revision'] and gate['checked']['source_sha256']==sha(source) and set(gate['observed_guards'])==set(source.get('constraints',{})),'E_PIN','stored validation/source/revision pin differs')
    def initialize(self,source):
        prepared=self.engine.prepare(source,1)
        gate=self.engine.verify(source,prepared)
        return gate,{'state':'all_configured_gates_tested','approval_impact':prepared['impact']}
    def plan(self,old,req):
        b,change=replace_expr(old['source'],req)
        prepared=self.engine.prepare(b,old['revision']+1)
        p=prepared['projection']
        status='needs_reapproval' if prepared['impact']['pending_approval'] else 'checked_candidate_execution_pending'
        report={'schema':'bind-flat-preview-v1','program':pin(old),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':old['revision']+1,
                'change':change,'approval_impact':prepared['impact'],'checked_receipt_sha256':sha(prepared['check']),
                'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':status,
                'affected_constraints':[{'constraint_id':k,'predicate_dependencies':r['predicate_dependencies'],'target_dependencies':r['observed_implementation_dependencies']} for k,r in sorted(p['rows'].items()) if req['definition_id'] in {d['def_id'] for d in r['predicate_dependencies']+r['observed_implementation_dependencies']}],
                'runtime_cases':'not_run_in_preview'}
        report['preview_token']=None if prepared['impact']['pending_approval'] else sha(report)
        return b,prepared,report
    def require_ready(self,report,token):
        approval.require_approved(report['approval_impact'])
        need(isinstance(token,str) and token==report['preview_token'],'E_STALE','candidate preview token differs')
    def validate(self,old,b,prepared,report):
        gate=self.engine.verify(b,prepared)
        # Explicitly consume the existing prepublication approval hook, with
        # real guarded execution and exact candidate evidence, not a faux flag.
        seal=approval.before_publish_approved_constraints(base_pin=pin(old),candidate_source=b,candidate_bindings=b.get('constraints',{}),gate=gate,approved_document=self.policy.doc,external_approved_sha256=self.policy.hash)
        return gate,{**report,'state':'all_configured_gates_tested','prepublication':seal}

def new_project(path,policy,profile,source):
    """Only explicit new workspace path; never a same-ID clone or overwrite."""
    path=Path(path)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_CLOEXEC,0o600);os.close(fd)
    p=Project(path,policy,profile)
    try:return p.init(source)
    finally:p.close()
