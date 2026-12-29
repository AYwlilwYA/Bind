"""Closed const-data C projection over ordinary Bind source.
DataID is the actual ordinary defining DefID; only pure immutable finite
values whose storage address is unobservable. No new runtime/opcode/store.
"""
from __future__ import annotations
import copy,hashlib,importlib.util,os,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];BASE=ROOT/'bind-c-multitu-next/src/multitu.py'
BASE_SHA='a6bf4ab893a0deed30c040394f191c4f0242ac6e5de930aadef8f9c0f2e689bb'
def rawsha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if rawsha(BASE)!=BASE_SHA:raise ImportError('exact multi-TU scalar identity adapter required')
ss=importlib.util.spec_from_file_location('_c_const_data_base',BASE);old=importlib.util.module_from_spec(ss);ss.loader.exec_module(old)
b=old.b;Error=old.Error;need=old.need;canon=old.canon;sha=old.sha;parse=old.parse;read_project=old.read_project
from pycparser import c_ast,c_parser
GEN=old.GEN
MAP='bind-c-const-data-projection-v1';PROFILE='c-fixed32-const-data-multi'
I64={'kind':'int','bits':64,'signed':True};MAX_EXTENT=1024;INDEX='bx_const_index'
def number(n,t):
 if isinstance(n,c_ast.ID)and n.name in ('INT32_MIN','INT32_MAX','UINT32_MAX'):
  v={'INT32_MIN':b.LO,'INT32_MAX':b.HI,'UINT32_MAX':b.MASK}[n.name]
 elif isinstance(n,c_ast.Constant):
  _,v=b.number(n)
 elif isinstance(n,c_ast.UnaryOp)and n.op=='-'and isinstance(n.expr,c_ast.Constant):
  source,v=b.number(n.expr);need(source=='i32','E_UNSUPPORTED','negative unsigned initializer not in exact literal cut');v=-v
 else:raise Error('E_UNSUPPORTED','only closed integer literal static initializers')
 need((0<=v<=b.MASK if t=='u32' else b.LO<=v<=b.HI),'E_TYPE','initializer outside exact element type')
 return b.literal(t,v)
def const_decl(d,definition,where):
 need(d.quals==['const'] and d.storage in ([],['static'],['extern'])and not d.funcspec and not d.align and d.bitsize is None,'E_UNSUPPORTED','only nonvolatile immutable global const data; mutable/extern alias/effect unsupported',where)
 ty=d.type;extent=None
 if isinstance(ty,c_ast.ArrayDecl):
  need(not ty.dim_quals and isinstance(ty.dim,c_ast.Constant),'E_UNSUPPORTED','explicit fixed positive constant array extent',where)
  _,extent=b.number(ty.dim);need(0<extent<=MAX_EXTENT,'E_RESOURCE','array extent outside bounded constant profile',where);ty=ty.type
 need(isinstance(ty,c_ast.TypeDecl)and ty.quals==['const'],'E_UNSUPPORTED','no address/typedef/qualifier/aggregate data escape',where)
 z=copy.deepcopy(ty);z.quals=[];t=b.ast_type(z);need(t in b.INT,'E_UNSUPPORTED','exact i32/u32 immutable values only',where)
 value=None
 if definition:
  need(d.storage!=['extern']and d.init is not None,'E_UNSUPPORTED','definition needs one explicit initializer; extern initializer/tentative definition refused',where)
  if extent is None:value=number(d.init,t)
  else:
   need(isinstance(d.init,c_ast.InitList)and len(d.init.exprs)==extent,'E_UNSUPPORTED','every fixed array position explicitly initialized; no implicit fill/designators',where)
   value={'op':'list','items':[number(x,t)for x in d.init.exprs]}
 else:need(d.storage==['extern']and d.init is None,'E_UNSUPPORTED','only explicit extern declaration without initializer',where)
 return {'element_type':b.TYPES[t],'extent':extent},value
def walk_json(x,fn):
 if isinstance(x,list):return [walk_json(v,fn)for v in x]
 if isinstance(x,dict):
  z=fn(x)
  if z is not x:return z
  return {k:walk_json(v,fn)for k,v in x.items()}
 return x
def same(x,y):return canon(x)==canon(y)
def data_call(id):return {'op':'call','target':id,'args':[]}
class ConstDataProject(old.Project):
 def parse_all(self):
  self.helper_units={};self.data={};self.reads=[]
  for unit in sorted(self.units):
   ext,has_helpers=self.expand(unit);self.helper_units[unit]=has_helpers;visible={}
   for node in ext:
    isfn=isinstance(node,c_ast.FuncDef);d=node.decl if isfn else node
    loc=self.site(unit,d);where=str(loc)
    need(isinstance(d,c_ast.Decl)and d.name and d.name!='main'and not b.reserved_c_name(d.name)and d.name!=INDEX,'E_UNSUPPORTED','closed scalar definitions and explicit const data only',where)
    need(d.storage in ([],['extern'],['static']),'E_UNSUPPORTED','ordinary object/function linkage only',where)
    link='internal'if d.storage==['static']else'external';k=old.key(unit,d.name,link)
    need(d.name not in visible or visible[d.name]==k,'E_UNSUPPORTED','mixed internal and external linkage',where)
    visible[d.name]=k
    if isinstance(d.type,c_ast.FuncDecl):
     need(k not in self.data,'E_ABI','same linkage is both function and data',where)
     need(not(isfn and loc['path']in self.headers),'E_UNSUPPORTED','header function definitions not admitted',where)
     dc=copy.deepcopy(d);dc.storage=[];params,ret=b.signature(dc)
     sig={'params':[b.TYPES[t]for _,t in params],'returns':b.TYPES[ret]}
     rr=self.functions.setdefault(k,{'linkage':link,'symbol':d.name,'signature':sig,'definitions':[],'declarations':[]})
     need(rr['signature']==sig,'E_ABI','declaration and definition ordered scalar types differ: '+k,where)
     rr['declarations'].append({**loc,'role':'definition'if isfn else 'declaration','parameter_names':[n for n,_ in params]})
     if isfn:
      need(not rr['definitions'],'E_REF','multiple definitions of '+k,where)
      rr['definitions'].append({'unit':unit,'fn':node,'visible':dict(visible),'params':params,'returns':ret,'site':loc})
    else:
     need(not isfn and (k not in self.functions or k in self.data),'E_ABI','same linkage is both function and data',where)
     isdef=d.init is not None or d.storage!=['extern']
     shape,value=const_decl(d,isdef,where);need(not(isdef and loc['path']in self.headers),'E_UNSUPPORTED','data definitions in headers not admitted',where)
     rr=self.data.setdefault(k,{'shape':shape,'value':None,'definition':None,'declarations':[]})
     need(rr['shape']==shape,'E_ABI','data declaration/definition type or extent differs: '+k,where)
     rr['declarations'].append({**loc,'role':'definition'if isdef else 'declaration'})
     t=b.type_name(shape['element_type']);params=[]if shape['extent']is None else[(INDEX,'u32')]
     sig={'params':[b.TYPES[z]for _,z in params],'returns':b.TYPES[t]}
     fr=self.functions.setdefault(k,{'linkage':link,'symbol':d.name,'signature':sig,'definitions':[],'declarations':[]})
     fr['declarations'].append({**loc,'role':'definition'if isdef else 'declaration','parameter_names':[n for n,_ in params]})
     if isdef:
      need(rr['definition']is None and not fr['definitions'],'E_REF','multiple storage-owning definitions '+k,where)
      rr['definition']=loc;rr['value']=value
      # Temporary scalar signature scaffold only, erased before final
      # canonical source admission. No placeholder survives as a second data
      # definition or as a runtime out-of-bounds implementation.
      decl='void'if not params else 'uint32_t '+INDEX
      txt='typedef int int32_t; typedef unsigned int uint32_t; '+b.C_TYPES[t]+' '+d.name+'('+decl+'){ return '+('0u'if t=='u32'else '0')+'; }'
      f=c_parser.CParser().parse(txt).ext[-1]
      fr['definitions'].append({'unit':unit,'fn':f,'visible':dict(visible),'params':params,'returns':t,'site':loc})
  need(len(self.functions)<=512 and bool(self.data),'E_RESOURCE','bounded project with at least one const data definition required')
  for k,r in self.functions.items():need(len(r['definitions'])==1,'E_REF','no unique closed definition: '+k)
  need(old.get_entry(self.doc)in self.functions and old.get_entry(self.doc)not in self.data,'E_REF','ordinary entry function required')
  for k,r in self.functions.items():
   if k in self.data:continue
   d=r['definitions'][0];unit=d['unit'];visible=d['visible'];self.locals(k)
   def dk(n):return visible.get(n)if visible.get(n)in self.data else None
   def has_data(n):
    if isinstance(n,c_ast.ID):return dk(n.name)is not None
    return any(has_data(q)for _,q in n.children())if isinstance(n,c_ast.Node)else False
   def convert(n):
    if isinstance(n,c_ast.Assignment):need(not has_data(n.lvalue),'E_EFFECT','const data write/address mutation unsupported',str(self.site(unit,n)))
    if isinstance(n,c_ast.UnaryOp)and n.op in ('&','*','sizeof','_Alignof','++','--','p++','p--'):
     need(not has_data(n.expr),'E_UNSUPPORTED','address/size/effect observation of data unsupported',str(self.site(unit,n)))
    if isinstance(n,c_ast.ID)and dk(n.name):
     q=dk(n.name);need(self.data[q]['shape']['extent']is None,'E_UNSUPPORTED','array decay/address/whole-array observation not admitted',str(self.site(unit,n)))
     self.reads.append({'owner_key':k,'data_key':q,'site':self.site(unit,n),'kind':'scalar_immutable_read'})
     return c_ast.FuncCall(c_ast.ID(n.name,n.coord),None,n.coord)
    return n
   # FuncCall needs custom recursion, since c_ast.ID in its name is not a
   # value expression. It is freshly copied so transforms are single-pass.
   def rewrite(n):
    if n is None:return None
    if isinstance(n,c_ast.FuncCall):
     need(not isinstance(n.name,c_ast.ID)or not dk(n.name.name),'E_UNSUPPORTED','data is not a C callable',str(self.site(unit,n)))
     n.args=rewrite(n.args);return n
    if isinstance(n,c_ast.ArrayRef):
     need(isinstance(n.name,c_ast.ID)and dk(n.name.name)and self.data[dk(n.name.name)]['shape']['extent']is not None,'E_UNSUPPORTED','only direct indexed immutable array read',str(self.site(unit,n)))
     q=dk(n.name.name);self.reads.append({'owner_key':k,'data_key':q,'site':self.site(unit,n),'kind':'indexed_immutable_read'})
     return c_ast.FuncCall(c_ast.ID(n.name.name,n.coord),c_ast.ExprList([rewrite(n.subscript)],n.coord),n.coord)
    z=convert(n)
    if z is not n:return z
    for field in n.__slots__:
     if field in ('coord','__weakref__'):continue
     v=getattr(n,field)
     if isinstance(v,c_ast.Node):setattr(n,field,rewrite(v))
     elif isinstance(v,list):setattr(n,field,[rewrite(x)if isinstance(x,c_ast.Node)else x for x in v])
    return n
   d['fn'].body=rewrite(d['fn'].body)
 def source(self,prior=None):
  shapes={k:r['shape']for k,r in sorted(self.data.items())}
  if prior is not None:need(old.exact(prior,['schema','profile','scalar_projection','data_shapes','source_sha256'])and prior['schema']==MAP and prior['profile']==PROFILE and prior['data_shapes']==shapes,'E_MAP','const data ownership/type/fixed extent differs; explicit migration required')
  scalar,m,notes=super().convert(prior['scalar_projection']if prior else None)
  fmap=m['functions'];ids={fmap[k]['def_id']:k for k in shapes}
  for k,r in self.data.items():
   id=fmap[k]['def_id'];shape=shapes[k];ret=shape['element_type']if shape['extent']is None else {'list':shape['element_type']}
   scalar['defs'][id]={'params':{},'returns':ret,'body':[{'op':'end','value':copy.deepcopy(r['value'])}]}
  def forward(x):
   if x.get('op')=='call' and x.get('target')in ids:
    k=ids[x['target']];shape=shapes[k];id=x['target']
    if shape['extent']is None:
     need(x['args']==[],'E_PIN','scalar read signature changed');return data_call(id)
    port=fmap[k]['ports'][0]['id'];need(len(x['args'])==1 and x['args'][0]['port']==port,'E_PIN','indexed read signature changed')
    idx=walk_json(x['args'][0]['value'],forward)
    return {'op':'prim','name':'get','args':[data_call(id),{'op':'cast_int','to':I64,'mode':'checked','value':idx}]}
   return x
  for id,f in scalar['defs'].items():
   if id not in ids:f['body']=walk_json(f['body'],forward)
  scalar['schema']=1
  # The old scalar scaffold was independently checked by the real checker;
  # now check the FULL actual final ordinary graph (not merely reachable subset).
  full=b.actual_check(scalar);need(full.get('source_sha256')==sha(scalar)and full.get('effect_mask')==0,'E_PIN','actual ordinary full graph admission differs')
  bundle=wrap(scalar,m)
  check=b.actual_check(bundle);need(check.get('source_sha256')==sha(bundle)and check.get('effect_mask')==0,'E_PIN','actual bundle linkage/immutable root effect differs')
  im={'schema':MAP,'profile':PROFILE,'scalar_projection':m,'data_shapes':shapes,'source_sha256':sha(bundle)}
  # Do not present temporary scalar scaffold call ports as executable data
  # interface; actual source data objects have no parameters.
  notes={('scalar_scaffold_calls' if k=='actual_calls' else 'scalar_scaffold_definitions' if k=='definitions' else k):v for k,v in notes.items()}
  receipt={**notes,'schema':'bind-c-const-data-import-v1','program_sha256':sha(bundle),'scalar_scaffold_sha256':m['graph_sha256'],'actual_full_graph_sha256':sha(scalar),
      'actual_core_root_effect_mask':check['effect_mask'],'actual_checked_ir_serializable':check.get('checked_ir_serializable'),
      'data_objects':[{'data_id':qualified(m,k),'symbol':fmap[k]['symbol'],'owner_unit_id':fmap[k]['unit_id'],'visibility':fmap[k]['linkage'],'shape':shapes[k],'definition':r['definition'],'declarations':r['declarations']}for k,r in sorted(self.data.items())],
      'data_reads':[{**z,'owner_def_id':qualified(m,z['owner_key']),'data_id':qualified(m,z['data_key']),'effect':'pure immutable value read; indexed access may trap E_BOUNDS' if z['kind']=='indexed_immutable_read' else 'pure immutable value read','c_defined_domain_required':{'index_min':0,'index_max_exclusive':shapes[z['data_key']]['extent'],'proved':False} if z['kind']=='indexed_immutable_read' else None}for z in self.reads],
      'scalar_scaffold_relation_scope':'legacy normalized temporary scalar signature/check evidence only; actual executable data_reads are ordinary value reads',
      'authority_scope':'ordinary bundle single source; retained ABI/map is derived origin, no data value copies or workspace publication'}
  return bundle,im,receipt
def qualified(m,k):
 r=m['functions'][k];return pkg(m,r['unit_id'])+'@1::'+r['def_id']
def pkg(m,u):return m['project_id']+'.'+u
def qtarget(m,r):return {'package':pkg(m,r['unit_id']),'version':'1','def':r['def_id']}
def wrap(g,m):
 byid={v['def_id']:v for v in m['functions'].values()};need(set(byid)==set(g['defs']),'E_MAP','exact source definition identity set')
 packages=[]
 for u in m['unit_ids']:
  defs={};exports=[]
  for id,r in sorted(byid.items()):
   if r['unit_id']!=u:continue
   def wire(x):
    if x.get('op')=='call':
     target=byid[x['target']]
     if target['unit_id']!=u:
      need(target['linkage']=='external','E_REF','cross-module private definition')
      return {**x,'target':qtarget(m,target),'args':walk_json(x['args'],wire)}
    return x
   defs[id]=walk_json(g['defs'][id],wire)
   if r['linkage']=='external':exports.append(id)
  packages.append({'id':pkg(m,u),'version':'1','exports':exports,'modules':{u:{'defs':defs}}})
 return {'schema':'bind-bundle-v1','entry':qtarget(m,byid[g['entry']]),'packages':packages}
def import_project(path,prior=None):return ConstDataProject(path).source(prior)
def unwrap(bundle,m):
 byid={r['def_id']:r for r in m['functions'].values()}
 expected={pkg(m,u):u for u in m['unit_ids']}
 need(old.exact(bundle,['schema','entry','packages'])and bundle['schema']=='bind-bundle-v1'and isinstance(bundle['packages'],list),'E_MAP','exact ordinary const-data package source required')
 defs={};seen=set()
 for p in bundle['packages']:
  need(old.exact(p,['id','version','exports','modules'])and p['id']in expected and p['id']not in seen and p['version']=='1','E_MAP','project package coordinate unchanged')
  seen.add(p['id']);u=expected[p['id']]
  need(old.exact(p['modules'],[u])and old.exact(p['modules'][u],['defs']),'E_MAP','exact owning module')
  rows={id:r for id,r in byid.items()if r['unit_id']==u};body=p['modules'][u]['defs']
  need(set(body)==set(rows)and p['exports']==sorted(id for id,r in rows.items()if r['linkage']=='external'),'E_MAP','source ownership or C visibility changed')
  def unwire(x):
   if x.get('op')=='call':
    t=x['target']
    if isinstance(t,str):need(t in rows,'E_MAP','local stable target not in owner unit');id=t
    else:
     need(old.exact(t,['package','version','def'])and t['def']in byid,'E_MAP','invalid closed cross-package target')
     id=t['def'];r=byid[id];need(r['unit_id']!=u and r['linkage']=='external'and t==qtarget(m,r),'E_REF','cross-module data/function visibility or version mismatch')
    return {**x,'target':id,'args':walk_json(x['args'],unwire)}
   return x
  for id,f in body.items():defs[id]=walk_json(f,unwire)
 need(seen==set(expected),'E_MAP','missing source module')
 entry=m['functions'][m['entry']];need(bundle['entry']==qtarget(m,entry),'E_MAP','source entry differs')
 g={'schema':1,'entry':entry['def_id'],'defs':defs}
 need(same(bundle,wrap(g,m)),'E_MAP','package projection not lossless')
 return g
def literal_c(x,t):
 need(old.exact(x,['op','type','bits_hex'])and x['op']=='const_int'and x['type']==b.TYPES[t]and isinstance(x['bits_hex'],str)and len(x['bits_hex'])==8,'E_MAP','data value is not exact typed literal')
 v=int(x['bits_hex'],16);need(x['bits_hex']==f'{v:08x}'and 0<=v<=b.MASK,'E_MAP','noncanonical data literal')
 if t=='u32':return f'0x{v:08x}u'
 if v>b.HI:v-=1<<32
 return 'INT32_MIN'if v==b.LO else str(v)
def inverse(bundle,identity):
 need(old.exact(identity,['schema','profile','scalar_projection','data_shapes','source_sha256'])and identity['schema']==MAP and identity['profile']==PROFILE and identity['source_sha256']==sha(bundle),'E_STALE','exact current bundle/map identity required; stale map is not source authority')
 m=identity['scalar_projection'];shapes=identity['data_shapes'];need(isinstance(shapes,dict)and shapes and set(shapes)<=set(m['functions']),'E_MAP','invalid data identities')
 g=unwrap(bundle,m);data={};ids={m['functions'][k]['def_id']:k for k in shapes}
 for k,shape in shapes.items():
  row=m['functions'][k];id=row['def_id'];t=b.type_name(shape['element_type']);extent=shape['extent'];d=g['defs'][id]
  need(old.exact(shape,['element_type','extent'])and t in b.INT and (extent is None or type(extent)is int and 0<extent<=MAX_EXTENT),'E_MAP','closed immutable data shape required')
  ret=b.TYPES[t]if extent is None else {'list':b.TYPES[t]}
  need(old.exact(d,['params','returns','body'])and d['params']=={}and d['returns']==ret and len(d['body'])==1 and old.exact(d['body'][0],['op','value'])and d['body'][0]['op']=='end','E_MAP','data object is not exactly one zero-argument immutable value')
  v=d['body'][0]['value']
  if extent is None:render=literal_c(v,t)
  else:
   need(old.exact(v,['op','items'])and v['op']=='list'and len(v['items'])==extent,'E_MAP','fixed extent differs from actual literal')
   render='{'+', '.join(literal_c(z,t)for z in v['items'])+'}'
  need(row['returns']==b.TYPES[t]and (not row['ports']if extent is None else len(row['ports'])==1 and row['ports'][0]['type']==b.TYPES['u32']),'E_MAP','projection-only data access signature differs')
  data[k]={'type':b.C_TYPES[t],'extent':extent,'literal':render,'row':row}
  # Recover only projection scaffold, never a second data authority.
  g['defs'][id]={'params':{p['id']:p['type']for p in row['ports']},'returns':b.TYPES[t],'body':[{'op':'end','value':b.literal(t,0)}]}
 def reverse(x):
  if x.get('op')=='prim'and x.get('name')=='get' and len(x.get('args',[]))==2:
   a,i=x['args']
   if a.get('op')=='call' and a.get('target')in ids:
    id=a['target'];k=ids[id];r=data[k];need(r['extent']is not None and a==data_call(id)and old.exact(i,['op','to','mode','value'])and i['op']=='cast_int'and i['to']==I64 and i['mode']=='checked','E_MAP','only exact checked const array read projection')
    return {'op':'call','target':id,'args':[{'port':r['row']['ports'][0]['id'],'value':walk_json(i['value'],reverse)}]}
  if x.get('op')=='call'and x.get('target')in ids:
   k=ids[x['target']];need(data[k]['extent']is None and x==data_call(x['target']),'E_UNSUPPORTED','whole array/value/escape cannot become a C address or callable')
  return x
 for id,f in g['defs'].items():
  if id not in ids:f['body']=walk_json(f['body'],reverse)
 g['schema']=2;need(m['graph_sha256']==sha(g),'E_MAP','exact projection scalar scaffold differs')
 return g,m,data
def emit_exclusive(files,out):
 out=Path(out);need(not os.path.lexists(out)and out.parent.is_dir(),'E_OUTPUT','new output directory required');out.mkdir(mode=0o700);created=[]
 try:
  for name,v in files.items():
   p=out/name
   with p.open('xb')as f:
    st=os.fstat(f.fileno());created.append((p,st.st_dev,st.st_ino));f.write(v);f.flush();os.fsync(f.fileno())
 except BaseException:
  for p,dev,ino in created:
   try:
    st=p.lstat()
    if (st.st_dev,st.st_ino)==(dev,ino):p.unlink()
   except FileNotFoundError:pass
  try:out.rmdir()
  except OSError:pass
  raise
def export_project(bundle,identity,out):
 check=b.actual_check(bundle);need(check.get('source_sha256')==sha(bundle)and check.get('effect_mask')==0,'E_PIN','actual source bundle admission differs')
 g,m,data=inverse(bundle,identity);out=Path(out)
 need(not os.path.lexists(out)and out.parent.is_dir(),'E_OUTPUT','new output directory required')
 with tempfile.TemporaryDirectory(prefix='bind-const-data-view-',dir=out.parent)as td:
  d=Path(td);scalar=d/'scalar';old.export_project(g,m,scalar)
  p=old.Project(scalar/'project.json')
  # Only ordinary C source declarations are regenerated, not a new ABI
  # definition guessed from a source hash. Data values come solely from bundle.
  protos=[];private={u:[]for u in m['unit_ids']};bodies={u:[]for u in m['unit_ids']};globals_={u:[]for u in m['unit_ids']}
  for k,r in data.items():
   row=r['row'];sym=row['symbol'];unit=row['unit_id'];typ='const '+r['type']+' '+sym+(''if r['extent']is None else '['+str(r['extent'])+']')
   if row['linkage']=='external':protos.append('extern '+typ+';')
   globals_[unit].append(('static 'if row['linkage']=='internal'else '')+typ+' = '+r['literal']+';')
  for k,info in sorted(p.functions.items()):
   if k in data:continue
   f=info['definitions'][0];unit=f['unit'];fn=copy.deepcopy(f['fn']);visible=f['visible']
   def rewrite(n):
    if n is None:return None
    if isinstance(n,c_ast.FuncCall):
     n.args=rewrite(n.args)
     if isinstance(n.name,c_ast.ID)and visible.get(n.name.name)in data:
      q=visible[n.name.name];r=data[q];sym=n.name.name
      if r['extent']is None:need(n.args is None,'E_MAP','scalar accessor has args');return c_ast.ID(sym,n.coord)
      need(n.args is not None and len(n.args.exprs)==1,'E_MAP','array access index changed')
      return c_ast.ArrayRef(c_ast.ID(sym,n.coord),n.args.exprs[0],n.coord)
     return n
    for field in n.__slots__:
     if field in ('coord','__weakref__'):continue
     v=getattr(n,field)
     if isinstance(v,c_ast.Node):setattr(n,field,rewrite(v))
     elif isinstance(v,list):setattr(n,field,[rewrite(x)if isinstance(x,c_ast.Node)else x for x in v])
    return n
   fn.body=rewrite(fn.body);row=m['functions'][k];proto=GEN.visit(fn.decl)+';'
   (private[unit]if row['linkage']=='internal'else protos).append(proto)
   bodies[unit].append(GEN.visit(fn))
  guard='BIND_CONST_DATA_'+sha(bundle)[:20].upper()+'_H'
  header='#ifndef '+guard+'\n#define '+guard+'\n#include <stdint.h>\n#include <stdbool.h>\n'+'\n'.join(protos)+'\n#endif\n'
  erow=m['functions'][m['entry']];doc={'schema':old.SCHEMA,'project_id':m['project_id'],'units':[{'id':u,'path':u+'.c'}for u in m['unit_ids']],'headers':[{'id':'projection-api','path':'bind_api.h'}],'entry':{'linkage':erow['linkage'],'symbol':erow['symbol'],'unit':erow['unit_id']if erow['linkage']=='internal'else None}}
  files={'project.json':canon(doc)+b'\n','bind_api.h':header.encode(),'bind_checked32.h':old.HEADER.read_bytes()}
  for u in m['unit_ids']:
   need(old.ID.fullmatch(u)and u+'.c'not in files,'E_MAP','invalid unique unit ID')
   files[u+'.c']=('#include "bind_api.h"\n#include "bind_checked32.h"\n'+'\n'.join(globals_[u]+private[u]+bodies[u])+'\n').encode()
  checkdir=d/'final';checkdir.mkdir()
  for k,v in files.items():(checkdir/k).write_bytes(v)
  candidate,newmap,receipt=import_project(checkdir/'project.json',identity)
  need(same(candidate,bundle),'E_MAP','actual reimport of derived const C project differs from single authoritative source')
  files['identity.map.json']=canon(newmap)+b'\n'
 emit_exclusive(files,out)
 return {'schema':'bind-c-const-data-export-v1','source_sha256':sha(bundle),'identity_sha256':sha(newmap),'sources':{k:hashlib.sha256(v).hexdigest()for k,v in sorted(files.items())},'actual_roundtrip_exact':True,'actual_reimport':receipt,'authority_scope':'derived C text view; source values only in ordinary bundle objects'}
