"""Exact existing private DefID retirement and explicit same-body call migration.
No new language primitive or execution permission. No inferred target/port mapping.
"""
from __future__ import annotations
import copy
from pathlib import Path
from flat_profile import need,pin,sha,canon,at,file_sha
import standard_definition_project as v
import standard_direct_large as base
PROFILE='standard-0.1-workbench-direct-definition-migration'
OP='standard_existing_definition_retire_v1'
AUDIT='bind-original-definition-retirements-v1'
EXACT=base.bn.exact

def history(s):
    a=s['relation_report']['original_definition_retirements'];EXACT(a,('schema','retired'));need(a['schema']==AUDIT and isinstance(a['retired'],dict),'E_STORE','original definition retirement audit')
    m=v.metadata(s);live=base.canonical_defs(s);need(not(set(a['retired'])&(set(live)|set(m['created'])|set(m['retired']))),'E_STORE','original retired DefID reappeared')
    for f,r in a['retired'].items():
        EXACT(r,('first_revision','retired_revision','last_display_name','old_definition_sha256','replacement_definition_id','replacement_definition_sha256','port_mapping'))
        need(r['first_revision']==1 and type(r['retired_revision'])is int and 2<=r['retired_revision']<=s['revision']and v.label(r['last_display_name']),'E_STORE','exact original retirement revision/label')
        need(isinstance(r['old_definition_sha256'],str)and len(r['old_definition_sha256'])==64 and isinstance(r['port_mapping'],list),'E_STORE','exact original retirement proof digest')
        if r['replacement_definition_id'] is None:need(r['replacement_definition_sha256']is None and not r['port_mapping'],'E_STORE','unreferenced retirement audit')
        else:need(isinstance(r['replacement_definition_id'],str)and isinstance(r['replacement_definition_sha256'],str)and len(r['replacement_definition_sha256'])==64,'E_STORE','exact replacement retirement audit')
    return a

def candidate_defid(design):
    return design['package']+'@'+design['version']+'::'+design['member_id']
def no_reuse(s,design):
    need(candidate_defid(design)not in history(s)['retired'],'E_ID_RETIRED','original retired stable DefID cannot be reused')

def private(s,f,o):
    entry=s['source']['entry'];need(isinstance(entry,dict),'E_SCOPE','exact qualified entry declaration required')
    need(entry['package']+'@'+entry['version']+'::'+entry['def']!=f,'E_SCOPE','cannot retire project entry')
    p=next(p for p in s['source']['packages']if p['id']==o['package']and p['version']==o['version'])
    member=f.split('::',1)[1];need(member not in p.get('exports',[]),'E_SCOPE','exported definition retirement requires explicit consumer migration')
    if o['module'] is not None:
        m=p['modules'][o['module']];need(member not in m.get('exports',[]),'E_SCOPE','exported module definition retirement requires consumer migration')

def normalized_expression(x,m):
    # Exact one-expression pure operation syntax, no static/dynamic calls, no
    # closures, mutation, local bind or unknown ref. Constants are opaque data.
    if x.get('op')=='const':
        EXACT(x,('op','value'));return x
    if x.get('op')=='ref':
        EXACT(x,('op','id'));need(x['id']in m,'E_SCOPE','only exact parameter reads in structural equivalence');return {'op':'ref','id':m[x['id']]}
    need(x.get('op')=='prim','E_SCOPE','only closed pure primitive expression equivalence; no dynamic or call semantics inferred')
    EXACT(x,('op','name','args'));need(isinstance(x['args'],list),'E_SCOPE','ordered primitive arguments')
    # Current exact checked core supplies actual primitive semantics. Restrict
    # this finite lifecycle proof to known pure scalar/record observations.
    need(x['name'] in ('is_record','len','eq','ne','lt','le','gt','ge','has','get','and','or','not','select','add','sub','mul','div','mod','is_text','is_list'),'E_SCOPE','primitive outside explicit closed structural comparison scope')
    return {'op':'prim','name':x['name'],'args':[normalized_expression(k,m)for k in x['args']]}

def equivalence(old,new,mapping):
    need(isinstance(mapping,list),'E_EDIT','explicit old/new stable port mapping')
    a=old['ports'];b=new['ports'];m={};seen=set()
    for z in mapping:
        EXACT(z,('old_port_id','new_port_id'));x,y=z['old_port_id'],z['new_port_id'];need(x in a and y in b and x not in m and y not in seen,'E_BIND','explicit bijective old/new stable PortID mapping');need(canon(a[x]['type'])==canon(b[y]['type']),'E_TYPE','mapped port declaration type differs');m[x]=y;seen.add(y)
    need(set(m)==set(a)and seen==set(b),'E_PENDING','complete explicit bijective port mapping')
    need(all(canon(old.get(k))==canon(new.get(k))for k in ('returns','exits','type_params')),'E_TYPE','return/exit/generic interface differs')
    need(not old.get('type_params')and not new.get('type_params')and 'returns'in old and 'returns'in new,'E_SCOPE','ordinary nongeneric single-return helper only')
    for d in (old,new):
        need(isinstance(d['body'],list)and len(d['body'])==1 and d['body'][0].get('op')=='end'and set(d['body'][0])=={'op','value'},'E_SCOPE','exact single ordinary end expression only')
    x=normalized_expression(old['body'][0]['value'],m);y=normalized_expression(new['body'][0]['value'],{i:i for i in b})
    need(canon(x)==canon(y),'E_DIFF','explicit mapped helper expressions differ; no inferred equivalent behavior')
    return m,sha(x)

def draft(s,d):
    v.allowed(s);a=history(s);m=v.metadata(s);EXACT(d,('definition_id','expected_definition_sha','replacement_definition_id','expected_replacement_sha','port_mapping'))
    f=d['definition_id'];ds=base.canonical_defs(s)
    need(f not in a['retired']and f not in m['retired'],'E_ID_RETIRED','retired stable DefID')
    need(f in ds and f not in m['created'],'E_SCOPE','only original private definitions in this retirement operation')
    need(sha(ds[f])==d['expected_definition_sha'],'E_STALE','exact original definition fingerprint')
    z,_=base.compat(s);src,orig,defs,r,pr=base.up.state(z);o=orig[f];private(s,f,o)
    rel=base.up.refs(src,orig,defs,r,pr,f);need(not rel['closures']and not rel['type_refs']and not rel['dynamic'],'E_DYNAMIC','unknown target/closure/type dependencies prevent retirement')
    target=d['replacement_definition_id'];mapping={};eqsha=None
    if target is None:
        need(d['expected_replacement_sha']is None and d['port_mapping']==[],'E_EDIT','unreferenced retirement has no replacement design')
        need(not rel['calls'],'E_PENDING','original has incoming calls; explicit complete migration required')
    else:
        need(target in ds and target!=f,'E_REFERENCE','exact live replacement target')
        need(target.split('::',1)[0]==f.split('::',1)[0],'E_SCOPE','same exact package replacement required; no external grant')
        need(sha(ds[target])==d['expected_replacement_sha'],'E_STALE','exact replacement definition fingerprint')
        mapping,eqsha=equivalence(ds[f],ds[target],d['port_mapping'])
        need(rel['calls'],'E_SCOPE','no incoming calls; explicit unreferenced retirement is appropriate')
    sites=[]
    for q in rel['calls']:
        i=q['call_node_id'];x=base.canon_node(s,i);owner=q['owner'];need(owner!=f and owner.split('::',1)[0]==f.split('::',1)[0],'E_SCOPE','recursive/external caller migration requires broader explicit authority')
        need(x['target']==f and len(x['args'])==len(mapping),'E_STORE','exact stable direct caller')
        edges=[]
        for a0,e in zip(x['args'],q['evaluation_edges']):
            old_id=a0['port_id'];need(old_id in mapping and e['port_identity']==old_id,'E_STORE','exact existing direct evaluation edge')
            edges.append({'old_port_id':old_id,'new_port_id':mapping[old_id],'argument_node_id':e['argument_node_id'],'evaluation_index':e['evaluation_index'],'value_sha256':sha(a0['value'])})
        sites.append({'node_id':i,'owner':owner,'path':q['path'],'old_node_sha':sha(x),'ordered_edges':edges})
    return {'schema':'bind-standard-existing-definition-retirement-draft-v1','program':pin(s),'design':copy.deepcopy(d),'definition_id':f,'display_name':v.display(s,f,m),'package':o['package'],'version':o['version'],'module':o['module'],'sites':sites,'retiring_port_ids':list(ds[f]['port_display_order']),'mapped_body_sha256':eqsha,'status':'complete_explicit_static_call_migration_required'if target else'unreferenced_private_original_retirement'}

def apply(s,req):
    EXACT(req,('op','design','draft_sha256','migrations'));d=draft(s,req['design']);need(sha(d)==req['draft_sha256'],'E_STALE','exact original retirement draft')
    f=d['definition_id'];target=d['design']['replacement_definition_id'];old=base.canonical_defs(s)[f];m=copy.deepcopy(v.metadata(s));h=copy.deepcopy(history(s));r=copy.deepcopy(s['relation_report']['identity_registry']);b=copy.deepcopy(s['source']);all_sites={z['node_id']:z for z in d['sites']};seen=set()
    need(isinstance(req['migrations'],list),'E_EDIT','explicit call migration confirmation list')
    for z in req['migrations']:
        EXACT(z,('node_id','old_node_sha','replacement_definition_id'));i=z['node_id'];need(i in all_sites and i not in seen and z['old_node_sha']==all_sites[i]['old_node_sha']and z['replacement_definition_id']==target,'E_STALE','exact static call migration confirmation');seen.add(i)
        q=all_sites[i];x=at(base.defs_raw(b)[q['owner']],q['path']);x['target']=target
        for e,old_edge in zip(q['ordered_edges'],x['args']):
            need(e['old_port_id']==old_edge['port_id'] and e['value_sha256']==sha(old_edge['value']),'E_STORE','retarget may not alter original argument values/order')
            old_edge['port_id']=e['new_port_id']
    need(seen==set(all_sites),'E_PENDING','explicit complete migration of every exact incoming static call')
    # The entire old definition is retired; incoming calls/argument trees retain
    # their existing identities and evaluation ordering.
    removed=[]
    for i,z in list(r['live'].items()):
        if z['definition_id']==f:del r['live'][i];r['retired'].append(i);removed.append(i)
    del v.place(b,d['package'],d['version'],d['module'])[f.split('::',1)[1]]
    for i,z in old['ports'].items():b['retired_ports'][i]={'definition_id':f,'name':z['abi_name'],'type':z['type'],'retired_revision':s['revision']+1}
    m['display'].pop(f,None);h['retired'][f]={'first_revision':1,'retired_revision':s['revision']+1,'last_display_name':d['display_name'],'old_definition_sha256':d['design']['expected_definition_sha'],'replacement_definition_id':target,'replacement_definition_sha256':d['design']['expected_replacement_sha'],'port_mapping':copy.deepcopy(d['design']['port_mapping'])}
    wire,_,_=base.wire_from_direct(b);new=base.up.reindex(wire,r);need(not new,'E_DIFF','retarget must preserve original call and operand NodeIDs')
    inv=copy.deepcopy(b);v.place(inv,d['package'],d['version'],d['module'])[f.split('::',1)[1]]=copy.deepcopy(old)
    for i in old['ports']:del inv['retired_ports'][i]
    for q in d['sites']:at(base.defs_raw(inv)[q['owner']],q['path'][:-1])[q['path'][-1]]=copy.deepcopy(base.canon_node(s,q['node_id']))
    need(canon(inv)==canon(s['source']),'E_DIFF','inverse migration changed unrelated canonical graph')
    need(all(r['live'][i]==z for i,z in s['relation_report']['identity_registry']['live'].items()if z['definition_id']!=f),'E_DIFF','other stable source locations changed')
    return b,r,m,h,{'operation':'retire_existing_private_definition','definition_id':f,'replacement_definition_id':target,'mapped_body_sha256':d['mapped_body_sha256'],'migrated_calls':d['sites'],'retired_port_ids':d['retiring_port_ids'],'retired_node_ids':sorted(removed,key=base.tn.serial),'allocated_node_ids':[],'surviving_call_and_argument_node_ids_preserved':True,'surviving_evaluation_order_preserved':True}

def query(s,req):
    rel=req.get('relation');a=history(s)
    if rel=='standard-existing-definition-retirement-draft':
        EXACT(req,('relation','design'),('max_bytes',));d=draft(s,req['design']);out={'ok':True,'program':pin(s),'draft':d,'draft_sha256':sha(d)}
    elif rel=='standard-definition-identity'and req.get('definition_id')in a['retired']:
        EXACT(req,('relation','definition_id'),('max_bytes',));f=req['definition_id'];out={'ok':True,'program':pin(s),'definition_id':f,'status':'retired',**a['retired'][f]}
    else:
        if rel=='standard-definition-add-draft':no_reuse(s,req['design'])
        out=v.query(s,req)
        if rel=='standard-project':out['retired_definition_count']+=len(a['retired']);out['retired_original_definition_count']=len(a['retired'])
    n=req.get('max_bytes',65536);need(type(n)is int and 512<=n<=65536 and len(canon(out))+1<=n,'E_BUDGET','bounded exact original lifecycle query');return out

class Engine(v.Engine):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);p=Path(__file__).resolve();self.components['existing_definition_migration_editor']=p;self.pins['existing_definition_migration_editor']=file_sha(p);self.verify_pins()
class Profile(v.Profile):
    def __init__(self,policy,core=base.bn.CORE,core_sha=base.bn.CORE_SHA):
        self.policy=policy;self.engine=Engine(policy,core,core_sha)
    def initialize(self,s):
        g,r=super().initialize(s);return g,{**r,'editor_profile':PROFILE,'original_definition_retirements':{'schema':AUDIT,'retired':{}}}
    def verify_snapshot(self,s):
        need(s['relation_report']['editor_profile']==PROFILE,'E_STORE','exact original definition migration authority');history(s)
        return super().verify_snapshot({**s,'relation_report':{**s['relation_report'],'editor_profile':v.PROFILE}})
    def plan(self,s,req):
        if req.get('op')!=OP:
            if req.get('op')==v.ADD:no_reuse(s,req['design'])
            b,p,r=super().plan(s,req);r={**r,'editor_profile':PROFILE,'original_definition_retirements':copy.deepcopy(history(s))};r.pop('preview_token');r['preview_token']=sha(r);return b,p,r
        b,r,m,h,c=apply(s,req);p=self.engine.prepare(b,s['revision']+1)
        tr=self.engine.call(self.engine.lower(b),s['revision']+1,'translate');need(tr['checked_ir_sha256']==p['check']['checked_ir_sha256']and sha(tr['ir'])==tr['checked_ir_sha256'],'E_PIN','actual independent checked transport')
        actual={v['id']for v in tr['ir']['functions']};need(c['definition_id']not in actual,'E_DIFF','retired original definition still linked')
        if c['replacement_definition_id'] is not None:need(c['replacement_definition_id']in actual,'E_PENDING','replacement must actually link and check')
        report={'schema':'bind-flat-preview-v1','editor_profile':PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':c,'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r,'definition_lifecycle':m,'original_definition_retirements':h}
        report['preview_token']=sha(report);return b,p,report
