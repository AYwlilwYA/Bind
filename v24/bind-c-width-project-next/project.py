"""Opt-in all-width ordinary C value-project projection; explicit closed actual CPP subset."""
from __future__ import annotations
import copy,hashlib,importlib.util,json,os,re,sys
from pathlib import Path,PurePosixPath
from pycparser import c_ast,c_parser,c_generator
H=Path(__file__).resolve().parent
PROFILE='c-fixed-width-multi';SCHEMA='bind-c-project-fixed-width-v1';MAP='bind-c-width-project-identity-v1';VIEWMAP='bind-c-width-view-project-identity-v1';VIEWPROFILE='bind-c-static-array-view-v1'
MAPKEYS=('schema','profile','abi','project_id','unit_ids','entry','functions','data','instance_entry_id','source_sha256')
MAX=4*1024*1024;MAX_EXTENT=1024;MAX_ELEMENTS=4096
GEN=c_generator.CGenerator()
ROOT=None;old=None;const=None;w=None;cpp=None;ceval=None
def rawsha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def module(p,n):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def configure(root):
 global ROOT,old,const,w,cpp,ceval
 ROOT=Path(root);p=ROOT/'bind-c-multitu-next/src/multitu.py';c=ROOT/'bind-c-const-data-next/src/const_data.py'
 assert rawsha(p)=='a6bf4ab893a0deed30c040394f191c4f0242ac6e5de930aadef8f9c0f2e689bb'
 assert rawsha(c)=='78b4d559a8513891a0c197d714728f04ad08dbfdfa87f7363a1458c868f921fa'
 old=module(p,'_bind_width_project_old');const=module(c,'_bind_width_project_const');w=module(H/'body_engine.py','_bind_width_body_engine');w.configure(ROOT);cpp=module(H/'cpp_closed.py','_bind_width_project_cpp');ceval=module(H/'constant_eval.py','_bind_width_project_constant_eval')
def need(ok,code,msg,p='$'):w.need(ok,code,msg,p)
def sha(x):return w.digest(x)
def canon(x):return w.canon(x)
def exact(x,*ks):return isinstance(x,dict)and set(x)==set(ks)
def same(a,b):return canon(a)==canon(b)
def ref(i):return w.ref(i)
def call(i,args=()):return w.call(i,list(args))
def edge(k,v):return {'port':k,'value':v}
def ccall(i,args=()):return {'op':'call','target':i,'args':list(args)}
def prim(n,*xs):return w.prim(n,*xs)
def bind(i,x):return {'op':'bind','target':i,'value':x}
def end(x):return {'op':'end','value':x}
def storage(d):return d['type']if d['extent']is None else {'list':d['type']}
def cell(d):return {'cell':storage(d)}
def state(id):return 'state-'+id
def dataid(v):return v['id']
def key(u,n,link):return old.key(u,n,link)
def entrykey(m):return old.get_entry(m)
def validid(x):return isinstance(x,str)and 0<len(x)<=128 and re.fullmatch(r'[A-Za-z][A-Za-z0-9_.-]*',x)and not x.startswith(('state-','instance-','array-index-','array-value-','order-discard-'))
def walk(x,f):
 if isinstance(x,list):return [walk(a,f)for a in x]
 if isinstance(x,dict):return f({k:walk(y,f)for k,y in x.items()})
 return x
def allnodes(x):
 if isinstance(x,list):
  for x in x:yield from allnodes(x)
 elif isinstance(x,dict):
  if 'op'in x:yield x
  for v in x.values():yield from allnodes(v)
def literal_value(a,n):
 if isinstance(n,c_ast.Constant):return w.number(a,n)
 if isinstance(n,c_ast.Cast):
  t=w.ast_type(a,n.to_type.type);_,v=literal_value(a,n.expr);return t,converted(t,v)
 if isinstance(n,c_ast.UnaryOp)and n.op in ('+','-'):
  t,v=literal_value(a,n.expr);p=w.promote(t,a);v=converted(p,v)
  if n.op=='-':v=-v
  need(not p.signed or p.interval()[0]<=v<=p.interval()[1],'E_OVERFLOW','constant signed negation outside C defined range')
  return p,converted(p,v)
 if isinstance(n,c_ast.ID)and n.name in w.MACRO_TYPES:
  name,end_=w.MACRO_TYPES[n.name];t=a.type(name);return w.promote(t,a),t.interval()[int(end_=='MAX')]
 if isinstance(n,c_ast.ID)and n.name in ('true','false'):return a.type('_Bool'),int(n.name=='true')
 need(False,'E_UNSUPPORTED','explicit integer/character literal initializer or cast only',w.loc(n))
def converted(t,v):
 if t.is_bool:return int(bool(v))
 z=v&((1<<t.bits)-1)
 return z-(1<<t.bits)if t.signed and z>>(t.bits-1)else z
def legacy_literal_syntax(n):
 # Preserve the old exact literal/explicit-cast normalization. Every new
 # expression operation uses the shared typed lowerer and actual pinned VM.
 if isinstance(n,c_ast.Constant):return True
 if isinstance(n,c_ast.ID):return n.name in w.MACRO_TYPES or n.name in ('true','false')
 if isinstance(n,c_ast.Cast):return legacy_literal_syntax(n.expr)
 return isinstance(n,c_ast.UnaryOp)and n.op in ('+','-')and legacy_literal_syntax(n.expr)
def initializer_values(a,ct,nodes,evaluator):
 out=[None]*len(nodes);pending=[];indices=[]
 for i,n in enumerate(nodes):
  if legacy_literal_syntax(n):
   _,v=literal_value(a,n);out[i]=w.literal(ct,converted(ct,v))
  else:
   need(evaluator is not None,'E_UNSUPPORTED','extended constant expression requires pinned actual ordinary core evaluation',w.loc(n))
   pending.append((n,ct,w.loc(n)));indices.append(i)
 if pending:
  for i,v in zip(indices,evaluator.evaluate_many(a,pending)):out[i]=v
 return out
def extent_value(a,n,evaluator,where):
 if isinstance(n,c_ast.Constant):_,v=w.number(a,n)
 else:
  need(evaluator is not None,'E_UNSUPPORTED','extended constant extent requires pinned actual ordinary core evaluation',where)
  # At this positive bounded extent interface negative C values convert to
  # uint64 high bits and cannot pass the positive <= MAX_EXTENT range check.
  v=int(evaluator.evaluate(a,n,a.type('unsigned long'),where)['bits_hex'],16)
 need(0<v<=MAX_EXTENT,'E_RESOURCE','fixed extent outside bound',where);return v
def composite_extent(previous,declared,where):
 # A complete declaration only constrains another complete declaration.
 # Never enlarge an already completed type, nor use another TU to infer
 # the effective extent of an incomplete definition in this TU.
 need(previous is None or declared is None or previous==declared,'E_ABI','incompatible complete C array extent',where)
 return previous if declared is None else declared
def data_shape(a,d,prior_extent,evaluator=None):
 need(not d.align and not d.funcspec and d.bitsize is None and set(d.quals)<= {'const'},'E_UNSUPPORTED','ordinary const or mutable nonvolatile data only',w.loc(d))
 t=copy.deepcopy(d.type);extent=None;array=isinstance(t,c_ast.ArrayDecl)
 if array:
  need(not t.dim_quals,'E_UNSUPPORTED','ordinary fixed or incomplete array extent',w.loc(d))
  if t.dim is not None:extent=extent_value(a,t.dim,evaluator,w.loc(d))
  t=t.type
 declared_extent=extent
 need(isinstance(t,c_ast.TypeDecl)and set(t.quals)<= {'const'} and set(t.quals)==set(d.quals),'E_UNSUPPORTED','ordinary scalar/fixed array no pointer or unsupported qualifiers')
 mutable='const'not in d.quals;t.quals=[];ct=w.ast_type(a,t)
 role='definition' if d.init is not None else 'declaration' if d.storage==['extern'] else 'tentative_definition'
 # Keep the old explicit subset for initialized extern and mixed linkage.
 need(d.storage in ([],['static'])or role=='declaration','E_UNSUPPORTED','initialized extern excluded from this closed profile',w.loc(d))
 extent=composite_extent(prior_extent,declared_extent,w.loc(d)) if array else None
 need(not(array and role=='tentative_definition' and d.storage==['static'] and extent is None),'E_ABI','internal-linkage incomplete tentative array requires a complete type',w.loc(d))
 value=None;count=None;zeros=0
 if role=='definition':
  if not array:value=initializer_values(a,ct,[d.init],evaluator)[0]
  else:
   need(isinstance(d.init,c_ast.InitList)and bool(d.init.exprs),'E_UNSUPPORTED','nonempty positional integer initializer list; no string/designator initializer',w.loc(d))
   count=len(d.init.exprs)
   if extent is None:extent=count;need(0<extent<=MAX_EXTENT,'E_RESOURCE','inferred initializer extent outside bound')
   need(count<=extent,'E_ABI','excess fixed array initializer elements',w.loc(d))
   zeros=extent-count
   value={'op':'list','items':initializer_values(a,ct,d.init.exprs,evaluator)+[w.literal(ct,0)for _ in range(zeros)]}
 origin=(('explicit_literal'if isinstance(d.type.dim,c_ast.Constant)else 'explicit_checked_constant_expression')if declared_extent is not None else 'prior_same_tu_composite'if prior_extent is not None and array else 'inferred_full_initializer'if role=='definition'and array else 'incomplete_declaration'if array else 'scalar')
 info={'array':array,'declared_extent':declared_extent,'resolved_definition_extent':extent if role=='definition'and array else None,'extent_origin':origin}
 if role=='definition'and array:info.update({'explicit_initializer_count':count,'zero_fill_count':zeros})
 return {'c_type':ct.name,'type':ct.descriptor(),'extent':extent,'mutable':mutable},value,info,role
def view_signature(a,d,enabled,evaluator=None):
 q=copy.deepcopy(d);q.storage=[];views={}
 for p in q.type.args.params if q.type.args is not None else []:
  if isinstance(p,c_ast.Decl)and isinstance(p.type,c_ast.ArrayDecl):
   need(enabled,'E_UNSUPPORTED','explicit bounded-view profile required for array parameters',w.loc(p))
   t=p.type;need(p.name and t.dim_quals==['static']and t.dim is not None and not p.storage and not p.init and not p.align and p.bitsize is None,'E_UNSUPPORTED','explicit T p[static N] with fixed constant N required',w.loc(p))
   extent=extent_value(a,t.dim,evaluator,w.loc(p))
   et=t.type;need(isinstance(et,c_ast.TypeDecl)and set(et.quals)<= {'const'}and set(p.quals)==set(et.quals),'E_UNSUPPORTED','ordinary integral element, const view optional, no pointer/volatile/restrict',w.loc(p))
   ro='const'in et.quals;et=copy.deepcopy(et);et.quals=[];ct=w.ast_type(a,et)
   views[p.name]={'c_type':ct.name,'type':ct.descriptor(),'minimum_extent':extent,'read_only':ro}
   et.type.names=['long'];p.type=et;p.quals=[]
 ps,rt=w.signature(a,q);need(all(not w.reserved(n)for n,t in ps),'E_SCOPE','implementation symbol permission never applies to ordinary parameter names',w.loc(d));return ps,rt,views,q

def stored_views(m):
 if m.get('schema')!=VIEWMAP:return {}
 return {m['functions'][k]['id']:{r['base_port_id']:r for r in v.values()}for k,v in m['view_ports'].items()}

class Project:
 def __init__(self,path,constant_evaluator_factory=None):
  self.path=Path(path).absolute();self.root=self.path.parent.resolve()
  self.doc=old.parse(old.read_regular(self.root,self.path.name));d=self.doc
  need(isinstance(d,dict)and set(d)-{'preprocess','view_profile','project_angle_headers','project_header_implementation_macros','project_header_implementation_symbols','implementation_symbol_toolchain'}=={'schema','project_id','abi','units','headers','entry'} and d['schema']==SCHEMA and isinstance(d['project_id'],str)and old.ID.fullmatch(d['project_id']),'E_SCHEMA','exact explicit width project manifest required')
  need('project_angle_headers'not in d or 'preprocess'in d,'E_PROFILE','explicit project angle mapping requires closed actual CPP')
  need('project_header_implementation_macros'not in d or 'preprocess'in d,'E_PROFILE','explicit implementation header macro ownership requires closed actual CPP')
  need('implementation_symbol_toolchain'not in d or ('project_header_implementation_symbols'in d and 'preprocess'not in d),'E_PROFILE','structural implementation symbol toolchain pin only for exact checked C rendering')
  need('project_header_implementation_symbols'not in d or 'preprocess'in d or 'implementation_symbol_toolchain'in d,'E_PROFILE','implementation symbols need exact closed CPP or checked rendering toolchain pin')
  self.view_mode='view_profile'in d;need(not self.view_mode or d['view_profile']==VIEWPROFILE,'E_PROFILE','explicit known bounded view profile required')
  self.abi=d['abi'];self.a=w.abi_for(self.abi);self.constant_eval=constant_evaluator_factory(self.abi)if constant_evaluator_factory is not None else None;ids=set();self.raw={};self.units={};self.headers={};self.guards={};self.includes=[];self.origins={};self.fns={};self.data={};self.implementation_symbols={};self.implementation_sites={};self.implementation_predefines=None;self.implementation_toolchain=None
  for kind,suffix in [('units','.c'),('headers','.h')]:
   need(isinstance(d[kind],list)and len(d[kind])<=128,'E_RESOURCE','bounded manifest')
   for row in d[kind]:
    need(exact(row,'id','path')and isinstance(row['id'],str)and old.ID.fullmatch(row['id'])and row['id']not in ids,'E_SCHEMA','unique stable unit/header ID')
    p=str(old.safe_rel(row['path']));need(p.endswith(suffix)and p not in self.raw and PurePosixPath(p).name not in ('bind_checked_width.h','bind_checked32.h'),'E_INPUT','unique explicit project path')
    self.raw[p]=old.read_regular(self.root,p);ids.add(row['id']);(self.units if kind=='units'else self.headers)[row['id']if kind=='units'else p]=p if kind=='units'else row['id']
  need(self.units and sum(map(len,self.raw.values()))<=MAX,'E_RESOURCE','closed bounded project')
  e=d['entry'];need(exact(e,'linkage','symbol','unit')and e['linkage']in ('external','internal')and isinstance(e['symbol'],str)and (e['unit']is None if e['linkage']=='external'else e['unit']in self.units),'E_SCHEMA','exact entry linkage/identity')
  self.cpp=None
  self.width_comment_pattern=w.base.comment_pattern;self.guard_reader=old.head_guard;self.safe_rel=old.safe_rel;self.width_typedefs=dict(w.ALIASES);self.width_macro_types=w.MACRO_TYPES
  if 'preprocess'in d:
   need(not any(PurePosixPath(n).name in cpp.STD for n in self.raw),'E_INPUT','project paths may not shadow pinned ABI headers')
   self.cpp=cpp.preflight(self,d['preprocess']);self.implementation_symbols=self.cpp['implementation_symbol_owners'];self.implementation_predefines=self.cpp['predefined'];self.implementation_toolchain=self.cpp['pins'];self.validate_entry();self.helpers={};self.parse_all();return
  if 'project_header_implementation_symbols'in d:
   need(not any(PurePosixPath(n).name in cpp.STD for n in self.raw),'E_INPUT','project paths may not shadow pinned ABI headers')
   exact_toolchain,driver,cc1,caps=cpp.identity(self.abi)
   need(d['implementation_symbol_toolchain']==exact_toolchain,'E_ENGINE','exact structural implementation symbol toolchain pin differs')
   macros,symbols,self.implementation_predefines=cpp.implementation_owners(self,driver,cc1,caps);need(not macros and bool(symbols),'E_PROFILE','structural implementation symbols require nonempty authorized declarations, no macros')
   self.implementation_symbols={n:self.headers[q]for n,q in sorted(symbols.items())};self.implementation_toolchain=exact_toolchain
  self.validate_entry()
  self.lines={p:old.strip(b.decode('utf8'),p)for p,b in self.raw.items()};seen={}
  for p in self.headers:
   g,ls=old.head_guard(self.lines[p],p);self.guards[p]=g;self.lines[p]=ls
   if g:need(g not in seen,'E_UNSUPPORTED','duplicate include guard');seen[g]=p
  for p,ls in self.lines.items():
   for g in seen:need(not any(re.search(r'\b'+re.escape(g)+r'\b',l)for l in ls),'E_UNSUPPORTED','include guard used as semantic macro',p)
  self.helpers={};self.parse_all()
 def validate_entry(self):
  e=self.doc['entry'];need(not w.reserved(e['symbol'])or (e['linkage']=='external'and e['symbol']in self.implementation_symbols),'E_SCHEMA','entry must be ordinary or explicitly authorized external implementation symbol')
 def implementation_admission(self):
  return {'owners':self.implementation_symbols,'actual_declaration_sites':self.implementation_sites,'actual_detached_predefines':self.implementation_predefines,'toolchain':self.implementation_toolchain,'mode':'actual_closed_CPP'if self.cpp is not None else'exact_checked_C_rendering','scope':'explicit header-owned external declarations only; no host symbol, local or dynamic address grant'}
 def expand(self,u):
  if self.cpp is not None:
   rows=cpp.expand(self,u);return self.parse_rows(u,rows,False)
  seen=set();stack=[];std=set();helpers=False;rows=[];assertions=0
  def file(p):
   nonlocal helpers,assertions
   need(p not in stack and len(stack)<32,'E_UNSUPPORTED','cyclic/too deep include',p)
   if self.guards.get(p)and p in seen:return
   seen.add(p);stack.append(p)
   for i,l in enumerate(self.lines[p],1):
    where=f'{p}:{i}'
    if l.lstrip().startswith(('#','%:')):
     m=re.fullmatch(r'\s*#\s*include\s*(<stdint\.h>|<stdbool\.h>|<limits\.h>|"[^"\r\n]+")\s*',l)
     need(m is not None,'E_UNSUPPORTED','unknown macro/directive; actual CPP not yet supported',where);t=m[1]
     if t.startswith('<'):std.add(t)
     elif t=='"bind_checked_width.h"':
      q=(self.root/PurePosixPath(p).parent/'bind_checked_width.h')
      # The generated checked C view uses actual adjacent exact adapter.
      need(q.is_file()and not q.is_symlink()and rawsha(q)==rawsha(H/'bind_checked_width.h'),'E_PIN','exact adjacent generated width helper required',where);helpers=True
     else:
      rel=str(old.safe_rel(t[1:-1]));local=str(PurePosixPath(p).parent/rel);selected=None
      for x in dict.fromkeys((local,rel)):
       if x in self.headers:selected=x;break
       need(not os.path.lexists(self.root/x),'E_REF','undeclared file shadows include '+x,where)
      need(selected is not None,'E_REF','header outside explicit manifest',where);self.includes.append({'unit_id':u,'from':p,'to_header_id':self.headers[selected],'line':i});file(selected)
     rows.append(('',p,i))
    elif l.strip()==f'_Static_assert((CHAR_MIN < 0) == {int(self.a.plain_char_signed)}, "Bind explicit char ABI");':
     assertions+=1;rows.append(('',p,i))
    else:rows.append((l,p,i))
    need(len(rows)<=200000,'E_RESOURCE','expanded source line count')
   stack.pop()
  file(self.units[u]);need(helpers and assertions==1 or not helpers and assertions==0,'E_ABI','generated checked width requires exact char assertion')
  need(helpers or {'<stdint.h>','<stdbool.h>','<limits.h>'}<=std,'E_UNSUPPORTED','explicit fixed ABI standard headers required')
  need(sum(len(x[0].encode())for x in rows)<=MAX,'E_RESOURCE','expanded TU source size')
  return self.parse_rows(u,rows,helpers)
 def parse_rows(self,u,rows,helpers):
  prefix='; '.join('typedef '+v+' '+k for k,v in w.ALIASES)+'; typedef _Bool bool;\n'
  if self.cpp is None:
   try:tree=c_parser.CParser().parse(prefix+'\n'.join(x[0]for x in rows),filename=u)
   except Exception as e:raise w.BridgeError('E_SYNTAX',str(e),u)
   self.origins[u]=[(p,i)for _,p,i in rows];return tree.ext[len(w.ALIASES)+1:],helpers
  # Actual CPP already expanded bool and all standard macros. Only stdint
  # typedefs are synthetic, inserted at the actual first capsule entry in
  # the original token order, not globally predeclared before user code.
  rows=list(rows);at=self.cpp['units'][u]['stdint_type_prelude_before_source_row'];synthetic_line=None
  if at is not None:
   rows.insert(at,('; '.join('typedef '+v+' '+k for k,v in w.ALIASES)+';','<derived-stdint-type-capsule>',0));synthetic_line=at+2
  try:tree=c_parser.CParser().parse('\n'+'\n'.join(x[0]for x in rows),filename=u)
  except Exception as e:raise w.BridgeError('E_SYNTAX',str(e),u)
  self.origins[u]=[(p,i)for _,p,i in rows]
  synthetic=[n for n in tree.ext if synthetic_line is not None and n.coord and n.coord.line==synthetic_line]
  if at is not None:need(len(synthetic)==len(w.ALIASES)and all(isinstance(n,c_ast.Typedef)and n.name==k for n,(k,_)in zip(synthetic,w.ALIASES)),'E_PIN','exact actual ordered stdint type capsule projection')
  nodes=[n for n in tree.ext if n not in synthetic]
  # These identifiers are standard macros, not implicit builtins in an
  # actual CPP source. If a header was absent or included too late the
  # tokens remain unexpanded; do not recognize them in body_engine as the
  # structural no-CPP pinned constants.
  forbidden=set(self.cpp['reserved_unexpanded'])
  class NoImplicitMacros(c_ast.NodeVisitor):
   def visit_ID(self,n):need(n.name not in forbidden,'E_REF','standard macro not expanded by an actual visible capsule: '+n.name,str(self_outer.site(u,n)))
   def visit_Decl(self,n):
    need(n.name not in forbidden,'E_REF','unexpanded standard macro cannot be used as project name',str(self_outer.site(u,n)));self.generic_visit(n)
   def visit_IdentifierType(self,n):
    need('bool'not in n.names,'E_REF','bool macro requires actual visible stdbool capsule',str(self_outer.site(u,n)))
  self_outer=self;v=NoImplicitMacros()
  for n in nodes:v.visit(n)
  return nodes,helpers
 def site(self,u,n):
  c=n.coord
  p,i=self.origins[u][c.line-2]if c and 0<=c.line-2<len(self.origins[u])else (self.units[u],0)
  return {'unit_id':u,'path':p,'line':i,'column':c.column if c else 0}
 def parse_all(self):
  for u in sorted(self.units):
   ns,helpers=self.expand(u);self.helpers[u]=helpers;visible={};unit_data={};implementation_visible=set()
   need(self.cpp is not None or not self.implementation_symbols or helpers,'E_PROFILE','structural implementation symbols require actual exact adjacent checked C helper in every TU')
   for node in ns:
    isfn=isinstance(node,c_ast.FuncDef);d=node.decl if isfn else node;loc=self.site(u,d)
    need(isinstance(d,c_ast.Decl)and d.name and (not w.reserved(d.name)or d.name in self.implementation_symbols)and d.storage in ([],['extern'],['static']),'E_UNSUPPORTED','ordinary closed functions or explicit scalar/fixed array',str(loc))
    link='internal'if d.storage==['static']else'external';k=key(u,d.name,link)
    if d.name in self.implementation_symbols:
     need(link=='external','E_ABI','implementation symbol authorization is external linkage only',str(loc))
     if loc['path']in self.headers:
      need(self.headers[loc['path']]==self.implementation_symbols[d.name],'E_REF','implementation declaration must belong to its exact authorized HeaderID',str(loc))
      need(not isfn and (isinstance(d.type,c_ast.FuncDecl)or (d.storage==['extern']and d.init is None)),'E_REF','implementation header may only contain a real external declaration, never storage or function definition',str(loc))
      site={z:loc[z]for z in ('path','line','column')}
      need(self.implementation_sites.get(d.name,site)==site,'E_REF','implementation symbol requires one actual header declaration site',str(loc))
      need(all(k==d.name or v!=site for k,v in self.implementation_sites.items()),'E_REF','one actual declaration site cannot identify different implementation symbols',str(loc))
      self.implementation_sites[d.name]=site;implementation_visible.add(d.name)
     else:
      need(d.name in implementation_visible,'E_REF','actual authorized implementation header declaration must precede TU declaration/definition',str(loc))
    need(d.name not in visible or visible[d.name]==k,'E_ABI','mixed internal/external declaration',str(loc));visible[d.name]=k
    common={'linkage':link,'symbol':d.name,'definition':None,'declarations':[]}
    if isinstance(d.type,c_ast.FuncDecl):
     need(k not in self.data,'E_ABI','function/data kind conflict');ps,rt,views,q=view_signature(self.a,d,self.view_mode,self.constant_eval)
     sig=([{'bounded_view':views[n]}if n in views else t.name for n,t in ps],rt.name);r=self.fns.setdefault(k,{**common,'signature':sig})
     need(r['signature']==sig,'E_ABI','incompatible canonical C rank/signature: '+k,str(loc))
     if isfn:
      need(r['definition']is None and loc['path']not in self.headers,'E_REF','one actual function definition owned by TU',str(loc))
      r['definition']={'unit_id':u,'node':node,'params':ps,'returns':rt,'views':views,'scalar_decl':q,'visible':dict(visible),'site':loc}
    else:
     need(not isfn and k not in self.fns,'E_ABI','data/function conflict')
     local=unit_data.setdefault(k,{'extent':None,'owner':None,'value':None,'tentatives':[]})
     shape,val,info,role=data_shape(self.a,d,local['extent'],self.constant_eval);r=self.data.setdefault(k,{**common,'shape':copy.deepcopy(shape),'array':info['array']})
     need(len(self.data)<=128,'E_RESOURCE','bounded data objects')
     need(r['array']==info['array']and all(r['shape'][z]==shape[z]for z in ('c_type','type','mutable')),'E_ABI','incompatible C data rank/qualifier/kind: '+k,str(loc))
     local['extent']=composite_extent(local['extent'],shape['extent'],str(loc))
     r['shape']['extent']=composite_extent(r['shape']['extent'],local['extent'],str(loc))
     row={**loc,'role':role,**info};r['declarations'].append(row)
     if role!='declaration':
      need(loc['path']not in self.headers,'E_REF','storage definition or tentative owner must be in actual TU source',str(loc))
      if role=='definition':
       need(local['owner']is None,'E_REF','one initialized storage definition in a TU',str(loc))
       local['owner']=loc;local['value']=val
      else:local['tentatives'].append(row)
     continue
    r['declarations'].append({**loc,'role':'definition'if isfn else'declaration'})
   # C completes remaining tentative definitions at the end of *this* TU.
   # A local initialized definition absorbs its same-TU tentatives, but a
   # second storage-owning TU is a conflict even if its value is identical.
   for k,local in unit_data.items():
    r=self.data[k];extent=local['extent'];owner=local['owner'];value=local['value'];ts=local['tentatives']
    if owner is None and ts:
     first=ts[0];owner={z:first[z]for z in ('unit_id','path','line','column')}
     if r['array']and extent is None:extent=1
     ct=self.a.type(r['shape']['c_type'])
     value={'op':'list','items':[w.literal(ct,0)for _ in range(extent)]}if r['array']else w.literal(ct,0)
     for row in ts:
      row['completion']='zero_initialized_at_end_of_owning_tu'
      if r['array']:row['resolved_definition_extent']=extent;row['zero_fill_count']=extent
    elif owner is not None:
     for row in ts:row['completion']='absorbed_by_initialized_definition_in_same_tu'
    if owner is not None:
     need(r['definition']is None,'E_REF','multiple storage-owning translation units: '+k,str(owner))
     r['shape']['extent']=composite_extent(r['shape']['extent'],extent,str(owner))
     r['definition']=owner;r['value']=value
  need(set(self.implementation_symbols)==set(self.implementation_sites),'E_REF','every authorized implementation symbol requires actual unique owner header declaration')
  need(0<len(self.fns)<=512 and len(self.data)<=128 and sum(d['shape']['extent']or 1 for d in self.data.values())<=MAX_ELEMENTS,'E_RESOURCE','bounded functions/data objects')
  need(all(r['definition']is not None for r in [*self.fns.values(),*self.data.values()])and entrykey(self.doc)in self.fns,'E_REF','every declaration and entry requires exactly one definition')
  need(all(not r['array']or type(r['shape']['extent'])is int and len(r['value']['items'])==r['shape']['extent']for r in self.data.values()),'E_ABI','complete object extent must equal materialized owner initializer extent')
  if self.view_mode:
   need(not self.fns[entrykey(self.doc)]['definition']['views']and any(r['definition']['views']for r in self.fns.values()),'E_UNSUPPORTED','bounded view root must retain scalar entry and at least one explicit view definition')
 def locals(self,k):
  d=self.fns[k]['definition'];out=dict(d['params']);v=d['visible']
  need(all(n not in v and not w.reserved(n)for n in out),'E_SCOPE','parameter shadows declared object')
  for st in d['node'].body.block_items or []:
   if isinstance(st,c_ast.Decl):
    n=st.name;need(n and n not in out and n not in v and not w.reserved(n)and not st.storage and not st.quals and not st.align and st.bitsize is None,'E_UNSUPPORTED','unique ordinary outer scalar local')
    out[n]=w.ast_type(self.a,st.type)
  return out
 def identities(self,prior=None):
  e=entrykey(self.doc);f={};data={};viewrows={};mut=any(r['shape']['mutable']for r in self.data.values())
  if prior is not None:
   need(exact(prior,*MAPKEYS,*(['view_ports']if self.view_mode else []),*(['implementation_symbols']if self.implementation_symbols else [])) and prior.get('implementation_symbols',{})==self.implementation_symbols and prior['schema']==(VIEWMAP if self.view_mode else MAP) and prior['profile']==PROFILE and prior['abi']==w.abi_doc(self.abi)and prior['project_id']==self.doc['project_id']and prior['unit_ids']==sorted(self.units)and prior['entry']==e and set(prior['functions'])==set(self.fns)and set(prior['data'])==set(self.data)and re.fullmatch(r'[0-9a-f]{64}',prior['source_sha256']),'E_MAP','exact pinned prior width project identities; no implicit migration')
  for k,r in sorted(self.fns.items()):
   d=r['definition'];ls=self.locals(k);lr={n:w.smap(t,old.uuidid('local'))for n,t in ls.items()}
   for n,t in d['params']:lr[n]=w.smap(t,old.uuidid('port'))
   row={'unit_id':d['unit_id'],'linkage':r['linkage'],'symbol':r['symbol'],'id':old.uuidid('def'),'ports':[{'name':n,**lr[n]}for n,t in d['params']],'locals':lr,'returns':w.smap(d['returns'],'return')}
   if prior is not None:
    q=prior['functions'][k]
    need(exact(q,*row.keys())and all(q[z]==row[z]for z in ('unit_id','linkage','symbol','returns'))and [(p['name'],p['c_type'],p['type'])for p in q['ports']]==[(p['name'],p['c_type'],p['type'])for p in row['ports']]and {n:(z['c_type'],z['type'])for n,z in q['locals'].items()}=={n:(z['c_type'],z['type'])for n,z in lr.items()},'E_MAP','stable scope/rank/port/local type changed: '+k);row=copy.deepcopy(q)
   need(validid(row['id'])and all(validid(z['id'])for z in row['locals'].values()),'E_MAP','invalid stable local/definition ID')
   f[k]=row
   if d['views']:
    viewrows[k]={n:{**v,'base_port_id':row['locals'][n]['id'],'cell_port_id':'view-cell-'+row['locals'][n]['id']}for n,v in sorted(d['views'].items())}
  if prior is not None and self.view_mode:need(prior['view_ports']==viewrows,'E_MAP','stable source view rank/minimum extent/permission/base+cell ports changed')
  for k,r in sorted(self.data.items()):
   row={'unit_id':r['definition']['unit_id'],'linkage':r['linkage'],'symbol':r['symbol'],'id':old.uuidid('data'),**r['shape']}
   if prior is not None:
    q=prior['data'][k];need(exact(q,*row.keys())and all(q[z]==row[z]for z in row if z!='id'),'E_MAP','stable data owner/rank/extent/mutability changed: '+k);row=copy.deepcopy(q)
   need(validid(row['id']),'E_MAP','invalid stable DataID');data[k]=row
  wrapper=(prior['instance_entry_id']if prior is not None else old.uuidid('instancefn'))if mut else None
  need((not mut and wrapper is None and (prior is None or prior['instance_entry_id']is None))or(mut and validid(wrapper)),'E_MAP','exact explicit root lifecycle identity')
  ids=[r['id']for r in [*f.values(),*data.values()]]+([wrapper]if mut else [])
  need(len(ids)==len(set(ids)),'E_MAP','duplicate definition/DataID/root')
  m={'schema':VIEWMAP if self.view_mode else MAP,'profile':PROFILE,'abi':w.abi_doc(self.abi),'project_id':self.doc['project_id'],'unit_ids':sorted(self.units),'entry':e,'functions':f,'data':data,'instance_entry_id':wrapper,'source_sha256':'0'*64}
  if self.implementation_symbols:m['implementation_symbols']=dict(self.implementation_symbols)
  if self.view_mode:
   m['view_ports']=viewrows
   allids=[*ids,*[z['id']for r in f.values()for z in r['locals'].values()]]
   need(not any(z.startswith(('view-cell-','projection-'))for z in allids),'E_MAP','view-generated namespace collision')
   vp=[z['base_port_id']for r in viewrows.values()for z in r.values()];need(len(vp)==len(set(vp))and not set(vp)&set(ids),'E_MAP','view base port identity must be globally distinct from view/data definitions')
  return m
 def convert(self,prior=None):
  m=self.identities(prior);f=m['functions'];data=m['data'];used={n for k in f for n in f[k]['locals']};names={}
  for i,k in enumerate(sorted([*f,*data])):
   n=f'cproject_{i}'
   while n in used:n='c'+n
   names[k]=n;used.add(n)
  defs=[];protos=[];fm={};helper={}
  for k,r in sorted(self.fns.items()):
   d=r['definition'];fn=copy.deepcopy(d['node']);fn.decl=copy.deepcopy(d['scalar_decl']);old.Project.rename_decl(fn.decl,names[k]);fn.decl.storage=[];visible=d['visible'];locals_=set(f[k]['locals']);u=d['unit_id']
   class Rename(c_ast.NodeVisitor):
    def visit_FuncCall(self,n):
     need(isinstance(n.name,c_ast.ID)and n.name.name not in locals_,'E_REF','indirect or shadowed function call')
     sym=n.name.name
     if sym.startswith('bindw_'):need(self_outer.helpers[u],'E_REF','checked helper requires exact input adapter')
     else:
      need(sym in visible and visible[sym]in f,'E_REF','function must be declared before use in actual TU: '+sym);n.name.name=names[visible[sym]]
     if n.args:self.visit(n.args)
    def visit_ID(self,n):
     if n.name in locals_:return
     if n.name in visible:
      target=visible[n.name];need(target in data,'E_UNSUPPORTED','function value/address not admitted');n.name=names[target]
   self_outer=self;Rename().visit(fn.body);protos.append(copy.deepcopy(fn.decl));defs.append(fn)
   fm[names[k]]={z:copy.deepcopy(f[k][z])for z in ('id','ports','locals','returns')};helper[names[k]]=self.helpers[u]
  sm={'schema':w.PROJECTION,'profile':w.PROFILE,'abi':w.abi_doc(self.abi),'source_sha256':'0'*64,'entry':f[m['entry']]['id'],'functions':fm,'annotations':[]}
  g,updated,notes=w.import_c('',self.abi,sm,parsed=(protos+defs,False,[]),data={names[k]:r for k,r in data.items()},helper_by_fn=helper,expanded_cpp=self.cpp is not None,views_by_fn={names[k]:v for k,v in m.get('view_ports',{}).items()})
  for k,r in f.items():need(updated['functions'][names[k]]==fm[names[k]],'E_MAP','scalar stable identities changed during body lowering')
  return finalize(g,m,{data[k]['id']:self.data[k]['value']for k in data}),m,notes
def private_factories(m):
 """Deterministic generated factory IDs; no extra source object authority.
 Only a non-entry TU's private *fresh allocator* needs a cross-package call.
 The private DataID never becomes exported, and the factory cannot retrieve
 an existing root instance. Generated instance- namespace is forbidden to
 authored map identities by validid().
 """
 root_unit=m['functions'][m['entry']]['unit_id']
 return {r['id']:'instance-init-'+r['id']for r in m['data'].values()if r['mutable']and r['linkage']=='internal'and r['unit_id']!=root_unit}
def factory_def(d):
 return {'params':{},'returns':cell(d),'body':[end(ccall(d['id']))]}
def root_definition(m,req,worker):
 e=m['functions'][m['entry']];ps={z['id']:z['type']for z in e['ports']};factories=private_factories(m);mut=sorted(d['id']for d in m['data'].values()if d['mutable'])
 return {'params':ps,'returns':e['returns']['type'],'body':[bind('instance-'+j,ccall(factories.get(j,j)))for j in mut]+[end(ccall(worker,[*[edge(z['id'],ref(z['id']))for z in e['ports']],*[edge(state(j),ref('instance-'+j))for j in req[worker]]]))]}
def bundle_map(m):
 rows={k:{'def_id':r['id'],'unit_id':r['unit_id'],'linkage':r['linkage']}for k,r in {**m['functions'],**m['data']}.items()}
 e=m['entry'];wrapper=m['instance_entry_id']
 data={r['id']:r for r in m['data'].values()}
 for j,f in private_factories(m).items():
  k='generated-private-factory:'+j
  need(k not in rows and f not in {r['def_id']for r in rows.values()}and f!=wrapper,'E_MAP','generated private factory identity collision')
  rows[k]={'def_id':f,'unit_id':data[j]['unit_id'],'linkage':'external'}
 if wrapper:rows['generated-root']={'def_id':wrapper,'unit_id':rows[e]['unit_id'],'linkage':'external'};e='generated-root'
 return {'project_id':m['project_id'],'unit_ids':m['unit_ids'],'entry':e,'functions':rows}
def finalize(g,m,values):
 defs=g['defs'];data={r['id']:r for r in m['data'].values()};normal=set(defs);mut={i for i,r in data.items()if r['mutable']}
 direct={i:{'reads':set(),'writes':set()}for i in normal};calls={i:set()for i in normal};closed={};views=stored_views(m)
 for i in normal:
  for x in allnodes(defs[i]['body']):
   if x['op']=='call':
    j=x['target'];need(j in normal or j in data and j not in mut,'E_REF','unexpected source call target')
    if j in normal:calls[i].add(j)
   if x['op']=='ref'and x.get('id','').startswith('state-'):
    j=x['id'][6:];need(j in mut,'E_MAP','unexpected fixed global capability');direct[i]['reads'].add(j) # requirement (includes borrowed alias transfers)
   if x['op']=='prim'and x['name']in ('read','write'):
    r=x['args'][0];k=r.get('id','');need(r.get('op')=='ref','E_MAP','unexpected state alias')
    if k.startswith('state-'):
     need(k[6:]in mut,'E_MAP','unknown fixed DataID cap');direct[i]['reads'if x['name']=='read'else'writes'].add(k[6:])
    else:
     known={v['cell_port_id']:v for v in views.get(i,{}).values()};need(k in known and (x['name']=='read'or not known[k]['read_only']),'E_MAP','exact view capability/permission required')
  closed[i]={q:set(v)for q,v in direct[i].items()}
 change=True
 while change:
  change=False
  for i,targets in calls.items():
   for j in targets:
    for q in ('reads','writes'):
     z=closed[i][q]|closed[j][q]
     if z!=closed[i][q]:closed[i][q]=z;change=True
 req={i:sorted(v['reads']|v['writes'])for i,v in closed.items()}
 for i,r in data.items():defs[i]={'params':{},'returns':cell(r)if i in mut else storage(r),'body':[end(prim('alloc',values[i])if i in mut else values[i])]}
 for i in normal:
  f=defs[i];ps={state(j):cell(data[j])for j in req[i]};need(not set(f['params'])&set(ps),'E_MAP','state port collides with original port');f['params'].update(ps)
  def add(x):
   if x.get('op')=='call'and x['target']in normal:x['args']+= [edge(state(j),ref(state(j)))for j in req[x['target']]]
   return x
  f['body']=walk(f['body'],add)
 # No new allocation model: each generated owner-module factory forwards
 # to exactly the one existing private typed constructor.
 for j,f in private_factories(m).items():
  need(f not in defs,'E_MAP','generated private factory identity collision')
  defs[f]=factory_def(data[j])
 wrapper=m['instance_entry_id']
 if wrapper:
  worker=g['entry'];defs[wrapper]=root_definition(m,req,worker);g['entry']=wrapper
 bundle=const.wrap(g,bundle_map(m));m['source_sha256']=sha(bundle)
 return bundle
def import_project(path,prior=None,*,constant_evaluator_factory=None):
 p=Project(path,constant_evaluator_factory);g,m,notes=p.convert(prior)
 notes={**notes,'schema':'bind-c-width-project-import-v1','source_sha256':sha(g),'abi':w.abi_doc(p.abi),'project_manifest_sha256':sha(p.doc),'source_files':{q:hashlib.sha256(v).hexdigest()for q,v in p.raw.items()},'include_edges':p.includes,'data_objects':[{'id':m['data'][k]['id'],'qualified_id':const.qualified(bundle_map(m),k),**r['shape'],'owner':r['definition'],'declarations':r['declarations']}for k,r in sorted(p.data.items())],
        'functions':[{'id':m['functions'][k]['id'],'qualified_id':const.qualified(bundle_map(m),k),'signature':r['signature'],'owner':r['definition']['site'],'declarations':r['declarations']}for k,r in sorted(p.fns.items())],
        'macro_scope':cpp.SCOPE if p.cpp is not None else 'structural include guards and pinned standard constants only; arbitrary macro directives rejected','c_defined_domain_proved':False,
        'lifecycle':'one fresh root instance per invocation; no inter-run persistent C storage or address ABI'}
 factories=private_factories(m)
 if factories:
  notes['private_lifetime_factories']=[{'data_id':j,'factory_id':f,'owner_unit_id':next(r['unit_id']for r in m['data'].values()if r['id']==j),'scope':'generated exported constructor protocol only; produces fresh typed cell, never retrieves existing root state; exact private DataID not exported','root_call_count':1}for j,f in sorted(factories.items())]
 if p.constant_eval is not None and p.constant_eval.uses:notes['constant_evaluation']=p.constant_eval.receipt()
 if p.cpp is not None:notes['preprocessing']=cpp.receipt(p.cpp)
 if p.implementation_symbols:notes['implementation_symbol_admission']=p.implementation_admission()
 if p.view_mode:notes['view_projection']={'profile':VIEWPROFILE,'view_ports':m['view_ports'],'domain':'bare view nonnegative relative i64; explicit literal interior base within proven extent/minimum (one-past permitted), checked signed absolute addition and actual object bounds; same live typed ref, no address or pointer rebind/escape','source_interface':'source view port stable ID represents base offset; derived cell port typed same underlying list; scalar map entries for view parameters are private i64 base projection, not C pointer ABI'}
 return g,m,notes
def project_inverse(bundle,m,*,explicit_rebind=False):
 """Derive a scalar C rendering view, never an independently executed graph."""
 need(exact(m,*MAPKEYS,*(['view_ports']if m.get('schema')==VIEWMAP else []),*(['implementation_symbols']if 'implementation_symbols'in m else []))and m['schema']in (MAP,VIEWMAP) and m['profile']==PROFILE and re.fullmatch(r'[0-9a-f]{64}',m['source_sha256']),'E_MAP','exact width project map required')
 need(m['source_sha256']==sha(bundle)or explicit_rebind,'E_STALE','current source pin and exact prior map required for changed source')
 a=w.abi_for(m['abi']['id']);need(m['abi']==w.abi_doc(m['abi']['id'])and isinstance(m['project_id'],str)and old.ID.fullmatch(m['project_id'])and m['unit_ids']==sorted(set(m['unit_ids']))and all(old.ID.fullmatch(u)for u in m['unit_ids']),'E_MAP','exact ABI/module identities')
 f=m['functions'];data=m['data'];wrapper=m['instance_entry_id']
 need(isinstance(f,dict)and isinstance(data,dict)and m['entry']in f and 0<len(f)<=512 and len(data)<=128,'E_MAP','bounded current map')
 by={v['id']:v for v in f.values()};ds={v['id']:v for v in data.values()}
 need(len(by)==len(f)and len(ds)==len(data)and not set(by)&set(ds)and wrapper not in set(by)|set(ds),'E_MAP','duplicate stable identity')
 impl=m.get('implementation_symbols',{})
 need(isinstance(impl,dict)and ('implementation_symbols'not in m or bool(impl))and len(impl)<=128 and all(cpp.implementation_symbol_spelling(n)and isinstance(h,str)and old.ID.fullmatch(h)and h not in m['unit_ids']for n,h in impl.items()),'E_MAP','exact authorized implementation symbol HeaderIDs')
 need(set(impl)=={r['symbol']for r in [*f.values(),*data.values()]if isinstance(r.get('symbol'),str)and w.reserved(r['symbol'])},'E_MAP','implementation symbol authorization must exactly cover reserved source names')
 for k,r in {**f,**data}.items():
  need(validid(r['id'])and r['unit_id']in m['unit_ids']and r['linkage']in ('internal','external')and (not w.reserved(r['symbol'])or (r['linkage']=='external'and r['symbol']in impl))and k==key(r['unit_id'],r['symbol'],r['linkage']),'E_MAP','canonical stable origin row')
  if k in data:need(exact(r,'unit_id','linkage','symbol','id','c_type','type','extent','mutable')and type(r['mutable'])is bool and a.type(r['c_type']).descriptor()==r['type']and (r['extent']is None or type(r['extent'])is int and 0<r['extent']<=MAX_EXTENT),'E_MAP','ordinary exact data shape')
  else:
   need(exact(r,'unit_id','linkage','symbol','id','ports','locals','returns')and all(validid(z['id'])for z in r['locals'].values()),'E_MAP','ordinary exact function shape')
 need(sum(r['extent']or 1 for r in ds.values())<=MAX_ELEMENTS,'E_RESOURCE','data capacity')
 vf={};vobjs={}
 if m['schema']==VIEWMAP:
  vrows=m['view_ports'];need(isinstance(vrows,dict)and vrows and set(vrows)<=set(f)and m['entry']not in vrows,'E_MAP','exact original static-array view origins; scalar root')
  ids=[*by,*ds,*([wrapper]if wrapper else []),*[z['id']for f0 in f.values()for z in f0['locals'].values()]]
  need(not any(z.startswith(('view-cell-','projection-'))for z in ids),'E_MAP','view namespace collision')
  for k,rows in vrows.items():
   owner=f[k];i=owner['id'];ports={z['name']:z for z in owner['ports']};vf[i]={}
   need(isinstance(rows,dict)and rows and set(rows)<=set(ports),'E_MAP','known original view parameters')
   for n,r in rows.items():
    z=ports[n];j=z['id']
    need(exact(r,'c_type','type','minimum_extent','read_only','base_port_id','cell_port_id')and a.type(r['c_type']).descriptor()==r['type']and type(r['minimum_extent'])is int and 0<r['minimum_extent']<=MAX_EXTENT and type(r['read_only'])is bool and r['base_port_id']==j and r['cell_port_id']=='view-cell-'+j and z['type']==w.keydesc('i64')and z['c_type']=='long'and j not in set(by)|set(ds)|set(vobjs)|{wrapper},'E_MAP','exact static view rank/minimum/permission/logical base/cell identity')
    vf[i][j]=r
    vobjs[j]={'id':j,'symbol':n,'unit_id':owner['unit_id'],'extent':r['minimum_extent'],'mutable':not r['read_only'],'c_type':r['c_type'],'type':r['type'],'view':True,'cell_port_id':r['cell_port_id'],'owner_definition':i}
 objs={**ds,**vobjs}
 pure={i for i,r in ds.items()if not r['mutable']};mut=set(ds)-pure
 need((bool(mut)and validid(wrapper))or(not mut and wrapper is None),'E_MAP','ordinary root lifecycle')
 g=const.unwrap(bundle,bundle_map(m));defs=g['defs'];base={};initializers={};scalar={'schema':1,'entry':f[m['entry']]['id'],'defs':base};special={};ordered=[];purecall=[]
 def literal_c(x,t):
  if t['kind']=='bool':
   need(exact(x,'op','value')and x['op']=='const'and type(x['value'])is bool,'E_MAP','exact current bool literal initializer')
   return 'true'if x['value']else'false'
  need(exact(x,'op','type','bits_hex')and x['op']=='const_int'and x['type']==t and re.fullmatch(r'[0-9a-f]{'+str(t['bits']//4)+r'}',x['bits_hex']),'E_MAP','exact current typed literal initializer');return '0x'+x['bits_hex']+'ULL'
 for i,d in ds.items():
  fn=defs[i];need(exact(fn,'params','returns','body')and fn['params']=={} and fn['returns']==(cell(d)if i in mut else storage(d))and len(fn['body'])==1 and exact(fn['body'][0],'op','value')and fn['body'][0]['op']=='end','E_MAP','exact DataID constructor required')
  x=fn['body'][0]['value']
  if i in mut:
   need(exact(x,'op','name','args')and x['op']=='prim'and x['name']=='alloc'and len(x['args'])==1,'E_MAP','mutable DataID must allocate exact initializer');x=x['args'][0]
  def lv(y):return '('+d['c_type']+')'+literal_c(y,d['type'])
  if d['extent']is None:initializers[i]=lv(x)
  else:
   need(exact(x,'op','items')and x['op']=='list'and len(x['items'])==d['extent'],'E_MAP','fixed extent/current initializer changed');initializers[i]='{'+', '.join(lv(y)for y in x['items'])+'}'
  for op in ('read','write')if i in mut else ('read',):
   sid='projection-'+op+'-'+i;need(sid not in set(by)|set(ds)|{wrapper},'E_MAP','scaffold collision')
   ps={'index':w.keydesc('i64')}if d['extent']is not None else {}
   if op=='write':ps['value']=d['type'];ordered.append(sid)
   elif i in pure and d['extent']is None:purecall.append(sid)
   x0=w.literal(a.type(d['c_type']),0)if op=='read'else ref('value')
   base[sid]={'params':ps,'returns':d['type'],'body':[end(x0)]};special[sid]=(op,i)
 # Exact alias argument set is derived from actual current function ports.
 # A malicious extra or missing capability/root still fails fresh reimport.
 req={}
 for j,d in vobjs.items():
  for op in ('read','write')if d['mutable']else ('read',):
   sid='projection-'+op+'-'+j;need(sid not in set(by)|set(objs)|{wrapper}and sid not in base,'E_MAP','view rendering scaffold collision')
   ps={'index':w.keydesc('i64')}
   if op=='write':ps['value']=d['type'];ordered.append(sid)
   base[sid]={'params':ps,'returns':d['type'],'body':[end(w.literal(a.type(d['c_type']),0)if op=='read'else ref('value'))]};special[sid]=(op,j)
 for i,r in by.items():
  d=defs[i];ps={**{z['id']:z['type']for z in r['ports']},**{v['cell_port_id']:{'cell':{'list':v['type']}}for v in vf.get(i,{}).values()}};need(exact(d,'params','returns','body')and d['returns']==r['returns']['type']and all(d['params'].get(p)==t for p,t in ps.items()),'E_MAP','ordinary stable scalar/view interface changed')
  extra={p:t for p,t in d['params'].items()if p not in ps};need(all(p.startswith('state-')and p[6:]in mut and t==cell(ds[p[6:]])for p,t in extra.items()),'E_MAP','unexpected state ports');req[i]=sorted(p[6:]for p in extra)
 # The public generated construction edge is derived, not an editable C
 # symbol or independently configurable backend. An edited ordinary graph
 # must preserve its exact owner/type/single allocator target.
 for j,factory_id in private_factories(m).items():
  need(same(defs[factory_id],factory_def(ds[j])),'E_MAP','generated private factory must call exactly its owning private DataID constructor')
 expectedroot=m['instance_entry_id']
 if expectedroot:
  worker=f[m['entry']]['id'];need(same(defs[expectedroot],root_definition(m,req,worker)),'E_MAP','fresh root lifetime/alias wiring changed')
 for i,row in by.items():
  views=vf.get(i,{});writable=[*req[i],*[j for j,r in views.items()if not r['read_only']]]
  cap={state(j):j for j in req[i]};cap.update({r['cell_port_id']:j for j,r in views.items()})
  sink_ids={'state-write-'+j:j for j in writable};ix_ids={'array-index-'+j:j for j in writable if objs[j]['extent']is not None};vl_ids={'array-value-'+j:j for j in ix_ids.values()};generated=set(sink_ids)|set(ix_ids)|set(vl_ids)|set(cap)
  need(not generated&{z['id']for z in row['locals'].values()},'E_MAP','state-generated ID collision with original locals')
  generated|=set(views)
  def cap_id(j):return objs[j]['cell_port_id']if j in views else state(j)
  def capref(x):
   need(exact(x,'op','id')and x['op']=='ref'and x['id']in cap,'E_MAP','exact same instance cap required');return cap[x['id']]
  def index(x):
   need(exact(x,'op','to','mode','value')and x['op']=='cast_int'and x['to']==w.keydesc('i64')and x['mode']=='checked','E_MAP','exact checked nonnarrowing index required');return {**x,'value':expr(x['value'])}
  def pointer_offset(x):
   need(exact(x,'op','type','bits_hex')and x['op']=='const_int'and x['type']==w.keydesc('i64')and re.fullmatch(r'[0-9a-f]{16}',x['bits_hex']),'E_MAP','explicit i64 literal view/array offset, not an address')
   n=int(x['bits_hex'],16);need(0<=n<=MAX_EXTENT,'E_BOUNDS','view/array offset outside literal bound');return n
  def index_form(x,j,staged=None):
   # Legacy direct fixed array and legacy bare view retain their old exact
   # graph. New explicit interior is distinguished by the checked absolute
   # addition shape and independently proved literal base formation.
   need(isinstance(x,dict),'E_MAP','relative index must be an ordinary checked expression')
   d=objs[j];is_view=j in views
   if staged is not None:
    old=w.view_safe_index(a,ref(j),staged)if is_view else staged
    if same(x,old):return None,staged
   elif not is_view and x.get('op')=='cast_int':return None,index(x)
   elif is_view and x.get('op')=='prim'and x.get('name')=='select':
    need(exact(x,'op','name','args')and len(x['args'])==3,'E_MAP','exact nonnegative relative view bounds')
    c=x['args'][0];need(exact(c,'op','operator','args')and len(c['args'])==2,'E_MAP','exact relative index proof shape');rel=c['args'][0]
    need(same(x,w.view_safe_index(a,ref(j),rel)),'E_MAP','view index must retain checked same base and relative lower bound')
    return None,index(rel)
   need(exact(x,'op','operator','overflow','args')and x['op']=='int_binary'and x['operator']=='add'and x['overflow']=='checked'and len(x['args'])==2,'E_MAP','exact checked same-object absolute index addition required')
   b,rel=x['args']
   if is_view:
    if b==ref(j):k=0
    else:
     need(exact(b,'op','operator','overflow','args')and len(b['args'])==2,'E_MAP','exact incoming view literal interior base')
     k=pointer_offset(b['args'][1]);need(k>0 and same(b,w.view_base_add(a,ref(j),k)),'E_MAP','interior base must retain same incoming view offset')
   else:k=pointer_offset(b)
   need(k<=d['extent'],'E_BOUNDS','interior pointer formation exceeds proven extent/minimum')
   need(same(x,w.object_relative_index(a,d,rel,k)),'E_MAP','exact same-object absolute index required')
   if staged is not None:
    need(rel==staged,'E_MAP','ordered array write must use its original staged relative index')
    return k,rel
   return k,index(rel)
  def index_scaffold(op,j,k):
   if k is None:return 'projection-'+op+'-'+j
   d=objs[j];sid='projection-interior-'+op+'-'+sha({'object':j,'offset':k})
   if sid not in special:
    need(sid not in base and sid not in by and sid not in objs and sid!=wrapper,'E_MAP','interior index rendering scaffold collision')
    ps={'index':w.keydesc('i64')}
    if op=='write':ps['value']=d['type'];ordered.append(sid)
    base[sid]={'params':ps,'returns':d['type'],'body':[end(w.literal(a.type(d['c_type']),0)if op=='read'else ref('value'))]};special[sid]=(op,j,k)
   else:need(special[sid]==(op,j,k),'E_MAP','interior rendering identity collision')
   return sid
  def view_argument(baseval,capval,target):
   j=capref(capval);d=objs[j];need(d['extent']is not None and d['c_type']==target['c_type']and d['type']==target['type']and (target['read_only']or d['mutable']),'E_MAP','exact view element rank and authority')
   if j in views:
    if baseval==ref(j):k=0
    else:
     need(exact(baseval,'op','operator','overflow','args')and isinstance(baseval['args'],list)and len(baseval['args'])==2,'E_MAP','forwarded view base shape');k=pointer_offset(baseval['args'][1])
     need(k>0 and same(baseval,w.view_base_add(a,ref(j),k)),'E_MAP','forward only same base with literal checked offset')
   else:k=pointer_offset(baseval)
   need(d['extent']-k>=target['minimum_extent'],'E_BOUNDS','view call minimum remaining extent unproved')
   # Pure scalar rendering-only witness, never actually executed or used as
   # code authority. Actual C reimport must reconstruct exact raw cell/base.
   sid='projection-viewarg-'+sha({'owner':i,'source':j,'offset':k})
   if sid not in special:
    need(sid not in base and sid not in by,'E_MAP','view rendering identity collision')
    base[sid]={'params':{},'returns':w.keydesc('i64'),'body':[end(w.literal(a.type('long'),0))]};special[sid]=('viewarg',j,k);purecall.append(sid)
   else:need(special[sid]==('viewarg',j,k),'E_MAP','view rendering hash collision')
   return ccall(sid)
  def read_source(x):
   if exact(x,'op','name','args')and x['op']=='prim'and x['name']=='read'and len(x['args'])==1:return capref(x['args'][0])
   need(exact(x,'op','target','args')and x['op']=='call'and x['target']in pure and x['args']==[],'E_MAP','ordinary immutable data source required');return x['target']
  def expr(x):
   need(isinstance(x,dict)and isinstance(x.get('op'),str),'E_MAP','ordinary scalar expression required')
   op=x['op']
   if op=='ref':need(x.get('id')not in generated and not str(x.get('id','')).startswith('order-discard-'),'E_MAP','capability or staged/discard temporary escaped');return x
   if op=='call':
    need(exact(x,'op','target','args'),'E_MAP','exact call required');j=x['target']
    if j in pure:
     need(ds[j]['extent']is None and not x['args'],'E_MAP','whole array value or invalid immutable call');return ccall('projection-read-'+j)
    need(j in by,'E_REF','unexpected constructor/dynamic call');ps=[z['id']for z in by[j]['ports']];args=x['args'];n=len(ps)
    targetviews=vf.get(j,{});vports=[p for p in ps if p in targetviews];nv=len(vports)
    need(len(args)==n+nv+len(req[j])and all(exact(z,'port','value')for z in args)and [z['port']for z in args[:n]]==ps,'E_MAP','ordered C scalar/base ports changed')
    need([z['port']for z in args[n:n+nv]]==[targetviews[p]['cell_port_id']for p in vports],'E_MAP','ordered explicit cell companion ports differ')
    need(args[n+nv:]==[edge(state(k),ref(state(k)))for k in req[j]]and all(state(k)in cap for k in req[j]),'E_MAP','call must pass same stable global cell instance')
    capvalues={p:z['value']for p,z in zip(vports,args[n:n+nv])}
    return ccall(j,[edge(z['port'],view_argument(z['value'],capvalues[z['port']],targetviews[z['port']])if z['port']in targetviews else expr(z['value']))for z in args[:n]])
   if op=='prim':
    n=x.get('name');args=x.get('args')
    if n=='get':
     need(exact(x,'op','name','args')and len(args)==2,'E_MAP','direct fixed array get required');j=read_source(args[0]);need(objs[j]['extent']is not None,'E_MAP','indexing wrong data object');k,rel=index_form(args[1],j);return ccall(index_scaffold('read',j,k),[edge('index',rel)])
    if n=='read':
     j=read_source(x);need(objs[j]['extent']is None,'E_MAP','whole array value prohibited');return ccall('projection-read-'+j)
    need(n not in ('alloc','write','put'),'E_MAP','unexpected allocation, resize or write')
   if op=='cast_int':return {**x,'value':expr(x['value'])}
   if 'args'in x:return {**x,'args':[expr(y)for y in x['args']]}
   return x
  def block(rows):
   need(isinstance(rows,list),'E_MAP','ordinary body');out=[];idx=0
   while idx<len(rows):
    s=rows[idx];op=s.get('op');t=s.get('target')if op=='bind'else None
    need(t not in cap and t not in views,'E_MAP','state/view cannot be rebound')
    if t in ix_ids:
     j=ix_ids[t];need(idx+2<len(rows)and exact(s,'op','target','value'),'E_MAP','incomplete ordered array write')
     v,last=rows[idx+1:idx+3];need(exact(v,'op','target','value')and v['op']=='bind'and v['target']=='array-value-'+j,'E_MAP','exact RHS stage')
     capv=ref(cap_id(j))
     lv=last.get('value',{});need(exact(lv,'op','name','args')and lv['op']=='prim'and lv['name']=='write'and len(lv['args'])==2,'E_MAP','exact ordered write operation')
     put=lv['args'][1];need(exact(put,'op','name','args')and put['op']=='prim'and put['name']=='put'and len(put['args'])==3,'E_MAP','exact ordered array put operation')
     ix=put['args'][1];k,_=index_form(ix,j,ref(t))
     expected=bind('state-write-'+j,prim('write',capv,prim('put',prim('read',capv),ix,ref(v['target']))))
     need(same(last,expected),'E_MAP','must read current list after RHS, same alias and exact position')
     out.append(bind('state-write-'+j,ccall(index_scaffold('write',j,k),[edge('index',index(s['value'])),edge('value',expr(v['value']))])));idx+=3;continue
    need(t not in vl_ids,'E_MAP','orphan staged RHS')
    if t in sink_ids:
     j=sink_ids[t];x=s['value'];need(objs[j]['extent']is None and exact(x,'op','name','args')and x['op']=='prim'and x['name']=='write'and len(x['args'])==2 and capref(x['args'][0])==j,'E_MAP','whole array changed or invalid direct scalar write')
     out.append(bind(t,ccall('projection-write-'+j,[edge('value',expr(x['args'][1]))])))
    elif op=='bind':
     if isinstance(t,str)and t.startswith('order-discard-'):need(re.fullmatch(r'order-discard-(0|[1-9][0-9]*)',t)and int(t[14:])<4096,'E_MAP','exact ordered discard identity')
     out.append({**s,'value':expr(s['value'])})
    elif op=='end':out.append({**s,'value':expr(s['value'])})
    elif op=='activate':
     z={**s,'cond':expr(s['cond']),'body':block(s['body'])}
     if 'else'in s:z['else']=block(s['else'])
     out.append(z)
    else:need(False,'E_MAP','unexpected ordinary statement')
    idx+=1
   return out
  base[i]={'params':{z['id']:z['type']for z in row['ports']},'returns':row['returns']['type'],'body':block(defs[i]['body'])}
 sig,env,infer=w.graph_types(scalar,a,pure_calls=purecall,ordered_calls=ordered,rendering_reads={k for k,v in special.items()if v[0]in ('read','viewarg')})
 for i,row in by.items():
  expected={z['id']:w.desc_key(z['type'])for z in row['locals'].values()};actual=env[i];need(all(actual.get(p)==t for p,t in expected.items())and all(p in expected or p.startswith('state-write-')and p[12:]in set(req[i])|set(vf.get(i,{})) or re.fullmatch(r'order-discard-(0|[1-9][0-9]*)',p)and int(p[14:])<4096 for p in actual),'E_MAP','local types or identity changed')
 return a,by,ds,objs,vf,initializers,scalar,special,env,infer
def render_project(bundle,m,*,explicit_rebind=False):
 a,by,ds,objs,vf,initializers,g,special,env,infer=project_inverse(bundle,m,explicit_rebind=explicit_rebind)
 def cname(t):return 'bool'if t=='_Bool'else t
 def expr(x,i):
  row=by[i];ls={z['id']:n for n,z in row['locals'].items()};op=x['op']
  if op=='ref':need(x['id']in ls,'E_MAP','local escape');return ls[x['id']]
  if op=='const':return 'true'if x['value']else'false'
  if op=='const_int':return f"bindw_{w.desc_key(x['type'])}_const(0x{x['bits_hex']}ULL)"
  if op=='call':
   j=x['target'];args={z['port']:z['value']for z in x['args']}
   if j in special:
    op,dat,*rest=special[j];d=objs[dat]
    if op=='viewarg':
     k=rest[0];return d['symbol']if k==0 else '&'+d['symbol']+'['+str(k)+']'
    need(op=='read','E_MAP','unordered data write');base_symbol='('+d['symbol']+' + '+str(rest[0])+')'if rest else d['symbol'];return base_symbol+('['+expr(args['index']['value'],i)+']'if d['extent']is not None else '')
   callee=by[j];return callee['symbol']+'('+', '.join(expr(args[z['id']],i)for z in callee['ports'])+')'
  if op=='cast_int':
   k=infer(x['value'],env[i],i)[0];t=w.desc_key(x['to']);return f"bindw_{k}_to_{t}_{x['mode']}("+expr(x['value'],i)+')'
  args=[expr(y,i)for y in x['args']]
  if op=='prim':n=x['name'];k=infer(x,env[i],i)[0]if n=='select'else'bool'
  else:
   n=x['operator'];k=infer(x['args'][0],env[i],i)[0]
   if op=='int_binary':n+='_'+x['overflow']
  return f'bindw_{k}_{n}('+', '.join(args)+')'
 def proto(i):
  r=by[i]
  def param(z):
   v=vf.get(i,{}).get(z['id'])
   if v:return ('const 'if v['read_only']else '')+cname(v['c_type'])+' '+z['name']+'[static '+str(v['minimum_extent'])+']'
   return cname(z['c_type'])+' '+z['name']
  return ('static 'if r['linkage']=='internal'else '')+cname(r['returns']['c_type'])+' '+r['symbol']+'('+(', '.join(param(z)for z in r['ports'])or'void')+')'
 def block(rows,i,level):
  pad='    '*level;out=[];ls={z['id']:n for n,z in by[i]['locals'].items()}
  for s in rows:
   if s['op']=='bind':
    v=s['value'];t=s['target']
    if t.startswith('state-write-'):
     need(v.get('op')=='call'and v['target']in special and special[v['target']][:2]==('write',t[12:]),'E_MAP','state write sink mismatch');r=objs[t[12:]];args={z['port']:z['value']for z in v['args']};row=special[v['target']];symbol='('+r['symbol']+' + '+str(row[2])+')'if len(row)==3 else r['symbol'];lhs=symbol+('['+expr(args['index']['value'],i)+']'if r['extent']is not None else '');out.append(pad+lhs+' = '+expr(args['value'],i)+';')
    elif t.startswith('order-discard-'):out.append(pad+expr(v,i)+';')
    else:out.append(pad+ls[t]+' = '+expr(v,i)+';')
   elif s['op']=='end':out.append(pad+'return '+expr(s['value'],i)+';')
   else:
    out.append(pad+('if'if s['mode']=='once'else'while')+' ('+expr(s['cond'],i)+') {');out+=block(s['body'],i,level+1);out.append(pad+'}')
    if 'else'in s:out[-1]+=' else {';out+=block(s['else'],i,level+1);out.append(pad+'}')
  return out
 extern=[];external_by_id={};needed={u:set()for u in m['unit_ids']};private={u:[]for u in m['unit_ids']};bodies={u:[]for u in m['unit_ids']};globals_={u:[]for u in m['unit_ids']}
 for i,r in sorted(ds.items()):
  decl=('const 'if not r['mutable']else'')+cname(r['c_type'])+' '+r['symbol']+('['+str(r['extent'])+']'if r['extent']is not None else '')
  if r['linkage']=='external':external_by_id[i]='extern '+decl+';';extern.append(external_by_id[i])
  globals_[r['unit_id']].append(('static 'if r['linkage']=='internal'else '')+decl+' = '+initializers[i]+';')
 for i,r in sorted(by.items()):
  u=r['unit_id']
  private[u].append(proto(i)+';')
  if r['linkage']=='external':external_by_id[i]=proto(i)+';';extern.append(external_by_id[i])
  for x in allnodes(g['defs'][i]['body']):
   if x['op']=='call':
    target=special[x['target']][1]if x['target']in special else x['target'];z=by.get(target,objs.get(target))
    if z.get('view'):need(z['owner_definition']==i,'E_MAP','view symbol escaped owning function');continue
    if z['unit_id']!=u:
     need(z['linkage']=='external','E_REF','private cross-TU object');needed[u].add(target)
  p={z['name']for z in r['ports']}
  bodies[r['unit_id']]+= [proto(i)+' {',*['    '+cname(z['c_type'])+' '+n+';'for n,z in sorted(r['locals'].items())if n not in p],*block(g['defs'][i]['body'],i,1),'}']
 guard='BIND_WIDTH_PROJECT_'+sha(bundle)[:20].upper()+'_H';impl=m.get('implementation_symbols',{});owners={};impl_ids={};impl_headers={};impl_files={}
 for i,r in {**by,**ds}.items():
  if r['symbol'] in impl:
   h=impl[r['symbol']];owners.setdefault(h,[]).append(r['symbol']);impl_ids[i]=h
 for h,names in sorted(owners.items()):
  stem=sha({'implementation_header_id':h});filename='bind_impl_'+stem+'.h';hg='BIND_WIDTH_IMPL_'+stem.upper()+'_H'
  need(filename not in impl_files,'E_MAP','generated implementation HeaderID filename collision')
  impl_headers[h]=filename
  declarations=[external_by_id[i]for i in sorted(impl_ids)if impl_ids[i]==h]
  impl_files[filename]=('\n'.join(['#ifndef '+hg,'#define '+hg,'#include <stdint.h>','#include <stdbool.h>','#include <limits.h>',*declarations,'#endif',''])).encode()
 api_id='projection-api'
 while api_id in owners or api_id in m['unit_ids']:api_id='generated-'+api_id
 header=['#ifndef '+guard,'#define '+guard,'#include <stdint.h>','#include <stdbool.h>','#include <limits.h>',*['#include "'+impl_headers[h]+'"'for h in sorted(impl_headers)],*[x for i,x in external_by_id.items()if i not in impl_ids],'#endif','']
 e=m['functions'][m['entry']];doc={'schema':SCHEMA,'project_id':m['project_id'],'abi':m['abi']['id'],'units':[{'id':u,'path':u+'.c'}for u in m['unit_ids']],'headers':[{'id':api_id,'path':'bind_api.h'},*[{'id':h,'path':impl_headers[h]}for h in sorted(impl_headers)]],'entry':{'linkage':e['linkage'],'symbol':e['symbol'],'unit':e['unit_id']if e['linkage']=='internal'else None}}
 if m['schema']==VIEWMAP:doc['view_profile']=VIEWPROFILE
 if impl:
  doc['project_header_implementation_symbols']={h:sorted(names)for h,names in sorted(owners.items())};doc['implementation_symbol_toolchain']=cpp.identity(m['abi']['id'])[0]
 files={'project.json':canon(doc)+b'\n','bind_api.h':'\n'.join(header).encode(),'bind_checked_width.h':(H/'bind_checked_width.h').read_bytes(),**impl_files}
 for u in m['unit_ids']:
  need(old.ID.fullmatch(u)and u+'.c'not in files,'E_MAP','valid owner filename')
  local_headers={impl_ids[i]for i,r in {**by,**ds}.items()if i in impl_ids and (r['unit_id']==u or i in needed[u])}
  text=['#include <stdint.h>','#include <stdbool.h>','#include <limits.h>','#include "bind_checked_width.h"',f'_Static_assert((CHAR_MIN < 0) == {int(a.plain_char_signed)}, "Bind explicit char ABI");',*['#include "'+impl_headers[h]+'"'for h in sorted(local_headers)],*[external_by_id[j]for j in sorted(needed[u])if j not in impl_ids],*globals_[u],*private[u],*bodies[u],'']
  files[u+'.c']='\n'.join(text).encode()
 return files
def export_project(bundle,identity,out,*,explicit_rebind=False):
 import tempfile
 files=render_project(bundle,identity,explicit_rebind=explicit_rebind)
 with tempfile.TemporaryDirectory(prefix='bind-width-project-roundtrip-',dir='/tmp')as td:
  stage=Path(td)
  for n,b in files.items():(stage/n).write_bytes(b)
  g,m,notes=import_project(stage/'project.json',identity)
  need(same(g,bundle)and same({k:v for k,v in m.items()if k!='source_sha256'},{k:v for k,v in identity.items()if k!='source_sha256'}),'E_MAP','actual regenerated C must reimport exact whole current bundle and stable identities')
  files['identity.map.json']=canon(m)+b'\n'
 const.emit_exclusive(files,out)
 return {'schema':'bind-c-width-project-export-v1','source_sha256':sha(bundle),'identity_sha256':sha(m),'actual_roundtrip_exact':True,'actual_reimport':notes,'authority_scope':'derived C view only; no Project commit or C address ABI'}
