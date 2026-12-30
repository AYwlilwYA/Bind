"""Private stable definition lifecycle on exact existing direct static graph.
Stable qualified DefID is never renamed; display label is separate editor metadata.
No new executable source representation, language primitive or permission.
"""
from __future__ import annotations
import copy,re
from pathlib import Path
from flat_profile import need,pin,sha,canon,at,file_sha
import standard_statement_project as st
import standard_direct_large as base
PROFILE='standard-0.1-workbench-direct-definition'
REG='bind-definition-editor-identities-v1'
ADD='standard_definition_add_v1'
DELETE='standard_definition_delete_v1'
RENAME='standard_definition_display_rename_v1'
MAX_DEF_BODY=65536
MAX_CONNECTIONS=128
EXACT=base.bn.exact

def metadata(s):
    m=s['relation_report']['definition_lifecycle']
    EXACT(m,('schema','created','retired','display'));need(m['schema']==REG and all(isinstance(m[k],dict)for k in ('created','retired','display')),'E_STORE','definition lifecycle editor identity metadata')
    live=base.canonical_defs(s);r=s['revision'];need(set(m['created'])<=set(live)and not(set(m['retired'])&set(live))and set(m['display'])<=set(live),'E_STORE','live/retired definition identity coverage differs')
    for f,v in m['created'].items():EXACT(v,('created_revision',));need(type(v['created_revision'])is int and 2<=v['created_revision']<=r,'E_STORE','created definition revision')
    for f,v in m['retired'].items():
        EXACT(v,('created_revision','retired_revision','last_display_name'));need(type(v['created_revision'])is int and type(v['retired_revision'])is int and 2<=v['created_revision']<v['retired_revision']<=r and label(v['last_display_name']),'E_STORE','retired definition revision/display identity')
    need(all(label(x)for x in m['display'].values()),'E_STORE','exact definition display label')
    labels=[(f.split('::',1)[0],display(s,f,m))for f in live];need(len(set(labels))==len(labels),'E_STORE','ambiguous live definition display labels in package')
    return m

def label(x):return isinstance(x,str)and 0<len(x.encode('utf-8'))<=128 and not any(ord(c)<32 or ord(c)==127 for c in x)
def display(s,f,m=None):
    if m is None:m=metadata(s)
    return m['display'].get(f,f.split('::',1)[1])
def allowed(s):need(not s['source']['role_scope'],'E_SCOPE','private ordinary lifecycle currently excludes mixed role scope; no guessed targets')
def place(src,pkg,ver,module):
    ps=[p for p in src['packages']if p['id']==pkg and p['version']==ver];need(len(ps)==1,'E_REFERENCE','existing exact package coordinate');p=ps[0]
    if module is None:need(isinstance(p.get('defs'),dict),'E_SCOPE','existing package-level definition table required');return p['defs']
    need(isinstance(module,str)and module in p.get('modules',{})and isinstance(p['modules'][module].get('defs'),dict),'E_REFERENCE','existing exact module definition table required')
    return p['modules'][module]['defs']
def unique_label(s,f,n,m):
    need(label(n),'E_EDIT','bounded explicit human display label')
    pkg=f.split('::',1)[0]
    need(all(other==f or other.split('::',1)[0]!=pkg or display(s,other,m)!=n for other in base.canonical_defs(s)),'E_CONFLICT','duplicate live definition display name in package')
def add_draft(s,d):
    allowed(s);m=metadata(s)
    EXACT(d,('package','version','module','member_id','display_name','parameters','returns'))
    need(isinstance(d['member_id'],str)and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.-]{0,127}',d['member_id'])is not None,'E_EDIT','explicit immutable qualified member identity')
    place(s['source'],d['package'],d['version'],d['module']);f=d['package']+'@'+d['version']+'::'+d['member_id']
    need(f not in m['retired'],'E_ID_RETIRED','retired stable DefID cannot be reused')
    need(f not in base.canonical_defs(s),'E_CONFLICT','stable definition already exists');unique_label(s,f,d['display_name'],m)
    need(isinstance(d['parameters'],list)and len(d['parameters'])<=16 and isinstance(d['returns'],str)and d['returns']in base.up.SCALARS,'E_SCOPE','bounded explicit scalar signature')
    n=s['source']['next_port_serial'];ports={};names=set()
    for p in d['parameters']:
        EXACT(p,('name','type'));need(base.cr.label(p['name'])and p['name']not in names and isinstance(p['type'],str)and p['type']in base.up.SCALARS,'E_EDIT','unique explicit scalar parameter')
        need(n<=base.tp.LIMIT,'E_RESOURCE','stable PortID capacity')
        i='port:'+str(n);n+=1;names.add(p['name']);ports[i]={'name':p['name'],'abi_name':p['name'],'type':p['type']}
    return {'schema':'bind-standard-definition-add-draft-v1','program':pin(s),'design':copy.deepcopy(d),'definition_id':f,'ports':ports,'port_display_order':list(ports),'next_port_serial':n,'private':True,'status':'explicit_body_and_connected_call_sites_required'}

def create(s,req):
    EXACT(req,('op','design','draft_sha256','body','connections'))
    d=add_draft(s,req['design']);need(sha(d)==req['draft_sha256'],'E_STALE','exact definition creation draft')
    f=d['definition_id'];body=req['body'];need(isinstance(body,list)and 0<len(canon(body))<=MAX_DEF_BODY,'E_EDIT','explicit bounded existing canonical statement body')
    need(isinstance(req['connections'],list)and 1<=len(req['connections'])<=MAX_CONNECTIONS,'E_PENDING','explicit connected call sites required')
    old=s['source'];b=copy.deepcopy(old);m=copy.deepcopy(metadata(s));r=copy.deepcopy(s['relation_report']['identity_registry'])
    tab=place(b,d['design']['package'],d['design']['version'],d['design']['module']);tab[d['design']['member_id']]={'ports':d['ports'],'port_display_order':d['port_display_order'],'returns':d['design']['returns'],'body':copy.deepcopy(body)}
    b['next_port_serial']=d['next_port_serial'];seen=set();sites=[]
    for q in req['connections']:
        EXACT(q,('node_id','old_node_sha','bindings'));i=q['node_id'];need(i not in seen,'E_EDIT','duplicate exact connection');seen.add(i)
        v=base.tn.resolve(r,i);owner=v['definition_id'];oldx=base.canon_node(s,i);need(v['kind']=='expr'and base.up.leaf(oldx)and sha(oldx)==q['old_node_sha'],'E_STALE','exact original scalar expression leaf')
        need(owner.split('::',1)[0]==f.split('::',1)[0],'E_SCOPE','private helper may connect only from same exact package')
        need(isinstance(q['bindings'],list),'E_EDIT','explicit ordered direct edges')
        used=set()
        for a in q['bindings']:
            EXACT(a,('port_id','value'));j=a['port_id'];need(j in d['ports']and j not in used and base.up.leaf(a['value']),'E_BIND','exact scalar argument and new PortID');used.add(j)
        need(used==set(d['ports']),'E_PENDING','explicit complete new port bindings')
        path=v['path'];at(base.defs_raw(b)[owner],path[:-1])[path[-1]]={'op':'call','target':f,'args':copy.deepcopy(q['bindings'])};sites.append({'node_id':i,'owner':owner,'path':path,'old_node_sha256':sha(oldx),'new_bindings':copy.deepcopy(q['bindings'])})
    inv=copy.deepcopy(b);del place(inv,d['design']['package'],d['design']['version'],d['design']['module'])[d['design']['member_id']];inv['next_port_serial']=old['next_port_serial']
    for v in sites:at(base.defs_raw(inv)[v['owner']],v['path'][:-1])[v['path'][-1]]=copy.deepcopy(base.canon_node(s,v['node_id']))
    need(canon(inv)==canon(old),'E_DIFF','inverse definition creation changed unrelated source')
    w,_,_=base.wire_from_direct(b);new=base.up.reindex(w,r);m['created'][f]={'created_revision':s['revision']+1};m['display'][f]=d['design']['display_name']
    need(set(r['live'])==set(s['relation_report']['identity_registry']['live'])|set(new),'E_DIFF','creation must preserve all existing stable identities')
    return b,r,m,{'operation':'create_private_definition','definition_id':f,'allocated_port_ids':list(d['ports']),'connected_calls':sites,'allocated_node_ids':new,'retired_node_ids':[]}

def delete_draft(s,d):
    allowed(s);m=metadata(s);EXACT(d,('definition_id','expected_definition_sha'));f=d['definition_id'];ds=base.canonical_defs(s)
    need(f not in m['retired'],'E_ID_RETIRED','retired stable DefID');need(f in ds and f in m['created'],'E_SCOPE','only explicit newly created private definition can retire')
    need(sha(ds[f])==d['expected_definition_sha'],'E_STALE','exact definition fingerprint')
    v,_=base.compat(s);src,orig,defs,r,pr=base.up.state(v);o=orig[f]
    need(base.stable_target(f,s['source']['entry'])!=f if isinstance(s['source']['entry'],str)else True,'E_SCOPE','cannot delete entry')
    entry=s['source']['entry'];need(not isinstance(entry,dict)or entry['package']+'@'+entry['version']+'::'+entry['def']!=f,'E_SCOPE','cannot delete entry')
    pkg=next(p for p in s['source']['packages']if p['id']==o['package']and p['version']==o['version'])
    member=f.split('::',1)[1];need(member not in pkg.get('exports',[]),'E_SCOPE','external/exported function retirement requires explicit complete migration')
    rel=base.up.refs(src,orig,defs,r,pr,f);need(not rel['closures']and not rel['type_refs']and not rel['dynamic'],'E_DYNAMIC','unknown dynamic/closure/type target scope prevents retirement')
    sites=[]
    for z in rel['calls']:
        i=z['call_node_id'];x=base.canon_node(s,i)
        need(z['owner'].split('::',1)[0]==f.split('::',1)[0] and z['owner']!=f,'E_SCOPE','private external/recursive call retirement requires complete migration')
        need(all(base.up.leaf(e['value'])and e['value']['op']=='const'for e in x['args']),'E_SCOPE','deletion may remove only explicit scalar literal evaluation edges; no guessed side-effect preservation')
        sites.append({'node_id':i,'owner':z['owner'],'path':z['path'],'old_node_sha':sha(x),'evaluation_edges':copy.deepcopy(x['args'])})
    return {'schema':'bind-standard-definition-delete-draft-v1','program':pin(s),'design':copy.deepcopy(d),'definition_id':f,'display_name':display(s,f,m),'package':o['package'],'version':o['version'],'module':o['module'],'sites':sites,'retiring_port_ids':list(ds[f]['port_display_order']),'status':'explicit replacement every actual static call required'}

def delete(s,req):
    EXACT(req,('op','design','draft_sha256','replacements'))
    d=delete_draft(s,req['design']);need(sha(d)==req['draft_sha256'],'E_STALE','exact definition retirement draft')
    f=d['definition_id'];m=copy.deepcopy(metadata(s));b=copy.deepcopy(s['source']);r=copy.deepcopy(s['relation_report']['identity_registry']);old=base.canonical_defs(s)[f];all_sites={v['node_id']:v for v in d['sites']};seen=set();removed=[]
    need(isinstance(req['replacements'],list),'E_EDIT','explicit replacement list')
    for q in req['replacements']:
        EXACT(q,('node_id','old_node_sha','value'));i=q['node_id'];need(i in all_sites and i not in seen and q['old_node_sha']==all_sites[i]['old_node_sha'],'E_STALE','exact old static call');seen.add(i)
        need(base.up.leaf(q['value'])and q['value']['op']=='const','E_SCOPE','explicit scalar literal replacement; no inferred result')
        v=all_sites[i];path=tuple(v['path']);at(base.defs_raw(b)[v['owner']],path[:-1])[path[-1]]=copy.deepcopy(q['value'])
        for j,l in list(r['live'].items()):
            if l['definition_id']==v['owner']and len(l['path'])>len(path) and tuple(l['path'][:len(path)])==path:
                del r['live'][j];r['retired'].append(j);removed.append(j)
    need(seen==set(all_sites),'E_PENDING','explicit replacement every actual static call required')
    for i,v in list(r['live'].items()):
        if v['definition_id']==f:del r['live'][i];r['retired'].append(i);removed.append(i)
    del place(b,d['package'],d['version'],d['module'])[f.split('::',1)[1]]
    for i,v in old['ports'].items():b['retired_ports'][i]={'definition_id':f,'name':v['abi_name'],'type':v['type'],'retired_revision':s['revision']+1}
    created=m['created'].pop(f);m['retired'][f]={**created,'retired_revision':s['revision']+1,'last_display_name':d['display_name']};m['display'].pop(f,None)
    w,_,_=base.wire_from_direct(b);new=base.up.reindex(w,r);need(not new,'E_DIFF','retirement must not allocate substitute identities')
    inv=copy.deepcopy(b);place(inv,d['package'],d['version'],d['module'])[f.split('::',1)[1]]=copy.deepcopy(old)
    for i in old['ports']:del inv['retired_ports'][i]
    for v in d['sites']:at(base.defs_raw(inv)[v['owner']],v['path'][:-1])[v['path'][-1]]=copy.deepcopy(base.canon_node(s,v['node_id']))
    need(canon(inv)==canon(s['source']),'E_DIFF','inverse deletion changed unrelated canonical program')
    return b,r,m,{'operation':'retire_private_definition','definition_id':f,'retired_port_ids':d['retiring_port_ids'],'replaced_calls':d['sites'],'retired_node_ids':sorted(removed,key=base.tn.serial),'allocated_node_ids':[]}

def rename(s,req):
    EXACT(req,('op','definition_id','expected_definition_sha','old_display_name','new_display_name'));f=req['definition_id'];m=copy.deepcopy(metadata(s));ds=base.canonical_defs(s)
    need(f not in m['retired'],'E_ID_RETIRED','retired stable DefID');need(f in ds and sha(ds[f])==req['expected_definition_sha']and display(s,f,m)==req['old_display_name'],'E_STALE','exact live definition and display label')
    unique_label(s,f,req['new_display_name'],m);m['display'][f]=req['new_display_name']
    return s['source'],s['relation_report']['identity_registry'],m,{'operation':'rename_definition_display_only','definition_id':f,'old_display_name':req['old_display_name'],'new_display_name':req['new_display_name'],'stable_def_id_unchanged':True,'canonical_source_unchanged':True}

def query(s,req):
    rel=req.get('relation');m=metadata(s)
    if rel=='standard-definition-add-draft':
        EXACT(req,('relation','design'),('max_bytes',));d=add_draft(s,req['design']);out={'ok':True,'program':pin(s),'draft':d,'draft_sha256':sha(d)}
    elif rel=='standard-definition-delete-draft':
        EXACT(req,('relation','design'),('max_bytes',));d=delete_draft(s,req['design']);out={'ok':True,'program':pin(s),'draft':d,'draft_sha256':sha(d)}
    elif rel=='standard-definition-identity':
        EXACT(req,('relation','definition_id'),('max_bytes',));f=req['definition_id'];out={'ok':True,'program':pin(s),'definition_id':f}
        if f in m['retired']:out.update(status='retired',**m['retired'][f])
        else:need(f in base.canonical_defs(s),'E_REFERENCE','stable definition');out.update(status='live',display_name=display(s,f,m),created_revision=m['created'].get(f,{}).get('created_revision',1))
    else:
        out=st.query(s,req)
        if rel=='standard-definition':out['display_name']=display(s,req['definition_id'],m)
        if rel=='standard-project':out['created_definition_count']=len(m['created']);out['retired_definition_count']=len(m['retired'])
    n=req.get('max_bytes',65536);need(type(n)is int and 512<=n<=65536 and len(canon(out))+1<=n,'E_BUDGET','bounded definition lifecycle query');return out

class Engine(st.Engine):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);p=Path(__file__).resolve();self.components['definition_lifecycle_editor']=p;self.pins['definition_lifecycle_editor']=file_sha(p);self.verify_pins()
class Profile(st.Profile):
    def __init__(self,policy,core=base.bn.CORE,core_sha=base.bn.CORE_SHA):
        self.policy=policy;self.engine=Engine(policy,core,core_sha)
    def initialize(self,s):
        g,r=super().initialize(s);return g,{**r,'editor_profile':PROFILE,'definition_lifecycle':{'schema':REG,'created':{},'retired':{},'display':{}}}
    def verify_snapshot(self,s):
        need(s['relation_report']['editor_profile']==PROFILE,'E_STORE','exact definition lifecycle authority');metadata(s)
        return super().verify_snapshot({**s,'relation_report':{**s['relation_report'],'editor_profile':st.PROFILE}})
    def plan(self,s,req):
        if req.get('op')not in (ADD,DELETE,RENAME):
            b,p,r=super().plan(s,req);r={**r,'editor_profile':PROFILE,'definition_lifecycle':copy.deepcopy(metadata(s))};r.pop('preview_token');r['preview_token']=sha(r);return b,p,r
        b,r,m,c=(create if req['op']==ADD else delete if req['op']==DELETE else rename)(s,req)
        p=self.engine.prepare(b,s['revision']+1)
        tr=self.engine.call(self.engine.lower(b),s['revision']+1,'translate')
        need(tr['checked_ir_sha256']==p['check']['checked_ir_sha256']and sha(tr['ir'])==tr['checked_ir_sha256'],'E_PIN','actual independent checked transport')
        actual={v['id']for v in tr['ir']['functions']}
        if req['op']==ADD:need(c['definition_id']in actual,'E_PENDING','new helper must actually link and check')
        if req['op']==DELETE:need(c['definition_id']not in actual,'E_DIFF','retired definition still linked')
        report={'schema':'bind-flat-preview-v1','editor_profile':PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':c,'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r,'definition_lifecycle':m}
        report['preview_token']=sha(report);return b,p,report
