"""Exact current ordinary Bind value projection; no original TS text copied."""
import json,re
from pathlib import Path
class Refusal(ValueError):
 def __init__(self,code,msg):super().__init__(msg);self.code=code
def need(x,msg):
 if not x:raise Refusal('E_STANDARD_PROJECTION',msg)
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def ident(n):return isinstance(n,str)and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,63}',n)and n not in ('__proto__','constructor','prototype')
def ty0(t):
 if isinstance(t,str):
  need(t in ('i64','bool','text'),'exact supported TS scalar value type');return {'i64':'bigint','bool':'boolean','text':'string'}[t]
 need(isinstance(t,dict)and set(t)in ({'list'},{'record'}),'exact TS readonly structural type')
 if 'list'in t:return 'readonly ('+ty0(t['list'])+')[]'
 need(t['record'] and all(ident(k)for k in t['record']),'exact readonly field names')
 return '{ '+''.join('readonly '+k+': '+ty0(v)+'; 'for k,v in sorted(t['record'].items()))+'}'
def K(v):return {'op':'const','value':v}
def R(n):return {'op':'ref','id':n}
def P(n,*a):return {'op':'prim','name':n,'args':list(a)}
def B(n,v):return {'op':'bind','target':n,'value':v}
def defs_wire(w):
 d={}
 for p in w['packages']:
  need(set(p)=={'id','version','exports','defs'},'exact TS original package-level module')
  for f,x in p['defs'].items():
   a=p['id']+'@'+p['version']+'::'+f;need(a not in d,'unique qualified source identity');d[a]=x
 return d
def identity(o):
 return {r['definition_id']:{k:r[k]for k in ('module','name','exported','param_order','params','returns','local_types','patterns')}|({'loops':r['loops']}if 'loops'in r else {})|({'array_methods':r['array_methods']}if 'array_methods'in r else {})for r in o['definitions']}
def emit(w,origin):
 meta=identity(origin);defs=defs_wire(w);sums=origin['sums'];need(set(meta)==set(defs),'original exact function identities')
 pkgs={p['id']+'@'+p['version']:p for p in w['packages']};out={}
 for m in sorted({x['module']for x in meta.values()}|{q['module']for q in sums}):
  names=[f for f,x in meta.items()if x['module']==m];imports={};sumimports=set();body=[]
  def ty(t):
   if isinstance(t,dict)and 'sum'in t:
    matches=[q for q in sums if q['type']==t];need(len(matches)==1,'exact original discriminated type identity');q=matches[0]
    if q['module']!=m:
     need(q['exported'],'cross-module union alias export');sumimports.add((q['module'],q['name']))
    return q['name']
   if isinstance(t,dict)and 'record'in t:return '{ '+''.join('readonly '+k+': '+ty(v)+'; 'for k,v in sorted(t['record'].items()))+'}'
   if isinstance(t,dict)and 'list'in t:return 'readonly ('+ty(t['list'])+')[]'
   return ty0(t)
  for q in sums:
   if q['module']!=m:continue
   need(ident(q['name'])and all(ident(z['kind'])for z in q['variants']),'exact original discriminant names')
   body.append(('export 'if q['exported']else '')+'type '+q['name']+' = '+' | '.join('{ readonly kind: '+json.dumps(z['kind'])+'; '+''.join('readonly '+k+': '+ty(v)+'; 'for k,v in sorted(z['payload']['record'].items()))+'}'for z in q['variants'])+';')
  local_names={meta[f]['name']for f in names}|{n for f in names for n in [*meta[f]['param_order'],*meta[f]['local_types']]}|{'add','sub','mul','div','mod','len','at','append'}
  local_names.update(z['item_name']for f in names for z in meta[f].get('array_methods',[]))
  local_names.update(z['acc_name']for f in names for z in meta[f].get('array_methods',[])if z['method']=='reduce')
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
   d=defs[f];g=meta[f];need(set(d)=={'params','returns','body'}and d['params']=={p['name']:p['type']for p in g['params']}and d['returns']==g['returns'] and set(g['param_order'])==set(d['params']),'original exact function signature')
   p=pkgs[f.split('::',1)[0]];need((g['name']in p['exports'])==g['exported'],'original export scope differs');types={**d['params'],**g['local_types']};array_alias={};patmap={v['id']:v for p in g['patterns']for v in p['variants']}
   def infer(x,expect=None):
    op=x.get('op')
    if op=='ref':need(x['id']in types,'original local type unknown');return types[x['id']]
    if op=='const':
     v=x['value'];need(type(v) in (int,bool,str),'exact scalar const');return 'bool' if type(v)is bool else 'i64' if type(v)is int else 'text'
    if op=='call':z=target(f,x['target']);need(z in defs,'original exact call target');return defs[z]['returns']
    if op=='variant':return x['type']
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
    if op=='ref':need(ident(x['id'])and x['id']not in patmap,'ordinary local identifier, not raw pattern payload');return array_alias.get(x['id'],x['id'])
    if op=='const':
     v=x['value'];return ('true'if v else 'false')if type(v)is bool else str(v)+'n' if type(v)is int else json.dumps(v,ensure_ascii=False)
    if op=='variant':
     opts=[q for q in sums if q['type']==t];need(len(opts)==1,'known original union');z=next((z for z in opts[0]['variants']if z['tag']==x['case']),None);need(z and x['value'].get('op')=='record'and set(x['value']['fields'])==set(z['payload']['record']),'exact tagged payload')
     return '{ kind: '+json.dumps(z['kind'])+', '+', '.join(k+': '+expr(v,z['payload']['record'][k])for k,v in sorted(x['value']['fields'].items()))+' }'
    if op=='record':return '{ '+', '.join(k+': '+expr(v,t['record'][k])for k,v in sorted(x['fields'].items()))+' }'
    if op=='list':return '['+', '.join(expr(v,t['list'])for v in x['items'])+']'
    if op=='call':
     z=target(f,x['target']);g0=meta[z];aa=x['args'];need([r['port']for r in aa]==g0['param_order'],'foreign positional evaluation order cannot guess reordering');return alias(z)+'('+', '.join(expr(r['value'],defs[z]['params'][r['port']])for r in aa)+')'
    n=x['name'];aa=x['args']
    if n=='get'and aa[0].get('op')=='ref'and aa[0]['id']in patmap:
     p=patmap[aa[0]['id']];need(aa[1].get('op')=='const'and ident(aa[1]['value']),'known case payload field');return p['selector']+'.'+aa[1]['value']
    args=[expr(v)for v in aa]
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
    loops={z['snapshot']:z for z in g.get('loops',[])};arrays={z['snapshot']:z for z in g.get('array_methods',[])};i=0
    while i<len(xs):
     x=xs[i];i+=1
     need(x['op'] in ('bind','end','activate','match'),'exact supported TS statement')
     if x['op']=='bind'and x['target']in arrays:
      z=arrays[x['target']];snap=z['snapshot'];idx=z['index'];res=z['result'];item=z['item'];vt=z['input_type'];rt=z['result_type'];method=z['method'];name=z['item_name']
      if method=='reduce':
       acc=z['acc_name'];need(ident(acc)and ident(name)and acc!=name and rt in ('i64','bool') and types.get(snap)==vt and types.get(idx)=='i64'and types.get(res)==rt and types.get(item)==vt['list']and i+3<len(xs),'exact original scalar reduce identities')
       init=xs[i];need(init.get('op')=='bind'and init.get('target')==res and xs[i+1]==B(idx,K(0)),'exact reducer initial evaluation and index sequence')
       source=expr(x['value'],vt);initial=expr(init['value'],rt);y=xs[i+2];i+=3;b=y.get('body',[])
       need(y.get('op')=='activate'and y.get('mode')=='keep'and y.get('cond')==P('lt',R(idx),P('len',R(snap)))and y.get('else')==[]and len(b)==3 and b[0]==B(item,P('get',R(snap),R(idx)))and b[-1]==B(idx,P('add',R(idx),K(1))),'exact readonly reducer traversal')
       update=b[1];need(update.get('op')=='bind'and update.get('target')==res and res not in array_alias and item not in array_alias,'exact reducer accumulator binding')
       array_alias[res]=acc;array_alias[item]=name
       try:callback=expr(update['value'],rt)
       finally:array_alias.pop(res,None);array_alias.pop(item,None)
       text='('+source+').reduce(('+acc+': '+ty(rt)+', '+name+': '+ty(vt['list'])+'): '+ty(rt)+' => ('+callback+'), '+initial+')'
       a=xs[i];i+=1;need(a.get('value')==R(res),'exact current reducer result consumption')
       if a.get('op')=='bind':
        n=a['target'];need(types.get(n)==rt and ident(n),'exact typed reducer result local')
        if n in scope:lines.append(q+n+' = '+text+';')
        else:lines.append(q+'let '+n+': '+ty(rt)+' = '+text+';');scope.add(n)
       else:need(a.get('op')=='end'and d['returns']==rt,'exact typed reducer return');lines.append(q+'return '+text+';')
       continue
      need(method in ('map','filter')and ident(name)and types.get(snap)==vt and types.get(idx)=='i64'and types.get(res)==rt and types.get(item)==vt['list']and i+3<len(xs)and xs[i]==B(idx,K(0))and xs[i+1]==B(res,{'op':'list','items':[]}),'exact original array method initial state')
      source=expr(x['value'],vt);y=xs[i+2];i+=3;b=y.get('body',[]);need(y.get('op')=='activate'and y.get('mode')=='keep'and y.get('cond')==P('lt',R(idx),P('len',R(snap)))and y.get('else')==[]and len(b)==3 and b[0]==B(item,P('get',R(snap),R(idx)))and b[-1]==B(idx,P('add',R(idx),K(1))),'exact readonly array method traversal')
      a=b[1];need(item not in array_alias,'no nested callback projection alias');array_alias[item]=name
      try:
       if method=='filter':
        need(rt==vt and a.get('op')=='activate'and a.get('mode')=='once'and a.get('else')==[]and a.get('body')==[B(res,P('append',R(res),R(item)))],'exact filter predicate/selected-item append')
        callback=expr(a['cond'],'bool')
       else:
        need(a.get('op')=='bind'and a.get('target')==res,'exact map result update');v=a['value'];need(v.get('op')=='prim'and v.get('name')=='append'and len(v.get('args',[]))==2 and v['args'][0]==R(res),'exact map append mechanics')
        callback=expr(v['args'][1],rt['list'])
      finally:array_alias.pop(item,None)
      # Parenthesize callback expression, including object literals.
      ret=rt['list']if method=='map'else'bool';text='('+source+').'+method+'(('+name+': '+ty(vt['list'])+'): '+ty(ret)+' => ('+callback+'))'
      a=xs[i];i+=1;need(a.get('value')==R(res),'exact current array method output consumption')
      if a.get('op')=='bind':
       n=a['target'];need(types.get(n)==rt and ident(n),'exact typed result local')
       if n in scope:lines.append(q+n+' = '+text+';')
       else:lines.append(q+'let '+n+': '+ty(rt)+' = '+text+';');scope.add(n)
      else:need(a.get('op')=='end'and d['returns']==rt,'exact typed return result');lines.append(q+'return '+text+';')
      continue
     if x['op']=='bind'and x['target']in loops:
      z=loops[x['target']];snap=z['snapshot'];idx=z['index'];item=z['item'];vt=z['type']
      need(types.get(snap)==vt and types.get(idx)=='i64'and types.get(item)==vt['list'] and i+1<len(xs)and xs[i]==B(idx,K(0)),'exact original for-of item/array and index bind')
      y=xs[i+1];i+=2;b=y.get('body',[])
      need(y.get('op')=='activate'and y.get('mode')=='keep'and y.get('cond')==P('lt',R(idx),P('len',R(snap)))and y.get('else')==[]and len(b)>=3 and b[0]==B(item,P('get',R(snap),R(idx)))and b[-1]==B(idx,P('add',R(idx),K(1))),'exact original for-of traversal mechanics; changed iterator cannot be projected as original TS')
      need(ident(item),'ordinary original iteration variable');lines.append(q+'for (const '+item+' of '+expr(x['value'],vt)+') {');lines+=stmts(b[1:-1],scope|{item},indent+1);lines.append(q+'}');continue
     if x['op']=='bind':
      n=x['target'];need(n in types and ident(n),'original local types');v=expr(x['value'],types[n])
      if n in scope:lines.append(q+n+' = '+v+';')
      else:lines.append(q+'let '+n+': '+ty(types[n])+' = '+v+';');scope.add(n)
     elif x['op']=='end':need(set(x)=={'op','value'},'ordinary return only');lines.append(q+'return '+expr(x['value'],d['returns'])+';')
     elif x['op']=='match':
      need(x['value'].get('op')=='ref','exact original discriminant selector');sel=x['value']['id'];matches=[p for p in g['patterns']if p['selector']==sel and {v['tag']for v in p['variants']}==set(x['cases'])];need(len(matches)==1,'exact original exhaustive cases');lines.append(q+'switch ('+sel+'.kind) {')
      for p in matches[0]['variants']:
       a=x['cases'][p['tag']];need(a.get('bind')==p['id']and a['body']and a['body'][-1]['op']=='end','exact original case binder/terminal return');lines.append(q+'    case '+json.dumps(p['kind'])+': {');lines+=stmts(a['body'],scope,indent+2);lines.append(q+'    }')
      lines.append(q+'}')
     else:
      mode=x['mode'];need(mode in ('once','keep')and not(mode=='keep'and x.get('else')),'ordinary if/while control only')
      lines.append(q+('if'if mode=='once'else'while')+' ('+expr(x['cond'],'bool')+') {');lines+=stmts(x['body'],scope,indent+1);lines.append(q+'}')
      if x.get('else'):lines[-1]+=' else {';lines+=stmts(x['else'],scope,indent+1);lines.append(q+'}')
    return lines
   args=', '.join(x+': '+ty(d['params'][x])for x in g['param_order']);body.append(('export 'if g['exported'] else '')+'function '+g['name']+'('+args+'): '+ty(d['returns'])+' {\n'+'\n'.join(stmts(d['body'],d['params']))+'\n}')
  sources=['import { add, sub, mul, div, mod } from "./bind_i64.mjs";','import { len, at, append } from "./bind_value.mjs";']
  for mf,n in sorted(sumimports):sources.append('import type { '+n+' } from "./'+mf[:-4]+'.mjs";')
  for (mf,n),v in sorted(imports.items()):sources.append('import { '+n+' as '+v+' } from "./'+mf[:-4]+'.mjs";')
  out[m]=('\n'.join(sources)+'\n\n'+'\n\n'.join(body)+'\n').encode()
 return out
