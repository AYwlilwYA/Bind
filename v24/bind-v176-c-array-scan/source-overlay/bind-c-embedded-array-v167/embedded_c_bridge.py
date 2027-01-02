"""Closed C embedded fixed arrays with proven stack owner aliases.
Official GCC actual type/link + mature C AST; one pure threaded region state.
"""
from __future__ import annotations
import copy,os,json,re,pathlib
from pycparser import c_ast as A
from embedded_c_compiler import compiler,source_set
from embedded_c_deps import need,can,sha,Reject,ref,const,prim,bind,end,name
PROFILE='c-lp64-embedded-array-project-v1'
MEM='_memory'
def rec(xs):return {'op':'record','fields':xs}
def lst(xs):return {'op':'list','items':xs}
def get(x,k):return prim('get',x,const(k))
def field_type(x):return 'i64' if x==0 else {'list':'i64'}
def owner_type(tag,ro=False):return {'ptr':tag,'const':ro}
def isptr(t):return isinstance(t,dict)and set(t)=={'ptr','const'}
def safe(n):return isinstance(n,str)and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,47}',n)and not n.startswith('_bind')
def ident(n):need(safe(n),'E_SCOPE','bounded ordinary C identifier');return n
def number(n):
 if isinstance(n,A.UnaryOp)and n.op=='-':return -number(n.expr)
 need(isinstance(n,A.Constant)and n.type in ('int','long int')and re.fullmatch(r'(?:0|[1-9]\d*)[lL]?',n.value),'E_TYPE','decimal signed integer literal only')
 v=int(n.value.rstrip('lL'));need(v<(1<<63),'E_TYPE','signed long literal range');return v
def long(n):
 return isinstance(n,A.TypeDecl)and not n.quals and isinstance(n.type,A.IdentifierType)and n.type.names in (['long'],['signed','long'],['long','int'],['signed','long','int'])
def declaration(t,n):
 if t=='long':return 'long '+n
 need(isptr(t),'E_TYPE','known struct pointer');return ('const 'if t['const']else '')+'struct '+t['ptr']+' *'+n
def whole(t):
 return {'list':{'record':{f['id']:field_type(f['extent'])for f in t['fields']}}}
def result_type(t):return {'record':{'memory':whole(t),'value':'i64'}}
def bool_expr(x):return x=='condition'
class Import:
 def __init__(self,tree,owners,m,prefix,version):
  self.man=m;self.prefix=prefix;self.version=version;self.header=m['header']['path'];self.entry=m['entry']['symbol'];self.defs={};self.decls={};self.body={};self.fields=[];self.calls=[];self.guards=[];self.loops=[];self.loop_breaks=[];self.st=None
  need(re.fullmatch('[A-Za-z][A-Za-z0-9_.-]{0,79}',prefix)and re.fullmatch('[A-Za-z0-9_.-]{1,24}',version),'E_INPUT','explicit package prefix/version')
  for n in tree.ext:
   own=owners.get(id(n),self.header)
   if isinstance(n,A.Decl)and isinstance(n.type,A.Struct):
    need(self.st is None and own==self.header and n.name is None and n.init is None and not n.storage and not n.quals and not n.align and n.type.decls,'E_SCOPE','one explicit complete shared struct')
    tag=ident(n.type.name);fs=[];need(1<=len(n.type.decls)<=16,'E_RESOURCE','bounded struct fields')
    for d in n.type.decls:
     nm=ident(d.name);need(nm not in {x['name']for x in fs}and d.bitsize is None and not d.quals and not d.storage and not d.align and not d.funcspec and d.init is None,'E_SCOPE','explicit plain long member')
     if isinstance(d.type,A.ArrayDecl):
      need(not d.type.dim_quals and long(d.type.type),'E_TYPE','embedded fixed long array only');ex=number(d.type.dim);need(1<=ex<=64,'E_RESOURCE','bounded fixed capacity')
     else:need(long(d.type),'E_TYPE','long scalar or fixed long array only');ex=0
     fs.append({'name':nm,'id':'F_'+sha(can({'package':prefix,'version':version,'tag':tag,'member':nm,'extent':ex}))[:24],'extent':ex})
    need(any(f['extent']for f in fs),'E_SCOPE','actual embedded fixed array required');self.st={'tag':tag,'fields':fs};continue
   need(self.st is not None,'E_SCOPE','declare complete struct before function signatures')
   d=n.decl if isinstance(n,A.FuncDef)else n
   need(isinstance(d,A.Decl)and isinstance(d.type,A.FuncDecl)and d.init is None and not d.quals and not d.funcspec and not d.align and set(d.storage)<= {'extern','static'} and len(d.storage)<=1,'E_SCOPE','only closed function declarations')
   nm=ident(d.name);need(long(d.type.type)and d.type.args is not None,'E_TYPE','long result and explicit prototype')
   ps=d.type.args.params;need(1<=len(ps)<=8 and all(isinstance(p,A.Decl)and safe(p.name)and not p.storage and not p.align and not p.funcspec and not p.init for p in ps),'E_TYPE','exact named parameter list')
   types=[self.type(p.type)for p in ps];storage='static'if 'static'in d.storage else'external';sig={'types':types,'storage':storage};need(nm not in self.decls or self.decls[nm]['sig']==sig,'E_TYPE','actual exact redeclaration')
   if nm not in self.decls:self.decls[nm]={'sig':sig,'header':False}
   if own==self.header:need(storage=='external'and not isinstance(n,A.FuncDef),'E_SCOPE','header extern prototypes');self.decls[nm]['header']=True
   if isinstance(n,A.FuncDef):
    need(nm not in self.defs and own!=self.header,'E_SCOPE','unique actual function definition')
    port=[{'id':'p'+str(i),'name':ident(p.name),'type':t}for i,(p,t)in enumerate(zip(ps,types))]
    need(len({p['name']for p in port})==len(port),'E_SCOPE','unique parameter names')
    self.defs[nm]={'name':nm,'unit':own,'package':prefix+'.'+own[:-2],'storage':storage,'ports':port,'owners':[],'locals':[]};self.body[nm]=n.body
  need(set(self.defs)==set(self.decls)and self.entry in self.defs and 2<=len(self.defs)<=32,'E_SCOPE','closed exact function set')
  for nm,f in self.defs.items():
   need(self.decls[nm]['header']==(f['storage']=='external'),'E_SCOPE','all external functions in explicit header')
   if nm==self.entry:need(f['unit']==m['entry']['unit']and f['storage']=='external' and all(x['type']=='long'for x in f['ports']),'E_SCOPE','single scalar root owns all stack objects')
   else:need(any(isptr(x['type'])for x in f['ports']),'E_SCOPE','all helpers explicitly borrow known struct object(s)')
  self.edges={n:set()for n in self.defs}
 def type(self,n):
  if long(n):return 'long'
  need(isinstance(n,A.PtrDecl)and not n.quals and isinstance(n.type,A.TypeDecl)and set(n.type.quals)<= {'const'}and isinstance(n.type.type,A.Struct)and n.type.type.name==self.st['tag']and n.type.type.decls is None,'E_TYPE','exact known non-escaping struct pointer, const pointee permitted')
  return owner_type(self.st['tag'],'const'in n.type.quals)
 def variable(self,n):
  need(isinstance(n,A.ID)and n.name in self.env,'E_SCOPE','exact declared local or parameter');return self.env[n.name]
 def region(self,n):
  if isinstance(n,A.UnaryOp)and n.op=='&':
   x=self.variable(n.expr);need(x['type']=='owner','E_SCOPE','address of exact root stack owner only');return const(x['region']),False
  x=self.variable(n);need(isptr(x['type']),'E_TYPE','known borrowed pointer parameter only');return ref(x['id']),x['type']['const']
 def fld(self,n):
  idx=None
  if isinstance(n,A.ArrayRef):idx=n.subscript;n=n.name
  need(isinstance(n,A.StructRef)and isinstance(n.field,A.ID)and n.type in ('.','->'),'E_SCOPE','direct known struct field or embedded array element only')
  if n.type=='.':
   x=self.variable(n.name);need(x['type']=='owner','E_SCOPE','exact stack owner');r,ro=const(x['region']),False
  else:r,ro=self.region(n.name)
  f=next((f for f in self.st['fields']if f['name']==n.field.name),None);need(f is not None,'E_TYPE','actual declared member')
  if f['extent']:
   need(idx is not None,'E_SCOPE','embedded array cannot decay/escape')
   if isinstance(idx,A.ID):
    v=self.variable(idx);need(v['type']=='long'and v['id']in self.proven and self.proven[v['id']]<=f['extent'],'E_BOUNDS','dynamic array index requires dominating explicit immutable parameter range guard');i=ref(v['id'])
   else:i0=number(idx);need(0<=i0<f['extent'],'E_BOUNDS','constant array index outside declared capacity');i=const(i0)
  else:need(idx is None,'E_TYPE','scalar member not indexed');i=None
  return r,ro,f,i
 def expr(self,n,want='long'):
  if isinstance(n,(A.Constant,A.UnaryOp))and (isinstance(n,A.Constant)or n.op=='-'and isinstance(n.expr,A.Constant)):
   q=n.expr if isinstance(n,A.UnaryOp)else n;need(q.type=='long int'and q.value[-1:]in ('l','L'),'E_TYPE','explicit signed-long scalar literal required; no C integer promotion guess');x,t=const(number(n)),'long'
  elif isinstance(n,A.ID):
   v=self.variable(n);need(v['type']=='long','E_TYPE','no pointer/aggregate scalar conversion');x,t=ref(v['id']),'long'
  elif isinstance(n,(A.StructRef,A.ArrayRef)):
   r,ro,f,i=self.fld(n);x=get(prim('get',ref(MEM),r),f['id']);x=prim('get',x,i)if i is not None else x;t='long';self.fields.append({'caller':self.f['name'],'field_id':f['id'],'operation':'read'})
  elif isinstance(n,A.BinaryOp):
   ops={'+':'add','-':'sub','*':'mul','/':'div','%':'mod','<':'lt','<=':'le','>':'gt','>=':'ge','==':'eq','!=':'ne','&&':'and','||':'or'}
   need(n.op in ops,'E_SCOPE','closed checked signed long arithmetic/comparison only')
   op=ops[n.op];t='long'if op in ('add','sub','mul','div','mod')else 'condition'
   typ='condition'if op in ('and','or')else 'long';x=prim(op,self.expr(n.left,typ),self.expr(n.right,typ))
  elif isinstance(n,A.UnaryOp)and n.op=='!':x,t=prim('not',self.expr(n.expr,'condition')),'condition'
  else:raise Reject('E_SCOPE','unsupported pure C expression/call ordering: '+type(n).__name__)
  need(t==want,'E_TYPE','no implicit C integer-to-bool/pointer conversion');return x
 def guarded(self,n):
  # Exact dominating range contract in source: if (i < 0 || i >= N) return ...;
  if not isinstance(n,A.If)or n.iffalse is not None:return None
  r=n.iftrue.block_items if isinstance(n.iftrue,A.Compound)else [n.iftrue]
  q=n.cond
  if len(r or [])!=1 or not isinstance(r[0],A.Return)or not isinstance(q,A.BinaryOp)or q.op!='||':return None
  a,b=q.left,q.right
  if not(isinstance(a,A.BinaryOp)and a.op=='<'and isinstance(b,A.BinaryOp)and b.op=='>='and isinstance(a.left,A.ID)and isinstance(b.left,A.ID)and a.left.name==b.left.name):return None
  try:k=number(a.right);j=number(b.right)
  except Reject:return None
  v=self.variable(a.left)
  if k==0 and 1<=j<=64 and v['type']=='long' and v.get('parameter'):return v['id'],j
  return None
 def write(self,n,v):
  r,ro,f,i=self.fld(n);need(not ro,'E_TYPE','write through const pointer rejected')
  old=prim('get',ref(MEM),r);changed=prim('put',get(old,f['id']),i,v)if i is not None else v
  need(changed!=get(old,f['id']),'E_SCOPE','exact no-op field assignment not admitted in this projection')
  self.fields.append({'caller':self.f['name'],'field_id':f['id'],'operation':'write'})
  return bind(MEM,prim('put',ref(MEM),r,rec({z['id']:changed if z==f else get(old,z['id'])for z in self.st['fields']})))
 def call(self,n,target):
  need(isinstance(n.name,A.ID)and n.name.name in self.defs and n.name.name!=self.entry,'E_SCOPE','closed exact direct borrowed helper target')
  f=self.defs[n.name.name];need(f['storage']!='static'or f['unit']==self.f['unit'],'E_SCOPE','actual static owner visibility');xs=n.args.exprs if n.args else []
  need(len(xs)==len(f['ports']),'E_TYPE','exact source argument arity');args=[{'port':MEM,'value':ref(MEM)}]
  for p,x in zip(f['ports'],xs):
   if isptr(p['type']):
    v,ro=self.region(x);need(p['type']['const']or not ro,'E_TYPE','const borrow cannot become mutable')
   else:need(isinstance(x,(A.ID,A.Constant,A.UnaryOp)),'E_ORDER','scalar actual argument only simple effect-free value');v=self.expr(x)
   args.append({'port':p['id'],'value':v})
  self.edges[self.f['name']].add(f['name']);self.calls.append({'owner':self.f['name'],'target':f['package']+'@'+self.version+'::'+f['name'],'ordered_ports':[x['port']for x in args],'source_alias_args':[a['value']for a in args[1:] if a['value']['op']in ('ref','const')]})
  k='_bindCall'+str(self.seq);self.seq+=1
  return [bind(k,{'op':'call','target':f['name']if f['package']==self.f['package']else {'package':f['package'],'version':self.version,'def':f['name']},'args':args}),bind(MEM,get(ref(k),'memory')),bind(target,get(ref(k),'value'))]
 def counted_for(self,n):
  need(isinstance(n.init,A.Assignment)and n.init.op=='=' and isinstance(n.init.lvalue,A.ID),'E_SCOPE','counted scan uses existing initialized scalar index')
  x=self.variable(n.init.lvalue);name=n.init.lvalue.name;k=x['id']
  need(x['type']=='long'and not x.get('parameter')and self.expr(n.init.rvalue)==const(0),'E_BOUNDS','counted scan index begins at exact signed long zero')
  q=n.cond;need(isinstance(q,A.BinaryOp)and q.op=='<'and isinstance(q.left,A.ID)and q.left.name==name,'E_BOUNDS','exact signed index upper bound')
  v=self.expr(q.right);need(v.get('op')=='const'and type(v['value'])is int and 1<=v['value']<=64,'E_BOUNDS','fixed positive counted scan limit <=64');limit=v['value']
  step=n.next
  if isinstance(step,A.UnaryOp):
   need(step.op in ('++','p++')and isinstance(step.expr,A.ID)and step.expr.name==name,'E_BOUNDS','exact +1 loop step')
  else:
   need(isinstance(step,A.Assignment)and step.op=='='and isinstance(step.lvalue,A.ID)and step.lvalue.name==name and self.expr(step.rvalue)==prim('add',ref(k),const(1)),'E_BOUNDS','exact +1 loop step')
  need(isinstance(n.stmt,A.Compound)and n.stmt.block_items,'E_SCOPE','explicit nonempty counted scan body')
  previous=dict(self.proven);self.proven[k]=limit
  self.loops.append({'function':self.f['name'],'local_id':k,'limit':limit})
  body=self.stmts(n.stmt.block_items,loop=k);self.proven=previous
  return [bind(k,const(0)),{'op':'activate','mode':'keep','cond':prim('lt',ref(k),const(limit)),'body':body+[bind(k,prim('add',ref(k),const(1)))],'else':[]}]
 def stmts(self,nodes,top=False,loop=None):
  out=[]
  for idx,n in enumerate(nodes):
   if isinstance(n,A.Decl):
    need(loop is None,'E_SCOPE','no loop-local declarations or shadowing in counted scan')
    need(long(n.type)and n.init is not None and not n.quals and not n.storage and not n.align and not n.funcspec,'E_SCOPE','explicit initialized scalar local only after root owners')
    k='l'+str(len(self.f['locals']));nm=ident(n.name);need(nm not in self.env,'E_SCOPE','unique unshadowed local')
    v=None if isinstance(n.init,A.FuncCall)else self.expr(n.init)
    self.f['locals'].append({'id':k,'name':nm,'type':'long'});self.env[nm]={'id':k,'type':'long'}
    out.extend(self.call(n.init,k)if v is None else [bind(k,v)]);continue
   if isinstance(n,A.Assignment):
    need(n.op=='=','E_SCOPE','explicit assignment only')
    if isinstance(n.lvalue,A.ID):
     t=self.variable(n.lvalue);need(t['type']=='long'and not t.get('parameter')and t['id']!=loop,'E_SCOPE','scalar local rebind only; no pointer/parameter/index mutation')
     out.extend(self.call(n.rvalue,t['id'])if isinstance(n.rvalue,A.FuncCall)else [bind(t['id'],self.expr(n.rvalue))])
    else:need(not isinstance(n.rvalue,A.FuncCall),'E_ORDER','mutating call result needs ordered local');out.append(self.write(n.lvalue,self.expr(n.rvalue)))
    continue
   if isinstance(n,A.If):
    c=self.expr(n.cond,'condition');g=self.guarded(n)if top else None
    base=dict(self.proven);a=n.iftrue.block_items if isinstance(n.iftrue,A.Compound)else [n.iftrue];b=n.iffalse.block_items if isinstance(n.iffalse,A.Compound)else [n.iffalse]if n.iffalse else []
    yes=self.stmts(a or [],loop=loop);self.proven=dict(base);no=self.stmts(b or [],loop=loop);self.proven=dict(base)
    out.append({'op':'activate','mode':'once','cond':c,'body':yes,'else':no})
    if g:self.proven[g[0]]=g[1];self.guards.append({'function':self.f['name'],'immutable_port':g[0],'capacity':g[1]})
    continue
   if isinstance(n,A.For):
    need(loop is None,'E_SCOPE','nested counted loops not admitted')
    out.extend(self.counted_for(n));continue
   if isinstance(n,A.Break):
    need(loop is not None and idx==len(nodes)-1,'E_SCOPE','nearest counted scan break must terminate its compound arm')
    self.loop_breaks.append(self.f['name']);out.append({'op':'break'});continue
   if isinstance(n,A.Return):
    v=self.expr(n.expr);out.append(end(v if self.f['name']==self.entry else rec({'memory':ref(MEM),'value':v})));continue
   raise Reject('E_SCOPE','unsupported C ordered statement '+type(n).__name__)
  return out
 def run(self):
  packs={}
  for nm,f in self.defs.items():
   self.f=f;self.seq=0;self.env={p['name']:{'id':p['id'],'type':p['type'],'parameter':True}for p in f['ports']};self.proven={};nodes=list(self.body[nm].block_items or []);pre=[]
   if nm==self.entry:
    vals=[]
    while nodes and isinstance(nodes[0],A.Decl)and isinstance(nodes[0].type,A.TypeDecl)and isinstance(nodes[0].type.type,A.Struct):
     d=nodes.pop(0);name0=ident(d.name);need(name0 not in self.env and not d.quals and not d.type.quals and not d.storage and not d.align and d.type.type.name==self.st['tag']and d.type.type.decls is None and isinstance(d.init,A.InitList)and isinstance(d.init.exprs,list)and 1<=len(d.init.exprs)<=len(self.st['fields']),'E_SCOPE','explicit bounded positional root stack struct initialization')
     init=d.init.exprs;fields={}
     # C11 aggregate initialization zero-initializes every omitted trailing
     # member and embedded-array element. Materialize these existing values
     # in the ordinary record/list graph; never invent a value for a wholly
     # uninitialized owner. Admit the exact idiomatic all-zero {0}/{0L} even
     # if the first member is an array, but no general brace elision.
     if self.st['fields'][0]['extent']and len(init)==1 and isinstance(init[0],A.Constant)and init[0].type in ('int','long int')and re.fullmatch(r'0[lL]?',init[0].value):init=[]
     for j,fld in enumerate(self.st['fields']):
      if j>=len(init):z=lst([const(0)for _ in range(fld['extent'])])if fld['extent']else const(0)
      elif fld['extent']:
       v=init[j];need(isinstance(v,A.InitList)and isinstance(v.exprs,list)and 1<=len(v.exprs)<=fld['extent'],'E_SCOPE','explicit positional literal embedded array initialization')
       element_vals=[const(number(e))for e in v.exprs];z=lst(element_vals+[const(0)for _ in range(fld['extent']-len(element_vals))])
      else:z=const(number(init[j]))
      fields[fld['id']]=z
     region=len(vals);need(region<8,'E_RESOURCE','bounded root region count');f['owners'].append({'name':name0,'region':region});self.env[name0]={'type':'owner','region':region};vals.append(rec(fields))
    need(vals,'E_SCOPE','root owns explicit initialized stack object(s)');pre=[bind(MEM,lst(vals))]
   body=pre+self.stmts(nodes,True)
   params={p['id']:'i64'for p in f['ports']}
   if nm!=self.entry:params={MEM:whole(self.st),**params}
   pk=packs.setdefault(f['package'],{'id':f['package'],'version':self.version,'exports':[],'defs':{}});pk['defs'][nm]={'params':params,'returns':'i64'if nm==self.entry else result_type(self.st),'body':body}
   if f['storage']=='external':pk['exports'].append(nm)
  def visit(n,seen):
   need(n not in seen,'E_SCOPE','recursive non-escaping region lifetime not admitted')
   for m in self.edges[n]:visit(m,seen|{n})
  for n in self.defs:visit(n,set())
  e=self.defs[self.entry];w={'schema':'bind-standard-bundle-v0.1','entry':{'package':e['package'],'version':self.version,'def':self.entry},'packages':sorted(packs.values(),key=lambda p:p['id']),'types':{},'role_scope':[]}
  for p in w['packages']:p['exports'].sort()
  return w
