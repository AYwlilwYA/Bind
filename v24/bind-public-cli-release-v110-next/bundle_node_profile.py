"""Explicit new node-edit bundle profile over exact original Project CAS and gate.
The node registry is identity metadata inside the same authoritative snapshot.
No signature/package/module moves, dependency edits, old-profile migration, or
automatic authorization. Existing package declarations and policy remain exact.
"""
from __future__ import annotations
import copy,json,os,re
from pathlib import Path
import relations as R
from relations import need,Error,sha,canon,at
from authority import ProgramAuthority,program_pin,same_pin
import bundle_node_algorithms as N
PROFILE='bundle-node-edit-v1'
GATE_PINS={'runner':'055ceacbcc28156825a258634bc4f55dc04db3d43cc21e842d6ef5f6d0fe1830',
           'compiler_ir':'c1090df51124ecb2ddb47c483bf764c54c5533bb9bd350f6472e99affad6ee59',
           'linker_ir':'baef2580d26f6ca96733050a99609c01385deeead258270c9fe81c25e121f9f5'}
BASE_SOURCE_PINS={'relations.py':'c5d28742efef77624942a6c10c791b1588b9f2be536bc94711af8d71677a09ae',
                  'bundle_store.py':'33dc621075072ce95f303c625e7dc28be4ba76b3ccfc31bda3e1f94a97736f6e',
                  'authority.py':'70f72e747df350a74ab7e3bfacc8f38c8690170ae9b145efa4d14133eaafe9ff'}

def components():
    here=Path(__file__).resolve().parent
    return {str(p.name):R.file_sha(p)for p in (Path(__file__),here/'bundle_node_algorithms.py',Path(R.__file__),Path(R.semantic_nodes.__code__.co_filename),Path(ProgramAuthority.__init__.__code__.co_filename))}
def editor_sha():return sha(components())
def canonical(s):return json.loads(canon(s))
def coordinate(o):return o['package']+'@'+o['version']
def require_scope(s):
    need(isinstance(s,dict)and set(s)=={'schema','entry','packages'}and s['schema']=='bind-bundle-v1','E_SCOPE','ordinary explicit bundle required')
    need(isinstance(s['packages'],list),'E_SCOPE','package list required')
    coords=[]
    for p in s['packages']:
        need(isinstance(p,dict)and set(p)<={'id','version','exports','defs','modules','imports'}and {'id','version','exports'}<=set(p),'E_SCOPE','unsupported package declaration')
        need(all(isinstance(p[x],str)and p[x] and '@'not in p[x] and '::'not in p[x]for x in ('id','version')),'E_SCOPE','ambiguous package coordinate')
        coords.append(p['id']+'@'+p['version'])
        need(not p.get('imports'),'E_SCOPE','host/import capability outside node profile')
        for m,v in p.get('modules',{}).items():need(isinstance(m,str)and m and isinstance(v,dict)and set(v)<={'defs','imports'}and not v.get('imports'),'E_SCOPE','unsupported module declaration')
    need(len(coords)==len(set(coords)),'E_SCOPE','duplicate package version')
    return R.relations(s)

def structure(s,r=None):
    r=r or require_scope(s)
    owners={q:{k:o[k]for k in ('package','version','module','definition')}for q,o in r['origins'].items()}
    return {'owners':owners,'signatures':{q:d['signature']for q,d in r['definitions'].items()},'exports':r['exports'],
            'package_order':[p['id']+'@'+p['version']for p in s['packages']],
            'module_names':{p['id']+'@'+p['version']:sorted(p.get('modules',{}))for p in s['packages']}}
def flat_view(s,r=None):
    # Ephemeral read view of actual original definition objects by stable ID.
    # No copied or persisted graph is a writable authority.
    r=r or require_scope(s)
    return {'defs':{q:at(s,o['path'])for q,o in r['origins'].items() if o['section']=='defs'}}
def editable(value):
    need(isinstance(value,list)and value and all(isinstance(x,str)and re.fullmatch(r'[^@]+@[^@]+',x)and '::'not in x for x in value)and len(set(value))==len(value),'E_INPUT','explicit unique owned package@version required')
    return sorted(value)
def permission(s,scope,original):
    locks=R.pkg_lock(s);need(set(locks)==set(original) and set(scope)<=set(locks),'E_SCOPE','package membership/version changed')
    need(all(locks[k]==original[k]for k in locks if k not in scope),'E_READONLY','non-owned dependency exact package bytes changed')
    return locks

class Engine:
    def __init__(self,policy,scope):
        self.base=R.Engine(policy);self.gate=self.base.gate;self.components=components()
        need(all(self.base.pins[k]==v for k,v in GATE_PINS.items()) and all(self.components[k]==v for k,v in BASE_SOURCE_PINS.items()),'E_ENGINE','historical bundle gate or source pins differ')
        self.pins={**self.base.pins,'bundle_node_editor':sha(self.components),'owned_packages_sha256':sha(scope)}
    def verify_pins(self):
        self.gate.verify_pins();need(self.components==components(),'E_ENGINE','node editor/walker source changed')
    def verify(self,b,r):
        self.verify_pins();need(sha(require_scope(b))==sha(r),'E_STORE','exact candidate semantic relations changed')
        g=self.base.verify(b,r);self.verify_pins();return g

class Profile:
    def __init__(self,policy,scope,expected):
        self.policy=policy;self.scope=editable(scope);need(expected==editor_sha(),'E_ENGINE','exact bundle node editor components differ')
        self.engine=Engine(policy,self.scope)
    def source(self,s):return s['bundle']
    def initialize(self,b):
        b=canonical(b);r=require_scope(b);original=R.pkg_lock(b);permission(b,self.scope,original)
        reg=N.initial(flat_view(b,r));g=self.engine.verify(b,r)
        rep={'editor_profile':PROFILE,'editor_sha256':editor_sha(),'editable_packages':self.scope,'original_release_locks':original,
             'structure':structure(b,r),'node_registry':reg,'relation_sha':sha(r),'constraint_edges':self.policy.binding_edges(r),
             'state':'all_configured_gates_tested','source_authority':'single_project_bundle'}
        return g,rep
    def snapshot(self,b,rev,id,parent,receipt,report):
        b=canonical(b);s={'schema':'bind-workspace-relationship-revision-v1','store_id':id,'revision':rev,'parent':parent,'status':'unpublished_workspace',
           'bundle':b,'package_locks':R.pkg_lock(b),'original_release_locks':report['original_release_locks'],
           'approved_spec_sha':self.policy.hash,'engine_pins':self.engine.pins,'relation_report':report,'gate':receipt}
        s=canonical(s);self.verify_snapshot(s);return s
    def verify_snapshot(self,s):
        b=canonical(s['bundle']);r=require_scope(b);rep=s['relation_report'];g=s['gate']
        need(s['schema']=='bind-workspace-relationship-revision-v1'and s['status']=='unpublished_workspace' and s['engine_pins']==self.engine.pins and s['approved_spec_sha']==self.policy.hash,'E_STORE','invalid node workspace snapshot')
        need(permission(b,self.scope,s['original_release_locks'])==s['package_locks'],'E_STORE','package lock differs')
        need(rep['editor_profile']==PROFILE and rep['editor_sha256']==editor_sha() and rep['editable_packages']==self.scope and rep['original_release_locks']==s['original_release_locks'],'E_STORE','exact scope/profile mismatch')
        need(rep['structure']==structure(b,r) and rep['relation_sha']==sha(r) and rep['constraint_edges']==self.policy.binding_edges(r),'E_STORE','stored owner/module/interface/relation evidence differs')
        need(g['pins']==self.engine.base.pins and g['program_sha']==sha(b)and g['spec_sha']==self.policy.hash and g['status']=='tested' and all(x['passed']for x in g['observed']),'E_GATE','stored original compiler/policy gate differs')
        need({x['root']for x in g['compilations']}==set(r['exports'])|{x['root']for x in self.policy.objects} and set(g['covered'])==set(r['origins']),'E_GATE','stored root/coverage set differs')
        expected={(c['id'],o['id']):sha(o['expected'])for c in self.policy.objects for o in c['cases']}
        need(len(g['observed'])==len(expected) and {(o['constraint_id'],o['case']):o['expected_sha']for o in g['observed']}==expected and all(o['actual_sha']==o['expected_sha']for o in g['observed']),'E_GATE','stored independent observation evidence differs')
        N.verify(flat_view(b,r),rep['node_registry'])
    def plan(self,old,req):
        b0=canonical(old['bundle']);oldr=require_scope(b0);rep=old['relation_report'];reg=rep['node_registry'];flat=flat_view(b0,oldr)
        need(isinstance(req,dict),'E_EDIT','exact stable node request required')
        row=N.resolve(reg,req.get('node_id'));q=row['definition_id'];owner=rep['structure']['owners'][q];pkg=coordinate(owner)
        need(pkg in self.scope,'E_READONLY','target definition is a locked dependency, not an owned package')
        changed,newreg,detail=N.apply(flat,req,reg)
        # Only one definition body in one proven owner is writable. All other
        # definitions from the temporary algorithm view must be identical.
        need(set(changed['defs'])==set(flat['defs'])and all(changed['defs'][k]==flat['defs'][k]for k in flat['defs']if k!=q),'E_DIFF','unexpected cross-definition change')
        before=flat['defs'][q];after=changed['defs'][q]
        need({k:v for k,v in before.items()if k!='body'}=={k:v for k,v in after.items()if k!='body'},'E_SCOPE','node profile does not change signatures or definition metadata')
        b=copy.deepcopy(b0);at(b,oldr['origins'][q]['path'])['body']=after['body'];b=canonical(b);r=require_scope(b)
        locks=permission(b,self.scope,old['original_release_locks']);need(structure(b,r)==rep['structure'],'E_DIFF','package/module/definition/interface identity changed')
        N.verify(flat_view(b,r),newreg)
        changed_defs=sorted(k for k in r['definitions']if r['definitions'][k]!=oldr['definitions'][k])
        need(set(changed_defs)<={q},'E_DIFF','unexpected changed definition')
        impact=self.policy.impact(oldr,r,changed_defs);pending=[x for x in impact if x['status']=='needs_reapproval']
        blocked=bool(pending or r['unknown'] or r['unresolved'])
        info={'editor_profile':PROFILE,'editor_sha256':editor_sha(),'change':detail,'owner':owner,'editable_packages':self.scope,
              'original_release_locks':old['original_release_locks'],'candidate_package_locks':locks,'changed_definitions':changed_defs,
              'reverse_dependency_closure':sorted(R.reverse(oldr,changed_defs)|R.reverse(r,changed_defs)),
              'constraints':impact,'pending_approval':pending,'unresolved':r['unresolved'],'unknown':r['unknown'],
              'relation_sha':sha(r),'identity_registry_sha256':sha(newreg),'state':'draft_requires_checks'}
        preview={'schema':'bind-public-project-preview-v1','program':program_pin(old),'request':copy.deepcopy(req),'normalized_request':copy.deepcopy(req),
                 'candidate_source_sha256':sha(b),'spec_sha256':self.policy.hash,'impact':info,'status':'needs_reapproval'if pending else 'blocked_connections'if blocked else 'unvalidated_proposal'}
        preview['preview_token']=None if blocked else sha(preview)
        # Registry and relations are private candidate data. The public
        # preview carries hashes and explicit changed IDs, not the entire map.
        return b,{'relations':r,'node_registry':newreg,'structure':rep['structure']},preview
    def require_ready(self,report,token):
        for code,key in [('E_RECONFIRM','pending_approval'),('E_REFERENCE','unresolved'),('E_UNKNOWN','unknown')]:
            if report['impact'][key]:
                e=Error(code,'candidate requires explicit resolution; not published');e.evidence=report;raise e
        need(isinstance(token,str)and token==report['preview_token'],'E_STALE','exact preview token required')
    def validate(self,old,b,prepared,report):
        r=prepared['relations'];reg=prepared['node_registry'];info=report['impact']
        need(sha(reg)==info['identity_registry_sha256'] and sha(r)==info['relation_sha'],'E_STORE','private candidate differs from preview')
        g=self.engine.verify(b,r);need(g['program_sha']==report['candidate_source_sha256']==sha(b),'E_GATE','actual gate candidate differs from preview')
        return g,{**copy.deepcopy(info),'structure':prepared['structure'],'node_registry':reg,'constraint_edges':self.policy.binding_edges(r),'state':'all_configured_gates_tested','source_authority':'single_project_bundle'}

class Authority(ProgramAuthority):
    def __init__(self,path,policy,*,expected_store_id,expected_approved_sha256,expected_frozen_head_sha256=None,allow_write=False,editor_sha256,editable_packages):
        self.path=Path(path).resolve();self.policy=policy;self.expected_id=expected_store_id;self.frozen=expected_frozen_head_sha256 is not None;self.allow_write=allow_write
        need(policy.hash==expected_approved_sha256 and not(self.frozen and allow_write),'E_POLICY','host approval or readonly differs')
        self.profile=Profile(policy,editable_packages,editor_sha256);self.engine=self.profile.engine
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
        x=super().query_input(pin,historical=historical);rep=self.read(pin,require_head=not historical)['relation_report']
        x['authority'].update(editor_profile=PROFILE,identity_registry_sha256=sha(rep['node_registry']),editable_packages=self.profile.scope)
        return x
    def preview(self,pin,req):
        self.read(pin);return self.project.preview(self.expected_id,pin['revision'],pin['snapshot_sha256'],req)
    def publish(self,pin,request,*,preview_token=None,mode='workspace-snapshot'):
        self.read(pin);need(self.allow_write and not self.frozen,'E_READONLY','host explicitly writable workspace required')
        p=R.Project(self.path,self.policy,self.profile,readonly=False,create=False)
        try:s=p.commit(self.expected_id,pin['revision'],pin['snapshot_sha256'],request,mode=mode,preview_token=preview_token)
        finally:p.close()
        return program_pin(s)

def new_project(path,policy,scope,source):
    profile=Profile(policy,scope,editor_sha());b=canonical(source)
    # Gate before creating a new source-authority file. Exclusive creation;
    # no modification of an existing user project or installed dependency.
    gate,rep=profile.initialize(b)
    import uuid
    s=profile.snapshot(b,1,uuid.uuid4().hex,None,gate,rep)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_CLOEXEC,0o600);os.close(fd)
    p=R.Project(path,policy,profile)
    try:p._verify_snapshot(s,s['store_id'],1,sha(s));p._insert_initial(s)
    finally:p.close()
    return s

def query(s,req):
    rep=s['relation_report'];source=s['bundle'];flat=flat_view(source);r=N.verify(flat,rep['node_registry']);owners=rep['structure']['owners']
    budget=req.get('max_bytes',8192);need(type(budget)is int and 512<=budget<=65536,'E_QUERY','byte budget 512..65536')
    inv={N.loc(v):i for i,v in r['live'].items()}
    result={'ok':True,'program':program_pin(s),'editor_profile':PROFILE,'identity_registry_sha256':sha(r),'max_bytes':budget}
    def owner(f):
        row=owners[f];p=coordinate(row)
        return {**row,'package_sha256':s['package_locks'][p],'editable':p in rep['editable_packages']}
    if req['relation']=='node':
        need(set(req)<={'relation','node_id','max_bytes','expand'}and 'node_id'in req and type(req.get('expand',True))is bool,'E_QUERY','exact node query')
        ident=req['node_id'];v=N.resolve(r,ident);f,p=N.loc(v);obj=N.node(flat,v)
        result['node']={'node_id':ident,**v,'owner':owner(f),'node_sha':sha(obj)}
        if v['kind']=='stmt':
            bp=p[:-1];ix=p[-1];result['node'].update(block_id=inv[f,bp],previous_node_id=inv.get((f,bp+(ix-1,))),next_node_id=inv.get((f,bp+(ix+1,))))
        if v['kind']=='expr' and obj.get('op')=='call':
            result['node']['call']={'target_definition_id':R.target_q(owners[f],obj['target']),'ordered_port_ids':[e['port']for e in obj['args']]}
        if req.get('expand',True):result['node']['value']=obj
    else:
        need(set(req)<={'relation','definition_id','max_bytes','cursor'}and isinstance(req.get('definition_id'),str),'E_QUERY','exact qualified definition query')
        f=req['definition_id'];need(f in flat['defs'],'E_REFERENCE','unknown exact qualified definition')
        ids=[i for i in sorted(r['live'],key=N.serial)if r['live'][i]['definition_id']==f]
        cursor=req.get('cursor',0);need(type(cursor)is int and 0<=cursor<=len(ids),'E_QUERY','invalid cursor')
        result.update(definition_id=f,owner=owner(f),total=len(ids),nodes=[],next_cursor=None)
        for n,i in enumerate(ids[cursor:],cursor):
            v=r['live'][i];result['nodes'].append({'node_id':i,**v,'node_sha':sha(N.node(flat,v))});result['next_cursor']=n+1 if n+1<len(ids)else None
            if len(canon(result))+1>budget:result['nodes'].pop();result['next_cursor']=n;break
        need(result['nodes']or cursor==len(ids),'E_BUDGET','next identity row exceeds budget')
    need(len(canon(result))+1<=budget,'E_BUDGET','node exceeds budget; metadata-only or increased budget')
    return result
