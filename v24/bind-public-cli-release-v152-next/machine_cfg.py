"""Pure bounded AMD64 semantic decoder for trusted checked LLVM proof; not an ELF or native runner."""
from dataclasses import dataclass
import re
class Hold(ValueError): pass
def need(x,m):
 if not x: raise Hold(m)
REG64=('rax','rcx','rdx','rbx','rsp','rbp','rsi','rdi','r8','r9','r10','r11','r12','r13','r14','r15')
REG32=('eax','ecx','edx','ebx','esp','ebp','esi','edi',*(f'r{i}d' for i in range(8,16)))
REG16=('ax','cx','dx','bx','sp','bp','si','di',*(f'r{i}w' for i in range(8,16)))
REG8=('al','cl','dl','bl','spl','bpl','sil','dil',*(f'r{i}b' for i in range(8,16)))
@dataclass(frozen=True)
class Reg:
 n:int; width:int; offset:int=0
 def text(self):
  if self.offset==8:return '%'+('ah','ch','dh','bh')[self.n]
  return '%'+{64:REG64,32:REG32,16:REG16,8:REG8}[self.width][self.n]
@dataclass(frozen=True)
class Imm:
 value:int; width:int
@dataclass(frozen=True)
class Mem:
 base:int; disp:int; width:int
 def text(self):return ('-0x'+format(-self.disp,'x') if self.disp<0 else '0x'+format(self.disp,'x') if self.disp else '')+'(%'+REG64[self.base]+')'
@dataclass(frozen=True)
class Ins:
 pc:int; raw:bytes; op:str; args:tuple; target:int|None=None
 @property
 def nxt(self):return self.pc+len(self.raw)
COND=('o','no','b','ae','e','ne','be','a','s','ns','p','np','l','ge','le','g')
def operands(a):
 out=[];start=0;depth=0
 for i,ch in enumerate(a):
  if ch=='(':depth+=1
  elif ch==')':depth-=1
  elif ch==',' and depth==0:out.append(a[start:i].strip());start=i+1
 if a.strip():out.append(a[start:].strip())
 need(depth==0,'bad operand punctuation');return out
def decode(pc,raw,mnemonic,arg):
 need(1<=len(raw)<=15,'machine instruction size');i=0;rex=0
 def u(n=1):
  nonlocal i
  need(i+n<=len(raw),'truncated encoding');v=int.from_bytes(raw[i:i+n],'little');i+=n;return v
 def si(n):
  v=u(n);return v-(1<<(8*n)) if v>>(8*n-1) else v
 if 0x40<=raw[0]<=0x4f:rex=u()
 w=64 if rex&8 else 32;R=8 if rex&4 else 0;X=8 if rex&2 else 0;B=8 if rex&1 else 0
 def reg(n,width):
  return Reg(n-4,8,8) if width==8 and not rex and 4<=n<=7 else Reg(n,width)
 def modrm(width):
  z=u();mod=z>>6;rr=(z>>3)&7;rm=z&7
  if mod==3:return rr,reg(rr+R,width),reg(rm+B,width)
  # Narrow actual LLVM addressing: base GPR plus signed displacement, no index or RIP-relative.
  if rm==4:
   sib=u();need((sib>>3)&7==4 and not X and sib>>6==0,'indexed addressing unsupported')
   rm=sib&7
  need(not(mod==0 and rm==5),'RIP/absolute addressing unsupported')
  d=0 if mod==0 else si(1 if mod==1 else 4)
  return rr,reg(rr+R,width),Mem(rm+B,d,width)
 def imm(n,width,signed=False):
  v=si(n) if signed else u(n);return Imm(v&((1<<width)-1),width)
 o=u();op=None;args=();target=None
 if 0x50<=o<=0x5f:
  need(not(rex&6),'invalid push/pop REX');op='push' if o<0x58 else 'pop';args=(reg((o&7)+B,64),)
 elif 0xb0<=o<=0xbf:
  width=8 if o<0xb8 else w;op='movabs' if width==64 else 'mov';args=(imm(width//8,width),reg((o&7)+B,width))
 elif o in (0x88,0x89,0x8a,0x8b):
  _,r,q=modrm(8 if o in (0x88,0x8a) else w);op='mov';args=(r,q) if o in (0x88,0x89) else (q,r)
 elif o==0x8d:
  _,r,q=modrm(w);need(isinstance(q,Mem) and w==64,'LEA form');op='lea';args=(q,r)
 elif o==0xc7:
  ext,r,q=modrm(w);need(ext==0 and not R,'mov immediate extension');op='mov';args=(imm(4,w,w==64),q)
 elif o in (0x01,0x09,0x11,0x19,0x21,0x29,0x31,0x39,0x84,0x85,0x38,0x3b,0x3a):
  width=8 if o in (0x84,0x38,0x3a) else w
  _,r,q=modrm(width);op={0x01:'add',0x09:'or',0x11:'adc',0x19:'sbb',0x21:'and',0x29:'sub',0x31:'xor',0x39:'cmp',0x84:'test',0x85:'test',0x38:'cmp',0x3b:'cmp',0x3a:'cmp'}[o];args=(q,r) if o in (0x3b,0x3a) else (r,q)
 elif o in (0x83,0x81):
  ext,r,q=modrm(w);need(not R,'group1 extension');op=('add','or','adc','sbb','and','sub','xor','cmp')[ext];args=(imm(1 if o==0x83 else 4,w,True),q)
 elif o==0xff:
  ext,r,q=modrm(w);need(ext in (0,1) and not R,'only inc/dec');op=('inc','dec')[ext];args=(q,)
 elif o==0xf7:
  ext,r,q=modrm(w);need(ext in (2,3,4,5,6,7) and not R,'group3 admitted form');op={2:'not',3:'neg',4:'mul',5:'imul',6:'div',7:'idiv'}[ext];args=(q,)
  need(isinstance(q,Reg),'group3 register only')
 elif o==0xc1:
  ext,r,q=modrm(w);need(ext in (5,7) and not R and isinstance(q,Reg),'admitted immediate register shift');op='shr' if ext==5 else 'sar';args=(imm(1,8),q)
 elif o==0x99:
  need(w==64 and rex==0x48,'only CQTO');op='cqto'
 elif o==0x0f:
  z=u()
  if 0x80<=z<=0x8f:
   v=si(4);op='j'+COND[z&15];target=pc+i+v
  elif 0x90<=z<=0x9f:
   ext,r,q=modrm(8);need(ext==0 and not R and isinstance(q,Reg),'SETcc register');op='set'+COND[z&15];args=(q,)
  elif 0x40<=z<=0x4f:
   _,r,q=modrm(w);need(isinstance(q,Reg),'CMOVcc register');op='cmov'+COND[z&15];args=(q,r)
  elif z==0xaf:
   _,r,q=modrm(w);need(isinstance(q,Reg),'IMUL register');op='imul';args=(q,r)
  else:raise Hold('unsupported 0f opcode')
 elif 0x70<=o<=0x7f:
  v=si(1);op='j'+COND[o&15];target=pc+i+v
 elif o in (0xe8,0xe9,0xeb):
  v=si(1 if o==0xeb else 4);op='call' if o==0xe8 else 'jmp';target=pc+i+v
 elif o==0xc3:op='ret'
 else:raise Hold('unsupported optimized opcode '+hex(o))
 need(i==len(raw),'trailing bytes');need(op==mnemonic,'actual decoded mnemonic mismatch '+op+'/'+mnemonic)
 if op.startswith('j') and op!='jmp':need(target!=pc+len(raw),'degenerate conditional target equals fallthrough')
 if target is not None:
  need(re.fullmatch(r'[0-9a-f]+ <[^>]+>',arg) and int(arg.split()[0],16)==target,'encoded branch/call mismatch')
 else:
  a=operands(arg);need(len(a)==len(args),'operand count')
  for x,t in zip(a,args):
   if isinstance(t,Imm):
    need(re.fullmatch(r'\$0x[0-9a-f]+',x) and int(x[1:],16)==t.value,'encoded immediate mismatch')
   else:need(t.text()==x,'encoded operand mismatch '+x+'/'+t.text())
 # New proof-only instructions register forms; existing stack verifier remains a separate mandatory gate.
 if op in ('adc','sbb','sar','shr','mul','imul','not','cmovle','idiv','div') or op.startswith('set'):
  need(all(not isinstance(a,Mem) and not (isinstance(a,Reg) and a.n==4) for a in args),'new register-only form')
 return Ins(pc,raw,op,args,target)
def successors(ins):
 if ins.op=='ret':return ()
 if ins.op=='jmp':return (ins.target,)
 if ins.op.startswith('j'):
  need(ins.target!=ins.nxt,'degenerate conditional CFG edge')
  return (ins.target,ins.nxt)
 return (ins.nxt,)
def writes(ins):
 """Exact conservative GPR identity clobber set. Stack effects separately checked."""
 o=ins.op;a=ins.args
 if o in ('ret','push','pop','call'):
  if o=='pop':return {4,a[0].n}
  return {4} if o!='call' else set(range(16))
 if o=='cqto':return {2}
 if o in ('div','idiv','mul') or o=='imul' and len(a)==1:return {0,2}
 if o in ('cmp','test','jmp') or o.startswith('j'):return set()
 need(a,'destination missing')
 return {a[-1].n} if isinstance(a[-1],Reg) else set()
def cfg(rows,start):
 need(start in rows and len(rows)<=4096,'bounded CFG')
 succ={p:successors(x) for p,x in rows.items()};pred={p:set() for p in rows}
 for p,ss in succ.items():
  for s in ss:need(s in rows,'external intra-function edge');pred[s].add(p)
 reached=set();todo=[start]
 while todo:
  p=todo.pop()
  if p in reached:continue
  reached.add(p);todo.extend(succ[p])
 need(reached==set(rows),'all instruction PCs structurally reachable')
 # Compact fixed-width bitsets bound storage by O(N^2) bits, not Python set objects.
 # Full fixed-point equations and explicit edge-intersection work cap.
 ordered=sorted(rows);bit={p:1<<i for i,p in enumerate(ordered)}
 allbits=(1<<len(ordered))-1
 dom={p:(bit[start] if p==start else allbits) for p in ordered};work=0
 for _ in range(len(rows)+1):
  changed=False
  for p in ordered:
   if p==start:continue
   d=allbits
   for q in pred[p]:
    work+=1;need(work<=250000,'dominator edge intersection work bound')
    d&=dom[q]
   d|=bit[p]
   if d!=dom[p]:dom[p]=d;changed=True
  if not changed:break
 else:raise Hold('dominator convergence')
 for p in ordered:
  if p==start:need(dom[p]==bit[start],'dominator entry equation');continue
  d=allbits
  for q in pred[p]:
   work+=1;need(work<=250000,'dominator final equation work bound')
   d&=dom[q]
  need(dom[p]==(d|bit[p]),'dominator full final equation')
 feedback={(p,s) for p,ss in succ.items() for s in ss if dom[p]&bit[s]}
 heads={s for _,s in feedback}
 indeg={p:sum((q,p) not in feedback for q in pred[p]) for p in rows};ready=sorted(p for p in rows if indeg[p]==0);order=[]
 while ready:
  p=ready.pop();order.append(p)
  for s in succ[p]:
   if (p,s) in feedback:continue
   indeg[s]-=1
   if indeg[s]==0:ready.append(s)
 need(len(order)==len(rows),'irreducible cycle not covered by feedback cuts')
 need(all(dom[q]&bit[p] for q,p in feedback),'feedback dominance')
 return succ,pred,dom,feedback,heads,order
