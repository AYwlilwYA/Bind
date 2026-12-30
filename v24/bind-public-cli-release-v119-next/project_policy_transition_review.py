"""Read-only comparison of a current original finite policy and a draft.
No permission, policy transition, Store, source edit, runtime, or approval."""
import hashlib,json,os,pathlib,stat
FLAT='ac79f4650d95bccec609c90bd89d10d7b4afe37db6f7bbc3277c443273e65137'
FIELDS={'schema','revision','ordinary_rule_pins','cases','provenance'}
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(x):return hashlib.sha256(canon(x)).hexdigest()
class ReviewError(ValueError):
 def __init__(self,code,text):super().__init__(text);self.code=code
def need(x,code,text):
 if not x:raise ReviewError(code,text)
def identity(s):return(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def capture(p,limit=8*1024*1024):
 p=pathlib.Path(p);need(p.is_absolute()and p.resolve()==p,'E_INPUT','exact regular local policy/Pin/config path required')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode)and a.st_size<=limit,'E_RESOURCE','bounded regular JSON required')
  with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(limit+1)
  z=os.fstat(fd);need(len(b)<=limit and identity(a)==identity(z)==identity(p.stat())and p.resolve()==p,'E_STALE','review input changed during read')
  return b,identity(a)
 finally:os.close(fd)
def parse(raw):
 def pairs(xs):
  d={}
  for k,v in xs:need(k not in d,'E_INPUT','duplicate JSON field');d[k]=v
  return d
 return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda x:need(False,'E_INPUT','nonfinite JSON'))
def db_identity(path):
 st=path.stat();need(path.resolve()==path and stat.S_ISREG(st.st_mode),'E_PIN','exact original authority DB locator');return identity(st)
def finite_map(doc):
 d={}
 for row in doc['cases']:
  key=canon({'entry':row['entry'],'args':row['args']})
  need(key not in d,'E_POLICY','duplicate entry/args cannot be unambiguously compared; explicit independent case reconciliation required')
  d[key]=row
 return d
def comparison(old,new):
 a,b=finite_map(old),finite_map(new);rows=[]
 for k in set(a)|set(b):
  x,y=a.get(k),b.get(k)
  if x is None:kind='added_input'
  elif y is None:kind='removed_input'
  elif canon(x)==canon(y):kind='exact_retained_case'
  elif canon(x['expected'])!=canon(y['expected']):kind='changed_expectation'
  else:kind='same_expectation_different_case_identity'
  rows.append({'kind':kind,'input_sha256':hashlib.sha256(k).hexdigest(),'old_case_id':None if x is None else x['id'],'new_case_id':None if y is None else y['id'],'old_case_sha256':None if x is None else sha(x),'new_case_sha256':None if y is None else sha(y),'old_expected_sha256':None if x is None else sha(x['expected']),'new_expected_sha256':None if y is None else sha(y['expected'])})
 order=('changed_expectation','removed_input','same_expectation_different_case_identity','added_input','exact_retained_case')
 rows.sort(key=lambda z:(order.index(z['kind']),z['input_sha256']))
 return rows,{k:sum(r['kind']==k for r in rows)for k in order}
def invoke(a,result,*,Workspace,exact_config,read_json):
 need(Workspace is not None and exact_config is not None and read_json is not None,'E_SCOPE','original exact current Workspace callbacks required')
 need(a.previous_workspace is not None and a.previous_pin is not None,'E_INPUT','explicit original workspace and current ProgramPin both required')
 need(type(a.transition_offset)is int and a.transition_offset>=0 and type(a.transition_limit)is int and 1<=a.transition_limit<=128,'E_INPUT','bounded transition page')
 root=pathlib.Path(result['root']).resolve();cli=pathlib.Path(result['current_cli']);w=a.previous_workspace.absolute();pf=a.previous_pin.absolute();draft=a.policy.absolute()
 inputs=[w,pf,draft]
 before={str(p):capture(p)for p in inputs};pin=parse(before[str(pf)][0]);doc=parse(before[str(draft)][0]);cfg=exact_config(w)
 need(cfg.get('kind')=='flat' and not cfg.get('frozen_head_sha256'),'E_SCOPE','exact current flat accepted authority only')
 op=cfg['policy'];old_bytes,old_stat=capture(op);before[str(op)]=(old_bytes,old_stat)
 # This tool reads existing authority only. Original profile verification
 # authenticates policy, engine and every required accepted snapshot field.
 db_before=db_identity(cfg['database']);ws=Workspace(cfg,write=False,local_query_current=True)
 try:
  conn=ws.impl.db;v=conn.execute('PRAGMA data_version').fetchone()[0];s=ws.read(pin,False);eng=ws.impl.engine;eng.verify_pins()
  import flat_profile
  original_module=root/'bind-flat-authority-next/src/flat_profile.py'
  need(pathlib.Path(flat_profile.__file__).resolve()==original_module and hashlib.sha256(original_module.read_bytes()).hexdigest()==FLAT,'E_ENGINE','exact original finite policy schema validator')
  old=ws.impl.policy.doc
  need(type(old)is dict and type(doc)is dict and set(old)==set(doc)==FIELDS and old['schema']==doc['schema']=='bind-approved-flat-workspace-v1'and old['ordinary_rule_pins'] is None and doc['ordinary_rule_pins'] is None,'E_SCOPE','plain independent finite cases only; host/constraint policy change not reviewed here')
  oldh=sha(old);newh=sha(doc)
  need(oldh==cfg['approved_spec_sha256']==s['approved_spec_sha']==s['gate']['spec_sha']==ws.impl.policy.hash and canon(parse(old_bytes))==canon(old),'E_PIN','exact original accepted independent policy differs')
  # Actual existing schema validation only; constructing this temporary
  # in-memory document is NOT approval, a policy row, or accepting a project.
  flat_profile.FlatPolicy(doc,newh).verify()
  rows,counts=comparison(old,doc);ctx=sha(rows)
  need(a.expected_transition_sha256 is None or a.expected_transition_sha256==ctx,'E_STALE','exact comparison context changed')
  need(a.transition_offset<=len(rows),'E_INPUT','transition page offset outside result')
  page=rows[a.transition_offset:a.transition_offset+a.transition_limit]
  newoff=a.transition_offset+len(page)
  need(ws.read(pin,False)==s,'E_STALE','original current accepted snapshot changed')
  eng.verify_pins()
  need(conn.execute('PRAGMA data_version').fetchone()[0]==v and db_identity(cfg['database'])==db_before and all(capture(pathlib.Path(p))==b for p,b in before.items()) and exact_config(w)==cfg,'E_STALE','original authority or draft changed during review')
  return {'ok':True,'schema':'bind.project-independent-policy-transition-review-v1','standard_id':'bind-0.1','program':pin,'original_approved_policy_sha256':oldh,'original_policy_revision_label':old['revision'],'original_gate_case_count':len(s['gate']['cases']),'draft_policy_sha256':newh,'draft_raw_sha256':hashlib.sha256(before[str(draft)][0]).hexdigest(),'draft_policy_revision_label':doc['revision'],'draft_label_increased':doc['revision']>old['revision'],'draft_schema_checked_only':True,'original_case_count':len(old['cases']),'draft_case_count':len(doc['cases']),'comparison_counts':counts,'comparison_sha256':ctx,'offset':a.transition_offset,'next_offset':newoff if newoff<len(rows)else None,'rows':page,'approval_granted':False,'draft_approved':False,'new_authority_created':False,'same_store_policy_transition_supported':False,'execution_performed':False,'original_full_gate_reexecuted':False,'explicit_new_independent_approval_and_full_gate_required':True,'scope':'exact canonical finite-case overlap/difference review only; no business equivalence, approval transfer or automatic policy update; old immutable Store policy retained'},0
 finally:ws.close()
