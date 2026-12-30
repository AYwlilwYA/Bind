"""Research-only five closed static official GCC14/Clang19 definitions.
No C source parser, old result graph, expectation input, effect/host grant, new core, arbitrary pointer ABI or runtime. Reuse exact prior SSA/field/readonly leaf lowerers and add source-derived root call/state threading."""
import pathlib,re,hashlib,json,sys,importlib.util,collections
P=pathlib.Path
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
can=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def need(q,msg):
 if not q:raise ValueError(msg)
def exact(p,h):
 p=P(p).absolute();need(p.is_file()and p.resolve()==p and H(p)==h,'exact source dependency '+str(p));return p
def load(p,n,h):
 p=exact(p,h);need(n not in sys.modules,'no ambient module alias '+n);s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);need(P(m.__file__).absolute()==p,'exact loaded module');return m
U8=(8,False);U32=(32,False);U64=(64,False);I32=(32,True);ARG='argument_record';RESULT='result_record';STATE='params_record';OPAQUE='nullness_only'
def projection(M,R,name,raw,ssa,meta,L):
 rs=R.compiler_sections(raw,True)[name];ss=R.compiler_sections(ssa,False)[name];r=L.Raw(rs)
 known={z['field']['name']:z for _,q in meta['records'].items() for z in q['fields']}
 # Actual GCC semantic field identity and actual libclang declaration/offset.
 raw_fields={}
 for i,(k,b) in r.nodes.items():
  if k!='field_decl':continue
  owner=r.field(i,'scpe');need(r.kind(owner)=='record_type','actual field owner record');o=r.named(owner);f=r.named(i)
  need(o in meta['records'],'unadmitted raw record '+o)
  ff=[x for x in meta['records'][o]['fields']if x['field']['name']==f];need(len(ff)==1,'unique actual field declaration')
  z=ff[0];need(r.integer(r.field(i,'bpos'))==z['bit_offset'] and r.integer(r.field(i,'size'))==8*z['type']['bytes'],'actual GCC/Clang field layout equality')
  raw_fields[(o,f)]=i
 refs=collections.Counter(r.field(i,'op 1')for i,(k,b)in r.nodes.items()if k=='component_ref')
 # Raw type declarations may include fields not actually used in this function
 # (the called Params object declares n, but statement_args does not read it).
 # Keep validating their actual layout; project only referenced field nodes.
 declared_fields=dict(raw_fields);raw_fields={k:i for k,i in raw_fields.items() if refs[i]>0}
 need(raw_fields and all(i in declared_fields.values()for i in refs),'all actual raw component refs have declared field identity')
 if name=='valid_sql':
  dec=[i for i,(k,b)in r.nodes.items()if k=='function_decl' and r.named(i)=='memchr']
  need(len(dec)==1,'actual unique raw memchr declaration')
  body=r.nodes[dec[0]][1]
  need(re.search(r'\bsrcp:\s+string\.h:',body)and re.search(r'\bbody:\s+undefined\b',body)and re.search(r'\blink:\s+extern\b',body),'actual raw system memchr external declaration')
  cc=[i for i,(k,b)in r.nodes.items()if k=='call_expr'and r.kind(r.field(i,'fn'))=='addr_expr'and r.field(r.field(i,'fn'),'op 0')==dec[0]]
  need(len(cc)==1 and r.integer(r.field(cc[0],'1'))==0,'actual raw memchr literal zero argument')

 lines=[];vis=[]
 for ln in ss.splitlines():
  x=ln.strip()
  m=re.fullmatch(r'gimple_assign <component_ref, ([^,]+), ([^,]+)->([^,]+), NULL, NULL>',x)
  if m:
   d,base,f=m.groups();need(base.endswith('(D)'),'only exact original formal member reads')
   o='BindCResult'if name=='statement_args' and base.startswith('r_')else'BindCArg'
   need((o,f)in raw_fields,'actual GCC/Clang field identity')
   vis.append((o,f));ln=f'  gimple_assign <field_read__{o}__{f}, {d}, {base}, NULL, NULL>'
  elif '0B' in x:
   need(re.fullmatch(r'gimple_cond <(?:eq_expr|ne_expr), [^,]+, 0B, NULL, NULL>',x),'null constant only in actual comparison')
   ln=ln.replace('0B','0')
  else:need('->'not in x,'unadmitted actual structured operation '+x)
  lines.append(ln)
 need(set(vis)==set(raw_fields),'all raw field identities covered')
 src='\n'.join(lines)+'\n';old=(M.TYPES,M.TYPEPAT,M.isptr)
 try:
  M.TYPES={**old[0],'uint32_t':U32,'const uint8_t *':M.RO,'uint8_t *':OPAQUE,'void *':OPAQUE,'const struct BindCArg *':ARG,'struct BindCResult *':RESULT,'struct Params *':STATE}
  M.TYPEPAT='(?:'+'|'.join(sorted(map(re.escape,M.TYPES),key=len,reverse=True))+')';M.isptr=lambda t:old[2](t)or t in (ARG,RESULT,STATE,OPAQUE)
  fs=M.parse_ssa('BindProvider','SqliteCodec',src,M.parse_linkage(rs),M.official_type_proofs(rs));need(len(fs)==1 and fs[0].name==name,'actual one selected CFG');f=fs[0];a=M.analyze(f)
 finally:M.TYPES,M.TYPEPAT,M.isptr=old
 need(f.returns==I32 and f.link=='static' and not f.arrays and not f.access,'closed static scalar C root')
 return f,a,{'field_reads':vis,'raw_field_nodes':{o+'.'+p:i for (o,p),i in raw_fields.items()},'unused_layout_only_fields':{o+'.'+p:i for (o,p),i in declared_fields.items() if (o,p)not in raw_fields},'ssa_projection_sha':hashlib.sha256(src.encode()).hexdigest()}
def domain_types(M,params):
 T=M.S.typ;st=next(v for v in params['params'].values()if 'values'in v['record']);atype=next(v for v in params['params'].values()if 'data'in v['record'])
 ar={'record':{**atype['record'],'handle_present':'bool'}}
 return st,atype,ar,{'record':{'present':'bool','items':{'list':ar}}},{'record':{'present':'bool','kind':T(U32),'data_present':'bool','size':T(U64),'handle_present':'bool'}}
def emit(M,f,a,targets,defs,params_name,proof):
 # Original SSA typed assignments/conditions/branches/phi only. Explicit
 # pointer representations limited to actual observed nullness/array index.
 ref,v,bnd,end,prim,cast,iff,loop=M.ref,M.v,M.bind,M.end,M.prim,M.cast,M.iff,M.loop
 T=M.S.typ;lit=M.lit;rec=lambda **x:{'op':'record','fields':x};gt=lambda x,k:prim('get',x,v(k))
 st,atype,ar,ac,rt=domain_types(M,defs[params_name]);ptrs=(ARG,RESULT,OPAQUE,M.RO)
 root=f.name=='statement_args'; B=f.blocks
 need(f.params==([('a',ARG),('n',U64),('r',RESULT),('kind',U32),('p',STATE)]if root else[('a',ARG)]),'actual exact typed signature')
 need(all(t in (U32,U64,I32,*ptrs,STATE)for t in f.declared.values()),'admitted typed SSA locals only')
 need(all(t!=STATE for n,t in f.declared.items()if n!='p'),'no state aliases')
 port=lambda n:ref(f.port(n))
 argrec=lambda n:prim('get',gt(port('a'),'items'),n)if root else port('a')
 data=gt(argrec(v(0)),'data')if root else gt(port('a'),'data')
 def val(n,t):
  if re.fullmatch(r'-?[0-9]+',n):
   return v(-1)if t in ptrs and n=='0'else lit(t,int(n))
  need(f.typeof(n)==t,'exact actual operand type')
  if not n.endswith('(D)'):return ref(f.slot(n))
  p=f.paramof(n)
  if t==ARG:return prim('select',gt(port('a'),'present'),v(0),v(-1))
  if t==RESULT:return prim('select',gt(port('r'),'present'),v(0),v(-1))
  need(t in (U32,U64,I32),'non-scalar formal use unsupported')
  return port(p)
 def bad():return bnd('domain_reject',prim('get',{'op':'list','items':[lit(U8,0)]},v(1)))
 def as_arg(q):return rec(**{k:gt(q,k)for k in atype['record']})
 def guard(q):
  lens=prim('len',gt(q,'data'))
  return iff(prim('or',prim('gt',lens,v(4096)),prim('or',M.S.cmp('gt',gt(q,'size'),lit(U64,4096)),prim('and',gt(q,'present'),M.S.cmp('ne',gt(q,'size'),cast(lens,T(U64),'checked'))))),[bad()])
 body=[bnd('state_pc',v(2)),bnd('state_predecessor',v(0)),bnd('state_selection',v(0)),bnd('domain_reject',lit(U8,0))]
 if root:
  body.extend([iff(prim('ne',prim('len',gt(port('a'),'items')),v(3)),[bad()]),iff(prim('ne',prim('len',gt(port('p'),'values')),v(32)),[bad()]),bnd('current_params',port('p'))])
  body.extend(guard(argrec(v(i)))for i in range(3))
  body.append(bnd('returned_params',rec(status=lit(I32,0),state=ref('current_params'))))
 else:
  body.extend([guard(port('a')),bnd('search_i',v(0)),bnd('search_found',v(False))])
 for n in sorted(a['defs']):
  t=f.typeof(n);init=v(-1)if t in ptrs else lit(t,0);need(t in ptrs or t in (U32,U64,I32),'actual SSA destination type')
  body.append(bnd(f.slot(n),init))
  if a['orig'][n][0]=='phi':body.append(bnd('phi_'+f.slot(n),init))
 # Proof of exact scoped pointer uses, no arbitrary pointer compare or escape.
 offs={};read=[];calls=[]
 for n,x in a['orig'].items():
  if x[0]=='assign'and x[1]=='pointer_plus_expr':
   need(root and f.typeof(n)==ARG and f.paramof(x[3])=='a' and re.fullmatch(r'[0-9]+',x[4]),'actual root array pointer arithmetic only')
   delta=int(x[4]);need(delta%40==0 and 0<delta//40<3,'exact LP64 array extent')
   uses=[(bb,y)for bb,rr in B.items()for y in rr if y is not x and ((y[0]=='call'and n in y[3])or(y[0]=='assign'and n in y[3:])or(y[0]=='branch'and n in y[2:4])or(y[0]=='return'and n==y[1])or(y[0]=='phi'and any(vv==n for _,vv in y[2])))]
   need(len(uses)==1 and uses[0][1][0]=='call' and uses[0][1][3][0]==n,'one nonescaping exact argument array index use')
   need(uses[0][1][1]=={1:'valid_sql',2:'params_decode'}[delta//40],'actual direct target argument array index')
   offs[n]=delta//40
 def assign(op,d,x,y):
  t=f.typeof(d)
  if op.startswith('field_read__'):
   owner,k=op.removeprefix('field_read__').split('__');need(y=='NULL'and x.endswith('(D)'),'exact formal field source')
   if owner=='BindCResult':
    need(root and f.paramof(x)=='r'and k in ('kind','data','size','handle'),'actual result metadata only')
    q=prim('select',gt(port('r'),k+'_present'),v(0),v(-1))if k in ('data','handle')else gt(port('r'),k)
   else:
    need(owner=='BindCArg'and f.paramof(x)=='a','actual readonly input arg record')
    obj=argrec(v(0))if root else port('a')
    if k=='data':q=prim('select',gt(obj,'present'),v(0),v(-1))
    elif k=='handle':need(root,'root handle nullness only');q=prim('select',gt(obj,'handle_present'),v(0),v(-1))
    else:need(k in ('size','kind'),'actual admitted member');q=gt(obj,k)
   need(t in (U32,U64,M.RO,OPAQUE),'exact member type');read.append(owner+'.'+k)
  elif op=='pointer_plus_expr':
   need(d in offs,'unproven actual argument record address');q=v(offs[d])
  elif op in ('ssa_name','integer_cst','var_decl','parm_decl'):
   need(t in (U32,U64,I32)and y=='NULL','ordinary typed scalar copy');q=val(x,t)
  else:raise ValueError('unadmitted assignment '+op)
  return [bnd(f.slot(d),q)]
 def cond(op,x,y):
  t=f.scalar_type(x)or f.scalar_type(y)
  if t in ptrs:
   need(op in ('eq_expr','ne_expr')and y=='0','pointer nullness only');return prim(M.CMP[op],val(x,t),v(-1))
  need(t in (U32,U64,I32),'typed scalar condition');return M.S.cmp(M.CMP[op],val(x,t),val(y,t))
 def call(n,d,arg):
  calls.append({'callee':n,'actual_args':arg,'result':d})
  if n=='memchr':
   need(not root and len(arg)==3 and arg[1]=='0'and f.typeof(d)==OPAQUE,'actual admitted memchr zero-byte probe')
   need(a['orig'][arg[0]][1]=='field_read__BindCArg__data' and a['orig'][arg[2]][1]=='field_read__BindCArg__size','exact same actual input buffer/length')
   uses=[y for rr in B.values()for y in rr if y[0]=='branch'and d in y[2:4]]
   need(len(uses)==1 and uses[0][1:4]==('eq_expr',d,'0'),'actual result observed only as nullness')
   # Exact memchr(...,0,n) nullness semantic adapter; no host call/pointer result.
   return [bnd('search_i',v(0)),bnd('search_found',v(False)),{'op':'activate','mode':'keep','cond':prim('and',prim('lt',ref('search_i'),cast(val(arg[2],U64),M.I64,'checked')),prim('not',ref('search_found'))),'body':[bnd('search_found',prim('eq',prim('get',data,ref('search_i')),lit(U8,0))),bnd('search_i',prim('add',ref('search_i'),v(1)))]},bnd(f.slot(d),prim('select',ref('search_found'),v(0),v(-1)))]
  g=targets[n];need(g.pkg==f.pkg and f.typeof(d)==I32 and g.returns==I32 and n!=f.name,'actual static call target')
  if n=='utf8':
   need(not root and len(arg)==2 and a['orig'][arg[0]][1]=='field_read__BindCArg__data' and a['orig'][arg[1]][1]=='field_read__BindCArg__size','actual same readonly input span+length')
   q={'op':'call','target':g.defid,'args':[{'port':g.port(g.params[0][0]),'value':data}]}
   return [bnd(f.slot(d),q)]
  need(root and arg[0]in offs and n in ('valid_sql','params_decode'),'exact scoped root direct call')
  inp=as_arg(argrec(ref(f.slot(arg[0]))));qa=[{'port':g.port('a'),'value':inp}]
  if n=='valid_sql':
   need(len(arg)==1,'readonly call arity');return [bnd(f.slot(d),{'op':'call','target':g.defid,'args':qa})]
  need(len(arg)==2 and f.paramof(arg[1])=='p'and f.typeof(arg[1])==STATE,'actual disjoint caller-owned Params state formal')
  qa.append({'port':g.port('x'),'value':ref('current_params')})
  return [bnd('returned_params',{'op':'call','target':g.defid,'args':qa}),bnd('current_params',gt(ref('returned_params'),'state')),bnd(f.slot(d),gt(ref('returned_params'),'status'))]
 def go(b,n):return [bnd('state_predecessor',v(b)),bnd('state_pc',v(n))]
 def result(x):return rec(status=x,state=ref('current_params'))if root else x
 blocks=[]
 for b,rr in B.items():
  stm=[];phis=[x for x in rr if x[0]=='phi']
  for prior in sorted(a['pred'][b])if phis else []:stm.append(iff(prim('eq',ref('state_predecessor'),v(prior)),[bnd('phi_'+f.slot(x[1]),val(dict(x[2])[prior],f.typeof(x[1])))for x in phis]))
  stm.extend(bnd(f.slot(x[1]),ref('phi_'+f.slot(x[1])))for x in phis)
  for x in rr:
   op=x[0]
   if op=='phi':continue
   if op=='assign':stm.extend(assign(*x[1:]))
   elif op=='branch':stm.append(iff(cond(*x[1:4]),go(b,x[4]),go(b,x[5])))
   elif op=='goto':stm.extend(go(b,x[1]))
   elif op=='call':stm.extend(call(*x[1:]))
   elif op=='return':stm.append(end(result(val(x[1],I32))))
   else:raise ValueError('unsupported actual CFG statement '+op)
  blocks.append(iff(prim('eq',ref('state_selection'),v(b)),stm))
 body.append(loop([bnd('state_selection',ref('state_pc'))]+blocks));body.append(end(result(lit(I32,0))))
 need(read==[o+'.'+k for o,k in proof['field_reads']],'every compiler field access emitted exactly once')
 types={'a':ac,'n':T(U64),'r':rt,'kind':T(U32),'p':st}if root else{'a':atype}
 ret={'record':{'status':T(I32),'state':st}}if root else T(I32)
 return {'params':{f.port(n):types[n]for n,_ in f.params},'returns':ret,'body':body},{**proof,'all_original_ssa_uses_dominated':True,'parallel_phi':True,'actual_call_mapping':calls,'actual_array_offset_indices':offs,'complete_return_state':root,'no_pointer_escape':True,'cfg_blocks':len(B),'arg_count_domain':3 if root else 1,'untested_source_candidate':True}
def main():
 phase,public,addon,out=map(lambda x:P(x).absolute(),sys.argv[1:])
 need(not out.exists(),'new detached source output only')
 # Portable wrapper freshly generates local metadata; this path is new,
 # source-reviewed only, and not the original actual frozen run.
 need(not sys.flags.optimize,'ordinary non-optimized Python only')
 portable=load(P(__file__).resolve().parent/'portable_inputs.py','portable_inputs','89a19054b42b162555b58f356a5a8ff6ae16df962bb2d45d8388119ae57363ef')
 meta,shape,manifest_sha=portable.verify(phase,public,addon)
 L=load(addon/'gcc_structured_layout.py','gcc_structured_layout','6a6316dfe6ea4c0e2b0d25414187881e2f5319d87432483009ad68973f6fd608')
 R=load(public/'v24/bind-v131-fixed-repo-readonly-codec/readonly_codec_lowerer.py','readonly_codec_calls_v2','2ba14743e91b99217a83472e561e6a60c38d0dd337df44697eb26de279fb9042')
 S=load(addon/'structured_ssa.py','exact_structured_ssa','627b0a2e47b0ba4b03d7477b4d9d8b2d81347e4a5c94c6d0f56a5f2a28fb672a');need(S.L is L and S.R is R,'exact old helpers')
 M,O=R.load_helpers(public);raw=(phase/'compile/provider.c.005t.original').read_text();ssa=(phase/'compile/provider.c.022t.ssa').read_text()
 leaves,lp=R.selected_funcs(M,raw,ssa,'BindProvider','SqliteCodec',['le','utf8'])
 defs={};proof={}
 for n,bound in [('le',8),('utf8',4096)]:
  g=leaves[n];fn,d=R.lower(M,O,g,bound);defs[g.defid]=fn;proof[n]=d
 layout=L.audit(L.sections(raw,'params_decode',True),L.sections(ssa,'params_decode',False));rs=R.compiler_sections(raw,True)['params_decode'];ss=R.compiler_sections(ssa,False)['params_decode']
 f,a,_=S.projection(M,rs,ss,layout,'BindProvider','SqliteCodec');rawp=S.raw_memcmp_proof(rs);inv=S.loop_invariants(f,a)
 fn,d=S.emit(M,f,a,layout,leaves);d.update(raw_memcmp_proof=rawp,loop_invariants=inv);defs[f.defid]=fn;proof[f.name]=d;targets={**leaves,f.name:f}
 for n in ['valid_sql','statement_args']:
  g,b,p=projection(M,R,n,raw,ssa,meta,L)
  # Exact current official CFG admission: phase1 recorded genuine structure;
  # verify actual parser predecessor/dominance for all instructions. Unknown shape refused by pinned raw+SSA identity.
  need(len(g.blocks)==shape['functions'][n]['gcc_ssa_blocks'],'exact actual CFG count')
  need([x[1]for rr in g.blocks.values()for x in rr if x[0]=='call']==shape['functions'][n]['gcc_and_clang_call_sequence'],'exact AST+SSA call ordering')
  if n=='valid_sql':
   need({2,3,4,5}<=b['dom'][6]and 6 in b['dom'][7],'actual bounded nonnull guard before memchr and utf8')
  else:need(set(range(2,11))<=b['dom'][11]and 11 in b['dom'][12],'actual all frame validation and valid_sql before params')
  fn,d=emit(M,g,b,targets,defs,f.defid,p);defs[g.defid]=fn;proof[n]=d;targets[n]=g
 root=targets['statement_args'];need(len(defs)==5 and len({g.defid for g in targets.values()})==5,'five real unique closed function identities')
 wire={'schema':'bind-standard-bundle-v0.1','entry':{'package':root.pkg,'version':'1','def':root.defid},'packages':[{'id':root.pkg,'version':'1','exports':[root.defid],'defs':defs}],'types':{},'role_scope':[]}
 # Record actual source-derived call graph: no extra invented definitions.
 def walk(x):
  if type(x)is dict:
   if x.get('op')=='call':yield x['target']
   for v in x.values():yield from walk(v)
  elif type(x)is list:
   for v in x:yield from walk(v)
 edges={n:list(walk(defs[g.defid]))for n,g in targets.items()}
 need(edges['statement_args']==[targets['valid_sql'].defid,f.defid] and edges['valid_sql']==[leaves['utf8'].defid] and edges['params_decode']==[leaves['le'].defid]*3+[leaves['utf8'].defid] and not edges['le']and not edges['utf8'],'exact closed source-derived calls (no host memchr/memcmp, only explicit semantic adapters)')
 out.mkdir();(out/'wire.json').open('xb').write(can(wire));(out/'proof.json').open('xb').write(can({'local_compiler_manifest_sha256':manifest_sha,'semantic_proofs':proof,'actual_call_defids':edges,'formal_ports':{n:{k:g.port(k)for k,_ in g.params}for n,g in targets.items()},'root':root.defid,'package':root.pkg,'scope':'unchecked source graph only, runtime not yet tested, pre-admission fixed valid nonaliasing metadata domain and 4096 each byte span, no arbitrary C pointers/host'}))
 need(H(out/'wire.json')=='daa987943c303dfe242e7da765b2a8593cd79f0cf4ccb298b0122f35be3fd1a5','exact historic unchecked wire differs; retain new draft for review')
 print('static unchecked wire',H(out/'wire.json'),H(out/'proof.json'))
if __name__=='__main__':main()
