"""C11 LP64 exact fixed-width value subset ↔ ordinary checked Bind schema1.
C type ranks are projection metadata; no second executable graph.
"""
from __future__ import annotations
import copy,hashlib,importlib.util,re
from pathlib import Path
from pycparser import c_ast,c_parser
H=Path(__file__).resolve().parent
PROJECTION='bind-c-fixed-width-projection-v1';PROFILE='c11-fixed-width-lp64-v1'
BASE_SHA='9e95d8192e807fac3a721426c2249bdc735a06b1fb1073e3c6ac690ca12d19bd'
RULE_SHA='b3d875927005af8d4a6f352834e2da7f5dd0249bd420a41278c9d1a92c2a159d'
def sha_bytes(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def module(path,name):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
 import sys
 sys.modules[name]=m;spec.loader.exec_module(m);return m
assert sha_bytes(H/'c_integer_promotion.py')==RULE_SHA
rules=module(H/'c_integer_promotion.py','_bind_width_c_rules')
ABI=rules.ABI;promote=rules.promote;usual=rules.usual;convert=rules.convert;literal=rules.literal
base=None;BridgeError=None
def configure(root):
 global base,BridgeError
 p=Path(root)/'bind-selfhost-v2/experiments/c-bidir/bridge.py'
 if sha_bytes(p)!=BASE_SHA:raise ImportError('old exact identity/AST helpers differ')
 base=module(p,'_bind_width_identity_base');BridgeError=base.BridgeError
def need(ok,code,msg,p='$'):base.req(ok,code,msg,p)
def canon(v):return base.canon(v)
def digest(v):return base.digest(v)
def ref(k):return base.ref(k)
def prim(k,*a):return base.prim(k,list(a))
def call(fn,args):return base.call(fn,args)
ALIASES=tuple((f'{u}int{w}_t',('unsigned 'if u else'')+c) for w,c in [(8,'char'),(16,'short'),(32,'int'),(64,'long')] for u in ('','u'))
ALIASES=tuple((k,'signed char'if v=='char'else v) for k,v in ALIASES)
C_TYPES={('i'if not u else'u')+str(w):f'{u}int{w}_t' for w in (8,16,32,64)for u in ('','u')}
C_TYPES['bool']='bool'
MACRO_TYPES={f'{u}INT{w}_{end}':(f'{u.lower()}int{w}_t',end)for w in (8,16,32,64)for u in ('','U')for end in ('MIN','MAX')if not(u and end=='MIN')}
C_OP={'+':'add','-':'sub','*':'mul','/':'div','%':'mod','&':'and','|':'or','^':'xor','==':'eq','!=':'ne','<':'lt','<=':'le','>':'gt','>=':'ge'}
CMP={'eq','ne','lt','le','gt','ge'};AR={'add','sub','mul','div','mod'};BIT={'and','or','xor'}
TYPEKEY=re.compile(r'(?:[iu](?:8|16|32|64)|bool)\Z')
def abi_for(name):
 need(name in ('lp64-signed-char','lp64-unsigned-char'),'E_ABI','explicit LP64 char ABI required')
 return ABI(name=='lp64-signed-char',64,'low_bits',ALIASES)
def abi_doc(name):
 a=abi_for(name)
 return {'id':name,'char_bits':8,'short_bits':16,'int_bits':32,'long_bits':64,'long_long_bits':64,
  'plain_char_signed':a.plain_char_signed,'signed_narrowing':'target_low_bits','signed_right_shift':'arithmetic',
  'execution_charset':'ASCII','typedefs':dict(ALIASES)}
def key(t):
 return 'bool'if t.is_bool else ('i'if t.signed else'u')+str(t.bits)
def keydesc(k):
 need(TYPEKEY.fullmatch(k)is not None,'E_TYPE','invalid fixed type')
 return {'kind':'bool'}if k=='bool'else {'kind':'int','bits':int(k[1:]),'signed':k[0]=='i'}
def desc_key(t):
 for k in C_TYPES:
  if t==keydesc(k):return k
 need(False,'E_UNSUPPORTED','canonical exact fixed-width/Bool source type required')
def default_type(a,t):return a.type('_Bool'if desc_key(t)=='bool'else C_TYPES[desc_key(t)])
def loc(n):
 c=getattr(n,'coord',None);return f'c:{max(1,c.line-1)}:{c.column}'if c else '$'
def abrupt(rows,p):need(sum(bool(r[2])for r in rows)<=1,'E_ORDER','multiple potentially abrupt C operands require explicit ordered locals',p)
def readonly_operand(x,*,allowed_caps=(),rendering_reads=()):
 # The readonly proof is only about compiler-produced ordinary expressions
 # and explicitly derived private rendering witnesses. No actual call,
 # external authority or mutation obtains an inferred readonly effect.
 def visit(y):
  op=y.get('op')
  if op in ('const','const_int','ref'):return True
  if op=='cast_int':return visit(y['value'])
  if op in ('int_binary','bit_binary','bit_unary','shift','int_compare'):
   return all(visit(v)for v in y['args'])
  if op=='prim':
   n=y['name'];args=y['args']
   if n=='read':
    return len(args)==1 and args[0].get('op')=='ref'and args[0].get('id')in allowed_caps
   if n in ('get','select','and','or','not','eq','ne'):return all(visit(v)for v in args)
  if op=='call'and isinstance(y.get('target'),str)and y['target']in rendering_reads:
   return all(visit(e['value'])for e in y['args'])
  return False
 return visit(x)
def reserved(n):return (not isinstance(n,str)or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*',n)or n=='main'or n.startswith(('bindw_','bw_'))or n in base.C_KEYWORDS or n in MACRO_TYPES or n in dict(ALIASES))
def typenames(a,n):
 names=n.type.names;single=names[0]if len(names)==1 else None
 if single=='bool':return a.type('_Bool')
 if single in dict(ALIASES)or single in ('_Bool','char'):return a.type(single)
 p=loc(n);need(len(names)<=3 and all(x in ('signed','unsigned','char','short','int','long')for x in names)
   and names.count('signed')+names.count('unsigned')<=1 and names.count('int')<=1 and names.count('char')+names.count('short')+int('long'in names)<=1 and names.count('long')<=2,'E_UNSUPPORTED','only explicit ordinary C integral types',p)
 unsigned='unsigned'in names
 if 'char'in names:
  need('int'not in names,'E_TYPE','invalid char type',p);s='unsigned char'if unsigned else'signed char'if 'signed'in names else'char'
 elif 'short'in names:
  need(names.count('short')==1,'E_TYPE','invalid short type',p);s=('unsigned 'if unsigned else'')+'short'
 elif 'long'in names:s=('unsigned 'if unsigned else'')+('long long'if names.count('long')==2 else'long')
 else:s=('unsigned 'if unsigned else'')+'int'
 return a.type(s)
def ast_type(a,n):
 need(isinstance(n,c_ast.TypeDecl)and isinstance(n.type,c_ast.IdentifierType)and not n.quals,'E_UNSUPPORTED','ordinary scalar, no pointer/array/qualified type',loc(n));return typenames(a,n)
def signature(a,d):
 need(isinstance(d.type,c_ast.FuncDecl)and not d.quals and not d.storage and not d.funcspec and not d.align,'E_UNSUPPORTED','closed ordinary scalar functions only',loc(d))
 t=d.type;ret=ast_type(a,t.type);params=[]
 need(t.args is not None,'E_UNSUPPORTED','explicit prototype; use void',loc(d))
 for p in t.args.params:
  if len(t.args.params)==1 and isinstance(p,c_ast.Typename)and isinstance(p.type,c_ast.TypeDecl)and isinstance(p.type.type,c_ast.IdentifierType)and p.type.type.names==['void']:continue
  need(isinstance(p,c_ast.Decl)and p.name and not p.init and not p.storage and not p.quals and not p.align and p.bitsize is None,'E_UNSUPPORTED','named scalar parameters only',loc(p));params.append((p.name,ast_type(a,p.type)))
 need(len({n for n,t in params})==len(params),'E_PORT','duplicate parameter',loc(d))
 return params,ret
def preprocess(text,abi_name):
 need(len(text.encode())<=4*1024**2,'E_RESOURCE','bounded C source')
 need(not any(ord(c)<32 and c not in '\t\r\n'for c in text)and not re.search(r'\\(?:\r?\n|u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8})|\?\?[=/\'()!<>-]',text),'E_UNSUPPORTED','line splice/control/trigraph/UCN unsupported')
 comments=[]
 def sub(m):
  s=m.group()
  if not s.startswith(('//','/*')):return s
  comments.append({'line':text.count('\n',0,m.start())+1,'text':s});return ''.join('\n'if c=='\n'else' 'for c in s)
 body=base.comment_pattern.sub(sub,text);lines=[];headers=set();assertion=0
 special=f'_Static_assert((CHAR_MIN < 0) == {int(abi_name=="lp64-signed-char")}, "Bind explicit char ABI");'
 for i,line in enumerate(body.splitlines()):
  if line.lstrip().startswith(('#','%:')):
   m=re.fullmatch(r'\s*#\s*include\s*(<stdint\.h>|<stdbool\.h>|<limits\.h>|"bind_checked_width\.h")\s*',line)
   need(m is not None,'E_UNSUPPORTED','unknown macro/preprocessor/header',f'c:{i+1}')
   headers.add(m[1]);lines.append('')
  elif line.strip()==special:assertion+=1;lines.append('')
  else:lines.append(line)
 helpers='"bind_checked_width.h"'in headers
 need(helpers and assertion==1 or not helpers and assertion==0,'E_ABI','generated helper requires exact explicit char ABI assertion')
 need(helpers or {'<stdint.h>','<stdbool.h>','<limits.h>'}<=headers,'E_UNSUPPORTED','raw C requires explicit pinned stdint/stdbool/limits headers')
 prefix='; '.join('typedef '+v+' '+k for k,v in ALIASES)+'; typedef _Bool bool;\n'
 try:tree=c_parser.CParser().parse(prefix+'\n'.join(lines))
 except Exception as e:raise BridgeError('E_SYNTAX',str(e))
 return tree.ext[len(ALIASES)+1:],helpers,comments
def number(a,n):
 if n.type=='char':
  s=n.value;esc={"\\n":10,"\\r":13,"\\t":9,"\\0":0,"\\\\":92,"\\'":39,'\\"':34}
  need(s.startswith("'")and s.endswith("'"),'E_UNSUPPORTED','ordinary ASCII character literal',loc(n));v=s[1:-1]
  need(v in esc or len(v)==1 and 32<=ord(v)<127 and v not in "\\'",'E_UNSUPPORTED','multichar/unknown execution charset escape',loc(n))
  return a.type('int'),esc[v]if v in esc else ord(v)
 m=re.fullmatch(r'(0[xX][0-9a-fA-F]+|0[0-7]*|[1-9][0-9]*)([uU](?:ll|LL|[lL])?|(?:ll|LL|[lL])[uU]?)?',n.value)
 need(m is not None,'E_UNSUPPORTED','ordinary integer literal only',loc(n))
 s=m[1];r=16 if s.lower().startswith('0x')else 8 if s.startswith('0')else 10;v=int(s,r);suffix=(m[2]or'').lower();u='u'in suffix;l=suffix.count('l')
 ranks=['int','long','long long'][l:]
 choices=[]
 for k in ranks:
  if u:choices.append('unsigned '+k)
  else:
   choices.append(k)
   if r!=10:choices.append('unsigned '+k)
 for name in choices:
  t=a.type(name)
  if t.interval()[0]<=v<=t.interval()[1]:return t,v
 need(False,'E_UNSUPPORTED','literal requires unsupported C integer type',loc(n))
def ct(a,k):return a.type('_Bool'if k=='bool'else C_TYPES[k])
def irow(t,x,tr=False):return x,t,tr
def t_op(op,name,args,**m):return {'op':op,'operator':name,'args':args,**m}
def smap(t,id):
 return {'id':id,'c_type':t.name,'type':t.descriptor()}
def initial_map(a,abi_name,fns,entry):
 f={}
 for k,(ps,t)in sorted(fns.items()):
  f[k]={'id':k,'ports':[{'name':p,**smap(v,p)}for p,v in ps],'locals':{p:smap(v,p)for p,v in ps},'returns':smap(t,'return')}
 return {'schema':PROJECTION,'profile':PROFILE,'abi':abi_doc(abi_name),'source_sha256':'','entry':entry,'functions':f,'annotations':[]}
def validate_map(m,a,abi_name):
 need(isinstance(m,dict)and set(m)=={'schema','profile','abi','source_sha256','entry','functions','annotations'}and m['schema']==PROJECTION and m['profile']==PROFILE and m['abi']==abi_doc(abi_name),'E_MAP','exact pinned width identity map/profile ABI required')
 need(isinstance(m['source_sha256'],str)and re.fullmatch(r'[0-9a-f]{64}',m['source_sha256'])and isinstance(m['functions'],dict)and isinstance(m['annotations'],list),'E_MAP','malformed map')
 ids=set()
 for name,f in m['functions'].items():
  need(not reserved(name)and isinstance(f,dict)and set(f)=={'id','ports','locals','returns'}and isinstance(f['id'],str)and f['id']and f['id']not in ids,'E_MAP','duplicate/invalid definition identity')
  ids.add(f['id']);v=set()
  for ln,z in f['locals'].items():
   need(not reserved(ln)and set(z)=={'id','c_type','type'}and a.type(z['c_type']).descriptor()==z['type']and isinstance(z['id'],str)and z['id']and z['id']not in v,'E_MAP','invalid local identity/type');v.add(z['id'])
  need(len({z['name']for z in f['ports']})==len(f['ports']),'E_MAP','duplicate port')
  for z in f['ports']:
   need(set(z)=={'name','id','c_type','type'}and f['locals'].get(z['name'])=={k:w for k,w in z.items()if k!='name'},'E_MAP','port/local identity differs')
  need(set(f['returns'])=={'id','c_type','type'}and f['returns']['id']=='return'and a.type(f['returns']['c_type']).descriptor()==f['returns']['type'],'E_MAP','return identity/type differs')
 need(m['entry']in ids,'E_MAP','entry identity missing')
 for z in m['annotations']:
  need(isinstance(z,dict)and set(z)=={'path','target','port_order','fingerprint'}and isinstance(z['path'],list)and len(z['path'])<=256 and all(type(i)is str or type(i)is int and i>=0 for i in z['path'])and isinstance(z['port_order'],list)and all(type(k)is str for k in z['port_order'])and len(z['port_order'])==len(set(z['port_order']))and re.fullmatch(r'[0-9a-f]{64}',z['fingerprint']),'E_MAP','malformed call provenance')
def normalized_call_sha(x):
 return digest({'target':x['target'],'args':sorted(x['args'],key=lambda e:e['port'])})
def annotations(g):
 out=[]
 def walk(x,p):
  if isinstance(x,list):
   for i,y in enumerate(x):walk(y,p+[i])
  elif isinstance(x,dict):
   if x.get('op')=='call':out.append({'path':p,'target':x['target'],'port_order':[e['port']for e in x['args']],'fingerprint':normalized_call_sha(x)})
   for k,y in x.items():walk(y,p+[k])
 walk(g,[]);return out
def view_base_add(a,base,k):
 return base if k==0 else {'op':'int_binary','operator':'add','overflow':'checked','args':[base,literal(a.type('long'),k)]}
def view_safe_index(a,base,ix):
 t=a.type('long');return prim('select',{'op':'int_compare','operator':'ge','args':[ix,literal(t,0)]},{'op':'int_binary','operator':'add','overflow':'checked','args':[base,ix]},literal(t,-1))
def object_relative_index(a,d,ix,k):
 # Explicit interior base of the same authorized array object (or view of
 # that object). The *formation* of base+K must be within known extent/min,
 # including one-past. A negative relative index is not by itself invalid:
 # checked absolute addition plus actual list get/put bounds prove access.
 need(type(k)is int and 0<=k<=d['extent'],'E_BOUNDS','interior base formation exceeds known extent')
 base=view_base_add(a,ref(d['id']),k)if d.get('view')else literal(a.type('long'),k)
 return {'op':'int_binary','operator':'add','overflow':'checked','args':[base,ix]}
def import_c(text,abi_name,mapping=None,entry=None,*,parsed=None,data=None,helper_by_fn=None,expanded_cpp=False,views_by_fn=None,constant_context=False):
 a=abi_for(abi_name);nodes,helpers,comments=preprocess(text,abi_name)if parsed is None else parsed;proto={};fns={};visible={};domains=[]
 data=data or {};views_by_fn=views_by_fn or {}
 constant_guards=[]
 need(not constant_context or (parsed is not None and not data and not views_by_fn and len(nodes)==1),'E_UNSUPPORTED','constant context only a closed synthesized ordinary expression')
 for n in nodes:
  need(isinstance(n,(c_ast.FuncDef,c_ast.Decl)),'E_UNSUPPORTED','closed ordinary scalar source only',loc(n));d=n.decl if isinstance(n,c_ast.FuncDef)else n
  need(d.name and not reserved(d.name),'E_REF','reserved/unsupported C symbol',loc(d));ps,t=signature(a,d)
  shape=([x.name for _,x in ps],t.name)
  need(d.name not in proto or proto[d.name]==shape,'E_ABI','declaration and definition C ranks/signature differ',loc(d));proto[d.name]=shape
  if isinstance(n,c_ast.FuncDef):
   need(d.name not in fns,'E_REF','duplicate function definition',loc(d));fns[d.name]=(n,ps,t);visible[d.name]=set(proto)
 need(fns and set(fns)==set(proto),'E_REF','unresolved closed function declaration')
 need(not constant_context or (len(fns)==1 and not next(iter(fns.values()))[1]),'E_UNSUPPORTED','constant context requires zero arguments')
 if mapping is not None:
  validate_map(mapping,a,abi_name);m=copy.deepcopy(mapping);need(set(m['functions'])==set(fns),'E_MAP','function identity set changed')
  if entry is not None:need(entry in (m['entry'],next(n for n,r in m['functions'].items()if r['id']==m['entry'])),'E_MAP','entry differs from prior map')
 else:
  entry=entry or(next(iter(fns))if len(fns)==1 else None);need(entry in fns,'E_REF','explicit initial C entry required')
  m=initial_map(a,abi_name,{k:(ps,t)for k,(_,ps,t)in fns.items()},entry)
 fm=m['functions'];g={'schema':1,'entry':m['entry'],'defs':{}}
 def fit(row,t,p):
  x,s,tr=row;c=convert(x,s,t,a)
  if c['required_original_domain']:domains.append({'source':p,**c['required_original_domain']})
  return irow(t,c['value'],tr)
 def condition(row,p):return fit(row,a.type('_Bool'),p)
 def implicit_prom(row,p):return fit(row,promote(row[1],a),p)
 for name,(node,ps,ret)in fns.items():
  f=fm[name];need([(z['name'],z['c_type'])for z in f['ports']]==[(n,t.name)for n,t in ps]and f['returns']['c_type']==ret.name,'E_MAP','stable C rank/ports/return differ',name)
  need(all(not reserved(p)and p not in fm for p,t in ps),'E_REF','reserved/shadowing parameter',name)
  declared={p:t for p,t in ps};ids={z['name']:z['id']for z in f['ports']};oldlocals=f['locals'];slots=set(ids.values());generated=set();discard_index=0;ordered_nodes=0
  fn_helpers=helpers if helper_by_fn is None else helper_by_fn[name];views=views_by_fn.get(name,{})
  def view_obj(n):
   v=views[n];return {'id':v['base_port_id'],'c_type':v['c_type'],'type':v['type'],'extent':v['minimum_extent'],'mutable':not v['read_only'],'view':True,'cell_port_id':v['cell_port_id']}
  def view_cell(d):return ref(d['cell_port_id']if d.get('view')else 'state-'+d['id'])
  def view_index(d,ix):
   if 'interior_offset'in d:return object_relative_index(a,d,ix,d['interior_offset'])
   return view_safe_index(a,ref(d['id']),ix)if d.get('view')else ix
  def view_argument(n,target,p):
   # Only a known fixed object or an incoming view, with a literal forward
   # subview offset. Never infer length from unknown T* or integer address.
   k=0
   if isinstance(n,c_ast.BinaryOp)and n.op=='+' and isinstance(n.left,c_ast.ID)and isinstance(n.right,c_ast.Constant):name=n.left.name;_,k=number(a,n.right)
   elif isinstance(n,c_ast.UnaryOp)and n.op=='&'and isinstance(n.expr,c_ast.ArrayRef)and isinstance(n.expr.name,c_ast.ID)and isinstance(n.expr.subscript,c_ast.Constant):name=n.expr.name.name;_,k=number(a,n.expr.subscript)
   else:
    need(isinstance(n,c_ast.ID),'E_UNSUPPORTED','view requires known array or literal forward subview',p);name=n.name
   if name in views:d=view_obj(name);base=ref(d['id'])
   else:
    need(name in data and data[name]['extent']is not None and data[name]['mutable'],'E_UNSUPPORTED','view requires explicit fixed mutable DataID or prior view',p);d=data[name];base=literal(a.type('long'),0)
   need(d['c_type']==target['c_type']and d['type']==target['type']and (target['read_only']or d['mutable']),'E_TYPE','view exact C element rank and writable permission differ',p)
   need(0<=k and d['extent']-k>=target['minimum_extent'],'E_BOUNDS','cannot prove required remaining minimum view extent',p)
   if not d.get('view'):b=literal(a.type('long'),k)
   else:b=view_base_add(a,base,k)
   return b,view_cell(d)
  def fresh(k):
   need(k not in slots and all(z['id']!=k for z in oldlocals.values()),'E_MAP','state temporary collides with stable local',name);generated.add(k);return k
  def data_get(d):
   return prim('read',view_cell(d))if d['mutable']or d.get('view')else call(d['id'],[])
  def index_value(n,*,read_access=False,object_id=None):
   q=expr(n)
   # This *read* has no intervening C effect. Its base is a known fixed
   # array or incoming typed view, neither evaluated by an arbitrary call;
   # the index is a single admitted nonvolatile scalar object read, not
   # an assignment or arbitrary expression. No host/thread/escape exists.
   scalar= data.get(n.name) if read_access and isinstance(n,c_ast.ID) else None
   scalar_read=bool(scalar and scalar['extent'] is None and scalar['mutable'])
   need(not q[2] or scalar_read,'E_ORDER','index must use pure non-abrupt locals/literals; a direct mutable scalar ID is admitted for read only',loc(n))
   if scalar_read:
    domains.append({'source':loc(n),'operation':'nonvolatile_scalar_read_index','object_id':object_id,'index_data_id':scalar['id'],'defined_domain':'one actual scalar read in a closed array/view read; stable base, index DataID, no write, volatile, arbitrary call or concurrent mutation; checked conversion and object bounds'})
   y=fit(q,a.type('int'),loc(n)) if q[1].is_bool else q
   return {'op':'cast_int','to':keydesc('i64'),'mode':'checked','value':y[0]}
  def array_parts(n,*,read_access=False):
   need(isinstance(n,c_ast.ArrayRef),'E_UNSUPPORTED','direct fixed array/view only',loc(n))
   base=n.name;k=None
   if isinstance(base,c_ast.BinaryOp)and base.op=='+'and isinstance(base.left,c_ast.ID)and isinstance(base.right,c_ast.Constant):
    name=base.left.name;_,k=number(a,base.right)
   elif isinstance(base,c_ast.UnaryOp)and base.op=='&'and isinstance(base.expr,c_ast.ArrayRef)and isinstance(base.expr.name,c_ast.ID)and isinstance(base.expr.subscript,c_ast.Constant):
    name=base.expr.name.name;_,k=number(a,base.expr.subscript)
   else:
    need(isinstance(base,c_ast.ID),'E_UNSUPPORTED','fixed array/view or explicit literal same-object interior base only, no generic pointer',loc(n));name=base.name
   if name in views:d=view_obj(name)
   else:
    need(name in data and data[name]['extent']is not None,'E_UNSUPPORTED','direct fixed array, no pointer/array decay',loc(n));d=data[name]
   if k is not None:
    need(0<=k<=d['extent'],'E_BOUNDS','interior base formation exceeds proven extent/minimum (one-past allowed)',loc(n));d={**d,'interior_offset':k}
    domains.append({'source':loc(n),'operation':'same_object_relative_index','object_id':d['id'],'literal_base_offset':k,'known_extent_or_minimum':d['extent'],'defined_domain':'actual object bounds after checked signed relative index addition; no pointer value/escape; base formation independently valid'})
   # Bare view bounds use the historical pure-expression select, which
   # may evaluate its operand twice. It cannot represent the new *single*
   # actual read, even if the closed runtime would return the same value.
   # A literal interior view has a single checked absolute index instead.
   return d,index_value(n.subscript,read_access=read_access and (not d.get('view') or 'interior_offset'in d),object_id=d['id'])

  def hcall(n,rows,p):
   need(fn_helpers,'E_REF','checked width helper requires exact adapter',p)
   h=n.removeprefix('bindw_');parts=h.split('_');k=parts[0];need(k in C_TYPES,'E_UNSUPPORTED','unknown checked helper',p);t=ct(a,k)
   def exact_args(keys):
    need([key(r[1])for r in rows]==keys,'E_TYPE','exact checked helper operands differ',p)
   v=[r[0]for r in rows];tr=any(r[2]for r in rows)
   if len(parts)==2 and parts[1]=='const'and k!='bool':
    exact_args(['u64']);need(v[0].get('op')=='const_int','E_TYPE','checked literal requires explicit constant bits',p)
    bits=int(v[0]['bits_hex'],16);need(bits<(1<<t.bits),'E_TYPE','constant exceeds width',p);return irow(t,{'op':'const_int','type':t.descriptor(),'bits_hex':format(bits,f'0{t.bits//4}x')})
   if len(parts)==4 and parts[1]=='to'and parts[2]in C_TYPES and parts[3]in ('checked','wrap')and k!='bool'and parts[2]!='bool':
    exact_args([k]);u=ct(a,parts[2]);return irow(u,{'op':'cast_int','to':u.descriptor(),'mode':parts[3],'value':v[0]},tr or parts[3]=='checked'and not rules.contains(u,t))
   if len(parts)==3 and parts[1]in AR and parts[2]in ('checked','wrap')and k!='bool':
    exact_args([k,k]);return irow(t,t_op('int_binary',parts[1],v,overflow=parts[2]),tr or parts[2]=='checked'or parts[1]in ('div','mod'))
   need(len(parts)==2,'E_UNSUPPORTED','unknown checked helper',p);op=parts[1]
   if op=='select':
    exact_args(['bool',k,k]);return irow(t,prim('select',*v),tr)
   if k=='bool'and op in ('and','or','not','eq','ne'):
    exact_args(['bool']if op=='not'else['bool','bool']);return irow(t,prim(op,*v),tr)
   if k!='bool'and op in CMP:
    exact_args([k,k]);return irow(a.type('_Bool'),t_op('int_compare',op,v),tr)
   if k!='bool'and op in BIT:
    exact_args([k,k]);return irow(t,t_op('bit_binary',op,v),tr)
   if k!='bool'and op=='not':
    exact_args([k]);return irow(t,t_op('bit_unary','not',v),tr)
   if k!='bool'and op in ('shl','lshr','ashr'):
    exact_args([k,'u32']);need(op!='ashr'or t.signed,'E_TYPE','arithmetic right shift requires signed',p)
    return irow(t,t_op('shift',op,v,count_policy='checked'),True)
   need(False,'E_UNSUPPORTED','unknown checked helper',p)
  def const_truth(row):
   x=row[0]
   if x.get('op')=='const'and type(x.get('value'))is bool:return x['value']
   if x.get('op')=='const_int':return int(x['bits_hex'],16)!=0
   return None
  allowed_read_caps={ 'state-'+d['id']for d in data.values()if d['mutable']}|{v['cell_port_id']for v in views.values()}
  def readonly(x):return readonly_operand(x,allowed_caps=allowed_read_caps)
  def expr(n):
   p=loc(n)
   if isinstance(n,c_ast.ArrayRef):
    d,ix=array_parts(n,read_access=True);return irow(a.type(d['c_type']),prim('get',data_get(d),view_index(d,ix)),True)
   if isinstance(n,c_ast.ID):
    need(n.name not in views,'E_UNSUPPORTED','view cannot decay, escape or be treated as scalar/address',p)
    if n.name in data:
     d=data[n.name];need(d['extent']is None,'E_UNSUPPORTED','whole array value or decay prohibited',p)
     return irow(a.type(d['c_type']),data_get(d),d['mutable'])
    if n.name in ('true','false'):return irow(a.type('_Bool'),{'op':'const','value':n.name=='true'})
    if n.name in MACRO_TYPES:
     k,end=MACRO_TYPES[n.name];u=a.type(k);t=promote(u,a);v=u.interval()[end=='MAX'];return irow(t,literal(t,v))
    need(n.name in declared,'E_REF','unknown local/macro '+n.name,p);return irow(declared[n.name],ref(ids[n.name]))
   if isinstance(n,c_ast.Constant):t,v=number(a,n);return irow(t,literal(t,v))
   if isinstance(n,c_ast.Cast):return fit(expr(n.expr),ast_type(a,n.to_type.type),p)
   if isinstance(n,c_ast.UnaryOp):
    z=expr(n.expr);op=n.op
    if op=='!':b=condition(z,p);t=a.type('int');return fit(irow(a.type('_Bool'),prim('not',b[0]),b[2]),t,p)
    need(op in ('+','-','~'),'E_UNSUPPORTED','side effect/address/sizeof operator not supported',p)
    x,t,tr=implicit_prom(z,p)
    if op=='+':return irow(t,x,tr)
    if op=='~':return irow(t,t_op('bit_unary','not',[x]),tr)
    if t.signed:domains.append({'source':p,'operation':'neg','defined_domain':'signed mathematical result in range'})
    return irow(t,t_op('int_binary','sub',[literal(t,0),x],overflow='checked'if t.signed else'wrap'),tr or t.signed)
   if isinstance(n,c_ast.TernaryOp) and expanded_cpp:
    c=expr(n.cond);l=expr(n.iftrue);r=expr(n.iffalse);t=usual(l[1],r[1],a);x,y=fit(l,t,p),fit(r,t,p);known=const_truth(c)
    # C requires both branch types to be valid even if a constant suppresses
    # execution. We already checked both. Do not evaluate the unused node.
    if known is not None:return x if known else y
    need(not x[2] and not y[2],'E_ORDER','nested conditional with potential effects/trap requires explicit ordered activation',p)
    b=condition(c,p);return irow(t,prim('select',b[0],x[0],y[0]),b[2])
   if isinstance(n,c_ast.BinaryOp):
    op=n.op;l=expr(n.left);r=expr(n.right)
    if op in ('&&','||'):
     if expanded_cpp:
      known=const_truth(l)
      if known is not None:
       if (op=='&&'and not known)or(op=='||'and known):return irow(a.type('int'),literal(a.type('int'),int(known)))
       return fit(condition(r,p),a.type('int'),p)
     need(not l[2] and not r[2],'E_ORDER','C short-circuit must not suppress possible trap/divergence',p)
     x=condition(l,p);y=condition(r,p);return fit(irow(a.type('_Bool'),prim('and'if op=='&&'else'or',x[0],y[0])),a.type('int'),p)
    if not constant_context:
     if l[2] and r[2] and readonly(l[0])and readonly(r[0]):
      domains.append({'source':p,'operation':'independent_nonvolatile_readonly_operands','c_operator':op,'defined_domain':'both operands independently nonvolatile reads / ordinary typed value operations; no calls, writes or host effects; deterministic left-to-right Bind evaluation is observationally equivalent on C-defined inputs; invalid C domain is not an equivalence claim'})
     else:abrupt([l,r],p)
    if op in ('<<','>>'):
     x,t,tr=implicit_prom(l,p);y=implicit_prom(r,p)
     if key(y[1])!='u32':y=irow(a.type('unsigned int'),{'op':'cast_int','to':keydesc('u32'),'mode':'checked','value':y[0]},True)
     domains.append({'source':p,'operation':'shift','defined_domain':'count within promoted left width; signed left shift nonnegative representable; ABI arithmetic right shift'})
     # Ordinary Bind shl is a fixed-width bit operation. C's *signed*
     # left shift has an additional domain. In a closed strict constant
     # expression compile that domain into ordinary typed Bool expressions;
     # the same real VM must evaluate it before import can materialize a value.
     if constant_context and op=='<<'and t.signed:
      limit=t_op('shift','ashr',[literal(t,t.interval()[1]),y[0]],count_policy='checked')
      constant_guards.append(prim('and',t_op('int_compare','ge',[x,literal(t,0)]),t_op('int_compare','le',[x,limit])))
     return irow(t,t_op('shift','shl'if op=='<<'else'ashr'if t.signed else'lshr',[x,y[0]],count_policy='checked'),True)
    need(op in C_OP,'E_UNSUPPORTED','unsupported C binary operation',p);z=C_OP[op];t=usual(l[1],r[1],a);x,y=fit(l,t,p),fit(r,t,p);v=[x[0],y[0]];tr=x[2]or y[2]
    if z in CMP:return fit(irow(a.type('_Bool'),t_op('int_compare',z,v),tr),a.type('int'),p)
    if z in BIT:return irow(t,t_op('bit_binary',z,v),tr)
    if t.signed or z in ('div','mod'):domains.append({'source':p,'operation':z,'defined_domain':'signed result representable; divisor nonzero and signed min/-1 excluded when applicable'})
    return irow(t,t_op('int_binary',z,v,overflow='checked'if t.signed else'wrap'),tr or t.signed or z in ('div','mod'))
   if isinstance(n,c_ast.FuncCall):
    need(isinstance(n.name,c_ast.ID)and n.name.name not in declared,'E_REF','indirect/shadowed call',p);k=n.name.name;raw=[]if n.args is None else n.args.exprs
    if k.startswith('bindw_'):
     rows=[expr(v)for v in raw];row=hcall(k,rows,p)
     if not(row[0].get('op')in ('int_binary','bit_binary','shift','int_compare') and all(readonly(z[0])for z in rows)):abrupt(rows,p)
     return row
    need(k in fm and k in visible[name],'E_REF','ordinary defined call not visible',p)
    dst=fm[k];need(len(raw)==len(dst['ports']),'E_PORT','wrong argument count',p);targets=views_by_fn.get(k,{});ordinary=[];edges=[];caps=[]
    for z,node in zip(dst['ports'],raw):
     if z['name']in targets:
      target=targets[z['name']];base,cap=view_argument(node,target,p);edges.append((z['id'],base));caps.append((target['cell_port_id'],cap))
     else:
      row=expr(node);ordinary.append(row);edges.append((z['id'],fit(row,a.type(z['c_type']),p)[0]))
    abrupt(ordinary,p);return irow(a.type(dst['returns']['c_type']),call(dst['id'],edges+caps),True)
   need(False,'E_UNSUPPORTED','unsupported expression '+type(n).__name__,p)
  def legacy_result_statements(n,sink,target,p):
   # A C conditional in a statement's result position can use the existing
   # ordinary lazy activation, no generated source-local identity.
   # Used for local declaration/assignment and return only. The emitted
   # C inverse spells this as explicit if/else; exact whole graph reimport.
   def emit(row):return sink(fit(row,target,p)[0])
   if expanded_cpp and isinstance(n,c_ast.TernaryOp):
    c=expr(n.cond);l=expr(n.iftrue);r=expr(n.iffalse);t=usual(l[1],r[1],a);x,y=fit(l,t,p),fit(r,t,p)
    return [{'op':'activate','mode':'once','cond':condition(c,p)[0],'body':[emit(x)],'else':[emit(y)]}]
   if expanded_cpp and isinstance(n,c_ast.BinaryOp)and n.op in ('&&','||'):
    l=condition(expr(n.left),p);r=fit(condition(expr(n.right),p),a.type('int'),p);zero=irow(a.type('int'),literal(a.type('int'),0));one=irow(a.type('int'),literal(a.type('int'),1))
    x,y=(r,zero)if n.op=='&&'else(one,r)
    return [{'op':'activate','mode':'once','cond':l[0],'body':[emit(x)],'else':[emit(y)]}]
   return [emit(expr(n))]
  def has_syntax(n,*,assign_only=False):
   # FuncCall.args is pycparser's argument container, not itself a comma
   # operator. A nested ExprList inside an individual operand remains ordered.
   if isinstance(n,c_ast.Assignment):return True
   if isinstance(n,c_ast.ExprList)and not assign_only:return True
   if isinstance(n,c_ast.FuncCall):
    return any(has_syntax(x,assign_only=assign_only)for x in ([n.name]+([]if n.args is None else n.args.exprs)))
   return any(has_syntax(x,assign_only=assign_only)for _,x in n.children())
  def discard_row(row):
   nonlocal discard_index
   need(discard_index<4096,'E_RESOURCE','bounded ordered expression discard temporaries')
   k=fresh('order-discard-'+str(discard_index));discard_index+=1
   return [{'op':'bind','target':k,'value':row[0]}]
  def ordinary_plan(row):
   return (row[1],lambda sink:sink(row),lambda:discard_row(row),False)
  def result_statements(n,sink,target,p):
   if not has_syntax(n)and not(isinstance(n,c_ast.TernaryOp)and not expanded_cpp):
    return legacy_result_statements(n,sink,target,p)
   return value_plan(n)[1](lambda row:[sink(fit(row,target,p)[0])])
  def assignment_plan(s):
   p=loc(s)
   need(s.op=='=','E_UNSUPPORTED','explicit simple assignment expression only',p)
   # Assignment nested inside RHS can overlap its outer modification.
   # An ordinary scalar local has no address/escape in this profile, so an
   # outer local distinct from every nested scalar target is provably
   # disjoint from inner state/view writes and other locals. That one case
   # needs no guessed alias order; all shared-object overlap stays refused.
   if has_syntax(s.rvalue,assign_only=True):
    outer=s.lvalue.name if isinstance(s.lvalue,c_ast.ID)and s.lvalue.name in declared and s.lvalue.name not in views else None
    def writes_local(n):
     if isinstance(n,c_ast.Assignment)and isinstance(n.lvalue,c_ast.ID)and n.lvalue.name==outer:return True
     return any(writes_local(x)for _,x in n.children())
    need(outer is not None and not writes_local(s.rvalue),'E_ORDER','nested RHS assignment requires provably distinct ordinary outer local or explicit separate sequenced operand',p)
   if isinstance(s.lvalue,c_ast.ArrayRef)or isinstance(s.lvalue,c_ast.ID)and s.lvalue.name in data:
    if isinstance(s.lvalue,c_ast.ArrayRef):d,ix=array_parts(s.lvalue)
    else:d=data[s.lvalue.name];need(d['extent']is None,'E_UNSUPPORTED','whole array assignment prohibited',p);ix=None
    need(d['mutable'],'E_EFFECT','immutable object cannot be assigned',p)
    dat=d['id'];cap=view_cell(d);t=a.type(d['c_type'])
    def write(row):
     v=fit(row,t,p)[0];sink=fresh('state-write-'+dat);out=[]
     if ix is not None:
      ik=fresh('array-index-'+dat);vk=fresh('array-value-'+dat)
      out.extend([{'op':'bind','target':ik,'value':ix},{'op':'bind','target':vk,'value':v}])
      v=prim('put',prim('read',cap),view_index(d,ref(ik)),ref(vk))
     out.append({'op':'bind','target':sink,'value':prim('write',cap,v)});return out
    def perform():
     if has_syntax(s.rvalue):return value_plan(s.rvalue)[1](write)
     # Old data assignment shapes remain exact wherever ordinary expr()
     # succeeds. A direct lazy RHS that used to be unsupported can now
     # instead use the same ordinary activation mechanism.
     try:row=expr(s.rvalue)
     except BridgeError as e:
      direct_lazy=isinstance(s.rvalue,c_ast.TernaryOp)or isinstance(s.rvalue,c_ast.BinaryOp)and s.rvalue.op in ('&&','||')
      if not direct_lazy or e.data().get('code')not in ('E_ORDER','E_UNSUPPORTED'):raise
      return value_plan(s.rvalue)[1](write)
     return write(row)
    # With a closed nonvolatile object, after the assignment and with no
    # intervening effect, reading the same location returns the converted
    # assigned C value. Array index was pure, locals cannot be changed by a
    # call and nested RHS assignment is excluded. No stale list snapshot.
    read=data_get(d)if ix is None else prim('get',data_get(d),view_index(d,ix))
    value=irow(t,read,True)
   else:
    need(isinstance(s.lvalue,c_ast.ID)and s.lvalue.name in declared and s.lvalue.name not in views,'E_UNSUPPORTED','explicit scalar local or declared data assignment only; view cannot rebind',p)
    k=s.lvalue.name;t=declared[k]
    def perform():return result_statements(s.rvalue,lambda v:{'op':'bind','target':ids[k],'value':v},t,p)
    value=irow(t,ref(ids[k]))
   return (t,lambda sink:perform()+sink(value),perform,False)
  def value_plan(n):
   """Typed continuation over ordinary statements, never an evaluator.
   The fourth flag means emitting a value may duplicate a continuation into
   mutually exclusive branches. Conditions needing another such continuation
   are explicitly deferred instead of exponential branch duplication.
   """
   nonlocal ordered_nodes
   ordered_nodes+=1;need(ordered_nodes<=8192,'E_RESOURCE','bounded ordered expression lowering')
   p=loc(n)
   if isinstance(n,c_ast.Assignment):return assignment_plan(n)
   if isinstance(n,c_ast.ExprList):
    need(len(n.exprs)>=2,'E_UNSUPPORTED','ordinary comma expression with at least two operands',p)
    children=[value_plan(x)for x in n.exprs];last=children[-1]
    def prefix():return [s for item in children[:-1]for s in item[2]()]
    return (last[0],lambda sink:prefix()+last[1](sink),lambda:prefix()+last[2](),last[3])
   if isinstance(n,c_ast.TernaryOp):
    c=value_plan(n.cond)if has_syntax(n.cond)else ordinary_plan(expr(n.cond))
    need(not c[3],'E_UNSUPPORTED','nested branching condition needs explicit ordered local',p)
    l=value_plan(n.iftrue);r=value_plan(n.iffalse);t=usual(l[0],r[0],a)
    def emit(sink):
     def branch(row):return [{'op':'activate','mode':'once','cond':condition(row,p)[0],'body':l[1](lambda v:sink(fit(v,t,p))),'else':r[1](lambda v:sink(fit(v,t,p)))}]
     return c[1](branch)
    return (t,emit,lambda:emit(discard_row),True)
   if isinstance(n,c_ast.BinaryOp)and n.op in ('&&','||'):
    l=value_plan(n.left)if has_syntax(n.left)else ordinary_plan(expr(n.left));need(not l[3],'E_UNSUPPORTED','nested branching short-circuit left needs explicit ordered local',p)
    r=value_plan(n.right);t=a.type('int');zero=irow(t,literal(t,0));one=irow(t,literal(t,1));op=n.op
    def emit(sink):
     def branch(row):
      def right():return r[1](lambda v:sink(fit(condition(v,p),t,p)))
      return [{'op':'activate','mode':'once','cond':condition(row,p)[0],'body':right()if op=='&&'else sink(one),'else':sink(zero)if op=='&&'else right()}]
     return l[1](branch)
    return (t,emit,lambda:emit(discard_row),True)
   return ordinary_plan(expr(n))
  def block(n,top=False):
   need(isinstance(n,c_ast.Compound),'E_UNSUPPORTED','explicit braces required',loc(n));out=[]
   for s in n.block_items or []:
    p=loc(s)
    if isinstance(s,c_ast.Decl):
     k=s.name;need(top and k and not reserved(k)and k not in declared and k not in fm and not s.storage and not s.quals and not s.align and s.bitsize is None,'E_UNSUPPORTED','unique ordinary outer local declaration',p)
     t=ast_type(a,s.type);slot=oldlocals.get(k,smap(t,k))
     need(slot['c_type']==t.name and slot['type']==t.descriptor()and slot['id']not in slots,'E_MAP','local identity/rank changed',p)
     declared[k]=t;ids[k]=slot['id'];slots.add(slot['id'])
     if s.init is not None:out.extend(result_statements(s.init,lambda v:{'op':'bind','target':slot['id'],'value':v},t,p))
    elif isinstance(s,c_ast.Assignment):out.extend(assignment_plan(s)[2]())
    elif isinstance(s,c_ast.Return):
     need(s.expr is not None,'E_TYPE','explicit return value',p);out.extend(result_statements(s.expr,lambda v:{'op':'end','value':v},ret,p))
    elif isinstance(s,(c_ast.If,c_ast.While)):
     isif=isinstance(s,c_ast.If);y={'op':'activate','mode':'once'if isif else'keep','cond':condition(expr(s.cond),p)[0],'body':block(s.iftrue if isif else s.stmt)}
     if isif and s.iffalse is not None:y['else']=block(s.iffalse)
     out.append(y)
    elif isinstance(s,(c_ast.ExprList,c_ast.FuncCall,c_ast.TernaryOp,c_ast.BinaryOp,c_ast.UnaryOp,c_ast.ID,c_ast.Constant,c_ast.Cast,c_ast.ArrayRef)):out.extend(value_plan(s)[2]())
    else:need(False,'E_UNSUPPORTED','unsupported C statement '+type(s).__name__,p)
   return out
  body=block(node.body,True);need(set(oldlocals)<=set(declared),'E_MAP','retired C local requires explicit migration',name)
  bound=set(z['id']for z in f['ports'])
  def bindings(x):
   if isinstance(x,list):
    for z in x:bindings(z)
   elif isinstance(x,dict):
    if x.get('op')=='bind':bound.add(x['target'])
    for z in x.values():bindings(z)
  bindings(body);need(bound==set(ids.values())|generated,'E_UNSUPPORTED','declaration without any ordinary binding is outside this projection',name)
  f['locals']={k:smap(t,ids[k])for k,t in declared.items()}
  g['defs'][f['id']]={'params':{**{z['id']:z['type']for z in f['ports']},**{v['cell_port_id']:{'cell':{'list':v['type']}}for v in views.values()}},'returns':ret.descriptor(),'body':body}
 # Recover original stable ordered edges only if exact current normalized
 # argument fingerprints and target match, never guess a different site.
 for z in sorted((mapping or {}).get('annotations',[])if parsed is None else [],key=lambda z:-len(z['path'])):
  try:
   n=g
   for k in z['path']:n=n[k]
  except (KeyError,IndexError,TypeError):continue
  if isinstance(n,dict)and n.get('op')=='call'and n['target']==z['target']and normalized_call_sha(n)==z['fingerprint']:
   e={p['port']:p for p in n['args']}
   if set(e)==set(z['port_order']):n['args']=[e[k]for k in z['port_order']]
 m['source_sha256']=digest(g);m['annotations']=annotations(g)
 notes={'abi':abi_doc(abi_name),'comments':comments,'defined_c_domain_obligations':domains,'uses_exact_generated_helper':helpers}
 if constant_context:notes['constant_guards']=constant_guards
 return g,m,notes

def constant_expression(abi_name,n,target):
 """One shared C expression lowerer, not a constant evaluator.
 The closed AST has no references to program state, calls, or effects.
 Strict arithmetic operands really evaluate; lazy/unevaluated constructs
 stay outside this profile until their domain guards can be path-scoped.
 """
 a=abi_for(abi_name);a.validate(target)
 count=0
 def visit(x,depth=0):
  nonlocal count
  count+=1;need(count<=512 and depth<=64,'E_RESOURCE','bounded C constant expression',loc(x))
  if isinstance(x,c_ast.Constant):number(a,x);return
  if isinstance(x,c_ast.ID):
   need(x.name in MACRO_TYPES or x.name in ('true','false'),'E_UNSUPPORTED','constant expression has nonconstant ID',loc(x));return
  if isinstance(x,c_ast.Cast):ast_type(a,x.to_type.type);visit(x.expr,depth+1);return
  if isinstance(x,c_ast.UnaryOp):
   need(x.op in ('+','-','~','!'),'E_UNSUPPORTED','constant expression requires supported pure integral unary operation',loc(x));visit(x.expr,depth+1);return
  if isinstance(x,c_ast.BinaryOp):
   need(x.op in C_OP or x.op in ('<<','>>'),'E_UNSUPPORTED','constant expression lazy/other operator not admitted in strict profile',loc(x));visit(x.left,depth+1);visit(x.right,depth+1);return
  need(False,'E_UNSUPPORTED','constant expression requires closed integral AST (no calls/state/sizeof/ternary)',loc(x))
 visit(n)
 # The return target is the actual C destination type. The existing fit()
 # handles its integral conversion, rank, bool and pinned narrowing rule.
 fn=c_parser.CParser().parse(target.name+' constant_eval(void){return 0;}').ext[0]
 fn.body.block_items[0].expr=copy.deepcopy(n)
 g,_,notes=import_c('',abi_name,entry='constant_eval',parsed=([fn],False,[]),constant_context=True)
 d=g['defs'][g['entry']];guards=notes['constant_guards'];need(len(d['body'])==1 and d['body'][0]['op']=='end','E_UNSUPPORTED','closed strict expression must lower to one ordinary return')
 fields={'value':d['body'][0]['value']};types={'value':target.descriptor()}
 for i,x in enumerate(guards):
  k='guard'+str(i);fields[k]=x;types[k]={'kind':'bool'}
 d['returns']={'record':types};d['body']=[{'op':'end','value':{'op':'record','fields':fields}}]
 need(len(canon(g))<=256*1024,'E_RESOURCE','bounded expanded constant graph')
 return g,len(guards)

def graph_types(g,a,*,pure_calls=(),ordered_calls=(),rendering_reads=()):
 need(isinstance(g,dict)and set(g)=={'schema','entry','defs'}and g['schema']==1 and isinstance(g['defs'],dict)and g['entry']in g['defs'],'E_UNSUPPORTED','ordinary pure scalar schema1 source, no imports/constraints or hidden metadata')
 sig={};envs={}
 for id,f in g['defs'].items():
  need(set(f)=={'params','returns','body'}and isinstance(f['params'],dict),'E_UNSUPPORTED','ordinary concrete scalar definition')
  sig[id]=({k:desc_key(t)for k,t in f['params'].items()},desc_key(f['returns']))
 def infer(x,env,p):
  need(isinstance(x,dict)and 'op'in x,'E_UNSUPPORTED','ordinary expression required',p);op=x['op']
  if op=='const_int':
   need(set(x)=={'op','type','bits_hex'},'E_SCHEMA','exact constant fields',p);k=desc_key(x['type']);need(k!='bool'and isinstance(x['bits_hex'],str)and re.fullmatch(r'[0-9a-f]{'+str(int(k[1:])//4)+r'}',x['bits_hex']),'E_TYPE','exact bit literal',p);return k,False
  if op=='const':need(set(x)=={'op','value'}and type(x['value'])is bool,'E_TYPE','ordinary Bool literal only',p);return 'bool',False
  if op=='ref':need(set(x)=={'op','id'}and x['id']in env,'E_REF','unbound scalar local',p);return env[x['id']],False
  if op=='call':
   need(set(x)=={'op','target','args'}and x['target']in sig,'E_REF','closed call target',p);ps,t=sig[x['target']];r=[];seen=set()
   for e in x['args']:
    need(set(e)=={'port','value'}and e['port']in ps and e['port']not in seen,'E_PORT','duplicate/unknown stable port',p);seen.add(e['port']);w=infer(e['value'],env,p);need(w[0]==ps[e['port']],'E_TYPE','call types differ',p);r.append((None,*w))
   need(seen==set(ps),'E_PORT','missing stable ports',p)
   if x['target'] not in ordered_calls:abrupt(r,p)
   return t,x['target']not in pure_calls or any(z[2]for z in r)
  if op=='cast_int':
   need(set(x)=={'op','to','mode','value'}and x['mode']in ('checked','wrap'),'E_SCHEMA','exact explicit cast',p);k,tr=infer(x['value'],env,p);t=desc_key(x['to']);need(k!='bool'and t!='bool','E_TYPE','numeric cast only',p)
   return t,tr or x['mode']=='checked'and not rules.contains(ct(a,t),ct(a,k))
  need(op in ('int_binary','bit_binary','bit_unary','int_compare','shift','prim'),'E_UNSUPPORTED','unsupported ordinary scalar operation '+str(op),p)
  required={'op','args','name'}if op=='prim'else {'op','args','operator'}|({'overflow'}if op=='int_binary'else{'count_policy'}if op=='shift'else set())
  need(set(x)==required and isinstance(x['args'],list),'E_SCHEMA','exact operation shape',p)
  r=[(None,*infer(v,env,p))for v in x['args']]
  if not(op in ('int_binary','bit_binary','shift','int_compare') and all(readonly_operand(v,rendering_reads=rendering_reads)for v in x['args'])):abrupt(r,p)
  ks=[v[1]for v in r];tr=any(v[2]for v in r)
  if op=='prim':
   n=x['name']
   if n=='select':need(len(ks)==3 and ks[0]=='bool'and ks[1]==ks[2],'E_TYPE','exact scalar select',p);return ks[1],tr
   need(n in ('not','and','or','eq','ne')and ks==(['bool']if n=='not'else['bool','bool']),'E_UNSUPPORTED','ordinary Bool primitive only',p);return 'bool',tr
  n=x['operator'];need(ks and ks[0]!='bool','E_TYPE','exact integer operand',p);t=ks[0]
  if op=='shift':need(ks==[t,'u32']and n in ('shl','lshr','ashr')and (n!='ashr'or t.startswith('i'))and x['count_policy']=='checked','E_TYPE','exact checked shift',p);return t,True
  if op=='bit_unary':need(ks==[t]and n=='not','E_TYPE','exact complement',p);return t,tr
  need(ks==[t,t],'E_TYPE','exact same integer type',p)
  if op=='int_compare':need(n in CMP,'E_OP','integer comparison',p);return 'bool',tr
  if op=='bit_binary':need(n in BIT,'E_OP','integer bitwise operation',p);return t,tr
  need(n in AR and x['overflow']in ('checked','wrap'),'E_OP','explicit arithmetic policy',p);return t,tr or x['overflow']=='checked'or n in ('div','mod')
 for id,f in g['defs'].items():
  env=dict(sig[id][0])
  def block(rows):
   need(isinstance(rows,list),'E_SCHEMA','ordinary body list')
   for s in rows:
    p=id;op=s.get('op')
    if op=='bind':
     need(set(s)=={'op','target','value'}and s['value']is not None,'E_UNSUPPORTED','ordinary assigned scalar bind',p);k,_=infer(s['value'],env,p);need(s['target']not in env or env[s['target']]==k,'E_TYPE','local changes exact type',p);env[s['target']]=k
    elif op=='end':need(set(s)=={'op','value'}and infer(s['value'],env,p)[0]==sig[id][1],'E_TYPE','exact ordinary return',p)
    elif op=='activate':
     need(set(s)in ({'op','mode','cond','body'},{'op','mode','cond','body','else'})and s['mode']in ('once','keep')and (s['mode']=='once'or 'else'not in s)and infer(s['cond'],env,p)[0]=='bool','E_UNSUPPORTED','ordinary explicit if/while',p);block(s['body'])
     if 'else'in s:block(s['else'])
    else:need(False,'E_UNSUPPORTED','ordinary scalar statement only',p)
  block(f['body']);envs[id]=env
 return sig,envs,infer
def export_c(g,abi_name,prior=None):
 a=abi_for(abi_name);sig,envs,infer=graph_types(g,a)
 if prior is not None:
  validate_map(prior,a,abi_name);m=copy.deepcopy(prior)
  need(m['entry']==g['entry']and {f['id']for f in m['functions'].values()}==set(sig),'E_MAP','stable entry/definition set differs')
  for n,f in m['functions'].items():
   id=f['id'];ps,rt=sig[id]
   need({z['id']:desc_key(z['type'])for z in f['ports']}==ps and desc_key(f['returns']['type'])==rt,'E_MAP','stable signature/ABI differs',id)
   need({z['id']:desc_key(z['type'])for z in f['locals'].values()}==envs[id],'E_MAP','stable local type/identity differs',id)
 else:
  m={'schema':PROJECTION,'profile':PROFILE,'abi':abi_doc(abi_name),'source_sha256':'','entry':g['entry'],'functions':{},'annotations':[]}
  names=base.allocate_names(sig,'bwfn',base.C_KEYWORDS)
  for id,(ps,rt)in sorted(sig.items()):
   n='bwfn_'+names[id];ls=base.allocate_names(envs[id],'bwv',set(names.values())|base.C_KEYWORDS)
   locals_={'bwv_'+nm:smap(default_type(a,keydesc(envs[id][k])),k)for k,nm in ls.items()}
   m['functions'][n]={'id':id,'ports':[{'name':'bwv_'+ls[k],**locals_['bwv_'+ls[k]]}for k in sorted(ps)],'locals':locals_,'returns':smap(default_type(a,keydesc(rt)),'return')}
 m['source_sha256']=digest(g);m['annotations']=annotations(g);validate_map(m,a,abi_name)
 by={f['id']:(name,f)for name,f in m['functions'].items()}
 def cname(t):return 'bool'if t=='_Bool'else t
 def expression(x,id):
  env=envs[id];op=x['op'];name,f=by[id];ls={z['id']:n for n,z in f['locals'].items()}
  if op=='ref':return ls[x['id']]
  if op=='const':return 'true'if x['value']else'false'
  if op=='const_int':return f"bindw_{desc_key(x['type'])}_const(0x{x['bits_hex']}ULL)"
  if op=='call':
   n,callee=by[x['target']];args={e['port']:e['value']for e in x['args']}
   return n+'('+', '.join(expression(args[z['id']],id)for z in callee['ports'])+')'
  if op=='cast_int':
   k=infer(x['value'],env,id)[0];t=desc_key(x['to']);return f"bindw_{k}_to_{t}_{x['mode']}("+expression(x['value'],id)+')'
  args=[expression(y,id)for y in x['args']]
  if op=='prim':
   n=x['name'];k=infer(x,env,id)[0]if n=='select'else'bool'
  else:
   n=x['operator'];k=infer(x['args'][0],env,id)[0]
   if op=='int_binary':n+='_'+x['overflow']
  return f'bindw_{k}_{n}('+', '.join(args)+')'
 def proto(id):
  n,f=by[id];return cname(f['returns']['c_type'])+' '+n+'('+(', '.join(cname(z['c_type'])+' '+z['name']for z in f['ports'])or'void')+')'
 def block(rows,id,level):
  n,f=by[id];ls={z['id']:k for k,z in f['locals'].items()};pad='    '*level;out=[]
  for s in rows:
   if s['op']=='bind':out.append(pad+ls[s['target']]+' = '+expression(s['value'],id)+';')
   elif s['op']=='end':out.append(pad+'return '+expression(s['value'],id)+';')
   else:
    out.append(pad+('if'if s['mode']=='once'else'while')+' ('+expression(s['cond'],id)+') {')
    out+=block(s['body'],id,level+1);out.append(pad+'}')
    if 'else'in s:out[-1]+=' else {';out+=block(s['else'],id,level+1);out.append(pad+'}')
  return out
 out=['#include <stdint.h>','#include <stdbool.h>','#include <limits.h>','#include "bind_checked_width.h"',
      f'_Static_assert((CHAR_MIN < 0) == {int(a.plain_char_signed)}, "Bind explicit char ABI");','']+[proto(id)+';'for id in sorted(sig)]+['']
 for id in sorted(sig):
  n,f=by[id];ps={z['name']for z in f['ports']};out.append(proto(id)+' {')
  out += ['    '+cname(z['c_type'])+' '+k+';'for k,z in sorted(f['locals'].items())if k not in ps]
  out+=block(g['defs'][id]['body'],id,1)+['}','']
 text='\n'.join(out)
 # Reimport generated actual syntax and verify exact whole current graph
 # *before* public publication. No executable original C text in map.
 gg,mm,_=import_c(text,abi_name,m)
 need(canon(gg)==canon(g)and canon(mm)==canon(m),'E_MAP','generated C failed exact current graph/stable map reimport')
 return text,m
