"""Narrow two-function aggregate call/loop lowering from actual GCC SSA + Clang declarations.
No existing graph, body template, IR or emitter map inputs."""
import re,collections,sys,pathlib,hashlib,copy
P=pathlib.Path; A=P(__file__).resolve().parent; D=A.parent
from dependency_guard import bootstrap,verify,need
L,META,LIB_CAPTURE=bootstrap()
U8=L.U8; I64=L.I64; LIST=L.LIST; ref=L.ref; prim=L.prim; bind=L.bind; const=L.const
NAME=L.NAME; OPER=L.OPER
def lower(caller,callee,raw,ssa,namespace,package):
 # Exact actual declaration metadata and same closed translation unit.
 f=caller['actual_selected_signature']; g=callee['actual_selected_signature']
 sym=f['declaration']['name']; cal=g['declaration']['name']; need(sym!=cal,'distinct static caller/callee')
 need(caller['actual_closed_definitions']==callee['actual_closed_definitions'] and len(caller['actual_closed_definitions'])==2 and {x['declaration']['usr']for x in caller['actual_closed_definitions']}=={f['declaration']['usr'],g['declaration']['usr']},'actual unique closed function declarations')
 need(caller['actual_source_sha256']==callee['actual_source_sha256']and caller['actual_header_sha256']==callee['actual_header_sha256'] and caller['actual_includes']==callee['actual_includes'] and not caller['actual_diagnostics']and not callee['actual_diagnostics'],'same exact compiler metadata closure')
 need(f['linkage']==g['linkage']==2 and f['definition']and g['definition'],'static by-value closed functions')
 need([x['type']['kind']for x in f['parameters']]==['UChar','UChar','Record','Long','Long'] and [x['type']['kind']for x in g['parameters']]==['UChar','Record','Long'],'admitted C formal carrier shape')
 R=f['result']; T=f['parameters'][2]['type']; need(R==g['result'] and T==g['parameters'][1]['type'],'exact caller/callee aggregate type and ownership')
 rf=R['fields'];need(len(rf)==2 and rf[0]['type']==T and rf[0]['bit_offset']==0 and rf[1]['type']['kind']=='Long' and rf[1]['type']['bytes']==8 and rf[1]['bit_offset']==131200,'actual full result record layout')
 record_type={'record':{rf[0]['declaration']['name']:LIST,rf[1]['declaration']['name']:I64}}
 key=rf[0]['declaration']['name'];need(len(caller['actual_members'])==1 and caller['actual_members'][0]['actual_field']['usr']==rf[0]['declaration']['usr'] and caller['actual_members'][0]['owner']['usr']==R['declaration']['usr']and caller['actual_members'][0]['bit_offset']==0,'actual exact list field declaration')
 need(caller['actual_arrays']==caller['actual_designated_fields']==[],'no caller array access or construction')
 calls=caller['actual_calls'];need(len(calls)==2 and all(x['canonical_same_decl'] and x['definition']==g and x['reference']['usr']==g['declaration']['usr']for x in calls),'exact two ordered direct call declarations')
 need(all(x['reference']['usr'] not in {f['declaration']['usr'],g['declaration']['usr']} for x in callee['actual_calls']),'callee calls locked helpers only')
 K=collections.Counter(caller['actual_AST_kinds'])
 need(K=={'DeclRefExpr':32,'UnexposedExpr':21,'GotoStmt':14,'LabelRef':14,'LabelStmt':14,'BinaryOperator':13,'TypeRef':12,'DeclStmt':7,'VarDecl':7,'ParmDecl':5,'CallExpr':2,'FunctionDecl':1,'CompoundStmt':1,'StringLiteral':1,'MemberRefExpr':1,'ReturnStmt':1},'narrow actual AST inventory, no extra operations')
 need(collections.Counter((x['kind'],x['operator'])for x in caller['actual_AST_operators'])=={('BinaryOperator','='):13},'assignment only')
 # Actual original V140 callee proof unchanged, independently reads current official SSA.
 cw,cp=L.lower(callee,raw,ssa,namespace,package)
 cdef=cp['actual_DefID']; cfn=cw['packages'][0]['defs'][cdef]
 need(cfn['returns']==record_type and [p['type']for p in cp['actual_ordered_ports']]==[U8,LIST,I64],'actual proven callee signature')
 ctypes={'UChar':'uint8_t','Long':'int64_t','Pointer':'const char *'}
 def ty(t):
  need(not t['const']and not t['volatile'],'unqualified actual type')
  if t==T:return 'struct '+T['canonical']
  if t==R:return 'struct '+R['canonical']
  if t['kind']=='Pointer':need(t['canonical']=='const char *','only dead compiler literal type')
  need(t['kind']in ctypes,'exact narrow C type')
  return ctypes[t['kind']]
 params=[(x['declaration']['name'],ty(x['type']))for x in f['parameters']]
 locs={x['declaration']['name']:ty(x['type'])for x in caller['actual_locals']}
 need(len(locs)==len(caller['actual_locals']) and not set(locs)&set(dict(params)) and len(set(dict(params)))==5,'distinct actual local/formal names')
 ltype='struct '+T['canonical'];rtype='struct '+R['canonical']
 sig=rtype+' '+sym+' ('+', '.join(t+' '+n for n,t in params)+')'
 s=L.section(ssa,sym);rawsel=L.section(raw,sym)
 need(len(re.findall(r'(?m)^@\d+\s+call_expr\s',rawsel))==2 and len(re.findall(r'(?m)^@\d+\s+component_ref\s',rawsel))==1,'actual raw caller calls and component ref')
 for n in [cal,key]:need(re.search(r'\bstrg:\s+'+re.escape(n)+r'\s+lngt:',rawsel),'actual GCC raw declared name')
 # Original loop parser expects compiler-generated const char * local declaration with space.
 B,decl,art=L.parse(s,sig,locs)
 need(not art and len(B)==16,'exact acyclic caller compiler blocks, no constructor')
 # No branches, explicit goto edges only to next block (or fallthrough).
 keys=list(B);body=[];events=[];env={};store={};dead=set();trace=[];ret=None;callcount=0
 ty2=lambda t:{'uint8_t':'u8','int64_t':'i64',ltype:'list',rtype:'record','const char *':'dead_literal','int':'int'}.get(t)
 ports={n:'p'+str(i+1)for i,(n,t) in enumerate(params)}
 types={'u8':U8,'i64':I64,'list':LIST,'record':record_type}
 decls=decl|dict(params)
 for n,t in params:
  v=(ty2(t),ref(ports[n]))
  if v[0]=='list':store[n]=v
  else:env[n+'(D)']=v
 def typed(n):
  if n in decls:return ty2(decls[n])
  m=re.fullmatch(r'(.+)_\d+(?:\(D\))?',n);need(m,'actual SSA base');return ty2(decls.get(m[1]))
 def read(n):
  need(n not in dead,'no use of dead pointer or clobbered storage')
  if n in store:return store[n]
  if n in env:return env[n]
  if n.endswith('(D)'):
   v=env.get(re.sub(r'_\d+\(D\)$','',n)+'(D)');need(v and typed(n)==v[0],'actual input SSA type');return v
  raise ValueError('read without dominating initialization '+n)
 def write(n,v):
  need(n not in ports and n not in dead and typed(n)==v[0],'exact initialized destination')
  if v[0] in ('list','record'):store[n]=v
  else:need(n not in env,'fresh scalar SSA destination');env[n]=v
 def needtype(n,t):v=read(n);need(v[0]==t,'typed input '+n);return v[1]
 def event(kind,b,expr,t):
  n='v'+str(len(body)+1)+'_'+kind;body.append(bind(n,expr));events.append({'kind':kind,'block':b,'local':n});return (t,ref(n))
 literal=None; field=None; clobbers=[]
 for i,b in enumerate(keys):
  ops=B[b]
  if i==len(keys)-1:need(ops==['gimple_return <<retval>>'] and ret is not None,'actual unique final return');continue
  need(not any(x.startswith(('gimple_return','gimple_cond','goto ','# gimple_phi'))for x in ops),'only proven straight fallthrough caller')
  for x in ops:
   if ret is not None:
    m=re.fullmatch(r'gimple_assign <constructor, ('+NAME+r'), \{CLOBBER\(eos\)\}, NULL, NULL>',x)
    need(m and m[1]in store and m[1]not in ports and m[1]not in dead,'only initialized terminal dead local clobber')
    dead.add(m[1]);clobbers.append(m[1]);continue
   m=re.fullmatch(r'gimple_assign <addr_expr, ('+OPER+r'), "([^"]*)", NULL, NULL>',x)
   if m:
    d,txt=m.groups();need(literal is None and typed(d)=='dead_literal' and callcount==1,'single compiler literal only')
    # Every whole SSA token occurrence confined to defining assignment. No read or escape.
    need(len(re.findall(r'(?<![A-Za-z0-9_])'+re.escape(d)+r'(?![A-Za-z0-9_])',s))==1,'dead literal must have no use')
    # Text is not field authority. Actual Clang field declaration and raw component_ref determine name.
    need(txt=='bytes','admitted inert literal representation');dead.add(d);literal=d;continue
   m=re.fullmatch(r'gimple_assign <component_ref, ('+NAME+r'), ('+NAME+r')\.'+re.escape(key)+r', NULL, NULL>',x)
   if m:
    d,src=m.groups();need(callcount==1 and literal is not None,'first return consumed once')
    v=needtype(src,'record');need(v==first,'exact first aggregate return field source')
    field=event('field',b,prim('get',v,const(key)),'list');write(d,field);continue
   m=re.fullmatch(r'gimple_call <('+NAME+r'), ('+NAME+r'), ('+OPER+r'), ('+NAME+r'), ('+OPER+r')>( \[return slot optimization\])?',x)
   if m:
    target,d,a,l,c,slot=m.groups();need(target==cal and callcount<2 and bool(slot)==(callcount==0),'exact ordered closed aggregate call; first return-slot only')
    # Explicit supported topology: scalar first/second in actual C formal order.
    aa=needtype(a,'u8_promoted');ll=needtype(l,'list');cc=needtype(c,'i64')
    need(callcount==0 or field is not None,'actual first result field established before second call')
    expected=(ref('p1'),ref('p3'),ref('p4')) if callcount==0 else (ref('p2'),field[1],ref('p5'))
    need((aa,ll,cc)==expected,'admitted two-call formal/dataflow order; no same-type guessing')
    q={'op':'call','target':cdef,'args':[{'port':p['port'],'value':v}for p,v in zip(cp['actual_ordered_ports'],(aa,ll,cc))]}
    v=event('call',b,q,'record');write(d,v);callcount+=1
    if callcount==1:first=v[1]
    else:second=v[1]
    trace.append({'block':b,'target_actual_usr':g['declaration']['usr'],'callee_DefID':cdef,'actual_operands':[a,l,c],'destination':d,'return_slot_flag':bool(slot)})
    continue
   m=re.fullmatch(r'gimple_assign <(?:parm_decl|var_decl|ssa_name|nop_expr), (.+), (.+), NULL, NULL>',x)
   need(m,'unsupported caller SSA operation '+x);d,src=m.groups();kind=x.split('<',1)[1].split(',',1)[0]
   v=read(src)
   if d=='<retval>':need(kind=='var_decl'and callcount==2 and v==('record',second),'full second return by value');ret=v[1];continue
   if kind=='nop_expr':
    need(typed(d)=='int'and v[0]=='u8'and d not in env,'actual U8 C default promotion');env[d]=('u8_promoted',v[1]);continue
   need((kind in ('parm_decl','var_decl')and v[0]in ('list','record')) or(kind=='ssa_name'and v[0]in ('u8','i64')),'exact by-value aggregate/scalar copy')
   write(d,v)
 need(callcount==2 and ret==second and literal is not None and len(clobbers)==4 and set(clobbers)==set(store)-set(ports) and [e['kind']for e in events]==['call','field','call'],'complete caller closed call/field/return and dead clobbers')
 body.append({'op':'end','value':ret})
 did='c_call_aggregate_'+L.dig([namespace,f['declaration']['usr'],params,record_type])
 need(did!=cdef,'fresh distinct DefIDs')
 fn={'params':{ports[n]:types[ty2(t)]for n,t in params},'returns':record_type,'body':body}
 p=cw['packages'][0];p['defs'][did]=fn;p['exports']=[did];cw['entry']['def']=did
 return cw,{'caller_DefID':did,'callee_DefID':cdef,'actual_ordered_ports':[{'name':n,'port':ports[n],'type':types[ty2(t)]}for n,t in params],'actual_callee_proof':cp,'actual_call_edges':trace,'actual_events':events,'actual_dead_literal':literal,'actual_clobbers':clobbers,'all_actual_blocks':keys,'no_original_graph_or_map':True,'no_runtime':True}
