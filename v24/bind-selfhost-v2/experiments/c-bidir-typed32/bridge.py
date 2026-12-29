"""Actual C11 fixed32 AST ↔ shared checked Bind source schema 2.
C dialect/ABI restrictions and projection metadata only; no new evaluator,
no i64 emulation of u32/i32. Reuse the frozen scalar AST/ID utilities exactly.
"""
from __future__ import annotations
import argparse,copy,fcntl,hashlib,importlib.util,json,os,pathlib,re,subprocess,sys,tempfile
from pycparser import c_ast,c_parser
H=pathlib.Path(__file__).resolve().parent; ROOT=H.parents[2]
BASE=H.parent/'c-bidir'/'bridge.py'
BASE_SHA='9e95d8192e807fac3a721426c2249bdc735a06b1fb1073e3c6ac690ca12d19bd'
if hashlib.sha256(BASE.read_bytes()).hexdigest()!=BASE_SHA:raise ImportError('frozen C identity/AST utilities differ')
_spec=importlib.util.spec_from_file_location('_bind_c32_base',BASE)
base=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(base)
BridgeError=base.BridgeError;req=base.req;exact=base.exact;canon=base.canon;digest=base.digest
sha=base.sha;load=base.load;write=base.write;ref=base.ref;const=base.const;prim=base.prim;call=base.call
BIN=ROOT/'bind-unified-generics-next/build-combined/bind-core'
PROFILE='c11-fixed32-int-unsigned-twos-complement-v1'
MAP_SCHEMA='bind-c-fixed32-projection-v1'
ABI={'char_bits':8,'int_bits':32,'int32_t':'int','uint32_t':'unsigned int',
     'signed_repr':'twos_complement','signed_right_shift':'arithmetic',
     'unsigned_to_signed_conversion':'low32_twos_complement',
     'original_c_equivalence':'defined_behavior_domain_only'}
TYPES={'i32':{'kind':'int','bits':32,'signed':True},
       'u32':{'kind':'int','bits':32,'signed':False},'bool':{'kind':'bool'}}
C_TYPES={'i32':'int32_t','u32':'uint32_t','bool':'bool'}
INT={'i32','u32'}; MASK=(1<<32)-1; LO=-(1<<31); HI=(1<<31)-1
ARITH=base.ARITH; CMP=base.CMP; LOGIC=base.LOGIC
BITS={'and':'&','or':'|','xor':'^'}
R_ARITH={v:k for k,v in ARITH.items()};R_CMP={v:k for k,v in CMP.items()}
R_BITS={v:k for k,v in BITS.items()};R_LOGIC={v:k for k,v in LOGIC.items()}
HELPER={}
# Helpers are lexical ABI adapters to existing typed operations; checked
# policy/operand type come from the canonical graph, never duplicate source.
for t in sorted(INT):
 n=t[0]
 for op in ARITH:
  for policy in ('checked','wrap'):HELPER[f'bind32_{n}_{op}_{policy}']=('int_binary',op,policy,t,t)
 for op in ('shl','lshr','ashr'):
  if op!='ashr' or t=='i32':HELPER[f'bind32_{n}_{op}']=('shift',op,'checked',t,'u32')
 for src in sorted(INT):
  for mode in ('checked','wrap'):HELPER[f'bind32_{n}_from_{src[0]}_{mode}']=('cast_int',t,mode,src,None)
RESERVED=set(base.C_KEYWORDS)|set(HELPER)|set('int32_t uint32_t INT32_MIN INT32_MAX UINT32_MAX bind32_trap bind32_from_bits'.split())
# The C standard header macros are real preprocessor names; a synthetic
# typedef parser must not mistake their declaration/expansion for a local ID.
def reserved_c_name(name):
 return (name in RESERVED or name.startswith(('bind32_','_'))or
         bool(re.fullmatch(r'(?:U?INT(?:_?MAX|PTR|_?(?:LEAST|FAST))?[0-9]*_(?:MIN|MAX|C)|PTRDIFF_(?:MIN|MAX)|SIG_ATOMIC_(?:MIN|MAX)|SIZE_MAX|WCHAR_(?:MIN|MAX)|WINT_(?:MIN|MAX))',name)))

def loc(n):
 c=getattr(n,'coord',None)
 return f'c:{max(1,c.line-1)}:{c.column}'if c else '$' # one synthetic typedef line

def type_name(t,p='$'):
 for k,v in TYPES.items():
  if t==v:return k
 raise BridgeError('E_UNSUPPORTED','only exact canonical i32/u32/bool descriptors',p)
def literal(t,v):
 req(t in INT,'E_TYPE','integer literal descriptor required')
 return {'op':'const_int','type':TYPES[t],'bits_hex':f'{v&MASK:08x}'}
def typed(op,operator,args,**extra):return {'op':op,'operator':operator,'args':args,**extra}
def cast(v,t,mode='wrap'):return {'op':'cast_int','to':TYPES[t],'mode':mode,'value':v}
def actual_check(graph):
 # Use the caller's already pinned shared core via the existing BIN hook.
 # The older scalar utility provides transport to the actual check CLI.
 base.BIN=BIN
 return base.validate_graph(graph)

def signatures(graph):
 req(exact(graph,['schema','entry','defs']) and type(graph['schema']) is int and graph['schema']==2,
     'E_UNSUPPORTED','fixed32 profile only schema2 pure scalar graph; other source/constraints not dropped')
 req(isinstance(graph['defs'],dict) and graph['entry'] in graph['defs'],'E_REF','entry/definitions invalid')
 s={}
 for k,d in graph['defs'].items():
  p='$/defs/'+k
  req(exact(d,['params','returns','body']) and isinstance(d['params'],dict),'E_UNSUPPORTED','pure ordinary typed32 functions only',p)
  s[k]=({v:type_name(t,p) for v,t in d['params'].items()},type_name(d['returns'],p))
 return s

def one_abrupt(rows,path,sequence=False):
 req(sequence or sum(x[2] for x in rows)<=1,'E_ORDER',
     'C does not fix order of multiple potentially trapping/diverging operands; use ordered local assignments',path)

def infer(x,env,sigs,p='$'):
 """Projection checks and typed rendering selections, not a substitute for actual admission."""
 op=x['op']
 if op=='const_int':
  return type_name(x['type'],p),False
 if op=='const':req(type(x['value']) is bool,'E_TYPE','only boolean raw constant',p);return 'bool',False
 if op=='ref':req(x['id'] in env,'E_REF','local not found',p);return env[x['id']],False
 if op=='call':
  k=x['target'];req(k in sigs,'E_REF','unknown target',p);ps,t=sigs[k]
  seen=set();rows=[]
  for e in x['args']:
   id=e['port'];req(id in ps and id not in seen,'E_PORT','missing/duplicate/unknown port',p);seen.add(id)
   q,tr=infer(e['value'],env,sigs,p+'/args');req(q==ps[id],'E_TYPE','port target mismatch',p);rows.append((e['value'],q,tr))
  req(seen==set(ps),'E_PORT','missing port',p);one_abrupt(rows,p);return t,True
 if op=='cast_int':
  t,e=infer(x['value'],env,sigs,p+'/value');u=type_name(x['to'],p)
  req(t in INT and u in INT and x['mode'] in ('checked','wrap'),'E_TYPE','integer cast only',p)
  return u,e or (t!=u and x['mode']=='checked')
 if op in ('prim','int_binary','int_compare','bit_binary','bit_unary','shift'):
  rows=[(a,*infer(a,env,sigs,p+'/args')) for a in x['args']]
  ts=[a[1]for a in rows];tr=any(a[2]for a in rows)
  operator=x.get('operator')
  if op=='prim':
   n=x['name'];req(n in LOGIC or n=='not','E_UNSUPPORTED','boolean primitive only',p)
   req(ts==(['bool'] if n=='not' else ['bool','bool']),'E_TYPE','bool operand mismatch',p);return 'bool',tr
  one_abrupt(rows,p);req(ts and ts[0] in INT,'E_TYPE','typed integer expected',p);t=ts[0]
  if op=='shift':
   req(ts==[t,'u32'] and operator in ('shl','lshr','ashr') and (operator!='ashr' or t=='i32') and x['count_policy']=='checked',
       'E_TYPE','explicit checked count and integer shift expected',p)
   return t,True
  if op=='bit_unary':req(ts==[t] and operator=='not','E_TYPE','integer complement only',p);return t,tr
  req(ts==[t,t],'E_TYPE','same exact integer operands',p)
  if op=='bit_binary':req(operator in BITS,'E_UNSUPPORTED','unknown bit op',p);return t,tr
  if op=='int_compare':req(operator in CMP,'E_UNSUPPORTED','unknown comparison',p);return 'bool',tr
  req(operator in ARITH and x['overflow'] in ('checked','wrap'),'E_TYPE','explicit integer overflow policy required',p)
  return t,tr or x['overflow']=='checked' or operator in ('div','mod')
 raise BridgeError('E_UNSUPPORTED','expression outside C fixed32 pure subset: '+str(op),p)

def collect(graph):
 sig=signatures(graph);locals_={}
 for fn,d in graph['defs'].items():
  env=dict(sig[fn][0]);lp='$/defs/'+fn+'/body'
  def block(body,p):
   req(isinstance(body,list),'E_SCHEMA','body list required',p)
   for i,s in enumerate(body):
    q=p+'/'+str(i);op=s.get('op')
    if op=='bind' and s['value'] is not None:
     t,_=infer(s['value'],env,sig,q+'/value');k=s['target'];req(k not in env or env[k]==t,'E_TYPE','changing local type not projected',q);env[k]=t
    elif op=='end':
     req(s.get('reason','value')=='value' and s.get('target','current')=='current','E_UNSUPPORTED','nonlocal/non-value exit',q)
     t,_=infer(s['value'],env,sig,q+'/value');req(t==sig[fn][1],'E_TYPE','return mismatch',q)
    elif op=='activate':
     req(s['mode'] in ('once','keep') and (s['mode']=='once' or not s.get('else')),'E_UNSUPPORTED','nonempty loop else not yet projected',q)
     req(infer(s['cond'],env,sig,q+'/cond')[0]=='bool','E_TYPE','boolean condition required',q)
     block(s['body'],q+'/body');block(s.get('else',[]),q+'/else')
    else:raise BridgeError('E_UNSUPPORTED','not a pure scalar statement: '+str(op),q)
  block(d['body'],lp);locals_[fn]=env
 return sig,locals_

def ordered_params(graph,fn,notes):
 order=(notes or {}).get('parameter_order',{}).get(fn,sorted(graph['defs'][fn]['params']))
 req(isinstance(order,list) and len(order)==len(set(order)) and set(order)==set(graph['defs'][fn]['params']),
     'E_MAP','parameter order note must be exact port ID permutation',fn)
 return order

def export_c(graph,notes=None):
 actual_check(graph);sigs,locals_=collect(graph)
 m={'schema':MAP_SCHEMA,'profile':PROFILE,'abi':ABI,'source_sha256':digest(graph),'entry':graph['entry'],
    'functions':{},'annotations':[],'notes':notes or {}}
 names={k:'bind_fn_'+v for k,v in base.allocate_names(sigs,'f',RESERVED).items()}
 for fn,d in graph['defs'].items():
  lm={k:'bind_v_'+v for k,v in base.allocate_names(locals_[fn],'v',set(names.values())|RESERVED).items()}
  m['functions'][names[fn]]={'id':fn,'ports':[{'id':k,'name':lm[k],'type':d['params'][k]}for k in ordered_params(graph,fn,notes)],
                           'locals':{v:{'id':k,'type':TYPES[locals_[fn][k]]}for k,v in lm.items()},'returns':d['returns']}
 base.metadata(graph,m)
 def expr(x,fn):
  op=x['op'];env=locals_[fn];lm={v['id']:k for k,v in m['functions'][names[fn]]['locals'].items()}
  if op=='const_int':
   t=type_name(x['type']);v=int(x['bits_hex'],16)
   if t=='u32':return f'0x{v:08x}u'
   if v>HI:v-=1<<32
   return 'INT32_MIN' if v==LO else str(v) if v>=0 else '('+str(v)+')'
  if op=='const':return 'true' if x['value'] else 'false'
  if op=='ref':return lm[x['id']]
  if op=='call':
   z={e['port']:e['value']for e in x['args']};k=x['target']
   return names[k]+'('+', '.join(expr(z[p['id']],fn)for p in m['functions'][names[k]]['ports'])+')'
  if op=='cast_int':
   t=type_name(x['to']);s=infer(x['value'],env,sigs)[0]
   return f"bind32_{t[0]}_from_{s[0]}_{x['mode']}("+expr(x['value'],fn)+')'
  a=[expr(v,fn)for v in x['args']]
  if op=='prim':
   n=x['name'];return '(!'+a[0]+')' if n=='not' else '('+a[0]+' '+LOGIC[n]+' '+a[1]+')'
  operator=x['operator'];t=infer(x['args'][0],env,sigs)[0]
  if op=='int_compare':return '('+a[0]+' '+CMP[operator]+' '+a[1]+')'
  if op=='bit_binary':return '('+a[0]+' '+BITS[operator]+' '+a[1]+')'
  if op=='bit_unary':return '(~'+a[0]+')'
  if op=='shift':return f'bind32_{t[0]}_{operator}('+', '.join(a)+')'
  if t=='u32' and x['overflow']=='wrap' and operator in ('add','sub','mul'):
   return '('+a[0]+' '+ARITH[operator]+' '+a[1]+')'
  return f"bind32_{t[0]}_{operator}_{x['overflow']}("+', '.join(a)+')'
 def proto(fn):
  z=m['functions'][names[fn]]
  return C_TYPES[type_name(z['returns'])]+' '+names[fn]+'('+(', '.join(C_TYPES[type_name(p['type'])]+' '+p['name']for p in z['ports'])or'void')+')'
 def block(body,fn,indent):
  out=[];lm={v['id']:k for k,v in m['functions'][names[fn]]['locals'].items()};p='    '*indent
  for s in body:
   op=s['op']
   if op=='bind':out.append(p+lm[s['target']]+' = '+expr(s['value'],fn)+';')
   elif op=='end':out.append(p+'return '+expr(s['value'],fn)+';')
   else:
    out.append(p+('if' if s['mode']=='once' else 'while')+' ('+expr(s['cond'],fn)+') {')
    out+=block(s['body'],fn,indent+1);out.append(p+'}')
    if s['mode']=='once' and 'else'in s:out[-1]+=' else {';out+=block(s['else'],fn,indent+1);out.append(p+'}')
  return out
 result=['#include <stdint.h>','#include <stdbool.h>','#include "bind_checked32.h"','',
         '/* Fixed32 C11 projection; stable object/port identities and original comments are in its map. */']+[proto(k)+';'for k in sorted(sigs)]+['']
 for fn in sorted(sigs):
  result.append(proto(fn)+' {');f=m['functions'][names[fn]];ids={p['name']for p in f['ports']}
  for k,v in sorted(f['locals'].items()):
   if k not in ids:result.append('    '+C_TYPES[type_name(v['type'])]+' '+k+';')
  result+=block(graph['defs'][fn]['body'],fn,1)+['}','']
 return '\n'.join(result),m

def preprocess(text):
 # Existing C AST parser; reject C translation-phase features before lexing
 # rather than accidentally changing a source literal/comment/directive.
 req(len(text.encode())<=4*1024*1024,'E_RESOURCE','C input exceeds 4MiB')
 req(not any(ord(c)<32 and c not in '\t\r\n' for c in text),'E_UNSUPPORTED','unsupported C control character')
 req(not re.search(r'\\(?:\r?\n|u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8})|\?\?[=/\'()!<>-]',text),'E_UNSUPPORTED','line splicing, trigraphs and universal identifiers not supported')
 comments=[]
 def sub(m):
  raw=m.group()
  if not raw.startswith(('//','/*')):return raw
  comments.append({'line':text.count('\n',0,m.start())+1,'column':m.start()-text.rfind('\n',0,m.start()),'text':raw})
  return ''.join('\n' if z=='\n' else ' ' for z in raw)
 body=base.comment_pattern.sub(sub,text);lines=[];headers=set()
 for i,line in enumerate(body.splitlines()):
  if line.lstrip().startswith(('#','%:')):
   m=re.fullmatch(r'\s*#\s*include\s*(<stdint\.h>|<stdbool\.h>|"bind_checked32\.h")\s*',line)
   req(m is not None,'E_UNSUPPORTED','preprocessor/header outside fixed32 profile',str(i+1));headers.add(m[1]);lines.append('')
  else:lines.append(line)
 # Ensure the synthetic typedefs used for parsing are actually available in
 # the legal C source under the specified real headers.
 req('"bind_checked32.h"'in headers or {'<stdint.h>','<stdbool.h>'}<=headers,
     'E_UNSUPPORTED','include <stdint.h> and <stdbool.h> (or the exact checked adapter)')
 return 'typedef int int32_t; typedef unsigned int uint32_t; typedef _Bool bool;\n'+'\n'.join(lines),comments,'"bind_checked32.h"'in headers

def ast_type(t):
 req(isinstance(t,c_ast.TypeDecl) and isinstance(t.type,c_ast.IdentifierType) and not t.quals,'E_UNSUPPORTED','only unqualified scalar int32_t/uint32_t/bool',loc(t))
 n=' '.join(t.type.names)
 found={'int32_t':'i32','int':'i32','signed':'i32','signed int':'i32','int signed':'i32',
        'uint32_t':'u32','unsigned':'u32','unsigned int':'u32','int unsigned':'u32','bool':'bool','_Bool':'bool'}.get(n)
 req(found is not None,'E_UNSUPPORTED','type not in fixed32 C ABI: '+n,loc(t));return found

def signature(decl):
 req(isinstance(decl.type,c_ast.FuncDecl) and not decl.quals and not decl.storage and not decl.funcspec and not decl.align,
     'E_UNSUPPORTED','ordinary defined functions only',loc(decl))
 t=decl.type;params=[];ret=ast_type(t.type)
 req(t.args is not None,'E_UNSUPPORTED','explicit prototype, use (void) for no parameters',loc(decl))
 for p in t.args.params:
  if isinstance(p,c_ast.Typename) and isinstance(p.type,c_ast.TypeDecl) and isinstance(p.type.type,c_ast.IdentifierType) and p.type.type.names==['void'] and len(t.args.params)==1:continue
  req(isinstance(p,c_ast.Decl) and p.name and not p.init and not p.storage and not p.quals and not p.align and p.bitsize is None,
      'E_UNSUPPORTED','named scalar parameter required',loc(p));params.append((p.name,ast_type(p.type)))
 req(len({k for k,_ in params})==len(params),'E_PORT','duplicate parameter',loc(decl));return params,ret

def number(n):
 # Standard C candidate types in exact 32-bit int profile: decimal without
 # suffix must fit signed int; nondecimal can choose unsigned int. Do not
 # infer long/long long from contextual target or truncate out-of-domain.
 m=re.fullmatch(r'(0[xX][0-9a-fA-F]+|0[0-7]*|[1-9][0-9]*)([uU]?)',n.value)
 req(m is not None,'E_UNSUPPORTED','only decimal/octal/hex int/unsigned literals (no long, floats, chars)',loc(n))
 a=m[1];radix=16 if a.lower().startswith('0x') else 8 if a.startswith('0') else 10;v=int(a,radix)
 t='u32' if m[2] or (radix!=10 and v>HI) else 'i32'
 req(v<=(MASK if t=='u32'else HI),'E_UNSUPPORTED','C literal would require a wider type; use exact ABI constants',loc(n))
 return t,v

def import_c(text,mapping=None,entry=None):
 source,comments,helpers=preprocess(text);domain=[]
 def condition(p,op,rule):domain.append({'source':p,'operation':op,'required_original_c_domain':rule,'status':'not_proved'})
 try:tree=c_parser.CParser().parse(source)
 except Exception as e:raise BridgeError('E_SYNTAX',str(e))from e
 defs={};protos={};visible={}
 for n in tree.ext[3:]:
  req(isinstance(n,(c_ast.FuncDef,c_ast.Decl)),'E_UNSUPPORTED','functions only; no custom typedef, global, aggregate or pointer declarations',loc(n))
  d=n.decl if isinstance(n,c_ast.FuncDef)else n;k=d.name
  req(k and not reserved_c_name(k) and k!='main','E_REF','reserved/unsupported process main or adapter symbol',loc(d));z=signature(d)
  req(k not in protos or protos[k]==z,'E_TYPE','inconsistent prototype',loc(d));protos[k]=z
  if isinstance(n,c_ast.FuncDef):
   req(k not in defs,'E_REF','duplicate function definition',loc(d));defs[k]=n;visible[k]=set(protos)
 req(defs and set(defs)==set(protos),'E_REF','unresolved external declarations/functions')
 def name_ok(k,p):req(not reserved_c_name(k) and k not in defs,'E_REF','reserved or shadowing local '+k,p)
 if mapping is not None:
  req(exact(mapping,['schema','profile','abi','source_sha256','entry','functions','annotations','notes']) and mapping['schema']==MAP_SCHEMA and mapping['profile']==PROFILE and mapping['abi']==ABI and set(mapping['functions'])==set(defs),
      'E_MAP','projection profile/identity/function set differs')
  fm=copy.deepcopy(mapping['functions'])
 else:
  fm={k:{'id':k,'ports':[{'id':p,'name':p,'type':TYPES[t]}for p,t in ps],
         'returns':TYPES[rt],'locals':{p:{'id':p,'type':TYPES[t]}for p,t in ps}}for k,(ps,rt)in protos.items()}
 req(len({e['id']for e in fm.values()})==len(fm),'E_MAP','duplicate stable DefID')
 sigs={}
 for k,(ps,rt)in protos.items():
  e=fm[k];req(exact(e,['id','ports','returns','locals'])and e['returns']==TYPES[rt] and [(p['name'],type_name(p['type']))for p in e['ports']]==ps,
      'E_MAP','changed declaration/port order requires a new explicit identity map',k)
  req(len({p['id']for p in e['ports']})==len(ps),'E_MAP','duplicate stable port ID',k)
  for p in e['ports']:
   name_ok(p['name'],k);req(e['locals'].get(p['name'])=={'id':p['id'],'type':p['type']},'E_MAP','local/port map disagrees',k)
  sigs[e['id']]=({p['id']:type_name(p['type'])for p in e['ports']},rt)
 g={'schema':2,'entry':entry or (mapping and mapping['entry'])or(next(iter(fm.values()))['id']if len(fm)==1 else None),'defs':{}}
 req(g['entry']in sigs,'E_REF','specify valid stable entry')
 for k,fn in defs.items():
  f=fm[k];oldloc=f['locals'];declared={p['name']:type_name(p['type'])for p in f['ports']};env={p['id']:type_name(p['type'])for p in f['ports']}
  locals_={p['name']:p['id']for p in f['ports']}
  def row(v,t,tr=False):return v,t,tr
  def fit(a,t,p):
   v,s,tr=a
   if s==t:return a
   if t=='bool' and s in INT:return row(typed('int_compare','ne',[v,literal(s,0)]),'bool',tr)
   if s in INT and t in INT:
    if s=='u32'and t=='i32':condition(p,'unsigned_to_signed','fixed ABI uses low32 two’s-complement narrowing')
    return row(cast(v,t),t,tr)
   raise BridgeError('E_UNSUPPORTED','C bool-to-int promotion/conversion is outside this projection',p)
  def numeric(a,p):
   req(a[1]in INT,'E_UNSUPPORTED','C bool promotion in arithmetic not projected',p);return a
  def common(a,b,p):
   numeric(a,p);numeric(b,p);t='u32'if 'u32'in (a[1],b[1])else'i32'
   return fit(a,t,p),fit(b,t,p),t
  def expr(n):
   p=loc(n)
   if isinstance(n,c_ast.ID):
    if n.name in ('true','false'):return row(const(n.name=='true'),'bool')
    if n.name in ('INT32_MIN','INT32_MAX','UINT32_MAX'):
     t,v={'INT32_MIN':('i32',LO),'INT32_MAX':('i32',HI),'UINT32_MAX':('u32',MASK)}[n.name];return row(literal(t,v),t)
    req(n.name in declared,'E_REF','unknown local '+n.name,p);return row(ref(locals_[n.name]),declared[n.name])
   if isinstance(n,c_ast.Constant):
    t,v=number(n);return row(literal(t,v),t)
   if isinstance(n,c_ast.Cast):
    t=ast_type(n.to_type.type);a=expr(n.expr)
    if t=='bool':return fit(a,t,p)
    numeric(a,p)
    if a[1]=='u32'and t=='i32':condition(p,'unsigned_to_signed','fixed ABI uses low32 two’s-complement narrowing')
    return row(cast(a[0],t),t,a[2]) # explicit cast preserved, incl. same type
   if isinstance(n,c_ast.UnaryOp):
    op=n.op
    if op=='-'and isinstance(n.expr,c_ast.Constant):
     t,v=number(n.expr)
     if t=='i32':return row(literal(t,-v),t)
    a=expr(n.expr)
    if op=='!':a=fit(a,'bool',p);return row(prim('not',[a[0]]),'bool',a[2])
    numeric(a,p);v,t,tr=a
    if op=='~':return row(typed('bit_unary','not',[v]),t,tr)
    if op=='+':return a
    if op=='-':
     if t=='i32':condition(p,'neg','signed mathematical result representable in int32_t')
     return row(typed('int_binary','sub',[literal(t,0),v],overflow='checked'if t=='i32'else'wrap'),t,tr or t=='i32')
    raise BridgeError('E_UNSUPPORTED','unsupported unary or side-effect operator '+op,p)
   if isinstance(n,c_ast.BinaryOp):
    op=n.op;a=expr(n.left);b=expr(n.right);one_abrupt([a,b],p,op in R_LOGIC)
    if op in R_LOGIC:
     a=fit(a,'bool',p);b=fit(b,'bool',p);return row(prim(R_LOGIC[op],[a[0],b[0]]),'bool',a[2]or b[2])
    if op in ('<<','>>'):
     numeric(a,p);numeric(b,p);b=fit(b,'u32',p);t=a[1]
     # C signed left shift has a narrower defined-behavior domain; in that
     # domain its bitpattern is exactly Bind shl. Negative/large counts trap.
     z='shl'if op=='<<'else'ashr'if t=='i32'else'lshr'
     condition(p,z,'shift count 0..31'+('; signed left operand nonnegative and mathematical result representable in int32_t'if t=='i32'and op=='<<'else '; negative signed right shift follows fixed ABI arithmetic shift'if t=='i32'and op=='>>'else''))
     return row(typed('shift',z,[a[0],b[0]],count_policy='checked'),t,True)
    a,b,t=common(a,b,p);values=[a[0],b[0]];tr=a[2]or b[2]
    if op in R_ARITH:
     policy='checked'if t=='i32'else'wrap'
     if op in ('/','%'):condition(p,R_ARITH[op],'nonzero divisor'+('; not INT32_MIN / -1 or INT32_MIN % -1'if t=='i32'else''))
     elif t=='i32':condition(p,R_ARITH[op],'signed mathematical result representable in int32_t')
     return row(typed('int_binary',R_ARITH[op],values,overflow=policy),t,tr or policy=='checked'or op in ('/','%'))
    if op in R_CMP:return row(typed('int_compare',R_CMP[op],values),'bool',tr)
    if op in R_BITS:return row(typed('bit_binary',R_BITS[op],values),t,tr)
    raise BridgeError('E_UNSUPPORTED','unsupported C operator '+op,p)
   if isinstance(n,c_ast.FuncCall):
    req(isinstance(n.name,c_ast.ID)and n.name.name not in declared,'E_REF','indirect or shadowed function',p)
    name=n.name.name;aa=[] if n.args is None else [expr(v)for v in n.args.exprs];one_abrupt(aa,p)
    if name in HELPER:
     req(helpers,'E_REF','checked adapter call requires exact helper include',p)
     op,oper,policy,t,s=HELPER[name];req(len(aa)==(1 if s is None else 2) and aa[0][1]==t and (s is None or aa[1][1]==s),
         'E_TYPE','explicit exact helper operand types required',p)
     if op=='cast_int':return row(cast(aa[0][0],oper,policy),oper,aa[0][2]or(oper!=t and policy=='checked'))
     if op=='shift':return row(typed(op,oper,[x[0]for x in aa],count_policy=policy),t,True)
     return row(typed(op,oper,[x[0]for x in aa],overflow=policy),t,any(x[2]for x in aa)or policy=='checked'or oper in ('div','mod'))
    req(name in fm and name in visible[k],'E_REF','function must be declared before this call: '+name,p);target=fm[name];ps=target['ports']
    req(len(aa)==len(ps),'E_PORT','call argument count',p)
    return row(call(target['id'],[(z['id'],fit(a,type_name(z['type']),p)[0])for z,a in zip(ps,aa)]),type_name(target['returns']),True)
   raise BridgeError('E_UNSUPPORTED','unsupported C expression '+type(n).__name__,p)
  def block(n,top=False):
   req(isinstance(n,c_ast.Compound),'E_UNSUPPORTED','use braces around control regions',loc(n));out=[]
   for st in n.block_items or []:
    p=loc(st)
    if isinstance(st,c_ast.Decl):
     name=st.name
     req(top and name and name not in declared and not st.storage and not st.quals and not st.align and st.bitsize is None,
         'E_UNSUPPORTED','unique scalar locals declared in outer function block',p);name_ok(name,p)
     t=ast_type(st.type);v=oldloc.get(name,{'id':name,'type':TYPES[t]})
     req(v['type']==TYPES[t]and v['id']not in env,'E_MAP','changed or duplicate local identity/type',p)
     declared[name]=t;locals_[name]=v['id'];env[v['id']]=t
     if st.init is not None:out.append({'op':'bind','target':v['id'],'value':fit(expr(st.init),t,p)[0]})
    elif isinstance(st,c_ast.Assignment):
     req(st.op=='=' and isinstance(st.lvalue,c_ast.ID)and st.lvalue.name in declared,'E_UNSUPPORTED','simple local assignment only; no pointer/in-place side effects',p)
     name=st.lvalue.name;out.append({'op':'bind','target':locals_[name],'value':fit(expr(st.rvalue),declared[name],p)[0]})
    elif isinstance(st,c_ast.Return):
     req(st.expr is not None,'E_TYPE','explicit return value',p);out.append({'op':'end','value':fit(expr(st.expr),type_name(f['returns']),p)[0]})
    elif isinstance(st,(c_ast.If,c_ast.While)):
     isif=isinstance(st,c_ast.If);s={'op':'activate','mode':'once'if isif else'keep','cond':fit(expr(st.cond),'bool',p)[0],
                                   'body':block(st.iftrue if isif else st.stmt)}
     if isif and st.iffalse is not None:s['else']=block(st.iffalse)
     out.append(s)
    else:raise BridgeError('E_UNSUPPORTED','unsupported C statement '+type(st).__name__,p)
   return out
  g['defs'][f['id']]={'params':{p['id']:p['type']for p in f['ports']},'returns':f['returns'],'body':block(fn.body,True)}
 if mapping:
  # The old bridge's annotation format stores only stable edge order and
  # optional explicit defaults, never executable expressions.
  for a in mapping['annotations']:
   try:
    v=g
    for key in a['path']:v=v[key]
   except (IndexError,KeyError,TypeError):continue
   if not isinstance(v,dict)or v.get('op')!=a['op']:continue
   if a['op']=='call' and v['target']==a.get('target'):
    edges={e['port']:e for e in v['args']};order=a['port_order']
    if len(order)==len(edges)and set(order)==set(edges):v['args']=[edges[z]for z in order]
   elif a['op']=='end':v.update({key:a[key]for key in ('reason','target')if key in a})
   elif a['op']=='activate'and a.get('empty_while_else')and v['mode']=='keep':v['else']=[]
 collect(g);actual_check(g)
 return g,{'schema':'bind-c-fixed32-notes-v1','profile':PROFILE,'abi':ABI,
           'original_text_sha256':hashlib.sha256(text.encode()).hexdigest(),'comments':comments,
           'c_defined_domain_obligations':domain,
           'parameter_order':{f['id']:[p['id']for p in f['ports']]for f in fm.values()},
           'stable_notes':(mapping or {}).get('notes',{})}

def main():
 cli=argparse.ArgumentParser(description='C11 fixed32 bidirectional projection; not a second source authority')
 s=cli.add_subparsers(dest='cmd',required=True)
 p=s.add_parser('from-c');p.add_argument('source',type=pathlib.Path);p.add_argument('--entry');p.add_argument('--map',type=pathlib.Path);p.add_argument('--out',required=True,type=pathlib.Path);p.add_argument('--notes-out',type=pathlib.Path)
 p=s.add_parser('to-c');p.add_argument('graph',type=pathlib.Path);p.add_argument('--out',required=True,type=pathlib.Path);p.add_argument('--map',required=True,type=pathlib.Path);p.add_argument('--notes',type=pathlib.Path);p.add_argument('--runtime-out',type=pathlib.Path)
 p=s.add_parser('apply');p.add_argument('graph',type=pathlib.Path);p.add_argument('source',type=pathlib.Path);p.add_argument('--map',required=True,type=pathlib.Path);p.add_argument('--expect',required=True);p.add_argument('--expect-map',required=True)
 a=cli.parse_args()
 try:
  if a.cmd=='to-c':
   g=load(a.graph);c,m=export_c(g,load(a.notes)if a.notes else None)
   files=[(a.out,c.encode()),(a.map,canon(m)+b'\n')]
   if a.runtime_out:files.append((a.runtime_out,(H/'bind_checked32.h').read_bytes()))
   req(len({p.resolve()for p,_ in files})==len(files)and all(not os.path.lexists(p)for p,_ in files),'E_OUTPUT','outputs must be distinct new files')
   for p,data in files:
    with p.open('xb')as f:f.write(data)
   print(json.dumps({'ok':True,'source_sha256':digest(g),'projection_sha256':digest(m),'profile':PROFILE,'functions':len(g['defs'])}));return
  m=load(a.map)if a.map else None;g,notes=import_c(a.source.read_text(),m,getattr(a,'entry',None))
  if a.cmd=='from-c':
   files=[(a.out,canon(g)+b'\n')]
   if a.notes_out:files.append((a.notes_out,canon(notes)+b'\n'))
   req(len({p.resolve()for p,_ in files})==len(files)and all(not os.path.lexists(p)for p,_ in files),'E_OUTPUT','outputs must be distinct new files')
   for p,data in files:
    with p.open('xb')as f:f.write(data)
  else:
   path=a.graph;lock=path.with_name(path.name+'.lock')
   with lock.open('a')as f:
    fcntl.flock(f,fcntl.LOCK_EX);old=load(path)
    req(digest(old)==a.expect and m['source_sha256']==a.expect,'E_STALE','projection parent revision differs')
    req(digest(m)==a.expect_map,'E_MAP','projection map SHA differs')
    _,derived=export_c(old,m['notes'])
    req(m==derived,'E_MAP','projection differs from exact authoritative parent')
    with tempfile.NamedTemporaryFile(dir=path.parent,prefix='.c32-',delete=False)as t:
     t.write(canon(g)+b'\n');t.flush();os.fsync(t.fileno());tmp=pathlib.Path(t.name)
    try:os.replace(tmp,path)
    finally:tmp.unlink(missing_ok=True)
  print(json.dumps({'ok':True,'source_sha256':digest(g),'profile':PROFILE,'functions':len(g['defs']),'checked_core_sha256':sha(BIN)}))
 except BridgeError as e:print(json.dumps(e.data(),ensure_ascii=False));sys.exit(1)
 except RecursionError:print(json.dumps({'ok':False,'code':'E_RESOURCE','error':'projection nesting limit'}));sys.exit(1)
 except (ValueError,KeyError,TypeError,OSError,AttributeError)as e:print(json.dumps({'ok':False,'code':'E_SCHEMA','error':str(e)}));sys.exit(1)
if __name__=='__main__':main()
