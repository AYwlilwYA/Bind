"""Pure bounded GCC linear SSA normalization component.
Caller must provide independently established ABI and provenance; this component
only checks lexical/typed/CFG shape. No compiler capture or program authority.
"""
import re
import fixed_width_cfg_contract as V
import gcc_typed_cfg as OLD
CT={'unsigned char':('u8',1),'int':('i32',4),'unsigned int':('u32',4)}
C_TYPE=r'(?:unsigned char|unsigned int|int)'
C_ID=r'[A-Za-z_][A-Za-z0-9_]{0,63}'
SS=r'(?:_[0-9]+|[A-Za-z_][A-Za-z0-9_]*_[0-9]+)'
PARAM=re.compile(r'('+C_ID+r')_([0-9]+)\(D\)')
DEC=r'-?(?:0|[1-9][0-9]*)'
def require(cond,code,msg):V.need(cond,code,msg)
def ctype(t,allow_const=False):
 require(type(t)is str,'E_TYPE','actual compiler type text')
 qual=t.startswith('const ')
 if qual:require(allow_const,'E_SCOPE','only explicitly const local type');t=t[6:]
 require(t in CT,'E_TYPE','unsupported C integer type')
 return CT[t][0],qual
def asttype(t,allow_const=False):
 V.exact(t,('spelling','bytes'));z,q=ctype(t['spelling'],allow_const)
 w,_=V.TYPES[z];require(type(t['bytes'])is int and t['bytes']==w//8,'E_TYPE','actual Clang width differs')
 return z,q
def sections(text):
 pat=r'^;; Function ('+C_ID+r') \(\1, funcdef_no=[0-9]+, decl_uid=[0-9]+, cgraph_uid=[0-9]+, symbol_order=[0-9]+\)\s*$'
 parts=re.split(pat,text,flags=re.M);require(not parts[0].strip()and len(parts)>1 and len(parts)%2==1,'E_INPUT','actual GCC function sections')
 out={}
 for n,s in zip(parts[1::2],parts[2::2]):
  require(n not in out,'E_REF','duplicate GCC function');out[n]=s
 return out
def derive_function(name,body,abi,origin,source):
 head=list(re.finditer(r'^('+C_TYPE+r') '+re.escape(name)+r' \(([^\n]*)\)\n\{\n',body,flags=re.M));require(len(head)==1,'E_INPUT','actual GCC declaration')
 h=head[0];prefix=[x for x in body[:h.start()].splitlines()if x.strip()]
 require(prefix and prefix[-1]=='__attribute__((const))' and all(re.fullmatch(r'Renaming block #[0-9]+|Renaming statement [^\n;]+;',z)for z in prefix[:-1]),'E_SCOPE','unknown GCC prefix or missing actual const declaration')
 t,_=ctype(h[1]);params=[]
 for p in h[2].split(', ')if h[2]else []:
  m=re.fullmatch(r'('+C_TYPE+r') ('+C_ID+r')',p);require(m is not None,'E_SCOPE','actual GCC formal syntax');params.append((m[2],ctype(m[1])[0]))
 require(t==abi['returns'] and params==abi['params'],'E_TYPE','actual GCC/Clang ABI differs')
 tail=body[h.end():];end=tail.rfind('\n}');require(end>=0 and not tail[end+2:].strip(),'E_INPUT','actual SSA closing brace')
 parts=re.split(r'^;;   basic block ([0-9]+), loop depth 0, maybe hot\n',tail[:end],flags=re.M);require(len(parts)>1 and len(parts)%2==1,'E_SCOPE','only complete linear GCC block grammar')
 local={};artificial={}
 for line in parts[0].splitlines():
  if not line.strip():continue
  m=re.fullmatch(r'  (const )?('+C_TYPE+r') (D\.[0-9]+|'+SS+'|'+C_ID+r');',line)
  require(m is not None and m[3] not in local and m[3] not in artificial,'E_SCOPE','unknown or duplicate actual GCC local declaration')
  rawid=m[3];ty=ctype((m[1]or'')+m[2],True)[0]
  if rawid.startswith('D.'):
   require(not m[1],'E_SCOPE','unexpected const artificial declaration');artificial[rawid]=ty
  elif re.fullmatch(SS,rawid):require(not m[1],'E_SCOPE','unexpected const SSA temp');local[rawid]=(ty,'ssa')
  else:require(m[1]=='const 'and abi['locals'].get(rawid)==ty,'E_SCOPE','unproved named const local');local[rawid]=(ty,'base')
 require({n:t for n,(t,k)in local.items()if k=='base'}==abi['locals'],'E_REF','exact actual named local inventory')
 blocks=[];seen=set();rawlines=source.splitlines(keepends=True)
 for k,s in zip(parts[1::2],parts[2::2]):
  k=int(k);require(k not in seen,'E_REF','duplicate actual block');seen.add(k)
  # Independently validate every actually reported source-edge location before using
  # old exact structural block parser; it otherwise drops location annotations.
  for l in s.splitlines():
   if l.startswith(';;') and (m:=re.search(r'([^\s:]+):([0-9]+):([0-9]+)$',l)):
    file,line,col=m[1],int(m[2]),int(m[3]);require(file==origin['main_file'] and 1<=line<=len(rawlines) and 1<=col<=len(rawlines[line-1]),'E_REF','actual edge location outside pinned main')
  try:z=OLD.parse_block(k,s)
  except OLD.Refusal as e:raise V.Refusal(e.code,str(e))from e
  blocks.append(z)
 require(len(blocks)<=V.MAX_BLOCKS,'E_RESOURCE','actual block limit')
 param_types=dict(params);formal={};values={}
 for b in blocks:
  for l in b['ops']:
   for m in PARAM.finditer(l):
    n=m[1];s=n+'_'+m[2];require(n in param_types and (n not in formal or formal[n]==s),'E_REF','actual unique formal SSA')
    formal[n]=s;values[s]=param_types[n]
 require(set(formal)==set(param_types),'E_SCOPE','unseen or ambiguous actual formal SSA')
 require(not(set(values)&set(local)),'E_REF','formal overlaps local declarations')
 used=set();base_ids={}
 def declared(s):
  require(re.fullmatch(SS,s)is not None and len(s)<=64,'E_REF','invalid actual SSA label')
  if s in local and local[s][1]=='ssa':return local[s][0]
  m=re.fullmatch(r'('+C_ID+r')_([0-9]+)',s)
  require(m is not None and m[1]in local and local[m[1]][1]=='base','E_REF','actual SSA destination lacks declared type')
  require(m[1]not in base_ids,'E_REF','const local assigned multiple SSA definitions');base_ids[m[1]]=s
  return local[m[1]][0]
 def ref(s):
  m=PARAM.fullmatch(s);n=m[1]+'_'+m[2]if m else s
  require(n in values and (m is None or formal.get(m[1])==n),'E_REF','actual SSA use before definition')
  return {'ssa':n},values[n]
 def operand(s,t):
  if re.fullmatch(DEC,s):
   require(len(s)<=12,'E_RESOURCE','bounded literal');return {'literal':V.scalar(int(s),t),'lexeme':s,'type':t}
  v,z=ref(s);require(z==t,'E_TYPE','actual operand/result width differs');return v
 out=[]
 for i,b in enumerate(blocks):
  k=b['id'];prev=0 if i==0 else blocks[i-1]['id'];nxt=1 if i==len(blocks)-1 else blocks[i+1]['id']
  require(b['prev']==prev and b['next']==nxt and b['pred']==[('ENTRY','FALLTHRU')if i==0 else(prev,'FALLTHRU')] and b['succ']==[('EXIT',None)if i==len(blocks)-1 else(nxt,'FALLTHRU')],'E_REF','actual complete reciprocal straight-line GCC path')
  ops=[];terminal=None;label=False
  for j,l in enumerate(b['ops']):
   require(terminal is None,'E_SCOPE','actual op after return')
   if re.fullmatch(r'<L[0-9]+>:',l):
    require(j==0 and not label,'E_SCOPE','unknown positioned GCC label');label=True;continue
   if (m:=re.fullmatch(r'return (.+);',l)):
    require(i==len(blocks)-1,'E_SCOPE','return before final block');terminal={'op':'return','value':operand(m[1],t),'raw':l};continue
   m=re.fullmatch(r'('+SS+r') = (.+);',l);require(m is not None,'E_SCOPE','unknown actual GCC instruction')
   dst,rhs=m[1],m[2];require(dst not in values,'E_REF','duplicate actual SSA assignment');ty=declared(dst)
   z={'dst':dst,'type':ty,'raw':l}
   if (a:=re.fullmatch(r'\(('+C_TYPE+r')\) (.+)',rhs)):
    dest,_=ctype(a[1]);require(dest==ty,'E_TYPE','actual cast destination width differs');src,from_t=ref(a[2]);z.update(op='cast',src=src,**{'from':from_t})
   elif (a:=re.fullmatch(r'([^ ]+) (<<|>>|\+|-|\*|&|\|) ([^ ]+)',rhs)):
    op=a[2]
    if op in ('<<','>>'):
     require(re.fullmatch(DEC,a[3])is not None,'E_SCOPE','dynamic shift count');z.update(op='shift',operator={'<<':'shl','>>':'lshr'}[op],src=operand(a[1],ty),count=operand(a[3],'u32'))
    else:
     z.update(op='binary',operator={'+':'add','-':'sub','*':'mul','&':'and','|':'or'}[op],lhs=operand(a[1],ty),rhs=operand(a[3],ty))
   else:
    src,_=ref(rhs);require(values[src['ssa']]==ty,'E_TYPE','actual copy width differs');z.update(op='copy',src=src)
   ops.append(z);values[dst]=ty;used.add(dst)
  require((terminal is not None)==(i==len(blocks)-1),'E_REF','actual terminal return inventory')
  out.append({'id':k,'predecessors':[]if i==0 else[prev],'successors':[]if i==len(blocks)-1 else[nxt],'ops':ops,'terminator':terminal or{'op':'goto','target':nxt}})
 require(used=={n for n,(ty,z)in local.items()if z=='ssa'}|set(base_ids.values()) and set(base_ids)=={n for n,(ty,z)in local.items()if z=='base'},'E_REF','exact actual typed SSA declaration/definition inventory')
 declarations=[{'id':n,'type':ty,'kind':kind,'const':kind=='base','ssa':base_ids.get(n)if kind=='base'else n}for n,(ty,kind)in sorted(local.items())]+[{'id':n,'type':ty,'kind':'artificial','const':False,'ssa':None}for n,ty in sorted(artificial.items())]
 return {'schema':V.SCHEMA,'origin':origin,'symbol':name,'params':[{'source_name':n,'ssa':formal[n],'type':t}for n,t in params],'returns':abi['returns'],'entry':out[0]['id'],'declarations':declarations,'blocks':out}
