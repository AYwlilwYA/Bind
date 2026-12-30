"""Verified local graph clipboard for existing pure direct standard workbench.
No executable second authority, copied permission, original NodeID reuse or textual paste.
"""
from __future__ import annotations
import copy,re
from pathlib import Path
from flat_profile import need,pin,sha,canon,at,file_sha
import standard_existing_definition_project as previous
import standard_statement_project as st
import standard_direct_large as base
import standard_definition_project as v
PROFILE='standard-0.1-workbench-direct-control-clipboard'
SCHEMA='bind-graph-control-clipboard-template-v2'
AUDIT='bind-graph-control-clipboard-history-v2'
OP='standard_paste_graph_v1'
MAX_NODES=256
MAX_BODY_BYTES=32768
MAX_PASTES=128
EXACT=base.bn.exact

def prefix(p,q):return len(q)>=len(p)and tuple(q[:len(p)])==tuple(p)
def owner_objects(s,f):
    ds=base.canonical_defs(s);r=s['relation_report']['identity_registry']
    need(f in ds and f not in s['source']['role_scope'],'E_SCOPE','ordinary known definition only')
    return ds[f],{i:z for i,z in r['live'].items()if z['definition_id']==f}
def names(s,f):
    fn,rows=owner_objects(s,f);binds={};used=set(fn['ports'])|{z['abi_name']for z in fn['ports'].values()}|{z['name']for z in fn['ports'].values()}
    for i,z in rows.items():
        x=at(fn,z['path'])
        if z['kind']=='stmt'and isinstance(x,dict)and x.get('op')=='bind':
            n=x['target'];need(isinstance(n,str),'E_SCOPE','local binding identity must be explicit');binds.setdefault(n,[]).append(i);used.add(n)
        elif z['kind']=='binder'and isinstance(x,str):binds.setdefault(x,[]).append(i);used.add(x)
        elif z['kind']=='expr'and isinstance(x,dict)and x.get('op')=='ref':used.add(x['id'])
    return binds,used

def static_fact(s,f):
    ds=base.canonical_defs(s);need(f in ds,'E_REFERENCE','exact existing static target')
    d=ds[f];return {'definition_id':f,'definition_sha256':sha(d),'signature_sha256':sha({k:x for k,x in d.items()if k!='body'}),'ports':copy.deepcopy(d['ports'])}

def copy_template(s,selection):
    v.allowed(s);need(isinstance(selection,dict),'E_EDIT','explicit finite stable selection')
    r=s['relation_report']['identity_registry'];kind=selection.get('kind')
    if kind=='statements':
        EXACT(selection,('kind','block_id','first_statement_id','last_statement_id'))
        f,path,old,rows=st.block(s,selection['block_id']);ids=[z['statement_id']for z in rows]
        a,b=selection['first_statement_id'],selection['last_statement_id'];need(a in ids and b in ids and ids.index(a)<=ids.index(b),'E_EDIT','same ordered block contiguous stable statement range')
        start,end=ids.index(a),ids.index(b)+1;graph=copy.deepcopy(old[start:end]);need(len(graph)<=16 and all(x.get('op') in ('bind','activate','match')for x in graph),'E_SCOPE','complete ordinary bind/control statements only; no terminal transfer')
        records=[]
        for i,z in r['live'].items():
            p=tuple(z['path'])
            if z['definition_id']==f and len(p)>len(path)and p[:len(path)]==path and type(p[len(path)])is int and start<=p[len(path)]<end:
                records.append({'source_node_id':i,'kind':z['kind'],'source_path':list(p),'relative_path':[p[len(path)]-start,*p[len(path)+1:]]})
        selected_ids=ids[start:end]
    elif kind=='expression':
        EXACT(selection,('kind','node_id'));loc=base.tn.resolve(r,selection['node_id']);need(loc['kind']=='expr','E_EDIT','exact stable expression required')
        f=loc['definition_id'];path=tuple(loc['path']);graph=copy.deepcopy(base.canon_node(s,selection['node_id']));selected_ids=[selection['node_id']];records=[]
        for i,z in r['live'].items():
            p=tuple(z['path'])
            if z['definition_id']==f and prefix(path,p):records.append({'source_node_id':i,'kind':z['kind'],'source_path':list(p),'relative_path':list(p[len(path):])})
    else:raise base.Error('E_EDIT','explicit statement or expression clipboard selection')
    need(0<len(records)<=MAX_NODES and len(canon(graph))<=MAX_BODY_BYTES,'E_RESOURCE','bounded finite clipboard slice')
    fn,_=owner_objects(s,f);bd,used=names(s,f);by={tuple(z['relative_path']):z for z in records};locals_=[];local_by={};unknown={};external={};targets={}
    expr_env={};selected={z['source_node_id']for z in records}
    def walk_expr(rp,env):
        for z in records:
            q=tuple(z['relative_path'])
            if z['kind']=='expr' and prefix(rp,q):
                need(q not in expr_env,'E_DIFF','expression scope visited twice');expr_env[q]=dict(env)
    def declare(n,rp,env):
        z=by[rp];i=z['source_node_id']
        need(isinstance(n,str) and n not in fn['ports'] and n not in {p['abi_name']for p in fn['ports'].values()},'E_SCOPE','ordinary selected local declaration only')
        need(n not in local_by,'E_SCOPE','ambiguous selected local shadow/redeclaration')
        q={'source_binding_node_id':i,'source_name':n,'relative_path':list(rp),'kind':z['kind']}
        locals_.append(q);local_by[n]=q;env[n]=q
    def walk_block(block,rp,env,loop_depth):
        env=dict(env)
        for j,x in enumerate(block):
            q=rp+(j,);op=x['op'];z=by[q]
            if op=='bind':
                walk_expr(q+('value',),env);n=x['target']
                if n in env:z['internal_write_binding_node_id']=env[n]['source_binding_node_id']
                else:
                    need(set(bd.get(n,[]))<=selected,'E_PENDING','selected bind may write a source external local; copy its definition too')
                    declare(n,q,env)
            elif op=='activate':
                need(x['mode'] in ('once','keep'),'E_SCOPE','known ordinary control only')
                walk_expr(q+('cond',),env)
                walk_block(x['body'],q+('body',),env,loop_depth+(x['mode']=='keep'))
                if 'else'in x:walk_block(x['else'],q+('else',),env,loop_depth)
            elif op=='match':
                walk_expr(q+('value',),env)
                for tag,arm in sorted(x['cases'].items()):
                    q2=q+('cases',tag);ae=dict(env)
                    if 'bind'in arm:
                        n=arm['bind'];need(n not in ae and set(bd.get(n,[]))<=selected,'E_SCOPE','payload binder cannot shadow or alias an out-of-selection local')
                        declare(n,q2+('bind',),ae)
                    walk_block(arm['body'],q2+('body',),ae,loop_depth)
            elif op in ('break','continue'):
                need(loop_depth>0,'E_SCOPE','control transfer target must be a loop enclosed in copied slice')
            else:raise base.Error('E_SCOPE','terminal or runtime transfer cannot be copied')
    if kind=='statements':
        walk_block(graph,(),{},0)
    else:walk_expr((),{})
    for z in records:
        x=at(graph,z['relative_path']) if z['relative_path']else graph;z['source_node_sha256']=sha(x)
        if z['kind']!='expr':continue
        op=x.get('op')
        need(op not in ('invoke','closure','attempt'),'E_SCOPE','clipboard cannot copy dynamic invocation, closure capture or early-exit expression')
        if op=='ref':
            n=x['id']
            env=expr_env.get(tuple(z['relative_path']));need(env is not None,'E_DIFF','every selected expression has exact lexical scope')
            if n in env:
                q=env[n];z['internal_binding_node_id']=q['source_binding_node_id']
            elif n in fn['ports']:
                p=fn['ports'][n];e=external.setdefault(n,{'source_port_id':n,'name':p['name'],'type':p['type'],'reference_node_ids':[]})
                e['reference_node_ids'].append(z['source_node_id']);z['external_port_id']=n
            else:
                e=unknown.setdefault(n,{'source_name':n,'source_binding_node_id':bd[n][0]if len(bd.get(n,[]))==1 else None,'reason':'external local type/scope not independently established','reference_node_ids':[]})
                e['reference_node_ids'].append(z['source_node_id'])
        elif op=='call':
            dst=x['target'];fact=targets.setdefault(dst,static_fact(s,dst));need(all(a['port_id']in fact['ports']for a in x['args']),'E_REFERENCE','exact existing static call edge port')
            z['static_target_def_id']=dst
    # Current source pin only proves actual source/identity; no copied approval.
    return {'schema':SCHEMA,'source_program':pin(s),'selection':copy.deepcopy(selection),'source_definition_id':f,'kind':kind,'graph':graph,'nodes':sorted(records,key=lambda z:base.tn.serial(z['source_node_id'])),'local_bindings':locals_,'external_values':[external[k]for k in sorted(external)],'unknown_external':[unknown[k]for k in sorted(unknown)],'static_targets':[targets[k]for k in sorted(targets)],'scope':'exact current graph slice; no approval, original identity reuse or execution grant'}

def comparable(t):
    q=copy.deepcopy(t);q.pop('source_program')
    for z in q['nodes']:z.pop('source_path')
    return q

def verified_template(s,t,digest):
    need(isinstance(t,dict)and t.get('schema')==SCHEMA and sha(t)==digest,'E_STALE','exact clipboard template digest')
    old=t['source_program'];need(isinstance(old,dict)and old.get('store_id')==s['store_id']and type(old.get('revision'))is int and 1<=old['revision']<=s['revision'],'E_SCOPE','same exact StoreID clipboard only; cross-project source is not trusted')
    now=copy_template(s,t['selection']);need(canon(comparable(now))==canon(comparable(t)),'E_STALE','copied source stable slice or target facts changed; recopy; no historical authority guess')
    need(not now['unknown_external'],'E_PENDING','external local type/scope unknown; copy defining statements too or choose typed source PortID')
    return now

def literal_type(x):
    if type(x)is bool:return 'bool'
    if type(x)is int and -(1<<63)<=x<(1<<63):return 'i64'
    if isinstance(x,str):return 'text'
    if x is None:return 'unit'
    return None
def bound_value(fn,source_type,x):
    need(base.up.leaf(x),'E_SCOPE','explicit destination scalar literal or exact input PortID reference only')
    if x['op']=='ref':
        i=x['id'];need(i in fn['ports'],'E_PENDING','external value must connect to an exact destination input PortID; local type inference unavailable')
        t=fn['ports'][i]['type'];need(canon(t)==canon(source_type),'E_TYPE','explicit destination input port type differs')
    else:
        t=literal_type(x['value']);need(t is not None and (source_type=='any'or source_type==t),'E_TYPE','explicit scalar literal type differs')
    return t

def draft(s,d):
    EXACT(d,('template','template_sha256','destination','external_bindings'),('local_names','result_name'))
    t=verified_template(s,d['template'],d['template_sha256']);dest=d['destination'];EXACT(dest,('block_id','old_block_sha','previous_statement_id','next_statement_id'))
    f,path,old,rows=st.block(s,dest['block_id']);need(sha(old)==dest['old_block_sha'],'E_STALE','exact destination block changed')
    ids=[z['statement_id']for z in rows];slots=[j for j in range(len(ids)+1)if (ids[j-1]if j else None)==dest['previous_statement_id']and (ids[j]if j<len(ids)else None)==dest['next_statement_id']]
    need(len(slots)==1,'E_STALE','exact destination neighbors not adjacent');j=slots[0]
    if t['kind']=='statements'and t['selection']['block_id']==dest['block_id']:
        a,b=ids.index(t['selection']['first_statement_id']),ids.index(t['selection']['last_statement_id'])
        need(not a<j<=b,'E_SCOPE','cannot split original selected statement range')
    fn,_=owner_objects(s,f);_,used=names(s,f)
    # Explicit known static targets unchanged. Cross-package private target is never implicitly exported.
    for a in t['static_targets']:
        dst=a['definition_id']
        if dst.split('::',1)[0]!=f.split('::',1)[0]:
            pkg,ver=dst.split('::',1)[0].split('@');q=next(p for p in s['source']['packages']if p['id']==pkg and p['version']==ver)
            need(dst.split('::',1)[1]in q.get('exports',[]),'E_SCOPE','copied private static target not visible from destination package')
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
    return {'schema':'bind-graph-control-clipboard-paste-draft-v2','program':pin(s),'design':copy.deepcopy(d),'verified_source_program':t['source_program'],'source_definition_id':t['source_definition_id'],'source_selection':t['selection'],'template_sha256':d['template_sha256'],'destination_definition_id':f,'destination_path':list(path),'destination_block_id':dest['block_id'],'destination_index':j,'local_name_mapping':mapping,'expression_result_name':result,'external_bindings':facts,'static_targets':t['static_targets'],'inserted_statements':g,'verified_source_nodes':t['nodes'],'scope':'actual current source slice; no copied grants or IDs; tentative editing only'}

def paste(s,req):
    EXACT(req,('op','design','draft_sha256'));d=draft(s,req['design']);need(sha(d)==req['draft_sha256'],'E_STALE','exact clipboard paste draft')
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
            if z.get('static_target_def_id')!=a0['definition_id']:continue
            m=by_source[z['source_node_id']];oldx=at(base.canonical_defs(s)[d['source_definition_id']],z['source_path']);newx=at(newfn,m['new_path'])
            ids=[k['port_id']for k in oldx['args']];need(newx['target']==oldx['target']==a0['definition_id']and ids==[k['port_id']for k in newx['args']],'E_DIFF','copied actual static target/ordered PortIDs changed')
            calls.append({'source_node_id':z['source_node_id'],'new_node_id':m['new_node_id'],'ordered_port_ids':ids,'new_node_sha256':m['new_node_sha256']})
        static.append({'definition_id':a0['definition_id'],'definition_sha256':a0['definition_sha256'],'signature_sha256':a0['signature_sha256'],'calls':calls})
    result=None
    if d['expression_result_name']is not None:result={'new_binding_node_id':invrows[f,path+(j,)],'new_name':d['expression_result_name']}
    need(len(set(mapped.values()))==len(mapped) and set(mapped.values())|({result['new_binding_node_id']}if result else set())==set(new),'E_DIFF','all pasted semantic identities fresh and accounted')
    audit={'paste_revision':s['revision']+1,'template_sha256':d['template_sha256'],'source_program':d['verified_source_program'],'source_definition_id':d['source_definition_id'],'source_selection':d['source_selection'],'destination_definition_id':f,'destination':copy.deepcopy(d['design']['destination']),'external_bindings':external,'local_bindings':bindings,'expression_result_binding':result,'static_targets':static,'node_mapping':mp,'allocated_node_ids':new,'shifted_node_ids':sorted(shifted,key=base.tn.serial),'approval_copied':False}
    return b,r,audit

def history(s):
    h=s['relation_report']['clipboard_pastes'];EXACT(h,('schema','items'));need(h['schema']==AUDIT and isinstance(h['items'],list)and len(h['items'])<=MAX_PASTES,'E_STORE','bounded clipboard provenance history')
    r=s['relation_report']['identity_registry'];accepted=set(r['live'])|set(r['retired']);seen=set();last=1
    for a in h['items']:
        EXACT(a,('paste_revision','template_sha256','source_program','source_definition_id','source_selection','destination_definition_id','destination','external_bindings','local_bindings','expression_result_binding','static_targets','node_mapping','allocated_node_ids','shifted_node_ids','approval_copied'))
        need(type(a['paste_revision'])is int and last<a['paste_revision']<=s['revision'] and a['source_program']['store_id']==s['store_id'] and a['source_program']['revision']==a['paste_revision']-1 and a['approval_copied']is False,'E_STORE','exact verified clipboard source revision/history')
        last=a['paste_revision'];new=set(a['allocated_node_ids']);need(len(new)==len(a['allocated_node_ids']) and new<=accepted and not(new&seen),'E_STORE','clipboard fresh historic IDs cannot be reused')
        seen|=new;mp=a['node_mapping'];need(all(x['source_node_id'] in accepted and x['new_node_id']in new and x['source_node_id']not in new for x in mp),'E_STORE','clipboard source identity not rebound')
    return h

def query(s,req):
    rel=req.get('relation')
    if rel=='standard-copy-graph':
        EXACT(req,('relation','selection'),('max_bytes',));t=copy_template(s,req['selection']);out={'ok':True,'program':pin(s),'template':t,'template_sha256':sha(t)}
    elif rel=='standard-paste-graph-draft':
        EXACT(req,('relation','design'),('max_bytes',));d=draft(s,req['design']);out={'ok':True,'program':pin(s),'draft':d,'draft_sha256':sha(d)}
    elif rel=='standard-clipboard-history':
        EXACT(req,('relation',),('max_bytes',));out={'ok':True,'program':pin(s),'history':history(s)}
    else:return previous.query(s,req)
    n=req.get('max_bytes',65536);need(type(n)is int and 512<=n<=262144 and len(canon(out))+1<=n,'E_BUDGET','bounded exact clipboard response');return out

class Engine(previous.Engine):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);p=Path(__file__).resolve();self.components['graph_control_clipboard_editor']=p;self.pins['graph_control_clipboard_editor']=file_sha(p);self.verify_pins()
class Profile(previous.Profile):
    def __init__(self,policy,core=base.bn.CORE,core_sha=base.bn.CORE_SHA):
        self.policy=policy;self.engine=Engine(policy,core,core_sha)
    def initialize(self,s):
        g,r=super().initialize(s);return g,{**r,'editor_profile':PROFILE,'clipboard_pastes':{'schema':AUDIT,'items':[]}}
    def verify_snapshot(self,s):
        need(s['relation_report']['editor_profile']==PROFILE,'E_STORE','exact graph clipboard authority');history(s)
        return super().verify_snapshot({**s,'relation_report':{**s['relation_report'],'editor_profile':previous.PROFILE}})
    def plan(self,s,req):
        if req.get('op')!=OP:
            b,p,r=super().plan(s,req);r={**r,'editor_profile':PROFILE,'clipboard_pastes':copy.deepcopy(history(s))};r.pop('preview_token');r['preview_token']=sha(r);return b,p,r
        b,r,a=paste(s,req);h=copy.deepcopy(history(s));need(len(h['items'])<MAX_PASTES,'E_RESOURCE','clipboard history limit');h['items'].append(a)
        p=self.engine.prepare(b,s['revision']+1);tr=self.engine.call(self.engine.lower(b),s['revision']+1,'translate');need(tr['checked_ir_sha256']==p['check']['checked_ir_sha256']and sha(tr['ir'])==tr['checked_ir_sha256'],'E_PIN','actual independently checked pasted transport')
        live={x['id']for x in tr['ir']['functions']};need(a['source_definition_id']in live and a['destination_definition_id']in live and all(z['definition_id']in live for z in a['static_targets']),'E_PENDING','source/destination and copied static functions must actually link and check')
        report={'schema':'bind-flat-preview-v1','editor_profile':PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':{'operation':'paste_graph','audit':a},'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r,'definition_lifecycle':copy.deepcopy(v.metadata(s)),'original_definition_retirements':copy.deepcopy(previous.history(s)),'clipboard_pastes':h}
        report['preview_token']=sha(report);return b,p,report
