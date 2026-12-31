"""Bounded symbolic bitvector/boolean facts, no execution or external dependencies."""
from dataclasses import dataclass
import json
from machine_cfg import Reg,Imm,Mem,Hold,need,cfg,writes
MAX_STATES=16; MAX_TRANSFERS=100000; MAX_ATOMS=16; MAX_TERM_NODES=512
def width(t):return t[1]
def const(w,n):return ('c',w,n&((1<<w)-1))
def isconst(t):return t[0]=='c'
def nodes(t):
 return 1+sum(nodes(x) for x in t if isinstance(x,tuple)) if isinstance(t,tuple) else 1
def limited(t):need(nodes(t)<=MAX_TERM_NODES,'symbolic term cap');return t
def bnot(a):
 if isinstance(a,bool):return not a
 if a[0]=='not':return a[1]
 return ('not',a)
def band(*a):
 v=tuple(dict.fromkeys(x for x in a if x is not True))
 if False in v:return False
 if not v:return True
 if len(v)==1:return v[0]
 return limited(('and',*v))
def extract(t,off,w):
 need(0<=off and 1<=w and off+w<=width(t),'exact extraction range')
 if off==0 and w==width(t):return t
 if isconst(t):return const(w,t[2]>>off)
 if t[0]=='part':
  old,new,pos=t[2:]
  if pos<=off and off+w<=pos+width(new):return extract(new,off-pos,w)
  if off+w<=pos or off>=pos+width(new):return extract(old,off,w)
 if t[0]=='zext':
  if off+w<=width(t[2]):return extract(t[2],off,w)
  if off>=width(t[2]):return const(w,0)
 if t[0]=='extract':return extract(t[2],t[3]+off,w)
 return limited(('extract',w,t,off))
def zext(t,w):
 need(w>=width(t),'extension width')
 if w==width(t):return t
 if isconst(t):return const(w,t[2])
 return limited(('zext',w,t))
def part(old,v,ofs):
 need(width(old)==64 and ofs+width(v)<=64,'partial register write')
 return limited(('part',64,old,v,ofs))
def op2(op,a,b):
 w=width(a);need(w==width(b),'same width operands')
 if a==b:
  if op in ('xor','sub'):return const(w,0)
  if op in ('or','and'):return a
 if isconst(a) and isconst(b):
  x,y=a[2],b[2];f={'xor':lambda:x^y,'or':lambda:x|y,'and':lambda:x&y,'add':lambda:x+y,'sub':lambda:x-y}
  if op in f:return const(w,f[op]())
 return limited((op,w,a,b))
def bitnot(a):
 if isconst(a):return const(width(a),~a[2])
 return limited(('bnot',width(a),a))
def lshr(a,n):
 need(0<=n<width(a),'exact shift')
 if isconst(a):return const(width(a),a[2]>>n)
 if n==0:return a
 return limited(('lshr',width(a),a,n))
def upper(a,n):
 if n>=width(a):return True
 if isconst(a):return a[2]>>n==0
 if a[0]=='zext' and width(a[2])<=n:return True
 return ('upper',a,n)
def eq(a,b):
 need(width(a)==width(b),'comparison width')
 if a==b:return True
 if isconst(a) and isconst(b):return a[2]==b[2]
 if isconst(a):a,b=b,a
 if not (isconst(b) and b[2]==0):return ('eq',a,b)
 if a[0]=='bool':return bnot(a[2])
 if a[0]=='zext':return eq(a[2],const(width(a[2]),0))
 if a[0]=='xor':return eq(a[2],a[3])
 if a[0]=='bnot':return eq(a[2],const(width(a),-1))
 if a[0]=='or':return band(eq(a[2],const(width(a),0)),eq(a[3],const(width(a),0)))
 if a[0]=='lshr':
  z,n=a[2:]
  if z[0]=='or':return band(upper(z[2],n),upper(z[3],n))
  return upper(z,n)
 return ('eq',a,b)
def nz(a):return bnot(eq(a,const(width(a),0)))
def atoms(f):
 if isinstance(f,bool):return set()
 if f[0]=='not':return atoms(f[1])
 if f[0]=='and':return set().union(*(atoms(x) for x in f[1:]))
 return {f}
def evalf(f,d):
 if isinstance(f,bool):return f
 if f[0]=='not':return not evalf(f[1],d)
 if f[0]=='and':return all(evalf(x,d) for x in f[1:])
 return d[f]
def implies(facts,claim,charge,record):
 if claim is True:
  record({'claim':True,'constraints':[],'abstract_assignments':1});return True
 # Overapproximation: discard unrelated constraints, not feasible paths.
 chosen=[];a=atoms(claim)
 changed=True
 while changed:
  changed=False
  for f in facts:
   if f in chosen:continue
   z=atoms(f)
   if z&a and len(z|a)<=MAX_ATOMS:
    chosen.append(f)
    if z-a:a|=z;changed=True
 if len(a)>MAX_ATOMS:return False
 aa=sorted(a,key=repr)
 charge((1<<len(aa))*max(1,len(chosen)))
 for i in range(1<<len(aa)):
  d={x:bool(i>>j&1) for j,x in enumerate(aa)}
  if all(evalf(f,d) for f in chosen) and not evalf(claim,d):return False
 record({'claim':claim,'constraints':chosen,'abstract_assignments':1<<len(aa)})
 return True
def leaves(t):
 if not isinstance(t,tuple):return set()
 if t[0]=='u':return {t}
 return set().union(*(leaves(x) for x in t if isinstance(x,tuple)))
@dataclass(frozen=True)
class State:
 regs:tuple;zf:object;facts:tuple
class Engine:
 def __init__(self):self.serial=0;self.steps=0;self.logic_work=0;self.queries=[];self.evidence_bytes=0
 def logic(self,n):
  self.logic_work+=n;need(self.logic_work<=200000,'bounded boolean proof work')
 def fresh(self,w):
  self.serial+=1;return ('u',w,self.serial)
 def query(self,s,claim):
  return implies(s.facts,claim,self.logic,self.queries.append)
 def seed(self,known):
  return State(tuple(const(64,known[i]) if known[i] is not None else self.fresh(64) for i in range(16)),None,())
 def read(self,s,a):
  if isinstance(a,Imm):return const(a.width,a.value)
  if isinstance(a,Mem):return self.fresh(a.width)
  need(isinstance(a,Reg),'register read')
  return extract(s.regs[a.n],a.offset,a.width)
 def write(self,s,r,v):
  if isinstance(r,Mem):return s # no tracked memory state; subsequent load always fresh
  need(isinstance(r,Reg) and r.width==width(v),'register write width')
  rs=list(s.regs);old=rs[r.n]
  rs[r.n]=v if r.width==64 else zext(v,64) if r.width==32 else part(old,v,r.offset)
  # Facts refer to symbolic values, not register names. Drop facts whose old symbolic ID is no longer reachable.
  live=set().union(*(leaves(x) for x in rs))
  if s.zf is not None:live|=leaves(s.zf)
  ff=tuple(f for f in s.facts if leaves(f)<=live)
  return State(tuple(rs),s.zf,ff)
 def z(self,s,zf):return State(s.regs,zf,s.facts)
 def addfact(self,s,f):
  if f is None or isinstance(f,bool):return s
  q=tuple(dict.fromkeys((*s.facts,f)))
  # Safely forget oldest facts when cap reached; cannot remove paths.
  return State(s.regs,s.zf,q[-128:])
 def call(self,s,clobber):
  # Unknown memory has never been retained. Flags not preserved.
  s=self.z(s,None)
  for n in sorted(clobber):s=self.write(s,Reg(n,64),self.fresh(64))
  return s
 def transfer(self,s,x,clobbers):
  self.steps+=1;need(self.steps<=MAX_TRANSFERS,'abstract transfer cap')
  a=x.args;o=x.op
  if o=='mov' or o=='movabs':return self.write(s,a[-1],self.read(s,a[0]))
  if o=='lea':return self.write(s,a[-1],self.fresh(a[-1].width))
  if o=='cmp':
   return self.z(s,eq(self.read(s,a[0]),self.read(s,a[1])))
  if o=='test':
   v=op2('and',self.read(s,a[0]),self.read(s,a[1]));return self.z(s,eq(v,const(width(v),0)))
  if o in ('xor','or','and','add','sub'):
   v=op2(o,self.read(s,a[1]),self.read(s,a[0]));return self.z(self.write(s,a[1],v),eq(v,const(width(v),0)))
  if o=='not':return self.write(s,a[0],bitnot(self.read(s,a[0])))
  if o=='shr':
   v=lshr(self.read(s,a[1]),a[0].value);return self.z(self.write(s,a[1],v),None if a[0].value==0 else eq(v,const(width(v),0)))
  if o.startswith('set'):
   f=s.zf if o=='sete' else bnot(s.zf) if o=='setne' and s.zf is not None else None
   v=self.fresh(8) if f is None else const(8,int(f)) if isinstance(f,bool) else ('bool',8,f)
   return self.write(s,a[0],v)
  if o.startswith('cmov'):return self.write(s,a[1],self.fresh(a[1].width))
  if o=='cqto':
   v=s.regs[0];return self.write(s,Reg(2,64),('signmask',64,v))
  if o in ('idiv','div'):
   # Caller proves no hardware trap before transfer.
   d=a[0].width;need(d in (32,64),'division width')
   s=self.write(s,Reg(0,d),self.fresh(d));s=self.write(s,Reg(2,d),self.fresh(d));return self.z(s,None)
  if o=='call':return self.call(s,clobbers[x.target])
  if o in ('push','pop','ret'):
   for n in writes(x):s=self.write(s,Reg(n,64),self.fresh(64))
   return s
  if o.startswith('j'):return s
  if o in ('adc','sbb','sar','mul','imul','inc','dec','neg'):
   for n in writes(x):s=self.write(s,Reg(n,64),self.fresh(64))
   return self.z(s,None)
  raise Hold('no conservative transfer '+o)
 def branch(self,s,x,t):
  if x.op.startswith('j') and x.op!='jmp':need(x.target!=x.nxt,'degenerate conditional branch fact')
  # The other condition-code bits are not modeled; both edges preserved with no fact.
  if x.op not in ('je','jne') or s.zf is None:return s
  f=s.zf if (t==x.target)==(x.op=='je') else bnot(s.zf)
  return self.addfact(s,f)
 def division(self,s,x):
  self.queries=[]
  a=x.args[0];need(isinstance(a,Reg),'register divisor only')
  b=self.read(s,a);A=s.regs[0];D=s.regs[2]
  if x.op=='idiv':
   need(a.width==64 and a.offset==0 and D==('signmask',64,A),'signed64 dividend exact sign extension')
   need(self.query(s,nz(b)),'signed64 denominator nonzero unproved')
   special=band(eq(A,const(64,1<<63)),eq(b,const(64,-1)))
   need(self.query(s,bnot(special)),'signed64 MIN/-1 exclusion unproved')
   return 'signed64_sext_nonzero_no_MINneg1'
  need(x.op=='div' and a.width==32 and a.offset==0,'only unsigned32 fast path')
  need(extract(D,0,32)==const(32,0),'unsigned32 high dividend zero unproved')
  # Denominator nonzero may be proven directly or via exact full-width source and upper-zero.
  full=s.regs[a.n];direct=self.query(s,nz(b))
  narrow=self.query(s,band(nz(full),upper(full,32)))
  need(direct or narrow,'unsigned32 denominator nonzero unproved')
  # Require provenance for this narrowly admitted signed64 optimization fastpath.
  lo=extract(A,0,32)
  need(lo[0]=='extract' and lo[3]==0 and width(lo[2])==64,'exact low32 original numerator carrier unproved')
  orig=lo[2]
  need(A==zext(lo,64) and self.query(s,band(upper(orig,32),upper(full,32),nz(full))),'signed64 nonnegative fastpath equivalence unproved')
  return 'unsigned32_highzero_nonzero_signed_nonnegative_fastpath'
def clobber_summaries(functions):
 """functions keyed by actual code start, all decoded actual instructions; conservative may-write."""
 done={};active=set()
 def one(k):
  need(k in functions and k not in active,'closed nonrecursive call summary')
  if k in done:return done[k]
  active.add(k);ws=set()
  for x in functions[k].values():
   ws|=(one(x.target)|{4}) if x.op=='call' else writes(x)
  active.remove(k);done[k]=ws
  return ws
 for k in functions:one(k)
 return done
def const_states(rows,start,clobbers,edges,preds):
 """Forward must constants to fixed point, full CFG including feedback; None is unknown."""
 u=(None,)*16;before={};after={};pending=[start];n=0
 while pending:
  p=pending.pop();n+=1;need(n<=MAX_TRANSFERS,'must constant convergence cap')
  ins=rows[p];incoming=[after[q] for q in preds[p] if q in after]+([u] if p==start else [])
  need(incoming,'constant analysis missing incoming state')
  z=tuple(v[0] if len(set(v))==1 else None for v in zip(*incoming))
  if before.get(p)==z:continue
  before[p]=z;r=list(z)
  for i in (clobbers[ins.target]|{4} if ins.op=='call' else writes(ins)):r[i]=None
  if ins.op in ('mov','movabs') and isinstance(ins.args[-1],Reg):
   dst=ins.args[-1];src=ins.args[0]
   if dst.offset==0 and dst.width in (32,64) and isinstance(src,Imm):
    r[dst.n]=src.value
  y=tuple(r)
  if after.get(p)!=y:after[p]=y;pending.extend(edges[p])
 need(set(before)==set(rows),'constant analysis all nodes')
 # Explicit final global equation validation: no unprocessed actual incoming/feedback.
 for p in rows:
  inc=[after[q] for q in preds[p]]+([u] if p==start else [])
  need(inc and before[p]==tuple(v[0] if len(set(v))==1 else None for v in zip(*inc)),'must constant final equation')
 return before
def prove_function(rows,start,clobbers):
 succ,pred,dom,feedback,heads,order=cfg(rows,start)
 known=const_states(rows,start,clobbers,succ,pred)
 sites={p for p,x in rows.items() if x.op in ('idiv','div')}
 # Restrict analysis to paths that can reach a division before any feedback cut.
 relevant=set(sites);todo=list(sites)
 while todo:
  p=todo.pop()
  for q in pred[p]:
   if (q,p) not in feedback and q not in relevant:relevant.add(q);todo.append(q)
 need(all(rows[p].op=='cqto' and rows.get(rows[p].nxt) is not None and rows[rows[p].nxt].op=='idiv' for p in rows if rows[p].op=='cqto'),'unpaired CQTO')
 e=Engine();incoming={p:[] for p in relevant};proof={}
 for p in ({start}|heads)&relevant:incoming[p].append(e.seed(known[p]))
 for p in order:
  if p not in relevant:continue
  states=tuple(dict.fromkeys(incoming[p]));need(states and len(states)<=MAX_STATES,'complete relevant paths / disjunction cap')
  ins=rows[p]
  for s in states:
   if p in sites:
    rule=e.division(s,ins);witness={'rule':rule,'queries':list(e.queries),'low':s.regs[0],'high':s.regs[2],'divisor':e.read(s,ins.args[0])}
    e.evidence_bytes+=len(json.dumps(witness,separators=(',',':')));need(e.evidence_bytes<=1<<20,'division proof evidence cap')
    proof.setdefault(p,[]).append(witness)
   n=e.transfer(s,ins,clobbers)
   for t in succ[p]:
    if (p,t) in feedback or t not in relevant:continue
    q=e.branch(n,ins,t)
    if q not in incoming[t]:incoming[t].append(q)
    need(len(incoming[t])<=MAX_STATES,'path disjunction cap')
 need(set(proof)==sites,'all actual divide instructions proved')
 return {'sites':[{'pc':p,'rules':sorted({v['rule'] for v in proof[p]}),'paths':len(proof[p]),'witnesses':proof[p]}for p in sorted(proof)],'feedback_edges':sorted(feedback),'transfer_count':e.steps,'logic_work':e.logic_work,'all_division_sites_proven':True}
