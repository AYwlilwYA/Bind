"""Independently supplied bounded arithmetic relation observations on actual current pure source/IR."""
from pathlib import Path
import itertools,json,math,os,stat,subprocess
from experiments.object_view import need,sha,canon
import source_local_impact as obs

SCHEMA='bind.independent-finite-relation-v1'
CAP=64
MAX_NODES=64
MAX_DEPTH=12
I64_MIN=-(2**63)
I64_MAX=2**63-1
def i64(x):return type(x)is int and I64_MIN<=x<=I64_MAX
def dirid(p):
 p=Path(p);s=p.lstat()
 need(p.resolve()==p and stat.S_ISDIR(s.st_mode),'E_OUTPUT','exact evidence directory required')
 return (s.st_dev,s.st_ino,s.st_mode)
def save(p,x):
 with p.open('xb')as f:f.write(canon(x))
def normalize(req,ports):
 need(type(req)is dict and set(req)=={'schema','relation_id','independent_reference','domain','when','must'}and req['schema']==SCHEMA,'E_INPUT','exact independent finite relation request schema')
 need(type(req['relation_id'])is str and 1<=len(req['relation_id'])<=80 and all(c.isascii()and(c.isalnum()or c in '-_.')for c in req['relation_id']),'E_INPUT','stable independent relation id')
 need(type(req['independent_reference'])is str and 1<=len(req['independent_reference'])<=256,'E_INPUT','explicit human independent rule provenance required')
 d=req['domain'];need(type(d)is dict and set(d)==set(ports),'E_INPUT','explicit inclusive domain for every checked i64 port')
 axes=[]
 for p in ports:
  v=d[p];need(type(v)is dict and set(v)=={'min','max'}and i64(v['min'])and i64(v['max'])and v['min']<=v['max'],'E_INPUT','exact nonempty inclusive signed-i64 domain')
  axes.append((v['min'],v['max']))
 used=0;result_refs=0
 binary={'add','sub','mul','lt','le','gt','ge','eq','ne','and','or'}
 def tree(x,allow_result,depth=0):
  nonlocal used,result_refs
  used+=1;need(depth<=MAX_DEPTH and used<=MAX_NODES,'E_RESOURCE','bounded relation expression tree')
  need(type(x)is dict and type(x.get('op'))is str,'E_INPUT','relation expression exact object')
  op=x['op']
  if op=='input':
   need(set(x)=={'op','port'}and type(x['port'])is str and x['port']in ports,'E_INPUT','exact checked input reference');return 'int'
  if op=='result':
   need(set(x)=={'op'}and allow_result,'E_INPUT','result reference only in must');result_refs+=1;return 'int'
  if op=='literal':
   need(set(x)=={'op','value'}and(i64(x['value'])or type(x['value'])is bool),'E_INPUT','relation literal signed i64 or bool');return 'bool'if type(x['value'])is bool else 'int'
  if op=='not':
   need(set(x)=={'op','args'}and type(x['args'])is list and len(x['args'])==1,'E_INPUT','exact unary bool relation')
   need(tree(x['args'][0],allow_result,depth+1)=='bool','E_TYPE','not requires bool');return 'bool'
  need(op in binary and set(x)=={'op','args'}and type(x['args'])is list and len(x['args'])==2,'E_INPUT','white-listed binary relation expression')
  want='bool'if op in ('and','or')else 'int'
  need(all(tree(y,allow_result,depth+1)==want for y in x['args']),'E_TYPE','relation static operand type differs')
  return 'int'if op in ('add','sub','mul')else 'bool'
 need(tree(req['when'],False)=='bool'and tree(req['must'],True)=='bool'and result_refs>0,'E_TYPE','when/must bool, must refers to actual result')
 count=math.prod(hi-lo+1 for lo,hi in axes)
 return axes,count

def evaluate(x,inputs,result=None):
 # Explicit finite mathematical-integer relation interpreter, never eval or
 # call into program/source; not Bind wrapping machine arithmetic.
 op=x['op']
 if op=='input':return inputs[x['port']]
 if op=='result':return result
 if op=='literal':return x['value']
 v=[evaluate(y,inputs,result)for y in x['args']]
 if op=='not':return not v[0]
 a,b=v
 if op=='add':return a+b
 if op=='sub':return a-b
 if op=='mul':return a*b
 if op=='eq':return a==b
 if op=='ne':return a!=b
 if op=='lt':return a<b
 if op=='le':return a<=b
 if op=='gt':return a>b
 if op=='ge':return a>=b
 if op=='and':return a and b
 if op=='or':return a or b
 raise AssertionError('normalizer admitted unknown operation')

def observe(profile,snap,pin,req,request_raw_sha,out,parent,watch0):
 engine=profile.engine;g=snap['gate'];ck=g['checked'];rev=snap['revision'];entry=ck['entry']
 need(g['status']=='tested' and g['not_all_inputs_proved']is True and g['pins']==engine.pins==snap['engine_pins'] and g['spec_sha']==snap['approved_spec_sha']==profile.policy.hash and g['program_sha']==sha(snap['source']),'E_PIN','actual accepted original policy/source/engine evidence required')
 need(ck['ok']is True and ck['independent_transport_verified']is True and ck['effect_mask']==0 and ck['requires_atomic']is False and ck['may_pause']is False and ck['revision']==rev and ck['returns']=='i64'and ck['type_params']==[] and ck['exits']==['value']and type(ck['ports'])is list and 1<=len(ck['ports'])<=4 and all(p['type']=='i64'and type(p['id'])is str for p in ck['ports']),'E_SCOPE','current pure non-generic single-result i64 entry with 1..4 i64 ports only')
 ports=[p['id']for p in ck['ports']];need(len(set(ports))==len(ports),'E_PIN','distinct checked ports')
 axes,count=normalize(req,ports);watch0()
 need(dirid(out.parent)==parent and not os.path.lexists(out),'E_OUTPUT','fresh exact external relation evidence directory')
 out.mkdir(mode=0o700);oid=dirid(out)
 def watch():
  watch0();engine.verify_pins();need(dirid(out)==oid and dirid(out.parent)==parent,'E_STALE','relation evidence directory identity changed')
 watch();save(out/'request.json',req)
 report={'ok':True,'schema':'bind.source-local-finite-relation-report-v1','program':pin,'checked_ir_sha256':ck['checked_ir_sha256'],'original_policy_sha256':profile.policy.hash,'original_gate_status':'accepted_prior_cases_not_replayed','original_gate_case_count':len(g['cases']),'relation_id':req['relation_id'],'independent_reference':req['independent_reference'],'request_raw_sha256':request_raw_sha,'request_canonical_sha256':sha(req),'domain_product_count':count,'domain_limit':CAP,'domain_complete':False,'excluded_count':0,'applicable_count':0,'passed_count':0,'violation_count':0,'unknown_count':0,'observations':[],'relation_arithmetic':'mathematical integers (not machine overflow); checked input/result are signed i64','not_all_inputs_proved':True,'business_approval_granted':False,'committed':False,'database_write':False,'host_granted':False,'native_admitted':False,'official_equivalence_claimed':False,'source_local_read_only':True}
 if count>CAP:
  report.update(status='UNKNOWN_DOMAIN_TOO_LARGE',reason='full domain exceeds 64; zero probe execution, narrow explicit domain')
 else:
  # Original check+translate/check-ir, all functions effect-free, no host or pause.
  t=obs.prepare_observation(engine,snap['source'],rev,ck['checked_ir_sha256'],out/'checked-ir.json',entry)
  need(sha(t[0])==g['transport_source_sha256'],'E_PIN','original accepted checked transport differs');save(out/'source.json',t[0]);watch()
  for i,values in enumerate(itertools.product(*(range(lo,hi+1)for lo,hi in axes))):
   args=dict(zip(ports,values))
   if not evaluate(req['when'],args):
    report['excluded_count']+=1;continue
   report['applicable_count']+=1;row={'args':args,'args_sha256':sha(args)}
   try:
    watch();x=engine.call(t[0],rev,'run',args=args,require_ok=False);watch()
    y=obs.ir_call(engine,'run-ir',t[1],t[2],rev,args);watch()
    save(out/f'{i:03d}-source.json',x);save(out/f'{i:03d}-ir.json',y)
    row.update(source_receipt_sha256=sha(x),ir_receipt_sha256=sha(y))
    if not x['ok']or not y['ok']:
     row.update(status='UNKNOWN',source_code=x.get('code'),ir_code=y.get('code'))
    else:
     obs.pure_receipt(x,t[2],rev,entry);obs.pure_receipt(y,t[2],rev,entry)
     need(x.get('source_sha256')==sha(t[0])and type(x['value'])is int and i64(x['value'])and x['value']==y['value']and type(y['value'])is int and x['steps']==y['steps']and all(z['host_admission']['default_deny']is True and z['host_admission']['profiles']==[]for z in (x,y)),'E_EVIDENCE','actual paired pure source/IR result differs')
     v=x['value'];verdict=evaluate(req['must'],args,v);need(type(verdict)is bool,'E_TYPE','typed relation did not return bool')
     row.update(status='SATISFIED'if verdict else'VIOLATION',value=v,steps=x['steps'])
   except subprocess.TimeoutExpired:row.update(status='UNKNOWN',reason='bounded actual IR timeout')
   except Exception as exc:
    if getattr(exc,'code',None)=='E_TIMEOUT':row.update(status='UNKNOWN',reason='bounded actual source timeout')
    else:raise
   report['observations'].append(row);report[{'SATISFIED':'passed_count','VIOLATION':'violation_count','UNKNOWN':'unknown_count'}[row['status']]]+=1
  report['domain_complete']=report['unknown_count']==0
  if report['violation_count']:report['status']='OBSERVED_VIOLATION'
  elif not report['applicable_count']:report['status']='UNKNOWN_NO_APPLICABLE_INPUT'
  elif report['unknown_count']:report['status']='UNKNOWN_INCOMPLETE_OBSERVATION'
  else:report['status']='ALL_DECLARED_APPLICABLE_INPUTS_SATISFIED'
 report['counterexamples']=[x for x in report['observations']if x['status']=='VIOLATION']
 watch();save(out/'relation-report.json',report);watch();return report
