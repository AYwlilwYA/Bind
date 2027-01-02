"""Narrow source-local graph clipboard using original expression replacement.
No original NodeID reuse, copied authority, text parsing or Store access.
"""
import copy,hashlib,json,secrets,re
SCALARS={'i64','bool','text','unit'}
ARITY={'add':2,'sub':2,'mul':2,'div':2,'mod':2,'eq':2,'ne':2,'lt':2,'le':2,'gt':2,'ge':2,'and':2,'or':2,'not':1}
class ClipboardError(ValueError):
 def __init__(self,code,message):super().__init__(message);self.code=code
def need(ok,code,msg):
 if not ok:raise ClipboardError(code,msg)
def j(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'),sort_keys=True,allow_nan=False).encode()
def sha(x):return hashlib.sha256(j(x)).hexdigest()
def ident(x):return type(x)is str and 0<len(x)<=512
def scalar(t):return type(t)is str and t in SCALARS
def const(x):
 return x is None or type(x)is bool or type(x)is int and -(1<<63)<=x<(1<<63) or type(x)is str and len(x.encode('utf8'))<=4096
def exact(x,k):return type(x)is dict and set(x)==set(k)
class GraphClipboard:
 def __init__(self,session):self.s=session;self.template=None
 def options(self,nid):
  need(ident(nid),'E_CLIPBOARD_INPUT','select exact current stable NodeID')
  n=self.s.node(nid);q=self.s.query({'relation':'standard-development-options','node_id':nid,'max_bytes':65536})
  need(q['node_id']==n['node_id']and q['definition_id']==n['definition_id']and q['node_sha']==n['node_sha'],'E_CLIPBOARD_STALE','original query facts differ')
  need(n['kind']=='expr'and q.get('app_owned')and 'replace_expression'in q,'E_CLIPBOARD_SCOPE','select an admitted application-owned existing expression, not locked library or statement')
  need(scalar(q.get('source_result_type')),'E_CLIPBOARD_TYPE','closed scalar expression root required')
  return n,q
 def ports(self,f):
  q=self.s.query({'relation':'standard-ports','definition_id':f,'max_bytes':65536})
  rows=q['ports'];d={x['port_identity']:x for x in rows}
  need(len(d)==len(rows),'E_CLIPBOARD_SCOPE','exact unique original PortID inventory')
  return d
 def static_target(self,f):
  need(ident(f),'E_CLIPBOARD_SCOPE','exact static target DefID')
  o=self.s.query({'relation':'standard-development-options','definition_id':f,'max_bytes':65536})
  need(o['app_owned'],'E_CLIPBOARD_SCOPE','copied expression cannot introduce direct locked-library call')
  d=self.s.query({'relation':'standard-definition','definition_id':f,'max_bytes':65536})
  fn=d['source_object'];p=self.ports(f)
  need(d['definition_sha256']==o['definition_sha256']and scalar(fn.get('returns'))and all(scalar(x['type'])for x in p.values())and 'exits'not in fn and not fn.get('type_params'),'E_CLIPBOARD_SCOPE','existing private/static closed scalar signature required; no generic/exit/dynamic call')
  return {'definition_id':f,'definition_sha256':d['definition_sha256'],'ports':p,'returns':fn['returns']}
 def analyze(self,x,source_ports):
  used={};targets={};count=0
  def visit(z,depth):
   nonlocal count
   count+=1;need(count<=128 and depth<=32 and type(z)is dict,'E_CLIPBOARD_SCOPE','bounded expression slice')
   op=z.get('op')
   if op=='const':
    need(exact(z,{'op','value'})and const(z['value']),'E_CLIPBOARD_SCOPE','bounded scalar constant only')
   elif op=='ref':
    need(exact(z,{'op','id'})and ident(z['id'])and z['id']in source_ports and scalar(source_ports[z['id']]['type']),'E_CLIPBOARD_SCOPE','only explicit source formal scalar PortID; unknown local capture refused')
    used[z['id']]=source_ports[z['id']]
   elif op=='prim':
    need(exact(z,{'op','name','args'})and z['name']in ARITY and type(z['args'])is list and len(z['args'])==ARITY[z['name']],'E_CLIPBOARD_SCOPE','bounded known pure scalar primitive required')
    for a in z['args']:visit(a,depth+1)
   elif op=='call':
    need(exact(z,{'op','target','args'})and ident(z['target'])and type(z['args'])is list,'E_CLIPBOARD_SCOPE','explicit static call required')
    f=z['target']
    if f not in targets:
     need(len(targets)<8,'E_CLIPBOARD_SCOPE','bounded static target count')
     targets[f]=self.static_target(f)
    p=targets[f]['ports'];seen=set()
    for a in z['args']:
     need(exact(a,{'port_id','value'})and ident(a['port_id'])and a['port_id']in p and a['port_id']not in seen,'E_CLIPBOARD_SCOPE','exact static argument target PortID required')
     seen.add(a['port_id']);visit(a['value'],depth+1)
    need(seen==set(p),'E_CLIPBOARD_SCOPE','all original static call target ports required')
   else:raise ClipboardError('E_CLIPBOARD_SCOPE','only admitted scalar expression copy; no statements, dynamic/state/host/unknown expression')
  need(len(j(x))<=32768,'E_CLIPBOARD_SCOPE','bounded expression bytes')
  visit(x,0)
  need(len(used)<=32,'E_CLIPBOARD_SCOPE','bounded external source ports')
  return used,targets,count
 def copy(self,b):
  self.template=None;self.s.invalidate()
  need(exact(b,{'node_id'}),'E_CLIPBOARD_INPUT','exact source node selection required')
  n,o=self.options(b['node_id']);ports=self.ports(n['definition_id'])
  used,targets,count=self.analyze(n['value'],ports)
  t={'clipboard_id':secrets.token_urlsafe(24),'source_program':self.s.pin.copy(),'source_definition_id':n['definition_id'],'source_node_id':n['node_id'],'source_node_sha':n['node_sha'],'result_type':o['source_result_type'],'graph':copy.deepcopy(n['value']),'external_ports':used,'static_targets':targets,'expression_nodes':count}
  self.template=t
  return {'ok':True,'program':self.s.pin,'clipboard_id':t['clipboard_id'],'source_definition_id':t['source_definition_id'],'source_node_id':t['source_node_id'],'result_type':t['result_type'],'external_ports':list(used.values()),'static_targets':list(targets),'expression_nodes':count,'scope':'session-local semantic copy only; no program, note, approval or IDs copied'}
 def current(self,cid):
  t=self.template;need(t is not None and ident(cid)and cid==t['clipboard_id'],'E_CLIPBOARD_STALE','copy an exact source expression first')
  need(t['source_program']==self.s.pin,'E_CLIPBOARD_STALE','program revision changed; copy again')
  n,o=self.options(t['source_node_id']);need(n['definition_id']==t['source_definition_id']and n['node_sha']==t['source_node_sha']and n['value']==t['graph']and o['source_result_type']==t['result_type'],'E_CLIPBOARD_STALE','copied current expression differs; copy again')
  used,targets,count=self.analyze(n['value'],self.ports(n['definition_id']))
  need(used==t['external_ports']and targets==t['static_targets']and count==t['expression_nodes'],'E_CLIPBOARD_STALE','copied input or static target facts changed')
  return t
 def destination(self,t,nid):
  n,o=self.options(nid);need(o['source_result_type']==t['result_type'],'E_CLIPBOARD_TYPE','source and destination root types differ')
  p=self.ports(n['definition_id'])
  return n,o,p
 def paste_options(self,b):
  need(exact(b,{'clipboard_id','node_id'}),'E_CLIPBOARD_INPUT','explicit clipboard and destination required')
  t=self.current(b['clipboard_id']);n,o,p=self.destination(t,b['node_id'])
  bindings=[]
  for i,z in sorted(t['external_ports'].items()):
   choices=[v for v in p.values()if v['type']==z['type']]
   bindings.append({'source_port':z,'destination_choices':choices})
  return {'ok':True,'program':self.s.pin,'clipboard_id':t['clipboard_id'],'source_definition_id':t['source_definition_id'],'source_node_id':t['source_node_id'],'destination_definition_id':n['definition_id'],'destination_node_id':n['node_id'],'destination_node_sha':n['node_sha'],'result_type':t['result_type'],'bindings':bindings,'static_targets':list(t['static_targets']),'scope':'explicit destination formal PortID recipe; original preview, Gate and CAS required'}
 def paste_preview(self,b):
  self.s.invalidate()
  need(exact(b,{'clipboard_id','node_id','destination_node_sha','bindings'})and type(b['bindings'])is list,'E_CLIPBOARD_INPUT','explicit clipboard, current destination fingerprint and all PortID bindings required')
  t=self.current(b['clipboard_id']);n,o,p=self.destination(t,b['node_id']);need(b['destination_node_sha']==n['node_sha'],'E_CLIPBOARD_STALE','destination changed; refresh binding choices')
  source=t['external_ports'];mapping={}
  for row in b['bindings']:
   need(exact(row,{'source_port_id','destination_port_id'})and ident(row['source_port_id'])and ident(row['destination_port_id']),'E_CLIPBOARD_BIND','explicit source and destination PortID pair')
   src,dst=row['source_port_id'],row['destination_port_id']
   need(src in source and src not in mapping and dst in p,'E_CLIPBOARD_BIND','exact existing source and destination PortIDs once per source')
   need(source[src]['type']==p[dst]['type'],'E_CLIPBOARD_TYPE','source/destination PortID types differ')
   mapping[src]=dst
  need(set(mapping)==set(source),'E_CLIPBOARD_BIND','each external source formal PortID must be explicitly mapped')
  def substitute(z):
   op=z['op']
   if op=='ref':return {'op':'ref','id':mapping[z['id']]}
   if op=='const':return copy.deepcopy(z)
   if op=='prim':return {**z,'args':[substitute(x)for x in z['args']]}
   if op=='call':return {**z,'args':[{'port_id':a['port_id'],'value':substitute(a['value'])}for a in z['args']]}
   raise ClipboardError('E_CLIPBOARD_SCOPE','unverified expression copy')
  req=o['replace_expression']['request_template'].copy();req['value']=substitute(t['graph'])
  info={'clipboard_copy':{'source_definition_id':t['source_definition_id'],'source_node_id':t['source_node_id'],'destination_definition_id':n['definition_id'],'destination_node_id':n['node_id'],'source_result_type':t['result_type'],'bindings':[{'source_port_id':k,'destination_port_id':mapping[k]}for k in sorted(mapping)],'static_targets':list(t['static_targets']),'note_metadata_copied':False,'source_identity_copied':False}}
  return self.s.preview(req,info)
