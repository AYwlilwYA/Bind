"""Explicit stable-node extraction of a contiguous, pure one-output segment.

No guesses about types/free variables, no source reconstruction from cards,
no changes to original Project/NodeEditProfile. Uses actual preview/commit gate.
"""
from __future__ import annotations
import copy,hashlib
from pathlib import Path
from contextlib import contextmanager
from experiments.object_view import Error,need,canon,sha,at
PRIMITIVE={'i64','bool','text','unit'}
SCOPE='extract_contiguous_pure_root_bindings_v1'
ARITH={'add','sub','mul','div','mod'}
CMP={'lt','le','gt','ge'}
def exact(o,keys):return isinstance(o,dict)and set(o)==set(keys)
def named(x):return isinstance(x,str)and bool(x)and len(x.encode())<=512 and '\x00'not in x
def concrete(t):return isinstance(t,str)and t in PRIMITIVE
def component_pins(ne):
    h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
    return {'extract_adapter_sha256':h(Path(__file__).resolve()),'node_profile_sha256':h(Path(ne.__file__).resolve()),'semantic_walker_sha256':h(Path(ne.semantic_nodes.__code__.co_filename).resolve())}

class PureProof:
    """Conservative exact scalar proof for ordinary ordered statement segments."""
    def __init__(self,source):
        self.defs=source['defs'];self.done={};self.active=set();self.steps=0
    def touch(self):
        self.steps+=1;need(self.steps<=50000,'E_RESOURCE','extraction proof budget')
    def expr(self,x,env,refs):
        self.touch();need(isinstance(x,dict)and isinstance(x.get('op'),str),'E_SCOPE','ordinary exact expression required')
        op=x['op']
        if op=='const':
            need(exact(x,{'op','value'}),'E_SCOPE','exact scalar const only');v=x['value']
            t={bool:'bool',int:'i64',str:'text',type(None):'unit'}.get(type(v))
            need(t is not None and (t!='i64'or -(1<<63)<=v<(1<<63)),'E_SCOPE','scalar literal only')
            return t
        if op=='ref':
            need(exact(x,{'op','id'})and x['id']in env and concrete(env[x['id']]),'E_SCOPE','reference requires exact definite scalar type')
            refs.add(x['id']);return env[x['id']]
        if op=='call':
            need(exact(x,{'op','target','args'})and named(x['target'])and isinstance(x['args'],list),'E_SCOPE','exact direct ordinary call required')
            p,t=self.fn(x['target']);seen=[]
            for a in x['args']:
                need(exact(a,{'port','value'})and a['port']in p and a['port']not in seen,'E_SCOPE','exact stable call port edges required')
                seen.append(a['port']);need(self.expr(a['value'],env,refs)==p[a['port']],'E_TYPE','actual argument scalar type differs')
            need(set(seen)==set(p),'E_SCOPE','missing direct call edge');return t
        need(op=='prim'and exact(x,{'op','name','args'})and isinstance(x['args'],list),'E_SCOPE','unadmitted dynamic/effect/aggregate expression')
        name=x['name'];ts=[self.expr(y,env,refs)for y in x['args']]
        if name in ARITH|CMP:need(ts==['i64','i64'],'E_TYPE','arithmetic/comparison exact i64 operands');return 'i64'if name in ARITH else'bool'
        if name in ('eq','ne'):need(len(ts)==2 and ts[0]==ts[1],'E_TYPE','equality exact operands');return 'bool'
        if name in ('and','or'):need(ts==['bool','bool'],'E_TYPE','logic exact bool operands');return'bool'
        if name=='not':need(ts==['bool'],'E_TYPE','not exact bool');return'bool'
        if name=='select':need(len(ts)==3 and ts[0]=='bool'and ts[1]==ts[2],'E_TYPE','select exact same scalar branches');return ts[1]
        if name=='concat':need(ts==['text','text'],'E_TYPE','concat exact texts');return'text'
        if name=='len':need(ts==['text'],'E_TYPE','len text only');return'i64'
        if name=='slice':need(ts==['text','i64','i64'],'E_TYPE','slice exact text offsets');return'text'
        raise Error('E_SCOPE','unadmitted pure primitive in extraction: '+str(name))
    def bind(self,s,env,refs):
        need(exact(s,{'op','target','value'})and s['op']=='bind'and named(s['target'])and s['target']not in env,'E_SCOPE','fresh, definitely bound root scalar local required')
        env[s['target']]=self.expr(s['value'],env,refs)
    def fn(self,fid):
        self.touch()
        if fid in self.done:return self.done[fid]
        need(fid in self.defs and fid not in self.active,'E_SCOPE','unknown or recursive direct callee')
        f=self.defs[fid];need(set(f)<= {'params','returns','body'}and isinstance(f.get('params'),dict)and all(concrete(t)for t in f['params'].values())and concrete(f.get('returns'))and isinstance(f.get('body'),list)and bool(f['body']),'E_SCOPE','callee must have exact ordinary scalar inputs/output/body')
        self.active.add(fid);env=dict(f['params']);refs=set()
        for s in f['body'][:-1]:self.bind(s,env,refs)
        s=f['body'][-1];need(exact(s,{'op','value'})and s['op']=='end'and self.expr(s['value'],env,refs)==f['returns'],'E_TYPE','callee exact scalar return required')
        self.active.remove(fid);self.done[fid]=(f['params'],f['returns']);return self.done[fid]

def plan(source,reg,req,ne):
    ne.verify(source,reg)
    need(exact(req,{'op','definition_id','block_id','statements','new_definition_id','ports','result'})and req['op']==SCOPE,'E_EDIT','exact stable extraction request')
    fid=req['definition_id'];nf=req['new_definition_id']
    need(named(fid)and named(nf)and fid in source['defs']and nf not in source['defs'],'E_REFERENCE','existing caller and new stable DefID required')
    fn=source['defs'][fid]
    need(set(fn)<= {'params','returns','body'}and isinstance(fn['params'],dict)and all(concrete(t)for t in fn['params'].values())and concrete(fn['returns']),'E_SCOPE','root ordinary exact scalar function only')
    block=ne.resolve(reg,req['block_id']);need(ne.loc(block)==(fid,('body',))and block['kind']=='block','E_SCOPE','extraction supports direct root block only')
    ss=req['statements'];need(isinstance(ss,list)and 2<=len(ss)<=32,'E_EDIT','select 2..32 contiguous root statements')
    indices=[];ids=[]
    for s in ss:
        need(exact(s,{'node_id','old_node_sha'}),'E_EDIT','each selected statement has exact old fingerprint')
        row=ne.resolve(reg,s['node_id']);f,p=ne.loc(row)
        need(f==fid and row['kind']=='stmt'and p[:-1]==('body',)and type(p[-1])is int,'E_SCOPE','selected statement outside root block')
        need(sha(ne.node(source,row))==s['old_node_sha'],'E_STALE','selected statement content changed')
        indices.append(p[-1]);ids.append(s['node_id'])
    lo=indices[0];hi=indices[-1]+1
    need(indices==list(range(lo,hi)),'E_EDIT','selected stable IDs not consecutive in evaluation order')
    proof=PureProof(source);env=dict(fn['params']);prior_refs=set()
    for s in fn['body'][:lo]:proof.bind(s,env,prior_refs)
    before=dict(env);free=set();locals_=[];refs=set()
    for s in fn['body'][lo:hi]:
        refs=set();proof.bind(s,env,refs);free|=refs-set(locals_);locals_.append(s['target'])
    need(free<=set(before),'E_SCOPE','unresolved segment live-in dependency')
    result=req['result'];need(exact(result,{'local','type'})and result['local']==locals_[-1]and result['type']==env[locals_[-1]],'E_TYPE','result must be last fresh binding with exact inferred scalar type')
    output=result['local']
    # Detect each real suffix reference. No future rebind of selected locals;
    # no other live-out allowed. The original caller's other ordinary suffix
    # operations are not moved, but must remain lexically provable here.
    suffix_env=dict(env);suffix_refs=set();need(hi<len(fn['body']),'E_SCOPE','segment must leave an existing return')
    for s in fn['body'][hi:-1]:
        need(s.get('target')not in locals_,'E_SCOPE','selected local is rebound after segment')
        # Existing unrelated same-type rebinds stay in original caller.
        if exact(s,{'op','target','value'})and s['op']=='bind'and s['target']in suffix_env:
            t=proof.expr(s['value'],suffix_env,suffix_refs);need(t==suffix_env[s['target']],'E_SCOPE','suffix rebind must retain exact scalar type')
        else:proof.bind(s,suffix_env,suffix_refs)
    s=fn['body'][-1];need(exact(s,{'op','value'})and s['op']=='end'and proof.expr(s['value'],suffix_env,suffix_refs)==fn['returns'],'E_TYPE','exact existing return required')
    need(set(locals_)&suffix_refs=={output},'E_SCOPE','extraction requires exactly one live-out; other visible locals would be lost')
    ports=req['ports'];need(isinstance(ports,list)and len(ports)<=32,'E_EDIT','exact bounded port list')
    received=[]
    for x in ports:
        need(exact(x,{'local','type'})and x['local']in free and x['local']not in received and x['type']==before[x['local']],'E_TYPE','explicit port must match proven live-in and scalar type')
        received.append(x['local'])
    need(set(received)==free,'E_SCOPE','missing or extra live-in port')
    candidate=copy.deepcopy(source)
    extracted=copy.deepcopy(fn['body'][lo:hi])
    candidate['defs'][nf]={'params':{x['local']:x['type']for x in ports},'returns':result['type'],'body':extracted+[{'op':'end','value':{'op':'ref','id':output}}]}
    call={'op':'bind','target':output,'value':{'op':'call','target':nf,'args':[{'port':k,'value':{'op':'ref','id':k}}for k in received]}}
    candidate['defs'][fid]['body'][lo:hi]=[call]
    restored=copy.deepcopy(candidate);del restored['defs'][nf];restored['defs'][fid]['body'][lo:lo+1]=copy.deepcopy(fn['body'][lo:hi])
    need(canon(restored)==canon(source),'E_DIFF','unselected source changed')
    r=copy.deepcopy(reg);moved=[];shifted=[];wanted=ne.locations(candidate)
    for i,row in r['live'].items():
        f,p=ne.loc(row)
        if f==fid and len(p)>=2 and p[0]=='body'and type(p[1])is int:
            if lo<=p[1]<hi:
                row['definition_id']=nf;row['path']=['body',p[1]-lo,*p[2:]];moved.append(i)
            elif p[1]>=hi:
                row['path']=['body',p[1]-(hi-lo-1),*p[2:]];shifted.append(i)
        newloc=ne.loc(row);need(wanted.get(newloc)==row['kind'],'E_DIFF','old stable operation kind/location lost')
        if not(f==fid and p==('body',)):
            need(sha(ne.node(source,reg['live'][i]))==sha(ne.node(candidate,row)),'E_DIFF','mapped old node content differs')
    have={ne.loc(v):v['kind']for v in r['live'].values()};need(len(have)==len(r['live']),'E_DIFF','old NodeIDs collision')
    new=[]
    for (f,p),k in sorted(wanted.items(),key=lambda x:ne.order_key(x[0])):
        if (f,p)not in have:new.append(ne.new_id(r,f,p,k))
    ne.verify(candidate,r)
    inverse={ne.loc(v):i for i,v in r['live'].items()}
    change={'definition_id':fid,'operation':SCOPE,'new_definition_id':nf,'changed_definitions':[fid,nf],'selected_statement_ids':ids,'moved_node_ids':moved,'shifted_node_ids':shifted,'allocated_node_ids':new,'retired_node_ids':[],'preserved_node_count':len(reg['live']),'live_in_ports':ports,'live_out':result,'new_call_node_id':inverse[fid,('body',lo,'value')],'new_block_id':inverse[nf,('body',)],'original_evaluation_order_preserved':True,'proof_scope':'fresh definite scalars; ordered pure direct nonrecursive calls, refs only added before segment; no extra live-out; no claim about unchanged resource cost or error paths','components':component_pins(ne)}
    return candidate,r,change

@contextmanager
def scoped(source,reg,req,expected,ne):
    original=ne.apply;need(original.__module__==ne.__name__,'E_ENGINE','unexpected original node planner')
    b,r,c=expected
    request={'op':'node_extract_verified_v1','extraction':copy.deepcopy(req),'components':c['components'],'base_registry_sha256':sha(reg),'candidate_source_sha256':sha(b),'candidate_registry_sha256':sha(r)}
    def apply(s,q,x):
        need(canon(q)==canon(request)and sha(s)==sha(source)and sha(x)==sha(reg)and component_pins(ne)==request['components'],'E_STALE','exact extraction base/request/components differ')
        z,n,d=plan(s,x,req,ne);need(canon(z)==canon(b)and canon(n)==canon(r)and canon(d)==canon(c),'E_GATE','exact stable extraction candidate changed')
        return z,n,d
    ne.apply=apply
    try:yield request
    finally:ne.apply=original

def register(subs):
    p=subs.add_parser('extract-function',help='extract exact contiguous pure calculation by stable NodeID')
    sub=p.add_subparsers(dest='extract_action',required=True)
    for a in ('preview','commit'):
        q=sub.add_parser(a);q.add_argument('--workspace',type=Path,required=True);q.add_argument('--pin',type=Path,required=True)
        r=q.add_mutually_exclusive_group(required=True);r.add_argument('--request');r.add_argument('--request-file',type=Path)
        if a=='commit':q.add_argument('--preview-token',required=True);q.add_argument('--candidate-sha256',required=True)

def invoke(args,Workspace,exact_config,read_json,request_value):
    c=exact_config(args.workspace)
    need(c['kind']=='flat'and c.get('edit_profile')=='node-edit-v1'and not c.get('source_profile'),'E_SCOPE','extraction requires existing exact ordinary stable-node workspace')
    ws=Workspace(c,write=args.extract_action=='commit')
    try:
        import node_edit_profile as ne
        need(type(ws.impl.profile)is ne.NodeEditProfile,'E_ENGINE','actual original stable-node Project required')
        pin=read_json(args.pin);snap=ws.read(pin);source=snap['source'];reg=snap['relation_report']['identity_registry'];req=request_value(args)
        result=plan(source,reg,req,ne);b,r,ch=result
        with scoped(source,reg,req,result,ne)as complete:
            pv=ws.preview(pin,complete)
            need(pv['candidate_source_sha256']==sha(b)and sha(pv['identity_registry'])==sha(r)and canon(pv['change'])==canon(ch),'E_GATE','actual stable-node Project preview differs')
            if args.extract_action=='preview':
                return {'ok':True,'program':pin,'preview':pv,'candidate_source_sha256':sha(b),'scope':'actual checked candidate; original independent gate required at commit'},0
            need(args.preview_token==pv['preview_token']and args.candidate_sha256==sha(b)and pv['preview_token']is not None,'E_STALE','exact previously checked extraction required')
            new,gate=ws.commit(pin,complete,args.preview_token,False);need(new['source_sha256']==sha(b)and gate['program_sha']==sha(b)and gate['status']=='tested','E_GATE','actual publication differs')
            return {'ok':True,'program':new,'previous_program':pin,'status':'committed','extraction':ch,'gate':gate},0
    finally:ws.close()
