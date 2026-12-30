"""Explicit bundle semantic-editor profile over the existing Project CAS.
Only the original source bodies are writable; source adapters return live node
views inside the private candidate. Historical legacy snapshots remain exact.
"""
from __future__ import annotations
import copy,os,uuid,hashlib,json
from pathlib import Path
import relations as R
from relations import Error,need,sha,canon,at,semantic_nodes,target_q
from authority import ProgramAuthority,program_pin,same_pin
import semantic_edit_next as editor
from semantic_edit import registry
PROFILE='bundle-semantic-v1'

def file_sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def components():
    h=Path(__file__).resolve().parent
    files=[Path(__file__),h/'semantic_edit_next.py',h/'semantic_edit.py',Path(R.__file__).resolve()]
    return {p.name:file_sha(p)for p in files}
def editor_sha():return sha(components())
def canonical_source(s):
    # These are the exact bytes Project._publish stores. Map key insertion
    # order is not a source semantic; ordered argument/body arrays remain.
    out=json.loads(canon(s));need(sha(out)==sha(s),'E_STORE','canonical source identity differs');return out
def relationship(s):return R.relations(canonical_source(s))


class BundleSource:
    def origins(self,s):return R.locate(s)
    def definitions(self,s):return {q:at(s,o['path'])for q,o in self.origins(s).items()if o['section']=='defs'}
    def entry(self,s):
        e=s['entry'];return e['package']+'@'+e['version']+'::'+e['def']
    def target(self,s,f,n):return target_q(self.origins(s)[f],n['target'])
    def set_target(self,s,f,n,t):
        origins=self.origins(s);a,b=origins[f],origins[t]
        if (a['package'],a['version'])==(b['package'],b['version']):n['target']=b['definition'];return
        pkg=at(s,b['path'][:2])
        need(b['definition']in pkg['exports'],'E_REFERENCE','cross-package target is not exported')
        n['target']={'package':b['package'],'version':b['version'],'def':b['definition']}
    def insert(self,s,f,v,placement):
        need(isinstance(placement,dict)and set(placement)=={'package','version','module'}and all(isinstance(placement[k],str)for k in ('package','version')) and (placement['module']is None or isinstance(placement['module'],str)),'E_EDIT','explicit existing package/version/module placement required')
        prefix=placement['package']+'@'+placement['version']+'::'
        need(f.startswith(prefix)and len(f)>len(prefix),'E_EDIT','stable DefID differs from placement')
        local=f[len(prefix):];need('::'not in local and f not in self.origins(s),'E_ID','source identity already allocated')
        matches=[p for p in s['packages']if p['id']==placement['package']and p['version']==placement['version']]
        need(len(matches)==1,'E_REFERENCE','exact existing package/version required')
        pkg=matches[0];m=placement['module']
        if m is not None:need(m in pkg.get('modules',{}),'E_REFERENCE','exact existing module required')
        block=pkg if m is None else pkg['modules'][m]
        block.setdefault('defs',{})[local]=copy.deepcopy(v)
    def remove(self,s,f):
        o=self.origins(s)[f];p=o['path'];pkg=at(s,p[:2])
        need(o['definition']not in pkg['exports'],'E_RECONFIRM','export removal requires separate explicit package-release review')
        del at(s,p[:-1])[p[-1]]
    def guard_refs(self,s,f):return [] # existing independently pinned policy.impact handles boundary/closure below.
    def signature_references(self,s):
        r=relationship(s)
        known=[{'definition_id':c['from'],'relative_path':c['relative_path'],'target':c['to'],'op':'call','old_node_sha':c['node_sha'],'port_order':c['eval_order']}for c in r['calls']]
        return known,r['unknown']+r['unresolved']
    semantic_nodes=staticmethod(semantic_nodes)
    def source_profile(self,s):
        need(isinstance(s,dict)and s.get('schema')=='bind-bundle-v1','E_SCOPE','ordinary bundle only')
        relationship(s) # actual semantic walker, not a new checker
    def replace_expr(self,s,q,p,v):
        parent=at(self.definitions(s)[q],p[:-1]);parent[p[-1]]=copy.deepcopy(v)

CTX=BundleSource()
class Engine:
    def __init__(self,policy):
        self.base=R.Engine(policy);self.gate=self.base.gate
        self.components=components();self.pins={**self.base.pins,'semantic_editor':sha(self.components)}
    def verify_pins(self):
        self.gate.verify_pins();need(self.components==components(),'E_ENGINE','semantic editor source changed')
    def verify(self,b,r):
        self.verify_pins();b=canonical_source(b);need(sha(relationship(b))==sha(r),'E_STORE','candidate relation bytes differ before gate');v=self.base.verify(b,r);self.verify_pins();return v

class Profile:
    def __init__(self,policy,expected):
        self.policy=policy;self.engine=Engine(policy);need(expected==editor_sha(),'E_ENGINE','host editor component set differs')
    def source(self,s):return s['bundle']
    def snapshot(self,b,rev,id,parent,receipt,report):
        b=canonical_source(b)
        value={'schema':'bind-workspace-relationship-revision-v1','store_id':id,'revision':rev,'parent':parent,'status':'unpublished_workspace','bundle':b,'package_locks':R.pkg_lock(b),'original_release_locks':report['original_release_locks'],'approved_spec_sha':self.policy.hash,'engine_pins':self.engine.pins,'relation_report':report,'gate':receipt}
        # Preflight EXACT persisted form (including report and gate), before
        # existing Project CAS. Refuse any future reread integrity mismatch.
        persisted=json.loads(canon(value));need(sha(persisted)==sha(value),'E_STORE','snapshot roundtrip differs');self.verify_snapshot(persisted)
        return persisted
    def verify_snapshot(self,s):
        g=s['gate'];b=canonical_source(s['bundle']);r=relationship(b);rep=s['relation_report']
        need(s['schema']=='bind-workspace-relationship-revision-v1' and s['status']=='unpublished_workspace' and R.pkg_lock(b)==s['package_locks'],'E_STORE','bundle snapshot source differs')
        need(g['pins']==self.engine.base.pins and g['program_sha']==sha(b) and g['spec_sha']==self.policy.hash and g['status']=='tested','E_GATE','stored actual legacy compiler/policy gate differs')
        need(rep['editor_profile']==PROFILE and rep['editor_sha256']==editor_sha() and rep['original_release_locks']==s['original_release_locks'] and rep['relation_sha']==sha(r) and rep['constraint_edges']==self.policy.binding_edges(r),'E_STORE','stored new editor/policy relation evidence differs')
        editor.ensure_ids(b,rep['identity_registry'],CTX)
    def initial_report(self,b,r,*,lineage=None):
        return {'editor_profile':PROFILE,'editor_sha256':editor_sha(),'identity_registry':registry(),'relation_sha':sha(r),'constraint_edges':self.policy.binding_edges(r),'original_release_locks':R.pkg_lock(b),'state':'inherited_exact_stored_gate'if lineage else'all_configured_gates_tested','fork_origin':lineage}
    def initialize(self,b):
        b=canonical_source(b);r=relationship(b);v=self.engine.verify(b,r);return v,self.initial_report(b,r)
    def plan(self,old,req):
        b0=canonical_source(old['bundle']);r0=relationship(b0);rep=old['relation_report']
        b,change=editor.apply(b0,req,rep['identity_registry'],context=CTX);b=canonical_source(b);r=relationship(b)
        changed=sorted(k for k in set(r0['definitions'])|set(r['definitions'])if r0['definitions'].get(k)!=r['definitions'].get(k))
        sigs=sorted(k for k in changed if r0['definitions'].get(k,{}).get('signature')!=r['definitions'].get(k,{}).get('signature'))
        impact=self.policy.impact(r0,r,changed);pending=[x for x in impact if x['status']=='needs_reapproval']
        # Preserve exact original source paths in the normal impact schema.
        direct=[]
        for c0 in change['direct_call_migrations']:
            c=copy.deepcopy(c0);o=(r0['origins'].get(c['from'])or r['origins'][c['from']]);c['path']=o['path']+c['relative_path'];direct.append(c)
        info={**change,'base_bundle_sha':sha(b0),'candidate_bundle_sha':sha(b),'request':copy.deepcopy(req),'changed_definitions':changed,'reverse_dependency_closure':sorted(R.reverse(r0,changed)|R.reverse(r,changed)),'signature_changed':sigs,'direct_call_migrations':direct,'constraints':impact,'pending_approval':pending,'unresolved':r['unresolved'],'unknown':r['unknown'],'workspace_only_release_review':[q for q in sigs if q in r0['exports']or q in r['exports']],'spec_sha':self.policy.hash,'relation_sha':sha(r),'state':'draft_requires_checks','editor_profile':PROFILE,'editor_sha256':editor_sha(),'original_release_locks':rep['original_release_locks'],'fork_origin':rep['fork_origin']}
        blocked=bool(pending or r['unresolved'] or r['unknown'])
        out={'schema':'bind-public-project-preview-v1','program':program_pin(old),'request':copy.deepcopy(req),'normalized_request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'impact':info,'status':'needs_reapproval'if pending else'blocked_connections'if blocked else'unvalidated_proposal','spec_sha256':self.policy.hash}
        out['preview_token']=None if blocked else sha(out)
        return b,r,out
    def require_ready(self,report,token):
        info=report['impact']
        for code,key in [('E_RECONFIRM','pending_approval'),('E_REFERENCE','unresolved'),('E_UNKNOWN','unknown')]:
            if info[key]:e=Error(code,'candidate requires explicit resolution; not published');e.evidence=report;raise e
        need(isinstance(token,str)and token==report['preview_token'],'E_STALE','exact current candidate preview token required')
    def validate(self,old,b,r,report):
        gate=self.engine.verify(b,r);info=copy.deepcopy(report['impact']);info['state']='all_configured_gates_tested';info['constraint_edges']=self.policy.binding_edges(r)
        need(gate['program_sha']==report['candidate_source_sha256']==sha(b),'E_GATE','actual gate candidate differs from preview')
        return gate,info

class Authority(ProgramAuthority):
    """Reuse ProgramAuthority's checked materialization and public read envelope.
    Snapshot read and writes use the single existing generalized Project.
    """
    def __init__(self,path,policy,*,expected_store_id,expected_approved_sha256,expected_frozen_head_sha256=None,allow_write=False,editor_sha256):
        self.path=Path(path).resolve();self.policy=policy;self.expected_id=expected_store_id;self.frozen=expected_frozen_head_sha256 is not None;self.allow_write=allow_write
        need(policy.hash==expected_approved_sha256 and not(self.frozen and allow_write),'E_POLICY','host approval or readonly differs')
        self.profile=Profile(policy,editor_sha256);self.engine=self.profile.engine
        self.project=R.Project(self.path,policy,self.profile,readonly=True,create=False)
        try:
            h=self.head_pin()
            if self.frozen:need(h['snapshot_sha256']==expected_frozen_head_sha256,'E_STALE','frozen host head differs')
        except BaseException:self.project.close();raise
    def close(self):self.project.close()
    def head_pin(self):return program_pin(self.project.head(self.expected_id))
    def read(self,pin,*,require_head=True):
        s=self.project.head(self.expected_id)if require_head else self.project.historical(self.expected_id,pin['revision'],pin['snapshot_sha256'])
        same_pin(pin,program_pin(s));return s
    def historical_pin(self,revision):
        h=self.project.head(self.expected_id)
        if h['revision']==revision:return program_pin(h)
        row=self.project.db.execute('SELECT digest FROM history WHERE rev=?',(revision,)).fetchone();need(row is not None,'E_NOT_FOUND','historical revision unavailable')
        return program_pin(self.project.historical(self.expected_id,revision,row[0]))
    def query_input(self,pin,*,historical=False):
        x=super().query_input(pin,historical=historical);rep=self.read(pin,require_head=not historical)['relation_report'];ids=rep['identity_registry']
        x['authority'].update(editor_profile=PROFILE,retired_definition_count=len(ids['retired_definitions']),retired_port_count=len(ids['retired_ports']),identity_registry_sha256=sha(ids))
        return x
    def preview(self,pin,req):
        self.read(pin);return self.project.preview(self.expected_id,pin['revision'],pin['snapshot_sha256'],req)
    def publish(self,pin,request,*,preview_token=None,mode='workspace-snapshot'):
        self.read(pin);need(self.allow_write and not self.frozen,'E_READONLY','host explicitly writable workspace required')
        p=R.Project(self.path,self.policy,self.profile,readonly=False,create=False)
        try:s=p.commit(self.expected_id,pin['revision'],pin['snapshot_sha256'],request,mode=mode,preview_token=preview_token)
        finally:p.close()
        return program_pin(s)

def fork_verified(path,policy,prior,old_pin):
    """Explicitly new workspace lineage from identical already-tested old
    source; no old snapshot rewritten, no fake fresh gate, no rerun at fork.
    The next commit necessarily invokes original complete Engine.verify.
    """
    profile=Profile(policy,editor_sha());old=prior.read(old_pin);b=canonical_source(old['bundle']);r=relationship(b);g=old['gate'];need(prior.policy.hash==policy.hash and g['pins']==profile.engine.base.pins and g['program_sha']==sha(b) and g['spec_sha']==policy.hash and g['status']=='tested' and all(x['passed']for x in g['observed']),'E_GATE','fork requires exact previously tested source/spec/compiler receipt')
    need(old['relation_report']['relation_sha']==sha(r) and old['relation_report']['constraint_edges']==policy.binding_edges(r),'E_GATE','prior relation gate/source differs')
    report=profile.initial_report(b,r,lineage={'program':old_pin,'stored_gate_sha256':sha(g),'status':'inherited_exact_source_spec_and_engine_gate_not_rerun'});report['original_release_locks']=old['original_release_locks']
    # Never forget IDs if predecessor uses this profile.
    if old['relation_report'].get('editor_profile')==PROFILE:report['identity_registry']=registry(old['relation_report']['identity_registry'])
    new=profile.snapshot(b,1,uuid.uuid4().hex,None,copy.deepcopy(g),report)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_CLOEXEC,0o600);os.close(fd)
    p=R.Project(path,policy,profile)
    try:p._verify_snapshot(new,new['store_id'],1,sha(new));p._insert_initial(new)
    finally:p.close()
    return new
