"""Compact reversible projection of existing ordinary Bind objects.
Python ast is a syntax reader only: never executes Python or implies Python
arithmetic/iteration/evaluation semantics. Pinned JSON object remains authority.
"""
from __future__ import annotations
import ast,copy,hashlib,json,keyword,re
class TextRefusal(Exception):
 def __init__(self,code,msg):self.code=code;super().__init__(msg)
def need(ok,code,msg):
 if not ok:raise TextRefusal(code,msg)
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def sha(x):return hashlib.sha256(canon(x)).hexdigest()
def eq(a,b):return canon(a)==canon(b)
def exact(x,keys,optional=()):
 need(isinstance(x,dict) and set(keys)<=set(x)<=set(keys)|set(optional),'E_UNSUPPORTED','unmapped object fields')
BIN={'add':'+','sub':'-','mul':'*','eq':'==','ne':'!=','lt':'<','le':'<=','gt':'>','ge':'>=','and':'and','or':'or'}
ABIN={ast.Add:'add',ast.Sub:'sub',ast.Mult:'mul'}
ACMP={ast.Eq:'eq',ast.NotEq:'ne',ast.Lt:'lt',ast.LtE:'le',ast.Gt:'gt',ast.GtE:'ge'}
PRIMS={'div','mod','get','put','has','keys','len','append','remove','drop_key','concat','slice','i64_text','text_i64','text_bytes','bytes_text','json_text','text_json','join_text','is_bool','is_record','is_list','is_i64','is_text','is_unit','is_ref','select'}
HELPERS={'literal','typed_record','int_bits','typed_op','variant','primitive','unbind','Type','list','map'}|PRIMS
RESERVED=HELPERS|set(keyword.kwlist)|{'True','False','None'}
def json_literal(x):
 if type(x) in (int,str,bool) or x is None:return x
 if isinstance(x,list):return [json_literal(v) for v in x]
 if isinstance(x,dict):need(all(type(k)is str for k in x),'E_TEXT','literal object requires string keys');return {k:json_literal(v) for k,v in x.items()}
 raise TextRefusal('E_TEXT','only JSON literals admitted')
def literal(n):
 # AST literal reader, not eval; explicitly reject duplicate dictionary keys.
 if isinstance(n,ast.Constant):return json_literal(n.value)
 if isinstance(n,ast.UnaryOp) and isinstance(n.op,ast.USub) and isinstance(n.operand,ast.Constant) and type(n.operand.value)is int:return -n.operand.value
 if isinstance(n,ast.List):return [literal(x) for x in n.elts]
 if isinstance(n,ast.Dict):
  d={}
  for k,v in zip(n.keys,n.values):
   need(k is not None,'E_TEXT','literal unpacking prohibited');key=literal(k);need(type(key)is str and key not in d,'E_TEXT','duplicate/nonstring literal key');d[key]=literal(v)
  return d
 raise TextRefusal('E_TEXT','JSON literal expected, not executable expression')
def lit(x):return repr(json_literal(x))
def aliases(ids,reserved=()):
 used=set(RESERVED)|set(reserved);out={}
 for id in sorted(ids):
  need(isinstance(id,str) and bool(id),'E_REFERENCE','invalid stable identifier')
  a=re.sub('[^A-Za-z0-9_]','_',id)
  if not a or not re.match('[A-Za-z_]',a) or a.startswith('__'):a='b_'+a.lstrip('_')
  if a in used:a+='_'+hashlib.sha256(id.encode()).hexdigest()[:8]
  need(a not in used and a.isidentifier() and not keyword.iskeyword(a),'E_ID','projection alias collision');used.add(a);out[id]=a
 return out
def type_text(t):
 if isinstance(t,str) and t.isidentifier() and not keyword.iskeyword(t):return t
 if isinstance(t,dict) and set(t)=={'list'}:return 'list['+type_text(t['list'])+']'
 if isinstance(t,dict) and set(t)=={'map'}:return 'map['+type_text(t['map'])+']'
 return 'Type('+lit(t)+')'
def walk_ids(x,out):
 if isinstance(x,list):
  for z in x:walk_ids(z,out)
 elif isinstance(x,dict):
  op=x.get('op')
  if op=='const':return
  if op=='ref':out.add(x['id'])
  if op=='bind':out.add(x['target'])
  if op=='match' and isinstance(x.get('cases'),dict):
   for c in x['cases'].values():
    if isinstance(c,dict) and isinstance(c.get('bind'),str):out.add(c['bind'])
  for z in x.values():walk_ids(z,out)
class Projection:
 def __init__(self,source):
  exact(source,('schema','entry','defs'),('constraints',))
  need(type(source['schema']) is int and source['schema']==1 and isinstance(source['defs'],dict) and source['entry'] in source['defs'],'E_UNSUPPORTED','initial projection admits closed ordinary flat schema1 only')
  self.source=source;self.defs=source['defs'];self.fa=aliases(self.defs);self.af={v:k for k,v in self.fa.items()};self.locals={};self.revlocals={}
  for k,d in self.defs.items():
   # Typed exit table is the only return fact; legacy return declarations unchanged.
   if isinstance(d.get('exits'),dict):
    exact(d,('params','exits','body'),('type_params',));need(len(d['exits'])>=2 and all(isinstance(k,str) for k in d['exits']),'E_TEXT','typed exit case table')
   else:exact(d,('params','returns','body'),('type_params','exits'))
   need(isinstance(d['params'],dict) and isinstance(d['body'],list),'E_TEXT','definition shape')
   names=set(d['params']);walk_ids(d['body'],names);local=aliases(names,self.fa.values())
   self.locals[k]=local;self.revlocals[k]={v:id for id,v in local.items()}
 def header(self,k):
  d=self.defs[k];a=self.locals[k];params=', '.join(a[p]+': '+type_text(t) for p,t in sorted(d['params'].items()))
  t='Exits('+lit(d['exits'])+')' if isinstance(d.get('exits'),dict) else type_text(d['returns'])
  return 'def '+self.fa[k]+'('+params+') -> '+t+':'
 def expr(self,k,x):
  need(isinstance(x,dict),'E_TEXT','expression object required');op=x.get('op');a=self.locals[k]
  if op=='const':
   exact(x,('op','value'));v=x['value'];return 'literal('+lit(v)+')' if isinstance(v,(list,dict)) else lit(v)
  if op=='ref':exact(x,('op','id'));need(x['id'] in a,'E_REFERENCE','local identity not found');return a[x['id']]
  if op=='list':exact(x,('op','items'));return '['+', '.join(self.expr(k,v) for v in x['items'])+']'
  if op=='record':
   exact(x,('op','fields'),('type',));r='{'+', '.join(lit(p)+': '+self.expr(k,v) for p,v in sorted(x['fields'].items()))+'}'
   return 'typed_record('+lit(x['type'])+', '+r+')' if 'type' in x else r
  if op=='call':
   exact(x,('op','target','args'));t=x['target'];need(isinstance(t,str) and t in self.defs,'E_REFERENCE','closed stable call target required')
   edges=[]
   for e in x['args']:
    exact(e,('port','value'));p=e['port'];need(p in self.defs[t]['params'],'E_PORT','stable call destination missing')
    edges.append(self.locals[t][p]+'='+self.expr(k,e['value']))
   return self.fa[t]+'('+', '.join(edges)+')'
  if op=='prim':
   exact(x,('op','name','args'));n=x['name'];z=[self.expr(k,v) for v in x['args']]
   if n in BIN and len(z)==2:return '('+z[0]+' '+BIN[n]+' '+z[1]+')'
   if n=='not' and len(z)==1:return '(not '+z[0]+')'
   if n in PRIMS:return n+'('+', '.join(z)+')'
   return 'primitive('+', '.join([lit(n),*z])+')'
  if op=='const_int':exact(x,('op','type','bits_hex'));return 'int_bits('+lit(x['type'])+', '+lit(x['bits_hex'])+')'
  if op=='cast_int':exact(x,('op','to','mode','value'));return 'typed_op('+', '.join([lit(op),lit(x['to']),lit(x['mode']),self.expr(k,x['value'])])+')'
  if op in ('int_binary','bit_binary','bit_unary','int_compare','shift'):
   opt=('overflow',) if op=='int_binary' else ('count_policy',) if op=='shift' else ()
   exact(x,('op','operator','args',*opt));return 'typed_op('+', '.join([lit(op),lit(x['operator']),*(lit(x[o]) for o in opt),*(self.expr(k,v) for v in x['args'])])+')'
  if op=='variant':
   exact(x,('op','type','case','value'));return 'variant('+', '.join([lit(x['type']),lit(x['case']),self.expr(k,x['value'])])+')'
  raise TextRefusal('E_UNSUPPORTED','unmapped expression operation '+str(op))
 def block(self,k,body,depth=1):
  z=[];pad='    '*depth
  if not body:return [pad+'pass']
  for s in body:
   op=s.get('op')
   if op=='bind':
    exact(s,('op','target','value'));n=self.locals[k][s['target']]
    z.append(pad+('unbind('+n+')' if s['value'] is None else n+' = '+self.expr(k,s['value'])))
   elif op=='end':
    exact(s,('op','value'),('reason','target'));need(s.get('target','current')=='current','E_UNSUPPORTED','nonlocal return')
    exits=self.defs[k].get('exits');reason=s.get('reason','value')
    if isinstance(exits,dict):
     need(reason in exits,'E_TEXT','unknown typed exit ID');z.append(pad+'return exit_value('+lit(reason)+', '+self.expr(k,s['value'])+')')
    else:
     need(reason=='value','E_UNSUPPORTED','legacy reason return not supported in structural view');z.append(pad+'return '+self.expr(k,s['value']))
   elif op=='activate':
    exact(s,('op','mode','cond','body'),('else',));need(s['mode'] in ('once','keep'),'E_UNSUPPORTED','activation mode')
    z.append(pad+('if ' if s['mode']=='once' else 'while ')+self.expr(k,s['cond'])+':')
    z+=self.block(k,s['body'],depth+1)
    if 'else'in s:z.append(pad+'else:');z+=self.block(k,s['else'],depth+1)
   elif op in ('break','continue'):
    exact(s,('op',));z.append(pad+op)
   elif op=='match':
    exact(s,('op','value','cases'));need(isinstance(s['cases'],dict) and s['cases'],'E_TEXT','match cases required')
    z.append(pad+'match '+self.expr(k,s['value'])+':')
    for case,c in sorted(s['cases'].items()):
     exact(c,('body',),('bind',));binder=self.locals[k][c['bind']] if c.get('bind') is not None else '_'
     z.append(pad+'    case Exit('+lit(case)+', '+binder+'):')
     z+=self.block(k,c['body'],depth+2)
   else:raise TextRefusal('E_UNSUPPORTED','unmapped statement operation '+str(op))
  return z
 def render(self,definition=None):
  need(definition is None or definition in self.defs,'E_REFERENCE','unknown selected DefID')
  selected=[definition] if definition is not None else sorted(self.defs)
  lines=['# Bind structural view v1; NOT Python execution. Authority SHA256 '+sha(self.source),
         '# entry: '+self.source['entry'].replace('\n','\\n').replace('\r','\\r')+'; constraints preserved in authority: '+str(len(self.source.get('constraints',{}))),'']
  for k in selected:
   d=self.defs[k];lines.append('# DefID: '+k.replace('\n','\\n').replace('\r','\\r'))
   if 'type_params'in d:lines.append('# type_params (pinned): '+lit(d['type_params']))
   if 'exits'in d and not isinstance(d['exits'],dict):lines.append('# exits (pinned): '+lit(d['exits']))
   lines.append(self.header(k));lines+=self.block(k,d['body']);lines.append('')
  return '\n'.join(lines)
 def expression(self,k,n):
  rev=self.revlocals[k]
  if isinstance(n,ast.Constant) or isinstance(n,ast.UnaryOp) and isinstance(n.op,ast.USub):
   return {'op':'const','value':literal(n)}
  if isinstance(n,ast.Name):need(n.id in rev,'E_REFERENCE','unknown local alias '+n.id);return {'op':'ref','id':rev[n.id]}
  if isinstance(n,ast.List):return {'op':'list','items':[self.expression(k,v) for v in n.elts]}
  if isinstance(n,ast.Dict):
   fields={}
   for key,v in zip(n.keys,n.values):
    need(key is not None,'E_TEXT','record spread prohibited');p=literal(key);need(type(p)is str and p not in fields,'E_TEXT','duplicate/nonstring field');fields[p]=self.expression(k,v)
   return {'op':'record','fields':fields}
  def prim(name,args):return {'op':'prim','name':name,'args':[self.expression(k,v) for v in args]}
  if isinstance(n,ast.BinOp):need(type(n.op) in ABIN,'E_TEXT','unsupported infix; use explicit Bind primitive');return prim(ABIN[type(n.op)],[n.left,n.right])
  if isinstance(n,ast.Compare):
   need(len(n.ops)==1 and type(n.ops[0]) in ACMP,'E_TEXT','explicit binary comparison only; no chained comparison')
   return prim(ACMP[type(n.ops[0])],[n.left,n.comparators[0]])
  if isinstance(n,ast.BoolOp):
   need(len(n.values)==2 and isinstance(n.op,(ast.And,ast.Or)),'E_TEXT','explicit binary Boolean grouping required')
   return prim('and' if isinstance(n.op,ast.And) else 'or',n.values)
  if isinstance(n,ast.UnaryOp) and isinstance(n.op,ast.Not):return prim('not',[n.operand])
  if isinstance(n,ast.Call):
   need(isinstance(n.func,ast.Name) and all(not isinstance(x,ast.Starred) for x in n.args),'E_TEXT','only named structural calls; no evaluation/dispatch')
   name=n.func.id
   if name in self.af:
    t=self.af[name];ports=self.revlocals[t];need(not n.args,'E_PORT','stable named argument connections only, no guessed position')
    edges=[]
    for e in n.keywords:
     need(e.arg is not None and e.arg in ports and ports[e.arg] in self.defs[t]['params'],'E_PORT','unknown destination port alias')
     edges.append({'port':ports[e.arg],'value':self.expression(k,e.value)})
    actual=[e['port'] for e in edges];need(len(actual)==len(set(actual)) and set(actual)==set(self.defs[t]['params']),'E_PORT','missing/duplicate stable destination port')
    return {'op':'call','target':t,'args':edges}
   need(not n.keywords,'E_TEXT','primitive/helper keyword arguments prohibited')
   a=n.args
   if name in PRIMS:return prim(name,a)
   if name=='primitive':
    need(a,'E_TEXT','primitive name required');q=literal(a[0]);need(type(q)is str,'E_TEXT','primitive name must be text')
    return prim(q,a[1:])
   if name=='literal':
    need(len(a)==1,'E_TEXT','literal requires one JSON value');return {'op':'const','value':literal(a[0])}
   if name=='typed_record':
    need(len(a)==2 and isinstance(a[1],ast.Dict),'E_TEXT','typed record needs descriptor and fields')
    return {**self.expression(k,a[1]),'type':literal(a[0])}
   if name=='int_bits':
    need(len(a)==2,'E_TEXT','typed literal');return {'op':'const_int','type':literal(a[0]),'bits_hex':literal(a[1])}
   if name=='typed_op':
    need(len(a)>=3,'E_TEXT','typed operator');op=literal(a[0])
    if op=='cast_int':need(len(a)==4,'E_TEXT','cast arity');return {'op':op,'to':literal(a[1]),'mode':literal(a[2]),'value':self.expression(k,a[3])}
    need(op in ('int_binary','bit_binary','bit_unary','int_compare','shift'),'E_TEXT','unknown typed operation');r={'op':op,'operator':literal(a[1])}
    j=2
    if op in ('int_binary','shift'):r['overflow' if op=='int_binary' else 'count_policy']=literal(a[j]);j+=1
    r['args']=[self.expression(k,v) for v in a[j:]];return r
   if name=='variant':need(len(a)==3,'E_TEXT','variant arity');return {'op':'variant','type':literal(a[0]),'case':literal(a[1]),'value':self.expression(k,a[2])}
   raise TextRefusal('E_REFERENCE','unknown named function or primitive alias '+name)
  raise TextRefusal('E_TEXT','unsupported syntax node '+type(n).__name__+' (never Python execution)')
 def read_block(self,k,rows,old):
  # No statement insertion/deletion in this first writable projection. Exact
  # shape allows restoration of optional source metadata and current anchors.
  if len(rows)==1 and isinstance(rows[0],ast.Pass):
   need(not old,'E_EDIT','pass only denotes previously empty block');return []
  need(len(rows)==len(old),'E_EDIT','statement insertion/deletion requires explicit existing structural edit, not projection v1')
  out=[]
  for n,s in zip(rows,old):
   op=s['op']
   if op=='bind':
    if s['value'] is None:
     need(isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name) and n.value.func.id=='unbind' and len(n.value.args)==1 and not n.value.keywords and isinstance(n.value.args[0],ast.Name) and n.value.args[0].id==self.locals[k][s['target']],'E_EDIT','unbind target/shape must remain stable')
     out.append(copy.deepcopy(s));continue
    need(isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id==self.locals[k][s['target']],'E_EDIT','binding identity/shape changed')
    out.append({**s,'value':self.expression(k,n.value)})
   elif op=='end':
    need(isinstance(n,ast.Return) and n.value is not None,'E_EDIT','return statement shape changed')
    value=n.value
    if isinstance(self.defs[k].get('exits'),dict):
     need(isinstance(value,ast.Call) and isinstance(value.func,ast.Name) and value.func.id=='exit_value' and len(value.args)==2 and not value.keywords and literal(value.args[0])==s.get('reason','value'),'E_EDIT','typed exit identity changed; edit graph explicitly')
     value=value.args[1]
    out.append({**s,'value':self.expression(k,value)})
   elif op=='activate':
    cls=ast.If if s['mode']=='once' else ast.While
    need(isinstance(n,cls) and bool(n.orelse)==('else'in s),'E_EDIT','condition/loop mode or else shape changed')
    d={**s,'cond':self.expression(k,n.test),'body':self.read_block(k,n.body,s['body'])}
    if 'else'in s:d['else']=self.read_block(k,n.orelse,s['else'])
    out.append(d)
   elif op in ('break','continue'):
    need(isinstance(n,ast.Break if op=='break' else ast.Continue),'E_EDIT','loop transfer changed');out.append(copy.deepcopy(s))
   elif op=='match':
    need(isinstance(n,ast.Match) and len(n.cases)==len(s['cases']),'E_EDIT','match case set changed; use explicit graph edit')
    cases={}
    for (case,c),arm in zip(sorted(s['cases'].items()),n.cases):
     pat=arm.pattern
     need(arm.guard is None and isinstance(pat,ast.MatchClass) and isinstance(pat.cls,ast.Name) and pat.cls.id=='Exit' and len(pat.patterns)==2 and not pat.kwd_attrs and not pat.kwd_patterns and isinstance(pat.patterns[0],ast.MatchValue) and literal(pat.patterns[0].value)==case and isinstance(pat.patterns[1],ast.MatchAs) and pat.patterns[1].pattern is None and pat.patterns[1].name==(self.locals[k][c['bind']] if c.get('bind') is not None else None),'E_EDIT','case identity/binding/order changed; use explicit graph edit')
     cases[case]={**c,'body':self.read_block(k,arm.body,c['body'])}
    out.append({**s,'value':self.expression(k,n.subject),'cases':cases})
   else:raise TextRefusal('E_UNSUPPORTED','unmapped statement')
  return out
 def decode(self,text,definition=None):
  need(len(text.encode())<=4*1024*1024,'E_RESOURCE','text view exceeds limit')
  try:tree=ast.parse(text)
  except (SyntaxError,ValueError,RecursionError) as e:raise TextRefusal('E_TEXT','invalid structural view syntax: '+str(e)) from e
  need(sum(1 for _ in ast.walk(tree))<=200000,'E_RESOURCE','view AST node bound');wanted={definition} if definition is not None else set(self.defs);seen=set();result=copy.deepcopy(self.source)
  for node in tree.body:
   need(isinstance(node,ast.FunctionDef) and node.name in self.af,'E_TEXT','only existing named definition views; no imports or code execution')
   k=self.af[node.name];need(k in wanted and k not in seen,'E_REFERENCE','wrong/duplicate selected definition')
   expect=ast.parse(self.header(k)+'\n    pass\n').body[0]
   # Exact immutable signature/header, no changes to DefID/PortID/type/approval.
   need(not node.decorator_list and node.type_comment is None and not getattr(node,'type_params',[]) and ast.dump(node.args)==ast.dump(expect.args) and ast.dump(node.returns)==ast.dump(expect.returns),'E_EDIT','signature changed: explicit stable signature migration required')
   result['defs'][k]['body']=self.read_block(k,node.body,self.defs[k]['body']);seen.add(k)
  need(seen==wanted,'E_REFERENCE','missing selected definition')
  return result
 def delta(self,text,k):
  def advanced(x):
   if isinstance(x,dict):return isinstance(x.get('exits'),dict) or x.get('op') in ('match','break','continue') or any(advanced(v) for v in x.values() if x.get('op')!='const')
   if isinstance(x,list):return any(advanced(v) for v in x)
   return False
  need(not advanced(self.source),'E_SCOPE','typed-exit/match/loop-transfer text is read-only; use original graph authority for edits')
  new=self.decode(text,k);old=self.source;edits=[]
  def expr(o,n,path):
   if eq(o,n):return
   # Recurse only while unambiguous structural identity is unchanged. Shape
   # changes replace the explicitly selected enclosing semantic expression.
   op=o.get('op');same=op==n.get('op') and set(o)==set(n)
   if same and op in ('prim','call','list','record'):
    if op=='prim' and o['name']==n['name'] and len(o['args'])==len(n['args']):
     for i,(a,b) in enumerate(zip(o['args'],n['args'])):expr(a,b,path+['args',i])
     return
    if op=='call' and o['target']==n['target'] and [e['port'] for e in o['args']]==[e['port'] for e in n['args']]:
     for i,(a,b) in enumerate(zip(o['args'],n['args'])):expr(a['value'],b['value'],path+['args',i,'value'])
     return
    if op=='list' and len(o['items'])==len(n['items']):
     for i,(a,b) in enumerate(zip(o['items'],n['items'])):expr(a,b,path+['items',i])
     return
    if op=='record' and set(o['fields'])==set(n['fields']) and eq(o.get('type'),n.get('type')):
     for f in sorted(o['fields']):expr(o['fields'][f],n['fields'][f],path+['fields',f])
     return
   edits.append({'op':'replace_expr','definition_id':k,'relative_path':path,'old_node_sha':sha(o),'value':n})
  def block(a,b,p):
   for i,(o,n) in enumerate(zip(a,b)):
    q=p+[i];op=o['op']
    if op in ('bind','end'):
     if o['value'] is not None:expr(o['value'],n['value'],q+['value'])
    elif op=='activate':
     expr(o['cond'],n['cond'],q+['cond']);block(o['body'],n['body'],q+['body'])
     if 'else'in o:block(o['else'],n['else'],q+['else'])
  block(old['defs'][k]['body'],new['defs'][k]['body'],['body'])
  need(1<=len(edits)<=16,'E_EDIT','no change or exceeds existing 16-expression small commit budget')
  return new,edits[0] if len(edits)==1 else {'op':'semantic_batch','edits':edits}
 def map(self,definition=None,subtree=None):
  if definition is None:ids=sorted(self.defs)
  else:
   ids={definition}
   def find(x):
    if isinstance(x,list):
     for z in x:find(z)
    elif isinstance(x,dict):
     if x.get('op')=='const':return
     if x.get('op')=='call' and isinstance(x.get('target'),str):ids.add(x['target'])
     for z in x.values():find(z)
   find(self.defs[definition]['body'] if subtree is None else subtree);ids=sorted(ids)
  return {self.fa[k]:{'DefID':k,'ports':{self.locals[k][p]:p for p in sorted(self.defs[k]['params'])}} for k in ids}
