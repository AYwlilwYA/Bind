"""V90 isolated V13 direct AMD64 scalar emitter, exact old emit + eager select."""
from i386 import Code,align,u32
from x86_64 import u64
from abi64 import incoming,prepare,release
def emit(c,f,fs,states,peak):
 prefix=str(f['index'])+':';L=lambda pc:prefix+str(pc)
 n=len(f['locals']);slot=lambda k:-8*(k+1);stk=lambda k:slot(n+k)
 scratch=stk(peak);outp=stk(peak+1);fuelp=stk(peak+2)
 frame=align(8*(n+peak+3),16)
 def mem(op,d):c.out(op,u32(d))
 def load(d):mem('488b85',d)
 def store(d):mem('488985',d)
 def imm(v):c.out('48b8',u64(v))
 c.out('55','4889e5','4881ec',u32(frame))
 mem('4889bd',outp);mem('4889b5',fuelp) # rdi/rsi
 regstore=['488995','48898d','4c8985','4c898d']
 regload=['488b95','488b8d','4c8b85','4c8b8d']
 for k,p in enumerate(f['ports']):
  if k<4:mem(regstore[k],slot(k))
  else:load(incoming(k));store(slot(k))
  if p['type']=='bool':load(slot(k));c.out('4883f801');c.cond('87',prefix+'badarg')
 for ins in f['code']:
  pc=ins['pc']
  if pc not in states:continue
  types,_=states[pc];h=len(types);op=ins['op'];a=ins['a'];b=ins['b']
  c.label(L(pc));mem('488b8d',fuelp);c.out('833900');c.cond('84',prefix+'budget');c.out('ff09')
  if op=='const':imm(int(ins['literal']));store(stk(h))
  elif op=='load':load(slot(a));store(stk(h))
  elif op=='bind':load(stk(h-1));store(slot(a))
  elif op in ('unbind','pop'):pass
  elif op=='dup':load(stk(h-1));store(stk(h))
  elif op=='prim':
   k=ins['primitive']
   if k=='select':
    # All three operands already evaluated in exact IR order. Only choose
    # which scalar slot survives; no lazy arm evaluation or extra fuel tick.
    no,done=c.gensym(),c.gensym()
    load(stk(h-3));c.out('4885c0');c.cond('84',no)
    load(stk(h-2));c.jmp(done)
    c.label(no);load(stk(h-1));c.label(done);store(stk(h-3))
   elif k=='not':load(stk(h-1));c.out('4883f001');store(stk(h-1))
   else:
    left,right=stk(h-2),stk(h-1);load(left)
    if k in ('add','sub'):
     mem('480385' if k=='add' else '482b85',right);c.cond('80',prefix+'overflow')
    elif k=='mul':
     mem('480faf85',right);c.cond('80',prefix+'overflow')
    elif k in ('div','mod'):
     # x86 IDIV #DE for divide by zero and MIN/-1; enforce language
     # checked semantics before the hardware operation. MIN%-1 is zero.
     mem('488b8d',right);c.out('4885c9');c.cond('84',prefix+'divzero')
     normal,done=c.gensym(),c.gensym()
     c.out('48ba',u64(1<<63),'4839d0');c.cond('85',normal)
     c.out('4883f9ff');c.cond('85',normal)
     if k=='div':c.jmp(prefix+'overflow')
     else:c.out('31c0');c.jmp(done)
     c.label(normal);c.out('4899','48f7f9') # CQO; IDIV RCX
     if k=='mod':c.out('4889d0')
     c.label(done)
    elif k in ('and','or'):mem('482385' if k=='and' else '480b85',right)
    else:
     mem('483b85',right);c.out('0f'+{'eq':'94','ne':'95','lt':'9c','le':'9e','gt':'9f','ge':'9d'}[k]+'c0','0fb6c0')
    store(left)
  elif op=='jump':c.jmp(L(a))
  elif op=='jump_false':load(stk(h-1));c.out('4885c0');c.cond('84',L(a))
  elif op=='call':
   by_port={port:k for k,port in enumerate(ins['edges'])}
   size=prepare(c,h,b,by_port,stk,load,mem,regload,u32)
   mem('488dbd',scratch);mem('488bb5',fuelp);c.call(a);release(c,size,u32)
   c.out('85c0');c.cond('85',prefix+'propagate');load(scratch);store(stk(h-b))
  elif op=='end':
   load(stk(h-1));mem('488b8d',outp);c.out('488901','31c0','c9c3')
 c.label(prefix+'overflow');c.out('b801000000','c9c3')
 c.label(prefix+'budget');c.out('b802000000','c9c3')
 c.label(prefix+'badarg');c.out('b803000000','c9c3')
 c.label(prefix+'propagate');c.out('c9c3')
 if any(i['pc'] in states and i.get('primitive') in ('div','mod') for i in f['code']):
  c.label(prefix+'divzero');c.out('b804000000','c9c3')
