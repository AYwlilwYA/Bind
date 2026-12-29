"""General fixed32 mutable C scalar/fixed-array projection v2.
Ordinary Bind cells contain values or immutable lists. No addressable memory
or new runtime semantics. Old exact v1 scalar map stays on its frozen adapter.
"""
from __future__ import annotations
import copy,hashlib,importlib.util,os,tempfile
from contextlib import contextmanager
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'bind-c-mutable-bidir-next/src/mutable_bidir.py'
BASE_SHA='2f0e54065c97dbc28a32255e2018307eac0ddbdcd3add681512a0efc56c507a3'
def rawsha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if rawsha(BASE)!=BASE_SHA:raise ImportError('exact frozen mutable scalar bidirectional origin adapter required')
spec=importlib.util.spec_from_file_location('_bind_mutable_scalar_bidir',BASE)
v1=importlib.util.module_from_spec(spec);spec.loader.exec_module(v1)
fwd=v1.fwd;const=v1.const;old=v1.old;b=v1.b;Error=v1.Error;need=v1.need;canon=v1.canon;sha=v1.sha;parse=v1.parse;read_project=v1.read_project
from pycparser import c_ast
PROFILE=fwd.PROFILE;MAP='bind-c-mutable-data-projection-v2';GEN=old.GEN;PREFIX=fwd.PREFIX
MAX_DATA=fwd.MAX_DATA;MAX_EXTENT=1024;MAX_ELEMENTS=4096;I64={'kind':'int','bits':64,'signed':True}
ref=fwd.ref;prim=fwd.prim;call=fwd.call;edge=fwd.edge;bind=fwd.bind;end=fwd.end;port=fwd.port;local=fwd.local
nodes=fwd.nodes;close_dependencies=fwd.close_dependencies;ast_node=fwd.ast_node
exact=old.exact;walk=const.walk_json;same=v1.same
def indexlocal(dat):return 'array-index-'+dat
def valuelocal(dat):return 'array-value-'+dat
def id_legal(s):return fwd.id_legal(s)and not s.startswith(('array-index-','array-value-'))
def element(shape):return shape['element_type']
def isarray(shape):return shape['extent']is not None
def storage_type(shape):return {'list':element(shape)}if isarray(shape)else element(shape)
def celltype(shape):return {'cell':storage_type(shape)}
def checked_index(value):return {'op':'cast_int','to':I64,'mode':'checked','value':value}
def indexed_read(dat,value):return prim('get',prim('read',ref(port(dat))),checked_index(value))
def scalar_read(dat):return prim('read',ref(port(dat)))
def indexed_write(dat,sink,index,value):
 # RHS can itself mutate this same array through a different C call.
 # Only after both ordered scalar values are evaluated read the live list,
 # then put/replace and write the new immutable value through the SAME ref.
 latest=prim('read',ref(port(dat)))
 updated=prim('put',latest,ref(indexlocal(dat)),ref(valuelocal(dat)))
 return [bind(indexlocal(dat),checked_index(index)),bind(valuelocal(dat),value),bind(sink,prim('write',ref(port(dat)),updated))]
def data_decl(d,isdef,where):
 need(not d.quals and not d.funcspec and not d.align and d.bitsize is None,'E_UNSUPPORTED','only ordinary nonvolatile mutable data',where)
 need(d.storage in ([],['extern']),'E_UNSUPPORTED','only externally linked initialized data; static/TLS data not admitted',where)
 typ=d.type;n=None
 if isinstance(typ,c_ast.ArrayDecl):
  need(not typ.dim_quals and isinstance(typ.dim,c_ast.Constant),'E_UNSUPPORTED','explicit fixed positive literal extent in every declaration',where)
  _,n=b.number(typ.dim);need(0<n<=MAX_EXTENT,'E_RESOURCE','fixed array extent outside bound',where);typ=typ.type
 t=b.ast_type(typ);need(t in b.INT,'E_UNSUPPORTED','only exact i32/u32 scalar or one-dimensional fixed array',where)
 if isdef:
  need(d.storage==[]and d.init is not None,'E_UNSUPPORTED','one explicit complete initializer; no tentative/extern initializer',where)
  if n is None:v=const.number(d.init,t)
  else:
   need(isinstance(d.init,c_ast.InitList)and len(d.init.exprs)==n,'E_UNSUPPORTED','every fixed position explicitly initialized by literal',where)
   v={'op':'list','items':[const.number(x,t)for x in d.init.exprs]}
 else:need(d.storage==['extern']and d.init is None,'E_UNSUPPORTED','explicit extern declaration required',where);v=None
 return {'element_type':b.TYPES[t],'extent':n},v
class DataProject(old.Project):
 def parse_all(self):
  self.helper_units={};self.data={};self.use_sites=[];self.sinks={}
  for unit in sorted(self.units):
   ext,has_helpers=self.expand(unit);self.helper_units[unit]=has_helpers;visible={}
   for n in ext:
    isfn=isinstance(n,c_ast.FuncDef);d=n.decl if isfn else n
    loc=self.site(unit,d);where=str(loc);fwd.reserve_ast(n,where)
    need(isinstance(d,c_ast.Decl)and d.name and d.name!='main'and not b.reserved_c_name(d.name),'E_UNSUPPORTED','closed ordinary fixed32 functions and explicit mutable extern data',where)
    need(d.storage in ([],['extern'],['static']),'E_UNSUPPORTED','only ordinary function/data linkage',where)
    link='internal'if d.storage==['static']else'external';k=old.key(unit,d.name,link)
    need(d.name not in visible or visible[d.name]==k,'E_UNSUPPORTED','mixed internal/external symbol linkage',where);visible[d.name]=k
    if isinstance(d.type,c_ast.FuncDecl):
     need(k not in self.data,'E_ABI','symbol cannot be both function and data',where)
     need(not(isfn and loc['path']in self.headers),'E_UNSUPPORTED','function definitions cannot live in headers',where)
     dc=copy.deepcopy(d);dc.storage=[];ps,rt=b.signature(dc)
     sig={'params':[b.TYPES[t]for _,t in ps],'returns':b.TYPES[rt]}
     row=self.functions.setdefault(k,{'linkage':link,'symbol':d.name,'signature':sig,'definitions':[],'declarations':[]})
     need(row['signature']==sig,'E_ABI','ordered declaration/definition type differs: '+k,where)
     row['declarations'].append({**loc,'role':'definition'if isfn else'declaration','parameter_names':[n for n,t in ps]})
     if isfn:
      need(not row['definitions'],'E_REF','multiple function definitions: '+k,where)
      row['definitions'].append({'unit':unit,'fn':n,'visible':dict(visible),'params':ps,'returns':rt,'site':loc})
    else:
     need(not isfn and k not in self.functions,'E_ABI','symbol cannot be both function and data',where)
     isdef=d.storage!=['extern']or d.init is not None
     shape,value=data_decl(d,isdef,where)
     need(not(isdef and loc['path']in self.headers),'E_UNSUPPORTED','actual data storage definition must have one TU owner',where)
     row=self.data.setdefault(k,{'symbol':d.name,'shape':shape,'definition':None,'value':None,'declarations':[]})
     need(row['shape']==shape,'E_ABI','extern/declaration element type or fixed extent differs: '+k,where)
     row['declarations'].append({**loc,'role':'definition'if isdef else'declaration'})
     if isdef:
      need(row['definition']is None,'E_REF','multiple storage-owning definitions: '+k,where);row.update(definition=loc,value=value)
  need(0<len(self.data)<=MAX_DATA and len(self.functions)+2*len(self.data)<=512 and sum((r['shape']['extent']or 1)for r in self.data.values())<=MAX_ELEMENTS,'E_RESOURCE','bounded explicit mutable data declared')
  need(all(r['definition']is not None for r in self.data.values()),'E_REF','unresolved external mutable data')
  need(all(len(r['definitions'])==1 for r in self.functions.values()),'E_REF','unresolved or duplicate ordinary function definition')
  need(old.get_entry(self.doc)in self.functions,'E_REF','ordinary scalar function entry required')
  self.actual_function_keys=set(self.functions)
  for i,(k,r)in enumerate(sorted(self.data.items())):
   t=b.type_name(element(r['shape']));owner=r['definition']['unit_id'];loc=r['definition'];ix=[(PREFIX+'index','u32')]if isarray(r['shape'])else[]
   get=PREFIX+'read_'+str(i);put=PREFIX+'write_'+str(i);putk=old.key(None,put,'external');pname=PREFIX+'value'
   r.update(read_symbol=get,write_symbol=put,write_key=putk)
   for sk,sym,display,ps,body in ((k,get,r['symbol'],ix,'return '+('0u'if t=='u32'else'0')+';'),(putk,put,put,ix+[(pname,t)],'return '+pname+';')):
    need(sk not in self.functions,'E_REF','generated scalar scaffold collision')
    self.functions[sk]={'linkage':'external','symbol':display,'signature':{'params':[b.TYPES[q]for _,q in ps],'returns':element(r['shape'])},
       'declarations':r['declarations'],'definitions':[{'unit':owner,'fn':ast_node(sym,ps,t,body),'visible':{},'params':ps,'returns':t,'site':loc}]}
  for k in sorted(self.actual_function_keys):
   d=self.functions[k]['definitions'][0];unit=d['unit'];visible=d['visible'];self.locals(k);self.sinks[k]=set()
   for name,target in list(visible.items()):
    if target in self.data:
     row=self.data[target];visible[row['read_symbol']]=target;visible[row['write_symbol']]=row['write_key']
   def dk(n):return visible.get(n)if visible.get(n)in self.data else None
   def mutable_use(n):
    if isinstance(n,c_ast.ID):return dk(n.name)is not None
    if isinstance(n,c_ast.FuncCall):return True
    return any(mutable_use(x)for _,x in n.children())if isinstance(n,c_ast.Node)else False
   def pure_index(n):
    if isinstance(n,c_ast.ID):return dk(n.name)is None
    if isinstance(n,c_ast.FuncCall):
     return isinstance(n.name,c_ast.ID)and n.name.name in b.HELPER and self.helper_units[unit]and (n.args is None or pure_index(n.args))
    if isinstance(n,(c_ast.Assignment,c_ast.ArrayRef)):return False
    return all(pure_index(x)for _,x in n.children())if isinstance(n,c_ast.Node)else True
   def array_at(n):
    need(isinstance(n,c_ast.ArrayRef)and isinstance(n.name,c_ast.ID)and dk(n.name.name)and isarray(self.data[dk(n.name.name)]['shape']),'E_UNSUPPORTED','only direct indexed fixed-array access; no pointer/decay/aggregate alias',str(self.site(unit,n)))
    need(pure_index(n.subscript),'E_ORDER','index must be pure local/literal arithmetic; evaluate any state/call first in ordered local',str(self.site(unit,n)))
    return dk(n.name.name),expr(n.subscript)
   def expr(n):
    if n is None:return None
    where=str(self.site(unit,n))
    need(not isinstance(n,c_ast.Assignment),'E_UNSUPPORTED','assignment expression prohibited; explicit ordered statement',where)
    if isinstance(n,c_ast.UnaryOp):need(n.op not in ('&','*','sizeof','_Alignof','++','--','p++','p--'),'E_UNSUPPORTED','address/size/increment observability prohibited',where)
    if isinstance(n,c_ast.BinaryOp)and n.op in ('&&','||'):need(not mutable_use(n),'E_ORDER','state/ordinary calls under C short-circuit excluded; use ordered operations',where)
    if isinstance(n,c_ast.FuncCall):
     need(isinstance(n.name,c_ast.ID)and not dk(n.name.name),'E_REF','indirect/data-valued call prohibited',where);n.args=expr(n.args);return n
    if isinstance(n,c_ast.ArrayRef):
     q,index=array_at(n);self.use_sites.append({'owner_key':k,'data_key':q,'kind':'indexed_read','site':self.site(unit,n)})
     return c_ast.FuncCall(c_ast.ID(self.data[q]['read_symbol'],n.coord),c_ast.ExprList([index],n.coord),n.coord)
    if isinstance(n,c_ast.ID)and dk(n.name):
     q=dk(n.name);row=self.data[q];need(not isarray(row['shape']),'E_UNSUPPORTED','whole-array value/decay/address not admitted',where)
     self.use_sites.append({'owner_key':k,'data_key':q,'kind':'scalar_read','site':self.site(unit,n)})
     return c_ast.FuncCall(c_ast.ID(row['read_symbol'],n.coord),None,n.coord)
    for f in n.__slots__:
     if f in ('coord','__weakref__'):continue
     v=getattr(n,f)
     if isinstance(v,c_ast.Node):setattr(n,f,expr(v))
     elif isinstance(v,list):setattr(n,f,[expr(a)if isinstance(a,c_ast.Node)else a for a in v])
    return n
   def block(n):
    need(isinstance(n,c_ast.Compound),'E_UNSUPPORTED','explicit braces required',str(self.site(unit,n)));out=[]
    for st in n.block_items or []:
     if isinstance(st,c_ast.Assignment):
      need(st.op=='='and isinstance(st.lvalue,(c_ast.ID,c_ast.ArrayRef)),'E_UNSUPPORTED','plain assignment to scalar/local or direct fixed index only',str(self.site(unit,st)))
      index=[]
      if isinstance(st.lvalue,c_ast.ArrayRef):
       q,ix=array_at(st.lvalue);index=[ix]
      else:q=dk(st.lvalue.name)
      value=expr(st.rvalue)
      if q:
       row=self.data[q];t=b.type_name(element(row['shape']));need(isarray(row['shape'])==bool(index),'E_UNSUPPORTED','whole array assignment prohibited')
       sink=PREFIX+'sink_'+t;self.sinks[k].add(sink)
       self.use_sites.append({'owner_key':k,'data_key':q,'kind':'indexed_write'if index else'scalar_write','site':self.site(unit,st)})
       write=c_ast.FuncCall(c_ast.ID(row['write_symbol'],st.coord),c_ast.ExprList(index+[value],st.coord),st.coord)
       st=c_ast.Assignment('=',c_ast.ID(sink,st.coord),write,st.coord)
      else:st.rvalue=value
     elif isinstance(st,c_ast.Decl):st.init=expr(st.init)
     elif isinstance(st,c_ast.Return):st.expr=expr(st.expr)
     elif isinstance(st,c_ast.If):
      st.cond=expr(st.cond);st.iftrue=block(st.iftrue)
      if st.iffalse is not None:st.iffalse=block(st.iffalse)
     elif isinstance(st,c_ast.While):st.cond=expr(st.cond);st.stmt=block(st.stmt)
     else:raise Error('E_UNSUPPORTED','only explicit ordered scalar statements/if/while',str(self.site(unit,st)))
     out.append(st)
    n.block_items=out;return n
   body=block(d['fn'].body)
   dec=[]
   for sink in sorted(self.sinks[k]):
    t=sink[len(PREFIX+'sink_'):];dec.append(ast_node(PREFIX+'dummy',[],t,b.C_TYPES[t]+' '+sink+'; return '+('0u'if t=='u32'else'0')+';').body.block_items[0])
   d['fn'].body.block_items=dec+body.block_items
 def source(self,prior=None):
  shapes={k:r['shape']for k,r in sorted(self.data.items())};scalar_prior=None
  if prior is not None:
   need(exact(prior,['schema','profile','scalar_projection','data_shapes','instance_entry_id','source_sha256'])and prior['schema']==MAP and prior['profile']==PROFILE and prior['data_shapes']==shapes and id_legal(prior['instance_entry_id']),'E_MAP','data owner/element type/fixed extent identity differs; explicit migration required')
   need(isinstance(prior['scalar_projection'],dict)and 'annotations'in prior['scalar_projection'],'E_MAP','invalid prior scalar identity')
   scalar_prior=copy.deepcopy(prior['scalar_projection']);scalar_prior['annotations']=[]
  scalar,m,notes=super().convert(scalar_prior);defs=scalar['defs'];rows=m['functions']
  wrapper=prior['instance_entry_id']if prior else old.uuidid('instancefn')
  need(wrapper not in defs and all(id_legal(r['def_id'])for r in rows.values()),'E_MAP','stable definition namespace collision')
  read_by={rows[k]['def_id']:k for k in shapes};write_by={rows[r['write_key']]['def_id']:k for k,r in self.data.items()};normal={rows[k]['def_id']:k for k in self.actual_function_keys}
  direct={i:{'reads':set(),'writes':set()}for i in normal};calls={i:set()for i in normal}
  for i in normal:
   for n in nodes(defs[i]['body']):
    if n.get('op')!='call':continue
    j=n['target']
    if j in read_by:direct[i]['reads'].add(j)
    elif j in write_by:
     key=write_by[j];dat=rows[key]['def_id'];direct[i]['writes'].add(dat)
     if isarray(shapes[key]):direct[i]['reads'].add(dat) # replacement preserves current other elements
    else:need(j in normal,'E_PIN','unexpected scaffold call');calls[i].add(j)
  closed=close_dependencies(calls,direct);req={i:sorted(z['reads']|z['writes'])for i,z in closed.items()};g={'schema':1,'entry':wrapper,'defs':{}}
  for dat,k in read_by.items():g['defs'][dat]={'params':{},'returns':celltype(shapes[k]),'body':[end(prim('alloc',copy.deepcopy(self.data[k]['value'])))]}
  for i,k in normal.items():
   fn=copy.deepcopy(defs[i]);cellports={port(dat):celltype(shapes[read_by[dat]])for dat in req[i]}
   temps={v for dat in req[i]if isarray(shapes[read_by[dat]])for v in (indexlocal(dat),valuelocal(dat))}
   existing={v['id']for v in rows[k]['locals'].values()}
   need(not existing&(set(cellports)|temps),'E_MAP','stable original local/instance/temp identity collision')
   fn['params'].update(cellports);sink_ids={rows[k]['locals'][n]['id']for n in self.sinks[k]}
   def forward(x):
    if x.get('op')=='ref':need(x['id']not in sink_ids,'E_PIN','generated write sink escapes')
    if x.get('op')=='call':
     j=x['target']
     if j in read_by:
      if isarray(shapes[read_by[j]]):
       p=rows[read_by[j]]['ports'];a=x['args'];need(len(p)==len(a)==1 and a[0]['port']==p[0]['id'],'E_PIN','indexed read stable argument differs')
       return indexed_read(j,walk(a[0]['value'],forward))
      need(not x['args'],'E_PIN','scalar read has no value operand');return scalar_read(j)
     need(j in normal,'E_PIN','write scaffold cannot be an expression')
     return call(j,[*walk(x['args'],forward),*[edge(port(dat),ref(port(dat)))for dat in req[j]]])
    return x
   def block(body):
    out=[]
    for st in body:
     if st.get('op')=='bind' and st.get('target')in sink_ids:
      v=st['value'];need(v.get('op')=='call'and v['target']in write_by,'E_PIN','expected write at ordered statement')
      key=write_by[v['target']];dat=rows[key]['def_id'];a=v['args'];p=rows[self.data[key]['write_key']]['ports']
      need([z['port']for z in a]==[z['id']for z in p],'E_PIN','setter stable argument order')
      if isarray(shapes[key]):
       need(len(a)==2,'E_PIN','indexed write args')
       out+=indexed_write(dat,st['target'],walk(a[0]['value'],forward),walk(a[1]['value'],forward))
      else:need(len(a)==1,'E_PIN','scalar write args');out.append(bind(st['target'],prim('write',ref(port(dat)),walk(a[0]['value'],forward))))
     elif st.get('op')=='activate':
      z={**st,'cond':walk(st['cond'],forward),'body':block(st['body'])}
      if 'else'in st:z['else']=block(st['else'])
      out.append(z)
     else:out.append(walk(st,forward))
    return out
   fn['body']=block(fn['body']);g['defs'][i]=fn
  entry=scalar['entry'];erow=rows[m['entry']];ps=copy.deepcopy(defs[entry]['params'])
  root_body=[bind(local(dat),call(dat))for dat in sorted(read_by)]
  root_body.append(end(call(entry,[*[edge(p['id'],ref(p['id']))for p in erow['ports']],*[edge(port(dat),ref(local(dat)))for dat in req[entry]]])))
  need(not set(ps)&{local(dat)for dat in read_by},'E_MAP','root local collision')
  g['defs'][wrapper]={'params':ps,'returns':defs[entry]['returns'],'body':root_body}
  bm=copy.deepcopy(m);bm['functions']={k:r for k,r in bm['functions'].items()if r['def_id']not in write_by};bm['functions']['generated-root']={'def_id':wrapper,'unit_id':erow['unit_id'],'linkage':'external'}
  full=b.actual_check(g);need(full.get('source_sha256')==sha(g)and full.get('effect_mask')==1,'E_PIN','actual full ordinary typed data admission differs')
  bundle=const.wrap(g,bm);check=b.actual_check(bundle);need(check.get('source_sha256')==sha(bundle)and check.get('effect_mask')==1,'E_PIN','actual module source admission differs')
  im={'schema':MAP,'profile':PROFILE,'scalar_projection':m,'data_shapes':shapes,'instance_entry_id':wrapper,'source_sha256':sha(bundle)}
  q=lambda k:const.qualified(m,k);qid=lambda i:q(read_by[i])
  receipt={**{k:v for k,v in notes.items()if k not in ('definitions','actual_calls','program_sha256','authority_scope','schema')},
   'schema':'bind-c-mutable-data-import-v2','program_sha256':sha(bundle),'entry_instance_def_id':const.qualified(bm,'generated-root'),'entry_worker_def_id':q(m['entry']),'actual_full_graph_sha256':sha(g),'actual_core_effect_mask':check['effect_mask'],'actual_checked_ir_serializable':check.get('checked_ir_serializable'),
   'data_objects':[{'data_id':q(k),'symbol':r['symbol'],'owner_unit_id':r['definition']['unit_id'],'shape':r['shape'],'storage_type':storage_type(r['shape']),'definition':r['definition'],'declarations':r['declarations'],'initialization':'ordinary alloc once per fresh root'}for k,r in sorted(self.data.items())],
   'actual_state_uses':[{**z,'owner_def_id':q(z['owner_key']),'data_id':q(z['data_key'])}for z in self.use_sites],
   'actual_function_dependencies':[{'def_id':q(k),'direct_reads':sorted(qid(dat)for dat in direct[i]['reads']),'direct_writes':sorted(qid(dat)for dat in direct[i]['writes']),'transitive_reads':sorted(qid(dat)for dat in closed[i]['reads']),'transitive_writes':sorted(qid(dat)for dat in closed[i]['writes']),'state_ports':[{'data_id':qid(dat),'port_id':port(dat),'type':celltype(shapes[read_by[dat]])}for dat in req[i]]}for i,k in sorted(normal.items())],
   'original_function_origins':[r for r in notes['definitions']if r['linkage_key']in self.actual_function_keys],
   'scalar_scaffold_sha256':m['graph_sha256'],'prior_scaffold_annotations_rederived_from_current_C':True,'scope':'ordinary list-cell fixed extent projection; current list read after index + RHS; index pure local/exact helper; no address ABI or source approval','c_defined_domain_not_proved':True}
  return bundle,im,receipt
@contextmanager
def compiler_scratch():
 # The frozen scalar adapter uses its module H only as temporary check directory.
 # Keep actual core/check semantics unchanged, but do not write transient IR
 # into the frozen workspace source tree. Single scoped translator invocation.
 with tempfile.TemporaryDirectory(prefix='bind-array-core-check-',dir='/tmp')as td:
  previous=b.base.H;b.base.H=Path(td)
  try:yield
  finally:b.base.H=previous
def import_project(path,prior=None):
 with compiler_scratch():
  if isinstance(prior,dict)and prior.get('schema')==v1.MAP:return v1.import_project(path,prior)
  return DataProject(path).source(prior)

def inverse_v2(bundle,identity,*,prior_identity_explicit=False):
 need(exact(identity,['schema','profile','scalar_projection','data_shapes','instance_entry_id','source_sha256'])and identity['schema']==MAP and identity['profile']==PROFILE,'E_MAP','v2 fixed-data identity required')
 current=sha(bundle);previous=identity['source_sha256']
 need(isinstance(previous,str)and len(previous)==64 and all(c in '0123456789abcdef'for c in previous)and (current==previous or prior_identity_explicit),'E_STALE','exact current map or explicit current source pin plus prior map SHA required')
 m=copy.deepcopy(identity['scalar_projection']);shapes=identity['data_shapes'];wrapper=identity['instance_entry_id']
 need(exact(m,['schema','profile','project_id','unit_ids','entry','functions','graph_sha256','annotations'])and m['schema']==old.MAP and m['profile']==old.PROFILE and isinstance(m['project_id'],str)and old.ID.fullmatch(m['project_id']),'E_MAP','exact fixed32 scalar origins required')
 need(isinstance(m['unit_ids'],list)and m['unit_ids']==sorted(set(m['unit_ids']))and all(isinstance(u,str)and old.ID.fullmatch(u)for u in m['unit_ids']),'E_MAP','stable unit IDs required')
 rows=m['functions'];need(isinstance(rows,dict)and isinstance(shapes,dict)and 0<len(shapes)<=MAX_DATA and set(shapes)<=set(rows)and len(rows)<=512 and id_legal(wrapper),'E_MAP','bounded data origins and root identity')
 for r in rows.values():
  need(exact(r,['linkage','symbol','unit_id','def_id','ports','locals','returns'])and id_legal(r['def_id'])and r['unit_id']in m['unit_ids'] and r['linkage']in ('internal','external')and isinstance(r['symbol'],str)and old.re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*',r['symbol'])and not b.reserved_c_name(r['symbol'])and isinstance(r['ports'],list)and isinstance(r['locals'],dict),'E_MAP','invalid object origin row')
 ids={r['def_id']for r in rows.values()};need(len(ids)==len(rows)and wrapper not in ids,'E_MAP','duplicate stable definition/root ID')
 data={};read_by={};write_by={};nvalues=0
 for i,(k,shape)in enumerate(sorted(shapes.items())):
  need(exact(shape,['element_type','extent'])and (shape['extent']is None or type(shape['extent'])is int and 0<shape['extent']<=MAX_EXTENT),'E_MAP','explicit fixed extent or scalar required')
  nvalues+=shape['extent']or 1
  ty=element(shape);t=b.type_name(ty);row=rows[k];symbol=row['symbol'];put=PREFIX+'write_'+str(i);wk=old.key(None,put,'external');ix=[(PREFIX+'index',b.TYPES['u32'])]if isarray(shape)else[]
  need(t in b.INT and k==old.key(None,symbol,'external')and row['linkage']=='external'and not fwd.reserved(symbol)and row['returns']==ty,'E_MAP','data origin/type changed')
  need(wk in rows,'E_MAP','write scaffold origin missing');wr=rows[wk]
  need(wr['symbol']==put and wr['linkage']=='external'and wr['unit_id']==row['unit_id']and wr['returns']==ty,'E_MAP','write scaffold origin/type differs')
  def ports_ok(r,ps):
   a=r['ports'];need(all(exact(z,['id','name','type'])for z in a)and [(z['name'],z['type'])for z in a]==ps and len({z['id']for z in a})==len(a)and r['locals']=={z['name']:{'id':z['id'],'type':z['type']}for z in a},'E_MAP','exact scalar scaffold parameter identity required')
  ports_ok(row,ix);ports_ok(wr,ix+[(PREFIX+'value',ty)])
  dat=row['def_id'];read_by[dat]=k;write_by[wr['def_id']]=k
  data[k]={'row':row,'write_row':wr,'write_key':wk,'shape':shape,'type_name':t,'symbol':symbol,'owner':row['unit_id'],'data_id':dat}
 need(nvalues<=MAX_ELEMENTS and len(read_by)==len(data)==len(write_by)and not set(read_by)&set(write_by),'E_MAP','data capacity/identity collision')
 normal={r['def_id']:k for k,r in rows.items()if r['def_id']not in set(read_by)|set(write_by)}
 need(m['entry']in rows and rows[m['entry']]['def_id']in normal,'E_MAP','original worker entry missing');entry=rows[m['entry']]['def_id'];erow=rows[m['entry']]
 for i,k in normal.items():
  r=rows[k];need(k==old.key(r['unit_id']if r['linkage']=='internal'else None,r['symbol'],r['linkage'])and not fwd.reserved(r['symbol']),'E_MAP','original C function origin differs')
 bm=copy.deepcopy(m);bm['functions']={k:r for k,r in bm['functions'].items()if r['def_id']not in write_by}
 bm['functions']['generated-root']={'def_id':wrapper,'unit_id':erow['unit_id'],'linkage':'external'};bm['entry']='generated-root'
 flat=const.unwrap(bundle,bm);defs=flat['defs'];g={'schema':2,'entry':entry,'defs':{}}
 celltypes={port(dat):celltype(shapes[k])for dat,k in read_by.items()}
 for dat,k in read_by.items():
  r=data[k];shape=r['shape'];ty=element(shape);t=r['type_name'];d=defs[dat]
  need(exact(d,['params','returns','body'])and d['params']=={}and d['returns']==celltype(shape)and len(d['body'])==1 and exact(d['body'][0],['op','value'])and d['body'][0]['op']=='end','E_MAP','DataID must remain one explicit typed constructor')
  a=d['body'][0]['value'];need(exact(a,['op','name','args'])and a['op']=='prim'and a['name']=='alloc'and len(a['args'])==1,'E_MAP','DataID allocation not exact initializer')
  x=a['args'][0]
  if isarray(shape):
   need(exact(x,['op','items'])and x['op']=='list'and len(x['items'])==shape['extent'],'E_MAP','fixed extent/current array initializer changed')
   r['literal']='{'+', '.join(const.literal_c(e,t)for e in x['items'])+'}'
  else:r['literal']=const.literal_c(x,t)
  g['defs'][dat]={'params':{z['id']:z['type']for z in r['row']['ports']},'returns':ty,'body':[end(b.literal(t,0))]}
  wr=r['write_row'];last=wr['ports'][-1]
  g['defs'][wr['def_id']]={'params':{z['id']:z['type']for z in wr['ports']},'returns':ty,'body':[end(ref(last['id']))]}
 scalar_params={};actual_req={};sinks={}
 for i,k in normal.items():
  r=rows[k];f=defs[i];need(exact(f,['params','returns','body'])and isinstance(f['params'],dict)and f['returns']==r['returns'],'E_MAP','ordinary scalar C interface changed')
  need(all(exact(p,['name','id','type'])for p in r['ports']),'E_MAP','invalid original scalar port metadata')
  ps={z['id']:z['type']for z in r['ports']};need(len(ps)==len(r['ports'])and not set(ps)&set(celltypes),'E_MAP','scalar/state port collision')
  need(all(f['params'].get(p)==t for p,t in ps.items()),'E_MAP','stable ordinary scalar parameter changed')
  extra={k:v for k,v in f['params'].items()if k not in ps};need(all(p in celltypes and v==celltypes[p]for p,v in extra.items()),'E_MAP','extra or changed dynamic state capability')
  actual_req[i]=sorted(dat for dat in read_by if port(dat)in extra);scalar_params[i]=ps
  temps={v for dat in actual_req[i]if isarray(shapes[read_by[dat]])for v in (indexlocal(dat),valuelocal(dat))}
  original={v['id']for v in r['locals'].values()}
  need(not original&(set(extra)|temps),'E_MAP','original local overlaps generated data/temp port')
  sink={}
  for n,z in r['locals'].items():
   if n.startswith(PREFIX):
    need(n in (PREFIX+'sink_i32',PREFIX+'sink_u32')and exact(z,['id','type']),'E_MAP','unknown generated scalar write sink')
    t=n[len(PREFIX+'sink_'):];need(z['type']==b.TYPES[t]and z['id']not in sink and z['id']not in ps,'E_MAP','write sink identity/type differs')
    sink[z['id']]=t
  sinks[i]=sink
 body=[bind(local(dat),call(dat))for dat in sorted(read_by)]
 body.append(end(call(entry,[*[edge(p['id'],ref(p['id']))for p in erow['ports']],*[edge(port(dat),ref(local(dat)))for dat in actual_req[entry]]])))
 need(same(defs[wrapper],{'params':scalar_params[entry],'returns':erow['returns'],'body':body}),'E_MAP','fresh root constructor/lifetime/instance wiring changed')
 direct={i:{'reads':set(),'writes':set()}for i in normal};calls={i:set()for i in normal};indexed_writes=0
 for i,k in normal.items():
  r=rows[k];f=defs[i];cap={port(dat):dat for dat in actual_req[i]};sink=sinks[i]
  index_by={indexlocal(dat):dat for dat in actual_req[i]if isarray(shapes[read_by[dat]])};values={valuelocal(dat)for dat in index_by.values()};temps=set(index_by)|values
  def capref(x):
   need(exact(x,['op','id'])and x['op']=='ref'and x['id']in cap,'E_MAP','observation requires its exact declared instance alias')
   return cap[x['id']]
  def unwrap_index(x):
   need(exact(x,['op','to','mode','value'])and x['op']=='cast_int'and x['mode']=='checked'and x['to']==I64,'E_MAP','exact checked list index projection required');return x['value']
  def reverse(x):
   op=x.get('op')
   if op=='ref':need(x.get('id')not in cap and x.get('id')not in sink and x.get('id')not in temps,'E_MAP','dynamic reference or staged temporary escaped')
   if op=='prim':
    name=x.get('name')
    if name=='get':
     need(exact(x,['op','name','args'])and len(x['args'])==2,'E_MAP','exact direct indexed read required')
     rd,ix=x['args'];need(exact(rd,['op','name','args'])and rd['op']=='prim'and rd['name']=='read'and len(rd['args'])==1,'E_MAP','indexed read must observe its cell')
     dat=capref(rd['args'][0]);k=read_by[dat];need(isarray(shapes[k]),'E_MAP','indexed read of non-array data')
     direct[i]['reads'].add(dat);p=rows[k]['ports'][0]
     return call(dat,[edge(p['id'],walk(unwrap_index(ix),reverse))])
    if name=='read':
     need(exact(x,['op','name','args'])and len(x['args'])==1,'E_MAP','exact direct scalar read')
     dat=capref(x['args'][0]);need(not isarray(shapes[read_by[dat]]),'E_MAP','whole array value/escape prohibited')
     direct[i]['reads'].add(dat);return call(dat)
    need(name not in ('alloc','put','write'),'E_MAP','dynamic allocation, whole-list update or unordered write outside exact statement')
   if op=='call':
    need(exact(x,['op','target','args'])and x['target']in normal and isinstance(x['args'],list),'E_MAP','unexpected constructor/dynamic/non-worker call')
    j=x['target'];target=rows[normal[j]];ps=[p['id']for p in target['ports']];req=actual_req[j];a=x['args'];n=len(ps)
    need(len(a)==n+len(req)and all(exact(z,['port','value'])for z in a)and [z['port']for z in a[:n]]==ps,'E_MAP','original scalar evaluation order differs')
    for z,dat in zip(a[n:],req):need(z==edge(port(dat),ref(port(dat)))and port(dat)in cap,'E_MAP','call does not pass same required data alias')
    calls[i].add(j);return call(j,[edge(z['port'],walk(z['value'],reverse))for z in a[:n]])
   return x
  def block(body):
   nonlocal indexed_writes
   n=0;out=[]
   while n<len(body):
    st=body[n];target=st.get('target')if st.get('op')=='bind'else None
    need(target not in cap,'E_MAP','instance capability rebind not admitted')
    if target in index_by:
     dat=index_by[target];key=read_by[dat];shape=shapes[key];t=data[key]['type_name']
     need(n+2<len(body)and exact(st,['op','target','value']),'E_MAP','incomplete staged array assignment')
     val,last=body[n+1:n+3];need(exact(val,['op','target','value'])and val['op']=='bind'and val['target']==valuelocal(dat)and isinstance(last,dict)and last.get('target')in sink and sink[last['target']]==t,'E_MAP','ordered typed RHS/write sink differs')
     # Exact live read AFTER both preceding binds, one put on same cell,
     # no array resizing, alternate snapshot, alias or hidden write.
     expected=indexed_write(dat,last['target'],{}, {})[-1]
     need(same(last,expected),'E_MAP','indexed write must replace one position of CURRENT same cell after RHS')
     direct[i]['reads'].add(dat);direct[i]['writes'].add(dat);indexed_writes+=1;wr=data[key]['write_row'];ps=wr['ports']
     out.append(bind(last['target'],call(wr['def_id'],[edge(ps[0]['id'],walk(unwrap_index(st['value']),reverse)),edge(ps[1]['id'],walk(val['value'],reverse))])));n+=3;continue
    need(target not in values,'E_MAP','orphan/dynamic staged RHS binding')
    if target in sink:
     v=st.get('value');need(exact(st,['op','target','value'])and exact(v,['op','name','args'])and v['op']=='prim'and v['name']=='write'and len(v['args'])==2,'E_MAP','expected ordered scalar write or exact array statement')
     dat=capref(v['args'][0]);key=read_by[dat];rr=data[key];need(not isarray(rr['shape'])and rr['type_name']==sink[target],'E_MAP','whole array update/resize or wrong scalar sink')
     direct[i]['writes'].add(dat);wr=rr['write_row'];out.append(bind(target,call(wr['def_id'],[edge(wr['ports'][0]['id'],walk(v['args'][1],reverse))])))
    elif st.get('op')=='activate':
     z={**st,'cond':walk(st['cond'],reverse),'body':block(st['body'])}
     if 'else'in st:z['else']=block(st['else'])
     out.append(z)
    else:out.append(walk(st,reverse))
    n+=1
   return out
  g['defs'][i]={'params':scalar_params[i],'returns':r['returns'],'body':block(f['body'])}
 closed=close_dependencies(calls,direct);need(all(actual_req[i]==sorted(z['reads']|z['writes'])for i,z in closed.items()),'E_MAP','typed instance ports differ from actual direct/transitive data closure')
 m['graph_sha256']=sha(g)
 _,proj=b.export_c(g,{'parameter_order':{r['def_id']:[p['id']for p in r['ports']]for r in rows.values()}})
 m['annotations']=proj['annotations']
 rebuilt={'schema':MAP,'profile':PROFILE,'scalar_projection':m,'data_shapes':shapes,'instance_entry_id':wrapper,'source_sha256':current}
 return g,m,rebuilt,data,normal,{'prior_source_sha256':previous,'current_source_sha256':current,'explicit_prior_identity_rebind':previous!=current,'root_constructor_count':len(data),'fixed_array_count':sum(isarray(s)for s in shapes.values()),'exact_ordered_indexed_writes':indexed_writes,'all_required_alias_ports_exact':True,'direct_transitive_footprint':{i:{'reads':sorted(z['reads']),'writes':sorted(z['writes'])}for i,z in closed.items()}}
def export_v2(bundle,identity,out,*,prior_identity_explicit=False):
 check=b.actual_check(bundle);need(check.get('source_sha256')==sha(bundle)and check.get('effect_mask')==1,'E_PIN','actual typed data bundle admission differs')
 g,m,current,data,normal,proof=inverse_v2(bundle,identity,prior_identity_explicit=prior_identity_explicit)
 out=Path(out);need(not os.path.lexists(out)and out.parent.is_dir(),'E_OUTPUT','new derived C project directory required')
 with tempfile.TemporaryDirectory(prefix='bind-array-c-view-',dir='/tmp')as td:
  d=Path(td);scalar=d/'scalar';old.export_project(g,m,scalar);restored=old.Project(scalar/'project.json')
  byread={k:r for k,r in data.items()};bywrite={r['write_key']:r for r in data.values()}
  protos=[];private={u:[]for u in m['unit_ids']};bodies={u:[]for u in m['unit_ids']};globals_={u:[]for u in m['unit_ids']}
  for k,r in sorted(data.items()):
   s=r['shape'];decl=b.C_TYPES[r['type_name']]+' '+r['symbol']+('['+str(s['extent'])+']'if isarray(s)else'')
   protos.append('extern '+decl+';');globals_[r['owner']].append(decl+' = '+r['literal']+';')
  for k,info in sorted(restored.functions.items()):
   if k in byread or k in bywrite:continue
   row=m['functions'][k];need(row['def_id']in normal,'E_MAP','unexpected restored C definition')
   fd=info['definitions'][0];u=fd['unit'];fn=copy.deepcopy(fd['fn']);visible=fd['visible']
   sinks={n for n in row['locals']if n in (PREFIX+'sink_i32',PREFIX+'sink_u32')};used=set()
   def target(n):return visible.get(n.name.name)if isinstance(n,c_ast.FuncCall)and isinstance(n.name,c_ast.ID)else None
   def expr(n):
    if n is None:return None
    if isinstance(n,c_ast.FuncCall):
     z=target(n);need(z not in bywrite,'E_MAP','write scaffold outside ordered statement')
     if z in byread:
      r=byread[z];sym=c_ast.ID(r['symbol'],n.coord)
      if isarray(r['shape']):
       need(n.args is not None and len(n.args.exprs)==1,'E_MAP','indexed array read arity changed')
       return c_ast.ArrayRef(sym,expr(n.args.exprs[0]),n.coord)
      need(n.args is None,'E_MAP','scalar read arity changed');return sym
     n.args=expr(n.args);return n
    if isinstance(n,c_ast.ID):need(n.name not in sinks and not fwd.reserved(n.name),'E_MAP','generated state name escaped')
    for f in n.__slots__:
     if f in ('coord','__weakref__'):continue
     v=getattr(n,f)
     if isinstance(v,c_ast.Node):setattr(n,f,expr(v))
     elif isinstance(v,list):setattr(n,f,[expr(z)if isinstance(z,c_ast.Node)else z for z in v])
    return n
   def block(n,top=False):
    need(isinstance(n,c_ast.Compound),'E_MAP','ordinary scalar block required');out=[]
    for st in n.block_items or []:
     if isinstance(st,c_ast.Decl)and st.name in sinks:
      t=st.name[len(PREFIX+'sink_'):];need(top and st.init is None and not st.storage and not st.quals and b.ast_type(st.type)==t and st.name not in used,'E_MAP','unexpected generated sink declaration');used.add(st.name);continue
     if isinstance(st,c_ast.Assignment)and isinstance(st.lvalue,c_ast.ID)and st.lvalue.name in sinks:
      z=target(st.rvalue);need(st.op=='='and z in bywrite and st.rvalue.args is not None and st.lvalue.name==PREFIX+'sink_'+bywrite[z]['type_name'],'E_MAP','ordered write restoration differs')
      r=bywrite[z];a=st.rvalue.args.exprs;lhs=c_ast.ID(r['symbol'],st.coord)
      if isarray(r['shape']):
       need(len(a)==2,'E_MAP','indexed write arity differs');lhs=c_ast.ArrayRef(lhs,expr(a[0]),st.coord)
      else:need(len(a)==1,'E_MAP','scalar write arity differs')
      st=c_ast.Assignment('=',lhs,expr(a[-1]),st.coord)
     elif isinstance(st,c_ast.Assignment):st.rvalue=expr(st.rvalue);st.lvalue=expr(st.lvalue)
     elif isinstance(st,c_ast.Decl):st.init=expr(st.init)
     elif isinstance(st,c_ast.Return):st.expr=expr(st.expr)
     elif isinstance(st,c_ast.If):
      st.cond=expr(st.cond);st.iftrue=block(st.iftrue)
      if st.iffalse is not None:st.iffalse=block(st.iffalse)
     elif isinstance(st,c_ast.While):st.cond=expr(st.cond);st.stmt=block(st.stmt)
     else:raise Error('E_MAP','unexpected unsupported restored statement')
     out.append(st)
    n.block_items=out;return n
   fn.body=block(fn.body,True);need(used==sinks,'E_MAP','missing generated sink declaration')
   proto=GEN.visit(fn.decl)+';';(private[u]if row['linkage']=='internal'else protos).append(proto)
   text=GEN.visit(fn);need(PREFIX not in text,'E_MAP','temporary scalar scaffold leaked into C');bodies[u].append(text)
  guard='BIND_FIXED_MUTABLE_VIEW_'+sha(bundle)[:20].upper()+'_H';header='#ifndef '+guard+'\n#define '+guard+'\n#include <stdint.h>\n#include <stdbool.h>\n'+'\n'.join(protos)+'\n#endif\n'
  erow=m['functions'][m['entry']];project={'schema':old.SCHEMA,'project_id':m['project_id'],'units':[{'id':u,'path':u+'.c'}for u in m['unit_ids']],'headers':[{'id':'projection-api','path':'bind_api.h'}],'entry':{'linkage':erow['linkage'],'symbol':erow['symbol'],'unit':erow['unit_id']if erow['linkage']=='internal'else None}}
  files={'project.json':canon(project)+b'\n','bind_api.h':header.encode(),'bind_checked32.h':old.HEADER.read_bytes()}
  for u in m['unit_ids']:
   need(old.ID.fullmatch(u)and u+'.c'not in files,'E_MAP','invalid stable unit ID')
   files[u+'.c']=('#include "bind_api.h"\n#include "bind_checked32.h"\n'+'\n'.join(globals_[u]+private[u]+bodies[u])+'\n').encode()
  final=d/'final';final.mkdir()
  for k,v in files.items():(final/k).write_bytes(v)
  candidate,newmap,receipt=import_project(final/'project.json',current)
  need(same(candidate,bundle)and newmap['source_sha256']==sha(bundle)and newmap['instance_entry_id']==current['instance_entry_id']and newmap['scalar_projection']['functions']==m['functions']and newmap['data_shapes']==current['data_shapes'],'E_MAP','actual generated C reimport differs from current whole source or fixed identity')
  files['identity.map.json']=canon(newmap)+b'\n'
 const.emit_exclusive(files,out)
 return {'schema':'bind-c-mutable-data-export-v2','source_sha256':sha(bundle),'identity_sha256':sha(newmap),'sources':{k:hashlib.sha256(v).hexdigest()for k,v in sorted(files.items())},'actual_roundtrip_exact':True,'actual_reimport':receipt,'inverse_proof':proof,'authority_scope':'derived single fresh-root fixed array C view, current ordinary Bind sole source, no address ABI or authority mutation'}
def export_project(bundle,identity,out,*,prior_identity_explicit=False):
 with compiler_scratch():
  if isinstance(identity,dict)and identity.get('schema')==v1.MAP:return v1.export_project(bundle,identity,out,prior_identity_explicit=prior_identity_explicit)
  return export_v2(bundle,identity,out,prior_identity_explicit=prior_identity_explicit)
