"""Generate (never approve/execute) smallest independently specified structured
CSV test proposals from two exact local checked guard changes and an explicit
finite synthetic rule/template domain. Root verification is a separate stage.
"""
from pathlib import Path
import csv,io,tempfile
from experiments.object_view import need,sha
import standard_locked_rule_coverage_gap as gap
import standard_locked_paired_connection_diagnosis as pair
import standard_locked_workflow_goal_review as flow
import standard_locked_typed_goal_review as typed
import branch_witness as smt
from standard_goal_workflow import raw,save,prior
SCHEMA='bind.standard-locked-structured-rule-witness-v1'
RULE='bind.explicit-finite-structured-weight-rule-v1'
PINS={'gap':'b1ce0e3a24f25c274dfd4a26224e6d72d8ed1535a2ccd45741fb1eef600a6eff','pair':'81124cee5943256d75ebec22fad8c130672afcbd39ff417215194c54c1470e6d','flow':'b72729adbdb41021d22f3859da55abb8679a29a813fcee19f2ac921e361e6dd4','typed':'02fd15bcc091e115b2888bdc410bcffa4d2cbd1a515744998b25ef801fe03213','smt':'0161d9b83e5cbbc4de04e126e2a56ac4234d3827c715944e65f6b971e21ab4dd'}
VARS=('order_grams','receipt_grams');SYM=dict(zip(VARS,('p0','p1')));OPS={'eq':'=','ne':'distinct','gt':'>','ge':'>=','lt':'<','le':'<='}

def register(subs):
 p=subs.add_parser('standard-locked-structured-rule-witness',help='generate lex-min novel pure one-row CSV test proposal from explicit finite rules and exact checked local comparisons; never execute or approve generated inputs')
 for k in ('workspace','pin','request','rule','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--rule-sha256',required=True);p.add_argument('--max-queries',type=int,default=96);p.add_argument('--solver-ms',type=int,default=250)

def scalar(v):return type(v)is int and smt.LO<=v<=smt.HI

def check_template(s,header,var):
 need(type(s)is str and s.isascii()and 1<=len(s)<=2048 and s.count('{'+var+'}')==1 and s.count('{')==s.count('}')==1,'E_SCOPE','one exact ASCII literal row and one explicit scalar placeholder required')
 try:r=list(csv.reader(io.StringIO(s,newline=''),strict=True))
 except csv.Error:need(False,'E_SCOPE','invalid explicit CSV template')
 need(len(r)==2 and r[0]==header and len(r[1])==len(header)and r[1][header.index('weight_kg')]=='{'+var+'}','E_SCOPE','exact single data row weight field template only')
 need(s.endswith('\r\n'),'E_SCOPE','exact canonical CRLF template')

def validate_rule(d):
 need(type(d)is dict and set(d)=={'schema','root_def_id','original_policy_sha256','provenance','domain','minimization','input_template','independent_rules','expected_new_witness_claim'}and d['schema']==RULE,'E_SCOPE','explicit previously specified finite structured rule only')
 need(type(d['root_def_id'])is str and type(d['provenance'])is dict and type(d['expected_new_witness_claim'])is str and type(d['domain'])is dict and set(d['domain'])==set(VARS)and d['minimization']==list(VARS),'E_SCOPE','explicit two scalar fields and lex objective')
 for n,x in d['domain'].items():need(type(x)is dict and set(x)=={'min','max'}and type(x['min'])is type(x['max'])is int and 0<=x['min']<=x['max']<=1000000000,'E_SCOPE','explicit bounded nonnegative grams')
 t=d['input_template'];need(type(t)is dict and set(t)=={'year','month','orders_utf8','receipt_batches_utf8','encoding'}and t['encoding']=='nonnegative grams represented exactly as quotient decimal kilograms plus three decimal fraction digits'and type(t['year'])is type(t['month'])is int and 1970<=t['year']<=9999 and 1<=t['month']<=12 and type(t['receipt_batches_utf8'])is list and len(t['receipt_batches_utf8'])==1,'E_SCOPE','explicit one order and receipt batch, fixed scale encoding')
 check_template(t['orders_utf8'],['po','sku','due','weight_kg','unit_price'],VARS[0]);check_template(t['receipt_batches_utf8'][0],['receipt','date','po','sku','weight_kg','unit_price','note'],VARS[1])
 rows=d['independent_rules'];need(type(rows)is list and 1<=len(rows)<=2 and all(type(x)is dict and set(x)=={'id','selected_independent_role','when','expected'}and prior.valid_id(x['id'])and x['selected_independent_role']in VARS and type(x['when'])is list and 1<=len(x['when'])<=4 for x in rows)and len({x['id']for x in rows})==len(rows),'E_SCOPE','explicit finite independent rule observations only')
 for x in rows:
  need(all(type(c)is dict and set(c)=={'variable','comparison','literal'}and c['variable']in VARS and c['comparison']in OPS and scalar(c['literal'])for c in x['when']),'E_SCOPE','explicit bounded scalar rule predicates only')
 return d

def render(d,v):
 need(set(v)==set(VARS)and all(type(x)is int and d['domain'][k]['min']<=x<=d['domain'][k]['max']for k,x in v.items()),'E_EVIDENCE','solver model outside independent domain')
 def enc(x):return str(x//1000)+'.'+f'{x%1000:03d}'
 t=d['input_template'];return {'year':t['year'],'month':t['month'],'orders':list(t['orders_utf8'].replace('{order_grams}',enc(v[VARS[0]])).encode('ascii')),'receipt_batches':[list(t['receipt_batches_utf8'][0].replace('{receipt_grams}',enc(v[VARS[1]])).encode('ascii'))]}

def compare_shape(old,new,sites):
 # The full compiler-independent checked IR must differ only in the two
 # chosen exact literal values. No arbitrary symbolic root-dataflow claim.
 a,b=old['ir'],new['ir'];need(a['schema']==b['schema']==5 and {k:v for k,v in a.items()if k!='functions'}=={k:v for k,v in b.items()if k!='functions'} and len(a['functions'])==len(b['functions']),'E_SCOPE','exact checked schema5 structure')
 differences={}
 for f,g in zip(a['functions'],b['functions']):
  need({k:v for k,v in f.items()if k!='code'}=={k:v for k,v in g.items()if k!='code'}and len(f['code'])==len(g['code']),'E_SCOPE','checked definition structure changed')
  for i,j in zip(f['code'],g['code']):
   if i!=j:differences[(f['id'],i['pc'])]=(f,g,i,j)
 need(len(differences)==2,'E_SCOPE','exactly two checked instruction changes required')
 result=[]
 for s in sites:
  owner=s['owner_definition'];lp=prior.path_text(owner,s['leaf_path']);cp=prior.path_text(owner,s['leaf_path'][:-2]);bp=s['branch_path']
  xs=[(key,z)for key,z in differences.items()if key[0]==owner and z[2]['path']==lp];need(len(xs)==1,'E_SCOPE','missing exact selected checked literal')
  key,(f,g,i,j)=xs[0];pc=i['pc'];co=f['code'];nc=g['code'];need(1<=pc<len(co)-2,'E_SCOPE','selected checked comparison shape')
  l,c,br=co[pc-1],co[pc+1],co[pc+2]
  need(i['op']==j['op']=='const'and i['literal']==s['old_literal']['value']and j['literal']==s['new_literal']['value']and {k:v for k,v in i.items()if k!='literal'}=={k:v for k,v in j.items()if k!='literal'}and l['op']=='load'and 0<=l['a']<len(f['locals'])and f['locals'][l['a']]==s['local_ref']and c['op']=='prim'and c['primitive']==s['comparison']and c['path']==cp and c['b']==2 and br['op']=='jump_false'and br['path']==bp and all(co[q]==nc[q]for q in (pc-1,pc+1,pc+2))and not f['effect_mask']and not f['may_pause']and not f['type_params'],'E_SCOPE','exact checked local load/literal/compare/jump shape absent')
  result.append({'variable':s['variable'],'owner_definition':owner,'node_id':s['node_id'],'condition_node_id':s['condition_node_id'],'branch_node_id':s['branch_node_id'],'branch_path':bp,'checked_pc':br['pc'],'true_successor_pc':br['pc']+1,'false_successor_pc':br['a'],'comparison':s['comparison'],'old_literal':i['literal'],'candidate_literal':j['literal'],'old_checked_slice_sha256':sha(co[pc-1:pc+3]),'candidate_checked_slice_sha256':sha(nc[pc-1:pc+3])})
 return result

def relation(op,var,n):return smt.expr(OPS[op],var,smt.integer(n))
def test_pred(op,v,n):return {'eq':v==n,'ne':v!=n,'gt':v>n,'ge':v>=n,'lt':v<n,'le':v<=n}[op]

class Budget:
 def __init__(self,limit,ms):self.limit=limit;self.ms=ms;self.rows=[];self.solver=None
 def run(self,g,model=False):
  if len(self.rows)>=self.limit:return {'status':'unknown','reason':'explicit solver query budget'}
  try:
   if self.solver is None:self.solver=smt.Solver([('p0','Int'),('p1','Int')],self.ms)
   z=self.solver.run(g,model)
  except OSError:z={'status':'unknown','reason':'solver unavailable'}
  self.rows.append(z);return z

def solve_rule(d,row,sites,budget,original):
 dom=d['domain'];s=next(z for z in sites if z['variable']==row['selected_independent_role'])
 guards=[smt.expr('and',smt.expr('<=',smt.integer(dom[k]['min']),SYM[k]),smt.expr('<=',SYM[k],smt.integer(dom[k]['max'])))for k in VARS]
 guards +=[relation(x['comparison'],SYM[x['variable']],x['literal'])for x in row['when']]
 guards +=[relation(s['comparison'],SYM[s['variable']],s['old_literal']),smt.expr('not',relation(s['comparison'],SYM[s['variable']],s['candidate_literal']))]
 excluded=[]
 # Exclude any exact already-approved root cases by concrete model, not by
 # assuming arbitrary CSV bytes can be inverted. Bound exclusions and queries.
 for _ in range(32):
  base=guards+[smt.expr('or',*[smt.expr('distinct',SYM[k],smt.integer(v[k]))for k in VARS])for v in excluded]
  q=budget.run(base,True)
  if q['status']!='sat':
   return {'rule_id':row['id'],'status':'UNKNOWN','reason':'no model or budget/solver unknown in explicit local domain; no global unreachability','local_query':q,'excluded_original_models':excluded}
  model={k:q['model'][SYM[k]]for k in VARS}
  fixed=[]
  for k in VARS:
   lo,hi=dom[k]['min'],model[k]
   need(type(hi)is int and lo<=hi<=dom[k]['max'],'E_EVIDENCE','SAT model outside exact domain')
   while lo<hi:
    m=(lo+hi)//2;z=budget.run(base+fixed+[smt.expr('<=',SYM[k],smt.integer(m))],True)
    if z['status']=='unknown':return {'rule_id':row['id'],'status':'UNKNOWN','reason':'lex minimum not proved within query/SMT budget','local_query':z,'excluded_original_models':excluded}
    if z['status']=='unsat':lo=m+1
    else:
     model={n:z['model'][SYM[n]]for n in VARS};hi=model[k];need(lo<=hi<=m,'E_EVIDENCE','bounded model violates min query')
   fixed.append(smt.expr('=',SYM[k],smt.integer(lo)))
   # A final model with all preceding values fixed is used to minimize the
   # next component; no incorrect model from an unfixed earlier optimum.
   z=budget.run(base+fixed,True)
   if z['status']!='sat':return {'rule_id':row['id'],'status':'UNKNOWN','reason':'exact lex component model missing','local_query':z,'excluded_original_models':excluded}
   model={n:z['model'][SYM[n]]for n in VARS};need(model[k]==lo,'E_EVIDENCE','lex optimum model differs')
  less=smt.expr('or',smt.expr('<','p0',smt.integer(model[VARS[0]])),smt.expr('and',smt.expr('=','p0',smt.integer(model[VARS[0]])),smt.expr('<','p1',smt.integer(model[VARS[1]]))))
  proof=budget.run(base+[less])
  if proof['status']!='unsat':return {'rule_id':row['id'],'status':'UNKNOWN','reason':'strictly smaller lex counterexample not excluded','local_query':proof,'excluded_original_models':excluded}
  need(all(test_pred(x['comparison'],model[x['variable']],x['literal'])for x in row['when'])and test_pred(s['comparison'],model[s['variable']],s['old_literal']) and not test_pred(s['comparison'],model[s['variable']],s['candidate_literal']),'E_EVIDENCE','concrete model differs from independently declared local rule predicate')
  applicable=[q for q in d['independent_rules']if all(test_pred(c['comparison'],model[c['variable']],c['literal'])for c in q['when'])]
  if any(q['expected']!=row['expected']for q in applicable):return {'rule_id':row['id'],'status':'UNKNOWN','reason':'overlapping independent rules specify conflicting outcomes at the minimum; no expected value selected','conflicting_rule_ids':[q['id']for q in applicable],'model_not_proposed':model,'strictly_smaller_unsat':proof}
  args=render(d,model);key=(d['root_def_id'],sha(args))
  if key in original:excluded.append(model);continue
  return {'rule_id':row['id'],'status':'LEX_MINIMUM_NEW_INPUT_PROPOSAL','model':model,'lex_order':list(VARS),'strictly_smaller_unsat':proof,'excluded_original_models':excluded,'selected_checked_branch':s,'candidate_gate_case_suggestion':{'id':'generated-diagnostic-'+row['id'],'entry':d['root_def_id'],'args':args,'expected':row['expected']},'args_sha256':key[1],'original_gate_member':False,'approval_status':'NOT_APPROVED_NOT_EXECUTED'}
 return {'rule_id':row['id'],'status':'UNKNOWN','reason':'bounded original-input exclusion limit'}

def invoke(a,Workspace,exact_config,read_json,cli):
 need(all(raw(m.__file__)==PINS[k]for k,m in [('gap',gap),('pair',pair),('flow',flow),('typed',typed),('smt',smt)]),'E_ENGINE','exact prior scope/compiler/SMT components')
 cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')==typed.PROFILE,'E_SCOPE','exact pure ordinary locked project only')
 need(1<=a.max_queries<=128 and 1<=a.solver_ms<=1000,'E_RESOURCE','explicit bounded lex SMT budget')
 r=read_json(a.request);rh=raw(a.request);d=validate_rule(read_json(a.rule));dh=raw(a.rule)
 need(type(r)is dict and set(r)=={'schema','rule_sha256','sites'}and r['schema']==SCHEMA and rh==a.request_sha256 and dh==r['rule_sha256']==a.rule_sha256 and type(r['sites'])is list and len(r['sites'])==2 and all(type(x)is dict and set(x)=={'variable','edit'}and x['variable']in VARS for x in r['sites'])and {x['variable']for x in r['sites']}==set(VARS),'E_SCOPE','exact declared independent rule hash and explicit role-to-site mapping')
 need(not a.output.exists(),'E_OUTPUT','new private suggestion directory');out=a.output;out.mkdir();ws=Workspace(cfg,write=False)
 try:
  import flat_profile
  pin=read_json(a.pin);snap=ws.read(pin);scope=typed.scope(ws,snap);need(d['original_policy_sha256']==scope['approved_policy_sha256'],'E_STALE','exact original policy identity differs')
  g=snap['gate'];src=snap['source'];reg=snap['relation_report']['identity_registry'];proof=snap['relation_report']['library_lock_provenance']
  sites=gap.inspect(snap,[x['edit']for x in r['sites']],proof)
  for s,x in zip(sites,r['sites']):s['variable']=x['variable']
  b,ch=pair.compound(snap,sites,[s['new_literal']for s in sites],proof,{});p=ws.impl.engine.prepare(b,pin['revision']+1);flat_profile.approval.require_approved(p['impact'])
  with tempfile.TemporaryDirectory(prefix='structured-rule-check-only-',dir=out)as td:
   t=flow.transport(ws,src,pin['revision'],{'standard_source_sha256':sha(src),'transport_source_sha256':g['transport_source_sha256'],'checked_ir_sha256':g['checked']['checked_ir_sha256']},Path(td)/'original',reg)
   n=flow.transport(ws,b,pin['revision']+1,{'standard_source_sha256':sha(b),'transport_source_sha256':p['transport_source_sha256'],'checked_ir_sha256':p['check']['checked_ir_sha256']},Path(td)/'candidate',reg)
   f=t['ir']['functions'][t['ir']['entry']];nfn=n['ir']['functions'][n['ir']['entry']]
   need(t['root']==n['root']==d['root_def_id']and f['returns']==nfn['returns']and typed.check_type(f['returns'])and {q['id']:q['type']for q in f['ports']}=={'year':'i64','month':'i64','orders':{'list':'i64'},'receipt_batches':{'list':{'list':'i64'}}},'E_SCOPE','exact checked structured root input and closed result')
   for row in d['independent_rules']:need(typed.validate_value(f['returns'],row['expected']),'E_TYPE','explicit independent expected complete value fails checked type')
   try:checked=compare_shape(t,n,sites);shape_error=None
   except Exception as e:
    if getattr(e,'code',None)!='E_SCOPE':raise
    checked=[];shape_error=str(e)
   original_transport=t['receipt'];candidate_transport=n['receipt']
  frozen=save(out/'independent-rule-and-checked-sites-before-solver.json',{'program':pin,'request_sha256':rh,'rule_sha256':dh,'explicit_rule':d,'checked_sites':checked,'original_transport':original_transport,'candidate_transport':candidate_transport,'original_policy_sha256':scope['approved_policy_sha256'],'no_execution_or_input_approval':True});fh=raw(frozen)
  budget=Budget(a.max_queries,a.solver_ms);existing={(q['entry'],sha(q['args']))for q in ws.impl.policy.doc['cases']}
  results=[]
  if checked:
   for row in d['independent_rules']:
    need(raw(frozen)==fh,'E_PIN','independent declaration changed before solver')
    results.append(solve_rule(d,row,checked,budget,existing))
  need(ws.read(pin)==snap and typed.scope(ws,snap)==scope and raw(frozen)==fh and raw(a.rule)==dh and raw(a.request)==rh,'E_STALE','original authority or explicitly selected independent rule changed')
  rep={'ok':True,'schema':'bind.standard-locked-structured-rule-witness-report-v1','program':pin,'status':'VERIFIED_LOCAL_LEX_MINIMUM_PROPOSALS_NOT_APPROVED'if results and all(x['status']=='LEX_MINIMUM_NEW_INPUT_PROPOSAL'for x in results)else'UNKNOWN','reason':shape_error,'rule_sha256':dh,'original_policy_sha256':scope['approved_policy_sha256'],'original_gate_cases':len(g['cases']),'explicit_domain_cardinality_decimal':str((d['domain'][VARS[0]]['max']-d['domain'][VARS[0]]['min']+1)*(d['domain'][VARS[1]]['max']-d['domain'][VARS[1]]['min']+1)),'checked_sites':checked,'original_transport':original_transport,'candidate_transport':candidate_transport,'candidate_source_sha256':sha(b),'results':results,'solver_query_count':len(budget.rows),'solver_queries':budget.rows,'generated_inputs_executed':False,'original_gate_reexecuted':False,'approval_granted':False,'publication':'NOT_PUBLISHED','scope':'minimum over declared finite local integer predicates + explicit single-row fixed-decimal CSV template model only; no root reachability proof until separately approved actual inputs, no complete positive outcome inference, no global unreachability'}
  save(out/'standard-locked-structured-rule-witness.json',rep);return rep,0
 finally:ws.close()
