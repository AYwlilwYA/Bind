#!/usr/bin/env python3
"""Bounded checked-schema5 root branch inversion: intervals, not input enumeration."""
import argparse,hashlib,json,os,stat,sys
from pathlib import Path
M=-(1<<63);X=(1<<63)-1
def require(z,m):
    if not z:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def read(p,expected):
    p=Path(p);require(p.is_absolute()and p.resolve()==p,'exact absolute input')
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        a=os.fstat(fd);sig=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
        require(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and a.st_size<=4*1024*1024,'bounded regular input')
        with os.fdopen(os.dup(fd),'rb')as f:b=f.read(a.st_size+1)
        require(len(b)==a.st_size and sig(a)==sig(os.fstat(fd))==sig(p.lstat())and sha(b)==expected,'exact stable input SHA')
    finally:os.close(fd)
    def pairs(xs):
        d={}
        for k,v in xs:require(k not in d,'duplicate input key');d[k]=v
        return d
    return json.loads(b,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite input')))
def path(f,p):
    return '$/defs/'+f+'/'+('/'.join(str(x).replace('~','~0').replace('/','~1')for x in p))
def primitive(n,a):
    if n=='not':
        require(len(a)==1,'not arity');return ('not',a[0])
    require(n in ('eq','ne','lt','le','gt','ge')and len(a)==2,'unsupported primitive in inverse slice')
    return ('compare',n,*a)
def pop(stack,n):
    require(type(n)is int and 0<=n<=len(stack),'checked stack arity');a=stack[-n:]if n else [];del stack[len(stack)-n:];return a
def solve(ir,catalog,nodes,goal):
    require(ir['schema']==5 and ir['imports']==ir['constraints']==ir['atomic_regions']==[]and all(f['effect_mask']==0 and not f['requires_atomic']and not f['may_pause']for f in ir['functions']),'pure schema5 only')
    ih=sha(canon(ir));require(catalog['ok']is True and catalog['status']=='STATIC_CATALOG_ONLY'and catalog['catalog']['checked_ir_sha256']==ih and catalog['catalog']['program']==catalog['program']==nodes['program'],'same explicit actual checked catalogue and node query')
    require(goal['schema']=='bind-root-inverse-domain-v1'and type(goal['branch_condition'])is bool,'explicit target and typed finite domain')
    fs=ir['functions'];root=fs[ir['entry']];require(root['id']==goal['definition']and len(fs)<=512,'only actual root branch; no general cross-root solver')
    code=root['code'];require(len(code)<=1024 and all(z['pc']==i for i,z in enumerate(code)),'bounded checked root code')
    ns=[z for z in nodes['nodes']if z['node_id']==goal['branch_node_id']and z['definition_id']==root['id']and z['kind']=='stmt'];require(len(ns)==1,'exact stable statement selection')
    n=ns[0];matches=[i for i in code if i['op']=='jump_false'and i['path']==path(root['id'],n['path'])];require(len(matches)==1,'exact actual checked conditional branch')
    target=matches[0]['pc'];require(0<target<len(code),'bounded branch')
    domains=goal['root_domain'];ports={p['id']:p['type']for p in root['ports']};require(set(domains)==set(ports),'explicit complete typed root domain')
    ds={};card=1
    for name,t in ports.items():
        v=domains[name];require(v['type']==t,'root domain type differs')
        if t=='i64':
            require(set(v)=={'type','min','max'}and all(type(v[k])is int for k in ('min','max'))and M<=v['min']<=v['max']<=X,'explicit closed i64 interval')
            ds[name]=[v['min'],v['max'],set()];card*=v['max']-v['min']+1
        elif t=='bool':
            require(set(v)=={'type','allowed'}and type(v['allowed'])is list and len(v['allowed'])in (1,2)and all(type(x)is bool for x in v['allowed'])and len(set(v['allowed']))==len(v['allowed']),'explicit Bool domain')
            ds[name]=set(v['allowed']);card*=len(ds[name])
        else:
            require(t=='text'and set(v)=={'type','value'}and type(v['value'])is str and len(v['value'].encode())<=256,'text must be explicitly fixed; not inferred');ds[name]=v['value']
    def successors(i):
        z=code[i];op=z['op']
        if op=='end':return []
        if op=='jump':return [z['a']]
        if op=='jump_false':return [i+1,z['a']]
        if op=='match':return [r['target_pc']for r in z['arms']]
        return [i+1]
    # Unique structural route to this target; cycles and alternate routes
    # are outside this deliberately limited inverse model.
    reachable={target}
    for i in range(target-1,-1,-1):
        nxt=successors(i);require(all(type(v)is int and v>i for v in nxt),'backward edge/loop not handled')
        if any(v in reachable for v in nxt):reachable.add(i)
    require(0 in reachable,'root path not structurally reachable')
    anchors=catalog['catalog']['anchors'];stack=[];slots={p['slot']:('param',p['id'],p['type'])for p in root['ports']};calls=[];conditions=[]
    def leaf(f,values):
        require(f['returns']in ('bool','i64')and not f['type_params'] and f['exits']==['value']and len(f['code'])<=32,'unsupported pure callee result')
        s=[];e={p['slot']:v for p,v in zip(f['ports'],values)}
        require(len(e)==len(values)==len(f['ports']),'exact callee formal arity')
        for i,z in enumerate(f['code']):
            require(z['pc']==i,'callee checked PCs')
            op=z['op']
            if op=='load':require(z['a']in e,'nonformal callee slot');s.append(e[z['a']])
            elif op=='const':require(type(z['literal'])in(bool,int),'non-scalar callee literal');s.append(('const',z['literal']))
            elif op=='prim':s.append(primitive(z['primitive'],pop(s,z['b'])))
            elif op=='end':require(i==len(f['code'])-1 and len(s)==1,'exact one leaf return');return s[0]
            else:raise ValueError('unsupported non-leaf callee in inverse slice')
        raise ValueError('callee lacks direct scalar return')
    pc=0
    while pc<=target:
        z=code[pc];op=z['op']
        if op=='load':require(z['a']in slots,'unknown root slot');stack.append(slots[z['a']])
        elif op=='const':require(type(z['literal'])in(bool,int),'unsupported root literal');stack.append(('const',z['literal']))
        elif op=='prim':stack.append(primitive(z['primitive'],pop(stack,z['b'])))
        elif op=='bind':require(z['a']not in slots,'rebinding unsupported');slots[z['a']]=pop(stack,1)[0]
        elif op=='call':
            require(type(z['a'])is int and 0<=z['a']<len(fs),'exact checked static target')
            f=fs[z['a']];a=[q for q in anchors if q['caller']==root['id']and q['callee']==f['id']and q['checked_pc']==pc and q['source_path']==z['path']]
            require(len(a)==1 and a[0]['boundary']=='APP','locked/dynamic/ambiguous call is outside inverse model')
            edges=z['edges'];values=pop(stack,z['b']);require(len(values)==len(edges)==len(f['ports'])and set(edges)==set(range(len(edges))),'exact ordered typed call edges')
            ordered=[None]*len(edges)
            for i,v in zip(edges,values):ordered[i]=v
            stack.append(leaf(f,ordered));calls.append({**a[0],'formal_binding':[{ 'id':p['id'],'expression':v}for p,v in zip(f['ports'],ordered)]})
        elif op=='jump_false':
            expr=pop(stack,1)[0]
            if pc==target:
                conditions.append({'pc':pc,'path':z['path'],'desired':goal['branch_condition'],'expression':expr});break
            options=[v for v in successors(pc)if v in reachable];require(len(options)==1,'multiple structural routes to target unknown')
            chosen=options[0];conditions.append({'pc':pc,'path':z['path'],'desired':chosen==pc+1,'expression':expr});pc=chosen;continue
        elif op=='jump':
            require(z['a']in reachable,'jump cannot reach target');pc=z['a'];continue
        else:raise ValueError('unsupported instruction '+op+' before target')
        pc+=1
    require(conditions[-1]['pc']==target,'target not modeled')
    negate={'eq':'ne','ne':'eq','lt':'ge','le':'gt','gt':'le','ge':'lt'}
    flip={'eq':'eq','ne':'ne','lt':'gt','le':'ge','gt':'lt','ge':'le'}
    normalized=[]
    def narrow(e,want):
        tag=e[0]
        if tag=='not':return narrow(e[1],not want)
        if tag=='param':
            require(e[2]=='bool','non-Bool branch formal');ds[e[1]]&={want};normalized.append({'root_parameter':e[1],'operator':'eq','constant':want});return
        if tag=='const':require(type(e[1])is bool and e[1]is want,'constant predicate inconsistent');return
        require(tag=='compare','unresolved branch term')
        _,op,a,b=e;op=op if want else negate[op]
        if a[0]=='const'and b[0]=='param':a,b=b,a;op=flip[op]
        require(a[0]=='param'and a[2]=='i64'and b[0]=='const'and type(b[1])is int and M<=b[1]<=X,'not a simple i64 formal-to-constant comparison')
        name,k=a[1],b[1];d=ds[name]
        if op=='eq':d[0]=max(d[0],k);d[1]=min(d[1],k)
        elif op=='ne':d[2].add(k)
        elif op=='lt':d[1]=min(d[1],k-1)
        elif op=='le':d[1]=min(d[1],k)
        elif op=='gt':d[0]=max(d[0],k+1)
        elif op=='ge':d[0]=max(d[0],k)
        normalized.append({'root_parameter':name,'operator':op,'constant':k})
    for c in conditions:narrow(c['expression'],c['desired'])
    args={};narrowed={}
    for name,t in ports.items():
        d=ds[name]
        if t=='i64':
            lo,hi,excluded=d;v=lo
            while v in excluded:v+=1 # at most number of explicit exclusions, never range enumeration
            require(v<=hi,'no feasible supplied finite interval')
            args[name]=v;narrowed[name]={'min':lo,'max':hi,'excluded':sorted(excluded)}
        elif t=='bool':
            require(bool(d),'no feasible supplied Bool domain');args[name]=min(d);narrowed[name]={'allowed':sorted(d)}
        else:args[name]=d;narrowed[name]={'fixed':d}
    return {'ok':True,'status':'PREDICTED_WITNESS_NOT_EXECUTED','program':catalog['program'],'checked_ir_sha256':ih,'stable_branch':{'definition_id':root['id'],'node_id':n['node_id'],'node_sha':n['node_sha'],'path':matches[0]['path'],'pc':target,'condition':goal['branch_condition'],'successor_pc':target+1 if goal['branch_condition']else matches[0]['a']},'conditions':conditions,'derived_root_predicates':normalized,'stable_checked_call_bindings':calls,'root_domain_cardinality':card,'narrowed_root_domain':narrowed,'candidate_root_args':args,'enumerated_candidate_root_inputs':0,'all_inputs_proved':False,'approval_granted':False,'committed':False}
def main():
    a=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for k in ('ir','catalog','nodes','goal'):
        a.add_argument('--'+k,required=True);a.add_argument('--'+k+'-sha256',required=True)
    x=a.parse_args()
    try:
        d=[read(getattr(x,k),getattr(x,k+'_sha256'))for k in ('ir','catalog','nodes','goal')]
        print(canon(solve(*d)).decode());return 0
    except Exception as e:print(canon({'ok':False,'status':'UNKNOWN','reason':str(e),'enumerated_candidate_root_inputs':0,'approval_granted':False,'committed':False}).decode());return 2
if __name__=='__main__':raise SystemExit(main())
