"""Opt-in independently authored finite direct-context goal.
Not a language profile, evaluator entry, new authority, or inferred target."""
import copy
from experiments.object_view import need,sha,canon
SCHEMA='bind.direct-context-selector-v1'
REL={'same_direct_parent','different_direct_parent','same_direct_parent_before'}
def ident(x):return type(x)is str and 0<len(x.encode('utf8'))<=512 and '\0'not in x
def exact(x,keys):need(type(x)is dict and set(x)==set(keys),'E_SCHEMA','exact direct-context target fields')
def marker(doc):
 if type(doc)is not dict:return False
 ch=doc.get('channels');cs=doc.get('cases');edges=doc.get('edges')
 return (type(ch)is list and any(type(c)is dict and type(c.get('runtime_leaf'))is dict and c['runtime_leaf'].get('schema')==SCHEMA for c in ch)
         or type(edges)is list and any(type(x)is dict and type(x.get('kind'))is str and x['kind']in REL for x in edges)
         or type(cs)is list and any(type(c)is dict and type(c.get('edges'))is list and any(type(e)is dict and type(e.get('kind'))is str and e['kind']in REL for e in c['edges'])for c in cs))
def typ(t,d=0):
 if d>8:return False
 if type(t)is str:return t in ('i64','bool','text','unit')
 return type(t)is dict and set(t)=={'record'}and type(t['record'])is dict and len(t['record'])<=16 and all(ident(k)and typ(v,d+1)for k,v in t['record'].items())
def typed(v,t,d=0):
 if d>8:return False
 if type(t)is str:
  return type(v)is int and -(1<<63)<=v<1<<63 if t=='i64'else type(v)is bool if t=='bool'else type(v)is str and len(v.encode())<=4096 if t=='text'else v is None if t=='unit'else False
 return type(v)is dict and set(v)==set(t['record'])and all(typed(v[k],z,d+1)for k,z in t['record'].items())
def anchor(a):
 exact(a,('caller','callee','node_id','source_path','pc','ordered_ports'))
 need(all(ident(a[k])for k in ('caller','callee','node_id','source_path'))and a['node_id'].startswith('N')and bool(a['node_id'][1:])and all(c in '0123456789'for c in a['node_id'][1:])and a['source_path'].startswith('$/defs/'+a['caller']+'/')and type(a['pc'])is int and 0<=a['pc']<1<<31,'E_SCHEMA','exact static direct callsite anchor')
 p=a['ordered_ports'];need(type(p)is list and len(p)<=16,'E_RESOURCE','bounded ordered call ports')
 for z in p:
  exact(z,('port_id','abi_name','slot','type'));need(ident(z['port_id'])and ident(z['abi_name'])and type(z['slot'])is int and 0<=z['slot']<16 and typ(z['type']),'E_SCHEMA','exact stable typed direct port')
 for k in ('port_id','abi_name','slot'):need(len({z[k]for z in p})==len(p),'E_SCHEMA','unique static call port')
 need({z['slot']for z in p}==set(range(len(p))),'E_SCHEMA','complete checked port slots')
 return a
def selector(c,root):
 exact(c,('id','role','path','cardinality','role_paths','endpoint','runtime_leaf'))
 need(ident(c['id'])and ident(c['role'])and c['path']==['runtime',c['id']]and c['role_paths']==[]and c['cardinality']in ('one','sequence'),'E_SCHEMA','explicit closed context channel')
 s=c['runtime_leaf'];need(type(s)is dict and s.get('schema')==SCHEMA,'E_SCOPE','only one direct-context target type; no mixed legacy selectors')
 base={'schema','kind','def_id','value_path','value_type'}
 k=s.get('kind');need(k in ('root_result','activation_input','return_value'),'E_SCHEMA','bounded direct-context selector kind')
 extra={'origin'}if k=='root_result'else {'ancestor_chain','ancestor_mode','site'}|({'port_id','abi_name'}if k=='activation_input'else{'exit'})
 exact(s,base|extra)
 need(ident(s['def_id'])and typ(s['value_type'])and type(s['value_path'])is list and len(s['value_path'])<=8 and all(ident(x)for x in s['value_path']),'E_SCHEMA','bounded explicit concrete value selector')
 if k=='root_result':
  need(s['def_id']==root and s['value_path']==[]and c['endpoint']is None and c['cardinality']=='one','E_SCHEMA','exact complete independent root result')
  signed=s['origin'];exact(signed,('program','transport_source_sha256','checked_ir_sha256','catalog_sha256','root_def_id','original_policy_sha256'))
  pin=signed['program'];exact(pin,('store_id','revision','snapshot_sha256','source_sha256','source_schema'))
  def hexhash(x):return type(x)is str and len(x)==64 and all(z in '0123456789abcdef'for z in x)
  need(ident(pin['store_id'])and type(pin['revision'])is int and pin['revision']>0 and pin['source_schema']=='bind-standard-bundle-v0.1' and all(hexhash(pin[z])for z in ('snapshot_sha256','source_sha256'))and all(hexhash(signed[z])for z in ('transport_source_sha256','checked_ir_sha256','catalog_sha256','original_policy_sha256'))and signed['root_def_id']==root,'E_SCHEMA','explicit stable root signed origin identity')
  return s
 chain=s['ancestor_chain'];need(type(chain)is list and len(chain)<=8 and s['ancestor_mode']in ('direct_parent','descendant'),'E_SCHEMA','bounded rooted direct call chain')
 cur=root;seen={root}
 for a in chain:
  anchor(a);need(a['caller']==cur and a['callee']not in seen,'E_SCOPE','rooted acyclic direct chain');cur=a['callee'];seen.add(cur)
 a=anchor(s['site']);need(a['callee']==s['def_id'] and (s['ancestor_mode']!='direct_parent'or a['caller']==cur),'E_SCHEMA','selected exact direct call under ancestor')
 if k=='activation_input':
  ps=[p for p in a['ordered_ports']if p['port_id']==s['port_id']and p['abi_name']==s['abi_name']]
  need(len(ps)==1 and c['endpoint']=={'def_id':s['def_id'],'kind':'input_port','port_id':s['port_id']},'E_SCHEMA','exact independent stable input PortID/ABI')
  ty=ps[0]['type']
  for f in s['value_path']:
   need(type(ty)is dict and f in ty['record'],'E_SCHEMA','checked concrete field path');ty=ty['record'][f]
  need(ty==s['value_type'],'E_SCHEMA','selected field type must agree with explicit port type')
 else:need(s['exit']=='value'and c['endpoint']=={'def_id':s['def_id'],'kind':'return','exit':'value'},'E_SCHEMA','ordinary direct return exit')
 return s
def validate_common(doc):
 exact(doc,('schema','id','root_def_id','interface','channels','nodes','edges','cases'))
 need(doc['schema']=='bind.target-flow-draft-v1'and ident(doc['id'])and ident(doc['root_def_id'])and doc['interface']is None and doc['edges']==[],'E_SCHEMA','ordinary finite independent target envelope')
 need(type(doc['channels'])is list and 1<=len(doc['channels'])<=16 and type(doc['cases'])is list and 1<=len(doc['cases'])<=8 and len(canon(doc))<=128*1024,'E_RESOURCE','bounded direct-context independent target')
 channels={}
 for c in doc['channels']:
  s=selector(c,doc['root_def_id']);need(c['id']not in channels and all(z['runtime_leaf']!=s for z in channels.values()),'E_SCHEMA','unique selector and channel');channels[c['id']]=c
 need(sum(c['runtime_leaf']['kind']=='root_result'for c in channels.values())==1,'E_SCHEMA','independent complete root value required exactly once')
 nodes={}
 need(type(doc['nodes'])is list and len(doc['nodes'])==len(channels),'E_SCHEMA','one explicit target label per channel')
 for n in doc['nodes']:
  exact(n,('id','kind','role','channel','role_signature'));need(ident(n['id'])and n['id']not in nodes and n['kind']=='output'and ident(n['channel'])and n['channel']in channels and n['role']==channels[n['channel']]['role']and n['role_signature']==[],'E_SCHEMA','exact finite observation label');nodes[n['id']]=n
 need(len({n['channel']for n in nodes.values()})==len(channels),'E_SCHEMA','unique role label per channel')
 inputs=set();ids=set()
 for case in doc['cases']:
  exact(case,('id','input_sha256','observations','edges'));h=case['input_sha256']
  need(ident(case['id'])and case['id']not in ids and type(h)is str and len(h)==64 and all(c in '0123456789abcdef'for c in h)and h not in inputs,'E_SCHEMA','unique independent finite case/input')
  ids.add(case['id']);inputs.add(h);obs=case['observations'];need(type(obs)is dict and set(obs)==set(channels),'E_SCHEMA','every closed channel explicitly expected')
  occ={}
  for cid,rows in obs.items():
   c=channels[cid];need(type(rows)is list and len(rows)<=1 and (c['cardinality']!='one'or len(rows)==1),'E_SCHEMA','explicit finite zero/one occurrence; no ambiguous ordinal')
   for x in rows:
    exact(x,('id','role_id','value','value_sha256'));need(ident(x['id'])and x['id']not in occ and ident(x['role_id'])and x['role_id']in nodes and nodes[x['role_id']]['channel']==cid and typed(x['value'],c['runtime_leaf']['value_type'])and sha(x['value'])==x['value_sha256'],'E_SCHEMA','exact independent typed occurrence')
    occ[x['id']]=c
  edges=case['edges'];need(type(edges)is list and len(edges)<=64,'E_RESOURCE','bounded exact context relations')
  pairs=set();same=[];different=[];order=[]
  for e in edges:
   exact(e,('from','to','kind'));a,b,k=e['from'],e['to'],e['kind'];need(ident(a)and ident(b)and a in occ and b in occ and a!=b and type(k)is str and k in REL and all(occ[x]['runtime_leaf']['kind']!='root_result'for x in (a,b)),'E_SCHEMA','context relation requires two selected distinct direct-call occurrences')
   pair=(a,b,k)if k=='same_direct_parent_before'else (*sorted((a,b)),k)
   need(pair not in pairs,'E_SCHEMA','duplicate context relation');pairs.add(pair)
   if k=='different_direct_parent':different.append((a,b))
   else:same.append((a,b))
   if k=='same_direct_parent_before':order.append((a,b))
  # Equality is transitive; reject contradictions without inventing order.
  groups={i:i for i in occ}
  def rep(i):
   while groups[i]!=i:i=groups[i]
   return i
  for a,b in same:groups[rep(a)]=rep(b)
  need(all(rep(a)!=rep(b)for a,b in different),'E_SCHEMA','contradictory same/different direct parent')
  adj={i:[]for i in occ}
  for a,b in order:adj[a].append(b)
  marks={}
  def visit(i):
   need(marks.get(i)!=1,'E_SCHEMA','strict parent order cycle')
   if marks.get(i)==2:return
   marks[i]=1
   for j in adj[i]:visit(j)
   marks[i]=2
  for i in occ:visit(i)
 return doc
def install(original_validate):
 def validate(doc):
  validate_common(doc)
  structural=copy.deepcopy(doc)
  for c in structural['channels']:c.pop('runtime_leaf')
  for case in structural['cases']:
   for e in case['edges']:e['kind']='observed_order'
  original_validate(structural)
  return doc
 return validate
def target_text(payload):
 validate_common(payload)
 lines=['独立直接父上下文目标（仅目标文字；未观察、未推断实际满足）','目标 '+payload['id']+' / '+payload['root_def_id']]
 for c in payload['channels']:lines.append('通道 '+c['id']+' '+canon(c['runtime_leaf']).decode())
 for case in payload['cases']:
  lines.append('案例 '+case['id']+'  输入SHA '+case['input_sha256'])
  for cid,obs in case['observations'].items():
   lines.append('  '+cid+': '+canon(obs).decode())
  for e in case['edges']:lines.append('  '+e['kind']+' ('+e['from']+', '+e['to']+')')
 return '\n'.join(lines)+'\n'
def score_relation(kind,a,b):
 """Pure projection only, requires already validated complete actual endpoints
 from the same trusted source/IR lifecycle; never a user-supplied proof route."""
 need(kind in REL,'E_SCOPE','supported direct-context relation')
 if not a or not b or a.get('complete')is not True or b.get('complete')is not True:return 'UNKNOWN'
 if a.get('stream')is None or a.get('stream')!=b.get('stream')or type(a.get('parent_context'))is not int or type(b.get('parent_context'))is not int or type(a.get('seq'))is not int or type(b.get('seq'))is not int or min(a['parent_context'],b['parent_context'],a['seq'],b['seq'])<=0 or a['seq']==b['seq']:return 'UNKNOWN'
 eq=a['parent_context']==b['parent_context']
 return 'MATCH' if (eq if kind=='same_direct_parent'else not eq if kind=='different_direct_parent'else eq and a['seq']<b['seq'])else 'CONFLICT'
def bind_catalog(payload,snapshot,ir):
 """Pure static binding, NOT current authority authentication. Future trusted
 ordinary route must supply exact original current checked snapshot and IR."""
 if payload is not None:validate_common(payload)
 source=snapshot['source'];gate=snapshot['gate'];registry=snapshot['relation_report']['identity_registry']
 need(source['types']=={}and source['role_scope']==[]and gate['program_sha']==sha(source)and gate['checked']['checked_ir_sha256']==sha(ir)and ir['schema']==1 and ir['imports']==[],'E_SCOPE','only exact checked role-free pure ordinary schema1')
 need(type(ir['functions'])is list and 1<=len(ir['functions'])<=128,'E_RESOURCE','bounded checked definitions')
 fns={}
 for i,f in enumerate(ir['functions']):
  need(f['index']==i and f['id']not in fns and f['effect_mask']==0 and f['may_pause']is False and f['requires_atomic']is False and f['type_params']==[]and f['exits']==['value']and typ(f['returns'])and all(typ(q['type'])for q in f['ports']),'E_SCOPE','pure concrete direct functions only')
  fns[f['id']]=f
 root=ir['functions'][ir['entry']]['id'];need(payload is None or root==payload['root_def_id'],'E_SCOPE','exact selected checked root')
 defs={}
 for p in source['packages']:
  # Exact original standard_direct_large.defs_raw package and module forms.
  pref=p['id']+'@'+p['version']+'::'
  for table in [p.get('defs',{}),*[m.get('defs',{})for m in p.get('modules',{}).values()]]:
   for n,x in table.items():
    k=pref+n;need(k not in defs,'E_SCHEMA','unique direct definition');defs[k]=x
 need(set(fns)<=set(defs),'E_SCHEMA','checked definitions exist in exact source')
 def path_text(f,p):return '$/defs/'+f+'/'+('/'.join(str(x).replace('~','~0').replace('/','~1')for x in p))
 anchors={};graph={k:[]for k in fns}
 for f in fns.values():
  for ins in f['code']:
   need(ins['op']not in ('invoke','closure','make_closure'),'E_SCOPE','direct call context only')
   if ins['op']!='call':continue
   target=ir['functions'][ins['a']]
   candidates=[(n,z)for n,z in registry['live'].items()if z['kind']=='expr'and z['definition_id']==f['id']and path_text(f['id'],z['path'])==ins['path']]
   need(len(candidates)==1,'E_SCOPE','exact unique stable call node')
   nid,loc=candidates[0];node=defs[f['id']]
   for k in loc['path']:node=node[k]
   need(node['op']=='call'and node['target']==target['id']and len(node['args'])==len(ins['edges'])==len(target['ports']),'E_SCOPE','exact ordered direct static call')
   ports=[]
   for arg,j in zip(node['args'],ins['edges']):
    pid=arg['port_id'];q=defs[target['id']]['ports'][pid];cp=target['ports'][j]
    need(q['abi_name']==cp['id']and q['type']==cp['type']and cp['slot']==j,'E_SCOPE','exact target stable PortID/check ABI/slot/type')
    ports.append({'port_id':pid,'abi_name':cp['id'],'slot':j,'type':cp['type']})
   a={'caller':f['id'],'callee':target['id'],'node_id':nid,'source_path':ins['path'],'pc':ins['pc'],'ordered_ports':ports};anchor(a)
   need(nid not in anchors,'E_SCOPE','unique checked callsite NodeID');need(len(anchors)<256,'E_RESOURCE','bounded checked direct-call catalog (256 anchors)');anchors[nid]=a;graph[f['id']].append(target['id'])
 marks={}
 def visit(f):
  need(marks.get(f)!=1,'E_SCOPE','recursive call scope not admitted')
  if marks.get(f)==2:return
  marks[f]=1
  for z in graph[f]:visit(z)
  marks[f]=2
 visit(root);need(set(marks)==set(fns),'E_SCOPE','only checked reachable direct functions')
 def reachable(a,b):
  seen=set();todo=[a]
  while todo:
   x=todo.pop()
   if x==b:return True
   if x not in seen:seen.add(x);todo+=graph[x]
  return False
 public_catalog={'root_def_id':root,'source_sha256':sha(source),'checked_ir_sha256':sha(ir),'anchors':anchors,'inputs':fns[root]['ports'],'returns':fns[root]['returns'],'status':'STATIC_ONLY_NOT_ACTUAL_NOT_APPROVAL'}
 need(len(canon(public_catalog))+1<=128*1024,'E_RESOURCE','bounded complete serialized direct-context catalog')
 if payload is None:return public_catalog
 need(signed_origin(payload)==origin_identity(snapshot,public_catalog),'E_PIN','whole independent target names exact actual current static signed origin')
 for ch in payload['channels']:
  s=ch['runtime_leaf'];k=s['kind']
  if k!='root_result':
   cur=root
   for a in s['ancestor_chain']+[s['site']]:
    need(anchors.get(a['node_id'])==a,'E_SCOPE','selected stable anchor does not exactly match checked catalog')
   for a in s['ancestor_chain']:cur=a['callee']
   need(reachable(cur,s['site']['caller']),'E_SCOPE','selected site unreachable from explicit ancestor in static direct graph')
  if k in ('root_result','return_value'):
   ty=fns[s['def_id']]['returns']
   for field in s['value_path']:
    need(type(ty)is dict and field in ty['record'],'E_SCOPE','exact return value field type');ty=ty['record'][field]
   need(ty==s['value_type'],'E_SCOPE','exact actual checked return type')
 return {**public_catalog,'document_sha256':sha(payload)}
def align_validated_lifecycle(payload,catalog,args,acts,ret,decode,missing,stream):
 """Internal pure scorer, no public actual entry. Caller MUST have genuinely
 obtained and matched exact source/IR full traces and validated lifecycle
 using sealed original observer; these arguments alone are not evidence."""
 validate_common(payload)
 need(catalog['document_sha256']==sha(payload)and catalog['root_def_id']==payload['root_def_id'],'E_SCOPE','same exact bound static target')
 cases=[c for c in payload['cases']if c['input_sha256']==sha(args)]
 if len(cases)!=1:return {'status':'UNKNOWN','reason':'missing unique independent target input'}
 case=cases[0];rows={};mapped={}
 roots=[a for a in acts.values()if a['parent_context']is None and a['definition']==payload['root_def_id']]
 if len(roots)!=1:return {'status':'UNKNOWN','reason':'missing exact unique actual root'}
 root=roots[0]
 def child_matches(a,site):
  return a['definition']==site['callee']and a.get('callsite')=={'definition':site['caller'],'path':site['source_path'],'pc':site['pc'],'kind':'call'}
 def inside(a,ancestor,mode):
  parent=a['parent_context']
  if mode=='direct_parent':return parent==ancestor['context']
  seen=set()
  while parent is not None:
   if parent==ancestor['context']:return True
   if parent not in acts or parent in seen:return None
   seen.add(parent);parent=acts[parent]['parent_context']
  return False
 for c in payload['channels']:
  s=c['runtime_leaf'];cid=c['id'];expected=case['observations'][cid];k=s['kind'];a=root
  need(k=='root_result'or all(catalog['anchors'].get(site['node_id'])==site for site in s['ancestor_chain']+[s['site']]),'E_SCOPE','exact checked catalog selectors')
  if k!='root_result':
   for site in s['ancestor_chain']:
    matches=[x for x in acts.values()if child_matches(x,site)and x['parent_context']==a['context']]
    if len(matches)!=1:a=None;break
    a=matches[0]
  if a is None:rows[cid]={'status':'UNKNOWN','reason':'missing or ambiguous dynamic ancestor'};continue
  if k=='root_result':obs=[root]
  else:
   possible=[(x,inside(x,a,s['ancestor_mode']))for x in acts.values()if child_matches(x,s['site'])]
   if any(z is None for x,z in possible):rows[cid]={'status':'UNKNOWN','reason':'incomplete actual ancestry'};continue
   obs=[x for x,z in possible if z]
  if len(obs)>1:rows[cid]={'status':'UNKNOWN','reason':'ambiguous actual occurrence; no ordinal guessed'};continue
  if len(obs)!=len(expected):rows[cid]={'status':'CONFLICT','reason':'exact complete channel occurrence count differs'};continue
  if not obs:rows[cid]={'status':'MATCH','reason':'complete absent selected occurrence; no identity witness'};continue
  e=obs[0]if k=='activation_input'else ret.get(obs[0]['context'])
  if e is None:rows[cid]={'status':'UNKNOWN','reason':'missing exact return'};continue
  v=decode(e['inputs'].get(s['abi_name']))if k=='activation_input'else decode(e.get('value'))
  for field in s['value_path']:
   if type(v)is not dict or field not in v:v=missing;break
   v=v[field]
  if v is missing or not typed(v,s['value_type']):rows[cid]={'status':'UNKNOWN','reason':'missing complete typed value projection'};continue
  st='MATCH'if canon(v)==canon(expected[0]['value'])else'CONFLICT'
  rows[cid]={'status':st,'actual':v,'expected':expected[0]['value'],'context':e['context'],'parent_context':e['parent_context'],'seq':e['seq']}
  if st=='MATCH':mapped[expected[0]['id']]={'complete':True,'stream':stream,'seq':e['seq'],'parent_context':e['parent_context']}
 rel=[{**x,'status':score_relation(x['kind'],mapped.get(x['from']),mapped.get(x['to']))}for x in case['edges']]
 status=[x['status']for x in list(rows.values())+rel]
 return {'status':'CONFLICT'if 'CONFLICT'in status else'UNKNOWN'if 'UNKNOWN'in status else'MATCH','channels':rows,'relations':rel,'case_id':case['id'],'scope':'pure finite score, only trusted original complete validated actual lifecycle may supply its endpoints'}

def signed_origin(payload):
 # Kept under the root selector so original approved projection keeps the
 # exact bytes as well as the HMAC-signed original draft hash.
 return next(c['runtime_leaf']['origin']for c in payload['channels']if c['runtime_leaf']['kind']=='root_result')
def origin_identity(snapshot,catalog):
 source=snapshot['source'];g=snapshot['gate']
 pin={'store_id':snapshot['store_id'],'revision':snapshot['revision'],'snapshot_sha256':sha(snapshot),'source_sha256':sha(source),'source_schema':source['schema']}
 need(catalog['source_sha256']==pin['source_sha256']==g['program_sha']and catalog['checked_ir_sha256']==g['checked']['checked_ir_sha256']and catalog['root_def_id']==g['checked']['entry'],'E_PIN','actual static catalog exact current checked origin')
 return {'program':pin,'transport_source_sha256':g['transport_source_sha256'],'checked_ir_sha256':catalog['checked_ir_sha256'],'catalog_sha256':sha(catalog),'root_def_id':catalog['root_def_id'],'original_policy_sha256':g['spec_sha']}
