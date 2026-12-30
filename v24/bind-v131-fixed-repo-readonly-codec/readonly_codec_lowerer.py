"""Generic selected GCC14 readonly span scalar graph adapter, candidate.
Actual official compiler AST/SSA only. No original business implementation
replayed in Bind, no C backend, no authority or foreign host execution.
"""
import argparse,sys,pathlib,re,json,hashlib,subprocess,tempfile,collections
P=pathlib.Path
GCC=P('/usr/bin/x86_64-linux-gnu-gcc-14')
CC1=P('/usr/libexec/gcc/x86_64-linux-gnu/14/cc1')
GCC_SHA='a23ecab8ff08f09ad8c80602c2c5df7f49e09c25905cb8975902e101bf72635f'
CC1_SHA='02675980109a4a5496cddf67d5286de57942759edc830deaa525e36f9a2a0291'
MEM={'memory_ssa.py':'cc5ad4ce3ef468c3ead8a9000068bbba691df224f3288f4abd954aa462afe0a6','scalar_base.py':'460d67a93376cbcfacd0dc98b4967c03f5516be67daa17c1ccc25ad044634200','scalar-dependency/ssa_bridge.py':'95a40d43e8f5c52e60b3ed1d807ebb28132ad43dc5744d5478da90057f3da053'}
ORIGIN_SHA='ec8cdf1c3a2537f3d11bd254d8dd325cfce17d4d1a3618fa94a5909623371fb0'
U8=(8,False);U32=(32,False);U64=(64,False);I32=(32,True)
SUPPORTED={U8,U32,U64,I32}
def need(q,m):
 if not q:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def compiler_sections(s,raw):
 pat=r'(?m)^;; Function ([A-Za-z_][A-Za-z0-9_]*) \(null\)\s*$' if raw else r'(?m)^;; Function ([A-Za-z_][A-Za-z0-9_]*) \([^\n]+\)\s*$'
 chunks=re.split(pat,s);out={}
 need(len(chunks)%2==1 and len(chunks)>1,'actual GCC function section headers')
 for n,body in zip(chunks[1::2],chunks[2::2]):
  need(n not in out,'duplicate actual compiler function '+n)
  out[n]=(';; Function '+n+' (null)\n' if raw else ';; Function '+n+' (scope)\n')+body
 return out
def aliases_proof(raw):
 """Confirm the actual compiler raw type_decl identity, width and sign;
 no inference from the alias spelling. This does not parse C source."""
 table={}
 for m in re.finditer(r'(?m)^@(\d+)\s+(\w+)\s+(.*(?:\n[ \t]+[^\n]*)*)',raw):table[m[1]]=(m[2],m[3])
 def field(i,k):
  kind,body=table.get(i,('',''));m=re.search(r'(?<![A-Za-z0-9_])'+re.escape(k)+r'\s*:\s*@(\d+)',body);return m[1]if m else None
 def ident(i):
  kind,b=table.get(i,('',''));m=re.search(r'\bstrg:\s+(.*?)\s+lngt:',b);return m[1]if kind=='identifier_node'and m else None
 def width(i):
  kind,b=table.get(i,('',''));m=re.search(r'\bprec:\s+(\d+)',b);n=re.search(r'\bsign:\s+(unsigned|signed)',b)
  return (int(m[1]),n[1]=='signed')if kind=='integer_type'and m and n else None
 expected={'uint8_t':U8,'uint64_t':U64,'size_t':U64,'sizetype':U64}
 seen={}
 for i,(kind,b)in table.items():
  if kind=='type_decl':
   n=ident(field(i,'name'))
   if n in expected:
    t=width(field(i,'type'));need(t==expected[n],'actual typedef width/sign disagreement '+str(n));seen[n]=t
 # All readonly pointer parameter/indirections explicitly require const
 # unsigned byte pointed type as given by actual raw GCC type.
 for i,(kind,b)in table.items():
  if kind=='parm_decl':
   ti=field(i,'type')
   if table.get(ti,('', ''))[0]=='pointer_type':
    pt=field(ti,'ptd');q=table.get(pt,('', ''))[1]
    need(width(pt)==U8 and re.search(r'\bqual:\s+c\b',q),'actual raw readonly byte formal type required')
 return seen
def load_helpers(public):
 m=public/'v24/bind-c-gcc14-byte-memory'
 for n,h in MEM.items():need(sha((m/n).read_bytes())==h,'exact prior SSA '+n)
 o=public/'v24/bind-v123-readonly-span5/ssa'
 need(sha((o/'readonly_span_ssa.py').read_bytes())==ORIGIN_SHA,'exact previous readonly origin proof')
 sys.path[:0]=[str(m),str(o)];import memory_ssa as M,readonly_span_ssa as O
 need(P(M.__file__).resolve()==m/'memory_ssa.py'and P(O.__file__).resolve()==o/'readonly_span_ssa.py','actual exact prior adapter module location')
 return M,O
def selected_funcs(M,raw,ssa,project,unit,names):
 A=compiler_sections(raw,True);B=compiler_sections(ssa,False)
 need(set(names)<=set(A)&set(B)and len(names)==len(set(names)),'selected official compiler functions present')
 actual={};proof={}
 for n in names:
  # Only exact known GCC branch prediction annotation; no executable SSA
  # statement is removed or rewritten. Older parser already recognizes
  # equivalent early-return annotation.
  block=re.sub(r'(?m)^\s*// predicted unlikely by continue predictor\.\s*$','',B[n])
  ap=aliases_proof(A[n]);proof[n]={'aliases':{k:list(v)for k,v in ap.items()},'raw_sha256':sha(A[n].encode()),'ssa_semantic_section_sha256':sha(block.encode())}
  for alias in ('uint8_t','uint64_t','size_t'):
   if re.search(r'\b'+alias+r'\b',block):need(alias in ap,'actual raw compiler typedef evidence missing '+alias)
  # Narrow isolated augmentation of the exact mature SSA parser, not its
  # frozen public file. Actual raw alias proof above precedes augmentation.
  oldtypes,oldpat=M.TYPES,M.TYPEPAT
  try:
   M.TYPES={**oldtypes,'uint8_t':U8,'uint64_t':U64,'const uint8_t *':M.RO}
   M.TYPEPAT='(?:'+'|'.join(sorted(map(re.escape,M.TYPES),key=len,reverse=True))+')'
   fs=M.parse_ssa(project,unit,block,M.parse_linkage(A[n]),M.official_type_proofs(A[n]))
  finally:M.TYPES,M.TYPEPAT=oldtypes,oldpat
  need(len(fs)==1 and fs[0].name==n,'actual single selected function parse')
  actual[n]=fs[0]
 return actual,proof
def lower(M,O,f,max_len,callees=None):
 """One actual const byte-span and its exact unsigned LP64 length, scalar
 return; arbitrary actual finite CFG, exact SSA dominance & phi copies.
 No host, writable data, arbitrary C pointers, or unchecked signed UB."""
 ref,v,bind,end,prim,cast,iff,loop=M.ref,M.v,M.bind,M.end,M.prim,M.cast,M.iff,M.loop
 typ=M.S.typ;lit=M.lit
 need(type(max_len)is int and 0<=max_len<=16384,'explicit bounded declared readonly length')
 need(len(f.params)==2 and f.params[0][1]==M.RO and f.params[1][1]==U64 and f.returns in (U32,U64,I32),'actual one readonly span + length, scalar return')
 span,length=[k for k,t in f.params]
 need(not f.arrays and not f.access and all(t in SUPPORTED|{M.RO}for t in f.declared.values()),'pure scalar/readonly actual locals only')
 a=M.analyze(f);B=f.blocks;callees=callees or {}
 need(len(a['defs'])<=128 and len(B)<=128 and all(x[0]not in ('store','clobber')for rr in B.values()for x in rr),'bounded closed readonly function, no state effects')
 need(all(x[1]in callees for rr in B.values()for x in rr if x[0]=='call'),'exact closed known direct call only')
 origins=O.origin_proof(f,a,(span,))
 port=f.port(span);lens=prim('len',ref(port))
 need(len({f.slot(n)for n in a['defs']})==len(a['defs']),'actual stable local collision')
 def scalar(n,t):
  need(t in SUPPORTED,'exact scalar width')
  if re.fullmatch(r'-?[0-9]+',n):return lit(t,int(n))
  need(f.typeof(n)==t,'actual scalar operand type differs')
  if n.endswith('(D)'):
   need(f.paramof(n)==length and t==U64,'exact declared derived length')
   return cast(lens,typ(U64),'checked')
  return ref(f.slot(n))
 def offset(n):
  need(f.typeof(n)==M.RO,'typed actual readonly pointer')
  if n.endswith('(D)'):need(f.paramof(n)==span,'exact span formal');return v(0)
  need(origins.get(n)==span,'exact actual SSA pointer origin');return ref(f.slot(n))
 def val(n,t):return offset(n)if t==M.RO else scalar(n,t)
 # Existing bounds trap in typed graph; no C undefined access mapping.
 def bad():return bind('bounds_reject',prim('get',ref(port),lens))
 body=[bind('state_pc',v(2)),bind('state_predecessor',v(0)),bind('state_selection',v(0)),bind('bounds_reject',lit(U8,0)),iff(prim('gt',lens,v(max_len)),[bad()])]
 for n in sorted(a['defs']):
  t=f.typeof(n);init=v(0)if t==M.RO else lit(t,0);body.append(bind(f.slot(n),init))
  if a['orig'][n][0]=='phi':body.append(bind('phi_'+f.slot(n),init))
 loads=[];adds=[];calls=[]
 def assignment(op,d,x,y):
  t=f.typeof(d)
  if t==M.RO:
   if op=='pointer_plus_expr':
    q=prim('add',offset(x),cast(scalar(y,U64),M.I64,'checked'));adds.append(d)
    return [bind(f.slot(d),q),iff(prim('gt',ref(f.slot(d)),lens),[bad()])]
   need(op in ('ssa_name','parm_decl','var_decl','nop_expr')and y=='NULL','readonly pointer copy only')
   return [bind(f.slot(d),offset(x))]
  if op=='mem_ref':
   need(t==U8 and y=='NULL' and re.fullmatch(r'\*'+M.NAME+r'(?:\(D\))?',x),'actual unsigned-byte read only')
   loads.append(d);q=prim('get',ref(port),offset(x[1:]))
  elif op=='nop_expr':
   need(y=='NULL'and f.typeof(x)in SUPPORTED,'actual integer cast')
   xt=f.typeof(x);q=cast(scalar(x,xt),typ(t),'wrap'if not t[1]else'checked')
  elif op in ('ssa_name','integer_cst','var_decl','parm_decl'):
   need(y=='NULL','scalar copy arity');q=scalar(x,t)
  elif op in M.AR|M.BIT:
   need(y!='NULL'and t in (U32,U64,I32),'typed ordinary arithmetic')
   args=[scalar(x,t),scalar(y,t)]
   if op in M.AR:q={'op':'int_binary','operator':M.AR[op],'overflow':'checked'if t[1]else'wrap','args':args}
   else:need(not t[1],'signed bitwise not in initial scope');q={'op':'bit_binary','operator':M.BIT[op],'args':args}
  elif op in M.SH:
   need(t in (U32,U64),'unsigned shifts only');yt=U32 if re.fullmatch(r'-?[0-9]+',y)else f.typeof(y)
   need(yt in (U32,U64),'unsigned count');count=scalar(y,yt)
   if yt==U64:count=cast(count,typ(U32),'checked')
   q={'op':'shift','operator':M.SH[op],'count_policy':'checked','args':[scalar(x,t),count]}
  else:raise ValueError('unsupported actual readonly scalar assignment '+op)
  return [bind(f.slot(d),q)]
 def condition(op,x,y):
  t=f.scalar_type(x)or f.scalar_type(y);need(t in (U32,U64,I32),'ordinary integer condition, no pointer or narrow promotion')
  return M.S.cmp(M.CMP[op],scalar(x,t),scalar(y,t))
 def transfer(k,b):return [bind('state_predecessor',v(k)),bind('state_pc',v(b))]
 blocks=[]
 for k,rows in B.items():
  b=[];phis=[x for x in rows if x[0]=='phi']
  if phis:
   for prior in sorted(a['pred'][k]):b.append(iff(prim('eq',ref('state_predecessor'),v(prior)),[bind('phi_'+f.slot(x[1]),val(dict(x[2])[prior],f.typeof(x[1])))for x in phis]))
   b.extend(bind(f.slot(x[1]),ref('phi_'+f.slot(x[1])))for x in phis)
  for x in rows:
   op=x[0]
   if op=='phi':continue
   if op=='assign':b.extend(assignment(*x[1:]))
   elif op=='branch':b.append(iff(condition(*x[1:4]),transfer(k,x[4]),transfer(k,x[5])))
   elif op=='goto':b.extend(transfer(k,x[1]))
   elif op=='return':b.append(end(scalar(x[1],f.returns)))
   elif op=='call':
    name,d,args=x[1:];target=callees[name]
    need(d!='NULL'and len(args)==2 and f.typeof(d)==target.returns and len(target.params)==2 and target.params[0][1]==M.RO and target.params[1][1]==U64,'exact actual closed readonly call signature')
    # Callee gets immutable half-open subspan. All actual pointer/length
    # expressions are pure SSA values; checked cast/add/slice validate
    # bounds, pointer address is never a graph value.
    lo=offset(args[0]);size=cast(scalar(args[1],U64),M.I64,'checked')
    sliced=prim('slice',ref(port),lo,prim('add',lo,size))
    need(target.pkg==f.pkg,'same actual selected translation-unit package for initial closed calls')
    call={'op':'call','target':target.defid,'args':[{'port':target.port(target.params[0][0]),'value':sliced}]}
    b.append(bind(f.slot(d),call));calls.append({'callee':target.pkg+'@1::'+target.defid,'actual_compiler_target':name,'callee_span_abi_name':target.port(target.params[0][0]),'ssa_result':d,'actual_args':args})
   else:raise ValueError('unsupported actual CFG operation '+op)
  blocks.append(iff(prim('eq',ref('state_selection'),v(k)),b))
 need(loads or calls,'actual readonly byte load or closed call required')
 body.append(loop([bind('state_selection',ref('state_pc'))]+blocks));body.append(end(lit(f.returns,0)))
 return {'params':{port:{'list':typ(U8)}},'returns':typ(f.returns),'body':body}, {'def_id':f.pkg+'@1::'+f.defid,'original_linkage':f.link,'derived_length':f.port(length),'input_abi_name':port,'length_bound':max_len,'cfg_blocks':len(B),'cfg_edges':sum(map(len,a['succ'].values())),'ssa_definitions':len(a['defs']),'loads':loads,'calls':calls,'pointer_additions':adds,'origin':origins,'parallel_phi':True,'all_uses_dominated':True,'actual_raw_type_proof':f.raw_proof}

# Inner source-only functions; use the separate verified fixed_codec entry.
