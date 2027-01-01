#!/usr/bin/env python3
"""Independent boundary probes for existing Bind impact; optional external tool.
No Bind program is read, no formula is executed as Python, no approval/commit.
Use: plan --spec independent.json --cases NEW.json --plan NEW-plan.json
     summarize --plan plan.json --impact actual-impact.json --pin current-pin.json
"""
import argparse,ast,hashlib,json,os,pathlib,stat,sys
P=pathlib.Path;MIN=-(2**63);MAX=2**63-1;MAX_CASES=16;MAX_AST=160;MAX_DEPTH=24;MAX_DOC=256*1024
SCHEMA='bind-independent-boundary-probes-v1';PLAN='bind-independent-boundary-probe-plan-v1'
class ReferenceUnknown(ValueError):pass
def require(x,m):
 if not x:raise ValueError(m)
def C(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def H(b):return hashlib.sha256(b).hexdigest()
def i64(x):return type(x)is int and MIN<=x<=MAX
def checked(x):
 if not i64(x):raise ReferenceUnknown('independent i64 arithmetic overflow')
 return x
def read(p,maximum=MAX_DOC):
 p=P(p).absolute();require(p.resolve()==p and '..'not in p.parts,'exact non-symlink input path')
 s=p.lstat();require(stat.S_ISREG(s.st_mode) and 0<s.st_size<=maximum,'bounded regular input')
 def identity(x):return(x.st_dev,x.st_ino,x.st_mode,x.st_size,x.st_mtime_ns,x.st_ctime_ns,x.st_nlink)
 with p.open('rb')as f:
  a=os.fstat(f.fileno());b=f.read(maximum+1);z=os.fstat(f.fileno())
 require(identity(s)==identity(a)==identity(z)==identity(p.lstat())and len(b)==s.st_size,'input changed during read')
 def pairs(xs):
  d={}
  for k,v in xs:require(k not in d,'duplicate JSON key');d[k]=v
  return d
 def bad(_):raise ValueError('nonfinite JSON')
 return json.loads(b,object_pairs_hook=pairs,parse_constant=bad),H(b)
def write_new(p,data):
 p=P(p).absolute();require(p.parent.resolve()==p.parent and p.parent.is_dir() and not os.path.lexists(p)and p.name not in ('program.sqlite','program.sqlite-wal','program.sqlite-shm','program.sqlite-journal','workspace.json','locator.json','policy.json','pin.json','initial-recovery.json','attestation.json','PACK-MANIFEST.json','SCOPED-MANIFEST.json'),'new probe output path, never an authority filename')
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
 with os.fdopen(fd,'wb')as f:f.write(C(data)+b'\n');f.flush();os.fsync(f.fileno())
def unique_dicts(xs):
 seen=set()
 for a,reason in xs:
  h=H(C(a))
  if h not in seen:seen.add(h);yield a,reason
class Formula:
 """Independent rule expression interpreted by explicit AST dispatch only.
 Integer // is mathematical floor and % is its corresponding remainder.
 """
 def __init__(self,text,types):
  require(type(text)is str and 0<len(text)<=2048,'bounded nonempty independent expression')
  self.root=ast.parse(text,mode='eval').body;self.types=types
  require(sum(1 for _ in ast.walk(self.root))<=MAX_AST,'bounded expression AST')
  self.output_type=self.infer(self.root,0)
 def infer(self,n,d):
  require(d<=MAX_DEPTH,'bounded expression depth')
  child=lambda x:self.infer(x,d+1)
  if type(n)is ast.Constant:
   require(i64(n.value)or type(n.value)is bool,'only i64/Bool literals');return 'bool'if type(n.value)is bool else 'i64'
  if type(n)is ast.Name:
   require(n.id in self.types,'unknown independent input name: '+n.id);return self.types[n.id]
  if type(n)is ast.UnaryOp and type(n.op) in (ast.UAdd,ast.USub,ast.Not):
   if type(n.op)is ast.USub and type(n.operand)is ast.Constant and type(n.operand.value)is int and n.operand.value==2**63:return 'i64'
   t='bool'if type(n.op)is ast.Not else 'i64';require(child(n.operand)==t,'unary operand type');return t
  if type(n)is ast.BinOp and type(n.op)in (ast.Add,ast.Sub,ast.Mult,ast.FloorDiv,ast.Mod):
   require(child(n.left)==child(n.right)=='i64','integer arithmetic operands');return 'i64'
  if type(n)is ast.BoolOp and type(n.op)in (ast.And,ast.Or):
   require(2<=len(n.values)<=16 and all(child(x)=='bool'for x in n.values),'Boolean-only operands');return 'bool'
  if type(n)is ast.Compare and len(n.ops)==len(n.comparators)==1 and type(n.ops[0])in (ast.Eq,ast.NotEq,ast.Lt,ast.LtE,ast.Gt,ast.GtE):
   t=child(n.left);require(t==child(n.comparators[0])and (t=='i64'or type(n.ops[0])in (ast.Eq,ast.NotEq)),'same typed comparison operands');return 'bool'
  if type(n)is ast.IfExp:
   require(child(n.test)=='bool' and child(n.body)==child(n.orelse),'Boolean condition and same typed branches');return child(n.body)
  raise ValueError('unsupported independent expression form: '+type(n).__name__)
 def run(self,args):
  require(set(args)==set(self.types)and all(type(args[k])is bool if self.types[k]=='bool'else i64(args[k])for k in args),'exact typed independent inputs')
  def v(n):
   if type(n)is ast.Constant:return n.value
   if type(n)is ast.Name:return args[n.id]
   if type(n)is ast.UnaryOp:
    x=v(n.operand)
    if type(n.op)is ast.Not:return not x
    return checked(x if type(n.op)is ast.UAdd else -x)
   if type(n)is ast.BinOp:
    x,y=v(n.left),v(n.right);op=type(n.op)
    if op is ast.Add:return checked(x+y)
    if op is ast.Sub:return checked(x-y)
    if op is ast.Mult:return checked(x*y)
    if y==0:raise ReferenceUnknown('independent division by zero')
    return checked(x//y if op is ast.FloorDiv else x%y)
   if type(n)is ast.BoolOp:return all(v(x)for x in n.values)if type(n.op)is ast.And else any(v(x)for x in n.values)
   if type(n)is ast.Compare:
    x,y=v(n.left),v(n.comparators[0]);op=type(n.ops[0])
    if op is ast.Eq:return x==y
    if op is ast.NotEq:return x!=y
    if op is ast.Lt:return x<y
    if op is ast.LtE:return x<=y
    if op is ast.Gt:return x>y
    return x>=y
   if type(n)is ast.IfExp:return v(n.body)if v(n.test)else v(n.orelse)
   raise RuntimeError('unvalidated formula node')
  out=v(self.root);require(type(out)is bool if self.output_type=='bool'else i64(out),'typed independent result');return out
def plan(doc,spec_sha):
 require(type(doc)is dict and set(doc)=={'schema','ports','scenarios','limit','reference','expected_expression'}and doc['schema']==SCHEMA,'exact boundary spec schema')
 ports=doc['ports'];limit=doc['limit'];sc=doc['scenarios']
 require(type(ports)is dict and 1<=len(ports)<=8 and all(type(n)is str and n.isascii()and n.isidentifier() and not n.startswith('_')for n in ports),'bounded explicit ASCII input names')
 require(type(limit)is int and 1<=limit<=MAX_CASES,'original impact allows at most 16 cases')
 names=sorted(ports);types={};critical={};edges={};card=1
 for k in names:
  d=ports[k];require(type(d)is dict,'typed independent port descriptor');t=d.get('type');types[k]=t
  if t=='i64':
   require(set(d)=={'type','min','max','critical'}and i64(d['min'])and i64(d['max'])and d['min']<=d['max'],'explicit inclusive i64 interval')
   lo,hi=d['min'],d['max'];cs=d['critical'];require(type(cs)is list and len(cs)<=16 and all(i64(x) and lo<=x<=hi for x in cs)and len(set(cs))==len(cs),'explicit bounded critical values')
   critical[k]=list(dict.fromkeys(y for x in cs for y in (x,x-1,x+1)if lo<=y<=hi));edges[k]=list(dict.fromkeys((lo,hi,(lo+hi)//2)));card*=hi-lo+1
  elif t=='bool':
   require(set(d)=={'type','values'}and type(d['values'])is list and 1<=len(d['values'])<=2 and all(type(x)is bool for x in d['values'])and len(set(d['values']))==len(d['values']),'explicit Bool domain');critical[k]=[];edges[k]=d['values'];card*=len(d['values'])
  else:raise ValueError('only i64/Bool boundary input supported')
 require(type(sc)is list and 1<=len(sc)<=8,'1..8 explicit complete scenarios')
 def within(a):
  if type(a)is not dict or set(a)!=set(names):return False
  return all((i64(a[k])and ports[k]['min']<=a[k]<=ports[k]['max'])if types[k]=='i64'else type(a[k])is bool and a[k]in ports[k]['values']for k in names)
 require(all(within(a)for a in sc)and len({H(C(a))for a in sc})==len(sc),'exact distinct in-domain scenarios')
 ref=doc['reference'];expr=doc['expected_expression']
 if expr is None:require(ref is None,'no invented reference label without formula');model=None
 else:require(type(ref)is str and 0<len(ref)<=256,'name caller-authored independent business reference');model=Formula(expr,types)
 # Keep baseline scenarios first, then local explicit branch/boundary cues,
 # then axis endpoints and midpoint. No fabricated branch predictions.
 generated=[]
 for a in sc:generated.append((a,'explicit_scenario'))
 for arr,label in ((critical,'caller_critical_and_adjacent'),(edges,'interval_endpoints_or_midpoint')):
  for a in sc:
   for k in names:
    for v in arr[k]:generated.append(({**a,k:v},label+':'+k))
 uniq=list(unique_dicts(generated));chosen=uniq[:limit];cases=[];rows=[]
 for a,reason in chosen:
  x={'args':a};row={'args':a,'selection':reason,'reference_status':'UNKNOWN_NO_INDEPENDENT_EXPECTED'}
  if model is not None:
   try:exp=model.run(a)
   except ReferenceUnknown as e:row.update(reference_status='UNKNOWN_REFERENCE_EVALUATION',reason=str(e))
   else:x.update(expected=exp,reference=ref);row.update(reference_status='EXPLICIT_INDEPENDENT_EXPECTED',expected=exp)
  rows.append(row);cases.append(x)
 cases_doc={'cases':cases};report={'schema':PLAN,'input_spec_sha256':spec_sha,'reference':ref,'reference_formula_present':expr is not None,'reference_formula_sha256':None if expr is None else H(expr.encode()),'domain_cardinality_decimal':str(card),'bounded_candidate_count':len(uniq),'selected_count':len(chosen),'unselected_generated_candidates':len(uniq)-len(chosen),'coverage':'UNKNOWN_OTHER_INPUTS_AND_PATHS','approval_granted':False,'cases_sha256':H(C(cases_doc)),'cases':cases,'selection':rows,'semantics':'independent explicit i64/Bool expression; // floor, % corresponding remainder; checked intermediates; no inference from program outputs'}
 return report,cases_doc
def summarize(p,r,pin):
 require(type(p)is dict and p.get('schema')==PLAN and p.get('approval_granted')is False and type(p.get('cases'))is list and 1<=len(p['cases'])<=MAX_CASES and p.get('selected_count')==len(p['cases']) and H(C({'cases':p['cases']}))==p['cases_sha256'],'exact finite boundary plan cases')
 require(type(pin)is dict and set(pin)=={'store_id','revision','snapshot_sha256','source_schema','source_sha256'}and type(pin['revision'])is int and pin['revision']>=1 and all(type(pin[k])is str for k in ('store_id','snapshot_sha256','source_schema','source_sha256')),'explicit original impact ProgramPin')
 require(type(r)is dict and r.get('ok')is True and r.get('schema')=='bind.source-local-impact-v1' and r.get('program')==pin and r.get('coverage_of_other_inputs')=='UNKNOWN'and r.get('business_approval_granted')is False and r.get('committed')is False and r.get('host_granted')is False,'exact current original read-only source-local impact response')
 probes=r.get('probes');require(type(probes)is list and len(probes)==len(p['cases']),'same exact selected inputs')
 rows=[]
 for c,z in zip(p['cases'],probes):
  require(z['args']==c['args'],'actual original observation input differs')
  b=z.get('base',{});q=z.get('candidate',{});observed=b.get('status')==q.get('status')=='OBSERVED'
  row={'args':c['args'],'observed_change':z['observed_change'],'exact_input_coverage':z['exact_input_coverage']}
  if observed:
   require(z['observed_change']==('NO_CHANGE_AT_THIS_INPUT'if C(b['value'])==C(q['value'])else 'CHANGED_AT_THIS_INPUT'),'original actual change label differs')
  if 'expected' not in c:
   require(z.get('business_truth') in ('UNKNOWN_NO_INDEPENDENT_EXPECTED','UNKNOWN'),'unreferenced probe must not claim business match/conflict')
   row['status']='UNKNOWN_NO_INDEPENDENT_EXPECTED'
  else:
   require(z['independent_supplied_expected']==c['expected']and z['reference']==c['reference'],'actual original independent reference mismatch')
   row['expected']=c['expected']
   if not observed:row['status']='UNKNOWN_INCOMPLETE_ACTUAL'
   else:
    old=b['value'];new=q['value'];expected=c['expected']
    if not ((i64(old)or type(old)is bool)and(i64(new)or type(new)is bool)):
     row.update(status='UNKNOWN_UNSUPPORTED_SCALAR_RESULT',base_value_sha256=H(C(old)),candidate_value_sha256=H(C(new)));rows.append(row);continue
    bm=type(old)is type(expected)and old==expected;nm=type(new)is type(expected)and new==expected
    require(z['base_matches_supplied_reference']==bm and z['business_truth']==('MATCHES_SUPPLIED_REFERENCE'if nm else 'CONFLICTS_WITH_SUPPLIED_REFERENCE'),'original reference comparison mismatch')
    row.update(status='MATCH_AT_PROBE'if bm and nm else 'NEW_CONFLICT_AT_PROBE'if bm and not nm else 'CANDIDATE_FIX_AT_PROBE'if nm else 'BOTH_CONFLICT_AT_PROBE',base=old,candidate=new)
  if observed and 'base'not in row:
   if all(i64(a)or type(a)is bool for a in (b['value'],q['value'])):row.update(base=b['value'],candidate=q['value'])
   else:row.update(base_value_sha256=H(C(b['value'])),candidate_value_sha256=H(C(q['value'])))
  rows.append(row)
 conflicts=[z for z in rows if z['status']=='NEW_CONFLICT_AT_PROBE']or[z for z in rows if z['status']=='BOTH_CONFLICT_AT_PROBE']
 return {'schema':'bind-independent-boundary-probe-summary-v1','program':pin,'existing_gate':r['existing_gate'],'candidate_source_sha256':r['candidate_source_sha256'],'anchor':r['anchor'],'selected_count':len(rows),'first_counterexample':conflicts[0]if conflicts else None,'result':'COUNTEREXAMPLE_TO_SUPPLIED_REFERENCE'if conflicts else 'NO_COUNTEREXAMPLE_AMONG_COMPLETE_REFERENCED_OBSERVATIONS'if all(z['status']in ('MATCH_AT_PROBE','CANDIDATE_FIX_AT_PROBE')for z in rows)else 'UNKNOWN_INCOMPLETE_INDEPENDENT_OBSERVATION','coverage_of_other_inputs_and_paths':'UNKNOWN','all_inputs_proved':False,'approval_granted':False,'committed':False,'receipt_scope':'compares supplied original impact receipt against separate planned expectations; no independent live Store authentication','rows':rows}
def main():
 a=argparse.ArgumentParser(description=__doc__);s=a.add_subparsers(dest='op',required=True);p=s.add_parser('plan')
 for n in ('spec','cases','plan'):p.add_argument('--'+n,required=True,type=P)
 q=s.add_parser('summarize')
 for n in ('plan','impact','pin'):q.add_argument('--'+n,required=True,type=P)
 v=a.parse_args()
 if v.op=='plan':
  require(len({x.absolute()for x in (v.spec,v.cases,v.plan)})==3,'separate exact input and new output files')
  for out in (v.cases,v.plan):require(not os.path.lexists(out),'new explicit output required')
  d,h=read(v.spec);p,c=plan(d,h);write_new(v.cases,c);write_new(v.plan,p);print(json.dumps({'ok':True,'plan':str(v.plan.absolute()),'cases_file':str(v.cases.absolute()),'selected_count':p['selected_count'],'unselected_generated_candidates':p['unselected_generated_candidates'],'coverage':p['coverage'],'approval_granted':False},sort_keys=True))
 else:
  p,ph=read(v.plan);r,rh=read(v.impact,4*1024*1024);pin,pinh=read(v.pin,65536);print(json.dumps({**summarize(p,r,pin),'supplied_raw_receipts':{'plan_sha256':ph,'impact_sha256':rh,'pin_sha256':pinh}},sort_keys=True))
if __name__=='__main__':
 try:main()
 except (ValueError,OSError,TypeError,KeyError,SyntaxError)as e:print(json.dumps({'ok':False,'code':'E_INDEPENDENT_PROBE','error':str(e),'approval_granted':False,'committed':False}));sys.exit(2)
