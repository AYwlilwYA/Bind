"""Read-only compiler evidence type proof, not formal importer; never creates ProgramPin."""
import pathlib,re,json,sys,hashlib
P=pathlib.Path; inp=P(sys.argv[1]); out=P(sys.argv[2]); import memory_ssa as M
a=(inp/'sqlite_provider.ast').read_text(); s=(inp/'sqlite_provider.ssa').read_text()
def section(raw,name):return next(x for x in re.split(r'(?m)(?=^;; Function )',raw) if re.match(r';; Function '+name+r'\s*\(',x))
def raw_nodes(raw):return {int(m.group(1)):(m.group(2),m.group(3)) for m in re.finditer(r'(?m)^@(\d+)\s+(\w+)\s+([^\n]*(?:\n[ \t]+[^\n]*)*)',raw)}
def prop(n,k): 
 m=re.search(r'\b'+re.escape(k)+r'\s*:\s*(\S+)',n[1]);return m.group(1) if m else None
def edge(n,k):return int(prop(n,k)[1:])
def spelling(nodes,n):return prop(nodes[edge(n,'name')],'strg')
def integer(nodes,i):
 n=nodes[i];assert n[0]=='integer_type'
 canonical=nodes[edge(n,'unql')] if prop(n,'unql') else n
 width=int(prop(n,'prec')); signed=prop(n,'sign')
 assert width in (8,16,32,64) and signed in ('signed','unsigned')
 assert (prop(canonical,'prec'),prop(canonical,'sign'))==(str(width),signed)
 typedef=nodes[edge(n,'name')]; assert typedef[0]=='type_decl'
 td=nodes[edge(typedef,'type')]; assert td[0]=='integer_type' and (prop(td,'prec'),prop(td,'sign'))==(str(width),signed)
 return {'ast_type':i,'canonical':edge(n,'unql') if prop(n,'unql') else i,'spelling':spelling(nodes,typedef),'typedef_location':prop(typedef,'srcp'),'width':width,'signed':signed=='signed','qualifier':prop(n,'qual')}
def type_(nodes,i):
 n=nodes[i]
 if n[0]=='integer_type':return integer(nodes,i)
 assert n[0]=='pointer_type'
 p=integer(nodes,edge(n,'ptd'));assert prop(n,'algn')=='64' and p['width']==8 and not p['signed'] and p['qualifier']=='c'
 # AST const means no writes via this pointer; actual SSA independently checks stores.
 return {'ast_type':i,'pointer_bits':64,'pointee':p,'representation':'bounded readonly span (requires explicit range + lifetime contract)'}
def proof(name):
 raw=section(a,name);ss=section(s,name);ns=raw_nodes(raw);fn=[(i,n) for i,n in ns.items() if n[0]=='function_decl' and spelling(ns,n)==name and prop(n,'link')=='static'];assert len(fn)==1
 fid,f=fn[0];ft=ns[edge(f,'type')];assert ft[0]=='function_type'
 rt=type_(ns,edge(ft,'retn')); types=[];q=edge(ft,'prms')
 while q:
  n=ns[q];assert n[0]=='tree_list';tid=edge(n,'valu');tt=ns[tid]
  if tt[0]=='void_type':assert not prop(n,'chan');break
  t=type_(ns,tid);types.append(t);q=edge(n,'chan')
 args=[(i,n)for i,n in ns.items() if n[0]=='parm_decl' and edge(n,'scpe')==fid]
 assert len(types)==len(args)==2 and prop(ns[edge(f,'args')],'type')=='@'+str(types[0]['ast_type'])
 mapped=[]
 for t in types:
  matches=[n for i,n in args if edge(n,'type')==t['ast_type'] and edge(n,'argt')==t['ast_type']]
  assert len(matches)==1;mapped.append({'name':spelling(ns,matches[0]),**t})
 assert mapped[0]['pointee']['qualifier']=='c' and mapped[1]['spelling']=='size_t' and mapped[1]['width']==64 and not mapped[1]['signed']
 # Narrow opt-in alias diagnostics, covers exact compiler-proven names only; no public adapter admission.
 old=M.TYPES.copy();pat=M.TYPEPAT
 try:
  for t in [rt,mapped[1],mapped[0]['pointee']]:
   if t.get('spelling') not in old:M.TYPES[t['spelling']]=(t['width'],t['signed'])
  M.TYPES['const '+mapped[0]['pointee']['spelling']+' *']=M.RO
  M.TYPEPAT='(?:'+'|'.join(sorted(map(re.escape,M.TYPES),key=len,reverse=True))+')'
  lk=M.parse_linkage(raw);tp=M.official_type_proofs(raw)
  try:
   fs=M.parse_ssa('LocalProbe','sqlite',ss,lk,tp)
   assert len(fs)==1 and fs[0].link=='static'
   result='parse admitted with canonical aliases'; private={'root_scope':'static, not exported'}
   try:
    d,m=M.lower(fs[0],fs,{},False)
    if name=='le':
     # Synthetic Bind-only test harness; its root does not correspond to any original C symbol.
     # Generated actual private body is unchanged; only span construction and result extraction are authored.
     fn=fs[0];r=M.ref;v=M.v;P=M.prim
     call={'op':'call','target':{'package':fn.pkg,'version':'1','def':fn.defid},'args':[
      {'port':M.MEM_PORT,'value':M.lst(M.record(alive=v(True),bytes=r('bytes'),init=r('initialized')))},
      {'port':fn.port('p'),'value':M.pairptr(v(0),v(0))},
      {'port':fn.port('n'),'value':M.cast(P('len',r('bytes')),M.U64,'checked')}]}
     root=M.fn({'bytes':{'list':M.U8},'initialized':{'list':M.BOOL}},M.U64,[
      M.iff(P('or',P('gt',P('len',r('bytes')),v(8)),P('ne',P('len',r('bytes')),P('len',r('initialized')))),[M.end(M.bad(M.lit((64,False),0)))]),
      M.bind('result',call),M.end(M.get(r('result'),'value'))])
     g={'schema':'bind-bundle-v1','entry':{'package':fn.pkg,'version':'1','def':'test_only_span_harness'},'packages':[{'id':fn.pkg,'version':'1','exports':['test_only_span_harness'],'defs':{fn.defid:d,'test_only_span_harness':root}},M.make_helpers()]}
     (out.parent/'private-le-harness.json').write_bytes(M.can(g))
     # Separate scalar-only test fixture with N<=8 and 8 accessible bytes.
     # The original selected private function stays internal, exact unchanged graph body.
     names=['byte'+str(i)for i in range(8)]
     args={name:M.U8 for name in names};args['length']=M.U64
     call['args'][0]['value']=M.lst(M.record(alive=v(True),bytes=M.lst(*(r(name)for name in names)),init=M.lst(*(v(True)for _ in names))))
     call['args'][2]['value']=r('length')
     root2=M.fn(args,M.U64,[M.iff(M.S.cmp('gt',r('length'),M.lit((64,False),8)),[M.bind('bounds',M.mcall('bounds_failure')),M.end(M.lit((64,False),0))]),M.bind('result',call),M.end(M.get(r('result'),'value'))])
     g['packages'][0]['defs']['test_only_span_harness']=root2
     (out.parent/'private-le-scalar-fixture.json').write_bytes(M.can(g))

    private.update({'lower_private':'admitted without core/ABI check or span entry','actual_byte_loads':m['actual_byte_loads'],'actual_byte_stores':m['actual_byte_stores'],'actual_pointer_additions':m['actual_pointer_additions'],'actual_calls':m['actual_calls'],'cfg_blocks':m['cfg_blocks'],'actual_phi_nodes':m['actual_phi_nodes']})
   except Exception as e:private['lower_private']=type(e).__name__+': '+str(e)
   try:M.build('LocalProbe',[('sqlite',raw,ss)],name);raise RuntimeError('unexpected true root')
   except M.Refuse as e:private['original_external_entry_guard']=str(e)
  except M.Refuse as e:result=str(e);private={}
 finally:M.TYPES.clear();M.TYPES.update(old);M.TYPEPAT=pat
 return {'ast_section_sha256':hashlib.sha256(raw.encode()).hexdigest(),'ssa_section_sha256':hashlib.sha256(ss.encode()).hexdigest(),'static_decl':fid,'location':prop(f,'srcp'),'return':rt,'parameters':mapped,'diagnostic_parser_with_proven_aliases':result,'private_lower_diagnostic':private}
r={n:proof(n)for n in ('le','utf8')}
# In-memory corrupted compiler evidence controls only; synthetic raw not emitted or accepted as provenance.
ns=raw_nodes(section(a,'le')); checks=[]
for label,index,old,new in [('canonical-width-mismatch',16,'prec: 64','prec: 32'),('lost-pointee-const',44,'qual: c','qual: v'),('pointer-width-mismatch',31,'algn: 64','algn: 32')]:
 changed=dict(ns);kind,body=changed[index];assert old in body
 changed[index]=(kind,body.replace(old,new,1))
 try:type_(changed,7 if index==16 else 31)
 except AssertionError: checks.append({'control':label,'refused':True})
 else:raise RuntimeError('synthetic corrupted evidence admitted: '+label)
r['in_memory_corrupted_type_evidence_controls']=checks
out.write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n');print(json.dumps(r,ensure_ascii=False))
