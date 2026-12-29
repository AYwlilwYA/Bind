"""Exact current ordinary Bind value projection; no original TS text copied."""
import json,re
from pathlib import Path
class Refusal(ValueError):
 def __init__(self,code,msg):super().__init__(msg);self.code=code
def need(x,msg):
 if not x:raise Refusal('E_STANDARD_PROJECTION',msg)
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def ident(n):return isinstance(n,str)and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,63}',n)and n not in ('__proto__','constructor','prototype')
def ty(t,vars=()):
 if isinstance(t,str):
  if t in vars:return t
  need(t in ('i64','bool','text'),'exact supported TS scalar value type');return {'i64':'bigint','bool':'boolean','text':'string'}[t]
 need(isinstance(t,dict)and set(t)in ({'list'},{'record'}),'exact TS readonly structural type')
 if 'list'in t:return 'readonly ('+ty(t['list'],vars)+')[]'
 need(t['record'] and all(ident(k)for k in t['record']),'exact readonly field names')
 return '{ '+''.join('readonly '+k+': '+ty(v,vars)+'; 'for k,v in sorted(t['record'].items()))+'}'
def defs_wire(w):
 d={}
 for p in w['packages']:
  need(set(p)=={'id','version','exports','defs'},'exact TS original package-level module')
  for f,x in p['defs'].items():
   a=p['id']+'@'+p['version']+'::'+f;need(a not in d,'unique qualified source identity');d[a]=x
 return d
def identity(o):
 return {r['definition_id']:{k:r[k]for k in ('module','name','exported','type_params','param_order','params','returns','local_types')}for r in o['definitions']}
def emit(w,origin):
 meta=identity(origin);defs=defs_wire(w);need(set(meta)==set(defs),'original exact function identities')
 pkgs={p['id']+'@'+p['version']:p for p in w['packages']};out={}
 for m in sorted({x['module']for x in meta.values()}):
  names=[f for f,x in meta.items()if x['module']==m];imports={};body=[]
  local_names={meta[f]['name']for f in names}|{n for f in names for n in [*meta[f]['param_order'],*meta[f]['local_types']]}|{'add','sub','mul','div','mod','len','at','append'}
  def target(owner,t):
   if isinstance(t,str):return owner.split('::',1)[0]+'::'+t
   need(isinstance(t,dict)and set(t)=={'package','version','def'},'exact static Bind target');return t['package']+'@'+t['version']+'::'+t['def']
  def alias(f):
   g=meta[f]
   if g['module']==m:return g['name']
   need(g['exported'],'cross-module call must be exported');k=(g['module'],g['name'])
   if k not in imports:
    name='_bindCall'+str(len(imports)+1);while0=0
    while name in local_names:while0+=1;name='_bindCall'+str(len(imports)+1)+'_'+str(while0)
    local_names.add(name);imports[k]=name
   return imports[k]
  for f in names:
   d=defs[f];g=meta[f];need(set(d)in ({'params','returns','body'},{'params','returns','body','type_params'})and d.get('type_params',[])==g['type_params']and d['params']=={p['name']:p['type']for p in g['params']}and d['returns']==g['returns'] and set(g['param_order'])==set(d['params']),'original exact function signature')
   p=pkgs[f.split('::',1)[0]];need((g['name']in p['exports'])==g['exported'],'original export scope differs');types={**d['params'],**g['local_types']}
   def instantiate(x):
    z=target(f,x['target']);need(z in defs,'original exact generic call target');d0=defs[z];g0=meta[z];aa=x['args'];need([r['port']for r in aa]==g0['param_order'],'foreign positional evaluation order cannot guess reordering')
    declared=set(g0['type_params']);w={}
    def match(formal,actual):
     if isinstance(formal,str)and formal in declared:
      need(formal not in w or w[formal]==actual,'incompatible actual generic argument witness');w[formal]=actual
     elif isinstance(formal,dict):
      need(isinstance(actual,dict)and set(formal)==set(actual),'exact generic structural shape'); 
      for k,v in formal.items():match(v,actual[k])
     else:need(formal==actual,'exact nongeneric argument type')
    for r in aa:match(d0['params'][r['port']],infer(r['value']))
    need(set(w)==declared,'unresolved generic argument witness')
    def subst(t):
     if isinstance(t,str):return w.get(t,t)
     return {k:subst(v)for k,v in t.items()}
    return z,{k:subst(v)for k,v in d0['params'].items()},subst(d0['returns'])
   def infer(x,expect=None):
    op=x.get('op')
    if op=='ref':need(x['id']in types,'original local type unknown');return types[x['id']]
    if op=='const':
     v=x['value'];need(type(v) in (int,bool,str),'exact scalar const');return 'bool' if type(v)is bool else 'i64' if type(v)is int else 'text'
    if op=='call':return instantiate(x)[2]
    if op=='record':return {'record':{k:infer(v,expect['record'][k]if isinstance(expect,dict)and 'record'in expect else None)for k,v in x['fields'].items()}}
    if op=='list':
     if expect and isinstance(expect,dict)and 'list'in expect:return expect
     need(x['items'],'explicit type context for empty list');t=infer(x['items'][0]);need(all(infer(v)==t for v in x['items']),'list element types');return {'list':t}
    if op=='prim':
     n=x['name'];a=x['args']
     if n in ('add','sub','mul','div','mod','len'):return 'i64'
     if n in ('and','or','not','eq','ne','lt','le','gt','ge'):return 'bool'
     if n=='append':return infer(a[0],expect)
     if n=='get':
      t=infer(a[0]);need(isinstance(t,dict),'exact structured get')
      if 'list'in t:return t['list']
      need('record'in t and a[1].get('op')=='const' and a[1]['value']in t['record'],'exact known field');return t['record'][a[1]['value']]
    need(False,'unsupported original standard expression '+str(op))
   def expr(x,expect=None):
    t=infer(x,expect);need(expect is None or t==expect,'exact projected expression type differs')
    op=x['op']
    if op=='ref':need(ident(x['id']),'local identifier');return x['id']
    if op=='const':
     v=x['value'];return ('true'if v else 'false')if type(v)is bool else str(v)+'n' if type(v)is int else json.dumps(v,ensure_ascii=False)
    if op=='record':return '{ '+', '.join(k+': '+expr(v,t['record'][k])for k,v in sorted(x['fields'].items()))+' }'
    if op=='list':return '['+', '.join(expr(v,t['list'])for v in x['items'])+']'
    if op=='call':
     z,params,_=instantiate(x);aa=x['args'];return alias(z)+'('+', '.join(expr(r['value'],params[r['port']])for r in aa)+')'
    n=x['name'];aa=x['args'];args=[expr(v)for v in aa]
    if n in ('add','sub','mul','div','mod','len','append'):return n+'('+', '.join(args)+')'
    if n=='get':
     t0=infer(aa[0])
     if 'list'in t0:return 'at('+', '.join(args)+')'
     need(aa[1]['op']=='const' and ident(aa[1]['value']),'exact static field');return '('+args[0]+').'+aa[1]['value']
    if n=='not':return '(!'+args[0]+')'
    ops={'and':'&&','or':'||','eq':'===','ne':'!==','lt':'<','le':'<=','gt':'>','ge':'>='}
    need(n in ops and len(args)==2,'supported comparison/boolean primitive');return '('+args[0]+' '+ops[n]+' '+args[1]+')'
   def stmts(xs,scope,indent=1):
    scope=set(scope);lines=[];q='    '*indent
    for x in xs:
     need(x['op'] in ('bind','end','activate'),'exact supported TS statement')
     if x['op']=='bind':
      n=x['target'];need(n in types and ident(n),'original local types');v=expr(x['value'],types[n])
      if n in scope:lines.append(q+n+' = '+v+';')
      else:lines.append(q+'let '+n+': '+ty(types[n],g['type_params'])+' = '+v+';');scope.add(n)
     elif x['op']=='end':need(set(x)=={'op','value'},'ordinary return only');lines.append(q+'return '+expr(x['value'],d['returns'])+';')
     else:
      mode=x['mode'];need(mode in ('once','keep')and not(mode=='keep'and x.get('else')),'ordinary if/while control only')
      lines.append(q+('if'if mode=='once'else'while')+' ('+expr(x['cond'],'bool')+') {');lines+=stmts(x['body'],scope,indent+1);lines.append(q+'}')
      if x.get('else'):lines[-1]+=' else {';lines+=stmts(x['else'],scope,indent+1);lines.append(q+'}')
    return lines
   args=', '.join(x+': '+ty(d['params'][x],g['type_params'])for x in g['param_order']);body.append(('export 'if g['exported'] else '')+'function '+g['name']+('<'+','.join(g['type_params'])+'>'if g['type_params'] else '')+'('+args+'): '+ty(d['returns'],g['type_params'])+' {\n'+'\n'.join(stmts(d['body'],d['params']))+'\n}')
  sources=['import { add, sub, mul, div, mod } from "./bind_i64.mjs";','import { len, at, append } from "./bind_value.mjs";']
  for (mf,n),v in sorted(imports.items()):sources.append('import { '+n+' as '+v+' } from "./'+mf[:-4]+'.mjs";')
  out[m]=('\n'.join(sources)+'\n\n'+'\n\n'.join(body)+'\n').encode()
 return out
