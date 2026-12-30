"""Delete a private ordinary stable PortID with exact all-call migration.
No new language rules; existing direct ordered edges and original Gate/CAS.
"""
from __future__ import annotations
import copy
from pathlib import Path
from flat_profile import need,pin,sha,canon,at,file_sha
import standard_control_clipboard_project as prev
from standard_control_clipboard_project import base,previous,v,EXACT,prefix
PROFILE='standard-0.1-workbench-direct-signature-lifecycle'
AUDIT='bind-standard-static-port-retirement-history-v1'
OP='standard_signature_delete_v1'

def draft(s,d):
    EXACT(d,('definition_id','expected_definition_sha','port_id'))
    v.allowed(s);f=d['definition_id'];pid=d['port_id'];ds=base.canonical_defs(s)
    need(pid not in s['source']['retired_ports'],'E_ID_RETIRED','stable PortID already retired')
    need(f in ds and sha(ds[f])==d['expected_definition_sha'],'E_STALE','exact canonical definition fingerprint')
    fn=ds[f];need(pid in fn['ports'],'E_REFERENCE','exact live owned PortID')
    compat,_=base.compat(s);src,orig,defs,r,pr=base.up.state(compat);previous.private(s,f,orig[f])
    rel=base.up.refs(src,orig,defs,r,pr,f);need(not rel['closures']and not rel['type_refs'],'E_DYNAMIC','closure/interface dependencies require explicit migration')
    old_names=set(defs[f]['params']);new_names=old_names-{fn['ports'][pid]['abi_name']}
    excluded=[]
    for z in rel['dynamic']:
        args=set(z['argument_ports']);need(args-old_names and args-new_names,'E_DYNAMIC','dynamic invocation could target old/new signature');excluded.append(z['node_id'])
    sites=[];removed=set()
    for site in rel['calls']:
        owner=site['owner'];path=tuple(site['path']);x=at(ds[owner],path);edges=x['args']
        matches=[a for a in site['evaluation_edges']if a['port_identity']==pid]
        need(len(matches)==1,'E_DIFF','single exact ordered argument edge for retired port')
        e=matches[0];j=e['evaluation_index'];val=edges[j]['value'];need(edges[j]['port_id']==pid,'E_DIFF','canonical stable port edge differs')
        # Dropping an evaluated subtree could change effects, failures or order.
        # Admit only scalar literal or an exact frame input read, not arbitrary local
        # reads or computation even if advertised pure.
        safe=base.up.leaf(val)and (val['op']=='const' or val['id']in ds[owner]['ports'])
        need(safe,'E_SCOPE','port argument removal is only proven scalar literal or exact existing input read')
        removed.add(e['argument_node_id'])
        sites.append({'owner':owner,'call_node_id':site['call_node_id'],'path':site['path'],'old_node_sha':sha(x),'argument_node_id':e['argument_node_id'],'old_argument_sha':sha(val),'argument_value':copy.deepcopy(val),'removed_port_id':pid,'removed_evaluation_index':j,'old_ordered_port_ids':[a['port_id']for a in edges],'surviving_ordered_port_ids':[a['port_id']for a in edges if a['port_id']!=pid],'surviving_argument_node_ids':[a['argument_node_id']for a in site['evaluation_edges']if a['port_identity']!=pid]})
    refs=[]
    for i,z in r['live'].items():
        if z['definition_id']!=f or z['kind']!='expr' or i in removed:continue
        x=at(fn,z['path'])
        if x.get('op')=='ref' and x['id']==pid:refs.append({'node_id':i,'path':z['path'],'old_node_sha':sha(x)})
    return {'schema':'bind-standard-static-port-delete-draft-v1','program':pin(s),'design':copy.deepcopy(d),'retiring_port':{'port_id':pid,**copy.deepcopy(fn['ports'][pid])},'display_index':fn['port_display_order'].index(pid),'sites':sites,'body_references':refs,'excluded_dynamic_invokes':excluded,'scope':'explicit exact all static edge removals of non-effectful literal/input read and every surviving reference replacement'}

def replacement(fn,pid,x):
    need(base.up.leaf(x),'E_SCOPE','explicit scalar leaf or remaining input PortID required')
    old=fn['ports'][pid]['type']
    if x['op']=='ref':
        need(x['id']!=pid and x['id']in fn['ports'],'E_REFERENCE','explicit live remaining input PortID only');t=fn['ports'][x['id']]['type']
    else:t=prev.literal_type(x['value']);need(t is not None,'E_TYPE','explicit known scalar literal')
    need(old=='any' or canon(t)==canon(old),'E_TYPE','replacement type differs from retired formal')
    return copy.deepcopy(x)

def edit(s,req):
    EXACT(req,('op','design','draft_sha256','removals','body_replacements'));d=draft(s,req['design']);need(sha(d)==req['draft_sha256'],'E_STALE','exact signature deletion draft')
    f=d['design']['definition_id'];pid=d['design']['port_id'];ds=base.canonical_defs(s);fn=ds[f]
    by={z['call_node_id']:z for z in d['sites']};got=set()
    need(isinstance(req['removals'],list),'E_EDIT','explicit static removal list')
    for x in req['removals']:
        EXACT(x,('call_node_id','old_node_sha','argument_node_id','old_argument_sha'));i=x['call_node_id']
        need(i in by and i not in got and all(x[k]==by[i][k]for k in ('old_node_sha','argument_node_id','old_argument_sha')),'E_STALE','exact static argument removal authorization');got.add(i)
    need(got==set(by),'E_PENDING','every actual static call argument removal needs explicit authorization')
    rb={z['node_id']:z for z in d['body_references']};vals={}
    need(isinstance(req['body_replacements'],list),'E_EDIT','explicit body reference replacements list')
    for x in req['body_replacements']:
        EXACT(x,('node_id','old_node_sha','value'));i=x['node_id']
        need(i in rb and i not in vals and x['old_node_sha']==rb[i]['old_node_sha'],'E_STALE','exact surviving body reference replacement')
        vals[i]=replacement(fn,pid,x['value'])
    need(set(vals)==set(rb),'E_PENDING','every surviving retired-port body reference must be explicitly replaced')
    b=copy.deepcopy(s['source']);bd=base.defs_raw(b);r=copy.deepcopy(s['relation_report']['identity_registry']);r0=s['relation_report']['identity_registry']
    # Replacements first at old exact paths. Calls deepest-first so nested
    # surviving call paths remain valid until an enclosing argument is shifted.
    for i,x in vals.items():
        p=rb[i]['path'];at(bd[f],p[:-1])[p[-1]]=x
    sites=sorted(d['sites'],key=lambda z:len(z['path']),reverse=True)
    byowner={}
    for z in sites:
        owner=z['owner'];p=tuple(z['path']);j=z['removed_evaluation_index'];x=at(bd[owner],p)
        need(x['args'][j]['port_id']==pid,'E_DIFF','retiring exact old argument edge');x['args'].pop(j)
        byowner.setdefault(owner,[]).append((p,j))
    oldp=bd[f]['ports'].pop(pid);bd[f]['port_display_order'].remove(pid)
    b['retired_ports'][pid]={'definition_id':f,'name':oldp['abi_name'],'type':oldp['type'],'retired_revision':s['revision']+1}
    # Verify exact inverse source: restore enclosing argument first, then
    # nested calls using restored original paths; then explicit body leaves.
    inv=copy.deepcopy(b);idfn=base.defs_raw(inv);idfn[f]['ports'][pid]=copy.deepcopy(oldp);idfn[f]['port_display_order'].insert(d['display_index'],pid);del inv['retired_ports'][pid]
    for z in reversed(sites):at(idfn[z['owner']],z['path'])['args'].insert(z['removed_evaluation_index'],{'port_id':pid,'value':copy.deepcopy(z['argument_value'])})
    for i,z in rb.items():
        p=z['path'];at(idfn[f],p[:-1])[p[-1]]={'op':'ref','id':pid}
    need(canon(inv)==canon(s['source']),'E_DIFF','signature retirement changed unrelated canonical source')
    # Original path coordinate space: compose each ancestor argument removal.
    # A deleted subtree must be only the approved non-effectful single leaf.
    retired=[];shifted=[]
    for i,z in list(r['live'].items()):
        old=tuple(z['path']);new=list(old);dead=False
        for p,j in byowner.get(z['definition_id'],[]):
            n=len(p)
            if len(old)>n+1 and old[:n]==p and old[n]=='args':
                k=old[n+1];need(type(k)is int,'E_STORE','exact ordered edge coordinate')
                if k==j:dead=True;break
                if k>j:new[n+1]=k-1
        if dead:
            del r['live'][i];r['retired'].append(i);retired.append(i)
        elif tuple(new)!=old:
            z['path']=new;shifted.append(i)
    need(set(retired)=={z['argument_node_id']for z in d['sites']},'E_DIFF','only approved leaf argument identities retired')
    w,_,_=base.wire_from_direct(b);new=base.up.reindex(w,r);need(not new and set(r['live'])==set(r0['live'])-set(retired),'E_DIFF','no unrelated stable identity changed or allocated')
    invrows={base.tn.loc(z):i for i,z in r['live'].items()}
    for z in d['sites']:
        c=r['live'][z['call_node_id']];p=tuple(c['path']);x=at(bd[z['owner']],p)
        need(x['target']==f and [a['port_id']for a in x['args']]==z['surviving_ordered_port_ids'],'E_DIFF','surviving ordered static call edge sequence changed')
        need([invrows[z['owner'],p+('args',j,'value')]for j in range(len(x['args']))]==z['surviving_argument_node_ids'],'E_DIFF','surviving argument NodeID changed')
    for i,x in vals.items():need(canon(at(bd[f],r['live'][i]['path']))==canon(x),'E_DIFF','same stable body leaf not replaced')
    audit={'definition_id':f,'port_id':pid,'retired_revision':s['revision']+1,'old_definition_sha256':d['design']['expected_definition_sha'],'old_display_name':oldp['name'],'old_abi_name':oldp['abi_name'],'old_type':oldp['type'],'old_display_index':d['display_index'],'sites':d['sites'],'body_replacements':[{**rb[i],'value':copy.deepcopy(x),'new_node_sha':sha(x)}for i,x in vals.items()],'retired_node_ids':sorted(retired,key=base.tn.serial),'shifted_node_ids':sorted(shifted,key=base.tn.serial),'surviving_eval_order_preserved':True}
    return b,r,audit

def history(s):
    h=s['relation_report']['static_port_retirements'];EXACT(h,('schema','items'));need(h['schema']==AUDIT and isinstance(h['items'],dict),'E_STORE','exact static port retirement history')
    r=s['relation_report']['identity_registry'];ret=s['source']['retired_ports']
    for i,z in h['items'].items():
        EXACT(z,('definition_id','port_id','retired_revision','old_definition_sha256','old_display_name','old_abi_name','old_type','old_display_index','sites','body_replacements','retired_node_ids','shifted_node_ids','surviving_eval_order_preserved'))
        need(i==z['port_id'] and i in ret and ret[i]=={'definition_id':z['definition_id'],'name':z['old_abi_name'],'type':z['old_type'],'retired_revision':z['retired_revision']} and type(z['retired_revision'])is int and 2<=z['retired_revision']<=s['revision'] and z['surviving_eval_order_preserved']is True and set(z['retired_node_ids'])<=set(r['retired']),'E_STORE','stable retired PortID/argument identity history')
    return h

def query(s,req):
    rel=req.get('relation')
    if rel=='standard-signature-delete-draft':
        EXACT(req,('relation','design'),('max_bytes',));d=draft(s,req['design']);out={'ok':True,'program':pin(s),'draft':d,'draft_sha256':sha(d)}
    elif rel=='standard-signature-retirement-history':
        EXACT(req,('relation',),('max_bytes',));out={'ok':True,'program':pin(s),'history':history(s)}
    else:return prev.query(s,req)
    n=req.get('max_bytes',65536);need(type(n)is int and 512<=n<=262144 and len(canon(out))+1<=n,'E_BUDGET','bounded exact signature retirement query');return out

class Engine(prev.Engine):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);p=Path(__file__).resolve();self.components['static_signature_lifecycle']=p;self.pins['static_signature_lifecycle']=file_sha(p);self.verify_pins()
class Profile(prev.Profile):
    def __init__(self,policy,core=base.bn.CORE,core_sha=base.bn.CORE_SHA):
        self.policy=policy;self.engine=Engine(policy,core,core_sha)
    def initialize(self,s):
        g,r=super().initialize(s);return g,{**r,'editor_profile':PROFILE,'static_port_retirements':{'schema':AUDIT,'items':{}}}
    def verify_snapshot(self,s):
        need(s['relation_report']['editor_profile']==PROFILE,'E_STORE','exact static signature lifecycle authority');history(s)
        return super().verify_snapshot({**s,'relation_report':{**s['relation_report'],'editor_profile':prev.PROFILE}})
    def plan(self,s,req):
        if req.get('op')!=OP:
            b,p,r=super().plan(s,req);r={**r,'editor_profile':PROFILE,'static_port_retirements':copy.deepcopy(history(s))};r.pop('preview_token');r['preview_token']=sha(r);return b,p,r
        b,r,a=edit(s,req);h=copy.deepcopy(history(s));h['items'][a['port_id']]=a
        p=self.engine.prepare(b,s['revision']+1);tr=self.engine.call(self.engine.lower(b),s['revision']+1,'translate')
        need(tr['checked_ir_sha256']==p['check']['checked_ir_sha256']and sha(tr['ir'])==tr['checked_ir_sha256'],'E_PIN','actual independently checked port retirement transport')
        live={x['id']for x in tr['ir']['functions']};need(a['definition_id']in live and all(z['owner']in live for z in a['sites']),'E_PENDING','edited definition/call owners must actually link and check')
        report={'schema':'bind-flat-preview-v1','editor_profile':PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':{'operation':'retire_static_port','audit':a},'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r,'definition_lifecycle':copy.deepcopy(v.metadata(s)),'original_definition_retirements':copy.deepcopy(previous.history(s)),'clipboard_pastes':copy.deepcopy(prev.history(s)),'static_port_retirements':h}
        report['preview_token']=sha(report);return b,p,report
