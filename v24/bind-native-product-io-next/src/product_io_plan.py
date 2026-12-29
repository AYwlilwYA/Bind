"""Independent exact structural product planning from existing checked schema1.
Managed value layout has no C address/region authority. Canonical field order
and alignment reuse the existing layout recurrence with uniform 64-bit scalar
carriers; only the target-private representation changes.
"""
from pathlib import Path
from collections import deque
from functools import lru_cache
import sys,json
H=Path(__file__).resolve().parents[1];R=H.parent
sys.path.insert(0,str(R/'bind-machine-core-probe/src'))
sys.path.insert(0,str(R/'bind-native-scalar-next/src'))
sys.path.insert(0,str(R/'bind-freestanding-i386-probe/src'))
from i386 import need,align
from layout import aligned
from abi64 import MAX_PORTS,stack_bytes
MAX_LEAVES=32;MAX_DEPTH=8;MAX_FIELD_BYTES=128;MAX_ACTIVATION=4096
SCALAR={'i64','bool'}
PRIMS={n:(i,2)for i,n in enumerate(('add','sub','mul','div','mod','eq','ne','lt','le','gt','ge','and','or'))}|{'not':(13,1),'select':(14,3),'len':(15,1),'get':(16,2),'has':(33,2),'put':(34,3)}
OPS={'const','load','bind','unbind','dup','pop','record','prim','call','jump','jump_false','end'}
def num(x):return type(x)is int
def name(x):return isinstance(x,str)and 0<len(x.encode('utf8'))<=4096 and '\x00'not in x
def field(x):return name(x)and len(x.encode('utf8'))<=MAX_FIELD_BYTES
def product(t):return isinstance(t,tuple) and t[0]=='record'
def key(t):return isinstance(t,tuple) and t[0]=='key'
def scalar(t):return isinstance(t,str) and t in SCALAR
def value(t):return scalar(t) or product(t)
def shape_type(q,depth=0):
 need(depth<=MAX_DEPTH,'product nesting bound')
 if isinstance(q,str):need(q in SCALAR,'only i64/bool product leaf');return q
 need(isinstance(q,dict)and set(q)=={'record'}and isinstance(q['record'],dict),'only fixed structural product type')
 return record_type([(k,shape_type(v,depth+1))for k,v in sorted(q['record'].items())])
def record_type(pairs):
 need(0<len(pairs)<=MAX_LEAVES and all(field(k)and value(t)for k,t in pairs),'nonempty bounded scalar/nested product required')
 need([k for k,t in pairs]==sorted(set(k for k,t in pairs)),'canonical unique field IDs required')
 t=('record',tuple(pairs));layout(t);return t
@lru_cache(maxsize=2048)
def layout(t):
 if scalar(t):return (8,(),1,1,8)
 if key(t):return (0,(),1,1,len(t[1].encode('utf8'))+8)
 need(product(t),'invalid product shape')
 off=0;rows=[];leaves=0;height=1;logical=8
 for k,v in t[1]:
    size,_,n,d,b=layout(v);off=aligned(off,8);rows.append((k,off,v));off+=size;leaves+=n;height=max(height,d+1);logical+=len(k.encode('utf8'))+8+b
 need(0<leaves<=MAX_LEAVES and height<=MAX_DEPTH and logical<=16384,'target product/value resource bound')
 return (aligned(off,8),tuple(rows),leaves,height,logical)
def member(t,selector):
 need(product(t) and key(selector),'get/put requires fixed product and compile-time field key')
 for k,offset,ty in layout(t)[1]:
    if k==selector[1]:return offset,ty
 raise ValueError('unknown fixed product field')
def literal(v,depth=0):
 need(depth<=MAX_DEPTH,'literal nesting bound')
 if type(v)is bool:return 'bool'
 if num(v):need(-(1<<63)<=v<(1<<63),'i64 literal domain');return 'i64'
 if isinstance(v,str):need(field(v),'field selector literal bound');return ('key',v)
 need(isinstance(v,dict),'unsupported literal (no list/units/dynamic text)')
 return record_type([(k,literal(x,depth+1))for k,x in sorted(v.items())])
def flatten(v,t):
 if scalar(t):return [int(v)]
 need(product(t),'not a native by-value product')
 return [n for k,ty in t[1]for n in flatten(v[k],ty)]
def wire(t):
 if scalar(t):return t
 if key(t):return {'field_selector_literal':t[1]}
 return {'record':{k:wire(v)for k,v in t[1]}}
def parse_plan(raw):
 need(isinstance(raw,bytes)and len(raw)<=4*1024*1024,'checked IR transport bound')
 def unique(xs):
    d={}
    for k,v in xs:need(k not in d,'duplicate JSON field');d[k]=v
    return d
 p=json.loads(raw,object_pairs_hook=unique)
 need(isinstance(p,dict)and set(p)=={'schema','entry','functions','imports'}and type(p['schema'])is int and p['schema']==1 and p['imports']==[],'closed checked schema1 product only')
 fs=p['functions'];need(isinstance(fs,list)and 0<len(fs)<=64 and num(p['entry'])and 0<=p['entry']<len(fs),'function bound')
 sigs=[];ids=[]
 for j,f in enumerate(fs):
    need(isinstance(f,dict)and set(f)=={'id','index','ports','locals','returns','exits','type_params','effect_mask','requires_atomic','may_pause','code'},'function metadata')
    need(name(f['id'])and num(f['index'])and f['index']==j and f['type_params']==[] and f['exits']==['value']and type(f['effect_mask'])is int and f['effect_mask']==0 and f['requires_atomic']is False and f['may_pause']is False,'pure single-value concrete product only')
    ids.append(f['id']);ls=f['locals'];ps=f['ports'];code=f['code']
    need(isinstance(ls,list)and isinstance(ps,list)and len(ps)<=min(len(ls),MAX_PORTS)and len(ls)<=64 and len(set(ls))==len(ls)and all(name(x)for x in ls),'stable locals/ports bound')
    need(isinstance(code,list)and 0<len(code)<=8192,'function code bound')
    params=[]
    for k,v in enumerate(ps):
      need(isinstance(v,dict)and set(v)=={'id','slot','type'}and num(v['slot'])and v['slot']==k and v['id']==ls[k],'stable port layout');params.append(shape_type(v['type']))
    need([v['id']for v in ps]==sorted(v['id']for v in ps),'stable port order')
    sigs.append((params,shape_type(f['returns'])))
 need(ids==sorted(set(ids))and sum(len(f['code'])for f in fs)<=200000,'canonical function table/code bound')
 entry_params,entry_return=sigs[p['entry']]
 need(all(value(t)for t in entry_params)and value(entry_return),'standalone entry requires bounded fixed products or scalar')
 whole=[];peaks=[];plans=[]
 for j,f in enumerate(fs):
    code=f['code'];lc=len(f['locals'])
    for pc,row in enumerate(code):
      need(isinstance(row,dict)and row.get('op')in OPS,'unsupported product instruction')
      op=row['op'];extra={'const':{'literal'},'record':{'literal'},'prim':{'primitive'},'call':{'edges'}}.get(op,set())
      need(set(row)=={'pc','op','a','b','path'}|extra and num(row['pc'])and row['pc']==pc and num(row['a'])and num(row['b'])and name(row['path']),'instruction fields')
      a,b=row['a'],row['b']
      if op=='const':need(a==b==0,'const flags');literal(row['literal'])
      elif op in ('load','bind','unbind'):need(0<=a<lc and b==0,'local slot')
      elif op in ('jump','jump_false'):need(b==0 and (0<=a<len(code)or op=='jump'and a==len(code)),'jump target')
      elif op in ('dup','pop','end'):need(a==b==0,'unused operands or exit')
      elif op=='record':
       keys=row['literal'];need(isinstance(keys,list)and 0<a==len(keys)<=MAX_LEAVES and b==0 and all(field(k)for k in keys)and keys==sorted(set(keys)),'record stable field order')
      elif op=='call':
       need(0<=a<len(fs)and b==len(sigs[a][0])and isinstance(row['edges'],list)and all(num(x)for x in row['edges']) and sorted(row['edges'])==list(range(b)),'stable call mapping')
      elif op=='prim':need(row['primitive'] in PRIMS and (a,b)==PRIMS[row['primitive']],'unsupported primitive or ordinal')
    init,ret=sigs[j];states={};q=deque([(0,(),tuple(init+[None]*(lc-len(init))))]);peak=0;stride=8;observed=set(init+[ret]);saw_end=False
    while q:
      pc,stk,loc=q.popleft();need(0<=pc<len(code),'reachable fallthrough')
      if pc in states:
       stk0,loc0=states[pc];need(stk0==stk,'stack shape mismatch at join')
       new=[]
       for x,y in zip(loc0,loc):
        need(x is None or y is None or x==y,'local shape mismatch at join');new.append(x if x==y else None)
       loc=tuple(new)
       if loc==loc0:continue
      states[pc]=(stk,loc);st=list(stk);ls=list(loc);r=code[pc];op=r['op'];a,b=r['a'],r['b'];succ=[pc+1]
      def pop():need(st,'operand underflow');return st.pop()
      if op=='const':st.append(literal(r['literal']))
      elif op=='load':need(value(ls[a]),'uninitialized/non-value local');st.append(ls[a])
      elif op=='bind':
       v=pop();need(value(v)and ls[a] in (None,v),'local value shape changed');ls[a]=v
      elif op=='unbind':ls[a]=None
      elif op=='dup':need(st,'dup empty');st.append(st[-1])
      elif op=='pop':pop()
      elif op=='record':st.append(record_type(list(zip(r['literal'],[pop()for _ in range(a)][::-1]))))
      elif op=='call':
       vals=[pop()for _ in range(b)][::-1]
       need(all(v==sigs[a][0][k]for v,k in zip(vals,r['edges'])),'stable call value type mismatch')
       st.append(sigs[a][1])
      elif op=='prim':
       k=r['primitive'];vs=[pop()for _ in range(b)][::-1]
       if k in ('add','sub','mul','div','mod','lt','le','gt','ge'):
        need(vs==['i64','i64'],'i64 operation type mismatch');st.append('i64'if k in ('add','sub','mul','div','mod')else'bool')
       elif k in ('and','or','not'):need(vs==['bool']*b,'Bool operation mismatch');st.append('bool')
       elif k in ('eq','ne'):need(vs[0]==vs[1]and value(vs[0]),'equality shape mismatch');st.append('bool')
       elif k=='select':need(vs[0]=='bool'and vs[1]==vs[2]and value(vs[1]),'select product shape mismatch');st.append(vs[1])
       elif k=='get':st.append(member(vs[0],vs[1])[1])
       elif k=='put':
        _,ty=member(vs[0],vs[1]);need(vs[2]==ty,'fixed product put requires same existing field type');st.append(vs[0])
       elif k=='len':need(product(vs[0]),'fixed product len only');st.append('i64')
       elif k=='has':need(product(vs[0])and key(vs[1]),'fixed product has only');st.append('bool')
      elif op=='jump':succ=[a]
      elif op=='jump_false':need(pop()=='bool','branch requires bool');succ=[pc+1,a]
      elif op=='end':need(pop()==ret and not st,'exact return shape/stack');succ=[];saw_end=True
      peak=max(peak,len(stk),len(st));need(peak<=64,'operand slot bound')
      observed.update(t for t in [*stk,*loc,*st,*ls]if t is not None)
      for x in succ:q.append((x,tuple(st),tuple(ls)))
    need(saw_end,'no reachable return')
    stride=max(8,max(layout(t)[0]for t in observed));local=align(stride*(lc+peak+3),16)
    outgoing=max((stack_bytes(r['b'])for r in code if r['pc']in states and r['op']=='call'),default=0)
    total=local+16+outgoing;need(total<=MAX_ACTIVATION,'native fixed product activation exceeds4096 bytes')
    whole.append(states);peaks.append(peak)
    plans.append({'definition':f['id'],'slot_stride_bytes':stride,'local_frame_bytes':local,'return_and_saved_rbp_bytes':16,
       'maximum_live_outgoing_argument_bytes':outgoing,'activation_bytes':total,
       'value_layouts':sorted([{'type':wire(t),'bytes':layout(t)[0],'logical_value_bound_bytes':layout(t)[4],
                  'field_offsets':[{'field':k,'offset':o,'type':wire(v)}for k,o,v in layout(t)[1]]}for t in observed if product(t)],key=lambda x:json.dumps(x,sort_keys=True))})
 return p,whole,peaks,plans
