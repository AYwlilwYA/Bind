"""Deterministic, deliberately closed C11 scalar subset ↔ checked Bind graph.
The generated C is real compilable C. No AI guesses, preprocessor execution or
arbitrary library lookup. A projection map preserves Bind identities/edge order.
Requires installed pycparser and GCC for native test (not acquired over network).
"""
from __future__ import annotations
import argparse,copy,hashlib,json,pathlib,re,subprocess,sys,tempfile,os,fcntl
from pycparser import c_ast,c_parser
H=pathlib.Path(__file__).resolve().parent;ROOT=H.parents[1];BIN=ROOT/'build/bind'
I64_MIN=-(1<<63);I64_MAX=(1<<63)-1
C_TYPES={'i64':'int64_t','bool':'bool'}
ARITH={'add':'+','sub':'-','mul':'*','div':'/','mod':'%'}
CMP={'lt':'<','le':'<=','gt':'>','ge':'>=','eq':'==','ne':'!='}
LOGIC={'and':'&&','or':'||'}
C_OP={v:k for k,v in {**ARITH,**CMP,**LOGIC}.items()}
HELPERS={'bind_'+k:k for k in ARITH}
C_KEYWORDS=set('auto break case char const continue default do double else enum extern float for goto if inline int long register restrict return short signed sizeof static struct switch typedef union unsigned void volatile while _Alignas _Alignof _Atomic _Bool _Complex _Generic _Imaginary _Noreturn _Static_assert _Thread_local bool true false int64_t INT64_MIN INT64_MAX'.split())
class BridgeError(Exception):
 def __init__(self,code,msg,path='$'):super().__init__(msg);self.code=code;self.path=path
 def data(self):return {'ok':False,'code':self.code,'path':self.path,'error':str(self)}
def req(test,code,msg,path='$'):
 if not test:raise BridgeError(code,msg,path)
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
def digest(v):return hashlib.sha256(canon(v)).hexdigest()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pairs(xs):
 d={}
 for k,v in xs:req(k not in d,'E_SCHEMA','duplicate JSON key '+k);d[k]=v
 return d
def load(p):return json.loads(pathlib.Path(p).read_text(),object_pairs_hook=pairs)
def write(p,v):pathlib.Path(p).write_bytes(canon(v)+b'\n')
def call(fn,edges):return {'op':'call','target':fn,'args':[{'port':k,'value':v} for k,v in edges]}
def prim(n,args):return {'op':'prim','name':n,'args':args}
def ref(x):return {'op':'ref','id':x}
def const(x):return {'op':'const','value':x}
def exact(x,required,optional=()):return isinstance(x,dict) and set(required)<=set(x)<=set(required)|set(optional)
def ident_name(s,prefix='id'):
 req(isinstance(s,str) and s,'E_REF','empty stable ID')
 # Familiar dotted module IDs become readable legal C identifiers. The separate
 # stable map is authoritative; collision fallbacks are deterministic.
 nice=re.sub(r'[^A-Za-z0-9_]', '_', s)
 if re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*',nice) and nice not in C_KEYWORDS and not nice.startswith('bind_') and nice!='main':return nice
 if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*',nice):return prefix+'_'+nice.lstrip('_')
 return prefix+'_u'+s.encode().hex()
def allocate_names(ids,prefix,reserved=()):
 used=set(reserved);out={}
 for stable in sorted(ids):
  nice=ident_name(stable,prefix)
  if nice in used:nice=prefix+'_'+nice+'_h'+hashlib.sha256(stable.encode()).hexdigest()[:12]
  req(nice not in used,'E_REF','C identifier collision');used.add(nice);out[stable]=nice
 return out
def validate_graph(graph):
 with tempfile.TemporaryDirectory(dir=H,prefix='check-') as d:
  p=pathlib.Path(d)/'graph.json';write(p,graph)
  r=subprocess.run([str(BIN),'check',str(p)],capture_output=True,text=True,timeout=30);v=json.loads(r.stdout)
  if not v.get('ok'):raise BridgeError(v.get('code','E_CHECK'),v.get('message',v.get('error','Bind checker rejected')),v.get('path','$'))
 return v
# Typed scalar expression + possible-trap analysis. Any unsupported/dynamic thing
# is rejected (not guessed or coerced). C evaluation order of independent
# operands is unspecified: one possible trap maximum among siblings unless C
# short-circuit explicitly sequences them. All accepted functions have no effects.
def type_expr(x,env,sigs,path='$'):
 req(isinstance(x,dict),'E_UNSUPPORTED','non-expression',path);op=x.get('op')
 if op=='const' and exact(x,['op','value']):
  v=x['value'];req(type(v) in (int,bool) and (type(v)==bool or I64_MIN<=v<=I64_MAX),'E_UNSUPPORTED','only scalar bool/i64 constants',path);return ('bool' if type(v)==bool else 'i64'),False
 if op=='ref' and exact(x,['op','id']):req(x['id'] in env,'E_REF','unknown local',path);return env[x['id']],False
 if op=='prim' and exact(x,['op','name','args']):
  n=x['name'];args=x['args'];req(n in ARITH or n in CMP or n in LOGIC or n=='not','E_UNSUPPORTED','intrinsic not in C scalar subset: '+str(n),path)
  req(isinstance(args,list) and len(args)==(1 if n=='not' else 2),'E_PORT','primitive arity',path)
  a=[type_expr(v,env,sigs,path+'/args/'+str(i)) for i,v in enumerate(args)]
  if n in ARITH or n in ('lt','le','gt','ge'):req(all(t=='i64' for t,_ in a),'E_TYPE','integer operands required',path)
  elif n in LOGIC or n=='not':req(all(t=='bool' for t,_ in a),'E_TYPE','boolean operands required',path)
  else:req(a[0][0]==a[1][0],'E_TYPE','equality compares same scalar type',path)
  req(n in LOGIC or sum(t for _,t in a)<=1,'E_ORDER','two potentially trapping operands; use explicit ordered temporary assignments',path)
  return ('i64' if n in ARITH else 'bool'),(n in ARITH or any(t for _,t in a))
 if op=='call' and exact(x,['op','target','args']):
  fn=x['target'];req(fn in sigs,'E_REF','unknown call target',path);ps,ret=sigs[fn];args=x['args'];req(isinstance(args,list),'E_PORT','call args must be ordered list',path)
  seen=set();a=[]
  for i,e in enumerate(args):
   req(exact(e,['port','value']),'E_PORT','invalid named edge',path);k=e['port'];req(k in ps and k not in seen,'E_PORT','unknown or duplicate port '+str(k),path);seen.add(k)
   t,tr=type_expr(e['value'],env,sigs,path+'/args/'+str(i)+'/value');req(t==ps[k],'E_TYPE','wrong stable port type '+k,path);a.append(tr)
  req(seen==set(ps),'E_PORT','missing port',path);req(sum(a)<=1,'E_ORDER','multiple potentially trapping call arguments; bind temporaries first',path);return ret,True
 raise BridgeError('E_UNSUPPORTED','operation not in C scalar subset: '+str(op),path)
def signatures(graph):
 req(exact(graph,['schema','entry','defs']) and type(graph['schema'])==int and graph['schema']==1,'E_UNSUPPORTED','only schema1 local scalar graph; imports/extra graph metadata unsupported')
 req(isinstance(graph['defs'],dict) and graph['entry'] in graph['defs'],'E_REF','entry/definitions invalid')
 sig={}
 for k,d in graph['defs'].items():
  req(exact(d,['params','returns','body'],['type_params','exits']),'E_UNSUPPORTED','unsupported function metadata','$/defs/'+k)
  req(d.get('type_params',[])==[] and d.get('exits',['value'])==['value'],'E_UNSUPPORTED','generic or multi-exit definition','$/defs/'+k)
  req(isinstance(d['params'],dict) and all(isinstance(v,str) and v in C_TYPES for v in d['params'].values()) and isinstance(d['returns'],str) and d['returns'] in C_TYPES,'E_UNSUPPORTED','requires explicit i64/bool signature; no any/container/unit guessing','$/defs/'+k)
  sig[k]=(d['params'],d['returns'])
 return sig
def collect(graph):
 sig=signatures(graph);locals_={}
 for fn,d in graph['defs'].items():
  env=dict(d['params']);lp='$/defs/'+fn+'/body'
  def block(body,p):
   req(isinstance(body,list),'E_SCHEMA','body list required',p)
   for i,s in enumerate(body):
    q=p+'/'+str(i);op=s.get('op') if isinstance(s,dict) else None
    if op=='bind' and exact(s,['op','target','value']) and s['value'] is not None:
     typ,_=type_expr(s['value'],env,sig,q+'/value');k=s['target'];req(k not in env or env[k]==typ,'E_TYPE','local type change',q);env[k]=typ
    elif op=='end' and exact(s,['op','value'],['reason','target']):
     req(s.get('reason','value')=='value' and s.get('target','current')=='current','E_UNSUPPORTED','nonlocal/non-value exit',q);t,_=type_expr(s['value'],env,sig,q+'/value');req(t==d['returns'],'E_TYPE','return type mismatch',q)
    elif op=='activate' and exact(s,['op','mode','cond','body'],['else']):
     req(s['mode'] in ('once','keep'),'E_UNSUPPORTED','unknown control mode',q);t,_=type_expr(s['cond'],env,sig,q+'/cond');req(t=='bool','E_TYPE','condition must be bool',q);req(s['mode']=='once' or not s.get('else'),'E_UNSUPPORTED','nonempty else on while requires separate semantic mapping',q);block(s['body'],q+'/body');block(s.get('else',[]),q+'/else')
    else:raise BridgeError('E_UNSUPPORTED','statement not in C scalar subset: '+str(op),q)
  block(d['body'],lp);locals_[fn]=env
 return sig,locals_
def metadata(graph,mapping):
 # Only information C cannot express: ordered Bind port edges and optional empty
 # source metadata/end fields. Derived from authoritative graph, not semantic copy.
 def walk(x,p):
  if isinstance(x,list):
   for i,v in enumerate(x):walk(v,p+[i])
  elif isinstance(x,dict):
   op=x.get('op');item={}
   if op=='call':item['target']=x['target'];item['port_order']=[e['port'] for e in x['args']]
   if op=='end':item.update({k:x[k] for k in ('reason','target') if k in x})
   if op=='activate' and x['mode']=='keep' and x.get('else')==[]:item['empty_while_else']=True
   if item:mapping['annotations'].append({'path':p,'op':op,**item})
   for k,v in x.items():walk(v,p+[k])
 for fn,d in graph['defs'].items():walk(d['body'],['defs',fn,'body'])
def export_c(graph,notes=None):
 validate_graph(graph);sigs,locals_=collect(graph)
 m={'schema':'bind-c-projection-v1','source_sha256':digest(graph),'entry':graph['entry'],'functions':{},'annotations':[],'notes':notes or []}
 names=allocate_names(sigs,'bind_f',HELPERS)
 for fn,d in graph['defs'].items():
  lm=allocate_names(locals_[fn],'bind_v',set(names.values())|set(HELPERS)|{'bind_trap'})
  m['functions'][names[fn]]={'id':fn,'ports':[{'id':k,'name':lm[k],'type':d['params'][k]} for k in sorted(d['params'])],'locals':{v:{'id':k,'type':locals_[fn][k]} for k,v in lm.items()},'returns':d['returns'],'optional':{k:d[k] for k in ('type_params','exits') if k in d}}
 metadata(graph,m)
 def expr(x,fn):
  op=x['op'];loc={v['id']:k for k,v in m['functions'][names[fn]]['locals'].items()}
  if op=='const':
   v=x['value'];return ('true' if v else 'false') if type(v)==bool else ('INT64_MIN' if v==I64_MIN else ('INT64_MAX' if v==I64_MAX else str(v)+'LL'))
  if op=='ref':return loc[x['id']]
  if op=='prim':
   n=x['name'];a=[expr(v,fn) for v in x['args']]
   if n in ARITH:return 'bind_'+n+'('+', '.join(a)+')'
   if n=='not':return '(!'+a[0]+')'
   return '('+a[0]+' '+({**CMP,**LOGIC}[n])+' '+a[1]+')'
  if op=='call':
   a={v['port']:v['value'] for v in x['args']};k=x['target'];return names[k]+'('+', '.join(expr(a[p['id']],fn) for p in m['functions'][names[k]]['ports'])+')'
  raise AssertionError(op)
 def proto(fn):
  z=m['functions'][names[fn]];return C_TYPES[z['returns']]+' '+names[fn]+'('+(', '.join(C_TYPES[x['type']]+' '+x['name'] for x in z['ports']) or 'void')+')'
 def block(body,fn,indent):
  out=[];loc={v['id']:k for k,v in m['functions'][names[fn]]['locals'].items()};p='    '*indent
  for s in body:
   op=s['op']
   if op=='bind':out.append(p+loc[s['target']]+' = '+expr(s['value'],fn)+';')
   elif op=='end':out.append(p+'return '+expr(s['value'],fn)+';')
   else:
    out.append(p+('if' if s['mode']=='once' else 'while')+' ('+expr(s['cond'],fn)+') {');out+=block(s['body'],fn,indent+1);out.append(p+'}')
    if s['mode']=='once' and 'else'in s:out[-1]+=' else {';out+=block(s['else'],fn,indent+1);out.append(p+'}')
  return out
 result=['#include <stdint.h>','#include <stdbool.h>','#include "bind_checked.h"','','/* C11 scalar projection: stable definition and port IDs are in the projection map. */']+[proto(k)+';' for k in sorted(sigs)]+['']
 for fn in sorted(sigs):
  result.append(proto(fn)+' {');f=m['functions'][names[fn]];ids={p['name'] for p in f['ports']}
  for k,v in sorted(f['locals'].items()):
   if k not in ids:result.append('    '+C_TYPES[v['type']]+' '+k+';')
  result+=block(graph['defs'][fn]['body'],fn,1)+['}','']
 return '\n'.join(result),m
# Restricted lexer preprocessing: only our approved exact includes. Comments are
# captured as independent metadata with coordinates; never interpreted as code.
comment_pattern=re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|//[^\n]*|/\*[\s\S]*?\*/')
def preprocess(text):
 req(len(text.encode())<=5*1024*1024,'E_RESOURCE','C projection source exceeds 5MiB')
 comments=[]
 def sub(m):
  raw=m.group();
  if not raw.startswith(('//','/*')):return raw
  comments.append({'line':text.count('\n',0,m.start())+1,'column':m.start()-text.rfind('\n',0,m.start()),'text':raw});return ''.join('\n' if ch=='\n' else ' ' for ch in raw)
 text=comment_pattern.sub(sub,text);lines=[]
 for i,line in enumerate(text.splitlines()):
  if line.lstrip().startswith('#'):
   req(bool(re.fullmatch(r'\s*#\s*include\s*(<stdint\.h>|<stdbool\.h>|"bind_checked\.h")\s*',line)),'E_UNSUPPORTED','preprocessor directive/header not in adapter whitelist',str(i+1));lines.append('')
  else:lines.append(line)
 return 'typedef long long int64_t; typedef _Bool bool;\n'+'\n'.join(lines),comments

def ast_type(t):
 req(isinstance(t,c_ast.TypeDecl) and isinstance(t.type,c_ast.IdentifierType) and not t.quals,'E_UNSUPPORTED','only unqualified scalar i64/bool')
 n=' '.join(t.type.names);req(n in ('int64_t','bool','_Bool'),'E_UNSUPPORTED','type not in scalar C subset: '+n);return 'i64' if n=='int64_t' else 'bool'
def fn_signature(decl):
 req(isinstance(decl.type,c_ast.FuncDecl) and not decl.quals and not decl.storage and not decl.funcspec,'E_UNSUPPORTED','only ordinary C functions');t=decl.type;ret=ast_type(t.type);params=[]
 if t.args:
  for p in t.args.params:
   if isinstance(p,c_ast.Typename) and isinstance(p.type,c_ast.TypeDecl) and p.type.type.names==['void'] and len(t.args.params)==1:continue
   req(isinstance(p,c_ast.Decl) and p.name and not p.init and not p.storage,'E_UNSUPPORTED','named scalar parameters required');params.append((p.name,ast_type(p.type)))
 else:raise BridgeError('E_UNSUPPORTED','require explicit parameter prototype: (void) for no parameters')
 req(len({k for k,_ in params})==len(params),'E_PORT','duplicate C parameter');return params,ret

def import_c(text,mapping=None,entry=None):
 code,comments=preprocess(text)
 try:ast=c_parser.CParser().parse(code)
 except Exception as exc:raise BridgeError('E_SYNTAX',str(exc)) from exc
 defs={};protos={}
 for node in ast.ext[2:]:
  req(isinstance(node,(c_ast.FuncDef,c_ast.Decl)),'E_UNSUPPORTED','only function declarations/definitions (no globals/pointers/typedefs)')
  decl=node.decl if isinstance(node,c_ast.FuncDef) else node;n=decl.name;req(n not in HELPERS and n not in ('bind_trap','main'),'E_REF','reserved adapter or process main name');ps,rt=fn_signature(decl)
  req(n not in protos or protos[n]==(ps,rt),'E_TYPE','conflicting function declarations');protos[n]=(ps,rt)
  if isinstance(node,c_ast.FuncDef):req(n not in defs,'E_REF','duplicate function definition');defs[n]=node
 req(defs and set(defs)==set(protos),'E_REF','unresolved external declarations/functions')
 if mapping:
  req(mapping.get('schema')=='bind-c-projection-v1' and set(mapping['functions'])==set(defs),'E_MAP','changed function set requires explicit updated identity map');fm=copy.deepcopy(mapping['functions'])
 else:
  fm={n:{'id':n,'ports':[{'id':k,'name':k,'type':t} for k,t in ps],'locals':{k:{'id':k,'type':t} for k,t in ps},'returns':rt,'optional':{}} for n,(ps,rt) in protos.items()}
 req(len(set(x['id'] for x in fm.values()))==len(fm),'E_MAP','duplicate stable DefID')
 sigs={}
 for n,(ps,rt) in protos.items():
  e=fm[n];req(e['returns']==rt and [(p['name'],p['type']) for p in e['ports']]==ps,'E_MAP','C signature changed: update stable port map explicitly');req(len({p['id'] for p in e['ports']})==len(ps),'E_MAP','duplicate stable port ID')
  req(all(e['locals'].get(p['name'])=={'id':p['id'],'type':p['type']} for p in e['ports']),'E_MAP','local/port map disagrees');sigs[e['id']]=({p['id']:p['type'] for p in e['ports']},rt)
 graph={'schema':1,'entry':entry or (mapping and mapping['entry']) or (next(iter(fm.values()))['id'] if len(fm)==1 else None),'defs':{}};req(graph['entry'] in sigs,'E_REF','specify valid entry stable DefID')
 for n,fn in defs.items():
  meta=fm[n];declared={p['name']:p['type'] for p in meta['ports']};loc=meta['locals'];env={v['id']:v['type'] for k,v in loc.items() if k in declared}
  def expr(x):
   if isinstance(x,c_ast.ID):
    if x.name in ('true','false'):return const(x.name=='true')
    if x.name in ('INT64_MIN','INT64_MAX'):return const(I64_MIN if x.name=='INT64_MIN' else I64_MAX)
    req(x.name in declared,'E_REF','unknown local '+x.name);return ref(loc[x.name]['id'])
   if isinstance(x,c_ast.Constant):
    req(re.fullmatch(r'(0|[1-9][0-9]*)(?:[lL]{1,2})?',x.value) is not None,'E_UNSUPPORTED','only signed decimal integer literals');v=int(x.value.rstrip('lL'));req(v<=I64_MAX,'E_TYPE','literal outside i64');return const(v)
   if isinstance(x,c_ast.UnaryOp):
    if x.op=='-' and isinstance(x.expr,c_ast.Constant):
     num=x.expr.value;req(re.fullmatch(r'(0|[1-9][0-9]*)(?:[lL]{1,2})?',num),'E_UNSUPPORTED','signed decimal literal required');mag=int(num.rstrip('lL'));req(mag<=I64_MAX,'E_TYPE','use INT64_MIN for minimum signed 64-bit value');return const(-mag)
    req(x.op=='!','E_UNSUPPORTED','only boolean not or negative literal; use explicit assignment for side effects');return prim('not',[expr(x.expr)])
   if isinstance(x,c_ast.BinaryOp):req(x.op in C_OP,'E_UNSUPPORTED','unsupported binary operator '+x.op);return prim(C_OP[x.op],[expr(x.left),expr(x.right)])
   if isinstance(x,c_ast.FuncCall):
    req(isinstance(x.name,c_ast.ID),'E_UNSUPPORTED','no indirect calls');target=x.name.name;a=[] if x.args is None else [expr(y) for y in x.args.exprs];
    if target in HELPERS:return prim(HELPERS[target],a)
    req(target in fm,'E_REF','unknown/ungranted external function '+target);p=fm[target]['ports'];req(len(p)==len(a),'E_PORT','wrong C argument count');return call(fm[target]['id'],[(q['id'],v) for q,v in zip(p,a)])
   raise BridgeError('E_UNSUPPORTED','unsupported C expression '+type(x).__name__)
  def infer(v):return type_expr(v,env,sigs)[0]
  def block(node,top=False):
   req(isinstance(node,c_ast.Compound),'E_UNSUPPORTED','use braces on control regions');out=[]
   for st in node.block_items or []:
    if isinstance(st,c_ast.Decl):
     req(top and st.name not in declared and not st.storage and not st.quals and not st.bitsize,'E_UNSUPPORTED','local declarations must be unique, scalar and in function outer block')
     t=ast_type(st.type);v=loc.get(st.name,{'id':st.name,'type':t});req(v['type']==t and v['id'] not in env,'E_MAP','changed/duplicate local type or ID');loc[st.name]=v;declared[st.name]=t;env[v['id']]=t
     if st.init is not None:x=expr(st.init);req(infer(x)==t,'E_TYPE','initializer type mismatch');out.append({'op':'bind','target':v['id'],'value':x})
    elif isinstance(st,c_ast.Assignment):
     req(st.op=='=' and isinstance(st.lvalue,c_ast.ID) and st.lvalue.name in declared,'E_UNSUPPORTED','only simple local assignment');k=st.lvalue.name;x=expr(st.rvalue);req(infer(x)==declared[k],'E_TYPE','assignment type mismatch');out.append({'op':'bind','target':loc[k]['id'],'value':x})
    elif isinstance(st,c_ast.Return):req(st.expr is not None,'E_TYPE','return value required');x=expr(st.expr);req(infer(x)==meta['returns'],'E_TYPE','return type mismatch');out.append({'op':'end','value':x})
    elif isinstance(st,(c_ast.If,c_ast.While)):
     c=expr(st.cond);req(infer(c)=='bool','E_TYPE','condition must have explicit bool type');s={'op':'activate','mode':'once' if isinstance(st,c_ast.If) else 'keep','cond':c,'body':block(st.iftrue if isinstance(st,c_ast.If) else st.stmt)}
     if isinstance(st,c_ast.If) and st.iffalse is not None:s['else']=block(st.iffalse)
     out.append(s)
    else:raise BridgeError('E_UNSUPPORTED','unsupported C statement '+type(st).__name__)
   return out
  body=block(fn.body,True);graph['defs'][meta['id']]={'params':sigs[meta['id']][0],'returns':meta['returns'],'body':body,**meta.get('optional',{})}
 # Restore information unavailable in plain C syntax from trusted projection
 # metadata. It may only change port order when our earlier independent trap
 # analysis ensures reorder is safe; final graph is checked again.
 if mapping:
  for a in mapping.get('annotations',[]):
   try:
    v=graph
    for key in a['path']:v=v[key]
   except (IndexError,KeyError,TypeError):continue
   if not isinstance(v,dict) or v.get('op')!=a['op']:continue
   if a['op']=='call' and v['target']==a.get('target'):
    order=a['port_order'];edges={x['port']:x for x in v['args']}
    if len(order)==len(edges) and set(order)==set(edges):v['args']=[edges[k] for k in order]
   elif a['op']=='end':v.update({k:a[k] for k in ('reason','target') if k in a})
   elif a['op']=='activate' and a.get('empty_while_else') and v['mode']=='keep':v['else']=[]
 collect(graph);validate_graph(graph)
 return graph,{'schema':'bind-c-notes-v1','comments':comments,'stable_notes':(mapping or {}).get('notes',[])}

def main():
 a=argparse.ArgumentParser();s=a.add_subparsers(dest='cmd',required=True)
 p=s.add_parser('to-c');p.add_argument('graph');p.add_argument('--out',required=True);p.add_argument('--map',required=True);p.add_argument('--notes')
 p=s.add_parser('from-c');p.add_argument('source');p.add_argument('--map');p.add_argument('--entry');p.add_argument('--out',required=True);p.add_argument('--notes-out')
 p=s.add_parser('apply');p.add_argument('graph');p.add_argument('source');p.add_argument('--map',required=True);p.add_argument('--expect',required=True);p.add_argument('--notes-out')
 q=a.parse_args()
 try:
  if q.cmd=='to-c':g=load(q.graph);c,m=export_c(g,load(q.notes) if q.notes else None);pathlib.Path(q.out).write_text(c);write(q.map,m);print(json.dumps({'ok':True,'source_sha256':digest(g),'functions':len(g['defs'])}));return
  c=pathlib.Path(q.source).read_text();m=load(q.map) if q.map else None;g,notes=import_c(c,m,getattr(q,'entry',None))
  if q.cmd=='from-c':write(q.out,g)
  else:
   p=pathlib.Path(q.graph);lock=p.with_name(p.name+'.lock')
   with lock.open('a') as f:
    fcntl.flock(f,fcntl.LOCK_EX);old=load(p);req(digest(old)==q.expect and m['source_sha256']==q.expect,'E_STALE','projection parent revision differs')
    # A raw projection file is not a certificate: stable identity/edge data must
    # agree with this exact old authoritative object, even if SHA was copied.
    _,expected_map=export_c(old)
    req(all(m.get(k)==expected_map.get(k) for k in ('schema','entry','functions','annotations')),'E_MAP','projection identity/edge map differs from authoritative parent')
    # The only authoritative file is replaced atomically after exact validated map
    # and original digest checks; no dual-source state saved as authority.
    with tempfile.NamedTemporaryFile(dir=p.parent,prefix='.bridge-',delete=False) as t:t.write(canon(g)+b'\n');t.flush();os.fsync(t.fileno());tmp=pathlib.Path(t.name)
    try:os.replace(tmp,p)
    finally:tmp.unlink(missing_ok=True)
  if q.notes_out:write(q.notes_out,notes)
  print(json.dumps({'ok':True,'source_sha256':digest(g),'functions':len(g['defs']),'comments':len(notes['comments'])}));return
 except BridgeError as e:print(json.dumps(e.data(),ensure_ascii=False));sys.exit(1)
 except RecursionError as e:print(json.dumps({'ok':False,'code':'E_RESOURCE','error':'projection nesting limit','path':'$'}));sys.exit(1)
 except (OSError,ValueError,KeyError,TypeError) as e:print(json.dumps({'ok':False,'code':'E_SCHEMA','error':str(e),'path':'$'}));sys.exit(1)
if __name__=='__main__':main()
