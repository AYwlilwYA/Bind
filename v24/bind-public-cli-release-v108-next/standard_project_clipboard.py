"""Cross-project graph clipboard. Source is verified by read-only workspace callback.
Target Project alone owns allocation, independent Gate and compare-and-swap.
"""
from __future__ import annotations
import copy,re
from pathlib import Path
from flat_profile import need,pin,sha,canon,at,file_sha
import standard_control_clipboard_project as control
from standard_control_clipboard_project import base,st,v,previous,EXACT,prefix,owner_objects,names,bound_value
PROFILE='standard-0.1-workbench-direct-project-clipboard'
AUDIT='bind-cross-project-clipboard-history-v1'
OP='standard_cross_paste_graph_v1'
MAX_PASTES=128

SOURCE_PROFILES={'standard-0.1-workbench-direct-large','standard-0.1-workbench-direct-statement','standard-0.1-workbench-direct-definition','standard-0.1-workbench-direct-definition-migration','standard-0.1-workbench-direct-clipboard',control.PROFILE,PROFILE}

def ordinary_type(t):
    # No cross-store nominal identity equivalence, generic placeholder, dynamic any,
    # state/capability or callable signature guess. Exact structural subset only.
    if isinstance(t,str):return t in ('unit','bool','i64','text')
    if not isinstance(t,dict)or len(t)!=1:return False
    k,x=next(iter(t.items()))
    if k in ('list','map'):return ordinary_type(x)
    if k in ('record','sum'):return isinstance(x,dict)and all(isinstance(n,str)and ordinary_type(y)for n,y in x.items())
    return False

def admitted(s):
    need(s['source']['role_scope']==[] and s['source']['types']=={},'E_SCOPE','cross-project nominal/role/type-table identity needs explicit future mapping')
    need(s['relation_report']['editor_profile']in SOURCE_PROFILES,'E_SCOPE','exact ordinary pure unlocked source authority only')
    g=s['gate'];c=g['checked']
    need(g['status']=='tested' and c['independent_transport_verified'] and c['effect_mask']==0 and not c['may_pause'] and not c['requires_atomic'],'E_SCOPE','independently checked ordinary pure source only')

def exported(s,f):
    pkg,ver=f.split('::',1)[0].split('@')
    p=next((p for p in s['source']['packages']if p['id']==pkg and p['version']==ver),None)
    return p is not None and f.split('::',1)[1]in p.get('exports',[])

def verified_copy(reader,s,workspace,source_program,selection):
    need(callable(reader),'E_SCOPE','explicit local read-only source Workspace reader required')
    need(isinstance(workspace,str) and Path(workspace).is_absolute(),'E_INPUT','explicit absolute local source Workspace path required')
    need(isinstance(source_program,dict) and source_program.get('store_id')!=s['store_id'],'E_SCOPE','cross-project operation requires distinct StoreID; use ordinary clipboard for same store')
    src,linked=reader(workspace,source_program)
    admitted(src);admitted(s)
    need(canon(pin(src))==canon(source_program),'E_STALE','actual exact source historical ProgramPin differs')
    t=control.copy_template(src,selection)
    need(t['source_definition_id']in linked and all(z['definition_id']in linked for z in t['static_targets']),'E_PENDING','source owner/static dependencies must be actually linked/checked')
    for z in t['external_values']:need(ordinary_type(z['type']),'E_SCOPE','explicit cross-project external type identity unavailable')
    for z in t['nodes']:
        if z['kind']!='expr':continue
        rp=z['relative_path'];x=at(t['graph'],rp)if rp else t['graph']
        for k in ('type','to'):
            if k in x:need(ordinary_type(x[k]),'E_SCOPE','cross-project explicit expression type identity unavailable')
    return src,t

def static_mappings(src,s,d,t):
    given=d['static_target_bindings'];need(isinstance(given,list),'E_EDIT','explicit static target mapping list required')
    old={a['definition_id']:a for a in t['static_targets']};mapped={};used=set();ds=base.canonical_defs(s);ss=base.canonical_defs(src)
    for a in given:
        EXACT(a,('source_definition_id','destination_definition_id','ports'))
        f,g=a['source_definition_id'],a['destination_definition_id']
        need(f in old and f not in mapped,'E_BIND','exact source static target once')
        need(g in ds and g not in used,'E_REFERENCE','explicit distinct existing destination static target required')
        need(exported(src,f) and exported(s,g),'E_SCOPE','cross-project private static target is not a transferable grant')
        x,y=ss[f],ds[g];xp,yp=x['ports'],y['ports']
        need(not x.get('type_params')and not y.get('type_params'),'E_SCOPE','cross-project generic interface witness not supported')
        for k in ('returns','exits'):
            need((k in x)==(k in y)and canon(x.get(k))==canon(y.get(k)),'E_TYPE','mapped static result contract differs')
            if k=='returns'and k in x:need(ordinary_type(x[k]),'E_SCOPE','cross-project static return type identity unavailable')
            if k=='exits'and k in x:need(isinstance(x[k],dict)and all(ordinary_type(t)for t in x[k].values()),'E_SCOPE','cross-project static exit type identity unavailable')
        need(isinstance(a['ports'],list),'E_EDIT','explicit complete static port binding list')
        pm={};destset=set()
        for z in a['ports']:
            EXACT(z,('source_port_id','destination_port_id'));i,j=z['source_port_id'],z['destination_port_id']
            need(i in xp and i not in pm and j in yp and j not in destset,'E_BIND','one-to-one actual static PortID mapping')
            need(ordinary_type(xp[i]['type']) and canon(xp[i]['type'])==canon(yp[j]['type']),'E_TYPE','mapped static port type differs or is not exact ordinary')
            pm[i]=j;destset.add(j)
        need(set(pm)==set(xp) and destset==set(yp),'E_PENDING','explicit full static port bijection required')
        mapped[f]={'source_definition_id':f,'destination_definition_id':g,'source_definition_sha256':sha(x),'destination_definition_sha256':sha(y),'source_signature_sha256':old[f]['signature_sha256'],'destination_signature_sha256':control.static_fact(s,g)['signature_sha256'],'port_mapping':pm}
        used.add(g)
    need(set(mapped)==set(old),'E_PENDING','explicit destination DefID/PortID mapping required for every static source target')
    return mapped

def draft(s,d,reader):
    EXACT(d,('source_workspace','template','template_sha256','destination','external_bindings','static_target_bindings'),('local_names','result_name'))
    raw=d['template'];need(isinstance(raw,dict)and raw.get('schema')==control.SCHEMA and sha(raw)==d['template_sha256'],'E_STALE','exact control clipboard template digest')
    src,t=verified_copy(reader,s,d['source_workspace'],raw['source_program'],raw['selection'])
    need(canon(raw)==canon(t),'E_STALE','actual exact historical copied source differs from template')
    need(not t['unknown_external'],'E_PENDING','external source local identity/type not independently established')
    sm=static_mappings(src,s,d,t);dest=d['destination'];EXACT(dest,('block_id','old_block_sha','previous_statement_id','next_statement_id'))
    f,path,old,rows=st.block(s,dest['block_id']);need(sha(old)==dest['old_block_sha'],'E_STALE','exact destination block changed')
    ids=[z['statement_id']for z in rows];slots=[j for j in range(len(ids)+1)if (ids[j-1]if j else None)==dest['previous_statement_id']and (ids[j]if j<len(ids)else None)==dest['next_statement_id']]
    need(len(slots)==1,'E_STALE','exact destination neighbors not adjacent');j=slots[0]
    fn,_=owner_objects(s,f);_,used=names(s,f)
    ext={q['source_port_id']:q for q in t['external_values']};values={};facts=[]
    need(isinstance(d['external_bindings'],list),'E_EDIT','explicit external bindings list')
    for a in d['external_bindings']:
        EXACT(a,('source_port_id','value'));i=a['source_port_id'];need(i in ext and i not in values,'E_BIND','exact source external port once')
        typ=bound_value(fn,ext[i]['type'],a['value']);values[i]=copy.deepcopy(a['value']);facts.append({'source_port_id':i,'source_type':ext[i]['type'],'destination_type':typ,'destination_value':copy.deepcopy(a['value']),'destination_value_sha256':sha(a['value']),'source_reference_node_ids':list(ext[i]['reference_node_ids'])})
    need(set(values)==set(ext),'E_PENDING','explicit binding required for every external source PortID')
    locs={q['source_binding_node_id']:q for q in t['local_bindings']};mapping={};explicit=d.get('local_names',[]);need(isinstance(explicit,list),'E_EDIT','explicit local name mapping list')
    for a in explicit:
        EXACT(a,('source_binding_node_id','new_name'));i=a['source_binding_node_id'];n=a['new_name'];need(i in locs and i not in mapping and base.cr.label(n)and n not in used,'E_CONFLICT','new local binding label conflicts or is not exact');mapping[i]=n;used.add(n)
    serial=s['relation_report']['identity_registry']['next_id']
    def fresh(n,k):
        raw=re.sub('[^A-Za-z0-9_]','_',n)[0:32] or 'value';stem='copy_'+str(serial)+'_'+str(k)+'_'+raw;x=stem;k2=0
        while x in used:k2+=1;x=stem+'_'+str(k2)
        need(base.cr.label(x),'E_RESOURCE','fresh local label limit');used.add(x);return x
    for k,(i,a)in enumerate(locs.items()):
        if i not in mapping:mapping[i]=fresh(a['source_name'],k)
    g=copy.deepcopy(t['graph'])
    for z in t['nodes']:
        rp=z['relative_path'];x=at(g,rp)if rp else g
        if z['source_node_id']in mapping:
            if z['kind']=='stmt':x['target']=mapping[z['source_node_id']]
            elif z['kind']=='binder':at(g,rp[:-1])[rp[-1]]=mapping[z['source_node_id']]
            else:raise base.Error('E_DIFF','unknown local declaration identity')
        if 'internal_write_binding_node_id'in z:x['target']=mapping[z['internal_write_binding_node_id']]
        if 'internal_binding_node_id'in z:x['id']=mapping[z['internal_binding_node_id']]
        if 'static_target_def_id'in z:
            m=sm[z['static_target_def_id']];x['target']=m['destination_definition_id']
            for edge in x['args']:edge['port_id']=m['port_mapping'][edge['port_id']]
        if 'external_port_id'in z:
            y=copy.deepcopy(values[z['external_port_id']])
            if not rp:g=y
            else:at(g,rp[:-1])[rp[-1]]=y
    result=None
    if t['kind']=='expression':
        n=d.get('result_name')
        if n is None:n=fresh('expression',0)
        else:need(base.cr.label(n)and n not in used,'E_CONFLICT','new expression result binding collides')
        result=n;g=[{'op':'bind','target':n,'value':g}]
    else:need('result_name'not in d,'E_EDIT','result binding name is only for expression paste')
    return {'schema':'bind-cross-project-clipboard-paste-draft-v1','program':pin(s),'design':copy.deepcopy(d),'verified_source_program':t['source_program'],'source_definition_id':t['source_definition_id'],'source_selection':t['selection'],'template_sha256':d['template_sha256'],'destination_definition_id':f,'destination_path':list(path),'destination_block_id':dest['block_id'],'destination_index':j,'local_name_mapping':mapping,'expression_result_name':result,'external_bindings':facts,'static_targets':list(sm.values()),'inserted_statements':g,'verified_source_nodes':t['nodes'],'scope':'exact historical source StoreID and independent destination authority; no copied grants or IDs'}

def paste(s,req,reader):
    EXACT(req,('op','design','draft_sha256'));d=draft(s,req['design'],reader);need(sha(d)==req['draft_sha256'],'E_STALE','exact clipboard paste draft')
    f=d['destination_definition_id'];path=tuple(d['destination_path']);j=d['destination_index'];g=d['inserted_statements'];b=copy.deepcopy(s['source']);r=copy.deepcopy(s['relation_report']['identity_registry'])
    bt=at(base.defs_raw(b)[f],path);bt[j:j]=copy.deepcopy(g)
    inv=copy.deepcopy(b);del at(base.defs_raw(inv)[f],path)[j:j+len(g)];need(canon(inv)==canon(s['source']),'E_DIFF','paste changed unrelated canonical source')
    oldfn=base.canonical_defs(s)[f];newfn=base.defs_raw(b)[f];shifted=[];n=len(path)
    for i,z in r['live'].items():
        p=tuple(z['path'])
        if z['definition_id']==f and len(p)>n and p[:n]==path and type(p[n])is int and p[n]>=j:
            z['path']=list(p[:n]+(p[n]+len(g),)+p[n+1:]);shifted.append(i)
            need(canon(at(oldfn,p))==canon(at(newfn,z['path'])),'E_DIFF','existing shifted identity content changed')
    wire,_,_=base.wire_from_direct(b);new=base.up.reindex(wire,r)
    expected={i for i,z in r['live'].items()if z['definition_id']==f and len(z['path'])>n and tuple(z['path'][:n])==path and type(z['path'][n])is int and j<=z['path'][n]<j+len(g)}
    need(set(new)==expected and not(set(new)&(set(s['relation_report']['identity_registry']['live'])|set(s['relation_report']['identity_registry']['retired']))),'E_DIFF','fresh exact pasted subtree identity coverage')
    invrows={base.tn.loc(z):i for i,z in r['live'].items()};mp=[];mapped={}
    for z in d['verified_source_nodes']:
        rp=z['relative_path'];q=path+(j,'value',*rp)if d['design']['template']['kind']=='expression'else path+(j+rp[0],*rp[1:])
        i=invrows.get((f,q));need(i in new and r['live'][i]['kind']==z['kind'],'E_DIFF','fresh exact source-to-pasted relative semantic identity')
        mp.append({'source_node_id':z['source_node_id'],'source_path':z['source_path'],'source_node_sha256':z['source_node_sha256'],'new_node_id':i,'new_path':list(q),'new_node_sha256':sha(at(newfn,q)),'kind':z['kind']});mapped[z['source_node_id']]=i
    by_source={z['source_node_id']:z for z in mp}
    bindings=[]
    for i,x in d['local_name_mapping'].items():
        refs=[z['source_node_id']for z in d['verified_source_nodes']if z.get('internal_binding_node_id')==i]
        writes=[z['source_node_id']for z in d['verified_source_nodes']if z.get('internal_write_binding_node_id')==i]
        bindings.append({'source_binding_node_id':i,'new_binding_node_id':mapped[i],'new_name':x,'references':[{'source_node_id':j,'new_node_id':mapped[j],'new_node_sha256':by_source[j]['new_node_sha256']}for j in refs],'assignments':[{'source_node_id':j,'new_node_id':mapped[j],'new_node_sha256':by_source[j]['new_node_sha256']}for j in writes]})
    external=[]
    for a0 in d['external_bindings']:
        refs=a0['source_reference_node_ids'];need(all(by_source[j]['new_node_sha256']==a0['destination_value_sha256']for j in refs),'E_DIFF','actual pasted external value differs')
        external.append({**a0,'target_references':[{'source_node_id':j,'new_node_id':mapped[j],'new_node_sha256':by_source[j]['new_node_sha256']}for j in refs]})
    static=[]
    for a0 in d['static_targets']:
        calls=[]
        for z in d['verified_source_nodes']:
            if z.get('static_target_def_id')!=a0['source_definition_id']:continue
            m=by_source[z['source_node_id']];rp=z['relative_path'];oldg=d['design']['template']['graph'];oldx=at(oldg,rp)if rp else oldg
            newx=at(newfn,m['new_path']);ids=[k['port_id']for k in oldx['args']];dst=[a0['port_mapping'][i]for i in ids]
            need(oldx['target']==a0['source_definition_id']and newx['target']==a0['destination_definition_id']and dst==[k['port_id']for k in newx['args']],'E_DIFF','explicit cross-project target/ordered PortID mapping differs')
            calls.append({'source_node_id':z['source_node_id'],'new_node_id':m['new_node_id'],'source_ordered_port_ids':ids,'destination_ordered_port_ids':dst,'new_node_sha256':m['new_node_sha256']})
        static.append({**a0,'calls':calls})
    result=None
    if d['expression_result_name']is not None:result={'new_binding_node_id':invrows[f,path+(j,)],'new_name':d['expression_result_name']}
    need(len(set(mapped.values()))==len(mapped) and set(mapped.values())|({result['new_binding_node_id']}if result else set())==set(new),'E_DIFF','all pasted semantic identities fresh and accounted')
    audit={'paste_revision':s['revision']+1,'template_sha256':d['template_sha256'],'source_program':d['verified_source_program'],'source_definition_id':d['source_definition_id'],'source_selection':d['source_selection'],'destination_definition_id':f,'destination':copy.deepcopy(d['design']['destination']),'external_bindings':external,'local_bindings':bindings,'expression_result_binding':result,'static_targets':static,'node_mapping':mp,'allocated_node_ids':new,'shifted_node_ids':sorted(shifted,key=base.tn.serial),'approval_copied':False,'destination_store_id':s['store_id'],'destination_predecessor':pin(s),'source_authority':'exact read-only historical Workspace snapshot; independent checked transport'}
    return b,r,audit

def cross_history(s):
    h=s['relation_report']['cross_clipboard_pastes'];EXACT(h,('schema','items'));need(h['schema']==AUDIT and isinstance(h['items'],list)and len(h['items'])<=MAX_PASTES,'E_STORE','bounded cross-project provenance history')
    r=s['relation_report']['identity_registry'];accepted=set(r['live'])|set(r['retired']);seen=set();last=1
    for a in h['items']:
        EXACT(a,('paste_revision','template_sha256','source_program','source_definition_id','source_selection','destination_definition_id','destination','external_bindings','local_bindings','expression_result_binding','static_targets','node_mapping','allocated_node_ids','shifted_node_ids','approval_copied','destination_store_id','destination_predecessor','source_authority'))
        old=a['source_program'];dest=a['destination_predecessor']
        need(type(a['paste_revision'])is int and last<a['paste_revision']<=s['revision'] and old['store_id']!=s['store_id'] and a['destination_store_id']==s['store_id'] and dest['store_id']==s['store_id'] and dest['revision']==a['paste_revision']-1 and a['approval_copied']is False,'E_STORE','separate StoreID source/historical target predecessor')
        last=a['paste_revision'];new=set(a['allocated_node_ids']);need(len(new)==len(a['allocated_node_ids'])and new<=accepted and not(new&seen),'E_STORE','cross-project allocated target IDs cannot be reused')
        seen|=new;mp=a['node_mapping'];need(len({x['source_node_id']for x in mp})==len(mp)and len({x['new_node_id']for x in mp})==len(mp)and all(x['new_node_id']in new for x in mp),'E_STORE','cross-project mappings in separate identity namespaces')
    return h

def query(s,req,reader=None):
    rel=req.get('relation')
    if rel=='standard-cross-copy-graph':
        EXACT(req,('relation','source_workspace','source_program','selection'),('max_bytes',))
        src,t=verified_copy(reader,s,req['source_workspace'],req['source_program'],req['selection'])
        out={'ok':True,'program':pin(s),'template':t,'template_sha256':sha(t),'source_program':pin(src),'scope':'verified historical source; no copied approval'}
    elif rel=='standard-cross-paste-graph-draft':
        EXACT(req,('relation','design'),('max_bytes',));d=draft(s,req['design'],reader);out={'ok':True,'program':pin(s),'draft':d,'draft_sha256':sha(d)}
    elif rel=='standard-cross-clipboard-history':
        EXACT(req,('relation',),('max_bytes',));out={'ok':True,'program':pin(s),'history':cross_history(s)}
    else:return control.query(s,req)
    n=req.get('max_bytes',65536);need(type(n)is int and 512<=n<=262144 and len(canon(out))+1<=n,'E_BUDGET','bounded exact cross-project clipboard response');return out

class Engine(control.Engine):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);p=Path(__file__).resolve();self.components['project_clipboard_editor']=p;self.pins['project_clipboard_editor']=file_sha(p);self.verify_pins()
class Profile(control.Profile):
    source_reader=None
    def __init__(self,policy,core=base.bn.CORE,core_sha=base.bn.CORE_SHA):
        self.policy=policy;self.engine=Engine(policy,core,core_sha)
    def initialize(self,s):
        g,r=super().initialize(s);return g,{**r,'editor_profile':PROFILE,'cross_clipboard_pastes':{'schema':AUDIT,'items':[]}}
    def verify_snapshot(self,s):
        need(s['relation_report']['editor_profile']==PROFILE,'E_STORE','exact project clipboard authority');cross_history(s)
        return super().verify_snapshot({**s,'relation_report':{**s['relation_report'],'editor_profile':control.PROFILE}})
    def plan(self,s,req):
        if req.get('op')!=OP:
            b,p,r=super().plan(s,req);r={**r,'editor_profile':PROFILE,'cross_clipboard_pastes':copy.deepcopy(cross_history(s))};r.pop('preview_token');r['preview_token']=sha(r);return b,p,r
        b,r,a=paste(s,req,self.source_reader);h=copy.deepcopy(cross_history(s));need(len(h['items'])<MAX_PASTES,'E_RESOURCE','cross-project clipboard history limit');h['items'].append(a)
        p=self.engine.prepare(b,s['revision']+1);tr=self.engine.call(self.engine.lower(b),s['revision']+1,'translate')
        need(tr['checked_ir_sha256']==p['check']['checked_ir_sha256']and sha(tr['ir'])==tr['checked_ir_sha256'],'E_PIN','actual independently checked pasted transport')
        live={x['id']for x in tr['ir']['functions']};need(a['destination_definition_id']in live and all(z['destination_definition_id']in live for z in a['static_targets']),'E_PENDING','actual destination and explicit static targets must check/link')
        report={'schema':'bind-flat-preview-v1','editor_profile':PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':{'operation':'cross_project_paste_graph','audit':a},'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r,'definition_lifecycle':copy.deepcopy(v.metadata(s)),'original_definition_retirements':copy.deepcopy(previous.history(s)),'clipboard_pastes':copy.deepcopy(control.history(s)),'cross_clipboard_pastes':h}
        report['preview_token']=sha(report);return b,p,report
