"""Narrow official GCC raw/SSA aggregate projection, no original graph/map."""
import re,json,hashlib
from metadata import need
U8={'kind':'int','bits':8,'signed':False}; LIST={'list':U8}; I64='i64'
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(x):return hashlib.sha256(can(x)).hexdigest()
def ref(x):return {'op':'ref','id':x}
def prim(n,*xs):return {'op':'prim','name':n,'args':list(xs)}
def bind(n,x):return {'op':'bind','target':n,'value':x}
def section(raw,sym):
 parts=re.split(r'(?m)^;; Function ([A-Za-z_][A-Za-z0-9_]*) \([^\n]+\)\s*$',raw)
 q=[v for k,v in zip(parts[1::2],parts[2::2])if k==sym];need(len(q)==1,'unique actual GCC selected section');return q[0]
NAME=r'[A-Za-z_][A-Za-z0-9_]*'
OPER=r'[A-Za-z_][A-Za-z0-9_.]*(?:\(D\))?'
def parse(s,signature,locals_):
 lines=[x.strip()for x in s.splitlines()if x.strip()]
 need(lines[0]==signature and lines[1]=='{'and lines[-1]=='}','actual typed GCC signature/body')
 blocks={};decl=dict(locals_);artificial={};bb=None
 for x in lines[2:-1]:
  m=re.fullmatch(r'<bb (\d+)> :',x)
  if m:
   bb=int(m[1]);need(bb not in blocks,'unique block');blocks[bb]=[];continue
  if bb is None:
   m=re.fullmatch(r'(struct '+NAME+r') (D\.\d+) = \{(.+)\};',x)
   if m:
    t,n,init=m.groups();need(n not in decl and n not in artificial,'unique compiler artificial constructor');artificial[n]=(t,init);continue
   m=re.fullmatch(r'(.+) ('+OPER+r');',x);need(m,'actual GCC declared local '+x);t,n=m.groups()
   if n in decl:need(decl[n]==t,'actual AST/GCC local type agreement')
   else:
    need(t in ('long unsigned int','int') and re.fullmatch(r'(?:_\d+|'+NAME+r'\.\d+_\d+)',n),'only compiler-generated scalar conversion temp '+x);decl[n]=t
   continue
  if x=='// predicted unlikely by goto predictor.':continue
  if re.fullmatch(r'gimple_label <(?:'+NAME+r'|<L\d+>)>',x):continue
  blocks[bb].append(x)
 need(2 in blocks and list(blocks)==sorted(blocks)and len(blocks)<=64,'bounded ordered compiler CFG')
 for n in locals_:need(n in decl,'all AST locals typed')
 return blocks,decl,artificial
def lower(meta,raw,ssa,namespace,package):
 # Official metadata produced internally, not supplied by user.
 f=meta['actual_selected_signature'];sym=f['declaration']['name'];fp=f['parameters'];rt=f['result']
 need(f['linkage']==2 and f['definition'] and len(fp)==3,'closed static by-value three-formal function')
 need(not meta['actual_diagnostics'] and len(meta['actual_members'])==4 and len(meta['actual_arrays'])==2,'exact narrow actual member/array use count')
 kinds=meta['actual_AST_kinds'];allowed={'DeclRefExpr','UnexposedExpr','BinaryOperator','TypeRef','GotoStmt','LabelRef','LabelStmt','DeclStmt','VarDecl','CStyleCastExpr','MemberRefExpr','ParmDecl','CallExpr','IfStmt','IntegerLiteral','StringLiteral','ArraySubscriptExpr','MemberRef','FunctionDecl','CompoundStmt','CompoundLiteralExpr','InitListExpr','ReturnStmt'}
 need(set(kinds)<=allowed and kinds.count('ReturnStmt')==1 and kinds.count('CompoundLiteralExpr')==1 and kinds.count('InitListExpr')==1,'actual narrow AST no arbitrary operations')
 def plain(t):need(not t['const']and not t['volatile'],'unqualified value');return t
 ps=[plain(x['type'])for x in fp];lt=[t for t in ps if t['kind']=='Record'];need(len(lt)==1,'one actual list representation');lt=lt[0]
 need(sorted(t['kind']for t in ps)==['Long','Record','UChar'] and all(t['bytes']==(8 if t['kind']=='Long'else 1)for t in ps if t['kind']!='Record'),'actual fixed-width formals')
 lf=lt['fields'];rf=plain(rt)['fields'];need(len(lf)==len(rf)==2 and lt['bytes']==16400 and rt['bytes']==16408,'actual fixed aggregate layouts')
 nf,af=lf;ln=nf['declaration']['name'];arr=af['declaration']['name']
 need(nf['bit_offset']==0 and plain(nf['type'])['kind']=='ULong'and nf['type']['bytes']==8 and af['bit_offset']==64 and plain(af['type'])['kind']=='ConstantArray'and af['type']['count']==16385 and af['type']['element']['kind']=='UChar','actual finite length/array contract')
 need(rf[0]['type']==lt and rf[0]['bit_offset']==0 and rf[1]['type']['kind']=='UChar'and rf[1]['bit_offset']==131200,'actual complete returned fields')
 fields={v['declaration']['name']:('list'if v['type']==lt else'u8')for v in rf}
 need([v['actual_field']['usr']for v in meta['actual_designated_fields']]==[v['declaration']['usr']for v in rf] and [v['bit_offset']for v in meta['actual_designated_fields']]==[v['bit_offset']for v in rf],'actual designated initializer fields exact ordered declaration IDs')
 need(len(fields)==2 and all(re.fullmatch(NAME,n)for n in fields),'actual field names unique')
 need([x['actual_field']['usr']for x in meta['actual_members']]==[nf['declaration']['usr'],af['declaration']['usr']]*2 and all(x['element']['kind']=='UChar'for x in meta['actual_arrays']),'actual field references exact actual declaration')
 helpers=[x['reference']['name']for x in meta['actual_calls']]
 need(len(helpers)==3 and helpers[0]==helpers[2]=='bw_trap'and helpers[1]in('bindw_u8_add_checked','bindw_u8_sub_checked')and all(x['canonical_same_decl']and x['definition']['definition']for x in meta['actual_calls']),'exact actual allowed closed calls')
 hf=meta['actual_calls'][1]['definition'];need(hf['result']['kind']=='UChar'and [p['type']['kind']for p in hf['parameters']]==['UChar','UChar'],'exact checked ABI')
 ltname='struct '+lt['canonical'];rtname='struct '+rt['canonical']
 def ctype(t):
  return {'UChar':'uint8_t','Long':'int64_t','Record':ltname if t==lt else rtname if t==rt else None}.get(t['kind'])
 def dtype(t):
  q=ctype(t);need(q is not None,'unsupported official AST local type');return q
 params=[(p['declaration']['name'],dtype(t))for p,t in zip(fp,ps)]
 need(len(set(n for n,t in params))==3 and all(re.fullmatch(NAME,n)for n,t in params),'unique actual ordered formals')
 sig=rtname+' '+sym+' ('+', '.join(t+' '+n for n,t in params)+')'
 local={}
 for row in meta['actual_locals']:
  n=row['declaration']['name'];need(n not in local and n not in dict(params)and re.fullmatch(NAME,n),'unique actual local declaration')
  local[n]=dtype(row['type'])
 # Raw compiler authority corroborates selected ABI, fields, helper and arrays.
 rr=section(raw,sym);ss=section(ssa,sym)
 need({'131200','131264','131080','16384'}<=set(re.findall(r'\bint:\s+(\d+)',rr)),'GCC actual layout constants')
 for n in (ln,arr,next(iter(fields)),helpers[1],'bw_trap'):
  need(re.search(r'\bstrg:\s+'+re.escape(n)+r'\s+lngt:',rr),'GCC raw declaration '+n)
 need(rr.count('strg: E_BOUNDS')==2 and len(re.findall(r'(?m)^@\d+\s+call_expr\s',rr))==3 and len(re.findall(r'(?m)^@\d+\s+array_ref\s',rr))==2,'GCC actual calls/array count')
 B,decl,art=parse(ss,sig,local)
 need(len(art)==1,'one artificial compound record literal')
 an,(at,ai)=next(iter(art.items()));need(at==rtname,'actual artificial compound literal type')
 init={}
 for v in ai.split(', '):
  m=re.fullmatch(r'\.('+NAME+r')=('+NAME+r')',v);need(m and m[1]not in init and m[2]in local,'actual artificial designated field initializer');init[m[1]]=m[2]
 need(set(init)==set(fields),'artificial constructor complete result fields')
 # Root ID, ordered ports from actual C names + explicit namespace, not old graph.
 defid='c_aggregate_'+digest([namespace,f['declaration']['usr'],[(t,n)for n,t in params],fields])
 ports={n:'p'+str(i+1)for i,(n,t)in enumerate(params)}
 tp=lambda t: {'uint8_t':'u8','int64_t':'i64',ltname:'list',rtname:'record','long unsigned int':'u64','int':'int'}.get(t)
 wiretp={'u8':U8,'i64':I64,'list':LIST,'record':{'record':{n:LIST if t=='list'else U8 for n,t in fields.items()}}}
 env={};storage={};body=[];events=[];consumed=set();dead=set();ret=None;guard=None;art_seen=False
 for n,t in params:
  a=(tp(t),ref(ports[n]))
  if tp(t)=='list':storage[n]=a
  else:env[n+'(D)']=a
 def typed(name):
  if name in decl:return tp(decl[name])
  if name in dict(params):return tp(dict(params)[name])
  m=re.fullmatch(r'(.+)_\d+(?:\(D\))?',name);need(m,'actual SSA base '+name)
  return tp((decl|dict(params)).get(m[1]))
 def value(n):
  need(n not in dead,'dead storage use')
  if n in storage:return storage[n]
  if n in env:return env[n]
  if n.endswith('(D)'):
   base=re.sub(r'_\d+\(D\)$','',n);v=env.get(base+'(D)');need(v is not None and typed(n)==v[0],'actual scalar parameter use');return v
  raise ValueError('SSA use without dominating definition '+n)
 def putscalar(n,x):
  need(n not in env and n not in dead and typed(n)==x[0],'fresh exact typed scalar SSA assignment '+n);env[n]=x
 def expression(t,expr,kind,bb):
  n='v'+str(len(body)+1);body.append(bind(n,expr));events.append({'kind':kind,'block':bb,'local':n});return (t,ref(n))
 def conv(n,t):
  v=value(n);need(v[0]==t,'actual typed source '+n);return v[1]
 def guardcheck(base,idx):
  nonlocal guard
  need(guard is not None and guard['list']==value(base) and guard['base']==base and guard['index']==conv(idx,'u64_index'),'actual guarded list and index same storage/version')
  g=guard;guard=None;return g['index']
 def store(name,v):
  need(name not in ports and name not in dead and typed(name)==v[0],'actual local aggregate destination')
  storage[name]=v
 keys=list(B);cur=2
 while cur is not None:
  need(cur not in consumed and cur in B,'actual acyclic reachable CFG')
  consumed.add(cur);rows=B[cur];j=0;nextbb=keys[keys.index(cur)+1]if cur!=keys[-1]else None
  while j<len(rows):
   line=rows[j];j+=1
   if ret is not None:need(line=='gimple_return <<retval>>' or re.fullmatch(r'gimple_assign <constructor, (.+), \{CLOBBER\(eos\)\}, NULL, NULL>',line),'no post-retval operation except dead clobber/return')
   m=re.fullmatch(r'gimple_cond <lt_expr, ('+OPER+r'), 0, NULL, NULL>',line)
   if m:
    need(guard is None and j==1 and len(rows)==4,'exact standalone negative-index guard')
    index=conv(m[1],'i64')
    def branch(q):
     need(len(q)==3 and q[1]=='else','actual complete branch')
     zz=[re.fullmatch(r'goto <bb (\d+)>; \[INV\]',v)for v in (q[0],q[2])];need(all(zz),'actual targets');return tuple(int(v[1])for v in zz)
    trap,positive=branch(rows[1:]);need(positive in B and trap in B and positive not in consumed and trap not in consumed and positive!=trap,'actual fresh guard paths')
    pp=B[positive];need(len(pp)==6,'exact length guard block')
    a=re.fullmatch(r'gimple_assign <component_ref, ('+OPER+r'), ('+NAME+r')\.'+re.escape(ln)+r', NULL, NULL>',pp[0])
    z=re.fullmatch(r'gimple_assign <nop_expr, ('+OPER+r'), ('+OPER+r'), NULL, NULL>',pp[1])
    need(a and z and value(a[2])[0]=='list'and typed(a[1])=='u64'and typed(z[1])=='u64'and conv(z[2],'i64')==index,'actual exact same index/length source types')
    need(pp[2]==f'gimple_cond <le_expr, {a[1]}, {z[1]}, NULL, NULL>','actual unsigned length bound')
    tr,succ=branch(pp[3:]);need(tr==trap and B[trap]==['gimple_call <bw_trap, NULL, "E_BOUNDS">'] and succ not in consumed|{trap,positive,cur},'actual noreturn trap-only guard and continuation')
    need(a[1]not in env and z[1]not in env,'fresh consumed compiler guard temps')
    env[a[1]]=('guard_internal',None);env[z[1]]=('guard_internal',None)
    guard={'base':a[2],'list':value(a[2]),'index':index,'blocks':[cur,positive,trap]}
    events.append({'kind':'guard','blocks':guard['blocks'],'actual_same_list_version':True,'actual_noreturn_bounds':True})
    consumed|={positive,trap};nextbb=succ;j=len(rows);continue
   m=re.fullmatch(r'gimple_assign <(parm_decl|var_decl|ssa_name|nop_expr|array_ref), (.+), (.+), NULL, NULL>',line)
   if m:
    op,d,x=m.groups()
    ar=re.fullmatch(r'('+NAME+r')\.'+re.escape(arr)+r'\[('+OPER+r')\]',x if op=='array_ref' else d)
    if ar:
     base,idx=ar.groups();need(guard is not None,'actual access missing guard')
     ind=guardcheck(base,idx)
     if op=='array_ref':putscalar(d,expression('u8',prim('get',conv(base,'list'),ind),'get',cur))
     else:
      need(op=='ssa_name','actual typed element write')
      store(base,expression('list',prim('put',conv(base,'list'),ind,conv(x,'u8')),'put',cur))
     continue
    if op=='nop_expr':
     tt=typed(d);vt,valuex=value(x)
     need(d not in env and d not in dead,'fresh SSA conversion destination')
     need((tt,vt)in(('int','u8'),('u64','i64')),'only actual proven C carrier conversion')
     if guard is not None:need(tt=='u64'and valuex==guard['index'],'guard continuation cast only')
     else:need(tt=='int','only checked-helper carrier promotion outside guard')
     env[d]=('u8_promoted'if tt=='int'else'u64_index',valuex);continue
    # While guard pending, only identity aggregate self-copy permitted.
    if guard is not None:need(op=='var_decl'and d==x==guard['base'],'no intervening effect/storage version before guarded access')
    if d=='<retval>':
     need(op=='var_decl' and ret is None and guard is None and x in storage and storage[x][0]=='record' and set(storage[x][1])==set(fields),'complete actual initialized retval copy')
     ret=storage[x][1].copy();events.append({'kind':'retval','block':cur});continue
    fld=re.fullmatch(r'('+NAME+r')\.('+NAME+r')',d)
    if fld:
     n,key=fld.groups();need(typed(n)=='record'and n not in dead and key in fields,'actual declared result field')
     obj=storage.setdefault(n,('record',{}));need(obj[0]=='record'and key not in obj[1]and op==('var_decl'if fields[key]=='list'else'ssa_name'),'single complete typed result field init')
     obj[1][key]=conv(x,fields[key]);continue
    v=value(x)
    if v[0]=='list':
     need(op in ('var_decl','parm_decl'),'actual by-value whole list copy');store(d,v)
    else:
     need(op=='ssa_name'and v[0]in('u8','i64'),'actual ordinary scalar copy');putscalar(d,v)
    continue
   m=re.fullmatch(r'gimple_call <(bindw_u8_(?:add|sub)_checked), ('+OPER+r'), ('+OPER+r'), ('+OPER+r')>',line)
   if m:
    need(guard is None and m[1]==helpers[1]and sum(e['kind']=='checked'for e in events)==0,'actual admitted checked helper call')
    op='add'if m[1]=='bindw_u8_add_checked'else'sub'
    putscalar(m[2],expression('u8',{'op':'int_binary','operator':op,'overflow':'checked','args':[conv(m[3],'u8_promoted'),conv(m[4],'u8_promoted')]},'checked',cur))
    continue
   m=re.fullmatch(r'gimple_assign <constructor, (.+), \{CLOBBER\(eos\)\}, NULL, NULL>',line)
   if m:
    n=m[1];need(ret is not None and n not in dead and (n in storage or n==an),'only proven post-retval dead aggregate clobber')
    dead.add(n)
    if n==an:art_seen=True
    continue
   if line=='gimple_return <<retval>>':need(ret is not None and j==len(rows) and nextbb is None and art_seen,'actual final complete return');body.append({'op':'end','value':{'op':'record','fields':ret}});continue
   raise ValueError('unsupported actual SSA statement '+line)
  cur=nextbb
 need(consumed==set(B)and guard is None and ret is not None and body[-1]['op']=='end','whole acyclic reachable CFG and exactly complete return')
 kinds=[e['kind']for e in events];need(kinds==['guard','get','checked','guard','put','retval'],'exact admitted checked operation order')
 fn={'params':{ports[n]:wiretp[tp(t)]for n,t in params},'returns':wiretp['record'],'body':body}
 wire={'schema':'bind-standard-bundle-v0.1','entry':{'package':package,'version':'1','def':defid},'packages':[{'id':package,'version':'1','exports':[defid],'defs':{defid:fn}}],'types':{},'role_scope':[]}
 proof=dict(actual_symbol=sym,actual_checked_operator= ('add' if helpers[1]=='bindw_u8_add_checked'else'sub'),actual_DefID=defid,actual_ordered_ports=[{'c_name':n,'port':ports[n],'type':wiretp[tp(t)]}for n,t in params],actual_record_fields=[{'name':x['declaration']['name'],'usr':x['declaration']['usr']}for x in rf],actual_blocks=sorted(consumed),events=events,all_uses_dominated=True,acyclic=True,all_record_fields_defined=True,no_address_escapes=True,no_old_map=True,declared_maximum_list_length=16385,no_runtime=True)
 return wire,proof
