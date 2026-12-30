"""Explicit typed case/exit stable NodeID editor over original flat Project.

This is a new editor profile and registry schema. No migration or modification
to the old NodeEditProfile, old stable walker, old Project or policy. It
admits a precise ordinary schema1 typed-exit/match subset, not host/foreign,
dynamic invocation, stateful concurrency or automatic signature migration.
"""
from __future__ import annotations
import copy
from pathlib import Path
from flat_profile import FlatProfile,pin,sha,file_sha,need,Error,canon,at
PROFILE='typed-node-edit-v1'
REGISTRY='bind-typed-stable-node-registry-v1'
ROOT=Path(__file__).resolve().parent.parent
CORE=ROOT/'bind-v37-flow-fix/bind-core-flow-fix'
CORE_SHA='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
LIMIT=16384
PREFIX={'expr':'N','stmt':'N','block':'B','case':'C','binder':'P','exit':'X'}

def fields(x,required,optional=()):
    need(isinstance(x,dict)and set(required)<=set(x)<=set(required)|set(optional),'E_SCOPE','unsupported or missing typed semantic fields')

def type_value(t):
    """Shape only; actual type semantics left to pinned compiler."""
    if isinstance(t,str):need(bool(t),'E_SCOPE','empty type name');return
    need(isinstance(t,dict)and len(t)==1,'E_SCOPE','unsupported typed node type shape')
    k,v=next(iter(t.items()))
    if k in ('list','map','cell'):type_value(v)
    elif k in ('record','sum'):
        need(isinstance(v,dict)and all(isinstance(i,str)and i for i in v),'E_SCOPE','typed field/tag map required')
        for x in v.values():type_value(x)
    elif k=='closure':
        fields(v,('params','returns'),('target','type_params'));types(v['params']);type_value(v['returns'])
    elif k in ('resource','alias'):need(isinstance(v,str)and bool(v),'E_SCOPE','named type value required')
    else:raise Error('E_SCOPE','unsupported type shape in typed node profile: '+str(k))

def types(p):
    need(isinstance(p,dict)and all(isinstance(i,str)and i for i in p),'E_SCOPE','typed port map required')
    for v in p.values():type_value(v)

def locations(source):
    need(isinstance(source,dict)and source.get('schema')==1 and isinstance(source.get('defs'),dict) and set(source)<={'schema','entry','defs','constraints'},'E_SCOPE','exact ordinary typed schema1 source only')
    out={}
    def add(fid,p,kind):
        k=(fid,p);need(k not in out,'E_DIFF','duplicate semantic locator');out[k]=kind
        need(len(out)<=LIMIT,'E_RESOURCE','typed stable node limit')
    def expr(fid,p,x):
        need(isinstance(x,dict)and isinstance(x.get('op'),str),'E_SCOPE','typed expression object required');add(fid,p,'expr');op=x['op']
        if op=='const':fields(x,('op','value')) # literal opaque, even if JSON contains op
        elif op=='ref':fields(x,('op','id'));need(isinstance(x['id'],str),'E_SCOPE','reference id required')
        elif op in ('call','closure'):
            key='args'if op=='call'else'captures';fields(x,('op','target',key))
            need(isinstance(x['target'],str),'E_SCOPE','flat static definition target required')
            edges=x[key];need(isinstance(edges,list),'E_SCOPE','ordered edges required')
            for i,e in enumerate(edges):fields(e,('port','value'));need(isinstance(e['port'],str),'E_SCOPE','port ID required');expr(fid,p+(key,i,'value'),e['value'])
        elif op in ('prim','list'):
            key='args'if op=='prim'else'items';fields(x,('op',key,'name')if op=='prim'else('op',key));need(isinstance(x[key],list),'E_SCOPE','ordered expressions required')
            for i,v in enumerate(x[key]):expr(fid,p+(key,i),v)
        elif op=='record':
            fields(x,('op','fields'),('type',));need(isinstance(x['fields'],dict),'E_SCOPE','record field expressions required')
            if 'type'in x:type_value(x['type'])
            for k,v in sorted(x['fields'].items()):expr(fid,p+('fields',k),v)
        elif op=='variant':
            fields(x,('op','type','case','value'));type_value(x['type']);need(isinstance(x['case'],str),'E_SCOPE','variant case ID required');expr(fid,p+('value',),x['value'])
        elif op=='attempt':
            fields(x,('op','value'));expr(fid,p+('value',),x['value'])
        elif op=='invoke':raise Error('E_DYNAMIC','dynamic invocation not admitted by typed stable-node profile')
        else:raise Error('E_SCOPE','unsupported typed expression: '+op)
    def block(fid,p,items):
        need(isinstance(items,list),'E_SCOPE','ordinary ordered typed statement block required');add(fid,p,'block')
        for i,x in enumerate(items):
            q=p+(i,);need(isinstance(x,dict)and isinstance(x.get('op'),str),'E_SCOPE','typed statement object required');add(fid,q,'stmt');op=x['op']
            if op=='bind':
                fields(x,('op','target','value'));need(isinstance(x['target'],str),'E_SCOPE','binding id required')
                if x['value'] is not None:expr(fid,q+('value',),x['value'])
            elif op=='end':
                fields(x,('op','value'),('reason',));need('reason'not in x or isinstance(x['reason'],str),'E_SCOPE','exit reason ID required')
                if x['value']is not None:expr(fid,q+('value',),x['value'])
            elif op=='activate':
                fields(x,('op','mode','cond','body'),('else',));expr(fid,q+('cond',),x['cond']);block(fid,q+('body',),x['body'])
                if 'else'in x:block(fid,q+('else',),x['else'])
            elif op=='match':
                fields(x,('op','value','cases'));expr(fid,q+('value',),x['value']);need(isinstance(x['cases'],dict),'E_SCOPE','explicit case map required')
                for tag,c in sorted(x['cases'].items()):
                    need(isinstance(tag,str)and tag,'E_SCOPE','case ID required');cp=q+('cases',tag);fields(c,('body',),('bind',));add(fid,cp,'case')
                    if 'bind'in c:need(isinstance(c['bind'],str)and c['bind'],'E_SCOPE','payload binder name required');add(fid,cp+('bind',),'binder')
                    block(fid,cp+('body',),c['body'])
            elif op in ('break','continue'):
                # Unlabelled loop control; actual checker proves target/placement.
                fields(x,('op',))
            else:raise Error('E_SCOPE','unsupported typed statement: '+op)
    for fid,fn in sorted(source['defs'].items()):
        need(isinstance(fid,str)and fid and isinstance(fn,dict),'E_SCOPE','definition identity required')
        if isinstance(fn.get('exits'),dict):
            fields(fn,('params','exits','body'),('type_params',));types(fn['params']);types(fn['exits'])
            for tag in sorted(fn['exits']):add(fid,('exits',tag),'exit')
        else:
            fields(fn,('params','returns','body'),('exits','type_params',));types(fn['params']);type_value(fn['returns'])
            if 'exits'in fn:need(isinstance(fn['exits'],list) and all(isinstance(x,str)for x in fn['exits']),'E_SCOPE','legacy exit list required')
        block(fid,('body',),fn['body'])
    return out

def loc(v):return v['definition_id'],tuple(v['path'])
def serial(i):
    need(isinstance(i,str)and len(i)>1 and i[0]in set(PREFIX.values()) and i[1:].isascii()and i[1:].isdigit()and str(int(i[1:]))==i[1:],'E_STORE','invalid typed NodeID');return int(i[1:])
def order_key(k):return canon([k[0],list(k[1])])
def allocate(r,f,p,k):
    n=r['next_id'];need(n<=LIMIT,'E_RESOURCE','typed stable identity allocation limit reached');r['next_id']+=1
    i=PREFIX[k]+str(n);r['live'][i]={'definition_id':f,'path':list(p),'kind':k};return i
def initial(source):
    r={'schema':REGISTRY,'next_id':1,'live':{},'retired':[]}
    for (f,p),k in sorted(locations(source).items(),key=lambda x:order_key(x[0])):allocate(r,f,p,k)
    verify(source,r);return r
def verify(source,r):
    need(isinstance(r,dict)and set(r)=={'schema','next_id','live','retired'}and r['schema']==REGISTRY and type(r['next_id'])is int and 1<=r['next_id']<=LIMIT+1,'E_STORE','invalid typed registry')
    need(isinstance(r['live'],dict)and isinstance(r['retired'],list)and len(r['live'])+len(r['retired'])==r['next_id']-1,'E_STORE','typed registry allocation coverage')
    ids=list(r['live'])+r['retired'];need(len(ids)==len(set(ids))and sorted(serial(i)for i in ids)==list(range(1,r['next_id'])),'E_STORE','typed identity reuse/gap')
    found={}
    for i,v in r['live'].items():
        need(isinstance(v,dict)and set(v)=={'definition_id','path','kind'}and isinstance(v['definition_id'],str)and isinstance(v['path'],list)and all(type(x)in(str,int)for x in v['path'])and v['kind']in PREFIX,'E_STORE','invalid typed semantic locator')
        k=loc(v);need(k not in found and i[0]==PREFIX[v['kind']],'E_STORE','ambiguous typed semantic locator');found[k]=v['kind']
    need(found==locations(source),'E_STORE','typed registry differs from actual source structure');return r
def resolve(r,i):
    need(isinstance(i,str),'E_EDIT','typed stable identity required');need(i not in r['retired'],'E_ID_RETIRED','typed stable identity retired');need(i in r['live'],'E_REFERENCE','unknown typed stable identity');return r['live'][i]
def node(s,v):return at(s['defs'][v['definition_id']],v['path'])
def prefix(a,b):return len(a)<=len(b)and b[:len(a)]==a

def apply(source,req,registry):
    verify(source,registry);need(isinstance(req,dict),'E_EDIT','typed node edit object required');op=req.get('op')
    b=copy.deepcopy(source);r=copy.deepcopy(registry);retired=[];new=[];anchor=None
    def retire(i):del r['live'][i];r['retired'].append(i);retired.append(i)
    def subtree(f,p,keep=None):
        for j,v in list(r['live'].items()):
            g,q=loc(v)
            if j!=keep and g==f and prefix(p,q):retire(j)
    if op=='add_exit':
        fields(req,('op','definition_id','expected_definition_sha','exit_id','payload_type'));f=req['definition_id'];need(f in source['defs'],'E_REFERENCE','exact typed definition required')
        fn=source['defs'][f];need(isinstance(fn.get('exits'),dict),'E_SCOPE','typed exit-table declaration required')
        need(sha(fn)==req['expected_definition_sha'],'E_STALE','definition fingerprint differs')
        tag=req['exit_id'];need(isinstance(tag,str)and tag and tag not in fn['exits'],'E_EDIT','new exact exit ID required');type_value(req['payload_type'])
        b['defs'][f]['exits'][tag]=copy.deepcopy(req['payload_type']);p=('exits',tag)
    else:
        base={'op','node_id','old_node_sha'}
        extra={'replace_node':{'value'},'insert_before':{'block_id','value'},'insert_after':{'block_id','value'},'delete_node':{'block_id'},'add_case':{'case_id','value'},'remove_case':set(),'remove_exit':set()}
        need(op in extra and set(req)==base|extra[op],'E_EDIT','unsupported or incomplete typed node operation')
        anchor=req['node_id'];v=resolve(r,anchor);f,p=loc(v);kind=v['kind'];actual=node(source,v);need(sha(actual)==req['old_node_sha'],'E_STALE','typed node fingerprint differs')
        parent=at(b['defs'][f],p[:-1])
        if op=='replace_node':
            need(kind in ('stmt','expr','case','binder','exit'),'E_SCOPE','whole block replacement not admitted; use explicit statements')
            parent[p[-1]]=copy.deepcopy(req['value']);subtree(f,p,anchor)
        elif op=='add_case':
            need(kind=='stmt'and actual.get('op')=='match','E_EDIT','exact match statement node required')
            tag=req['case_id'];need(isinstance(tag,str)and tag and tag not in actual['cases'],'E_EDIT','new exact match case ID required')
            at(b['defs'][f],p)['cases'][tag]=copy.deepcopy(req['value'])
        elif op in ('remove_case','remove_exit'):
            need(kind==('case'if op=='remove_case'else'exit'),'E_EDIT','exact case/exit identity required')
            del parent[p[-1]];subtree(f,p)
        else:
            bl=resolve(r,req['block_id']);bf,bp=loc(bl);need(kind=='stmt'and bl['kind']=='block'and bf==f and p[:-1]==bp and type(p[-1])is int and isinstance(parent,list),'E_EDIT','exact direct statement and owning block required')
            ix=p[-1]
            if op=='delete_node':
                del parent[ix];subtree(f,p);start=ix+1;delta=-1
            else:
                start=ix+(op=='insert_after');parent.insert(start,copy.deepcopy(req['value']));delta=1
            for x in r['live'].values():
                g,q=loc(x)
                if g==f and prefix(bp,q)and len(q)>len(bp)and type(q[len(bp)])is int and q[len(bp)]>=start:x['path'][len(bp)]+=delta
    wanted=locations(b);have={loc(v):v['kind']for v in r['live'].values()}
    need(len(have)==len(r['live'])and all(wanted.get(k)==v for k,v in have.items()),'E_DIFF','typed stable node mapping changed unexpectedly')
    for (fid,pp),k in sorted(wanted.items(),key=lambda x:order_key(x[0])):
        if (fid,pp)not in have:new.append(allocate(r,fid,pp,k))
    verify(b,r)
    # Other definitions and unchanged disjoint subtrees must retain exact
    # content even if insertion transformed their sibling paths.
    for i,v in registry['live'].items():
        if i in retired:continue
        g,q=loc(v)
        if g!=f or not(prefix(q,p) or prefix(p,q)):
            need(sha(node(source,v))==sha(node(b,r['live'][i])),'E_DIFF','unaffected typed node content differs')
    return b,r,{'definition_id':f,'target_node_id':anchor,'operation':op,'allocated_node_ids':new,'retired_node_ids':retired,'preserved_node_count':len(registry['live'])-len(retired),'old_path':list(p),'new_path':r['live'][anchor]['path']if anchor in r['live']else None,'signature_migration':'not_inferred_actual_consumer_checks_required'}

class TypedNodeProfile(FlatProfile):
    def __init__(self,policy,core=CORE,core_sha=CORE_SHA):
        need(core_sha==CORE_SHA,'E_ENGINE','explicit V37 fixed typed-exit core SHA required for typed-node-edit-v1')
        super().__init__(policy,core,core_sha)
        extra={'typed_stable_node_profile':Path(__file__).resolve()}
        self.engine.components.update(extra);self.engine.pins.update({k:file_sha(v)for k,v in extra.items()});self.engine.verify_pins()
    def initialize(self,source):
        reg=initial(source);gate,report=super().initialize(source)
        return gate,{**report,'editor_profile':PROFILE,'identity_registry':reg}
    def verify_snapshot(self,s):
        super().verify_snapshot(s);r=s['relation_report'];need(r.get('editor_profile')==PROFILE,'E_STORE','not typed-node-edit-v1')
        verify(s['source'],r['identity_registry'])
    def plan(self,old,req):
        b,reg,change=apply(old['source'],req,old['relation_report']['identity_registry'])
        prepared=self.engine.prepare(b,old['revision']+1);p=prepared['projection'];pending=prepared['impact']['pending_approval']
        report={'schema':'bind-flat-preview-v1','editor_profile':PROFILE,'program':pin(old),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':old['revision']+1,'change':change,'approval_impact':prepared['impact'],'checked_receipt_sha256':sha(prepared['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'needs_reapproval'if pending else'checked_candidate_execution_pending','affected_constraints':[{'constraint_id':k,'predicate_dependencies':v['predicate_dependencies'],'target_dependencies':v['observed_implementation_dependencies']}for k,v in sorted(p['rows'].items())if change['definition_id']in {d['def_id']for d in v['predicate_dependencies']+v['observed_implementation_dependencies']}],'runtime_cases':'not_run_in_preview','identity_registry':reg}
        report['preview_token']=None if pending else sha(report);return b,prepared,report

def query(s,req):
    source=s['source'];rep=s['relation_report'];need(rep.get('editor_profile')==PROFILE,'E_SCOPE','explicit typed node profile required');r=verify(source,rep['identity_registry'])
    need(isinstance(req,dict)and req.get('relation')in ('node','node-list'),'E_QUERY','exact typed-node query')
    budget=req.get('max_bytes',8192);need(type(budget)is int and 512<=budget<=65536,'E_QUERY','byte budget 512..65536')
    inv={loc(v):i for i,v in r['live'].items()};res={'ok':True,'program':pin(s),'editor_profile':PROFILE,'identity_registry_sha256':sha(r),'max_bytes':budget}
    def card(id):
        v=r['live'][id];f,p=loc(v);x=node(source,v);n={'node_id':id,**v,'node_sha':sha(x)}
        if v['kind']=='stmt':
            bp=p[:-1];ix=p[-1];n.update(block_id=inv[f,bp],previous_node_id=inv.get((f,bp+(ix-1,))),next_node_id=inv.get((f,bp+(ix+1,))))
        elif v['kind']=='case':
            n.update(case_id=p[-1],match_node_id=inv[f,p[:-2]],body_block_id=inv[f,p+('body',)],binder_node_id=inv.get((f,p+('bind',))))
        elif v['kind']=='binder':
            n.update(bound_name=x,case_node_id=inv[f,p[:-1]])
        elif v['kind']=='exit':n.update(exit_id=p[-1],payload_type=x)
        return n
    if req['relation']=='node':
        fields(req,('relation','node_id'),('max_bytes','expand'));need(type(req.get('expand',True))is bool,'E_QUERY','expand must be Bool')
        i=req['node_id'];v=resolve(r,i);res['node']=card(i)
        if req.get('expand',True):res['node']['value']=node(source,v)
    else:
        fields(req,('relation','definition_id'),('max_bytes','cursor'));f=req['definition_id'];need(f in source['defs'],'E_REFERENCE','unknown exact definition')
        ids=[i for i in sorted(r['live'],key=serial)if r['live'][i]['definition_id']==f];cursor=req.get('cursor',0);need(type(cursor)is int and 0<=cursor<=len(ids),'E_QUERY','cursor outside exact definition')
        res.update(definition_id=f,total=len(ids),nodes=[],next_cursor=None)
        for n,i in enumerate(ids[cursor:],cursor):
            v=r['live'][i];res['nodes'].append({'node_id':i,**v,'node_sha':sha(node(source,v))});res['next_cursor']=n+1 if n+1<len(ids)else None
            if len(canon(res))+1>budget:res['nodes'].pop();res['next_cursor']=n;break
        need(res['nodes']or cursor==len(ids),'E_BUDGET','next typed identity row exceeds budget')
    need(len(canon(res))+1<=budget,'E_BUDGET','typed node exceeds requested bytes; metadata-only or larger budget')
    return res
