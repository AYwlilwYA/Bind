"""Narrow natural-loop typed value projection from official GCC SSA and libclang.
No original graph or emitter map; no execution, native, general goto or C parser.
"""
import re,json,hashlib,collections
from metadata import need
U8={'kind':'int','bits':8,'signed':False}; LIST={'list':U8}; I64='i64'
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def dig(x):return hashlib.sha256(can(x)).hexdigest()
def ref(x):return {'op':'ref','id':x}
def const(x):return {'op':'const','value':x}
def prim(n,*xs):return {'op':'prim','name':n,'args':list(xs)}
def bind(n,x):return {'op':'bind','target':n,'value':x}
def section(raw,sym):
 parts=re.split(r'(?m)^;; Function ([A-Za-z_][A-Za-z0-9_]*) \([^\n]+\)\s*$',raw);q=[v for k,v in zip(parts[1::2],parts[2::2])if k==sym];need(len(q)==1,'unique compiler section');return q[0]
NAME=r'[A-Za-z_][A-Za-z0-9_]*'
OPER=r'[A-Za-z_][A-Za-z0-9_.]*(?:\(D\))?'
def parse(s,signature,locals_):
 lines=[x.strip()for x in s.splitlines()if x.strip()]
 need(lines[0]==signature and lines[1]=='{'and lines[-1]=='}','actual typed GCC signature/body')
 B={};decl=dict(locals_);art={};bb=None;seen=set()
 for x in lines[2:-1]:
  m=re.fullmatch(r'<bb (\d+)> :',x)
  if m:
   bb=int(m[1]);need(bb not in B,'unique compiler block');B[bb]=[];continue
  if bb is None:
   m=re.fullmatch(r'(struct '+NAME+r') (D\.\d+) = \{(.+)\};',x)
   if m:
    t,n,init=m.groups();need(n not in decl and n not in art,'unique actual artificial constructor');art[n]=(t,init);continue
   m=re.fullmatch(r'(.+) ('+OPER+r');',x);need(m,'actual typed GCC local '+x);t,n=m.groups();need(n not in seen,'unique GCC declaration');seen.add(n)
   if n in decl:need(decl[n]==t,'actual AST/GCC local type agreement')
   else:
    need(t in ('long unsigned int','int','_Bool')and re.fullmatch(r'(?:_\d+|'+NAME+r'\.\d+_\d+)',n),'compiler conversion temp only '+x);decl[n]=t
   continue
  if x=='// predicted unlikely by goto predictor.':continue
  if re.fullmatch(r'gimple_label <(?:'+NAME+r'|<L\d+>)>',x):continue
  B[bb].append(x)
 need(set(locals_)<=seen and list(B)==sorted(B)and min(B)==2 and len(B)<=128,'exact local declarations and bounded actual CFG')
 return B,decl,art
def cfg(B):
 succ={};pred={k:set()for k in B};keys=list(B);term={};ops={}
 for i,(b,rr)in enumerate(B.items()):
  if rr and rr[-1]=='gimple_return <<retval>>':term[b]=('return',);q=rr[:-1];ss=set()
  elif rr and rr[-1]=='gimple_call <bw_trap, NULL, "E_BOUNDS">':term[b]=('trap',);q=rr[:-1];ss=set()
  elif len(rr)>=4 and rr[-4].startswith('gimple_cond <')and rr[-2]=='else':
   x,y=[re.fullmatch(r'goto <bb (\d+)>; \[INV\]',z)for z in (rr[-3],rr[-1])];need(x and y and x[1]!=y[1],'actual distinct conditional targets');ss={int(x[1]),int(y[1])};term[b]=('branch',rr[-4],int(x[1]),int(y[1]));q=rr[:-4]
  elif rr and re.fullmatch(r'goto <bb (\d+)>; \[INV\]',rr[-1]):
   n=int(re.fullmatch(r'goto <bb (\d+)>; \[INV\]',rr[-1])[1]);ss={n};term[b]=('goto',n);q=rr[:-1]
  else:
   need(i+1<len(keys),'actual unterminated last block');n=keys[i+1];ss={n};term[b]=('goto',n);q=rr
  need(ss<=set(B)and not any(z.startswith(('gimple_cond','goto ','gimple_return'))or z.startswith('gimple_call <bw_trap,') for z in q),'actual CFG terminators only')
  succ[b]=ss;ops[b]=q
  for z in ss:pred[z].add(b)
 need(not pred[2],'no entry backedge');seen={2};todo=[2]
 while todo:
  b=todo.pop();p=succ[b]-seen;seen|=p;todo.extend(p)
 need(seen==set(B),'all actual CFG blocks reachable')
 dom={b:({2}if b==2 else set(B))for b in B}
 while True:
  z={b:({b}|set.intersection(*(dom[q]for q in pred[b]))if b!=2 else{2})for b in B}
  if z==dom:break
  dom=z
 back=[(b,k)for b,ss in succ.items()for k in ss if k in dom[b]]
 need(len(back)==1,'exact single natural backedge')
 latch,head=back[0];loop={head,latch};todo=[latch]
 while todo:
  b=todo.pop();new=pred[b]-loop;loop|=new;todo.extend(new)
 ent=[(b,k)for b,ss in succ.items()if b not in loop for k in ss if k in loop]
 need(len(ent)==1 and ent[0][1]==head and pred[head]=={ent[0][0],latch},'single preheader/header/latch')
 # Prove no other cycle by topological traversal with backedge removed.
 indeg={k:len(pred[k])-(k==head)for k in B};q=[k for k in B if indeg[k]==0];visited=[]
 while q:
  b=q.pop();visited.append(b)
  for k in succ[b]:
   if (b,k)==(latch,head):continue
   indeg[k]-=1
   if indeg[k]==0:q.append(k)
 need(len(visited)==len(B),'no other CFG cycle')
 return ops,term,pred,succ,dom,head,latch,ent[0][0],loop
def lower(meta,raw,ssa,namespace,package):
 f=meta['actual_selected_signature'];sym=f['declaration']['name'];ps=[x['type']for x in f['parameters']];rt=f['result']
 need(f['linkage']==2 and f['definition']and len(ps)==3 and sorted(t['kind']for t in ps)==['Long','Record','UChar'],'closed static three value formals')
 need(not meta['actual_diagnostics']and len(meta['actual_members'])==4 and len(meta['actual_arrays'])==2,'actual narrow member/array usage')
 kinds=meta['actual_AST_kinds'];allowed={'DeclRefExpr','UnexposedExpr','BinaryOperator','UnaryOperator','TypeRef','GotoStmt','LabelRef','LabelStmt','DeclStmt','VarDecl','CStyleCastExpr','MemberRefExpr','ParmDecl','CallExpr','IfStmt','IntegerLiteral','StringLiteral','ArraySubscriptExpr','MemberRef','FunctionDecl','CompoundStmt','CompoundLiteralExpr','InitListExpr','ReturnStmt'}
 need(set(kinds)<=allowed and kinds.count('ReturnStmt')==kinds.count('CompoundLiteralExpr')==kinds.count('InitListExpr')==1,'narrow actual AST')
 need(collections.Counter((z['kind'],z['operator'])for z in meta['actual_AST_operators'])=={('BinaryOperator','='):28,('BinaryOperator','||'):2,('BinaryOperator','<'):2,('BinaryOperator','>='):2,('UnaryOperator','!'):1},'actual exact bounded AST operators, no addresses/effects')
 def plain(t):need(not t['const']and not t['volatile'],'unqualified local/type');return t
 lt=next(t for t in ps if t['kind']=='Record');lf=plain(lt)['fields'];rf=plain(rt)['fields']
 need(len(lf)==len(rf)==2 and lt['bytes']==16400 and rt['bytes']==16408,'exact complete aggregate layout')
 nf,af=lf;ln=nf['declaration']['name'];arr=af['declaration']['name']
 need(nf['bit_offset']==0 and plain(nf['type'])['kind']=='ULong'and nf['type']['bytes']==8 and af['bit_offset']==64 and plain(af['type'])['kind']=='ConstantArray'and af['type']['count']==16385 and af['type']['element']['kind']=='UChar','actual bounded list representation')
 need(rf[0]['type']==lt and rf[0]['bit_offset']==0 and rf[1]['type']['kind']=='Long'and rf[1]['type']['bytes']==8 and rf[1]['bit_offset']==131200,'complete record result field layout')
 fields={v['declaration']['name']:('list'if v['type']==lt else'i64')for v in rf};need(len(fields)==2,'unique record names')
 need([x['actual_field']['usr']for x in meta['actual_members']]==[nf['declaration']['usr'],af['declaration']['usr']]*2 and all(x['element']['kind']=='UChar'for x in meta['actual_arrays']),'actual typed field uses')
 need([x['actual_field']['usr']for x in meta['actual_designated_fields']]==[v['declaration']['usr']for v in rf]and [x['bit_offset']for x in meta['actual_designated_fields']]==[v['bit_offset']for v in rf],'actual designated field identities')
 calls=meta['actual_calls'];helpers=[x['reference']['name']for x in calls]
 need(len(helpers)==7 and helpers[:3]==['bindw_i64_const','bindw_i64_lt','bw_trap']and helpers[3]in('bindw_u8_add_checked','bindw_u8_sub_checked')and helpers[4:]==['bw_trap','bindw_i64_const','bindw_i64_add_checked']and all(x['canonical_same_decl']and x['definition']['definition']for x in calls),'actual exact closed helper sequence')
 for row,sig in zip(calls,[(['ULong'],'Long'),(['Long','Long'],'Bool'),(['Pointer'],'Void'),(['UChar','UChar'],'UChar'),(['Pointer'],'Void'),(['ULong'],'Long'),(['Long','Long'],'Long')]):
  x=row['definition'];need(([p['type']['kind']for p in x['parameters']],x['result']['kind'])==sig,'actual exact checked helper signature')
 ltype='struct '+lt['canonical'];rtype='struct '+rt['canonical']
 def ctype(t):
  plain(t);q={'UChar':'uint8_t','Long':'int64_t','Bool':'_Bool','Record':ltype if t==lt else rtype if t==rt else None}.get(t['kind']);need(q,'unsupported actual C local type');return q
 params=[(p['declaration']['name'],ctype(t))for p,t in zip(f['parameters'],ps)];need(len(set(n for n,t in params))==3 and all(re.fullmatch(NAME,n)for n,t in params),'unique ordered C formals')
 local={}
 for x in meta['actual_locals']:
  n=x['declaration']['name'];need(n not in local and n not in dict(params)and re.fullmatch(NAME,n),'unique actual local');local[n]=ctype(x['type'])
 sig=rtype+' '+sym+' ('+', '.join(t+' '+n for n,t in params)+')'
 rawsel=section(raw,sym);ss=section(ssa,sym)
 need({'131200','131264','131080','16384'}<=set(re.findall(r'\bint:\s+(\d+)',rawsel)),'actual raw GCC layout constants')
 for n in (ln,arr,next(iter(fields)),*set(helpers)):need(re.search(r'\bstrg:\s+'+re.escape(n)+r'\s+lngt:',rawsel),'actual raw declaration '+n)
 need(rawsel.count('strg: E_BOUNDS')==2 and len(re.findall(r'(?m)^@\d+\s+call_expr\s',rawsel))==7 and len(re.findall(r'(?m)^@\d+\s+array_ref\s',rawsel))==2,'actual raw call and array counts')
 B,decl,art=parse(ss,sig,local);ops,term,pred,succ,dom,head,latch,pre,loop=cfg(B)
 need(len(art)==1,'actual artificial complete compound record literal')
 an,(at,ai)=next(iter(art.items()));need(at==rtype,'actual artificial record type')
 init={}
 for z in ai.split(', '):
  m=re.fullmatch(r'\.('+NAME+r')=('+NAME+r')',z);need(m and m[1]not in init and m[2]in local,'actual designated initializer');init[m[1]]=m[2]
 need(set(init)==set(fields),'actual complete record literal')
 # stable fresh project identity from actual C declaration, no old source or map.
 defid='c_loop_aggregate_'+dig([namespace,f['declaration']['usr'],params,fields]);ports={n:'p'+str(i+1)for i,(n,t)in enumerate(params)}
 tp=lambda t:{'uint8_t':'u8','int64_t':'i64',ltype:'list',rtype:'record','long unsigned int':'u64','int':'int','_Bool':'bool'}.get(t)
 wt={'u8':U8,'i64':I64,'list':LIST,'record':{'record':{n:LIST if t=='list'else I64 for n,t in fields.items()}}}
 decls=decl|dict(params)
 def typed(name):
  if name in decls:return tp(decls[name])
  m=re.fullmatch(r'(.+)_\d+(?:\(D\))?',name);need(m,'actual SSA base '+name);return tp(decls.get(m[1]))
 env={};storage={};dead=set();used=set();trace=[];body=[];loopbody=[];target=body;guard=None;ret=None
 for n,t in params:
  v=(tp(t),ref(ports[n]))
  if v[0]=='list':storage[n]=v
  else:env[n+'(D)']=v
 def read(n):
  need(n not in dead,'dead storage use')
  if n in storage:return storage[n]
  if n in env:return env[n]
  if n.endswith('(D)'):
   v=env.get(re.sub(r'_\d+\(D\)$','',n)+'(D)');need(v and v[0]==typed(n),'actual scalar parameter use');return v
  raise ValueError('use without proven dominating definition '+n)
 def val(n,t):v=read(n);need(v[0]==t,'actual exact typed operand '+n);return v[1]
 def setssa(n,v):need(n not in env and n not in dead and typed(n)==v[0],'fresh exact SSA destination '+n);env[n]=v
 def stores(n,v):need(n not in ports and n not in dead and typed(n)==v[0],'local by-value store '+n);storage[n]=v
 def record_event(t,expr,kind,b):
  k='v'+str(len(body)+len(loopbody)+1)+'_'+kind;target.append(bind(k,expr));trace.append({'kind':kind,'block':b,'local':k});return t,ref(k)
 def assignment(op,d,x,b,phase):
  nonlocal guard,ret
  ar=re.fullmatch(r'('+NAME+r')\.'+re.escape(arr)+r'\[('+OPER+r')\]',x if op=='array_ref'else d)
  if ar:
   base,ix=ar.groups();need(phase=='body'and guard and guard['base']==base and guard['value']==read(base)and guard['index']==val(ix,'u64_index'),'actual same guarded current storage/index')
   idx=guard['index'];guard=None
   if op=='array_ref':setssa(d,record_event('u8',prim('get',val(base,'list'),idx),'get',b))
   else:
    need(op=='ssa_name','exact array element write');stores(base,record_event('list',prim('put',val(base,'list'),idx,val(x,'u8')),'put',b))
   return
  if op=='nop_expr':
   t=typed(d);old,v=read(x);need(d not in env and d not in dead and (t,old)in(('int','u8'),('u64','i64')),'actual fresh carrier conversion')
   if guard:need(t=='u64'and v==guard['index'],'same guard continuation index')
   else:need(t=='int','only u8 helper promotion outside guard')
   env[d]=('u8_promoted'if t=='int'else'u64_index',v);return
  if guard:need(op=='var_decl'and d==x==guard['base'],'no intervening storage/effect after guard')
  if d=='<retval>':
   need(phase=='exit'and op=='var_decl'and ret is None and x in storage and storage[x][0]=='record'and set(storage[x][1])==set(fields),'actual all fields initialized before retval')
   ret=storage[x][1].copy();trace.append({'kind':'retval','block':b});return
  fld=re.fullmatch(r'('+NAME+r')\.('+NAME+r')',d)
  if fld:
   n,key=fld.groups();need(phase=='exit'and typed(n)=='record'and n not in dead and key in fields and op==('var_decl'if fields[key]=='list'else'ssa_name'),'actual complete typed result field write')
   obj=storage.setdefault(n,('record',{}));need(obj[0]=='record'and key not in obj[1],'single field initialization')
   obj[1][key]=val(x,fields[key]);return
  v=read(x)
  if v[0]=='list':need(op in('parm_decl','var_decl'),'whole aggregate value copy');stores(d,v)
  else:need(op=='ssa_name'and v[0]in('u8','i64','bool'),'ordinary exact typed scalar copy');setssa(d,v)
 def straight_line(b,phase,skip_phi=False):
  nonlocal ret
  for i,x in enumerate(ops[b]):
   if skip_phi and i==0 and x.startswith('# gimple_phi <'):continue
   if ret is not None:need(re.fullmatch(r'gimple_assign <constructor, (.+), \{CLOBBER\(eos\)\}, NULL, NULL>',x),'only terminal dead clobber after retval')
   m=re.fullmatch(r'gimple_assign <(parm_decl|var_decl|ssa_name|nop_expr|array_ref), (.+), (.+), NULL, NULL>',x)
   if m:assignment(*m.groups(),b,phase);continue
   m=re.fullmatch(r'gimple_call <bindw_i64_const, ('+OPER+r'), (0|1)>',x)
   if m:
    need(phase in('pre','body')and ((phase=='pre'and m[2]=='0')or(phase=='body'and m[2]=='1'))and guard is None,'actual index zero/one const')
    setssa(m[1],('i64',const(int(m[2]))));trace.append({'kind':'const','block':b,'value':int(m[2])});continue
   m=re.fullmatch(r'gimple_call <bindw_i64_lt, ('+OPER+r'), ('+OPER+r'), ('+OPER+r')>',x)
   if m:
    need(phase=='condition'and guard is None,'actual loop signed count comparison')
    setssa(m[1],('bool',prim('lt',val(m[2],'i64'),val(m[3],'i64'))));trace.append({'kind':'condition','block':b});continue
   m=re.fullmatch(r'gimple_assign <bit_not_expr, ('+OPER+r'), ('+OPER+r'), NULL, NULL>',x)
   if m:
    need(phase=='condition','actual condition invert only');setssa(m[1],('bool',prim('not',val(m[2],'bool'))));continue
   m=re.fullmatch(r'gimple_call <(bindw_u8_(?:add|sub)_checked), ('+OPER+r'), ('+OPER+r'), ('+OPER+r')>',x)
   if m:
    need(phase=='body'and guard is None and m[1]==helpers[3],'actual checked byte operation')
    op='add'if m[1]=='bindw_u8_add_checked'else'sub'
    setssa(m[2],record_event('u8',{'op':'int_binary','operator':op,'overflow':'checked','args':[val(m[3],'u8_promoted'),val(m[4],'u8_promoted')]},'checked_byte',b));continue
   m=re.fullmatch(r'gimple_call <bindw_i64_add_checked, ('+OPER+r'), ('+OPER+r'), ('+OPER+r')>',x)
   if m:
    need(phase=='body'and guard is None,'actual checked induction increment')
    setssa(m[1],record_event('i64',prim('add',val(m[2],'i64'),val(m[3],'i64')),'increment',b));continue
   m=re.fullmatch(r'gimple_assign <constructor, (.+), \{CLOBBER\(eos\)\}, NULL, NULL>',x)
   if m:
    n=m[1];need(phase=='exit'and ret is not None and n not in dead and (n in storage or n==an),'actual post-retval dead clobber');dead.add(n);continue
   raise ValueError('unsupported actual SSA statement '+x)
 def mark(b):need(b in B and b not in used,'actual unique consumed CFG block');used.add(b)
 # Preheader is a straight finite chain into unique natural-loop header.
 b=2
 while b!=head:
  mark(b);need(b not in loop and term[b][0]=='goto','actual straight preheader')
  straight_line(b,'pre');b=term[b][1]
 need(pre in used,'actual unique preheader consumed')
 # Exactly one scalar induction phi, explicit both incoming edges.
 phis=[x for x in ops[head]if x.startswith('# gimple_phi <')]
 need(len(phis)==1 and ops[head][0]==phis[0]and sum(x.startswith('# gimple_phi <')for v in ops.values()for x in v)==1,'single actual scalar induction phi')
 pm=re.fullmatch(r'# gimple_phi <('+OPER+r'), ('+OPER+r')\((\d+)\), ('+OPER+r')\((\d+)\)>',phis[0]);need(pm,'actual phi incoming operands')
 pd,a,ap,z,zp=pm.groups();incoming={int(ap):a,int(zp):z};need(set(incoming)=={pre,latch}and typed(pd)=='i64'and val(incoming[pre],'i64')==const(0),'actual phi initial zero and exact predecessor edges')
 # Determine loop-carried list local from actual first-use-before-write
 # in unique natural loop. GCC aggregate is mutable local storage not a scalar phi.
 candidates=set()
 for n,v in storage.items():
  if n in ports or v[0]!='list':continue
  writes=[];reads=[]
  for k in loop:
   for i,x in enumerate(ops[k]):
    m=re.fullmatch(r'gimple_assign <(?:var_decl|parm_decl), ('+NAME+r'), ('+NAME+r'), NULL, NULL>',x)
    if m:
     if m[1]==n:writes.append((k,i))
     if m[2]==n:reads.append((k,i))
  if writes and any(not any(w in dom[r]and(w!=r or j<i)for w,j in writes)for r,i in reads):candidates.add(n)
 need(len(candidates)==1,'unique actual aggregate memory live-in requiring loop carry');carry=next(iter(candidates));carry_initial=val(carry,'list')
 # Preserve only true scalar inputs through loop header; all other per-iteration
 # definitions must be proved fresh. Aggregate locals other than carry invalidated.
 need(not body and carry_initial in [ref(ports[n])for n,t0 in params if tp(t0)=='list'],'actual preheader carry initialized from sole input list, no hidden effects')
 body.extend([bind('loop_i',const(0)),bind('loop_state',carry_initial)])
 env={k:v for k,v in env.items()if k.endswith('(D)')};storage={k:v for k,v in storage.items()if k in ports};storage[carry]=('list',ref('loop_state'));setssa(pd,('i64',ref('loop_i')))
 b=head;conditional=None
 while True:
  mark(b);need(b in loop,'actual condition in natural loop');straight_line(b,'condition',skip_phi=(b==head))
  t=term[b]
  if t[0]=='goto':b=t[1];continue
  need(t[0]=='branch','actual loop conditional exit')
  m=re.fullmatch(r'gimple_cond <ne_expr, ('+OPER+r'), 0, NULL, NULL>',t[1]);need(m,'actual inverted bool branch')
  inv=val(m[1],'bool');need(inv.get('op')=='prim'and inv['name']=='not'and len(inv['args'])==1,'actual bool not of loop compare')
  cond=inv['args'][0];need(cond.get('op')=='prim'and cond['name']=='lt'and cond['args'][0]==ref('loop_i')and cond['args'][1] in [ref(ports[n])for n,t0 in params if tp(t0)=='i64'],'actual signed i<count')
  exitbb=t[2];b=t[3];need(exitbb not in loop and b in loop,'unique ordinary loop body/exit');conditional=cond;break
 target=loopbody
 # Traverse productive loop branch only, consume precise two trap branches.
 while True:
  mark(b);need(b in loop,'actual productive body within natural loop')
  t=term[b];straight_line(b,'body')
  if t[0]=='branch':
   m=re.fullmatch(r'gimple_cond <lt_expr, ('+OPER+r'), 0, NULL, NULL>',t[1]);need(m and not ops[b]and guard is None,'exact standalone signed bounds guard')
   idx=val(m[1],'i64');trap,positive=t[2:];need(positive in loop and trap not in loop and term[trap]==('trap',)and not ops[trap],'actual trap-only edge')
   mark(positive);mark(trap)
   pp=ops[positive];need(len(pp)==2 and term[positive][0]=='branch','exact length guard block')
   a=re.fullmatch(r'gimple_assign <component_ref, ('+OPER+r'), ('+NAME+r')\.'+re.escape(ln)+r', NULL, NULL>',pp[0]);z=re.fullmatch(r'gimple_assign <nop_expr, ('+OPER+r'), ('+OPER+r'), NULL, NULL>',pp[1])
   need(a and z and read(a[2])[0]=='list'and typed(a[1])=='u64'and typed(z[1])=='u64'and val(z[2],'i64')==idx,'actual same index/storage upper bound')
   q=term[positive];need(q[1]==f'gimple_cond <le_expr, {a[1]}, {z[1]}, NULL, NULL>'and q[2]==trap and q[3]in loop and pred[positive]=={b}and pred[trap]=={b,positive}and pred[q[3]]=={positive},'actual unsigned upper bound and unique paired guard/trap/continuation predecessors')
   need(a[1]not in env and z[1]not in env and b in dom[q[3]]and positive in dom[q[3]] and idx==ref('loop_i') and read(a[2])==('list',ref('loop_state')),'actual guard dominance and currently loop-carried list/index')
   env[a[1]]=('guard_internal',None);env[z[1]]=('guard_internal',None);guard={'base':a[2],'value':read(a[2]),'index':idx}
   trace.append({'kind':'guard','blocks':[b,positive,trap]});b=q[3];continue
  need(t[0]=='goto','actual productive straight body terminate at latch')
  if b==latch:
   need(t[1]==head and guard is None,'actual single backedge and no pending guard');break
  b=t[1]
 # Narrow exact per-iteration sequence, original checked error ordering.
 kinds=[e['kind']for e in trace]
 need(kinds==['const','condition','guard','get','checked_byte','guard','put','const','increment'],'actual ordered loop operations')
 incremental=val(incoming[latch],'i64');actual_list=val(carry,'list')
 getnode,arithnode,putnode,incnode=[z['value']for z in loopbody]
 need(getnode==prim('get',ref('loop_state'),ref('loop_i')),'actual checked get current loop state/index')
 need(arithnode['args'][0]==ref(loopbody[0]['target'])and arithnode['args'][1] in [ref(ports[n])for n,t0 in params if tp(t0)=='u8'],'actual checked arithmetic operand flow')
 need(putnode==prim('put',ref('loop_state'),ref('loop_i'),ref(loopbody[1]['target'])) and actual_list==ref(loopbody[2]['target']),'actual backedge aggregate state exactly persistent put')
 need(incnode==prim('add',ref('loop_i'),const(1))and incremental==ref(loopbody[3]['target']),'actual phi next checked induction plus one')
 # Parallel loop-carried rebinding: scratch outcomes are computed before rebind.
 loopbody.extend([bind('loop_state',actual_list),bind('loop_i',incremental)])
 body.append({'op':'activate','mode':'keep','cond':conditional,'body':loopbody})
 need(loop<=used,'whole natural loop consumed')
 # At normal exit, only header phi/current memory values dominate. Discard
 # all body temporary SSA/aggregate state; actual exit must read current carry.
 target=body;env={k:v for k,v in env.items()if k.endswith('(D)')};setssa(pd,('i64',ref('loop_i')))
 storage={k:v for k,v in storage.items()if k in ports};storage[carry]=('list',ref('loop_state'))
 b=exitbb
 while True:
  mark(b);need(b not in loop,'actual normal exit outside productive loop')
  straight_line(b,'exit');t=term[b]
  if t[0]=='return':need(ret is not None and an in dead,'actual complete retval and dead artificial compound');break
  need(t[0]=='goto','actual single ordinary exit chain');b=t[1]
 need(used==set(B)and ret is not None and set(ret)==set(fields),'whole actual CFG accounted and full record returned')
 need(ret=={n:ref('loop_state')if t=='list'else ref('loop_i')for n,t in fields.items()},'actual returned complete current aggregate and phi')
 body.append({'op':'end','value':{'op':'record','fields':ret}})
 fn={'params':{ports[n]:wt[tp(t)]for n,t in params},'returns':wt['record'],'body':body}
 wire={'schema':'bind-standard-bundle-v0.1','entry':{'package':package,'version':'1','def':defid},'packages':[{'id':package,'version':'1','exports':[defid],'defs':{defid:fn}}],'types':{},'role_scope':[]}
 proof={'actual_symbol':sym,'actual_DefID':defid,'actual_ordered_ports':[{'c_name':n,'port':ports[n],'type':wt[tp(t)]}for n,t in params],'actual_fields':[{'name':x['declaration']['name'],'usr':x['declaration']['usr']}for x in rf],'actual_blocks':sorted(used),'actual_loop_blocks':sorted(loop),'actual_header':head,'actual_latch':latch,'actual_preheader':pre,'actual_phi':{'destination':pd,'incoming':incoming},'actual_carried_aggregate':carry,'actual_checked_byte_operator':arithnode['operator'],'actual_events':trace,'actual_parallel_scratch_before_rebind':True,'all_initialization_and_return_fields_proven':True,'actual_declared_maximum_list_length':16385,'actual_productive_index_bound':'guard establishes 0 <= i < n <= 16385; checked i+1 <= 16385','no_old_map':True,'no_runtime':True}
 return wire,proof
