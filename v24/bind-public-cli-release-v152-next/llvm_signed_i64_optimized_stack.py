"""Bounded machine-stack accounting for exact trusted LLVM scalar call-DAG ET_REL.
Not arbitrary machine-code memory safety, semantics or hostile object verification.
Input disassembly must be freshly produced by the exact pinned GNU objdump.
"""
import hashlib,json,pathlib,re,struct,sys,stat,types
# Exact approved pure source bytes; isolated Python deliberately has no script-directory import.
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and not sys.flags.optimize):raise ValueError('isolated fact verifier')
_here=pathlib.Path(__file__).absolute().parent
if _here.resolve()!=_here:raise ValueError('exact verifier directory')
_module_pins={'machine_cfg':'47ae456df7c9307f3cc6e5f4c17f63c0b3fbe822e4306fdd39d043325030eeb8','machine_facts':'7f9f3fce942e1a0ea20fe630ee9bf86ec860c3b61e4db29172f434a8d900fc75'}
for _name,_sha in _module_pins.items():
 _path=_here/(_name+'.py');_st=_path.lstat()
 if _path.resolve()!=_path or not stat.S_ISREG(_st.st_mode) or _st.st_nlink!=1 or _name in sys.modules:raise ValueError('exact pure module identity')
 _raw=_path.read_bytes()
 if hashlib.sha256(_raw).hexdigest()!=_sha or _path.lstat()!=_st:raise ValueError('exact pure module bytes')
 _mod=types.ModuleType(_name);_mod.__file__=str(_path);sys.modules[_name]=_mod
 exec(compile(_raw,str(_path),'exec'),_mod.__dict__)
from machine_cfg import decode as decode_semantics
from machine_facts import prove_function,clobber_summaries
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
def operands(s):
 out=[];depth=0;start=0
 for i,c in enumerate(s):
  if c=='(':depth+=1
  elif c==')':depth-=1
  elif c==','and depth==0:out.append(s[start:i].strip());start=i+1
  need(depth>=0,'unbalanced operand')
 need(depth==0,'unbalanced operand')
 if s.strip():out.append(s[start:].strip())
 return out
REG=re.compile(r'%(?:r(?:ax|bx|cx|dx|si|di|bp|sp|[89]|1[0-5])|e(?:ax|bx|cx|dx|si|di|bp|sp)|(?:ax|bx|cx|dx|si|di|bp|sp)|[abcd][lh]|(?:sil|dil|bpl|spl)|r(?:[89]|1[0-5])[dwb])\Z')
RSP={'%rsp','%esp','%sp','%spl'}
def regwidth(s):
 if not REG.fullmatch(s):return None
 if re.fullmatch(r'%r(?:ax|bx|cx|dx|si|di|bp|sp|[89]|1[0-5])',s):return 8
 if s.startswith('%e')or re.fullmatch(r'%r(?:[89]|1[0-5])d',s):return 4
 if re.fullmatch(r'%(?:ax|bx|cx|dx|si|di|bp|sp|r(?:[89]|1[0-5])w)',s):return 2
 return 1
def width(op,args,index):
 if op=='lea':return 8 # address of own scratch, conservative object extent
 if op.startswith('set'):return 1
 if op=='movzbl':need(index==0,'movzbl source');return 1
 if op=='movslq':need(index==0,'movslq source');return 4
 if op in ('movq','cmpq'):return 8
 rr=[regwidth(a)for i,a in enumerate(args)if i!=index and regwidth(a)is not None]
 need(rr and len(set(rr))==1,'unresolved direct stack memory width')
 return rr[0]
def intrel(pc,b,op):
 if op=='call':
  need(len(b)==5 and b[0]==0xe8,'direct rel32 call');return pc+5+int.from_bytes(b[1:],'little',signed=True)
 if op=='jmp':
  need((len(b)==5 and b[0]==0xe9)or(len(b)==2 and b[0]==0xeb),'direct branch');return pc+len(b)+int.from_bytes(b[1:],'little',signed=True)
 need((len(b)==2 and 0x70<=b[0]<=0x7f)or(len(b)==6 and b[0]==0x0f and 0x80<=b[1]<=0x8f),'direct conditional branch')
 return pc+len(b)+int.from_bytes(b[1:]if len(b)==2 else b[2:],'little',signed=True)
# Separate signed O0 observed machine extension. Exact emitted form only, not a general AMD64 verifier.
# Verify that actual signed divide sites have nonzero and MIN/-1 control guards with no bypass.
def signed_guard(ins,leaf):
 pcs=sorted(ins);idx={p:i for i,p in enumerate(pcs)};pred={p:set()for p in pcs}
 branch={'jae','jb','je','jne','js'}
 for pc,(b,op,arg) in ins.items():
  nxt=pc+len(b)
  if op=='ret':succ=[]
  elif op=='jmp'or op in branch:
   at=intrel(pc,b,op);need(at in ins,'guard branch target in same function');succ=[at]if op=='jmp'else [at,nxt]
  else:succ=[nxt]
  for q in succ:need(q in ins,'guard CFG edge in same function');pred[q].add(pc)
 def exact(row,want):
  b,op,arg=row;hx,o,a=want
  return op==o and (a is None or arg==a) and (hx is None or b==bytes.fromhex(hx))
 def seqmatch(ps,spec):return len(ps)==len(spec) and all(exact(ins[p],w)for p,w in zip(ps,spec))
 def test_ret(pc,status):
  need(pc in ins,'guard return target')
  b,op,arg=ins[pc];nxt=pc+len(b)
  need(exact(ins[pc],('b8 '+('04'if status==4 else'01')+' 00 00 00','mov',f'$0x{status},%eax'))and nxt in ins and exact(ins[nxt],('c3','ret','')),'exact local arithmetic error exit')
 prefix=[
  ('48 8b 44 24 e8','mov','-0x18(%rsp),%rax'),
  ('48 89 44 24 b0','mov','%rax,-0x50(%rsp)'),
  ('48 8b 44 24 e0','mov','-0x20(%rsp),%rax'),
  ('48 89 44 24 b8','mov','%rax,-0x48(%rsp)'),
  ('48 83 f8 00','cmp','$0x0,%rax'),(None,'je',None),
  ('48 8b 4c 24 b8','mov','-0x48(%rsp),%rcx'),
  ('48 8b 44 24 b0','mov','-0x50(%rsp),%rax'),
  ('48 ba 00 00 00 00 00 00 00 80','movabs','$0x8000000000000000,%rdx'),
  ('48 39 d0','cmp','%rdx,%rax'),('0f 94 c0','sete','%al'),
  ('48 83 f9 ff','cmp','$0xffffffffffffffff,%rcx'),('0f 94 c1','sete','%cl'),
  ('20 c8','and','%cl,%al'),('a8 01','test','$0x1,%al'),(None,'jne',None)]
 divide=[('48 8b 4c 24 b8','mov','-0x48(%rsp),%rcx'),
  ('48 8b 44 24 b0','mov','-0x50(%rsp),%rax'),('48 99','cqto',''),('48 f7 f9','idiv','%rcx')]
 special=[(None,'jmp',None),('31 c0','xor','%eax,%eax'),('89 c2','mov','%eax,%edx'),
  ('48 89 54 24 a8','mov','%rdx,-0x58(%rsp)'),(None,'jmp',None)]
 def getrange(i,count):
  return pcs[i-count+1:i+1] if i>=count-1 else []
 def target(pc):b,op,arg=ins[pc];return intrel(pc,b,op)
 guards=[]
 for pc,(b,op,arg) in ins.items():
  if op=='cqto':
   need(pc+len(b) in ins and exact(ins[pc],('48 99','cqto','')) and exact(ins[pc+len(b)],('48 f7 f9','idiv','%rcx')),'exact implicit RDX:RAX sign extension directly before register divide')
  if op!='idiv':continue
  need(leaf and not any(o in ('push','pop')or (o in ('add','sub')and a.endswith(',%rsp'))for _,o,a in ins.values()),'observed leaf/no RSP adjustment for divide guard')
  i=idx[pc];q=getrange(i,len(prefix)+len(divide));m=getrange(i,len(prefix)+len(special)+len(divide))
  quotient=seqmatch(q,prefix+divide);remainder=seqmatch(m,prefix+special+divide)
  need(quotient!=remainder,'exact reviewed signed divide or remainder guard pattern')
  ps=q if quotient else m
  for k in range(1,len(prefix)):need(pred[ps[k]]=={ps[k-1]},'no incoming branch bypasses zero/special guard')
  test_ret(target(ps[5]),4)
  if quotient:
   test_ret(target(ps[15]),1)
   for k in range(len(prefix),len(ps)):need(pred[ps[k]]=={ps[k-1]},'no incoming branch bypasses guard/reloads/cqto')
   out=pcs[i+1];need(exact(ins[out],('48 89 44 24 e8','mov','%rax,-0x18(%rsp)'))and pred[out]=={pc},'actual quotient result carrier')
  else:
   # Guard special condition only enters the zero-producing remainder path;
   # ordinary path jumps directly to guarded loads, not into the divide instruction.
   need(target(ps[15])==ps[17] and target(ps[16])==ps[21],'actual special/remainder safe branch targets')
   need(pred[ps[16]]=={ps[15]} and pred[ps[17]]=={ps[15]},'two guard successors only')
   for k in (18,19,20):need(pred[ps[k]]=={ps[k-1]},'special case writes zero without divide')
   need(pred[ps[21]]=={ps[16]},'no other safe reload predecessor')
   for k in range(22,len(ps)):need(pred[ps[k]]=={ps[k-1]},'no incoming branch bypasses guarded remainder division')
   out=pcs[i+1];join=pcs[i+2]
   need(exact(ins[out],('48 89 54 24 a8','mov','%rdx,-0x58(%rsp)'))and pred[out]=={pc} and target(ps[20])==join and pred[join]=={ps[20],out} and exact(ins[join],('48 8b 44 24 a8','mov','-0x58(%rsp),%rax')),'exact special/ordinary remainder join')
  guards.append({'pc':pc,'kind':'quotient'if quotient else'remainder','zero_guard':ps[5],'min_overflow_guard':ps[15],'division_register':'rcx'})
 return guards
def verify(raw,report,dis):
 need(report['object_sha256']==H(raw)and report['no_undefined'] is True and report['nonexecutable_stack']is True,'exact strict ELF proof')
 need(not any(r['target']=='.text'for r in report['relocations']),'first formal scope no text relocations; actual direct branch offsets only')
 off=struct.unpack_from('<Q',raw,40)[0];_,n,idx=struct.unpack_from('<HHH',raw,58)
 rows=[struct.unpack_from('<IIQQQQIIQQ',raw,off+64*j)for j in range(n)]
 nr=rows[idx];names=raw[nr[4]:nr[4]+nr[5]]
 text=[r for r in rows if names[r[0]:names.index(b'\0',r[0])]==b'.text'];need(len(text)==1,'exact text');r=text[0];code=raw[r[4]:r[4]+r[5]]
 fs=sorted(report['functions'],key=lambda f:f['offset']);by={f['offset']:f for f in fs};need(len(by)==len(fs)and 1<=len(fs)<=6,'exact funcs')
 allins={}
 for line in dis.splitlines():
  if '\t'not in line:continue
  chunks=line.split('\t');addr=chunks[0].strip()
  if not re.fullmatch('[0-9a-f]+:',addr):continue
  pc=int(addr[:-1],16)
  if not any(f['offset']<=pc<f['offset']+f['bytes']for f in fs):continue
  need(len(chunks)>=3,'complete wide disassembly');b=bytes.fromhex(chunks[1]);asm=' '.join(chunks[2:]).strip();need(b and len(b)<=15 and code[pc:pc+len(b)]==b and pc not in allins,'instruction bytes exact')
  p=asm.split(None,1);allins[pc]=(b,p[0],p[1]if len(p)==2 else '')
 allowed={'add','and','cltq','cmp','cmpq','dec','imul','inc','lea','mov','movabs','movq','movslq','movzbl','neg','or','seta','setb','sete','setg','setl','setne','shr','sub','test','xor'}
 cond={'jo','jno','jb','jae','je','jne','jbe','ja','js','jns','jp','jnp','jl','jge','jle','jg'}
 # First decode every actual instruction, using encoding/operand semantics, not object-specific shape.
 decoded={}
 for f in fs:
  start=f['offset'];end=start+f['bytes']
  decoded[start]={pc:decode_semantics(pc,b,op,arg) for pc,(b,op,arg) in allins.items() if start<=pc<end}
 summaries=clobber_summaries(decoded)
 facts={start:prove_function(rows,start,summaries) for start,rows in decoded.items()}
 computed={};edges={};callsites={};signed_divisions=[]
 for f in fs:
  start=f['offset'];end=start+f['bytes'];ins={pc:v for pc,v in allins.items()if start<=pc<end}
  j=start
  while j<end:need(j in ins,'gap in function decode');j+=len(ins[j][0])
  need(j==end,'instruction straddles function end')
  leaf=not any(v[1]=='call'for v in ins.values());signed_divisions.extend(facts[start]['sites']);todo=[(start,0,())];seen={};own=0;sites=[];rets=0
  while todo:
   pc,d,saved=todo.pop();need(pc in ins and -4096<=d<=0,'bounded path stack')
   if pc in seen:need(seen[pc]==(d,saved),'different stack depth/saved registers at machine CFG join');continue
   seen[pc]=(d,saved);b,op,arg=ins[pc];nxt=pc+len(b);ops=operands(arg);own=max(own,-d);succ=[nxt]
   if op=='push':
    need(len(ops)==1 and regwidth(ops[0])==8 and ops[0]not in RSP,'known register push only')
    d-=8;saved=(*saved,(d,ops[0]));own=max(own,-d)
   elif op=='pop':
    need(len(ops)==1 and saved and saved[-1]==(d,ops[0]),'restore exact saved register')
    d+=8;saved=saved[:-1]
   elif op in ('add','sub')and len(ops)==2 and ops[-1]=='%rsp':
    need(re.fullmatch(r'\$0x[0-9a-f]+',ops[0])is not None,'fixed immediate stack adjustment')
    k=int(ops[0][1:],16);need(k%8==0 and k<=4096,'aligned bounded allocation')
    d+=k if op=='add'else -k
    need(-4096<=d<=0 and (not saved or d<=saved[-1][0]),'cannot bypass saved register');own=max(own,-d)
   elif op=='mov'and len(ops)==2 and ops[0]=='%rsp':
    need(regwidth(ops[1])==8 and ops[1]not in RSP and d+8<=0 and all(d+8<=q or d>=q+8 for q,_ in saved),'read-only stack scratch address to ordinary GPR')
    # Address creation does not change RSP; pointer use remains trusted lowered LLVM.
    own=max(own,-d)
   elif op=='call':
    target=intrel(pc,b,op);need(re.fullmatch(r'[0-9a-f]+ <[^>]+>',arg)and int(arg.split()[0],16)==target and target in by and (8+d)%16==0,'exact local direct call with SysV stack alignment')
    sites.append((pc,-d,target))
   elif op=='ret':
    need(b==b'\xc3'and not arg and d==0 and not saved,'plain balanced return');rets+=1;succ=[]
   elif op=='jmp'or op in cond:
    target=intrel(pc,b,op);need(re.fullmatch(r'[0-9a-f]+ <[^>]+>',arg)and int(arg.split()[0],16)==target and target in ins,'only actual direct intra-function branches')
    succ=[target]if op=='jmp'else [target,nxt]
   elif op in ('cqto','idiv','div','adc','sbb','sar','mul','not','cmovle') or (op=='imul' and len(ops)==1):
    # Encoding-family decoder already established register-only operands and exact implicit effects.
    # Each hardware divide independently discharged by the complete abstract path proof above.
    need(decoded[start][pc].op==op and (op not in ('idiv','div') or any(r['pc']==pc for r in facts[start]['sites'])),'new exact decoded operation and actual divide proof')
   else:
    need(op in allowed,'unadmitted machine mnemonic '+op)
    for k,x in enumerate(ops):
     if not re.search(r'%(?:rsp|esp|sp|spl)\b',x):continue
     m=re.fullmatch(r'(-?0x[0-9a-f]+)?\(%rsp\)',x);need(m is not None,'no dynamic stack use or direct rsp alias')
     o=int(m[1],16)if m[1]else 0;w=width(op,ops,k)
     need((o>=0 or leaf and o>=-128)and d+o+w<=0 and d+o>=-4096,'direct stack access within allocation or leaf red zone')
     need(all(d+o+w<=q or d+o>=q+8 for q,_ in saved),'direct stack access cannot overlap saved register')
     own=max(own,-(d+o))
   need(-4096<=d<=0,'bounded stack state')
   for k in succ:todo.append((k,d,saved))
  need(set(seen)==set(ins)and rets>0,'complete machine CFG and balanced reachable exit')
  computed[start]={'name':f['name'],'local_bytes_below_entry':own,'instruction_count':len(ins),'direct_calls':[{'pc':pc,'depth_at_call':d,'target':by[k]['name']}for pc,d,k in sites]}
  edges[start]=[k for _,_,k in sites];callsites[start]=sites
 root=[f['offset']for f in fs if f['name']==report['root']];need(len(root)==1,'one root')
 reached=set();memo={}
 def depth(j,active):
  need(j not in active,'recursive machine call graph');reached.add(j)
  if j in memo:return memo[j]
  val=max([computed[j]['local_bytes_below_entry'],*(d+8+depth(k,active|{j})for _,d,k in callsites[j])]);memo[j]=val;return val
 bound=depth(root[0],set())+8 # caller return address
 need(len(reached)==len(fs)and bound<=4096,'closed machine graph and bounded stack')
 return {'schema':'bind-llvm-scalar-dag-stack-proof-v1','object_sha256':H(raw),'maximum_bytes_including_root_return':bound,'functions':[computed[k]for k in sorted(computed)],'signed_division_guards':signed_divisions,'scope':'machine stack depth/direct control and explicit rsp access plus bounded symbolic division fault and signed nonnegative fastpath proof; trusted checked lowering, not arbitrary machine memory safety','division_fact_proofs':facts}
if __name__=='__main__':
 need(len(sys.argv)==4 and sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'isolated exact stack verifier')
 raw=P(sys.argv[1]).read_bytes();report=json.loads(P(sys.argv[2]).read_bytes());dis=P(sys.argv[3]).read_text('ascii')
 print(json.dumps(verify(raw,report,dis),sort_keys=True,separators=(',',':')))
