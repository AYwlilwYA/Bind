"""Bounded machine-stack accounting for exact trusted LLVM scalar call-DAG ET_REL.
Not arbitrary machine-code memory safety, semantics or hostile object verification.
Input disassembly must be freshly produced by the exact pinned GNU objdump.
"""
import hashlib,json,pathlib,re,struct,sys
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
 cond={'jae','jb','je','jne','js'}
 computed={};edges={};callsites={}
 for f in fs:
  start=f['offset'];end=start+f['bytes'];ins={pc:v for pc,v in allins.items()if start<=pc<end}
  j=start
  while j<end:need(j in ins,'gap in function decode');j+=len(ins[j][0])
  need(j==end,'instruction straddles function end')
  leaf=not any(v[1]=='call'for v in ins.values());todo=[(start,0,())];seen={};own=0;sites=[];rets=0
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
 return {'schema':'bind-llvm-scalar-dag-stack-proof-v1','object_sha256':H(raw),'maximum_bytes_including_root_return':bound,'functions':[computed[k]for k in sorted(computed)],'scope':'machine stack depth/direct control and explicit rsp access only; trusted checked lowering, not arbitrary machine memory safety'}
if __name__=='__main__':
 need(len(sys.argv)==4 and sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'isolated exact stack verifier')
 raw=P(sys.argv[1]).read_bytes();report=json.loads(P(sys.argv[2]).read_bytes());dis=P(sys.argv[3]).read_text('ascii')
 print(json.dumps(verify(raw,report,dis),sort_keys=True,separators=(',',':')))
