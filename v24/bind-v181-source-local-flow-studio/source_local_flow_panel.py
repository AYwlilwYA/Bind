"""Strict read-only source-local flow panel. User supplies independent intent
and explicit role-to-current-anchor mapping. Original CLI owns all evidence."""
import hashlib,json,re,secrets,stat

def need(ok,msg):
 if not ok:raise ValueError(msg)
def exact(x,keys):need(type(x)is dict and set(x)==set(keys),'invalid flow input fields')
def canonical(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def parse(text):
 def pairs(xs):
  d={}
  for k,v in xs:need(k not in d,'duplicate independent intent field');d[k]=v
  return d
 return json.loads(text,object_pairs_hook=pairs,parse_constant=lambda _: (_ for _ in ()).throw(ValueError('invalid number')))
def identity(v):need(type(v)is str and 0<len(v)<=256,'exact bounded flow identity');return v
class FlowPanel:
 def __init__(self,session):
  self.s=session;self.snapshot=None;self.intent=None
  x=session.call('check');c=x['core']
  self.context={'entry':identity(c['entry']),'checked_ir_sha256':identity(c['checked_ir_sha256']),'scope':'original checked current local graph; flow catalog confirms supported exact locked scope'}
 def run(self,req,limit):
  s=self.s;s.seq+=1;dest=s.work/('flow-evidence-'+str(s.seq))
  x=s.call('flow',req,('--trace-limit',str(limit),'--budget','4000000','--output',str(dest)))
  need(x.get('schema')=='bind.source-local-call-flow-reference-report-v1'and x.get('source_local_read_only')is True and x.get('database_write')is False and x.get('approval_granted')is False and x.get('publication')=='NOT_PUBLISHED'and x.get('host_granted')is False and x.get('native_admitted')is False and x.get('official_equivalence_claimed')is False and x.get('all_inputs_proved')is False,'original flow readonly authority not confirmed')
  need(x['program']==s.pin and x['catalog']['program']==s.pin and x['catalog']['checked_ir_sha256']==self.context['checked_ir_sha256'],'exact original current flow identity differs')
  z=s.work.stat();report=dest/'call-flow-reference.json'
  need((z.st_dev,z.st_ino)==s.work_identity and dest.parent.resolve(strict=True)==s.work.resolve(strict=True) and re.fullmatch(r'flow-evidence-[1-9][0-9]*',dest.name)and stat.S_ISDIR(dest.lstat().st_mode)and stat.S_ISREG(report.lstat().st_mode)and parse(report.read_text(encoding='utf-8'))==x,'exact session-local original flow report required')
  return x,dest.name
 def catalog(self,b):
  exact(b,());self.snapshot=self.intent=None
  x,folder=self.run(None,16384);need(x['status']=='STATIC_CATALOG_ONLY'and x['execution_performed']is False and x['actual_cases']==[]and x['independent_reference_authority']=='NOT_SUPPLIED','static catalog must not execute or infer')
  cat=x['catalog'];rows=cat['anchors']
  need(type(rows)is list and 1<=len(rows)<=512 and len({r['node_id']for r in rows})==len(rows),'bounded unique original call catalog; larger reports use original CLI')
  token=secrets.token_urlsafe(24);self.snapshot={'id':token,'program':self.s.pin.copy(),'catalog':cat}
  result={'ok':True,'program':self.s.pin,'catalog_token':token,'catalog':cat,'execution_performed':False,'evidence_directory':folder}
  need(len(canonical(result))<=512*1024,'bounded UI static catalog; use original full CLI report for larger projects')
  return result
 def current(self,token):
  z=self.snapshot;need(z and z['id']==token and z['program']==self.s.pin,'obtain actual current flow catalog first');return z
 def load_intent(self,b):
  exact(b,('catalog_token','intent_text'));z=self.current(b['catalog_token']);self.intent=None
  text=b['intent_text'];need(type(text)is str and 0<len(text.encode())<=65536,'bounded independently authored UTF-8 intent text')
  x=parse(text);need(type(x)is dict and 1<=len(x)<=8,'one to eight original case IDs in independent intent')
  roles=set()
  for cid,c in x.items():
   identity(cid);exact(c,('counts','relations'));ct=c['counts'];rr=c['relations']
   need(type(ct)is dict and 1<=len(ct)<=32 and type(rr)is list and len(rr)<=32,'bounded independent occurrence/order goals')
   for k,v in ct.items():
    identity(k);need(type(v)is int and 0<=v<=1024,'explicit count 0..1024');roles.add(k)
   seen=set()
   for v in rr:
    need(type(v)is list and len(v)==2,'explicit ordered pair of roles');a,b=v
    need(type(a)is str and type(b)is str and a!=b and a in ct and b in ct and ct[a]==ct[b]==1 and (a,b)not in seen,'each ordered role requires independent single occurrence')
    seen.add((a,b))
  need(1<=len(roles)<=128,'bounded independent role inventory')
  ident=secrets.token_urlsafe(24);h=sha(text.encode());self.intent={'id':ident,'catalog_id':z['id'],'program':self.s.pin.copy(),'sha':h,'cases':x,'roles':sorted(roles)}
  return {'ok':True,'program':self.s.pin,'intent_token':ident,'intent_text_sha256':h,'cases':x,'roles':sorted(roles),'scope':'independent user-supplied intent only; no execution, no inferred target or approval'}
 def compare(self,b):
  exact(b,('catalog_token','intent_token','mapping','trace_limit','confirm_readonly_compare'))
  z=self.current(b['catalog_token']);d=self.intent
  need(d and d['id']==b['intent_token']and d['catalog_id']==z['id']and d['program']==self.s.pin,'stale independent intent; reload current catalog and intent')
  need(b['confirm_readonly_compare']is True,'explicit independent flow comparison permission required')
  limit=b['trace_limit'];need(type(limit)is int and 1<=limit<=16384,'explicit trace limit 1..16384')
  raw=b['mapping'];need(type(raw)is list and len(raw)==len(d['roles']),'each independent role requires one explicit anchor')
  rows={r['node_id']:r for r in z['catalog']['anchors']};selected={};used=set()
  for v in raw:
   exact(v,('role','node_id','node_sha256'));role=identity(v['role']);nid=identity(v['node_id'])
   need(role in d['roles']and role not in selected and nid not in used and nid in rows,'unique explicit current role and anchor required')
   r=rows[nid];need(v['node_sha256']==r['node_sha256'],'stale exact selected call anchor; re-read catalog')
   selected[role]=r;used.add(nid)
  need(set(selected)==set(d['roles']),'incomplete independent role mapping')
  cases=[]
  for cid,c in d['cases'].items():
   cases.append({'case_id':cid,'occurrences':[{'node_id':selected[k]['node_id'],'node_sha256':selected[k]['node_sha256'],'count':v}for k,v in c['counts'].items()],'relations':[{'from':selected[a]['node_id'],'to':selected[b]['node_id'],'kind':'same_direct_parent_return_before_activation'}for a,b in c['relations']]})
  req={'schema':'bind.standard-locked-call-flow-reference-v1','cases':cases}
  x,folder=self.run(req,limit)
  need(x['catalog']==z['catalog']and x['execution_performed']is True and x['independent_reference_authority']=='SEPARATE_EXPLICIT_NOT_APPROVED'and x['independent_reference_sha256']==sha(canonical(req)+b'\n'),'exact original reference execution identity differs')
  by={r['case_id']:r for r in x['actual_cases']};need(len(by)==len(x['actual_cases'])and set(by)==set(d['cases']),'original case inventory differs')
  actual=[]
  for cid,r in by.items():
   c={k:r[k]for k in ('case_id','status','actual_result_sha256','actual_source_ir_agreement','actual_steps','complete_validated_lifecycle','occurrence_reference','relation_reference','original_gate_case_result_verified','retained_events','total_events','reason')if k in r}
   h=r.get('hierarchy',[]);need(type(h)is list,'original hierarchy absent')
   c['hierarchy_complete_in_view']=len(h)<=128;c['hierarchy_total']=len(h)
   c['hierarchy']=[{**{k:v[k]for k in ('kind','context','parent_context','definition','module','activation_seq','return_seq')if k in v},**({'site':{k:v['site'][k]for k in ('node_id','callee','caller','boundary')}}if 'site'in v else{})}for v in h[:128]]
   actual.append(c)
  result={'ok':True,'program':self.s.pin,'status':x['status'],'intent_text_sha256':d['sha'],'request_sha256':x['independent_reference_sha256'],'mapping':{k:{'node_id':r['node_id'],'node_sha256':r['node_sha256'],'caller':r['caller'],'callee':r['callee'],'boundary':r['boundary']}for k,r in selected.items()},'expected_cases':d['cases'],'actual_cases':actual,'catalog_token':z['id'],'trace_limit':limit,'evidence_directory':folder,'database_write':False,'approval_granted':False,'scope':'original current exact finite occurrence/order reference; no all-input or repair claim'}
  need(len(canonical(result))<=512*1024,'bounded UI result; original full report preserved')
  return result
