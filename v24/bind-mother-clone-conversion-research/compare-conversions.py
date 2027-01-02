"""Original finite direct/inverse conversion comparator, explicit in-memory source.
For research only; no graph source acquisition, native admission or authority.
Callers must independently verify source identity and original engine, and load
explicit original/candidate modules. Does not create Store or edit a program.
"""
import copy,hashlib,time,statistics
def aliases(x):
 seen={};out={}
 def walk(x,p):
  if type(x) not in (dict,list,tuple):return
  if id(x) in seen:out[p]=seen[id(x)];return
  seen[id(x)]=p
  for k,v in (x.items()if isinstance(x,dict)else enumerate(x)):walk(v,p+(k,))
 walk(x,());return seen,out
def outcome(module,op,args):
 try:return ('ok',getattr(module,op)(*args))
 except Exception as e:return ('error',type(e).__name__,getattr(e,'code',None),str(e))
def compare(o,n,sha,label,op,args):
 h=sha(args);ai,aa=aliases(args);a=outcome(o,op,args);assert sha(args)==h and aliases(args)[1]==aa
 b=outcome(n,op,args);assert sha(args)==h and aliases(args)[1]==aa and a==b,(label,a[:3],b[:3])
 if a[0]=='ok':
  u,ua=aliases(a[1]);v,va=aliases(b[1]);assert ua==va and not(set(ai)&set(u))and not(set(ai)&set(v))and sha(a[1])==sha(b[1]),label
  return {'label':label,'status':'ok','full_output_sha':sha(a[1]),'alias_pattern_exact':True}
 return {'label':label,'status':'error','type':a[1],'code':a[2],'message':a[3]}
def nodes(x):
 if type(x)==dict:
  yield x
  for v in x.values():yield from nodes(v)
 elif type(x)==list:
  for v in x:yield from nodes(v)
def compare_conversion(o,n,source,pairs=7):
    """Compare exact existing indexed baseline and independent candidate.
    Source is the original caller-verified canonical direct graph, read-only.
    Returned timings are paired; no full compiler/command inference.
    """
    assert type(pairs)is int and 1<=pairs<=31
    sha=lambda d:hashlib.sha256(o.canon(d)).hexdigest()
    w,pr,labels=o.wire_from_direct(source)
    controls=[];timing=[]
    for label,op,args in [('direct','wire_from_direct',(source,True)),
                          ('reverse','direct_from_wire',(w,pr,labels,source['retired_fields']))]:
        v=compare(o,n,sha,label,op,args)
        assert v['status']=='ok';controls.append(v)
        for i in range(pairs):
            pair={};h=sha(args)
            for m in ((o,n)if i%2==0 else(n,o)):
                now=time.perf_counter_ns();z=getattr(m,op)(*args);dt=time.perf_counter_ns()-now
                assert sha(z)==v['full_output_sha']and sha(args)==h
                pair['original_ns'if m is o else 'candidate_ns']=dt
            timing.append({'direction':label,'round':i,**pair})
    # Same negative controls as the actual large benchmark; caller must
    # supply a real graph with a nonempty static call and a declared port.
    for kind in ('missing-edge','wrong-port','wrong-target','bad-type','duplicate-display'):
        r=copy.deepcopy(source);defs=o.defs_raw(r);call=next(z for z in nodes(r)if z.get('op')=='call' and z.get('args'))
        fn=next(x for x in defs.values()if x['ports']);pid,v=next(iter(fn['ports'].items()))
        if kind=='missing-edge':call['args'].pop()
        elif kind=='wrong-port':call['args'][0]['port_id']='port:99999999'
        elif kind=='wrong-target':call['target']='Invalid@1::nope'
        elif kind=='bad-type':v['type']={'invalid':'unknown'}
        else:fn['port_display_order'].append(pid)
        z=compare(o,n,sha,kind,'wire_from_direct',(r,True));assert z['status']=='error';controls.append(z)
    r=copy.deepcopy(pr);a=next(iter(r['live']));r['live'][a]['definition_id']='Invalid@1::nope'
    z=compare(o,n,sha,'wrong-reverse-owner','direct_from_wire',(w,r,labels,source['retired_fields']))
    assert z['status']=='error';controls.append(z)
    summary={}
    for label in ('direct','reverse'):
        zz=[x for x in timing if x['direction']==label]
        summary[label]={'pairs':len(zz),'paired_median_pct':statistics.median(100*(x['candidate_ns']/x['original_ns']-1)for x in zz),'candidate_faster_pairs':sum(x['candidate_ns']<x['original_ns']for x in zz)}
    return {'controls':controls,'timings':timing,'summary':summary}
