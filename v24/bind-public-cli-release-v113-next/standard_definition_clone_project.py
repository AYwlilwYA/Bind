"""Versioned authoring extension to the existing exact definition migration editor.
One canonical Bind 0.1 graph, original Project/Gate/CAS; no new language mode.
"""
from __future__ import annotations
import copy,re
from pathlib import Path
from flat_profile import need,pin,sha,canon,at,file_sha
import standard_existing_definition_project as prev
import standard_definition_project as v
import standard_direct_large as base

PROFILE=prev.PROFILE
OP='standard_definition_clone_v1'
AUDIT='bind-definition-clone-history-v1'
EXACT=base.bn.exact
MAX_NODES=1024
MAX_SITES=64

def history(s):
    m=s['relation_report']['definition_clone_history'];EXACT(m,('schema','clones'));need(m['schema']==AUDIT and isinstance(m['clones'],dict),'E_STORE','exact clone history envelope')
    live=base.canonical_defs(s);meta=v.metadata(s);r=s['relation_report']['identity_registry']
    for f,a in m['clones'].items():
        EXACT(a,('clone_revision','source_definition_id','source_definition_sha256','cloned_definition_sha256','port_mapping','node_mapping','retargeted_calls'))
        need(type(a['clone_revision']) is int and 2<=a['clone_revision']<=s['revision'] and (f in meta['created'] or f in meta['retired']) and a['source_definition_id']!=f,'E_STORE','exact historical created clone identity')
        need(all(isinstance(a[k],str) and len(a[k])==64 for k in ('source_definition_sha256','cloned_definition_sha256')),'E_STORE','exact clone structural fingerprints')
        need(isinstance(a['port_mapping'],list) and isinstance(a['node_mapping'],list)and 0<len(a['node_mapping'])<=MAX_NODES and isinstance(a['retargeted_calls'],list)and 0<len(a['retargeted_calls'])<=MAX_SITES,'E_STORE','bounded original clone provenance')
        for x in a['port_mapping']:EXACT(x,('source_port_id','new_port_id'))
        for x in a['node_mapping']:EXACT(x,('source_node_id','new_node_id','kind','relative_path','source_node_sha256','new_node_sha256'))
        need(len({x['source_port_id']for x in a['port_mapping']})==len({x['new_port_id']for x in a['port_mapping']})==len(a['port_mapping']) and len({x['source_node_id']for x in a['node_mapping']})==len({x['new_node_id']for x in a['node_mapping']})==len(a['node_mapping']),'E_STORE','exact bijective provenance identities')
        if a['clone_revision']==s['revision']:
            need(f in live and a['source_definition_id']in live and sha(live[f])==a['cloned_definition_sha256'] and sha(live[a['source_definition_id']])==a['source_definition_sha256'],'E_STORE','creation revision clone/source exact')
            for x in a['node_mapping']:
                oi,ni=x['source_node_id'],x['new_node_id'];path=x['relative_path']
                need(r['live'].get(oi)=={'definition_id':a['source_definition_id'],'path':path,'kind':x['kind']}and r['live'].get(ni)=={'definition_id':f,'path':path,'kind':x['kind']},'E_STORE','exact clone NodeID mapping at creation')
                need(sha(at(live[a['source_definition_id']],path))==x['source_node_sha256'] and sha(at(live[f],path))==x['new_node_sha256'],'E_STORE','exact actual copied node/clone contents')
            pmap={z['source_port_id']:z['new_port_id']for z in a['port_mapping']};need(set(pmap)==set(live[a['source_definition_id']]['ports']) and set(pmap.values())==set(live[f]['ports']),'E_STORE','complete exact clone port mapping at creation')
            for z in a['retargeted_calls']:
                EXACT(z,('node_id','owner','path','old_node_sha256','ordered_edges'));i=z['node_id'];need(r['live'].get(i)=={'definition_id':z['owner'],'path':z['path'],'kind':'expr'},'E_STORE','exact selected original call identity at creation')
                call=base.canon_node(s,i);need(call.get('op')=='call'and call['target']==f and len(call['args'])==len(z['ordered_edges']),'E_STORE','exact selected clone target at creation')
                for j,(edge,proof)in enumerate(zip(call['args'],z['ordered_edges'])):
                    EXACT(proof,('old_port_id','new_port_id','argument_node_id','evaluation_index','value_sha256'));need(proof['evaluation_index']==j and pmap.get(proof['old_port_id'])==proof['new_port_id']==edge['port_id'] and sha(edge['value'])==proof['value_sha256'] and r['live'].get(proof['argument_node_id'])=={'definition_id':z['owner'],'path':z['path']+['args',j,'value'],'kind':'expr'},'E_STORE','exact retained ordered operand proof at creation')
    return m

def source_rows(s,f):
    return {i:z for i,z in s['relation_report']['identity_registry']['live'].items() if z['definition_id']==f}
def prefix(a,b):return len(a)<=len(b)and tuple(a)==tuple(b[:len(a)])

def draft(s,d):
    v.allowed(s);history(s);m=v.metadata(s)
    EXACT(d,('source_definition_id','expected_source_definition_sha','package','version','module','member_id','display_name','selected_calls'))
    f=d['source_definition_id'];ds=base.canonical_defs(s)
    need(f in ds and sha(ds[f])==d['expected_source_definition_sha'],'E_STALE','exact existing original definition')
    orig,_=base.up.views(base.wire_from_direct(s['source'])[0]);o=orig[f];prev.private(s,f,o)
    old=ds[f]
    need(set(old)=={'ports','port_display_order','returns','body'}and len(old['ports'])<=32 and len(canon(old['body']))<=v.MAX_DEF_BODY,'E_SCOPE','bounded ordinary nongeneric single-return existing definition')
    need(isinstance(d['member_id'],str)and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.-]{0,127}',d['member_id'])is not None,'E_EDIT','explicit fresh private member identity')
    need(d['package']+'@'+d['version']==f.split('::',1)[0],'E_SCOPE','same package private clone and existing module only')
    v.place(s['source'],d['package'],d['version'],d['module'])
    nf=prev.candidate_defid(d);prev.no_reuse(s,d);need(nf not in ds and nf not in m['retired'],'E_CONFLICT','new definition identity must be fresh');v.unique_label(s,nf,d['display_name'],m)
    rows=source_rows(s,f);need(0<len(rows)<=MAX_NODES,'E_RESOURCE','bounded complete source definition graph')
    # Only actual semantic locations (not recursively guessing literal payloads).
    pmap={};n=s['source']['next_port_serial']
    for pid in sorted(old['ports'],key=base.tp.serial):
        need(n<=base.tp.LIMIT,'E_RESOURCE','stable PortID capacity');pmap[pid]='port:'+str(n);n+=1
    cloned=copy.deepcopy(old);cloned['ports']={pmap[i]:copy.deepcopy(z)for i,z in old['ports'].items()};cloned['port_display_order']=[pmap[i]for i in old['port_display_order']]
    targets=[]
    for i,z in rows.items():
        path=z['path'];x=at(cloned,path)
        if not isinstance(x,dict)or z['kind']not in ('expr','stmt'):continue
        op=x.get('op')
        need(op not in ('invoke','closure','attempt','spawn','join','emit','wait','atomic'),'E_SCOPE','unknown invocation/capture/effect/escape cannot be copied implicitly')
        if op in ('ref','bind','unbind'):
            k='id'if op=='ref'else'target';name=x.get(k)
            if isinstance(name,str)and name.startswith('port:'):
                need(name in pmap,'E_REFERENCE','source formal reference must have exact owning PortID');x[k]=pmap[name]
        elif op=='call':
            t=x['target'];need(t in ds and t!=f,'E_SCOPE','recursive self-call cloning requires explicit recursive-target design')
            targets.append({'source_call_node_id':i,'target_definition_id':t,'ordered_port_ids':[a['port_id']for a in x['args']],'source_call_sha256':sha(at(old,path))})
    r=s['relation_report']['identity_registry'];by={(z['definition_id'],tuple(z['path'])):i for i,z in r['live'].items()}
    need(isinstance(d['selected_calls'],list)and 1<=len(d['selected_calls'])<=MAX_SITES,'E_PENDING','explicit selected existing call site(s), no inferred global retarget')
    selected=[];seen=set()
    for a in d['selected_calls']:
        EXACT(a,('node_id','old_node_sha'));i=a['node_id'];need(i not in seen,'E_BIND','duplicate selected call');seen.add(i)
        q=base.tn.resolve(r,i);owner=q['definition_id'];path=q['path'];x=base.canon_node(s,i)
        need(q['kind']=='expr'and x.get('op')=='call'and x.get('target')==f and sha(x)==a['old_node_sha'],'E_STALE','exact selected existing direct call to original source required')
        need(owner!=f and owner.split('::',1)[0]==f.split('::',1)[0],'E_SCOPE','selected call must belong to existing same-package external owner')
        need(not any(z['owner']==owner and (prefix(path,z['path'])or prefix(z['path'],path))for z in selected),'E_SCOPE','overlapping selected calls would change old operand subtrees')
        edges=[];used=set()
        for j,e in enumerate(x['args']):
            pid=e['port_id'];need(pid in pmap and pid not in used,'E_BIND','exact original ordered formal edge');used.add(pid)
            ni=by.get((owner,tuple(path)+('args',j,'value')));need(ni is not None,'E_REFERENCE','exact original operand identity')
            edges.append({'old_port_id':pid,'new_port_id':pmap[pid],'argument_node_id':ni,'evaluation_index':j,'value_sha256':sha(e['value'])})
        need(used==set(pmap),'E_BIND','all original ordered argument ports must be connected')
        selected.append({'node_id':i,'owner':owner,'path':path,'old_node_sha256':sha(x),'ordered_edges':edges})
    return {'schema':'bind-standard-definition-clone-draft-v1','program':pin(s),'design':copy.deepcopy(d),'source_definition_id':f,'new_definition_id':nf,'source_node_count':len(rows),
            'port_mapping':[{'source_port_id':k,'new_port_id':pmap[k]}for k in pmap],'next_port_serial':n,'cloned_definition':cloned,
            'shared_static_calls':targets,'retargeted_calls':selected,'status':'new_private_definition_and_selected_existing_call_targets_only'}

def apply(s,req):
    EXACT(req,('op','design','draft_sha256'));d=draft(s,req['design']);need(sha(d)==req['draft_sha256'],'E_STALE','exact independently reviewed clone draft')
    nf=d['new_definition_id'];f=d['source_definition_id'];a=d['design'];old=s['source'];b=copy.deepcopy(old);r=copy.deepcopy(s['relation_report']['identity_registry']);meta=copy.deepcopy(v.metadata(s));hist=copy.deepcopy(history(s))
    v.place(b,a['package'],a['version'],a['module'])[a['member_id']]=copy.deepcopy(d['cloned_definition']);b['next_port_serial']=d['next_port_serial']
    for z in d['retargeted_calls']:
        x=at(base.defs_raw(b)[z['owner']],z['path']);x['target']=nf
        for e,info in zip(x['args'],z['ordered_edges']):
            need(e['port_id']==info['old_port_id']and sha(e['value'])==info['value_sha256'],'E_DIFF','original ordered operand must remain exact')
            e['port_id']=info['new_port_id']
    inv=copy.deepcopy(b);del v.place(inv,a['package'],a['version'],a['module'])[a['member_id']];inv['next_port_serial']=old['next_port_serial']
    for z in d['retargeted_calls']:at(base.defs_raw(inv)[z['owner']],z['path'][:-1])[z['path'][-1]]=copy.deepcopy(base.canon_node(s,z['node_id']))
    need(canon(inv)==canon(old),'E_DIFF','inverse clone must preserve all unrelated original source')
    w,_,_=base.wire_from_direct(b);fresh=base.up.reindex(w,r);oldr=s['relation_report']['identity_registry']
    need(all(r['live'].get(i)==z for i,z in oldr['live'].items())and r['retired']==oldr['retired'] and set(r['live'])-set(oldr['live'])==set(fresh),'E_DIFF','all preexisting node identities retained')
    by={tuple(z['path']):i for i,z in r['live'].items()if z['definition_id']==nf}
    need(set(by.values())==set(fresh)and len(by)==d['source_node_count'],'E_DIFF','all and only complete cloned body graph identities fresh')
    ds=base.canonical_defs(s);new=base.defs_raw(b)[nf];mapping=[]
    for i,z in source_rows(s,f).items():
        p=z['path'];j=by.get(tuple(p));need(j in fresh and r['live'][j]['kind']==z['kind'],'E_DIFF','actual complete semantic path/kind mapping')
        mapping.append({'source_node_id':i,'new_node_id':j,'kind':z['kind'],'relative_path':p,'source_node_sha256':sha(at(ds[f],p)),'new_node_sha256':sha(at(new,p))})
    meta['created'][nf]={'created_revision':s['revision']+1};meta['display'][nf]=a['display_name']
    hist['clones'][nf]={'clone_revision':s['revision']+1,'source_definition_id':f,'source_definition_sha256':sha(ds[f]),'cloned_definition_sha256':sha(new),'port_mapping':d['port_mapping'],'node_mapping':mapping,'retargeted_calls':d['retargeted_calls']}
    return b,r,meta,hist,{'operation':'clone_private_definition_and_retarget_selected_existing_calls','source_definition_id':f,'new_definition_id':nf,'allocated_port_ids':[z['new_port_id']for z in d['port_mapping']],'allocated_node_ids':fresh,'source_and_other_original_definitions_unchanged':True,'selected_original_call_and_operand_node_ids_preserved':True,'retargeted_calls':d['retargeted_calls'],'shared_static_calls':d['shared_static_calls'],'cloned_node_count':len(mapping)}

def query(s,req):
    if req.get('relation')=='standard-definition-clone-draft':
        EXACT(req,('relation','design'),('max_bytes',));d=draft(s,req['design']);out={'ok':True,'program':pin(s),'draft':d,'draft_sha256':sha(d)}
    elif req.get('relation')=='standard-definition-clone-history':
        EXACT(req,('relation',),('definition_id','max_bytes'));a=history(s);f=req.get('definition_id')
        if f is not None:need(f in a['clones'],'E_REFERENCE','exact recorded clone definition');a={'schema':AUDIT,'clones':{f:a['clones'][f]}}
        out={'ok':True,'program':pin(s),'clone_history':a}
    else:
        out=prev.query(s,req)
        if req.get('relation')=='standard-project':out['definition_clone_count']=len(history(s)['clones'])
    n=req.get('max_bytes',65536);need(type(n)is int and 512<=n<=65536 and len(canon(out))+1<=n,'E_BUDGET','bounded complete clone query')
    return out

class Engine(prev.Engine):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);p=Path(__file__).resolve();self.components['definition_clone_editor']=p;self.pins['definition_clone_editor']=file_sha(p);self.verify_pins()
class Profile(prev.Profile):
    def __init__(self,policy,core=base.bn.CORE,core_sha=base.bn.CORE_SHA):self.policy=policy;self.engine=Engine(policy,core,core_sha)
    def initialize(self,s):
        g,r=super().initialize(s);return g,{**r,'definition_clone_history':{'schema':AUDIT,'clones':{}}}
    def verify_snapshot(self,s):history(s);return super().verify_snapshot(s)
    def plan(self,s,req):
        if req.get('op')!=OP:
            b,p,r=super().plan(s,req);r={**r,'definition_clone_history':copy.deepcopy(history(s))};r.pop('preview_token');r['preview_token']=sha(r);return b,p,r
        b,r,m,h,c=apply(s,req);p=self.engine.prepare(b,s['revision']+1)
        tr=self.engine.call(self.engine.lower(b),s['revision']+1,'translate');need(tr['checked_ir_sha256']==p['check']['checked_ir_sha256']==sha(tr['ir']),'E_PIN','actual independently checked transport')
        actual={z['id']for z in tr['ir']['functions']};need({c['source_definition_id'],c['new_definition_id']}<=actual,'E_PENDING','both original and independent clone must actually remain linked')
        report={'schema':'bind-flat-preview-v1','editor_profile':PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':c,'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r,'definition_lifecycle':m,'original_definition_retirements':copy.deepcopy(prev.history(s)),'definition_clone_history':h}
        report['preview_token']=sha(report);return b,p,report
