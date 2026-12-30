"""Narrow natural C projection of a current ordinary readonly-span graph.
No original C body or original compiler dump read/used by this emitter.
Only exact original import graph + origin identity and actual current graph
with same structure/typed numeric literals, under original defined domain.
"""
import argparse,copy,hashlib,json,os,re,stat,pathlib,sys,subprocess
P=pathlib.Path
U32={'kind':'int','bits':32,'signed':False};U64={'kind':'int','bits':64,'signed':False};I64={'kind':'int','bits':64,'signed':True};U8={'kind':'int','bits':8,'signed':False};SPAN={'list':U8}
IDENT=re.compile(r'[A-Za-z_][A-Za-z0-9_]*\Z');HEX=re.compile(r'[0-9a-f]+\Z')
# Initial actual-scope admission is explicitly independently reviewed V153
# authored graph/origin. Generic projection logic below is not an authority
# for a caller's self-asserted origin proof or arbitrary changed literal.
REVIEWED_ORIGINAL='b628cd502d150a5cd1f9ee9a8b19e295b496280ac9ee2b472e035811f448a3f7'
REVIEWED_ORIGIN='226b025aba9b8728c40af3731bee4c4ccfa627623dd5f2234b57caf36a1afc85'
REVIEWED_EDIT='b3341b67f2b0a1ba850018434030675e3e4a42825146207f15d7524dc57d2373'
REVIEWED_CLI='5e40b9e4f93ef6ba10f4f685d9e5c8a3321e8842a9fe69403b06d372f0446bc7'
ORIGINAL_IR='cbeaec34780590debabfc3be61a9d524257286152f04a136ad2c3875213d02bb'
ORIGINAL_TRANSPORT='8735a6f4f798ef25457f777621728da1f495fbd71ce731a4849138d08085e7b7'
ORIGINAL_RESOLVED='e461087888697bea29dda209c4e90adc3d8115e0f94102c254e1565877aa7709'
CORE='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
BORROWED5={'borrowed5_admission.py':'9532cf8bf39e1a4d45553a3b51da4414a94ca35d471b2cad0b34c2909754f990','borrowed5_source_admission.py':'2adfa8d034e5a1b30ecef9572bdeb995e6250fb2be4c7935f600c69cee922bae'}
ORIGIN_FIELDS={'actual_compiler_access_extents','actual_raw_type_proof','actual_standard_preflight','all_uses_dominated','authority_created','byte_loads','canonical_port_ids','cc1_sha256','cfg_blocks','cfg_edges','compiler_pointer_origins','def_id','derived_length_from','explicit_lifetime_precondition','gcc_sha256','manifest_raw_sha256','native_compiled','no_stores_calls_global_volatile_or_escape','original_closure_member_sha256','original_parameter_order','original_raw_ast_sha256','original_ssa_sha256','parallel_phi','pointer_additions','pointer_copies','port_names','raw_address_exposed','readonly_contract','registry_sha256','schema','scope','source_candidate_sha256','source_raw_sha256','source_symbol'}
CHECK_CORE_FIELDS={'admission_profile','checked_ir_raw_sha256','checked_ir_serializable','checked_ir_sha256','effect_mask','entry','exits','functions','identity_profile','independent_transport_verified','input_raw_sha256','input_schema','may_pause','mode','ok','ports','requested_mode','requires_atomic','resolved_graph_sha256','returns','returns_canonical_scalar_type','revision','revision_scope','source_kind','source_schema','source_sha256','status','steps','type_params'}
def need(x,m):
 if not x:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def unique(rows):
 d={}
 for k,v in rows:need(k not in d,'duplicate JSON key');d[k]=v
 return d
def exact(x,keys):need(type(x)is dict and set(x)==set(keys),'unexpected exact graph shape')
def capture(p,cap=4*1024*1024):
 need(p.is_absolute()and p.resolve()==p,'exact local path')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
 try:
  st=os.fstat(fd);need(stat.S_ISREG(st.st_mode)and 0<=st.st_size<=cap,'bounded ordinary file')
  with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(cap+1)
  ident=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
  need(len(b)==st.st_size and ident(st)==ident(os.fstat(fd))==ident(p.lstat())and p.resolve()==p,'source identity changed')
  return b,ident(st)
 finally:os.close(fd)
def ref(n):return {'op':'ref','id':n}
def v(n):return {'op':'const','value':n}
def cast(x,t,mode):return {'op':'cast_int','to':t,'mode':mode,'value':x}
def prim(n,*a):return {'op':'prim','name':n,'args':list(a)}
def bind(n,x):return {'op':'bind','target':n,'value':x}
def act(cond,body):return {'op':'activate','mode':'once','cond':cond,'body':body}
def lit(t,n):return {'op':'const_int','type':t,'bits_hex':format(n,'0'+str(t['bits']//4)+'x')}
def number(x):
 exact(x,('op','value'));need(x['op']=='const'and type(x['value'])is int and 0<=x['value']<2**63,'bounded synthetic CFG numeric label');return x['value']
def typed_literal(x):
 exact(x,('op','type','bits_hex'));t=x['type'];need(x['op']=='const_int'and (can(t)==can(U32)or can(t)==can(U64))and type(x['bits_hex'])is str and len(x['bits_hex'])==t['bits']//4 and HEX.fullmatch(x['bits_hex']),'exact unsigned typed literal')
 return (32 if t['bits']==32 else 64,int(x['bits_hex'],16))
def stable_slot(defid,n):return 'ssa_'+sha((defid+'|compiler-local|'+n).encode())[:32]

def compare_literal_edit(old,new):
 """Only typed unsigned constants within actual body can change; no guessed
 stable node or foreign CFG identity. Explicit old exact source is witness,
 not C business input. The emitter always traverses current values.
 """
 changed=[]
 def rec(a,b,path):
  if can(a)==can(b):return
  if type(a)is dict and type(b)is dict and a.get('op')==b.get('op')=='const_int':
   x,n=typed_literal(a);y,m=typed_literal(b)
   need(x==y and n!=m and 'body'in path,'only same-width unsigned body literal edit')
   changed.append({'path':path,'before':a,'after':b});return
  need(type(a)is type(b),'current canonical graph type/shape changed')
  if type(a)is dict:
   need(set(a)==set(b),'current canonical graph fields changed')
   for k in a:rec(a[k],b[k],path+[k])
  elif type(a)is list:
   need(len(a)==len(b),'current canonical graph array changed')
   for i,(x,y) in enumerate(zip(a,b)):rec(x,y,path+[i])
  else:raise ValueError('current graph changed outside explicit typed literal')
 rec(old,new,[]);need(len(changed)<=16,'bounded literal edits only');return changed

def validate_origin(origin,original_raw):
 exact(origin,ORIGIN_FIELDS)
 need(sha(can(origin))==REVIEWED_ORIGIN and sha(original_raw)==REVIEWED_ORIGINAL and origin['source_candidate_sha256']==REVIEWED_ORIGINAL,'independently reviewed exact actual origin and original candidate required')
 need(all(origin[k] is True for k in ('all_uses_dominated','parallel_phi','no_stores_calls_global_volatile_or_escape'))and all(origin[k] is False for k in ('authority_created','native_compiled','raw_address_exposed')),'exact original typed SSA proof and no authority/effect required')
 need(type(origin['cfg_blocks'])is int and 1<=origin['cfg_blocks']<=32 and type(origin['cfg_edges'])is int and 0<=origin['cfg_edges']<=64,'exact original CFG sizes')
 need(all(type(origin[k])is str and len(origin[k])==64 and HEX.fullmatch(origin[k])for k in ('original_raw_ast_sha256','original_ssa_sha256','source_raw_sha256','manifest_raw_sha256','registry_sha256','gcc_sha256','cc1_sha256')),'exact original compiler evidence digests')
 actual=origin['actual_standard_preflight'];c=actual['core'];exact(c,CHECK_CORE_FIELDS)
 need(actual['ok'] is True and actual['status']=='standard_source_checked_not_business_accepted' and actual['business_accepted'] is False and actual['workspace_created'] is False and actual['program']['source_sha256']==REVIEWED_ORIGINAL and actual['transport_source_sha256']==ORIGINAL_TRANSPORT and actual['engine']['sha256']==CORE,'exact independently reviewed real original preflight source & core')
 need(c['ok'] is True and c['status']=='checked' and c['admission_profile']=='source_checked_then_independently_verified_v5'and c['checked_ir_serializable'] is True and c['independent_transport_verified'] is True and c['checked_ir_sha256']==ORIGINAL_IR and c['source_sha256']==c['input_raw_sha256']==ORIGINAL_TRANSPORT and c['resolved_graph_sha256']==ORIGINAL_RESOLVED and c['entry']==origin['def_id'] and type(c['effect_mask'])is int and c['effect_mask']==0 and c['requires_atomic'] is False and c['may_pause'] is False and type(c['functions'])is int and c['functions']==1 and c['type_params']==[] and can(c['returns'])==can(U32),'exact reviewed original independent checked IR, signature and pure effect proof')

def checked_pair(root,cli,helper,oldpath,newpath,origin,watch):
 root=root.absolute();cli=cli.absolute();helper=helper.absolute()
 need(root.resolve()==root and cli.parent.parent==root and cli.name=='bind'and cli.resolve()==cli and helper.resolve()==helper,'exact reviewed installed toolchain/helper roots')
 def lock(q,h,cap):
  r=capture(q,cap);need(sha(r[0])==h,'exact reviewed checker/helper dependency differs')
  if q in watch:need(watch[q]==r,'reviewed dependency identity changed')
  watch[q]=r
 lock(cli,REVIEWED_CLI,8*1024*1024);lock(root/'bind-v37-flow-fix/bind-core-flow-fix',CORE,8*1024*1024)
 for n,h in BORROWED5.items():lock(helper/n,h,1024*1024)
 sys.path.insert(0,str(helper))
 import borrowed5_source_admission as a,borrowed5_admission as b
 need(P(a.__file__).absolute()==helper/'borrowed5_source_admission.py' and P(b.__file__).absolute()==helper/'borrowed5_admission.py','exact dispatched reviewed checker modules')
 # Same actual public original check, followed by fresh original translate +
 # independently checked IR and full readonly5 admission in the existing
 # helper. All old/current source checked before any foreign text output.
 z=subprocess.run([str(cli),'check','--standard','bind-0.1','--source',str(oldpath)],capture_output=True,timeout=60)
 need(z.returncode==0 and not z.stderr and len(z.stdout)<=4*1024*1024 and can(json.loads(z.stdout,object_pairs_hook=unique))==can(origin['actual_standard_preflight']),'actual original preflight differs from independently reviewed origin receipt')
 oldraw,op=a.prepare(root,cli,oldpath,REVIEWED_ORIGINAL);newsha=sha(watch[newpath][0]);newraw,np=a.prepare(root,cli,newpath,newsha)
 need(sha(oldraw)==ORIGINAL_IR,'actual original lower/translate/independent check-ir differs')
 need(op['checked_ir_sha256']==ORIGINAL_IR and np['checked_ir_sha256']==sha(newraw) and op['source_sha256']==REVIEWED_ORIGINAL and np['source_sha256']==newsha and op['function_id']==np['function_id']==origin['def_id'] and can(op['ports_by_stable_id'])==can(np['ports_by_stable_id']) and op['current_preflight_business_accepted'] is False and np['current_preflight_business_accepted'] is False,'exact actual original/current checked signature and source identity')
 need({z['port_id'] for z in np['ports_by_stable_id']}==set(origin['canonical_port_ids'].values()),'exact actual stable checked PortIDs')
 return {'old_checked_ir_sha256':ORIGINAL_IR,'current_checked_ir_sha256':sha(newraw),'actual_original_preflight_exact':True,'actual_old_and_current_independent_ir_admission':True}

class Projection:
 def __init__(self,g,origin):
  self.g=g;self.origin=origin
  need(g.get('schema')=='bind-standard-bundle-v0.1'and g.get('port_encoding')=='direct-static-v1'and g.get('types')=={} and g.get('role_scope')==[] and g.get('retired_fields')=={} and g.get('retired_ports')=={} and len(g['packages'])==1,'exact ordinary root envelope')
  e=g['entry'];p=g['packages'][0];need(e['package']==p['id']and e['version']==p['version']and set(p['defs'])=={e['def']} and p['exports']==[e['def']],'exact one official imported root')
  self.defid=e['def'];self.fn=p['defs'][e['def']]
  need(origin.get('schema')=='bind-c-gcc14-readonly-span-candidate-v1' and origin.get('def_id')==e['package']+'@'+e['version']+'::'+e['def'] and origin.get('authority_created')is False,'exact imported source origin coordinate')
  self.symbol=origin['source_symbol'];need(type(self.symbol)is str and IDENT.fullmatch(self.symbol),'original safe C symbol name')
  c=origin['readonly_contract'];exact(c,('table','data','length','seed','table_extent','max_data_length'))
  self.table,self.data,self.length,self.seed=[c[k]for k in ('table','data','length','seed')]
  names=[self.table,self.data,self.length,self.seed]
  need(all(type(n)is str and IDENT.fullmatch(n)for n in names)and len(set(names))==4 and self.symbol not in names and c['table_extent']==256 and type(c['table_extent'])is int and c['max_data_length']==4096 and type(c['max_data_length'])is int and origin['original_parameter_order']==names,'exact explicit original C parameter/order/extent')
  q=origin['canonical_port_ids'];need(type(q)is dict and set(q)=={self.table,self.data,self.seed} and len(set(q.values()))==3,'exact stable C port map')
  self.port_to_name={x:n for n,x in q.items()};self.spanports={q[self.table],q[self.data]};self.seedport=q[self.seed]
  self.pt=q;ports=self.fn['ports'];need(set(ports)==set(q.values())and can(self.fn['returns'])==can(U32),'exact current stable graph ports and return type')
  for name,pid in q.items():
   need(ports[pid]['abi_name']==origin['port_names'][name] and can(ports[pid]['type'])==can(U32 if name==self.seed else SPAN),'current actual checked stable C ABI identity differs')
  self.origins={}
  for n,b in origin['compiler_pointer_origins'].items():
   need(type(n)is str and b in (self.table,self.data),'invalid original readonly origin metadata')
   k=stable_slot(self.defid,n);need(k not in self.origins,'duplicate SSA stable pointer identity');self.origins[k]=b
  self.locals={};self.var={};self.lines=[];self.blocks={};self.count=0
  self.prefix='bindv'
  while any(x.startswith(self.prefix)for x in names+[self.symbol]):self.prefix+='x'
 def parse(self):
  body=self.fn['body'];need(type(body)is list and 8<=len(body)<=128,'bounded original source layout')
  need(can(body[:4])==can([bind('state_pc',v(2)),bind('state_predecessor',v(0)),bind('state_selection',v(0)),bind('bounds_reject',lit(U32,0))]),'exact existing CFG initial state')
  tablepid=self.pt[self.table];datapid=self.pt[self.data]
  for i,p,n,k in ((4,tablepid,256,'ne'),(5,datapid,4096,'gt')):
   guard=act(prim(k,prim('len',ref(p)),v(n)),[self.bad(p)])
   need(can(body[i])==can(guard),'exact original span contract guard')
  for row in body[6:-2]:
   exact(row,('op','target','value'));n=row['target'];need(row['op']=='bind'and re.fullmatch(r'(?:phi_)?ssa_[0-9a-f]{32}',n)and n not in self.locals,'exact compiler-local initial slot')
   base=n.removeprefix('phi_')
   if base in self.origins:
    need(can(row['value'])==can(v(0)),'exact original offset initialization');t='ptr';self.origins[n]=self.origins[base]
   else:
    t,z=typed_literal(row['value']);need(z==0,'synthetic SSA zero only')
   self.locals[n]=t;self.var[n]=self.prefix+str(len(self.var))
  need(all(k in self.locals for k in self.origins),'exact original pointer origins in graph')
  loop=body[-2];exact(loop,('op','mode','cond','body'));need(loop['op']=='activate'and loop['mode']=='keep'and can(loop['cond'])==can(v(True))and can(loop['body'][0])==can(bind('state_selection',ref('state_pc')))and can(body[-1])==can({'op':'end','value':lit(U32,0)}),'exact existing checked state dispatch and fallback')
  for b in loop['body'][1:]:
   exact(b,('op','mode','cond','body'));need(b['op']=='activate'and b['mode']=='once','original dispatch block')
   k=self.compare_pattern(b['cond'],'state_selection');need(k not in self.blocks,'duplicate CFG block')
   self.blocks[k]=self.block(k,b['body'])
  need(2 in self.blocks and len(self.blocks)<=32 and len(self.blocks)==self.origin['cfg_blocks'] and sum(len(set(b['targets']))for b in self.blocks.values())==self.origin['cfg_edges'],'exact original CFG block/edge proof')
  # Validate all successors and exact unique phi predecessor sets.
  pred={n:set()for n in self.blocks}
  for k,b in self.blocks.items():
   for t in b['targets']:need(t in self.blocks,'outside graph dispatch target');pred[t].add(k)
  need(not pred[2],'entry backedge outside structured projection')
  for k,b in self.blocks.items():
   if b['phi']:need(set(b['phi'])==pred[k],'exact explicit phi predecessor coverage')
 def bad(self,p):return bind('bounds_reject',cast(prim('get',ref(p),prim('len',ref(p))),U32,'checked'))
 def compare_pattern(self,cond,name):
  exact(cond,('op','name','args'));need(cond['op']=='prim'and cond['name']=='eq'and type(cond['args'])is list and len(cond['args'])==2 and can(cond['args'][0])==can(ref(name)),'exact original dispatcher predicate')
  return number(cond['args'][1])
 def transfer(self,k,rows):
  need(type(rows)is list and len(rows)==2 and can(rows[0])==can(bind('state_predecessor',v(k))),'exact stable predecessor update')
  exact(rows[1],('op','target','value'));need(rows[1]['op']=='bind'and rows[1]['target']=='state_pc','exact control transfer')
  return number(rows[1]['value'])
 def block(self,k,rows):
  need(type(rows)is list and rows,'actual nonempty block')
  rows=list(rows);phi={};copies=[]
  while rows and rows[0].get('op')=='activate' and rows[0].get('cond',{}).get('args',[None])[0]==ref('state_predecessor'):
   x=rows.pop(0);exact(x,('op','mode','cond','body'));need(x['mode']=='once','explicit phi condition')
   prior=self.compare_pattern(x['cond'],'state_predecessor');need(prior not in phi and x['body'],'unique phi predecessor')
   ps=[]
   for a in x['body']:
    exact(a,('op','target','value'));need(a['op']=='bind'and a['target'].startswith('phi_')and a['target']in self.locals,'explicit original parallel phi temporary')
    ps.append((a['target'],a['value']))
   need(len({n for n,z in ps})==len(ps),'duplicate phi temporary')
   phi[prior]=ps
  if phi:
   names=[n for n,z in next(iter(phi.values()))]
   need(all([n for n,z in z]==names for z in phi.values()),'same ordered parallel phi temp set')
   for n in names:
    d=n.removeprefix('phi_');need(d in self.locals and self.locals[d]==self.locals[n]and rows and can(rows.pop(0))==can(bind(d,ref(n))),'exact original parallel phi commit');copies.append((d,n))
  need(rows,'missing actual terminator')
  last=rows[-1]
  if last.get('op')=='end':
   exact(last,('op','value'));ops=rows[:-1];term=('return',last['value']);targets=[]
  elif last.get('op')=='activate' and 'else'in last:
   exact(last,('op','mode','cond','body','else'));need(last['mode']=='once','explicit CFG branch')
   t=self.transfer(k,last['body']);f=self.transfer(k,last['else']);need(t!=f,'ambiguous collapsed branch')
   ops=rows[:-1];term=('branch',last['cond'],t,f);targets=[t,f]
  else:
   t=self.transfer(k,rows[-2:]);ops=rows[:-2];term=('goto',t);targets=[t]
  return {'phi':phi,'copies':copies,'ops':ops,'term':term,'targets':targets}
 def val(self,z,expected=None):
  need(type(z)is dict,'exact expression object');op=z.get('op')
  if op=='const_int':
   t,n=typed_literal(z);out=str(n)+('u'if t==32 else'ul')
  elif op=='ref':
   exact(z,('op','id'));n=z['id']
   if n==self.seedport:t=32;out=self.seed
   else:
    need(n in self.locals and self.locals[n] in (32,64) and not n.startswith('phi_'),'non-scalar/unknown SSA expression ref');t=self.locals[n];out=self.var[n]
  elif op=='cast_int':
   exact(z,('op','to','mode','value'));t=32 if can(z['to'])==can(U32)else 64 if can(z['to'])==can(U64)else None;need(t is not None,'unsigned projected conversion only')
   x=z['value']
   if x.get('op')=='prim'and x.get('name')=='len':
    need(t==64 and z['mode']=='checked'and can(x)==can(prim('len',ref(self.pt[self.data]))),'exact one derived data length');out=self.length
   elif x.get('op')=='prim'and x.get('name')=='get':
    need(t==32 and z['mode']=='checked','exact immediately widened borrowed byte load')
    exact(x,('op','name','args'));need(type(x['args'])is list and len(x['args'])==2,'exact borrowed get operands')
    p,idx=x['args'];exact(p,('op','id'));pid=p['id'];need(p['op']=='ref'and pid in self.spanports,'actual readonly span reference')
    base=self.port_to_name[pid];ptr=self.pointer(idx,base)
    out='(unsigned int)*('+ptr+')'
   else:
    need(z['mode']=='wrap','only exact existing unsigned conversion');x,xt=self.val(x);out='('+('unsigned int'if t==32 else'unsigned long')+')('+x+')'
  elif op in ('int_binary','bit_binary'):
   exact(z,('op','operator','args')+ (('overflow',)if op=='int_binary'else()))
   if op=='int_binary':need(z['overflow']=='wrap' and z['operator'] in ('add','sub','mul','div','mod'),'exact original unsigned modular operator')
   else:need(z['operator']in ('and','or','xor'),'exact original unsigned bit op')
   need(type(z['args'])is list and len(z['args'])==2,'exact binary arity')
   a,t=self.val(z['args'][0]);b,u=self.val(z['args'][1]);need(t==u,'same unsigned operand width')
   sign={'add':'+','sub':'-','mul':'*','div':'/','mod':'%','and':'&','or':'|','xor':'^'}[z['operator']];out='('+a+' '+sign+' '+b+')'
  elif op=='bit_unary':
   exact(z,('op','operator','args'));need(z['operator']=='not'and type(z['args'])is list and len(z['args'])==1,'exact unsigned not')
   x,t=self.val(z['args'][0]);out='(~'+x+')'
  elif op=='shift':
   exact(z,('op','operator','count_policy','args'));need(z['operator']in ('shl','lshr')and z['count_policy']=='checked'and type(z['args'])is list and len(z['args'])==2,'exact original unsigned checked shift')
   a,t=self.val(z['args'][0]);b,u=self.val(z['args'][1]);need(u==32,'explicit checked count type')
   out='('+a+(' << 'if z['operator']=='shl'else ' >> ')+b+')'
  else:raise ValueError('unsupported graph value expression '+str(op))
  need(expected is None or t==expected,'actual scalar type disagreement in projection')
  return out,t
 def pointer(self,z,base):
  if can(z)==can(v(0)):return base
  exact(z,('op','id'));n=z['id'];need(z['op']=='ref'and n in self.locals and self.locals[n]=='ptr'and self.origins[n]==base and not n.startswith('phi_'),'exact same-origin graph pointer offset ref')
  return self.var[n]
 def expr_cond(self,c):
  exact(c,('op','operator','args'));need(c['op']=='int_compare' and c['operator'] in ('eq','ne','lt','le','gt','ge')and type(c['args'])is list and len(c['args'])==2,'exact unsigned CFG condition')
  x,t=self.val(c['args'][0]);y,u=self.val(c['args'][1]);need(t==u,'comparison types differ')
  return x+' '+{'eq':'==','ne':'!=','lt':'<','le':'<=','gt':'>','ge':'>='}[c['operator']]+' '+y
 def operations(self,ops):
  result=[];i=0
  while i<len(ops):
   x=ops[i];exact(x,('op','target','value'));need(x['op']=='bind'and x['target']in self.locals and not x['target'].startswith('phi_'),'unknown/non-SSA business bind')
   n,z=x['target'],x['value'];t=self.locals[n]
   if t=='ptr':
    b=self.origins[n]
    if z.get('op')=='prim'and z.get('name')=='add':
     exact(z,('op','name','args'));need(type(z['args'])is list and len(z['args'])==2,'exact checked pointer delta')
     prev,delta=z['args'];exact(delta,('op','to','mode','value'));need(delta['op']=='cast_int'and delta['mode']=='checked'and can(delta['to'])==can(I64),'exact original checked offset cast')
     d,_=self.val(delta['value'],64);base=self.pointer(prev,b);expr='('+base+' + '+d+')'
     guard=act(prim('gt',ref(n),prim('len',ref(self.pt[b]))),[self.bad(self.pt[b])])
     need(i+1<len(ops)and can(ops[i+1])==can(guard),'exact original forward one-past guard')
     # Omit only this known synthetic trap in C's defined-domain projection.
     i+=1
    else:expr=self.pointer(z,b)
   else:expr,t0=self.val(z,t)
   result.append(self.var[n]+' = '+expr+';');i+=1
  return result
 def edge(self,a,b):
  q=self.blocks[b];res=[]
  if not q['phi']:return res
  # Read all incoming expressions before updating original destinations.
  # C lexical assignments to fresh temp preserve exact parallel copy.
  need(a in q['phi'],'missing exact predecessor')
  for n,z in q['phi'][a]:
   t=self.locals[n]
   value=self.pointer(z,self.origins[n]) if t=='ptr' else self.val(z,t)[0]
   res.append(self.var[n]+' = '+value+';')
  res.extend(self.var[d]+' = '+self.var[t]+';'for d,t in q['copies'])
  return res
 def chain(self,start,stop):
  """Unique direct linear path up to stop or return; no guesses at loops."""
  k=start;seen=[];res=[]
  while k!=stop:
   need(k not in seen and k in self.blocks,'unstructured cycle/unknown CFG target')
   seen.append(k);b=self.blocks[k];res.extend(self.operations(b['ops']));t=b['term']
   if t[0]=='return':
    need(stop is None,'unexpected return before structured continuation')
    res.append('return '+self.val(t[1],32)[0]+';');return seen,res
   need(t[0]=='goto','additional branch outside narrow reducible shape')
   res.extend(self.edge(k,t[1]));k=t[1]
  return seen,res
 def trace(self,k,h):
  seen=set()
  while k!=h:
   need(k not in seen and k in self.blocks,'unstructured cycle');seen.add(k);t=self.blocks[k]['term']
   if t[0]=='return':return 'return'
   need(t[0]=='goto','additional branch outside narrow reducible shape');k=t[1]
  return 'header'
 def c_source(self):
  self.parse();branch=[k for k,b in self.blocks.items()if b['term'][0]=='branch']
  if not branch:
   seen,code=self.chain(2,None);need(set(seen)==set(self.blocks),'unreachable/unsupported path')
  else:
   need(len(branch)==1,'only a single natural-loop conditional head initially');h=branch[0];b=self.blocks[h];need(not b['ops'],'loop-header computation requires a separate exact structural lowering')
   _,cond,t,f=b['term'];ts=self.trace(t,h);fs=self.trace(f,h);need({ts,fs}=={'header','return'},'only a natural loop and terminal exit initially')
   cont,ex=(t,f)if ts=='header'else(f,t);test=self.expr_cond(cond)
   if ts!='header':test='!('+test+')'
   pre,code=self.chain(2,h);inside,loopcode=self.chain(cont,h);tail,tailcode=self.chain(ex,None)
   need(len(pre)+len(inside)+len(tail)+1==len(self.blocks)and set(pre+inside+tail+[h])==set(self.blocks),'exact structured natural loop node partition')
   code+=['while ('+test+') {']+['    '+z for z in self.edge(h,cont)+loopcode]+['}']+self.edge(h,ex)+tailcode
  decl=[]
  for n,t in self.locals.items():
   ctype='const unsigned char *'if t=='ptr'else 'unsigned int 'if t==32 else 'unsigned long '
   decl.append(ctype+self.var[n]+';')
  sig='unsigned int '+self.symbol+'(const unsigned char '+self.table+'[256], const unsigned char *'+self.data+', unsigned long '+self.length+', unsigned int '+self.seed+')'
  text=['/* Generated from the current Bind graph; C defined-domain projection.',' * LP64: table exactly 256 readable bytes, data length <=4096,',' * both valid initialized stable readonly; input overlap allowed.',' * All original pointer offsets and loads stay within their proved spans;',' * unsigned modular arithmetic; shifts/division must meet C defined domain.',' * Checked Bind traps remain in Bind; C output is not a status/fuel ABI.',' */',sig,'{']+['    '+z for z in decl]+['']+['    '+z for z in code]+['}','']
  return '\n'.join(text)

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('original','current','origin','output','kit','cli','borrowed5'):p.add_argument('--'+n,required=True,type=P)
 for n in ('expect-original-sha','expect-current-sha','expect-origin-sha'):p.add_argument('--'+n,required=True)
 a=p.parse_args()
 try:
  paths=[a.original.absolute(),a.current.absolute(),a.origin.absolute()];out=a.output.absolute()
  need(len(set(paths))==3 and out.parent.resolve()==out.parent and out.parent.is_dir()and not os.path.lexists(out),'distinct original/current exact input and fresh output')
  watched={q:capture(q)for q in paths}
  for q,h in zip(paths,(a.expect_original_sha,a.expect_current_sha,a.expect_origin_sha)):need(sha(watched[q][0])==h,'exact explicitly reviewed original/current/origin raw SHA differs')
  need(a.expect_original_sha==REVIEWED_ORIGINAL and a.expect_origin_sha==REVIEWED_ORIGIN and a.expect_current_sha in (REVIEWED_ORIGINAL,REVIEWED_EDIT),'initial independently reviewed exact old/original or one 33->35 synthetic candidate only')
  old,new,origin=[json.loads(watched[q][0],object_pairs_hook=unique)for q in paths]
  need(can(old)==watched[paths[0]][0]and can(new)==watched[paths[1]][0]and can(origin)==watched[paths[2]][0]and origin['source_candidate_sha256']==a.expect_original_sha,'exact original imported canonical authority/metadata')
  validate_origin(origin,watched[paths[0]][0])
  changes=compare_literal_edit(old,new)
  if a.expect_current_sha==REVIEWED_EDIT:
   need(len(changes)==1 and can(changes[0]['before'])==can(lit(U32,33))and can(changes[0]['after'])==can(lit(U32,35)),'exact independently reviewed one literal edit')
  else:need(not changes,'exact original graph unmodified')
  proof=checked_pair(a.kit,a.cli,a.borrowed5,paths[0],paths[1],origin,watched)
  proj=Projection(new,origin);text=proj.c_source().encode()
  need(all(capture(q,max(4*1024*1024,len(r[0])))==r for q,r in watched.items()),'original/current canonical/ABI/checker component identity changed')
  with out.open('xb')as f:f.write(text);f.flush();os.fsync(f.fileno())
  print(can({'ok':True,'source_sha256':a.expect_current_sha,'original_import_sha256':a.expect_original_sha,'origin_raw_sha256':a.expect_origin_sha,'c_source_sha256':sha(text),'projected_from_current_graph':True,'original_c_body_read':False,'explicit_same_typed_literal_changes':changes,'source_authority_modified':False,'abi_port_id_map':origin['canonical_port_ids'],'new_foreign_projection_not_accepted_authority':True,'checked_original_and_current':proof,'scope':'initial independently reviewed exact old or 33→35 own graph only; generic unsigned readonly no unreviewed input approval; C defined domain only'}).decode())
 except Exception as e:print(can({'ok':False,'error':str(e),'source_authority_modified':False}).decode());raise SystemExit(1)
if __name__=='__main__':main()
