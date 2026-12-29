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
def import_c(text,abi_name,mapping=None,entry=None):
 a=abi_for(abi_name);nodes,helpers,comments=preprocess(text,abi_name);proto={};fns={};visible={};domains=[]
 for n in nodes:
  need(isinstance(n,(c_ast.FuncDef,c_ast.Decl)),'E_UNSUPPORTED','closed ordinary scalar source only',loc(n));d=n.decl if isinstance(n,c_ast.FuncDef)else n
  need(d.name and not reserved(d.name),'E_REF','reserved/unsupported C symbol',loc(d));ps,t=signature(a,d)
  shape=([x.name for _,x in ps],t.name)
  need(d.name not in proto or proto[d.name]==shape,'E_ABI','declaration and definition C ranks/signature differ',loc(d));proto[d.name]=shape
  if isinstance(n,c_ast.FuncDef):
   need(d.name not in fns,'E_REF','duplicate function definition',loc(d));fns[d.name]=(n,ps,t);visible[d.name]=set(proto)
 need(fns and set(fns)==set(proto),'E_REF','unresolved closed function declaration')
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
  declared={p:t for p,t in ps};ids={z['name']:z['id']for z in f['ports']};oldlocals=f['locals'];slots=set(ids.values())
  def hcall(n,rows,p):
   need(helpers,'E_REF','checked width helper requires exact adapter',p)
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
  def expr(n):
   p=loc(n)
   if isinstance(n,c_ast.ID):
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
   if isinstance(n,c_ast.BinaryOp):
    op=n.op;l=expr(n.left);r=expr(n.right)
    if op in ('&&','||'):
     need(not l[2] and not r[2],'E_ORDER','C short-circuit must not suppress possible trap/divergence',p)
     x=condition(l,p);y=condition(r,p);return fit(irow(a.type('_Bool'),prim('and'if op=='&&'else'or',x[0],y[0])),a.type('int'),p)
    abrupt([l,r],p)
    if op in ('<<','>>'):
     x,t,tr=implicit_prom(l,p);y=implicit_prom(r,p)
     if key(y[1])!='u32':y=irow(a.type('unsigned int'),{'op':'cast_int','to':keydesc('u32'),'mode':'checked','value':y[0]},True)
     domains.append({'source':p,'operation':'shift','defined_domain':'count within promoted left width; signed left shift nonnegative representable; ABI arithmetic right shift'})
     return irow(t,t_op('shift','shl'if op=='<<'else'ashr'if t.signed else'lshr',[x,y[0]],count_policy='checked'),True)
    need(op in C_OP,'E_UNSUPPORTED','unsupported C binary operation',p);z=C_OP[op];t=usual(l[1],r[1],a);x,y=fit(l,t,p),fit(r,t,p);v=[x[0],y[0]];tr=x[2]or y[2]
    if z in CMP:return fit(irow(a.type('_Bool'),t_op('int_compare',z,v),tr),a.type('int'),p)
    if z in BIT:return irow(t,t_op('bit_binary',z,v),tr)
    if t.signed or z in ('div','mod'):domains.append({'source':p,'operation':z,'defined_domain':'signed result representable; divisor nonzero and signed min/-1 excluded when applicable'})
    return irow(t,t_op('int_binary',z,v,overflow='checked'if t.signed else'wrap'),tr or t.signed or z in ('div','mod'))
   if isinstance(n,c_ast.FuncCall):
    need(isinstance(n.name,c_ast.ID)and n.name.name not in declared,'E_REF','indirect/shadowed call',p);k=n.name.name;rows=[]if n.args is None else[expr(v)for v in n.args.exprs];abrupt(rows,p)
    if k.startswith('bindw_'):return hcall(k,rows,p)
    need(k in fm and k in visible[name],'E_REF','ordinary defined call not visible',p)
    dst=fm[k];need(len(rows)==len(dst['ports']),'E_PORT','wrong argument count',p)
    return irow(a.type(dst['returns']['c_type']),call(dst['id'],[(z['id'],fit(row,a.type(z['c_type']),p)[0])for z,row in zip(dst['ports'],rows)]),True)
   need(False,'E_UNSUPPORTED','unsupported expression '+type(n).__name__,p)
  def block(n,top=False):
   need(isinstance(n,c_ast.Compound),'E_UNSUPPORTED','explicit braces required',loc(n));out=[]
   for s in n.block_items or []:
    p=loc(s)
    if isinstance(s,c_ast.Decl):
     k=s.name;need(top and k and not reserved(k)and k not in declared and k not in fm and not s.storage and not s.quals and not s.align and s.bitsize is None,'E_UNSUPPORTED','unique ordinary outer local declaration',p)
     t=ast_type(a,s.type);slot=oldlocals.get(k,smap(t,k))
     need(slot['c_type']==t.name and slot['type']==t.descriptor()and slot['id']not in slots,'E_MAP','local identity/rank changed',p)
     declared[k]=t;ids[k]=slot['id'];slots.add(slot['id'])
     if s.init is not None:out.append({'op':'bind','target':slot['id'],'value':fit(expr(s.init),t,p)[0]})
    elif isinstance(s,c_ast.Assignment):
     need(s.op=='='and isinstance(s.lvalue,c_ast.ID)and s.lvalue.name in declared,'E_UNSUPPORTED','explicit simple local assignment only',p);k=s.lvalue.name
     out.append({'op':'bind','target':ids[k],'value':fit(expr(s.rvalue),declared[k],p)[0]})
    elif isinstance(s,c_ast.Return):
     need(s.expr is not None,'E_TYPE','explicit return value',p);out.append({'op':'end','value':fit(expr(s.expr),ret,p)[0]})
    elif isinstance(s,(c_ast.If,c_ast.While)):
     isif=isinstance(s,c_ast.If);y={'op':'activate','mode':'once'if isif else'keep','cond':condition(expr(s.cond),p)[0],'body':block(s.iftrue if isif else s.stmt)}
     if isif and s.iffalse is not None:y['else']=block(s.iffalse)
     out.append(y)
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
  bindings(body);need(bound==set(ids.values()),'E_UNSUPPORTED','declaration without any ordinary binding is outside this projection',name)
  f['locals']={k:smap(t,ids[k])for k,t in declared.items()}
  g['defs'][f['id']]={'params':{z['id']:z['type']for z in f['ports']},'returns':ret.descriptor(),'body':body}
 # Recover original stable ordered edges only if exact current normalized
 # argument fingerprints and target match, never guess a different site.
 for z in sorted((mapping or {}).get('annotations',[]),key=lambda z:-len(z['path'])):
  try:
   n=g
   for k in z['path']:n=n[k]
  except (KeyError,IndexError,TypeError):continue
  if isinstance(n,dict)and n.get('op')=='call'and n['target']==z['target']and normalized_call_sha(n)==z['fingerprint']:
   e={p['port']:p for p in n['args']}
   if set(e)==set(z['port_order']):n['args']=[e[k]for k in z['port_order']]
 m['source_sha256']=digest(g);m['annotations']=annotations(g)
 return g,m,{'abi':abi_doc(abi_name),'comments':comments,'defined_c_domain_obligations':domains,'uses_exact_generated_helper':helpers}

def graph_types(g,a):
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
   need(seen==set(ps),'E_PORT','missing stable ports',p);abrupt(r,p);return t,True
  if op=='cast_int':
   need(set(x)=={'op','to','mode','value'}and x['mode']in ('checked','wrap'),'E_SCHEMA','exact explicit cast',p);k,tr=infer(x['value'],env,p);t=desc_key(x['to']);need(k!='bool'and t!='bool','E_TYPE','numeric cast only',p)
   return t,tr or x['mode']=='checked'and not rules.contains(ct(a,t),ct(a,k))
  need(op in ('int_binary','bit_binary','bit_unary','int_compare','shift','prim'),'E_UNSUPPORTED','unsupported ordinary scalar operation '+str(op),p)
  required={'op','args','name'}if op=='prim'else {'op','args','operator'}|({'overflow'}if op=='int_binary'else{'count_policy'}if op=='shift'else set())
  need(set(x)==required and isinstance(x['args'],list),'E_SCHEMA','exact operation shape',p)
  r=[(None,*infer(v,env,p))for v in x['args']];abrupt(r,p);ks=[v[1]for v in r];tr=any(v[2]for v in r)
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
