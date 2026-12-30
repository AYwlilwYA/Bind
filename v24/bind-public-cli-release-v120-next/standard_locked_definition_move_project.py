"""Move an existing private function between owned modules, retaining identity.
Only the original fixed-lock Project publishes after its independent Gate.
"""
from __future__ import annotations
import copy
from pathlib import Path
from flat_profile import need,pin,canon,sha,file_sha,at
import standard_locked_definition_clone_project as previous
import standard_direct_large as base
import standard_locked_import as locks
import standard_definition_project as definitions
import standard_existing_definition_project as private

PROFILE=previous.PROFILE
OP='standard_definition_move_v1'
HISTORY='bind-standard-definition-move-history-v1'
PREVIOUS_SHA='17baf2471b94b8d99580b567d6e35ea14773ad22374bc24b7fb21e0f3d98da16'
EXACT=base.bn.exact

def history(s):
    h=s['relation_report']['definition_move_history'];EXACT(h,('schema','items'))
    need(h['schema']==HISTORY and isinstance(h['items'],list)and len(h['items'])<=64,'E_STORE','bounded original module relocation history')
    last=1;locations={};app=s['relation_report']['library_lock_provenance']['app'];coord=app['id']+'@'+app['version']
    orig,_=base.up.views(base.wire_from_direct(s['source'])[0])
    for x in h['items']:
        EXACT(x,('revision','predecessor','action'));a=x['action'];EXACT(a,('definition_id','source_module','destination_module','definition_sha256','source_module_sha256','destination_module_sha256','original_node_ids','original_port_ids','static_dependencies','registry_sha256','independent_checked_ir_sha256'))
        f=a['definition_id'];need(type(x['revision'])is int and last<x['revision']<=s['revision']and x['predecessor']['store_id']==s['store_id']and x['predecessor']['revision']==x['revision']-1,'E_STORE','original same-store accepted relocation revision')
        need(f in orig and f.split('::',1)[0]==coord and a['source_module']!=a['destination_module'] and (f not in locations or locations[f]==a['source_module']),'E_STORE','exact consecutive owned definition relocation lineage')
        if x['revision']==s['revision']:
            ds=base.canonical_defs(s);r=s['relation_report']['identity_registry'];pkg=next(p for p in s['source']['packages']if p['id']==app['id']and p['version']==app['version']);sm,dm=a['source_module'],a['destination_module'];n=f.split('::',1)[1]
            need(sha(ds[f])==a['definition_sha256'] and sha(r)==a['registry_sha256'] and s['gate']['checked']['checked_ir_sha256']==a['independent_checked_ir_sha256'],'E_STORE','actual move-revision original definition, registry and IR')
            need(set(a['original_node_ids'])=={i for i,z in r['live'].items()if z['definition_id']==f} and set(a['original_port_ids'])==set(ds[f]['ports']),'E_STORE','exact all retained identities')
            oldsm=copy.deepcopy(pkg['modules'][sm]);olddm=copy.deepcopy(pkg['modules'][dm]);oldsm['defs'][n]=olddm['defs'].pop(n)
            need(sha(oldsm)==a['source_module_sha256']and sha(olddm)==a['destination_module_sha256'],'E_STORE','exact inverse old module fingerprints')
            deps=[]
            for i,z in r['live'].items():
                if z['kind']!='expr':continue
                owner=z['definition_id'];v=at(ds[owner],z['path'])
                if v.get('op')=='call' and (owner==f or v.get('target')==f):deps.append({'call_node_id':i,'owner':owner,'target':v['target'],'ordered_port_ids':[e['port_id']for e in v['args']],'call_sha256':sha(v)})
            need(canon(sorted(deps,key=lambda z:base.tn.serial(z['call_node_id'])))==canon(a['static_dependencies']),'E_STORE','exact move-revision inbound and outbound dependencies')
        locations[f]=a['destination_module'];last=x['revision']
    need(all(orig[f]['module']==m for f,m in locations.items()),'E_STORE','live definition module matches accepted relocation lineage')
    return h

def arrange(s,d):
    EXACT(d,('definition_id','expected_definition_sha','source_module','expected_source_module_sha','destination_module','expected_destination_module_sha'))
    proof=s['relation_report']['library_lock_provenance'];locks.validate(s['source'],proof,base)
    a=proof['app'];coord=a['id']+'@'+a['version'];f=d['definition_id'];ds=base.canonical_defs(s)
    need(isinstance(f,str)and f.split('::',1)[0]==coord,'E_LIBRARY_LOCK','relocation only within owned application modules')
    need(f in ds and sha(ds[f])==d['expected_definition_sha'],'E_STALE','exact existing original definition')
    need(not s['source']['role_scope']and not s['source']['types'],'E_SCOPE','ordinary role-free private module relocation')
    orig,_=base.up.views(base.wire_from_direct(s['source'])[0]);o=orig[f];private.private(s,f,o)
    p=next(p for p in s['source']['packages']if p['id']==a['id']and p['version']==a['version'])
    sm,dm=d['source_module'],d['destination_module'];need(isinstance(sm,str)and isinstance(dm,str)and sm!=dm and sm in p.get('modules',{}) and dm in p['modules'],'E_SCOPE','choose two distinct existing owned modules')
    need(o['module']==sm and sha(p['modules'][sm])==d['expected_source_module_sha'] and sha(p['modules'][dm])==d['expected_destination_module_sha'],'E_STALE','exact original and destination module fingerprints')
    # Only simple module containers: no guessed module declaration/visibility semantics.
    need(set(p['modules'][sm])==set(p['modules'][dm])=={'defs'},'E_SCOPE','module metadata/exports need explicit separate review')
    n=f.split('::',1)[1];need(n in p['modules'][sm]['defs']and n not in p['modules'][dm]['defs'],'E_CONFLICT','one original definition, no occupied destination')
    r=s['relation_report']['identity_registry'];nodes=[];deps=[]
    for i,z in r['live'].items():
        owner=z['definition_id'];x=at(ds[owner],z['path'])
        if owner==f:nodes.append(i)
        if z['kind'] not in ('expr','stmt')or not isinstance(x,dict):continue
        op=x.get('op')
        if (owner==f and op in ('invoke','closure','attempt','spawn','join','emit','wait','atomic'))or (op=='closure'and x.get('target')==f):need(False,'E_SCOPE','dynamic capture/effect or opaque dependency needs explicit review')
        if z['kind']=='expr' and op=='call'and (owner==f or x.get('target')==f):
            deps.append({'call_node_id':i,'owner':owner,'target':x['target'],'ordered_port_ids':[e['port_id']for e in x['args']],'call_sha256':sha(x)})
    need(0<len(nodes)<=1024 and len(deps)<=128,'E_RESOURCE','bounded exact relocation dependencies')
    candidate=copy.deepcopy(s['source']);dp=next(p for p in candidate['packages']if p['id']==a['id']and p['version']==a['version'])
    dp['modules'][dm]['defs'][n]=dp['modules'][sm]['defs'].pop(n)
    need(base.defs_raw(candidate)==ds,'E_DIFF','all definition identities and complete bodies unchanged')
    inv=copy.deepcopy(candidate);ip=next(p for p in inv['packages']if p['id']==a['id']and p['version']==a['version']);ip['modules'][sm]['defs'][n]=ip['modules'][dm]['defs'].pop(n)
    need(canon(inv)==canon(s['source']),'E_DIFF','inverse proves only definition container relocation')
    locks.validate(candidate,proof,base)
    reg=copy.deepcopy(r);need(not base.up.reindex(base.wire_from_direct(candidate)[0],reg)and canon(reg)==canon(r),'E_DIFF','all stable NodeIDs and paths preserved')
    audit={'definition_id':f,'source_module':sm,'destination_module':dm,'definition_sha256':sha(ds[f]),'source_module_sha256':d['expected_source_module_sha'],'destination_module_sha256':d['expected_destination_module_sha'],'original_node_ids':sorted(nodes,key=base.tn.serial),'original_port_ids':sorted(ds[f]['ports'],key=base.tp.serial),'static_dependencies':sorted(deps,key=lambda x:base.tn.serial(x['call_node_id'])),'registry_sha256':sha(r),'independent_checked_ir_sha256':s['gate']['checked']['checked_ir_sha256']}
    return candidate,audit

def query(s,req):
    h=history(s)
    if req.get('relation')=='standard-definition-move-draft':
        EXACT(req,('relation','design'),('max_bytes',));_,a=arrange(s,req['design']);d={'program':pin(s),'design':req['design'],'change':a};out={'ok':True,'program':pin(s),'draft':d,'draft_sha256':sha(d)}
    elif req.get('relation')=='standard-definition-move-history':
        EXACT(req,('relation',),('max_bytes',));out={'ok':True,'program':pin(s),'history':h}
    else:return previous.query(s,req)
    n=req.get('max_bytes',65536);need(type(n)is int and 512<=n<=65536 and len(canon(out))+1<=n,'E_BUDGET','bounded exact module relocation query')
    return out

class Engine(previous.Engine):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);p=Path(__file__).resolve();q=Path(previous.__file__).resolve();need(file_sha(q)==PREVIOUS_SHA,'E_ENGINE','exact original fixed-lock clone editor required')
        self.components['locked_definition_move_editor']=p;self.pins['locked_definition_move_editor']=file_sha(p);self.verify_pins()

class Profile(previous.Profile):
    def __init__(self,policy,core=base.bn.CORE,core_sha=base.bn.CORE_SHA):
        self.policy=policy;self.engine=Engine(policy,core,core_sha);self.initial_lock_provenance=None
    def initialize(self,s):
        g,r=super().initialize(s);return g,{**r,'definition_move_history':{'schema':HISTORY,'items':[]}}
    def verify_snapshot(self,s):
        super().verify_snapshot(s);history(s)
    def plan(self,s,req):
        h=copy.deepcopy(history(s))
        if req.get('op')!=OP:
            b,p,r=super().plan(s,req);r['definition_move_history']=h
            r.pop('preview_token');r['preview_token']=sha(r);return b,p,r
        EXACT(req,('op','design','draft_sha256'));b,a=arrange(s,req['design'])
        need(sha({'program':pin(s),'design':req['design'],'change':a})==req['draft_sha256'],'E_STALE','exact selected module relocation draft')
        p=self.engine.prepare(b,s['revision']+1);tr=self.engine.call(self.engine.lower(b),s['revision']+1,'translate')
        need(tr['checked_ir_sha256']==sha(tr['ir'])==p['check']['checked_ir_sha256']==a['independent_checked_ir_sha256'],'E_DIFF','module relocation must preserve actual independently checked executable IR')
        need(a['definition_id']in {z['id']for z in tr['ir']['functions']},'E_PENDING','original definition actually reachable and linked')
        need(len(h['items'])<64,'E_RESOURCE','bounded relocation history');h['items'].append({'revision':s['revision']+1,'predecessor':pin(s),'action':a})
        r={'schema':'bind-flat-preview-v1','editor_profile':base.PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':a,'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':copy.deepcopy(s['relation_report']['identity_registry']),'definition_lifecycle':copy.deepcopy(definitions.metadata(s)),'original_definition_retirements':copy.deepcopy(private.history(s)),'definition_clone_history':copy.deepcopy(previous.history(s)),'definition_move_history':h,'library_lock_provenance':copy.deepcopy(s['relation_report']['library_lock_provenance'])}
        r['preview_token']=sha(r);return b,p,r
