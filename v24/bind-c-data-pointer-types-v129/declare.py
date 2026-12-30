#!/usr/bin/env python3
"""Read closed, preprocessed C declarations; derive explicit foreign callable
type shapes and stable positional ports. Declaration-only, never loads/calls C.
"""
import argparse,hashlib,json,pathlib,re,sys,os
from pycparser import CParser,c_ast
import pycparser
class Reject(Exception):
 def __init__(self,code,msg):self.code=code;super().__init__(msg)
def need(ok,code,msg):
 if not ok:raise Reject(code,msg)
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def type_id(t):return 'c-type:'+sha(canon(t))
def sig(params,ret):return {'kind':'c_function_signature','calling_convention':'c','prototype':True,'parameters':params,'returns':ret}
def ptr(t):return {'kind':'foreign_function_ref','signature':t}
def is_fn(t):return t['kind']=='c_function_signature'
def is_void(t):return t['kind']=='unit'
def scalar(words,abi):
 # Preserve distinct C types even when Bind value width is identical.
 if words==['void']:return {'kind':'unit','c_type':'void','bind_value_type':'unit'}
 if words==['_Bool']:return {'kind':'scalar','c_type':'_Bool','bind_value_type':'bool'}
 if words in (['float'],['double']):
  t=words[0];return {'kind':'scalar','c_type':t,'bind_value_type':'f32' if t=='float' else 'f64'}
 counts={k:words.count(k) for k in set(words)}
 need(all(k in ('signed','unsigned','char','short','int','long') for k in words) and counts.get('long',0)<=2 and all(v==1 or k=='long' and v==2 for k,v in counts.items()) and not('signed'in counts and 'unsigned'in counts),'E_TYPE','unsupported C scalar type: '+' '.join(words))
 unsigned='unsigned'in counts;signed='signed'in counts
 rank=[k for k in ('char','short','long') if k in counts];need(len(rank)<=1 and not('char'in counts and 'int'in counts),'E_TYPE','invalid integer specifier combination')
 if 'char'in counts:
  w=8;ct=('unsigned ' if unsigned else 'signed ' if signed else '')+'char';sign=not unsigned and (signed or abi=='lp64-signed-char')
 elif 'short'in counts:w=16;ct=('unsigned ' if unsigned else '')+'short';sign=not unsigned
 elif 'long'in counts:w=64;ct=('unsigned ' if unsigned else '')+('long long' if counts['long']==2 else 'long');sign=not unsigned
 else:w=32;ct='unsigned int' if unsigned else 'int';sign=not unsigned
 return {'kind':'scalar','c_type':ct,'bind_value_type':('i' if sign else 'u')+str(w),'bits':w,'signed':sign}
def shape(t):
 if is_fn(t):return {'params':[shape(x) for x in t['parameters']],'returns':shape(t['returns'])}
 if t['kind']=='foreign_function_ref':return {'foreign_function_reference':shape(t['signature'])}
 if t['kind']=='foreign_data_ref':return {'foreign_data_reference':{'pointee':t['pointee'],'pointee_qualifiers':t['pointee_qualifiers'],'pointer_bits':t['pointer_bits']}}
 return t['bind_value_type']
def show(t):
 if t['kind']=='foreign_function_ref':
  q=t['signature'];return 'CFn('+', '.join(show(x) for x in q['parameters'])+')->'+show(q['returns'])
 if t['kind']=='foreign_data_ref':
  p=t['pointee'];return 'CPtr<'+('const 'if t['pointee_qualifiers'] else '')+('opaque '+p['c_type'] if p['kind']=='opaque_c_struct'else 'void' if is_void(p)else show(p))+'>'
 if is_fn(t):return '('+', '.join(show(x) for x in t['parameters'])+')->'+show(t['returns'])
 return t['bind_value_type']
def declare_type(t,n):
 if not n:n=''
 if t['kind']=='foreign_function_ref':
  q=t['signature'];return declare_type(q['returns'],'(*'+n+')('+(', '.join(declare_type(x,'').strip() for x in q['parameters']) or 'void')+')')
 if t['kind']=='foreign_data_ref':
  p=t['pointee'];return (('const 'if t['pointee_qualifiers'] else '')+p['c_type']+' *'+n).strip()
 if is_fn(t):
  return declare_type(t['returns'],n+'('+(', '.join(declare_type(x,'p'+str(i)) for i,x in enumerate(t['parameters'])) or 'void')+')')
 return (t['c_type']+' '+n).strip()
class Parser:
 def __init__(self,abi,namespace):
  self.abi=abi;self.ns=namespace;self.alias={};self.tags={};self.extended=False
 def qualifiers(self,n):
  q=getattr(n,'quals',[])
  # pycparser repeats base qualifiers on Decl/Typename/Typedef. Accept only
  # exact const at the explicit direct data pointee, not pointer/object const.
  allow=False
  if q==['const'] and isinstance(n,(c_ast.Decl,c_ast.Typedef,c_ast.Typename)):
   d=n.type
   while isinstance(d,(c_ast.FuncDecl,c_ast.PtrDecl))and not (isinstance(d,c_ast.PtrDecl)and isinstance(d.type,c_ast.TypeDecl)):d=d.type
   allow=isinstance(d,c_ast.PtrDecl)and not d.quals and isinstance(d.type,c_ast.TypeDecl)and d.type.quals==['const']
  need((not q or allow)and not getattr(n,'align',[])and not getattr(n,'funcspec',[]),'E_UNSUPPORTED','only explicit const data pointee; other qualifiers/attributes/alignment not silently erased')
 def tag(self,n,declare=False):
  need(isinstance(n,c_ast.Struct)and isinstance(n.name,str)and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*',n.name) and n.decls is None,'E_UNSUPPORTED','only named incomplete opaque struct, not aggregate layout')
  if declare:
   self.extended=True
   self.tags.setdefault(n.name,{'kind':'opaque_c_struct','namespace':self.ns,'tag':n.name,'c_type':'struct '+n.name})
  need(n.name in self.tags,'E_UNSUPPORTED','explicit outer-scope incomplete struct tag required; prototype-scope tag not inferred')
  return self.tags[n.name]
 def base(self,n):
  if isinstance(n.type,c_ast.Struct):return self.tag(n.type)
  need(isinstance(n.type,c_ast.IdentifierType),'E_UNSUPPORTED','aggregate/enum/other declarator unsupported')
  ws=n.type.names
  if len(ws)==1 and ws[0] in self.alias:return self.alias[ws[0]]
  return scalar(ws,self.abi)
 def resolve(self,n):
  self.qualifiers(n)
  if isinstance(n,c_ast.TypeDecl):
   return self.base(n)
  if isinstance(n,c_ast.PtrDecl):
   if isinstance(n.type,c_ast.TypeDecl):
    q=n.type.quals;need(q in ([],['const'])and not getattr(n.type,'align',None),'E_UNSUPPORTED','only exact const data pointee qualification')
    child=self.base(n.type)
    # A typedef of a function is callable; preserve the exact old path.
    if is_fn(child):
     need(not q,'E_UNSUPPORTED','no qualified function pointee');return ptr(child)
    need(child['kind']in ('unit','scalar','opaque_c_struct'),'E_UNSUPPORTED','only one direct data-pointer level; no pointer-to-pointer or ambiguous alias qualification')
    self.extended=True
    return {'kind':'foreign_data_ref','pointee':child,'pointee_qualifiers':q,'pointer_bits':64}
   child=self.resolve(n.type);need(is_fn(child),'E_UNSUPPORTED','only one direct data or function pointer level')
   return ptr(child)
  if isinstance(n,c_ast.FuncDecl):
   need(n.args is not None,'E_UNSUPPORTED','unprototyped function (empty parentheses); use explicit void')
   out=[];params=n.args.params
   for p in params:
    need(isinstance(p,(c_ast.Decl,c_ast.Typename)),'E_UNSUPPORTED','variadic/K&R parameter unsupported')
    self.qualifiers(p);t=self.resolve(p.type)
    if is_void(t):
     need(len(params)==1 and getattr(p,'name',None) is None,'E_TYPE','void only denotes empty parameter list');break
    # C adjusts declared function parameter to pointer-to-function. No arrays.
    if is_fn(t):t=ptr(t)
    need(t['kind']!='opaque_c_struct','E_UNSUPPORTED','incomplete aggregate by value forbidden')
    out.append(t)
   ret=self.resolve(n.type);need(not is_fn(ret)and ret['kind']!='opaque_c_struct','E_TYPE','function or incomplete aggregate cannot return by value')
   return sig(out,ret)
  raise Reject('E_UNSUPPORTED','declarator not admitted: '+type(n).__name__)
 def parse(self,text):
  need(len(text.encode('utf-8'))<=512*1024,'E_RESOURCE','declarations exceed input bound')
  try:ast=CParser().parse(text)
  except Exception as e:raise Reject('E_SYNTAX','expected closed preprocessed C declaration text: '+str(e)) from e
  funcs={};objects={};decls=[]
  for n in ast.ext:
   self.qualifiers(n)
   if isinstance(n,c_ast.Decl)and n.name is None and isinstance(n.type,c_ast.Struct):
    need(not n.storage and n.init is None,'E_UNSUPPORTED','plain forward tag only')
    self.tag(n.type,True);continue
   if isinstance(n,c_ast.Typedef):
    need(n.name not in self.alias,'E_TYPE','duplicate typedef: '+n.name)
    # Explicit incomplete tag alias is an outer-scope nominal declaration.
    if isinstance(n.type,c_ast.TypeDecl)and isinstance(n.type.type,c_ast.Struct):self.tag(n.type.type,True)
    self.alias[n.name]=self.resolve(n.type);continue
   need(isinstance(n,c_ast.Decl) and n.name and n.init is None and set(n.storage)<= {'extern'},'E_UNSUPPORTED','external declaration only; no initialization, code bodies, static storage')
   need(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*',n.name),'E_TYPE','invalid external symbol')
   t=self.resolve(n.type);ident='c::'+self.ns+'::'+n.name
   if is_fn(t):
    names=[]
    if isinstance(n.type,c_ast.FuncDecl):
     for p in n.type.args.params:
      if isinstance(p,(c_ast.Decl,c_ast.Typename)):
       names.append(getattr(p,'name',None))
    ports=[{'PortID':ident+'/port/'+str(i),'position':i,'display_name':names[i] if i<len(names) and names[i] else 'arg'+str(i),'type':x,'TypeID':type_id(x)} for i,x in enumerate(t['parameters'])]
    obj={'DefID':ident,'symbol':n.name,'signature':t,'TypeID':type_id(t),'ports':ports,'returns':t['returns'],'return_TypeID':type_id(t['returns']),
         'bind_display':n.name+'('+', '.join(p['display_name']+': '+show(p['type']) for p in ports)+')->'+show(t['returns']),
         'bind_semantic_outline':shape(t),'runtime_admission':'not_admitted_declaration_only','c_canonical_declaration':'extern '+declare_type(t,n.name)+';'}
    if n.name in funcs:need(funcs[n.name]['signature']==t,'E_TYPE','conflicting C prototype: '+n.name)
    else:funcs[n.name]=obj;decls.append(obj['c_canonical_declaration'])
   elif t['kind']=='foreign_function_ref':
    need(n.name not in objects,'E_TYPE','duplicate function-pointer object')
    obj={'ObjectID':ident,'symbol':n.name,'type':t,'TypeID':type_id(t),'bind_display':n.name+': '+show(t),'runtime_admission':'not_admitted_declaration_only','c_canonical_declaration':'extern '+declare_type(t,n.name)+';'}
    objects[n.name]=obj;decls.append(obj['c_canonical_declaration'])
   else:raise Reject('E_UNSUPPORTED','only external function / function-pointer object declarations')
  need(funcs or objects,'E_INPUT','no function or function-pointer object declaration')
  need(not set(funcs)&set(objects),'E_TYPE','symbol collides with function-pointer object')
  d={'schema':'bind-c-foreign-type-descriptor-v1','abi':{'id':self.abi,'char_bits':8,'int_bits':32,'long_bits':64,'pointer_bits':64,'float_bits':32,'double_bits':64,'target_profile':'x86_64-sysv-lp64','calling_convention':'c'},'namespace':self.ns,'functions':funcs,'function_pointer_objects':objects,'typedefs':{k:{'type':v,'TypeID':type_id(v)} for k,v in sorted(self.alias.items())},'c_declarations':decls,
          'runtime_scope':'declaration_only_never_load_call_or_register_callback','foreign_reference_policy':'opaque external function pointer; no inferred identity, null/sentinel/callability or ownership guarantee; managed Bind closure is a different type','diagnostics':['Async callbacks and signal registration/invocation require separately implemented verified ABI/resource/effects support. Signal-specific SIG_DFL/SIG_IGN/SIG_ERR are special values, not inferred callable handlers.']}
  if self.extended:
   d['schema']='bind-c-foreign-type-descriptor-v2'
   d['opaque_tags']={k:{'type':v,'TypeID':type_id(v)}for k,v in sorted(self.tags.items())}
   d['c_declarations']=['struct '+k+';'for k in self.tags]+d['c_declarations']
   d['data_reference_policy']='declaration-only foreign data reference; pointer width is selected ABI metadata, not address validity, nullability, bounds, alias, mutability grant, ownership, escape, resource role or permission; const qualifies pointee only'
  return d
def main():
 a=argparse.ArgumentParser();a.add_argument('--source',type=pathlib.Path,required=True);a.add_argument('--namespace',required=True);a.add_argument('--abi',choices=('lp64-signed-char','lp64-unsigned-char'),required=True);a.add_argument('--output',type=pathlib.Path,required=True);p=a.parse_args()
 need(re.fullmatch(r'[A-Za-z0-9_.-]+',p.namespace) and len(p.namespace)<=128,'E_INPUT','explicit stable ASCII external namespace')
 need(p.source.is_file() and not p.source.is_symlink() and p.source.stat().st_size<=512*1024,'E_INPUT','bounded regular source declaration file required')
 need(not os.path.lexists(p.output) and p.output.parent.is_dir(),'E_OUTPUT','new output file required')
 raw=p.source.read_bytes();d=Parser(p.abi,p.namespace).parse(raw.decode('utf-8'))
 d['source_sha256']=sha(raw);d['parser_version']=pycparser.__version__;need(sha(p.source.read_bytes())==d['source_sha256'],'E_PIN','input changed during parse')
 with p.output.open('xb') as w:w.write(canon(d)+b'\n')
 print(json.dumps({'ok':True,'functions':len(d['functions']),'function_pointer_objects':len(d['function_pointer_objects']),'source_sha256':d['source_sha256'],'descriptor_sha256':sha(p.output.read_bytes()),'runtime_scope':d['runtime_scope']}))
if __name__=='__main__':
 try:main()
 except Reject as e:print(json.dumps({'ok':False,'code':e.code,'error':str(e)}));sys.exit(1)
 except (UnicodeError,ValueError,RecursionError,KeyError,AttributeError,TypeError) as e:print(json.dumps({'ok':False,'code':'E_SCHEMA','error':str(e)}));sys.exit(1)
