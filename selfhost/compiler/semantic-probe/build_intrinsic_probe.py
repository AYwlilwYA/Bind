"""One-time catalog migration from actual frozen compiler tables.
Subsequent compiler execution has ONE Bind catalog definition and one name alias map.
No pending source input accepted; all type/lookup decisions occur in Bind graph.
"""
import json,re,copy,pathlib,hashlib
H=pathlib.Path(__file__).resolve().parent
base=json.loads((H.parent/'master.json').read_text())['defs']
g=json.loads((H/'master_typed.json').read_text());d=g['defs']
# Preserve original independent facts and assert all old views agree before migration.
check=base['check.prim']['body'][4]['value']['args'][0]['value']['value']
low=base['lower.expr']['body'][8]['body'][3]['value']['value']
code=base['instruction']['body'][14]['body'][3]['value']['args'][0]['value']
wave2=json.loads((H.parent/'wave2-drafts/checker_async.json').read_text())['defs']
ss=next(x for x in wave2['check.prim']['body'] if x.get('target')=='sigs')['value']['args'][0]['value']['value']
header=(H.parents[1]/'include/ir.hpp').read_text()
enum=[s.strip() for s in re.search(r'enum class Prim\s*\{([^}]+)\}',header,re.S)[1].split(',')]
fx={'alloc':1,'read':1,'write':1,'context_id':256,'group_new':2,'group_close':2,'group_cancel':2,'now':4,'cell_read':8,'cell_write':16}
# Rule IDs describe actual special dependent type semantics rather than falsely
# advertising signature any as precise. Runtime, static rule dispatch still exist.
rules={
 'eq':'comparable.same','ne':'comparable.same','len':'collection.length','get':'indexed.get',
 'append':'list.append.same','remove':'list.remove','select':'branch.merge','keys':'record.access',
 'has':'record.access','put':'indexed.put.same','drop_key':'record.access','slice':'sequence.slice.same',
 'alloc':'cell.construct','read':'cell.read','write':'cell.write','cell_write':'transaction.write'}
# One canonical descriptor per IR primitive. Arity=length(params), pure-profile
# availability=effect_mask==0. No duplicate arity/allowed fields in source.
rows={}
for name,b in code.items():
 s=ss[name];effect=fx.get(name,0)
 assert b['enum']=='bind::Prim::'+enum[b['index']] and b['argc']==len(s['params'])
 assert b['allowed']==(effect==0),name
 if name in check:
  assert check[name]==s and low[name]=={'name':name,'index':b['index'],'arity':b['argc']},name
 rows[name]={'index':b['index'],'enum':b['enum'],'binary':b['binary'],'params':s['params'],'returns':s['returns'],'effect_mask':effect,'requires_atomic':name=='cell_write','type_rule':rules.get(name,'fixed')}
aliases={name:l['name'] for name,l in low.items() if name!=l['name']}
for a,t in aliases.items():assert check[a]==check[t] and low[a]['index']==rows[t]['index'] and low[a]['arity']==len(rows[t]['params'])
assert len(rows)==len(enum)==49 and len(aliases)==2
c=lambda x:{'op':'const','value':x}
r=lambda x:{'op':'ref','id':x}
p=lambda n,*a:{'op':'prim','name':n,'args':list(a)}
k=lambda n,**a:{'op':'call','target':n,'args':[{'port':key,'value':v} for key,v in a.items()]}
b=lambda target,value:{'op':'bind','target':target,'value':value}
e=lambda v:{'op':'end','value':v}
a=lambda cond,*body:{'op':'activate','mode':'once','cond':cond,'body':list(body)}
G=lambda x,key:p('get',x,c(key))
not_=lambda x:p('not',x)
unit=lambda v:p('is_unit',v)
fxneq=lambda v:p('ne',G(v,'effect_mask'),c(0))
# Descriptor table and aliases are the only semantic name/signature/index/effect
# data copies in executable source. Raw keyed dictionary type not available yet.
d['intrinsic.catalog']={'params':{},'returns':'any','body':[e(c(rows))]}
d['intrinsic.aliases']={'params':{},'returns':'any','body':[e(c(aliases))]}
d['intrinsic.lookup']={'params':{'name':'any','source_aliases':'bool'},'returns':'any','body':[
 a(not_(p('is_text',r('name'))),e(c(None))),b('name0',r('name')),
 a(r('source_aliases'),b('aliases',k('intrinsic.aliases')),a(p('has',r('aliases'),r('name0')),b('name0',p('get',r('aliases'),r('name0'))))),
 b('catalog',k('intrinsic.catalog')),a(not_(p('has',r('catalog'),r('name0'))),e(c(None))),
 e(p('put',p('get',r('catalog'),r('name0')),c('name'),r('name0')))]}
# `lookup` returns absent or descriptor. Guard branches precede field access.
# Reuse prior diagnostics, but their pure-vs-effect distinction derives from row.
def gate(body,bindpos,gatepos,respos,varname):
 old=body[gatepos]; effect_error=copy.deepcopy(old['body'][0]['body'][0]);unknown=copy.deepcopy(old['body'][1] if len(old['body'])>1 else old['body'][0]['else'][0]);
 body[bindpos:respos+1]=[b(varname,k('intrinsic.lookup',name=r('name'),source_aliases=c(True))), a(unit(r(varname)),unknown),a(fxneq(r(varname)),effect_error)]
gate(d['check.prim']['body'],4,5,6,'signature')
# Dependent type-rule dispatch uses descriptor's stable rule ID rather than
# a duplicated name-to-rule list embedded in the checker.
for stmt in d['check.prim']['body']:
 cond=stmt.get('cond',{})
 if cond.get('op')=='call' and cond.get('target')=='check.contains':
  a0,a1=cond['args']
  if a0['value']==c(['eq','ne']):stmt['cond']=p('eq',G(r('signature'),'type_rule'),c('comparable.same'))
  elif a0['value']==c(['keys','has','drop_key']):stmt['cond']=p('eq',G(r('signature'),'type_rule'),c('record.access'))
 elif cond.get('op')=='prim' and cond.get('name')=='eq' and cond['args'][0]==r('name'):
  name=cond['args'][1].get('value')
  if name in rules:stmt['cond']=p('eq',G(r('signature'),'type_rule'),c(rules[name]))
low_body=d['lower.expr']['body'][8]['body'];gate(low_body,3,4,5,'sig')
# Lowerer's arity is derived from named formal signature, not copied integer.
# Codegen uses same catalog, rejects aliases in canonical IR by source_aliases=false.
cb=d['instruction']['body'][14]['body'];oldgate=copy.deepcopy(cb[2]);oldgate['cond']=unit(r('spec'))
cb[2:4]=[b('spec',k('intrinsic.lookup',name=r('name'),source_aliases=c(False))),oldgate]
cb[5]['cond']=fxneq(r('spec'))
# Replace legacy reads of derived catalog fields with their expressions. Scope
# limited to the actual catalog consumers, not unrelated IR rows.
def rewrite(x,var,keys):
 if isinstance(x,list):return [rewrite(y,var,keys) for y in x]
 if not isinstance(x,dict):return x
 for key in keys:
  if x==G(r(var),key):return p('len',G(r(var),'params'))
 return {key:rewrite(val,var,keys) for key,val in x.items()}
d['lower.expr']['body']=rewrite(d['lower.expr']['body'],'sig',['arity'])
d['instruction']['body']=rewrite(d['instruction']['body'],'spec',['argc'])
# Ensure obsolete literal duplicate catalogs and hardcoded effect list removed.
def literal_catalogs(x):
 if isinstance(x,list):return sum((literal_catalogs(y) for y in x),[])
 if not isinstance(x,dict):return []
 return ([len(x['value'])] if x.get('op')=='const' and isinstance(x.get('value'),dict) and 'add'in x['value'] and 'div'in x['value'] else [])+sum((literal_catalogs(y) for y in x.values()),[])
assert literal_catalogs(d)==[49],literal_catalogs(d)
# Machine view is projected from actual catalog constant, never a second semantic
# configuration file. Graph is source of truth for this trial.
def dump(name,obj): (H/name).write_text(json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n')
dump('master_typed_catalog.json',g)
dump('intrinsic-map.json',{'schema':1,'source_sha256':hashlib.sha256((H/'master_typed_catalog.json').read_bytes()).hexdigest(),'canonical':rows,'aliases':aliases,'projection_only':True})
signature_map=json.loads((H/'signature-map.json').read_text());signature_map['source_sha256']=hashlib.sha256((H/'master_typed_catalog.json').read_bytes()).hexdigest();signature_map['signatures']={k:{'ports':v['params'],'returns':v['returns'],'type_params':v.get('type_params',[])} for k,v in d.items()};dump('signature-map-catalog.json',signature_map)
print('canonical descriptors',len(rows),'alias edges',len(aliases),'authoritative literal catalogs',literal_catalogs(d))
