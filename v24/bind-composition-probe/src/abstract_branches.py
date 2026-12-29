"""Read-only abstract facts over already independently admitted Bind IR.

This is not source admission, an execution engine, a path witness or a
business approval. Domain is deliberately small and over-approximating;
unknown work/effects cannot silently turn an edge into impossible.
"""
from dataclasses import dataclass,replace
from pathlib import Path
from collections import deque
from functools import reduce
import hashlib,json,sys

from composition import LO,HI,NEG,REV,feasible,Atom,variable,const as atom_const
# Bounds on analysis work, not VM fuel. Widening is conservative.
PARTS=6; ITEMS=24; FIELDS=64; DEPTH=18; CONTEXTS=256; WORK=90000
# Same unary comparison relation as composition.py, not another rules DSL.
CMP=set(NEG)
T=2;F=1;BOTH=3
@dataclass(frozen=True)
class V:
    kind:str
    data:object=None
    unknown:bool=False
    origin:int|None=None
    guard:tuple|None=None
ANY=V('any',unknown=True)
UNINIT=V('uninit')
UNIT=V('unit')
def plain(v):return replace(v,origin=None,guard=None)
def mark(v):return replace(v,unknown=True,origin=None,guard=None)
def integer(bits=64,signed=True,lo=None,hi=None,unknown=False):
    a,b=(-(1<<(bits-1)),(1<<(bits-1))-1)if signed else (0,(1<<bits)-1)
    return V('int',(bits,signed,a if lo is None else lo,b if hi is None else hi),unknown)
def boolean(mask=BOTH,unknown=False,guard=None):return V('bool',mask,unknown,guard=guard)
def text(values=None,unknown=False):return V('text',None if values is None else tuple(sorted(set(values))),unknown)
def product(fields):return V('record',tuple(sorted((k,plain(x)) for k,x in fields.items())))
def seq(nlo,nhi,items=None,elem=ANY,unknown=False):
    return V('list',(nlo,nhi,None if items is None else tuple(map(plain,items)),plain(elem)),unknown)
def bounds(sz,sg):return (-(1<<(sz-1)),(1<<(sz-1))-1)if sg else (0,(1<<sz)-1)
def signed_type(v):return v.kind=='int' and v.data[:2]==(64,True)
def only(v):
    if v.kind=='int' and v.data[2]==v.data[3]:return v.data[2]
    if v.kind=='text' and v.data is not None and len(v.data)==1:return v.data[0]
    if v.kind=='bool' and v.data in(F,T):return v.data==T
    return None
def exact(v):return (v.kind in ('int','text','bool') and only(v) is not None) or v.kind=='unit'
def join(a,b,widen=False,depth=0):
    if a is None:return b
    if b is None:return a
    if a==b:return a
    if depth>DEPTH:return ANY
    u=a.unknown or b.unknown
    if a.kind!=b.kind:return ANY
    k=a.kind
    if k=='int':
        if a.data[:2]!=b.data[:2]:return ANY
        sz,sg,l,h=a.data;_,_,m,n=b.data;lo=min(l,m);hi=max(h,n)
        if widen:
            amin,amax=bounds(sz,sg);lo=amin if lo<l else lo;hi=amax if hi>h else hi
        v=integer(sz,sg,lo,hi,u)
    elif k=='bool':v=boolean(a.data|b.data,u)
    elif k=='text':
        vals=None if a.data is None or b.data is None else tuple(sorted(set(a.data+b.data)))
        v=text(vals if vals is not None and len(vals)<=8 and not widen else None,u)
    elif k=='unit':v=UNIT
    elif k=='record':
        aa=dict(a.data);bb=dict(b.data)
        if aa.keys()!=bb.keys():return ANY
        v=replace(product({key:join(aa[key],bb[key],widen,depth+1)for key in aa}),unknown=u)
    elif k=='list':
        al,ah,ai,ae=a.data;bl,bh,bi,be=b.data
        lo=min(al,bl);hi=max(ah,bh)
        if widen:lo=0 if lo<al else lo;hi=HI if hi>ah else hi
        items=None if ai is None or bi is None or len(ai)!=len(bi) or widen else [join(x,y,widen,depth+1)for x,y in zip(ai,bi)]
        v=seq(lo,hi,items,join(ae,be,widen,depth+1),u)
    else:v=ANY if k!='uninit' else UNINIT
    if a.origin==b.origin and a.guard==b.guard:return replace(v,origin=a.origin,guard=a.guard)
    return v
def merged(values):return reduce(lambda a,b:join(a,b),values,None) or ANY
def cap(v,depth=0,budget=None):
    if budget is None:budget=[4096]
    if depth>DEPTH or budget[0]<=0:return ANY
    budget[0]-=1
    if v.kind=='record':
        if len(v.data)>FIELDS:return ANY
        return replace(product({k:cap(x,depth+1,budget)for k,x in v.data}),unknown=v.unknown)
    if v.kind=='list':
        lo,hi,items,elem=v.data
        return seq(lo,hi,None if items is None else [cap(x,depth+1,budget)for x in items],cap(elem,depth+1,budget),v.unknown)
    return plain(v)
def const(x,depth=0):
    if depth>DEPTH:return ANY
    if x is None:return UNIT
    if type(x)is bool:return boolean(T if x else F)
    if type(x)is int:return integer(lo=x,hi=x) if LO<=x<=HI else ANY
    if type(x)is str:return text([x]) if len(x)<=256 else text()
    if type(x)is dict:return product({k:const(v,depth+1)for k,v in x.items()}) if len(x)<=FIELDS else ANY
    if type(x)is list:
        if len(x)>ITEMS:return seq(len(x),len(x),None,ANY)
        xs=[const(v,depth+1)for v in x];return seq(len(xs),len(xs),xs,merged(xs))
    return ANY
def domain(t,depth=0):
    # t comes from actual canonical Bind SemanticType.normalize_type.
    if depth>DEPTH or not isinstance(t,dict):return ANY
    k=t.get('kind')
    if k=='int' and t.get('bits')in (8,16,32,64) and type(t.get('signed'))is bool:return integer(t['bits'],t['signed'])
    if k=='bool':return boolean()
    if k=='text':return text()
    if k=='unit':return UNIT
    if k=='list':return seq(0,HI,None,domain(t.get('element'),depth+1))
    if k=='product':
        fs=t.get('fields',[])
        return product({x['id']:domain(x['type'],depth+1)for x in fs}) if len(fs)<=FIELDS else ANY
    # Any, var, nominal, ptr, capabilities: no inferred authority or layout.
    return ANY
def fmt(v,depth=0):
    if depth>3:return {'kind':v.kind,'omitted':True}
    o={'kind':v.kind,'unsupported_dependency':v.unknown}
    if v.kind=='int':o.update(bits=v.data[0],signed=v.data[1],lo=v.data[2],hi=v.data[3])
    if v.kind=='bool':o['truth']=[b for b,m in ((False,F),(True,T))if v.data&m]
    if v.kind=='text':o['values']=list(v.data)if v.data is not None else None
    if v.kind=='record':
        o['fields']={k:fmt(x,depth+1)for k,x in v.data[:8]};o['fields_omitted']=max(0,len(v.data)-8)
    if v.kind=='list':
        lo,hi,items,elem=v.data;o.update(length=[lo,hi],element=fmt(elem,depth+1),items=None if items is None else [fmt(x,depth+1)for x in items[:8]],items_omitted=0 if items is None else max(0,len(items)-8))
    if v.guard:o['derived_guard']={'origin_slot':v.guard[0],'comparison':v.guard[1],'constant':fmt(v.guard[2])}
    return o
@dataclass(frozen=True)
class State:
    locals:tuple
    stack:tuple=()
def statejoin(a,b,widen=False):
    if len(a.stack)!=len(b.stack):return None
    return State(tuple(join(x,y,widen)for x,y in zip(a.locals,b.locals)),tuple(join(x,y,widen)for x,y in zip(a.stack,b.stack)))
def pop(s,n):
    if n>len(s.stack):raise ValueError('verified IR stack assumption broken')
    return (list(s.stack[-n:]) if n else []),State(s.locals,s.stack[:-n]if n else s.stack)
def push(s,v):return State(s.locals,s.stack+(v,))
def cmp(op,a,b):
    u=a.unknown or b.unknown
    guard=None
    if a.origin is not None and exact(b) and a.kind==b.kind:guard=(a.origin,op,plain(b))
    elif b.origin is not None and exact(a) and a.kind==b.kind:guard=(b.origin,REV[op],plain(a))
    def ans(mask):return boolean(mask,u,guard)
    if a.origin is not None and a.origin==b.origin and a.kind==b.kind:
        return ans(T if op in ('eq','le','ge')else F)
    if a.kind=='int' and b.kind=='int' and a.data[:2]==b.data[:2]:
        _,_,l,h=a.data;_,_,m,n=b.data
        eq=F if h<m or n<l else T if l==h==m==n else BOTH
        if op=='eq':return ans(eq)
        if op=='ne':return ans(BOTH^eq)
        if op=='lt':return ans(T if h<m else F if l>=n else BOTH)
        if op=='le':return ans(T if h<=m else F if l>n else BOTH)
        if op=='gt':return ans(T if l>n else F if h<=m else BOTH)
        if op=='ge':return ans(T if l>=n else F if h<m else BOTH)
    if op in ('eq','ne'):
        if a.kind!=b.kind and 'any' not in (a.kind,b.kind):
            return ans(F if op=='eq'else T)
        if a.kind=='unit' and b.kind=='unit':return ans(T if op=='eq'else F)
        if a.kind=='bool' and b.kind=='bool':
            m=F if not(a.data&b.data)else T if a.data==b.data and a.data in(T,F)else BOTH
            return ans(m if op=='eq'else BOTH^m)
        if a.kind=='text' and b.kind=='text' and a.data is not None and b.data is not None:
            m=F if not set(a.data).intersection(b.data)else T if len(a.data)==len(b.data)==1 and a.data==b.data else BOTH
            return ans(m if op=='eq'else BOTH^m)
    return boolean(BOTH,True,guard)
def narrow(v,op,c):
    if v.kind!=c.kind:return v
    if v.kind=='int' and v.data[:2]==c.data[:2]:
        sz,sg,l,h=v.data;z=only(c)
        if z is None:return v
        # Reuse existing composition's exact unary i64 feasibility before
        # restricting the enclosing interval. No empty-antecedent proof.
        if (sz,sg)==(64,True):
            q=variable('i64','same-local')
            if not feasible([Atom('ge',q,atom_const(l)),Atom('le',q,atom_const(h)),Atom(op,q,atom_const(z))]):return None
        if op=='lt':h=min(h,z-1)
        elif op=='le':h=min(h,z)
        elif op=='gt':l=max(l,z+1)
        elif op=='ge':l=max(l,z)
        elif op=='eq':l=max(l,z);h=min(h,z)
        elif op=='ne':
            if l==z:l+=1
            elif h==z:h-=1
        return None if l>h else integer(sz,sg,l,h,v.unknown)
    if op in ('eq','ne') and v.kind=='text' and c.data:
        x=c.data[0]
        if op=='eq':return text([x],v.unknown)if v.data is None or x in v.data else None
        if v.data is not None:
            vs=[z for z in v.data if z!=x];return text(vs,v.unknown)if vs else None
    if op in ('eq','ne') and v.kind=='bool' and c.data in(F,T):
        mask=v.data&(c.data if op=='eq'else BOTH^c.data);return boolean(mask,v.unknown)if mask else None
    return v
def refine(s,cond,truth):
    g=cond.guard
    if g is None and cond.origin is not None and cond.kind=='bool':g=(cond.origin,'eq',boolean(T))
    if g is None:return s
    slot,op,c=g
    if not truth:op=NEG[op]
    v=narrow(s.locals[slot],op,c)
    if v is None:return None
    ls=list(s.locals);ls[slot]=v
    return State(tuple(ls),s.stack)

def numeric(op,args,traps,typed=False,wrap=False):
    a,b=args
    if a.kind!='int' or b.kind!='int' or a.data[:2]!=b.data[:2] or not typed and not signed_type(a):
        traps.add(('E_TYPE','possible'))
        return ANY if typed else integer(unknown=True)
    sz,sg,l,h=a.data;_,_,m,n=b.data;mn,mx=bounds(sz,sg)
    if op in ('add','sub','mul'):
        if op=='add':lo,hi=l+m,h+n
        elif op=='sub':lo,hi=l-n,h-m
        else:lo,hi=min(l*m,l*n,h*m,h*n),max(l*m,l*n,h*m,h*n)
    else:
        if m<=0<=n:
            traps.add(('E_DIV_ZERO','certain' if m==n==0 else 'possible'))
            if m==n==0:return None
        if l==h and m==n:
            q=(abs(l)//abs(m))*(-1 if (l<0)!=(m<0)else 1)
            lo=hi=q if op=='div'else l-q*m
        else:
            if op=='div' and sg and l<=mn<=h and m<=-1<=n and not wrap:traps.add(('E_OVERFLOW','possible'))
            return integer(sz,sg,unknown=a.unknown or b.unknown)
    if lo<mn or hi>mx:
        if wrap:
            if lo==hi:
                z=lo%(1<<sz);z=z-(1<<sz)if sg and z>mx else z
                return integer(sz,sg,z,z,a.unknown or b.unknown)
            return integer(sz,sg,unknown=a.unknown or b.unknown)
        traps.add(('E_OVERFLOW','certain'if hi<mn or lo>mx else 'possible'))
        lo=max(lo,mn);hi=min(hi,mx)
        if lo>hi:return None
    return integer(sz,sg,lo,hi,a.unknown or b.unknown)
def get(a,b,traps):
    if a.kind=='record' and b.kind=='text' and b.data is not None:
        fs=dict(a.data);xs=[fs[k]for k in b.data if k in fs]
        if len(xs)<len(b.data):traps.add(('E_BOUNDS','certain'if not xs else 'possible'))
        return merged(xs)if xs else None
    if a.kind=='list' and signed_type(b):
        lo,hi,items,elem=a.data;_,_,l,h=b.data
        if h<0 or l>=hi:traps.add(('E_BOUNDS','certain'));return None
        if l<0 or h>=lo:traps.add(('E_BOUNDS','possible'))
        return elem if items is None else merged(items[max(l,0):min(h+1,len(items))])
    traps.add(('E_BOUNDS','possible'))
    return ANY
def primitive(name,args,traps):
    if name in ('add','sub','mul','div','mod'):return numeric(name,args,traps)
    if name in CMP:
        if name not in('eq','ne')and not all(signed_type(v)for v in args):traps.add(('E_TYPE','possible'));return boolean(unknown=True)
        return cmp(name,*args)
    if name=='not':
        a=args[0]
        if a.kind!='bool':traps.add(('E_TYPE','possible'));return boolean(unknown=True)
        g=a.guard
        if g is None and a.origin is not None:g=(a.origin,'eq',boolean(T))
        return boolean(BOTH^a.data if a.data!=BOTH else BOTH,a.unknown,None if g is None else(g[0],NEG[g[1]],g[2]))
    if name in ('and','or'):
        a,b=args
        if a.kind!='bool'or b.kind!='bool':traps.add(('E_TYPE','possible'));return boolean(unknown=True)
        mask=0
        for x,m in((False,F),(True,T)):
            for y,n in((False,F),(True,T)):
                if a.data&m and b.data&n:mask|=T if (x and y if name=='and'else x or y)else F
        return boolean(mask,a.unknown or b.unknown)
    if name=='select':
        c,a,b=args
        if c.kind!='bool':traps.add(('E_TYPE','possible'));return mark(join(a,b))
        return a if c.data==T else b if c.data==F else join(a,b)
    if name=='len':
        a=args[0]
        if a.kind=='list':return integer(lo=a.data[0],hi=a.data[1],unknown=a.unknown)
        if a.kind=='record':return integer(lo=len(a.data),hi=len(a.data),unknown=a.unknown)
        if a.kind=='text' and a.data is not None:return integer(lo=min(map(len,a.data)),hi=max(map(len,a.data)),unknown=a.unknown)
        traps.add(('E_TYPE','possible'))if a.kind!='text'else None
        return integer(lo=0,hi=HI,unknown=a.kind!='text' or a.unknown)
    if name=='get':return get(*args,traps)
    if name=='append':
        a,b=args
        if a.kind!='list':traps.add(('E_TYPE','possible'));return ANY
        lo,hi,items,elem=a.data
        if lo==HI:return None
        return seq(lo+1,min(HI,hi+1),None if items is None or len(items)>=ITEMS else [*items,b],join(elem,b),a.unknown)
    if name=='concat':
        a,b=args
        if a.kind==b.kind=='text':
            xs=None if a.data is None or b.data is None or len(a.data)*len(b.data)>8 or max(map(len,a.data))+max(map(len,b.data))>256 else [x+y for x in a.data for y in b.data]
            return text(xs,a.unknown or b.unknown)
        traps.add(('E_TYPE','possible'));return ANY
    if name in ('is_list','is_record','is_i64','is_bool','is_text','is_unit'):
        a=args[0];pred={'is_list':a.kind=='list','is_record':a.kind=='record','is_i64':signed_type(a),'is_bool':a.kind=='bool','is_text':a.kind=='text','is_unit':a.kind=='unit'}[name]
        return boolean(BOTH,True)if a.kind=='any'else boolean(T if pred else F)
    raise NotImplementedError(name)

class Facts:
    def __init__(self):self.values={};self.unknown=set();self.traps={};self.steps=0;self.widened=set();self.reached=set();self.complete=True
    def observe(self,pc,v):
        # Keep comparison derivation until it truly disagrees across paths.
        self.values[pc]=join(self.values.get(pc),v)
    def error(self,pc,traps):
        if traps:self.traps.setdefault(pc,set()).update(traps)
@dataclass
class Result:
    value:V|None
    facts:Facts

class Analyzer:
    def __init__(self,ir,type_map):
        self.ir=ir;self.functions=ir['functions'];self.types=type_map;self.cache={};self.active=set();self.total=0;self.unknown_functions=set()
    def type(self,t):return self.types.get(json.dumps(t,sort_keys=True,separators=(',',':')),{'kind':'any'})
    def param_domains(self,f):return tuple(domain(self.type(p['type']))for p in f['ports'])
    def result_domain(self,f):
        r=domain(self.type(f['returns']))
        if f['exits']!=['value']:r=product({'reason':text(f['exits']),'value':r})
        return mark(r)
    def unknown_result(self,i):
        self.unknown_functions.add(i);f=Facts();f.complete=False
        f.unknown=set(range(len(self.functions[i]['code'])))
        return Result(self.result_domain(self.functions[i]),f)
    def analyze(self,i,args):
        # Bounded abstract context, never a recursive execution/termination oracle.
        args=tuple(cap(a)for a in args);key=(i,args)
        if key in self.cache:return self.cache[key]
        f=self.functions[i]
        if key in self.active or len(self.active)>=12 or len(self.cache)>=CONTEXTS or self.total>=WORK or f['requires_atomic'] or f.get('type_params'):
            return self.unknown_result(i)
        self.active.add(key)
        try:
            r=self._interpret(i,args);self.cache[key]=r;return r
        finally:self.active.remove(key)
    def _interpret(self,i,args):
        f=self.functions[i];code=f['code'];facts=Facts();states={};todo=deque();result=None;unknown_return=False
        def enqueue(pc,s):
            if s is None:return
            if not 0<=pc<len(code):
                facts.error(min(max(pc,0),len(code)-1),{('invalid_control','possible')});return
            ls=states.setdefault(pc,[])
            if s in ls:return
            if pc not in facts.widened and len(ls)<PARTS:ls.append(s);todo.append((pc,s));return
            current=ls[0]
            for old in ls[1:]:
                current=statejoin(current,old)
                if current is None:break
            if current is not None:current=statejoin(current,s,True)
            if current is None:unknown_from(pc);return
            facts.widened.add(pc)
            if len(ls)==1 and ls[0]==current:return
            states[pc]=[current];todo.append((pc,current))
        def unknown_from(pc):
            nonlocal unknown_return
            unknown_return=True;facts.complete=False;pending=[pc]
            while pending:
                q=pending.pop()
                if not 0<=q<len(code)or q in facts.unknown:continue
                facts.unknown.add(q);r=code[q];op=r['op']
                if op=='end':continue
                if op=='jump':pending.append(r['a'])
                elif op=='jump_false':pending.extend([q+1,r['a']])
                else:pending.append(q+1)
        # Known args are observations accepted under exact host input scope,
        # not changes to declaration. Interprocedural Any stays conservative.
        # Intersect only when actual concrete kind is incompatible with
        # formal; unknown inputs become formal top on normal admitted paths.
        normalized=[]
        for a,t in zip(args,self.param_domains(f)):
            if t.kind=='any':normalized.append(a)
            elif a.kind=='any':normalized.append(mark(t))
            elif a.kind!=t.kind or a.kind=='int'and a.data[:2]!=t.data[:2]:
                facts.error(0,{('E_TYPE','certain')});return Result(None,facts)
            else:normalized.append(a)
        if len(args)!=len(f['ports']):return self.unknown_result(i)
        enqueue(0,State(tuple(normalized+[UNINIT]*(len(f['locals'])-len(args)))))
        local_steps=0
        while todo:
            pc,s=todo.popleft()
            if s not in states.get(pc,[]):continue
            if self.total>=WORK or local_steps>=6000:
                unknown_from(pc)
                for q,_ in todo:unknown_from(q)
                break
            self.total+=1;local_steps+=1;facts.steps+=1;facts.reached.add(pc)
            r=code[pc];op=r['op'];traps=set()
            try:
                if op=='const':out=push(s,const(r['literal']))
                elif op=='const_int':
                    t=self.type(r['literal']['type']);sz=t.get('bits');sg=t.get('signed');z=int(r['literal']['bits_hex'],16)
                    if sz not in(8,16,32,64):raise NotImplementedError
                    if sg and z>bounds(sz,sg)[1]:z-=1<<sz
                    out=push(s,integer(sz,sg,z,z))
                elif op=='load':
                    v=s.locals[r['a']]
                    if v.kind=='uninit':facts.error(pc,{('E_REF','certain')});continue
                    out=push(s,replace(v,origin=r['a']))
                elif op=='bind':
                    vs,t=pop(s,1);ls=list(t.locals);ls[r['a']]=cap(vs[0])
                    # No predicate refinement tied to stale local identities.
                    out=State(tuple(map(plain,ls)),tuple(map(plain,t.stack)))
                elif op=='unbind':
                    ls=list(s.locals);ls[r['a']]=UNINIT;out=State(tuple(map(plain,ls)),tuple(map(plain,s.stack)))
                elif op=='dup':out=push(s,s.stack[-1])
                elif op=='pop':_,out=pop(s,1)
                elif op=='record':
                    vs,t=pop(s,r['a']);v=product(dict(zip(r['literal'],vs)))if r['a']<=FIELDS else ANY;out=push(t,cap(v))
                elif op=='list':
                    vs,t=pop(s,r['a']);out=push(t,cap(seq(len(vs),len(vs),vs if len(vs)<=ITEMS else None,merged(vs))))
                elif op=='prim':
                    vs,t=pop(s,r['b'])
                    if r['primitive']=='select':
                        c=vs[0];facts.observe(pc,c if c.kind=='bool'else boolean(unknown=True))
                    v=primitive(r['primitive'],vs,traps)
                    facts.error(pc,traps)
                    if v is None:continue
                    out=push(t,cap(v)if v.kind in('record','list')else v)
                elif op in('int_binary','int_compare'):
                    vs,t=pop(s,2)
                    if op=='int_binary':v=numeric(r['operator'],vs,traps,True,r['overflow']=='wrap')
                    else:v=cmp(r['operator'],*vs)
                    facts.error(pc,traps)
                    if v is None:continue
                    out=push(t,v)
                elif op=='call':
                    vs,t=pop(s,r['b']);callee=self.functions[r['a']]
                    if callee['effect_mask'] or callee['requires_atomic']:raise NotImplementedError('effectful direct call')
                    actual=[ANY]*len(callee['ports'])
                    for slot,x in zip(r['edges'],vs):actual[slot]=plain(x)
                    sub=self.analyze(r['a'],actual)
                    if sub.facts.traps:facts.error(pc,{('callee_trap','possible')})
                    if not sub.facts.complete:facts.error(pc,{('callee_unknown','unknown')})
                    if sub.value is None:continue
                    out=push(t,plain(sub.value))
                elif op=='jump':
                    enqueue(r['a'],s);continue
                elif op=='jump_false':
                    vs,t=pop(s,1);c=vs[0]
                    if c.kind!='bool':facts.error(pc,{('E_TYPE','possible')});c=boolean(unknown=True)
                    allowed=0
                    for truth,bit,dst in ((True,T,pc+1),(False,F,r['a'])):
                        if c.data&bit:
                            refined=refine(t,c,truth)
                            if refined is not None:allowed|=bit;enqueue(dst,refined)
                    if allowed:facts.observe(pc,replace(c,data=allowed))
                    continue
                elif op=='end':
                    vs,_=pop(s,1);v=plain(vs[0]);exits=f['exits']
                    if exits!=['value']:v=product({'reason':text([exits[r['a']]]),'value':v})
                    result=join(result,v);continue
                else:raise NotImplementedError(op)
                enqueue(pc+1,out)
            except (NotImplementedError,ValueError,IndexError,KeyError,TypeError) as e:
                facts.error(pc,{('unsupported_transfer:'+op,'unknown')});unknown_from(pc)
        if unknown_return:result=join(result,self.result_domain(f))
        return Result(result,facts)

def canonical(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
def sha(x):return hashlib.sha256(canonical(x)).hexdigest()
def branch_rows(f,facts,scope):
    rows=[]
    for r in f['code']:
        select=r['op']=='prim'and r.get('primitive')=='select'
        if r['op']!='jump_false'and not select:continue
        pc=r['pc'];v=facts.values.get(pc)
        unknown=pc in facts.unknown or v is None and not facts.complete
        if unknown:
            mask=BOTH;quality='unknown_transfer_or_bound'
        elif v is None:mask=0;quality='no_abstract_reachability_under_scope'
        else:mask=v.data;quality='unknown_value_dependency'if v.unknown and mask==BOTH else 'sound_overapproximation'
        def edge(bit,target):
            if unknown:status='unknown'
            elif mask==0:status='impossible'
            elif not(mask&bit):status='impossible'
            elif mask==bit:status='proven'
            elif quality=='unknown_value_dependency':status='unknown'
            else:status='possible'
            return {'status':status,'target_pc':target}
        rows.append({'def_id':f['id'],'pc':pc,'path':r['path'],'kind':'select'if select else 'branch',
                     'scope':scope,'condition':{'truth':[b for b,m in((False,F),(True,T))if mask&m],
                       'quality':quality,'abstract_value':None if v is None else fmt(v),
                       'reachable_in_abstract_domain':bool(mask)},
                     'true_edge':edge(T,None if select else pc+1),'false_edge':edge(F,None if select else r['a']),
                     'meaning':'conditional on reaching node; possible is not a witness; impossible only within this scope',
                     'widened_at_node':pc in facts.widened})
    return rows
def trap_rows(f,facts):
    return [{'def_id':f['id'],'pc':pc,'path':f['code'][pc]['path'],'outcomes':[{'code':c,'status':'definite_in_some_partition' if s=='certain' else s}for c,s in sorted(ts)]}for pc,ts in sorted(facts.traps.items())]
