#!/usr/bin/env python3
"""Standalone local graph UI adapter. No SQL/Store mutation; bind CLI owns authority. Optional bounded WAL physical integrity read only."""
import argparse, hashlib, hmac, json, pathlib, re, secrets, stat, subprocess, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
_NOTES_COMPONENT=pathlib.Path(__file__).resolve().parent/'source_local_sticky_notes.py'
if _NOTES_COMPONENT.resolve()!=_NOTES_COMPONENT or hashlib.sha256(_NOTES_COMPONENT.read_bytes()).hexdigest()!='37f1acd2eb735ed83049a38566ac4ac3457a1ddc9ac7f541d41d731e12618ed0':raise RuntimeError('exact sidecar notes component differs')
from source_local_sticky_notes import StickyNotes, StickyNoteError
_CLIPBOARD_COMPONENT=pathlib.Path(__file__).resolve().parent/'source_local_graph_clipboard.py'
if _CLIPBOARD_COMPONENT.resolve()!=_CLIPBOARD_COMPONENT or hashlib.sha256(_CLIPBOARD_COMPONENT.read_bytes()).hexdigest()!='700b44b4a1fedb38da127f43e6f3754b4ace469e9efd624617109428bc4c0b32':raise RuntimeError('exact graph clipboard component differs')
from source_local_graph_clipboard import GraphClipboard, ClipboardError
_FLOW_COMPONENT=pathlib.Path(__file__).resolve().parent/'source_local_flow_panel.py'
if _FLOW_COMPONENT.resolve()!=_FLOW_COMPONENT or hashlib.sha256(_FLOW_COMPONENT.read_bytes()).hexdigest()!='6560579e924f49792de0bcec98dfa0105f802d2d7588e7aa9749f34779379448':raise RuntimeError('exact readonly flow panel component differs')
from source_local_flow_panel import FlowPanel

HERE=pathlib.Path(__file__).resolve().parent
MAX=131072
PIN_FIELDS={'store_id','revision','snapshot_sha256','source_sha256','source_schema'}
DOMAIN={'definitions':('standard-definitions',(),('cursor',)),
 'definition':('standard-definition',('definition_id',),()),
 'ports':('standard-ports',('definition_id',),()),
 'refs':('standard-refs',('definition_id',),()),
 'nodes':('node-list',('definition_id',),('cursor',)),
 'node':('node',('node_id',),()),
 'options':('standard-development-options',('node_id',),()),
 'comparator-options':('standard-edit-options',('node_id',),()),
 'caps':('standard-development-capabilities',(),())}
def j(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def need(ok,msg):
 if not ok:raise ValueError(msg)
def exact(x,required=(),optional=()):
 need(type(x) is dict and set(required)<=set(x)<=set(required)|set(optional),'invalid fields')
def strict_json(b):
 def pairs(xs):
  r={}
  for k,v in xs:
   need(k not in r,'duplicate field');r[k]=v
  return r
 return json.loads(b,object_pairs_hook=pairs,parse_constant=lambda _: (_ for _ in ()).throw(ValueError('invalid number')))
def ident(x):
 need(type(x)is str and 0<len(x)<=512,'invalid identity');return x
def i64(x):
 need(type(x)is str and re.fullmatch(r'-?(0|[1-9][0-9]{0,18})',x),'exact signed decimal required')
 n=int(x);need(-(1<<63)<=n<(1<<63),'i64 overflow');return n
class EngineError(Exception):
 def __init__(self,result):self.result=result

class Session:
 def __init__(self,cli,loc,pin,work,allow,notes_dir=None,allow_note_edit=False,branch_only=False,flow_only=False):
  need(not(branch_only and flow_only),'choose one readonly observation mode')
  need(not(branch_only or flow_only) or (not allow and notes_dir is None and not allow_note_edit),'observation session is strictly read only; do not attach write or note options')
  self.cli=pathlib.Path(cli).resolve(strict=True);self.cli_sha=sha(self.cli.read_bytes())
  self.loc=pathlib.Path(loc).resolve(strict=True);self.pin_file=pathlib.Path(pin).resolve(strict=True)
  self.pin=strict_json(self.pin_file.read_bytes());need(set(self.pin)==PIN_FIELDS,'not exact local Pin')
  self.work=pathlib.Path(work).absolute();self.work.mkdir(mode=0o700,parents=False,exist_ok=False)
  wstat=self.work.stat();self.work_identity=(wstat.st_dev,wstat.st_ino)
  self.seq=0;self.token=secrets.token_urlsafe(32);self.allow=allow;self.halted=False
  self.pending=None;self.ticket=None;self.ticket_expiry=0;self.current_pin_filename=None;self.lock=threading.Lock()
  self.branch_only=branch_only;self.branch_context=None;self.branch_snapshot=None;self.flow_only=flow_only;self.flow_panel=None
  if flow_only:self.flow_panel=FlowPanel(self)
  elif branch_only:
   checked=self.call('check');c=checked['core'];ports=c['ports']
   need(type(c['entry'])is str and type(c['checked_ir_sha256'])is str and type(ports)is list and 1<=len(ports)<=8,'exact current root checked ports required')
   root={p['id']:p['type']for p in ports}
   need(len(root)==len(ports)and all(type(k)is str and v in ('i64','bool')for k,v in root.items()),'branch observer currently requires exact i64/Bool root inputs')
   self.branch_context={'entry':c['entry'],'ports':[{'id':p['id'],'type':p['type']}for p in ports],'checked_ir_sha256':c['checked_ir_sha256'],'returns':c['returns'],'scope':'original current source-local static check; catalog confirms supported branch scope on explicit request'}
  else:self.query({'relation':'standard-development-capabilities'})
  need(not allow_note_edit or notes_dir is not None,'explicit note sidecar required')
  self.notes=StickyNotes(notes_dir,self,allow_note_edit)if notes_dir is not None else None
  self.clipboard=GraphClipboard(self)
  self.site_draft=None
 def fresh(self,prefix,data=None):
  self.seq+=1;p=self.work/(prefix+'-'+str(self.seq)+'.json')
  if data is not None:
   with p.open('xb') as f:f.write(j(data)+b'\n')
  return p
 def call(self,action,req=None,extra=()):
  need(not self.halted,'session stopped; explicit recovery or fresh session required')
  need(sha(self.cli.read_bytes())==self.cli_sha,'CLI changed')
  need(strict_json(self.pin_file.read_bytes())==self.pin,'pinned input changed')
  cmd=[str(self.cli),'project','source-local',action,'--locator',str(self.loc),'--local-pin',str(self.pin_file)]
  if req is not None:
   rp=self.fresh('request',req);cmd+=['--request-file',str(rp)]
   if action=='flow':cmd+=['--request-sha256',sha(rp.read_bytes())]
  cmd+=list(extra)
  try:
   p=subprocess.run(cmd,capture_output=True,timeout=600 if action in ('branch','flow') else 120,check=False)
   out=strict_json(p.stdout)
   need(type(out)is dict,'malformed CLI receipt')
  except Exception:
   if action=='commit':self.halted=True
   raise
  try:self.fresh('receipt',out)
  except Exception:
   if action=='commit':self.halted=True
   raise
  if p.returncode or out.get('ok') is not True:
   if out.get('do_not_retry') or out.get('committed') or out.get('code') in ('E_STALE','E_PIN') or action=='commit' and out.get('code')!='E_VALIDATOR':self.halted=True
   raise EngineError(out)
  if action!='commit':need(out.get('program')==self.pin,'CLI did not confirm exact current Pin')
  return out
 def query(self,req):return self.call('query',req)
 def graph_page(self,body):
  # Read-only projection from two original current-Pin graph queries. Paths are
  # presentation coordinates only, not editing authority or stable identity.
  exact(body,('action','definition_id'),('cursor',))
  f=ident(body['definition_id']);cur=body.get('cursor',0)
  need(type(cur)is int and 0<=cur<=1000000,'invalid cursor')
  nodes=self.query({'relation':'node-list','definition_id':f,'cursor':cur,'max_bytes':12288})
  try:
   d=self.query({'relation':'standard-definition','definition_id':f,'max_bytes':65536})
   source=d['source_object'];need(d['definition_id']==f and type(source)is dict,'exact definition required')
   ports=source['ports'];need(type(ports)is dict,'exact port catalog required')
   detail=True
  except EngineError as e:
   if e.result.get('code')!='E_BUDGET':raise
   # Never broaden to a whole-project read. Large definitions retain exact
   # NodeID/path grouping; individual nodes can still be opened separately.
   source=None;ports={};detail=False
  def at(path):
   x=source
   for key in path:
    if type(x)is list:need(type(key)is int and 0<=key<len(x),'invalid original graph path')
    elif type(x)is dict:need(type(key)is str and key in x,'invalid original graph path')
    else:raise ValueError('invalid original graph path')
    x=x[key]
   return x
  def clip(x):
   return x if len(x)<=96 else x[:93]+'…'
  rows=[]
  for n in nodes['nodes']:
   need(n['definition_id']==f and type(n['path'])is list,'node page owner/path mismatch')
   out={k:n[k]for k in ('node_id','node_sha','kind','path')}
   if detail:
    x=at(n['path'])
    if type(x)is list:out['label']='语句块'
    elif type(x)is dict:
     op=x.get('op')
     out['label']=clip(str(op or n['kind']))
     if op=='prim':out['label']=clip(str(x.get('name',op)))
     if op=='const':out['label']='常量 '+clip(json.dumps(x.get('value'),ensure_ascii=False,separators=(',',':')))
     if op=='ref' and type(x.get('id'))is str:
      ref=x['id'];out['label']='引用 '+clip(ref)
      if ref in ports:
       out['input_port_id']=ref;out['label']='输入 '+clip(str(ports[ref].get('abi_name',ref)))
     if op=='call' and type(x.get('target'))is str:
      out['call_target']=x['target'];out['label']='调用 '+clip(x['target'].split('::')[-1])
     if op=='activate':out['label']='分支/循环 '+clip(str(x.get('mode','')))
     if op=='end':out['label']='结束并返回'
    else:out['label']=clip(str(n['kind']))
    path=n['path']
    if len(path)>=3 and path[-3]=='args' and type(path[-2])is int and path[-1]=='value':
     parent=at(path[:-3]);i=path[-2]
     if type(parent)is dict and parent.get('op')=='call':
      arg=parent['args'][i]
      if type(arg)is dict and type(arg.get('port_id'))is str:out['argument_port_id']=arg['port_id']
   rows.append(out)
  result={'ok':True,'program':self.pin,'definition_id':f,'node_rows':rows,'total':nodes['total'],'next_cursor':nodes['next_cursor'],'semantic_labels_available':detail,'edge_scope':'structural ownership and exact input/call references only; not runtime sequence'}
  need(len(j(result))<=65536,'bounded graph page; use existing nodes query')
  return result
 def call_link(self,body):
  # Read-only cross-definition static link. No profile or write authority.
  exact(body,('action','node_id','expected_owner','expected_target','expected_node_sha'))
  nid=ident(body['node_id']);owner=ident(body['expected_owner']);target=ident(body['expected_target']);fingerprint=ident(body['expected_node_sha'])
  n=self.node(nid);v=n['value']
  need(n['node_id']==nid and n['definition_id']==owner and n['node_sha']==fingerprint,'exact current call identity differs; query again')
  need(n['kind']=='expr' and type(v)is dict and v.get('op')=='call' and v.get('target')==target,'selected exact static call target differs')
  args=v['args'];need(type(args)is list and all(type(a)is dict and set(a)=={'port_id','value'} for a in args),'exact original static argument layout required')
  r=self.query({'relation':'standard-refs','definition_id':target,'max_bytes':65536})
  need(r.get('next_cursor')is None,'full reverse call inventory exceeds bounded query')
  rows=[c for c in r['calls']if c['call_node_id']==nid]
  need(len(rows)==1,'original reverse reference not uniquely confirmed')
  c=rows[0];need(c['owner']==owner and c['old_node_sha']==fingerprint and c['path']==n['path'],'original reverse reference identity differs')
  ports=self.query({'relation':'standard-ports','definition_id':target,'max_bytes':65536})['ports']
  by_port={p['port_identity']:p for p in ports}
  edges=c['evaluation_edges'];arg_ids=[a['port_id']for a in args]
  need(len(by_port)==len(ports) and len(arg_ids)==len(set(arg_ids)) and set(arg_ids)==set(by_port),'exact destination formal ports differ')
  need(len(edges)==len(args) and all(e['evaluation_index']==i and e['port_identity']==arg_ids[i] and e['name']==by_port[arg_ids[i]]['name'] and type(e['argument_node_id'])is str for i,e in enumerate(edges)),'original argument reference edges differ')
  result={'ok':True,'program':self.pin,'link':{'owner':owner,'target':target,'node_id':nid,'node_sha':fingerprint,'module':c['module'],'arguments':[{'argument_node_id':e['argument_node_id'],'evaluation_index':e['evaluation_index'],'port_id':e['port_identity'],'port_name':by_port[e['port_identity']]['abi_name'],'port_type':by_port[e['port_identity']]['type']}for e in edges]},'target_static_call_count':len(r['calls']),'other_reference_counts':{k:len(r[k])for k in ('closures','dynamic','type_refs')},'scope':'exact static references in current accepted graph only; not observed runtime execution or a complete cross-function flow proof'}
  need(len(j(result))<=65536,'bounded static link result')
  return result
 def public_query(self,body):
  if type(body)is dict and body.get('action')=='call-link':return self.call_link(body)
  exact(body,('action',),('definition_id','node_id','cursor'))
  action=body['action']
  if action=='graph-page':return self.graph_page(body)
  need(action in DOMAIN,'unknown graph action')
  rel,must,opt=DOMAIN[action];args={k:v for k,v in body.items()if k!='action'}
  exact(args,must,opt)
  for k,v in args.items():
   if k=='cursor':need(type(v)is int and 0<=v<=1000000,'invalid cursor')
   else:ident(v)
  out=self.query({'relation':rel,'max_bytes':65536,**args})
  if action=='node':out['exact_node_text']=json.dumps(out['node'],ensure_ascii=False,indent=2)
  return out
 def node(self,n):return self.query({'relation':'node','node_id':ident(n),'max_bytes':65536})['node']
 def invalidate(self):self.pending=None;self.ticket=None;self.ticket_expiry=0
 def signature(self,b):
  self.invalidate()
  exact(b,('definition_id','new_port','display_index','kind'),('source_port_id','literal','body_leaf_id'))
  f=ident(b['definition_id']);name=ident(b['new_port']);idx=b['display_index']
  need(type(idx)is int and idx>=0,'invalid display index')
  need(re.fullmatch('[A-Za-z_][A-Za-z0-9_]*',name),'invalid port name')
  d=self.query({'relation':'standard-definition','definition_id':f,'max_bytes':65536})
  ports=self.query({'relation':'standard-ports','definition_id':f,'max_bytes':65536})
  refs=self.query({'relation':'standard-refs','definition_id':f,'max_bytes':65536})
  need(refs.get('next_cursor') is None,'full calls must fit one bounded response')
  need(not refs['closures'] and not refs['dynamic'] and not refs['type_refs'],'private static callers required')
  design={'definition_id':f,'expected_definition_sha':d['definition_sha256'],'new_port':name,'type':'i64','display_index':idx}
  if 'body_leaf_id'in b:
   n=self.node(b['body_leaf_id']);need(n['definition_id']==f,'body leaf outside definition')
   design.update(body_leaf_id=n['node_id'],old_body_leaf_sha=n['node_sha'])
  if b['kind']=='copy_argument':
   need('source_port_id'in b and 'literal'not in b,'select exact existing port')
   pid=ident(b['source_port_id']);need(any(x['port_identity']==pid and x['type']=='i64' for x in ports['ports']),'unknown i64 PortID')
   recipe={'kind':'copy_argument','source_port_id':pid}
  else:
   need(b['kind']=='literal' and 'literal'in b and 'source_port_id'not in b,'choose literal or copy')
   recipe={'kind':'literal','value':i64(b['literal'])}
  q=self.query({'relation':'standard-signature-recipe','design':design,'recipe':recipe,'max_bytes':65536})
  need(q['static_call_count']==len(refs['calls']),'incomplete call inventory')
  return self.preview(q['request_template'],{'calls':refs['calls'],'recipe_static_call_count':q['static_call_count']})
 def exact_site_draft(self,design):
  # Original complete current-Pin draft; the UI never invents caller bindings.
  f=design['definition_id'];r=self.query({'relation':'standard-refs','definition_id':f,'max_bytes':65536})
  need(r.get('next_cursor')is None and not r['closures'] and not r['dynamic'] and not r['type_refs'],'complete private static call inventory required')
  q=self.query({'relation':'standard-signature-draft','design':design,'max_bytes':65536})
  need(q.get('all_values_explicitly_required') is True and q.get('status')=='EXPLICIT_PRIVATE_SIGNATURE_VALUES_REQUIRED','actual explicit-site draft capability required')
  d=q['draft'];sites=d['sites'];choices=q['binding_choices'];ids=[s['call_node_id']for s in sites]
  need(d['program']==self.pin and d['design']==design and sha(j(d))==q['draft_sha256'],'exact current signature draft required')
  need(1<=len(ids)<=256 and len(set(ids))==len(ids)==len(r['calls'])==len(choices)==q['static_call_count'],'complete unique callsites required')
  need({z['call_node_id']:z for z in sites}=={z['call_node_id']:z for z in r['calls']},'original reference inventory differs from draft')
  by={z['call_node_id']:z for z in choices}
  need(set(by)==set(ids) and all(by[s['call_node_id']]['owner']==s['owner'] and by[s['call_node_id']]['module']==s['module'] and by[s['call_node_id']]['literal_type']==design['type'] and all(p['type']==design['type'] for p in by[s['call_node_id']]['matching_caller_formals'])for s in sites),'exact original typed per-site choices required')
  template={'op':'standard_signature_add_v1','design':design,'draft_sha256':q['draft_sha256'],'bindings':[{k:s[k]for k in ('call_node_id','old_node_sha')}for s in sites]}
  need(q['request_template']==template,'exact original incomplete request template required')
  return q
 def signature_sites(self,b):
  self.invalidate();self.site_draft=None
  exact(b,('definition_id','new_port','display_index','type'),('body_leaf_id',))
  f=ident(b['definition_id']);name=ident(b['new_port']);tp=b['type'];idx=b['display_index']
  need(tp in ('i64','bool','text','unit')and type(idx)is int and 0<=idx<=256,'choose supported exact scalar type and display position')
  need(re.fullmatch('[A-Za-z_][A-Za-z0-9_]*',name),'invalid port name')
  d=self.query({'relation':'standard-definition','definition_id':f,'max_bytes':65536})
  design={'definition_id':f,'expected_definition_sha':d['definition_sha256'],'new_port':name,'type':tp,'display_index':idx}
  if 'body_leaf_id'in b:
   n=self.node(b['body_leaf_id']);need(n['definition_id']==f,'body leaf outside definition')
   design.update(body_leaf_id=n['node_id'],old_body_leaf_sha=n['node_sha'])
  q=self.exact_site_draft(design)
  draft_id=secrets.token_urlsafe(24);self.site_draft={'id':draft_id,'program':self.pin.copy(),'design':design,'original':q}
  return {'ok':True,'program':self.pin,'draft_id':draft_id,'draft_sha256':q['draft_sha256'],'design':design,'binding_choices':q['binding_choices'],'sites':q['draft']['sites'],'static_call_count':q['static_call_count'],'scope':q['scope']}
 def signature_site_preview(self,b):
  self.invalidate();exact(b,('draft_id','bindings'))
  d=self.site_draft;need(d and d['id']==b['draft_id']and d['program']==self.pin,'stale explicit-site draft; obtain current draft again')
  q=self.exact_site_draft(d['design']);need(q==d['original'],'original draft changed; obtain current draft again')
  rows=b['bindings'];need(type(rows)is list and len(rows)==q['static_call_count'],'every actual caller requires exactly one explicit source')
  by={z['call_node_id']:z for z in q['binding_choices']};selected={}
  tp=d['design']['type']
  for z in rows:
   exact(z,('call_node_id','kind'),('port_id','literal','literal_confirmed'))
   nid=ident(z['call_node_id']);need(nid in by and nid not in selected,'unknown or duplicate actual caller')
   if z['kind']=='formal':
    exact(z,('call_node_id','kind','port_id'));pid=ident(z['port_id'])
    need(any(p['port_id']==pid and p['type']==tp for p in by[nid]['matching_caller_formals']),'choose an actual same-type formal of this caller')
    value={'op':'ref','id':pid}
   else:
    exact(z,('call_node_id','kind','literal','literal_confirmed'))
    need(z['kind']=='literal'and z['literal_confirmed']is True and type(z['literal'])is str,'explicit literal confirmation required')
    v=z['literal']
    if tp=='i64':v=i64(v)
    elif tp=='bool':need(v in ('true','false'),'choose true or false literal');v=v=='true'
    elif tp=='unit':need(v=='unit','explicit unit literal required');v=None
    else:need(tp=='text'and len(v.encode())<=4096,'exact text literal at most 4096 UTF-8 bytes')
    value={'op':'const','value':v}
   selected[nid]=value
  need(set(selected)==set(by),'incomplete caller sources')
  req=q['request_template'].copy();req['bindings']=[{**r,'value':selected[r['call_node_id']]}for r in req['bindings']]
  return self.preview(req,{'explicit_site_count':len(selected),'explicit_bindings':req['bindings'],'draft_sha256':q['draft_sha256']})
 def comparator(self,b):
  # Exact original operator plan preserves existing root and both operands.
  # This UI never constructs a replacement expression or changes node identity.
  self.invalidate();exact(b,('node_id','expected_node_sha','new_operator'))
  nid=ident(b['node_id']);expected=ident(b['expected_node_sha']);op=ident(b['new_operator'])
  o=self.query({'relation':'standard-edit-options','node_id':nid,'max_bytes':65536})
  need(o.get('node_id')==nid and o.get('node_sha')==expected,'selected comparator fingerprint changed; query again')
  need(o.get('operator_edit_supported') is True,'original comparator edit is not available: '+str(o.get('reason')))
  need(op in o['allowed_operators'],'choose an original listed different comparator')
  req=o['request_template'].copy();need(req=={'op':'standard_replace_operator_v1','node_id':nid,'old_node_sha':expected,'new_operator':None},'exact original comparator template required')
  req['new_operator']=op
  p=self.preview(req,{'comparator':{'node_id':nid,'definition_id':o['definition_id'],'old_operator':o['current_operator'],'new_operator':op,'scope':o['scope']}})
  c=p['change']
  if not (c.get('operation')=='replace_operator' and c.get('node_id')==nid and c.get('old_operator')==o['current_operator'] and c.get('new_operator')==op and c.get('preserved_node_identity') is True and c.get('operand_order_unchanged') is True and c.get('allocated_node_ids')==[] and c.get('retired_node_ids')==[] and c.get('unrelated_source_unchanged') is True):
   self.invalidate();raise ValueError('original identity-preserving comparator proof not confirmed')
  return p
 def expression(self,b):
  self.invalidate();exact(b,('node_id','kind','child_index'),('operator',))
  n=self.node(b['node_id']);x=n['value']
  o=self.query({'relation':'standard-development-options','node_id':n['node_id'],'max_bytes':65536})
  need(o.get('app_owned') and 'replace_expression'in o and o['node_sha']==n['node_sha'],'unsupported expression root')
  need(type(x)is dict and type(x.get('args'))is list,'select expression with existing children')
  k=b['child_index'];need(type(k)is int and 0<=k<len(x['args']),'invalid existing child')
  z=x['args'][k]
  if b['kind']=='binary_child':
   need(b.get('operator')in ('add','sub','mul') and type(z)is dict and z.get('op')=='prim' and len(z.get('args',[]))==2,'select an existing binary child')
   z={'op':'prim','name':b['operator'],'args':z['args']}
  else:need(b['kind']=='use_child' and 'operator'not in b,'select child')
  req=o['replace_expression']['request_template'].copy();req['value']=z
  return self.preview(req,{'old_value':x,'new_value':z,'root_node_id':n['node_id']})
 def preview(self,req,info):
  p=self.call('preview',req)['preview']
  need(p['program']==self.pin and p['status']=='checked_candidate_execution_pending' and p['runtime_cases']=='not_run_in_preview','not checked preview')
  if req.get('op')=='standard_signature_add_v1':
   c=p['change'];ids=[z['call_node_id']for z in req['bindings']]
   need(p.get('all_binding_values_explicit')is True and p.get('surviving_eval_order_preserved')is True and p.get('explicit_static_call_count')==len(ids) and c.get('operation')=='signature_add'and set(c.get('affected_calls',[]))==set(ids) and len(c.get('allocated_node_ids',[]))==len(ids)and c.get('inverse_source_exact')is True,'original complete explicit-site identity/order proof required')
   info={**info,'all_binding_values_explicit':True,'surviving_eval_order_preserved':True}
  self.pending={'id':secrets.token_urlsafe(24),'program':self.pin.copy(),'request':req,'preview_token':p['preview_token'],'candidate_source_sha256':p['candidate_source_sha256']}
  # Identity registry stays in original on-disk receipt; browser only sees local change.
  return {'ok':True,'program':self.pin,'preview_id':self.pending['id'],'request_sha256':sha(j(req)),'candidate_source_sha256':p['candidate_source_sha256'],'change':p['change'],'runtime_cases':p['runtime_cases'],'commit_available':self.allow,**info}
 def review(self,b):
  exact(b,('preview_id',));need(self.allow,'preview-only session')
  p=self.pending;need(p and p['id']==b['preview_id'] and p['program']==self.pin,'stale preview')
  q=self.call('preview',p['request'])['preview']
  need(q['preview_token']==p['preview_token'] and q['candidate_source_sha256']==p['candidate_source_sha256'],'review differs')
  self.ticket=secrets.token_urlsafe(24);self.ticket_expiry=time.monotonic()+300
  return {'ok':True,'ticket':self.ticket,'program':self.pin,'request_sha256':sha(j(p['request'])),'candidate_source_sha256':p['candidate_source_sha256']}
 def confirm(self,b):
  exact(b,('ticket',));need(self.allow and self.ticket and time.monotonic()<=self.ticket_expiry and hmac.compare_digest(ident(b['ticket']),self.ticket),'missing or stale review ticket')
  p=self.pending;need(p and p['program']==self.pin,'stale preview')
  self.invalidate();dest=self.fresh('accepted-pin')
  r=self.call('commit',p['request'],('--preview-token',p['preview_token'],'--next-pin',str(dest)))
  try:
   new=r['program']
   wstat=self.work.stat()
   need((wstat.st_dev,wstat.st_ino)==self.work_identity and dest.parent.resolve(strict=True)==self.work.resolve(strict=True) and re.fullmatch(r'accepted-pin-[1-9][0-9]*\.json',dest.name) and stat.S_ISREG(dest.lstat().st_mode),'unexpected successor Pin destination; do not retry')
   need(r['committed'] and r['next_pin_written'] and r['current_head_matches'] and r['previous_program']==self.pin and r['actual_current_head']==new and set(new)==PIN_FIELDS and new['store_id']==self.pin['store_id'] and new['revision']==self.pin['revision']+1 and new['source_sha256']==p['candidate_source_sha256'] and strict_json(dest.read_bytes())==new,'commit publication uncertain; do not retry')
  except Exception:
   self.halted=True;raise
  try:case_count=len(r['gate']['cases'])
  except Exception:self.halted=True;raise
  self.pin=new;self.pin_file=dest;self.current_pin_filename=dest.name
  return {'ok':True,'program':new,'previous_program':r['previous_program'],'gate_cases':case_count,'gate_passed':True,'next_pin_filename':self.current_pin_filename}
 def branch_run(self,req,searches,trace_limit):
  need(self.branch_only,'explicit branch-observation-only session required')
  self.seq+=1;dest=self.work/('branch-evidence-'+str(self.seq))
  r=self.call('branch',req,('--searches',str(searches),'--trace-limit',str(trace_limit),'--output',str(dest)))
  need(r.get('schema')=='bind.source-local-branch-v1'and r.get('source_local_read_only') is True and r.get('database_write') is False and r.get('approval_granted') is False and r.get('publication')=='NOT_PUBLISHED'and r.get('host_granted') is False and r.get('native_admitted') is False and r.get('official_equivalence_claimed') is False,'original readonly branch authority not confirmed')
  need(r.get('checked_ir_sha256')==self.branch_context['checked_ir_sha256'] and r['catalog']['program']==self.pin and r['catalog']['checked_ir_sha256']==self.branch_context['checked_ir_sha256'],'exact original checked branch identity differs')
  wstat=self.work.stat()
  need((wstat.st_dev,wstat.st_ino)==self.work_identity and dest.parent.resolve(strict=True)==self.work.resolve(strict=True) and re.fullmatch(r'branch-evidence-[1-9][0-9]*',dest.name)and stat.S_ISDIR(dest.lstat().st_mode)and stat.S_ISREG((dest/'branch-report.json').lstat().st_mode)and strict_json((dest/'branch-report.json').read_bytes())==r,'exact session-local original report required')
  return r,dest.name
 def branch_catalog(self,b):
  exact(b);self.branch_snapshot=None
  r,folder=self.branch_run(None,0,640)
  need(r.get('status')=='STATIC_CATALOG_ONLY' and r.get('execution_performed')is False and r['prediction']['status']==r['observed']['status']=='NOT_RUN','static catalog must not execute')
  cat=r['catalog'];need(type(cat['branches'])is list and 1<=len(cat['branches'])<=16,'exact bounded original branch catalog')
  token=secrets.token_urlsafe(24);self.branch_snapshot={'token':token,'program':self.pin.copy(),'catalog':cat}
  return {'ok':True,'program':self.pin,'catalog_token':token,'catalog':cat,'execution_performed':False,'prediction_status':'NOT_RUN','observed_status':'NOT_RUN','evidence_directory':folder}
 def branch_observe(self,b,search):
  if search:
   exact(b,('catalog_token','domain','trace_limit','confirm_one_witness'));need(b['confirm_one_witness']is True,'explicit permission for one new actual witness required')
  else:exact(b,('catalog_token','domain','trace_limit'))
  last=self.branch_snapshot;need(last and last['token']==b['catalog_token']and last['program']==self.pin,'obtain the actual current static catalog first')
  limit=b['trace_limit'];need(type(limit)is int and 1<=limit<=640,'explicit trace limit must be 1..640')
  ports={p['id']:p['type']for p in self.branch_context['ports']};raw=b['domain'];exact(raw,tuple(ports))
  domain={}
  for k,t in ports.items():
   v=raw[k]
   if t=='i64':
    exact(v,('min','max'));lo=i64(v['min']);hi=i64(v['max']);need(lo<=hi,'integer minimum must not exceed maximum');domain[k]={'min':lo,'max':hi}
   else:
    exact(v,('values',));xs=v['values'];need(type(xs)is list and 1<=len(xs)<=2 and all(type(x)is bool for x in xs)and len(set(xs))==len(xs),'explicit unique Bool values');domain[k]={'values':xs}
  # No reference is invented in this simple UI. Already accepted original
  # independent result Gate is replayed by the original CLI; new branch
  # reference stays UNKNOWN_MISSING_INDEPENDENT_REFERENCE unless supplied by
  # the original CLI outside this UI.
  req={'schema':'bind.ordinary-branch-request-v1','domain':domain,'references':[],'target':{'mode':'unobserved_complete_branch_path'}}
  r,folder=self.branch_run(req,1 if search else 0,limit)
  need(r['catalog']==last['catalog'] and r['prediction']['search_limit']==(1 if search else 0)and r['execution_performed']is True,'original branch catalog/search confirmation differs')
  witness=r.get('new_witness');need(search or witness is None,'original zero search produced unexpected witness')
  if witness is not None:need(witness.get('approval')=='REQUIRED_NOT_APPROVED','new witness must remain unapproved')
  p=r['prediction'];classes=p.get('model_path_classes',[]);counts={}
  for z in classes:counts[z['status']]=counts.get(z['status'],0)+1
  def display_case(c):
   # JSON browser Number cannot exactly display full signed i64. The
   # original report is retained unchanged; use decimal strings for display.
   if c is None:return None
   x=c.copy()
   if 'args'in x:x['args']={k:str(v)if type(v)is int else v for k,v in x['args'].items()}
   if type(x.get('actual_value'))is int:x['actual_value']=str(x['actual_value'])
   if type(x.get('actual'))is dict:x['actual']=display_case(x['actual'])
   return x
  actual=[]
  for c in r['actual_cases']:
   actual.append(display_case({k:c[k]for k in ('case_id','status','args','actual_value','actual_steps','branches','actual_source_ir_agreement','complete_validated_lifecycle','original_gate_case_result_verified','independent_reference','reason')if k in c}))
  result={'ok':True,'program':self.pin,'status':r['status'],'execution_performed':True,'searches':1 if search else 0,'trace_limit':limit,'observed':r['observed'],'actual_cases':actual,'prediction':{k:p[k]for k in ('status','reason','mode','model_class_count','model_enumeration_complete','unknown_reasons','domain_cardinality_decimal','predicted_branch_path','scope')if k in p},'model_class_counts':counts,'model_classes':[{'status':z['status'],'branch_sequence':z['branch_sequence']}for z in classes],'branch_sequence_coverage':r.get('branch_sequence_coverage'),'new_witness':display_case(witness),'i64_display':'exact_decimal_strings','evidence_directory':folder,'database_write':False,'approval_granted':False,'independent_reference_supplied':False,'scope':'original exact source-local actual observations and finite model, no all-input or business proof'}
  need(len(j(result))<=256*1024,'bounded branch UI projection; original full report preserved in session directory')
  return result
 def route(self,path,b):
  if self.flow_only:
   if path=='/api/flow-catalog':return self.flow_panel.catalog(b)
   if path=='/api/flow-intent':return self.flow_panel.load_intent(b)
   if path=='/api/flow-compare':return self.flow_panel.compare(b)
   if path=='/api/check':exact(b);return self.call('check')
   raise ValueError('flow-only session exposes no branch, graph, note or editing operations')
  if self.branch_only:
   if path=='/api/branch-catalog':return self.branch_catalog(b)
   if path=='/api/branch-observe':return self.branch_observe(b,False)
   if path=='/api/branch-search':return self.branch_observe(b,True)
   if path=='/api/check':exact(b);return self.call('check')
   raise ValueError('branch-only session exposes no graph, note or editing operations')
  if path=='/api/graph-copy':return self.clipboard.copy(b)
  if path=='/api/graph-paste-options':return self.clipboard.paste_options(b)
  if path=='/api/graph-paste-preview':return self.clipboard.paste_preview(b)
  if path in ('/api/notes-list','/api/notes-history','/api/notes-mutate'):
   if self.notes is None:raise StickyNoteError('E_NOTE_READONLY','explicit note sidecar is not enabled')
   if path=='/api/notes-list':return self.notes.list(b)
   if path=='/api/notes-history':return self.notes.history(b)
   return self.notes.mutate(b)
  if path=='/api/query':return self.public_query(b)
  if path=='/api/signature-preview':return self.signature(b)
  if path=='/api/signature-sites':return self.signature_sites(b)
  if path=='/api/signature-sites-preview':return self.signature_site_preview(b)
  if path=='/api/expression-preview':return self.expression(b)
  if path=='/api/comparator-preview':return self.comparator(b)
  if path=='/api/review':return self.review(b)
  if path=='/api/confirm':return self.confirm(b)
  if path=='/api/invalidate':exact(b);self.invalidate();return {'ok':True}
  if path=='/api/check':exact(b);return self.call('check')
  raise ValueError('unknown route')

class Handler(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def reply(self,code,body,mime='application/json'):
  self.send_response(code);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'");self.end_headers();self.wfile.write(body)
 def authorized(self,write):
  origin=self.headers.get('Origin');expected='http://'+self.server.host
  return all(len(self.headers.get_all(k,[]))<=1 for k in ('Host','Origin','Sec-Fetch-Site','X-Editor-Token','Content-Length','Content-Type','Transfer-Encoding')) and self.client_address[0]=='127.0.0.1' and self.headers.get('Host')==self.server.host and origin in (None,expected) and self.headers.get('Sec-Fetch-Site')in (None,'same-origin','none') and (not write or (origin==expected and hmac.compare_digest(self.headers.get('X-Editor-Token',''),self.server.session.token)))
 def do_GET(self):
  if not self.authorized(False):return self.reply(403,j({'ok':False,'code':'E_AUTH'}))
  if self.path=='/api/session':
   s=self.server.session
   with s.lock:body=j({'ok':True,'program':s.pin,'mode':'source-local-flow-observation' if s.flow_only else 'source-local-branch-observation' if s.branch_only else 'source-local-graph','branch_context':s.branch_context,'flow_context':s.flow_panel.context if s.flow_only else None,'official_equivalence_claimed':False,'commit_available':s.allow,'halted':s.halted,'current_pin_filename':s.current_pin_filename,'notes_enabled':s.notes is not None,'note_edit_available':bool(s.notes and s.notes.allow),'token':s.token})
   return self.reply(200,body)
  files={'/':('studio.html','text/html; charset=utf-8'),'/studio.js':('studio.js','application/javascript; charset=utf-8'),'/studio.css':('studio.css','text/css; charset=utf-8')}
  if self.path not in files:return self.reply(404,j({'ok':False,'code':'E_ROUTE'}))
  name,mime=files[self.path];return self.reply(200,(HERE/name).read_bytes(),mime)
 def do_POST(self):
  if not self.authorized(True):return self.reply(403,j({'ok':False,'code':'E_AUTH'}))
  if not self.server.session.lock.acquire(blocking=False):return self.reply(429,j({'ok':False,'code':'E_BUSY'}))
  s=self.server.session
  try:
   need(self.headers.get('Content-Type')=='application/json','JSON required')
   need(self.headers.get('Transfer-Encoding')is None,'transfer encoding forbidden')
   n=int(self.headers.get('Content-Length','0'));need(0<n<=MAX,'bounded request')
   self.connection.settimeout(10)
   b=strict_json(self.rfile.read(n));response=(200,j(s.route(self.path,b)))
  except EngineError as e:
   o=e.result
   response=(409,j({'ok':False,'code':o.get('code','E_ENGINE'),'error':o.get('error','original CLI refused'),'halted':s.halted,'do_not_retry':s.halted,'independent_case_mismatch':o.get('independent_case_mismatch')}))
  except ClipboardError as e:
   response=(409,j({'ok':False,'code':e.code,'error':str(e),'halted':s.halted,'do_not_retry':False}))
  except StickyNoteError as e:
   response=(403 if e.code=='E_NOTE_READONLY' else 409,j({'ok':False,'code':e.code,'error':str(e),'halted':s.halted,'do_not_retry':e.code=='E_NOTE_UNCONFIRMED'}))
  except Exception as e:response=(400,j({'ok':False,'code':'E_UI','error':str(e),'halted':s.halted,'do_not_retry':s.halted}))
  finally:s.lock.release()
  # Original CLI/state transition and response serialization are now complete.
  # Release before sending bytes: a sequential client may otherwise receive
  # the prior response and hit E_BUSY while this handler is still unwinding.
  return self.reply(*response)
def main():
 a=argparse.ArgumentParser(description=__doc__)
 for n in ('bind','locator','local-pin','session-dir'):a.add_argument('--'+n,required=True)
 a.add_argument('--port',type=int,default=0);a.add_argument('--allow-graph-commit',action='store_true');a.add_argument('--notes-dir');a.add_argument('--allow-note-edit',action='store_true');a.add_argument('--branch-observation-only',action='store_true');a.add_argument('--flow-observation-only',action='store_true')
 x=a.parse_args();s=Session(x.bind,x.locator,x.local_pin,x.session_dir,x.allow_graph_commit,x.notes_dir,x.allow_note_edit,x.branch_observation_only,x.flow_observation_only)
 with ThreadingHTTPServer(('127.0.0.1',x.port),Handler)as server:
  server.session=s;server.host='127.0.0.1:'+str(server.server_port)
  print('http://'+server.host,flush=True);server.serve_forever()
if __name__=='__main__':main()
