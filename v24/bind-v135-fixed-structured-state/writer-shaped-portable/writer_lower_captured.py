"""Source-only narrow Writer-shaped GCC/Clang dump lowering.

This is a pure transformation, not compiler-origin authentication. Inputs
and Raw reader are supplied by the caller and may be synthetic or untrusted.
A successful result proves only the admitted structure/data relationships in
those inputs. It is not evidence of a real compiler invocation, a checked
Bind program, an accepted authority, or runtime success. A separately
reviewed capture supervisor must establish genuine compiler/source identity
and verify actual Bind check/translate/check-ir and runtime independently.
No source/metadata/expected-output files are opened by this module.
"""
import json,hashlib,re,collections

NAMES=('write_bytes','write_le','query_header')
U8=(8,False);U16=(16,False);U32=(32,False);U64=(64,False);I32=(32,True)
W='writer';S='readspan';P8='writer_byte_base_or_offset'
CT={'int':I32,'long unsigned int':U64,'unsigned int':U32,'unsigned short':U16,'short unsigned int':U16,'uint32_t':U32,'uint16_t':U16,'uint64_t':U64,'uint8_t':U8,'unsigned char':U8,'size_t':U64,'struct Writer *':W,'const void *':S,'uint8_t *':P8,'unsigned char *':P8}
CL={'int':I32,'unsigned long':U64,'unsigned int':U32,'unsigned short':U16,'unsigned char':U8,'struct Writer *':W,'const void *':S,'unsigned char *':P8}
ID=r'[A-Za-z_][A-Za-z0-9_.]*'
TOKEN=rf'(?:-?[0-9]+|0B|{ID}(?:\(D\))?)'
CMP={'eq_expr':'eq','ne_expr':'ne','lt_expr':'lt','le_expr':'le','gt_expr':'gt','ge_expr':'ge'}
AR={'plus_expr':'add','minus_expr':'sub','mult_expr':'mul'}
def need(x,msg):
 if not x:raise ValueError(msg)
def h(b):return hashlib.sha256(b).hexdigest()
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def canon_id(x):return h(x.encode())[:32]
def typ(t):
 need(type(t)is tuple and len(t)==2 and t[0]in(8,16,32,64)and type(t[1])is bool,'actual fixed scalar type')
 return {'kind':'int','bits':t[0],'signed':t[1]}
def lit(t,x):
 b,s=t;need(type(x)is int and ((-(1<<(b-1))<=x<(1<<(b-1)))if s else (0<=x<1<<b)),'actual scalar literal range')
 return {'op':'const_int','type':typ(t),'bits_hex':format(x%(1<<b),f'0{b//4}x')}
def v(x):return {'op':'const','value':x}
def ref(x):return {'op':'ref','id':x}
def bind(x,y):return {'op':'bind','target':x,'value':y}
def end(x):return {'op':'end','value':x}
def prim(n,*a):return {'op':'prim','name':n,'args':list(a)}
def rec(**a):return {'op':'record','fields':a}
def lst(*a):return {'op':'list','items':list(a)}
def get(x,k):return prim('get',x,v(k))
def put(x,k,y):return prim('put',x,v(k),y)
def cast(x,t,mode='checked'):return {'op':'cast_int','to':typ(t)if type(t)is tuple else t,'mode':mode,'value':x}
def icmp(n,a,b):return {'op':'int_compare','operator':n,'args':[a,b]}
def ar(n,t,a,b):return {'op':'int_binary','operator':n,'overflow':'checked'if t[1]else'wrap','args':[a,b]}
def iff(c,yes,no=None):
 z={'op':'activate','mode':'once','cond':c,'body':yes}
 if no is not None:z['else']=no
 return z
def loop(c,body):return {'op':'activate','mode':'keep','cond':c,'body':body}
def bad():return bind('domain_failure',prim('get',lst(lit(I32,0)),v(1)))
def invalid(c):return iff(c,[bad()])
def plain_type(t):
 return {'record':{'buffer':{'list':typ(U8)},'cursor':typ(U64),'capacity':typ(U64)}}if t==W else {'record':{'present':'bool','data':{'list':typ(U8)}}}if t==S else 'i64'if t==P8 else typ(t)
def resulttype():return {'record':{'status':typ(I32),'state':plain_type(W)}}
def sections(s):
 z=re.split(r'(?m)^;; Function ([A-Za-z_][A-Za-z0-9_]*) \([^\n]+\)\s*$',s);d={}
 for n,part in zip(z[1::2],z[2::2]):need(n not in d,'duplicate actual function section');d[n]=part
 return d
def rt(r,node):
 k=r.kind(node)
 if k=='integer_type':
  s=r.scalar(node);t=(s['bits'],s['signed']);need(t in (I32,U8,U16,U32,U64),'unadmitted raw scalar');return t
 if k=='pointer_type':
  p=r.field(node,'ptd');q=r.kind(p);need(r.integer(r.field(node,'size'))==64,'actual LP64 pointer size')
  if q=='record_type':need(r.named(p)=='Writer','actual Writer pointee');return W
  if q=='void_type':
   need(re.search(r'\bqual:\s+c\b',r.nodes[p][1]),'actual const void formal only');return S
  need(q=='integer_type'and rt(r,p)==U8,'own byte pointer only');return P8
 raise ValueError('unknown raw type '+k)
def raw_facts(r,name,c):
 f=[i for i,(k,b)in r.nodes.items()if k=='function_decl'and r.named(i)==name]
 need(len(f)==1 and re.search(r'\blink:\s+static\b',r.nodes[f[0]][1]),'unique actual static owner '+name)
 fid=f[0];typeid=r.field(fid,'type');need(rt(r,r.field(typeid,'retn'))==I32,'actual GCC return')
 own={}
 for i,(k,b)in r.nodes.items():
  if k=='parm_decl'and re.search(r'\bscpe:\s*@'+fid+r'\b',b):
   n=r.named(i);need(n not in own,'duplicate raw formal');own[n]=rt(r,r.field(i,'type'))
 cp=[(x['declaration']['name'],CL[x['type']['canonical']])for x in c['signature']['parameters']]
 need(own==dict(cp)and c['signature']['result']['canonical']=='int'and c['signature']['linkage']==2 and c['signature']['defined']is True,'actual raw/Clang exact formal types')
 fields={};calls=[];strings=[];arrays={}
 for i,(k,b)in r.nodes.items():
  if k=='field_decl':
   owner=r.field(i,'scpe');need(r.kind(owner)=='record_type'and r.named(owner)=='Writer','unadmitted actual record owner')
   key=r.named(i);need(key not in fields,'duplicate raw field');fields[key]={'node':i,'owner':owner,'owner_bits':r.integer(r.field(owner,'size')),'bits':r.integer(r.field(i,'size')),'bpos':r.integer(r.field(i,'bpos')),'type':rt(r,r.field(i,'type'))}
  elif k=='call_expr':
   addr=r.field(i,'fn');need(r.kind(addr)=='addr_expr','actual direct raw call only')
   d=r.field(addr,'op 0');need(r.kind(d)=='function_decl','raw call owner');n=r.named(d)
   need(n in NAMES or n=='memcpy','unknown actual direct callee')
   if n=='memcpy':need(re.search(r'\bsrcp:\s+string\.h:43\b',r.nodes[d][1])and re.search(r'\bbody:\s+undefined\b',r.nodes[d][1])and re.search(r'\blink:\s+extern\b',r.nodes[d][1]),'actual raw system memcpy declaration')
   calls.append(n)
  elif k=='string_cst':
   m=re.search(r'\bstrg:\s+([A-Za-z0-9]+)\s+lngt:\s+(\d+)\b',b);need(m and len(m[1].encode())+1==int(m[2]),'raw ASCII literal extent');strings.append(m[1])
  elif k=='var_decl':
   ty=r.field(i,'type')
   if r.kind(ty)=='array_type':
    a=r.type(ty);need(a['array']==typ(U8) and 1<=a['count']<=8,'admitted actual local byte array');arrays[r.named(i)]=a['count']
 need(collections.Counter(calls)==collections.Counter(x['callee']for x in c['calls']),'raw/Clang call inventory mismatch')
 return cp,fields,strings,arrays
def parse(name,s,cp,arrays):
 lines=[l.strip()for l in s.splitlines()if l.strip()and l.strip()!='// predicted unlikely by early return (on trees) predictor.']
 m=re.fullmatch(r'int '+re.escape(name)+r' \((.*)\)',lines.pop(0));need(m,'actual function SSA signature')
 formal=[]
 for p in m[1].split(', '):
  t,n=p.rsplit(' ',1);# pointer spellings have '* w' in actual GCC
  need(t in CT,'unadmitted SSA formal '+p);formal.append((n,CT[t]))
 need(formal==cp and len(set(n for n,t in formal))==len(formal),'raw/Clang/SSA formal mismatch')
 need(lines.pop(0)=='{','SSA function body');decl=dict(formal);ar0={};blocks={};bb=None
 while lines:
  l=lines.pop(0)
  if l=='}':need(not lines,'SSA trailing text');break
  q=re.fullmatch(r'<bb (\d+)> :',l)
  if q:
   bb=int(q[1]);need(bb not in blocks,'duplicate block');blocks[bb]=[];continue
  if bb is None:
   q=re.fullmatch(r'uint8_t ('+ID+r')\[(\d+)\];',l)
   if q:need(q[1]not in ar0,'duplicate stack array');ar0[q[1]]=int(q[2]);continue
   need(l.endswith(';'),'actual declaration');t,n=l[:-1].rsplit(' ',1);need(t in CT and n not in decl and re.fullmatch(ID,n),'unknown scalar/pointer declaration '+l);decl[n]=CT[t];continue
  R=blocks[bb];need(not R or R[-1][0]not in ('branch','goto','return'),'statement after actual terminator')
  if re.fullmatch(r'gimple_label <<L\d+>>',l):continue
  if l.startswith('# gimple_phi <'):
   q=re.fullmatch(r'# gimple_phi <(.+)>',l);p=q[1].split(', ');incoming=[]
   for x in p[1:]:
    w=re.fullmatch(r'('+TOKEN+r')\((\d+)\)',x);need(w,'bad actual phi input');incoming.append((int(w[2]),w[1]))
   need(all(x[0]=='phi'for x in R),'late phi');R.append(('phi',p[0],incoming));continue
  if l.startswith('gimple_assign <'):
   q=re.fullmatch(r'gimple_assign <([^,]+), ([^,]+), ([^,]+), ([^,]+), NULL>',l);need(q,'unsupported actual assignment '+l)
   op,d,x,y=q.groups()
   if op=='constructor':
    need(x=='{CLOBBER(eos)}'and y=='NULL'and d in ar0,'unadmitted clobber');R.append(('clobber',d))
   elif op=='component_ref':
    z=re.fullmatch(r'('+TOKEN+r')->('+ID+r')',x);need(z and y=='NULL','actual member read only');R.append(('field_read',d,z[1],z[2]))
   elif '->'in d:
    z=re.fullmatch(r'('+TOKEN+r')->('+ID+r')',d);need(z and op=='ssa_name'and y=='NULL','actual field store only');R.append(('field_write',z[1],z[2],x))
   elif '['in d:
    z=re.fullmatch(r'('+ID+r')\[('+TOKEN+r')\]',d);need(z and z[1]in ar0 and op=='ssa_name'and y=='NULL','actual array store only');R.append(('array_write',z[1],z[2],x))
   else:
    need(op in set(AR)|{'integer_cst','nop_expr','ssa_name','rshift_expr','pointer_plus_expr'},'unsupported actual scalar assignment '+op);R.append(('assign',op,d,x,y))
   continue
  if l.startswith('gimple_call <'):
   q=re.fullmatch(r'gimple_call <('+ID+r'), ('+ID+r'), (.*)>',l);need(q,'actual direct call only');args=q[3].split(', ');need(all(re.fullmatch(TOKEN,a)or re.fullmatch(r'&'+ID,a)or re.fullmatch(r'"[A-Za-z0-9]+"',a)for a in args),'unadmitted call argument');R.append(('call',q[1],q[2],args));continue
  if l.startswith('gimple_cond <'):
   q=re.fullmatch(r'gimple_cond <([^,]+), ('+TOKEN+r'), ('+TOKEN+r'), NULL, NULL>',l);need(q and q[1]in CMP and len(lines)>=3,'actual typed cond')
   a=lines.pop(0);e=lines.pop(0);b=lines.pop(0);m=re.fullmatch(r'goto <bb (\d+)>; \[INV\]',a);n=re.fullmatch(r'goto <bb (\d+)>; \[INV\]',b);need(m and n and e=='else','actual branch polarity')
   R.append(('branch',q[1],q[2],q[3],int(m[1]),int(n[1])));continue
  q=re.fullmatch(r'goto <bb (\d+)>; \[INV\]',l)
  if q:R.append(('goto',int(q[1])));continue
  q=re.fullmatch(r'gimple_return <('+TOKEN+r')>',l)
  if q:R.append(('return',q[1]));continue
  raise ValueError('unadmitted actual statement '+l)
 need(ar0==arrays and blocks and list(blocks)[0]==2 and len(blocks)<=32,'actual stack/CFG admission')
 ids=list(blocks)
 for i,b in enumerate(ids):
  if not blocks[b]or blocks[b][-1][0]not in ('branch','goto','return'):
   need(i+1<len(ids),'actual reachable fallthrough');blocks[b].append(('goto',ids[i+1]))
 return {'name':name,'formal':formal,'decl':decl,'arrays':ar0,'B':blocks}
def param(f,x):
 q=re.fullmatch(r'(.+)_[0-9]+\(D\)',x);need(q and q[1]in dict(f['formal']),'actual default SSA formal '+x);return q[1]
def typeval(f,x):
 if re.fullmatch(r'-?[0-9]+',x)or x=='0B':return None
 if x.endswith('(D)'):return f['decl'][param(f,x)]
 if x in f['decl']:return f['decl'][x]
 q=re.fullmatch(r'(.+)_[0-9]+',x);need(q and q[1]in f['decl'],'actual undeclared SSA '+x);return f['decl'][q[1]]
def dst(z):
 return z[1]if z[0]in ('phi','field_read')else z[2]if z[0]in ('assign','call')and z[2]!='NULL'else None
def uses(z):
 op=z[0]
 if op=='assign':return [x for x in z[3:5]if x!='NULL']
 if op=='field_read':return [z[2]]
 if op=='field_write':return [z[1],z[3]]
 if op=='array_write':return [z[2],z[3]]
 if op=='call':return [x for x in z[3]if not x.startswith(('&','"'))]
 if op=='branch':return list(z[2:4])
 if op=='return':return [z[1]]
 return []
def analyze(f):
 B=f['B'];D={};orig={};succ={};pred={b:set()for b in B}
 for b,R in B.items():
  for i,z in enumerate(R):
   d=dst(z)
   if d:need(d not in D and not d.endswith('(D)')and typeval(f,d) not in (None,W,S),'unique admitted SSA definition');D[d]=(b,i);orig[d]=z
  z=R[-1];ss={z[4],z[5]}if z[0]=='branch'else{z[1]}if z[0]=='goto'else set();need(ss<=set(B),'outside CFG');succ[b]=ss
  for t in ss:pred[t].add(b)
 seen={2};q=[2]
 while q:
  r=succ[q.pop()]-seen;seen|=r;q+=list(r)
 need(seen==set(B)and not pred[2],'all actual blocks reachable')
 dom={b:({2}if b==2 else set(B))for b in B}
 while True:
  x={b:({2}if b==2 else {b}|set.intersection(*(dom[p]for p in pred[b])))for b in B}
  if x==dom:break
  dom=x
 def use(x,b,i):
  t=typeval(f,x)
  if t is None or x.endswith('(D)'):return
  need(x in D,'undefined SSA use '+x);d,j=D[x];need(d in dom[b]and (d!=b or j<i),'nondominating SSA '+x)
 for b,R in B.items():
  for i,z in enumerate(R):
   if z[0]=='phi':
    ed=z[2];need(len(ed)==len(dict(ed))and set(dict(ed))==pred[b],'parallel phi predecessor coverage')
    for p,n in ed:use(n,p,len(B[p]));need(typeval(f,n)==typeval(f,z[1]),'phi type')
   else:
    for x in uses(z):use(x,b,i)
 return {'D':D,'orig':orig,'pred':pred,'succ':succ,'dom':dom}
def walk_tree(x):
 yield x
 for a in x['children']:yield from walk_tree(a)
def cross_check_args(f,a,c):
 decl={z['declaration']['name']:z['declaration']['usr']for z in c['signature']['parameters']}
 local={z['declaration']['name']:z['declaration']['usr']for z in c['locals']}
 def refs(x):return {y['referenced']['usr']for y in walk_tree(x)if y.get('referenced',{}).get('usr')}
 calls=[z for B in f['B'].values()for z in B if z[0]=='call']
 need(len(calls)==len(c['calls']),'actual calls identity count')
 for z,cc in zip(calls,c['calls']):
  callee,d,args=z[1:];trees=cc['arguments'];need(len(args)==len(trees) and callee==cc['callee'],'actual call argument correspondence')
  sig=cc['declaration']
  if callee=='memcpy':
   # Actual system header adds top-level restrict to the two pointer
   # formals; Clang expression types omit it. Admit ONLY this exact
   # declaration/call pair and verify complete pointer ABI/pointee const
   # metadata equality. The explicit disjoint value-domain proof is still
   # required by the original guarded-copy audit; no generic qualifier erasure.
   need(cc['canonical_decl']['usr']=='c:@F@memcpy' and cc['closed_definition']is False and sig['linkage']==4 and sig['defined']is False and len(trees)==len(sig['parameters'])==3,'actual exact external memcpy signature')
   for i,(actual,formal) in enumerate(zip(trees,sig['parameters'])):
    at,ft=actual['type'],formal['type']
    if i<2:
     want=('void *','const void *')[i];point=('void','const void')[i]
     need(at['canonical']==want and ft['canonical']==want+'restrict' and at['kind']==ft['kind']=='Pointer' and at['bytes']==ft['bytes']==8 and at['alignment']==ft['alignment']==8 and not at['const'] and not at['volatile'] and at['pointee']['canonical']==point and at['pointee']['kind']=='Void' and at['pointee']['const']==bool(i) and not at['pointee']['volatile'],'actual exact memcpy pointer/pointee ABI')
     need(at=={**ft,'canonical':want},'only actual memcpy top-level restrict may differ')
    else:need(at==ft and at['canonical']=='unsigned long' and at['kind']=='ULong' and at['bytes']==8 and at['alignment']==8 and not at['const'] and not at['volatile'],'actual exact memcpy count type')
   need(refs(trees[0])=={decl['w'],'c:@S@Writer@FI@p','c:@S@Writer@FI@n'} and refs(trees[1])=={decl['p']} and refs(trees[2])=={decl['n']},'actual exact memcpy origin refs')
   continue
  need([x['type']['canonical']for x in trees]==[x['type']['canonical']for x in sig['parameters']],'actual exact promoted call formal types')
  need(cc['closed_definition'] is True and refs(trees[0])=={decl['w']},'actual closed call Writer identity')
  for x,t in zip(args[1:],trees[1:]):
   if x.startswith('&'):need(refs(t)=={local[x[1:]]},'actual local array address identity')
   elif x.startswith('"'):
    lit0=[y['use']['name']for y in walk_tree(t)if y['use']['kind']=='StringLiteral'];need(lit0==[x]and not refs(t),'actual Clang literal identity')
   elif re.fullmatch(r'-?[0-9]+',x):need(not refs(t) and sum(y['use']['kind']=='IntegerLiteral'for y in walk_tree(t))==1,'actual literal argument identity')
   else:
    y=x
    if not y.endswith('(D)'):
     z0=a['orig'].get(y);need(z0 and z0[0:2]==('assign','nop_expr'),'actual promotion source only');y=z0[3]
    need(refs(t)=={decl[param(f,y)]},'actual declared scalar arg producer identity')
def audit(f,a,rawfields,strings,meta):
 # Exact shape-specific *admission* from the original compiler; emission below
 # is data-driven by parsed ops, no old answer graph or mathematical fixture.
 B=f['B'];op=[(b,z)for b,R in B.items()for z in R]
 calls=[(b,z)for b,z in op if z[0]=='call'];need([z[1]for b,z in calls]==[q['callee']for q in meta['calls']],'actual raw/SSA/Clang call order')
 need(all(len(z[3])==len(meta['calls'][i]['arguments'])for i,(b,z)in enumerate(calls)),'actual call arity');cross_check_args(f,a,meta)
 for b,z in op:
  if z[0]in ('field_read','field_write'):
   base=z[2]if z[0]=='field_read'else z[1];field=z[3]if z[0]=='field_read'else z[2]
   need(typeval(f,base)==W and base.endswith('(D)')and field in rawfields,'actual exact field origin')
  if z[0]=='assign' and z[1]=='pointer_plus_expr':
   _,_,d,x,y=z;need(typeval(f,d)==typeval(f,x)==P8 and typeval(f,y)==U64,'actual byte offset')
 literals=[json.loads(x)for b,z in calls for x in z[3]if x.startswith('"')];need(collections.Counter(literals)==collections.Counter(strings),'actual literal identity GCC raw versus SSA')
 # Prove each concrete semantic region; no guessed arbitrary CFG acceptance.
 if any(z[1]=='memcpy'for b,z in calls):
  need(f['name']=='write_bytes'and len(calls)==1 and set(B)==set(range(2,10)),'one actual guarded memcpy region')
  # All semantic operations match exact shapes from compiler proof, including
  # true/false branch polarity, not merely unordered predecessor sets.
  read=lambda d,x,k:('field_read',d,x,k)
  w=next(x for x in uses(B[2][0])if x.endswith('(D)'));n=B[2][-1][2];p=B[3][-1][2]
  rem=B[2][2][2];cap=B[2][0][1];cur=B[2][1][1]
  need(B[2]==[read(cap,w,'cap'),read(cur,w,'n'),('assign','minus_expr',rem,cap,cur),('branch','gt_expr',n,rem,5,3)] and B[3]==[('branch','eq_expr',p,'0B',4,6)]and B[4]==[('branch','ne_expr',n,'0',5,6)]and B[6]==[('branch','ne_expr',n,'0',7,8)],'actual bounded branch guards')
  z=B[7];base=z[0][1];offset=z[1][1];ptr=z[2][2]
  need(z==[read(base,w,'p'),read(offset,w,'n'),('assign','pointer_plus_expr',ptr,base,offset),('call','memcpy','NULL',[ptr,p,n]),('goto',8)],'actual disjoint memcpy destination origin')
  z=B[8];prior=z[0][1];new=z[1][2];success=z[3][2];fail=B[5][0][2]
  need(z==[read(prior,w,'n'),('assign','plus_expr',new,n,prior),('field_write',w,'n',new),('assign','integer_cst',success,'1','NULL'),('goto',9)]and B[5]==[('assign','integer_cst',fail,'0','NULL'),('goto',9)],'actual write order and early fail')
  phi=B[9][0][1];need(B[9]==[('phi',phi,[(5,fail),(8,success)]),('return',phi)],'actual complete return merge')
  need(param(f,w)=='w'and param(f,n)=='n' and param(f,p)=='p','actual formal origins')
  return 'guarded-disjoint-copy'
 if f['arrays']:
  need(f['name']=='write_le' and len(f['arrays'])==1 and set(B)==set(range(2,8)) and len(calls)==1,'one actual natural stack-write loop')
  arr,size=next(iter(f['arrays'].items()));need(1<=size<=8,'bounded stack extent')
  start=B[2][0][2];phi=B[4][0][1];advance=B[3][-1][1]if B[3][-1][0]=='goto'else None
  # Real loop backedge, SSA typed casts and increment. Position each actual
  # producer in the loop and require its body has no extra action.
  z=B[3];u=z[0][2];shift=z[1][2];wide=z[2][2];byte=z[3][2];step=z[5][2];arg=z[2][3];n=B[4][-1][3]
  need(B[2]==[('assign','integer_cst',start,'0','NULL'),('goto',4)]and z==[('assign','nop_expr',u,phi,'NULL'),('assign','mult_expr',shift,u,'8'),('assign','rshift_expr',wide,arg,shift),('assign','nop_expr',byte,wide,'NULL'),('array_write',arr,phi,byte),('assign','plus_expr',step,phi,'1'),('goto',4)],'actual stack initialization induction')
  need(B[4]==[('phi',phi,[(2,start),(3,step)]),('branch','lt_expr',phi,n,3,5)]and typeval(f,phi)==U64 and typeval(f,u)==typeval(f,shift)==U32 and typeval(f,wide)==U64 and typeval(f,byte)==U8,'actual typed loop invariant')
  call=B[5][0];w=call[3][0];result=call[2]
  need(B[5]==[('call','write_bytes',result,[w,'&'+arr,n]),('goto',6)]and B[6]==[('clobber',arr),('goto',7)]and B[7]==[('return',result)] and param(f,w)=='w' and param(f,arg)=='x'and param(f,n)=='n','actual stack prefix call/dead lifetime')
  return 'bounded-stack-prefix'
 # Closed acyclic aggregate call chain: exact order and no additional memory
 # effects, return/phi ordinary operations, all calls consume current Writer.
 need(f['name']=='query_header'and len(calls)==4 and not f['arrays'],'actual selected closed call chain')
 pending=set(B);done=set()
 while pending:
  choices={b for b in pending if a['pred'][b]<=done};need(choices,'call-chain cycle');done|=choices;pending-=choices
 for i,(b,z)in enumerate(calls):
  args=z[3];need(typeval(f,args[0])==W and param(f,args[0])=='w','exact single Writer call identity')
  need(B[b][-1][0]=='branch'and B[b][-1][1:4]==('ne_expr',z[2],'0'),'actual success short-circuit')
  need(len(B[b])==2 if i==0 else len(B[b])==3,'unexpected actual instructions in call block')
  if i+1<len(calls):need(B[b][-1][4]==calls[i+1][0],'actual success continuation')
  if i:need(B[b][-1][5]==B[calls[0][0]][-1][5],'same actual fail block')
 need(not any(z[0]in('field_read','field_write','array_write','clobber')for b,z in op),'no additional aggregate effects')
 yes=B[calls[-1][0]][-1][4];no=B[calls[-1][0]][-1][5]
 sure=B[yes];fail=B[no];need(len(sure)==2 and len(fail)==2 and sure[0][0:2]==('assign','integer_cst')and sure[0][3:]==('1','NULL')and fail[0][0:2]==('assign','integer_cst')and fail[0][3:]==('0','NULL')and sure[1][0]=='goto'and sure[1]==fail[1],'actual distinct success/failure literals and common merge')
 join=sure[1][1];r=B[join];need(len(r)==3 and r[0][0]=='phi' and dict(r[0][2])=={yes:sure[0][2],no:fail[0][2]} and r[1][0:2]==('assign','ssa_name')and r[1][3:]==(r[0][1],'NULL')and r[2][0]=='goto'and B[r[2][1]]==[('return',r[1][2])],'actual complete short-circuit return phi')
 need(set(B)=={b for b,z in calls}|{yes,no,join,r[2][1]},'all actual call-chain blocks covered')
 return 'closed-call-chain'
def emit(f,a,allf,strings,classification,meta):
 name=f['name'];B=f['B'];pkg='C.BindProvider.WriterCodec'
 def port(n):return 'p_'+canon_id(meta['signature']['declaration']['usr']+'|port|'+n)
 def slot(n):return 'ssa_'+canon_id(meta['signature']['declaration']['usr']+'|ssa|'+n)
 def formal(n):return ref(port(n))
 def val(x,t):
  if re.fullmatch(r'-?[0-9]+',x):return lit(t,int(x))
  need(typeval(f,x)==t,'scalar/pointer exact operand type')
  if x.endswith('(D)'):
   n=param(f,x)
   if t==S:return prim('select',get(formal(n),'present'),v(0),v(-1))
   need(t not in (P8,W),'unadmitted value use of Writer/pointer');return formal(n)
  return ref(slot(x))
 def ti(x):return cast(x,'i64','checked')
 def ret(x):return rec(status=x,state=ref('writer'))
 params={port(n):plain_type(t)for n,t in f['formal']}
 data=get(ref('writer'),'buffer');cap=get(ref('writer'),'capacity');cur=get(ref('writer'),'cursor')
 inp=next((n for n,t in f['formal']if t==S),None)
 body=[bind('domain_failure',lit(I32,0)),bind('writer',formal('w')),invalid(prim('gt',prim('len',data),v(4096))),invalid(icmp('gt',cur,cap)),invalid(icmp('gt',cap,cast(prim('len',data),U64)))]
 if inp is not None:
  source=formal(inp);sdata=get(source,'data');present=get(source,'present');count=formal('n')
  body += [invalid(prim('gt',prim('len',sdata),v(4096))),invalid(icmp('gt',count,lit(U64,4096))),invalid(prim('and',present,icmp('gt',count,cast(prim('len',sdata),U64)))),invalid(prim('and',prim('not',present),prim('ne',prim('len',sdata),v(0))))]
 arrays=f['arrays']
 for n,k in arrays.items():
  body.extend([invalid(icmp('gt',formal('n'),lit(U64,k))),bind('stack_'+n,lst(*(lit(U8,0)for _ in range(k)))),bind('init_'+n,lst(*(v(False)for _ in range(k))))])
 body += [bind('pc',v(2)),bind('previous',v(0)),bind('selection',v(0)),bind('matched',v(False)),bind('phi_predecessor_ok',v(False)),bind('copy_buffer',data),bind('copy_index',v(0)),bind('stack_check',v(0)),bind('returned',ret(lit(I32,0)))]
 for n in sorted(a['D']):
  t=typeval(f,n);z=v(0)if t==P8 else lit(t,0);body.append(bind(slot(n),z))
  if a['orig'][n][0]=='phi':body.append(bind('phi_'+slot(n),z))
 def go(b,n):return [bind('previous',v(b)),bind('pc',v(n))]
 def cond(op,x,y):
  t=typeval(f,x)or typeval(f,y)
  if t==S:
   need(y=='0B' and op in ('eq_expr','ne_expr')and x.endswith('(D)'),'actual source nullness only');return prim(CMP[op],val(x,t),v(-1))
  need(type(t)is tuple,'typed scalar branch');return icmp(CMP[op],val(x,t),val(y,t))
 def called(n,arguments):
  target=allf[n];dstmeta=target['meta'];ports={k:'p_'+canon_id(dstmeta['signature']['declaration']['usr']+'|port|'+k)for k,_ in target['formal']}
  return {'op':'call','target':target['defid'],'args':[{'port':ports[k],'value':a}for (k,t),a in zip(target['formal'],arguments)]}
 blocks=[]
 for b,R in B.items():
  ops=[bind('matched',v(True))];phis=[z for z in R if z[0]=='phi']
  if phis:
   ops.append(bind('phi_predecessor_ok',v(False)))
   for old in sorted(a['pred'][b]):
    ops.append(iff(prim('eq',ref('previous'),v(old)),[bind('phi_predecessor_ok',v(True))]+[bind('phi_'+slot(z[1]),val(dict(z[2])[old],typeval(f,z[1])))for z in phis]))
   ops.append(invalid(prim('not',ref('phi_predecessor_ok'))));ops.extend(bind(slot(z[1]),ref('phi_'+slot(z[1])))for z in phis)
  for z in R:
   o=z[0]
   if o=='phi':continue
   if o=='field_read':
    _,d,w,k=z;field={'n':'cursor','cap':'capacity','p':None}[k];q=v(0)if field is None else get(ref('writer'),field);ops.append(bind(slot(d),q))
   elif o=='field_write':
    _,w,k,x=z;need(k=='n' and typeval(f,x)==U64,'cursor field store only');ops.append(bind('writer',put(ref('writer'),'cursor',val(x,U64))))
   elif o=='array_write':
    _,arr,i,x=z;need(arr in arrays and typeval(f,i)==U64 and typeval(f,x)==U8,'typed stack byte store')
    k=ti(val(i,U64));ops += [bind('stack_'+arr,prim('put',ref('stack_'+arr),k,val(x,U8))),bind('init_'+arr,prim('put',ref('init_'+arr),k,v(True)))]
   elif o=='clobber':need(z[1] in arrays and classification=='bounded-stack-prefix','proved dead stack clobber only')
   elif o=='assign':
    _,op,d,x,y=z;t=typeval(f,d)
    if op=='pointer_plus_expr':q=prim('add',val(x,P8),ti(val(y,U64)))
    elif op in ('integer_cst','ssa_name'):need(y=='NULL','scalar copy operand');q=val(x,t)
    elif op=='nop_expr':
     need(y=='NULL'and type(typeval(f,x))is tuple and type(t)is tuple,'scalar cast only');xt=typeval(f,x);q=cast(val(x,xt),t,'checked'if not xt[1] and not t[1] and xt[0]<=t[0]else'wrap')
    elif op in AR:q=ar(AR[op],t,val(x,t),val(y,t))
    elif op=='rshift_expr':
     need(t==U64 and typeval(f,y)==U32,'actual logical shift typed count');q={'op':'shift','operator':'lshr','count_policy':'checked','args':[val(x,t),val(y,U32)]}
    else:raise ValueError('unadmitted actual assignment')
    ops.append(bind(slot(d),q))
   elif o=='call':
    _,n,d,args=z
    if n=='memcpy':
     need(classification=='guarded-disjoint-copy' and d=='NULL'and len(args)==3,'only proved actual memcpy effect')
     offset=val(args[0],P8);need(param(f,args[1])==inp,'actual readonly source formal');count=ti(val(args[2],U64));sdata=get(formal(inp),'data')
     # Direct semantic lowering of identified memcpy call, not an alternate
     # algorithm for Writer: copy exact bounded disjoint range, then resume
     # original SSA. Original guard ensures no overflow/read invalid address.
     ops += [bind('copy_buffer',get(ref('writer'),'buffer')),bind('copy_index',v(0)),loop(prim('lt',ref('copy_index'),count),[bind('copy_buffer',prim('put',ref('copy_buffer'),prim('add',offset,ref('copy_index')),prim('get',sdata,ref('copy_index')))),bind('copy_index',prim('add',ref('copy_index'),v(1)))]),bind('writer',put(ref('writer'),'buffer',ref('copy_buffer')))]
    else:
     target=allf[n];need(typeval(f,d)==I32 and n!=name and len(args)==len(target['formal']),'actual closed call')
     values=[]
     for (p,t),x in zip(target['formal'],args):
      if t==W:need(param(f,x)=='w','shared Writer actual formal');q=ref('writer')
      elif t==S:
       if x.startswith('&'):
        arr=x[1:];need(arr in arrays and classification=='bounded-stack-prefix','actual local stack address only')
        count=ti(val(args[2],U64));ops += [bind('stack_check',v(0)),loop(prim('lt',ref('stack_check'),count),[invalid(prim('not',prim('get',ref('init_'+arr),ref('stack_check')))),bind('stack_check',prim('add',ref('stack_check'),v(1)))])]
        q=rec(present=v(True),data=prim('slice',ref('stack_'+arr),v(0),count))
       else:
        literal=json.loads(x);need(literal in strings,'actual raw ASCII literal');q=rec(present=v(True),data=lst(*(lit(U8,k)for k in literal.encode()+b'\0')))
      else:q=val(x,t)
      values.append(q)
     ops.extend([bind('returned',called(n,values)),bind('writer',get(ref('returned'),'state')),bind(slot(d),get(ref('returned'),'status'))])
   elif o=='goto':ops+=go(b,z[1])
   elif o=='branch':ops.append(iff(cond(*z[1:4]),go(b,z[4]),go(b,z[5])))
   elif o=='return':ops.append(end(ret(val(z[1],I32))))
   else:raise ValueError('unadmitted actual statement '+o)
  blocks.append(iff(prim('eq',ref('selection'),v(b)),ops))
 body += [loop(v(True),[bind('selection',ref('pc')),bind('matched',v(False))]+blocks+[invalid(prim('not',ref('matched')))]),end(ret(prim('get',lst(lit(I32,0)),v(1))))]
 return {'params':params,'returns':resulttype(),'body':body},{'defid':f['defid'],'ports':{n:port(n)for n,t in f['formal']},'classes':classification,'cfg_blocks':len(B),'all_original_ssa_uses_dominated':True,'phi_parallel':True,'explicit_bounded_value_domain':True,'emitted_from_actual_cfg':True}

def lower_captured(raw_bytes,ssa_bytes,metadata_bytes,Raw):
 """Return detached wire objects and explicitly unverified shape evidence.

 Raw is a reader factory supplied by trusted Python orchestration; this
 entry does not authenticate the factory or any byte's compiler origin.
 No file paths, expected values, or origin-approval flags are accepted.
 Future genuine capture proof belongs to a separate supervisor receipt.
 """
 for data,limit in ((raw_bytes,2*1024*1024),(ssa_bytes,1024*1024),(metadata_bytes,1024*1024)):
  need(type(data)is bytes and 0<len(data)<=limit,'bounded supplied capture bytes')
 need(callable(Raw),'supplied Raw reader factory')
 def unique(rows):
  d={}
  for k,x in rows:need(k not in d,'duplicate supplied metadata key');d[k]=x
  return d
 def invalid_constant(x):raise ValueError('invalid supplied metadata constant '+x)
 raw=sections(raw_bytes.decode('utf-8',errors='strict'))
 ssa=sections(ssa_bytes.decode('utf-8',errors='strict'))
 meta=json.loads(metadata_bytes.decode('utf-8',errors='strict'),object_pairs_hook=unique,parse_constant=invalid_constant)
 need(type(meta)is dict and set(meta['functions'])==set(NAMES)and len(meta['record']['fields'])==3 and meta['record']['size']==24 and meta['record']['alignment']==8,'exact supplied metadata inventory')
 mf={x['field']['name']:x for x in meta['record']['fields']};allf={}
 need(len(mf)==3,'unique supplied Writer field identity')
 for n in NAMES:
  need(n in raw and n in ssa,'required supplied function section')
  rr=Raw(raw[n]);c=meta['functions'][n];cp,fields,strings,arrays=raw_facts(rr,n,c)
  for k,v0 in fields.items():
   m=mf[k];need(v0['owner_bits']==8*meta['record']['size'] and v0['bits']==8*m['type']['bytes'] and v0['bpos']==m['bit_offset'] and v0['type']==CL[m['type']['canonical']] and not m['type']['volatile'] and not m['type']['const'],'actual GCC/Clang record field layout')
   if k=='p':need(m['type']['pointee']['canonical']=='unsigned char' and not m['type']['pointee']['const']and not m['type']['pointee']['volatile'],'actual writable byte region')
  if n=='write_bytes':need(set(fields)==set(mf),'all actual Writer field identities')
  f=parse(n,ssa[n],cp,arrays);f['meta']=c;f['defid']='def_'+canon_id(c['signature']['declaration']['usr']+'|BindProvider.WriterCodec')
  a=analyze(f);kind=audit(f,a,fields,strings,c);allf[n]=f;f['a']=a;f['kind']=kind;f['strings']=strings
 need(len({f['defid']for f in allf.values()})==3,'stable definition collision')
 defs={};proof={}
 for n,f in allf.items():
  d,p=emit(f,f['a'],allf,f['strings'],f['kind'],f['meta']);defs[f['defid']]=d
  # The preserved helper's historical "actual" terminology describes its
  # shape checks, not authentication here. Return no such origin claim.
  need(p.pop('all_original_ssa_uses_dominated') is True and p.pop('emitted_from_actual_cfg') is True,'internal shape report')
  p['all_supplied_ssa_uses_dominated']=True;p['emitted_from_supplied_cfg']=True;proof[n]=p
 pkg='C.BindProvider.WriterCodec';wires={}
 for n,f in allf.items():
  wires[n]={'schema':'bind-standard-bundle-v0.1','entry':{'package':pkg,'version':'1','def':f['defid']},'packages':[{'id':pkg,'version':'1','exports':sorted(defs),'defs':defs}],'types':{},'role_scope':[]}
 return wires,{'scope':'unchecked detached source draft; supplied shape only','origin_status':'UNVERIFIED_ORIGIN','compiler_origin_verified':False,'raw_reader_authenticated':False,'original_check_executed':False,'runtime_executed':False,'authority_created':False,'supplied_inputs_sha256':{'raw':h(raw_bytes),'ssa':h(ssa_bytes),'metadata':h(metadata_bytes)},'functions':proof}
