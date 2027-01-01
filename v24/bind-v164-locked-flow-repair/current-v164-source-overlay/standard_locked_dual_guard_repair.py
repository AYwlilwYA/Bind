"""Infer two explicit local checked i64 guard thresholds from separately
approved finite pure diagnostics and actual scalar producer/match/branch
evidence. No automatic approval, accepted revision or publishable token."""
from pathlib import Path
import tempfile,shutil
from experiments.object_view import need,sha
import standard_locked_rule_coverage_gap as gap
import standard_locked_paired_connection_diagnosis as pair
import standard_locked_workflow_goal_review as flow
import standard_locked_typed_goal_review as typed
import standard_locked_branch_goal_review as branch
import branch_witness as smt
from standard_goal_workflow import raw,save,prior
from goal_leaf_profile import selector
SCHEMA='bind.standard-locked-dual-guard-repair-v1'
PINS={'gap':'b1ce0e3a24f25c274dfd4a26224e6d72d8ed1535a2ccd45741fb1eef600a6eff','pair':'81124cee5943256d75ebec22fad8c130672afcbd39ff417215194c54c1470e6d','flow':'b72729adbdb41021d22f3859da55abb8679a29a813fcee19f2ac921e361e6dd4','typed':'02fd15bcc091e115b2888bdc410bcffa4d2cbd1a515744998b25ef801fe03213','branch':'acc82a77b0b7aef4ce7f6684bf360e4877e29a375f50fc6898cfd4932263256b','smt':'0161d9b83e5cbbc4de04e126e2a56ac4234d3827c715944e65f6b971e21ab4dd'}
OPS={'eq':'=','ne':'distinct','gt':'>','ge':'>=','lt':'<','le':'<='}

def register(subs):
 p=subs.add_parser('standard-locked-dual-guard-repair',help='explicit two local i64 threshold repair family, independent approved diagnostics and actual checked scalar matched-return evidence; never publish')
 for k in ('workspace','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--trace-limit',type=int,default=16384);p.add_argument('--budget',type=int,default=4000000);p.add_argument('--solver-ms',type=int,default=250);p.add_argument('--max-queries',type=int,default=2)

def predicate(op,v,k):return {'eq':v==k,'ne':v!=k,'gt':v>k,'ge':v>=k,'lt':v<k,'le':v<=k}[op]

def checked_sites(t,sites,literals):
 """Narrow direct scalar child publication immediately matched into the
 exact slot read by the selected first Ok-arm branch. No general dataflow."""
 ir=t['ir'];fmap={f['id']:f for f in ir['functions']};ix={f['index']:f for f in ir['functions']};out=[]
 for s,k in zip(sites,literals):
  f=fmap[s['owner_definition']];co=f['code'];bs=[i for i in co if i['path']==s['branch_path']and i['op']=='jump_false']
  need(len(bs)==1,'E_SCOPE','unique selected checked branch required');br=bs[0];pc=br['pc'];need(pc>=4,'E_SCOPE','local branch prefix absent')
  load,li,op=co[pc-3:pc];need(load['op']=='load'and 0<=load['a']<len(f['locals'])and f['locals'][load['a']]==s['local_ref']and li['op']=='const'and li['literal']==k and li['path']==prior.path_text(s['owner_definition'],s['leaf_path'])and op['op']=='prim'and op['primitive']==s['comparison']and op['b']==2 and not f['effect_mask']and not f['may_pause']and not f['type_params'],'E_SCOPE','exact local checked load/literal/comparison shape')
  # Immediate successful match target of the unique direct child call.
  mm=[m for m in co if m['op']=='match'and m['type']=={'sum':{'Error':'unit','Ok':'i64'}}and any(q['case']=='Ok'and q['target_pc']==pc-3 and q['bind_slot']==load['a']for q in m['arms'])]
  need(len(mm)==1,'E_SCOPE','unique exact Ok i64 match binder into selected slot')
  m=mm[0];mpc=m['pc'];need(mpc>=1 and mpc<pc-3 and co[mpc-1]['op']=='call'and co[pc-4]['op']in ('jump','end'),'E_SCOPE','direct callee result and no fallthrough into selected arm')
  call=co[mpc-1];callee=ix[call['a']]
  need(callee['returns']==m['type']and callee['exits']==['value']and not callee['effect_mask']and not callee['may_pause']and not callee['type_params'],'E_SCOPE','checked exact pure typed scalar producer')
  for q in co:
   targets=([q['a']]if q['op'] in ('jump','jump_false')else[q2['target_pc']for q2 in q['arms']]if q['op']=='match'else[])
   need(not any(pc-3<=z<=pc for z in targets)or q==m and [z for z in targets if pc-3<=z<=pc]==[pc-3],'E_SCOPE','alternate entry into checked scalar comparison')
  out.append({'node_id':s['node_id'],'branch_node_id':s['branch_node_id'],'owner':s['owner_definition'],'branch_path':s['branch_path'],'branch_pc':pc,'comparison':s['comparison'],'literal':k,'slot':load['a'],'match_pc':mpc,'match_path':m['path'],'call_pc':call['pc'],'call_path':call['path'],'callee':callee['id'],'true_successor_pc':pc+1,'false_successor_pc':br['a'],'checked_prefix_sha256':sha(co[pc-3:pc+1])})
 return out

def payload_at(t,loc,event,acts,returns,events):
 ctx=event['context'];seq=event['seq'];need(ctx in acts and acts[ctx]['definition']==loc['owner'],'E_EVIDENCE','selected actual branch activation identity')
 byseq={e['seq']:e for e in events}
 m=byseq.get(seq-1);r=byseq.get(seq-2)
 if not m or not r:return None
 if not(m['kind']=='match'and m['context']==ctx and m['definition']==loc['owner']and m['pc']==loc['match_pc']and m['path']==loc['match_path']and m['case']=='Ok'and m['successor_pc']==loc['branch_pc']-3 and r['kind']=='return'and r['definition']==loc['callee']and r['parent_context']==ctx and r['exit']=='value'):return None
 child=acts.get(r['context']);ret=returns.get(r['context'])
 if not child or ret!=r or child['parent_context']!=ctx or not child.get('inputs_complete') or child.get('callsite')!={'definition':loc['owner'],'kind':'call','path':loc['call_path'],'pc':loc['call_pc']}:return None
 v=r.get('value',{});x=v.get('payload',{})
 if v.get('kind')!='sum'or v.get('case')!='Ok'or v.get('payload_complete') is not True or type(x)is not dict or set(x)!={'kind','value'}or x['kind']!='i64'or type(x['value'])is not int:return None
 need(event['condition']==predicate(loc['comparison'],x['value'],loc['literal']),'E_EVIDENCE','actual checked local predicate disagrees with complete scalar producer payload')
 return {'branch_node_id':loc['branch_node_id'],'node_id':loc['node_id'],'branch_pc':loc['branch_pc'],'owner_context':ctx,'callee_context':child['context'],'callee':loc['callee'],'callsite':child['callsite'],'actual_callee_input':child['inputs']if child.get('inputs_complete') else None,'actual_return_seq':r['seq'],'actual_match_seq':m['seq'],'actual_branch_seq':seq,'matched_slot':loc['slot'],'actual_i64_operand':x['value'],'actual_condition':event['condition'],'scope':'actual scalar child return plus exact immediate checked match arm binding/load; no arbitrary inferred dataflow'}

def observe(t,locs,g,tdoc,bg,bdoc,p,a):
 p.mkdir();args=save(p/'args.json',g['args']);case,expected=gap.exact_expected(tdoc,g['args'],t['type']);cr=[q for q in bdoc['cases']if q['input_sha256']==sha(g['args'])];need(len(cr)==1 and bdoc['root_def_id']==t['root'],'E_PIN','exact independent branch case')
 expected_by={}
 for c in bdoc['channels']:
  s=selector(c);x=[z for z in locs if z['owner']==s['def_id']and z['branch_path']==s['source_path']];need(len(x)==1,'E_SCOPE','exact independent selected guard branch')
  v=[q['value']for q in cr[0]['observations'][c['id']]];need(len(v)<=1,'E_SCOPE','single exact occurrence per selected site per input only');expected_by[x[0]['branch_node_id']]=v
 xs=[]
 for name,file,key,h in [('source',t['sp'],'--expect-source-sha',t['s']),('ir',t['ip'],'--expect-ir-sha',t['h'])]:
  v,rc=prior.command(None,name,[t['core'],'run'if name=='source'else'run-ir',file,key,h,'--args-file',args,'--revision',t['rev'],'--budget',a.budget,'--trace-limit',a.trace_limit])
  if rc or not v or not v.get('ok')or v.get('status')!='returned':return {'input_sha256':sha(g['args']),'typed_status':'UNKNOWN','branch_status':'UNKNOWN','reason':'actual normal result absent','case_id':case}
  need(v['entry']==t['root']and v['revision']==t['rev']and v['checked_ir_sha256']==t['h']and v['input_raw_sha256']==raw(file)and v['trace']['program'].get('source_sha256'if name=='source'else'checked_ir_sha256')==h,'E_PIN','exact source/IR observation transport')
  xs.append(v)
 x,y=xs;need(prior.outcome(x)==prior.outcome(y)and x['value']==y['value']and typed.validate_value(t['type'],x['value'])and {k:v for k,v in x['trace'].items()if k!='program'}=={k:v for k,v in y['trace'].items()if k!='program'},'E_EVIDENCE','actual complete typed source/IR or trace differs')
 life=[flow.lifecycle(t,z,a.trace_limit)for z in xs];typed_status='MATCH'if x['value']==expected else'CONFLICT'
 result={'input_sha256':sha(g['args']),'case_id':case,'typed_status':typed_status,'independent_expected':expected,'actual_complete_result':x['value'],'source_ir_exact':True,'trace_total_events':x['trace']['total_events'],'actual_trace_sha256':sha(x['trace']),'actual_ir_trace_sha256':sha(y['trace']),'branch_status':'UNKNOWN','branches':[]}
 if None not in life:
  acts,returns=life[0];ev=x['trace']['events'];by=[]
  for loc in locs:
   want=expected_by[loc['branch_node_id']];vs=[e for e in ev if e['kind']=='branch'and e['definition']==loc['owner']and e['pc']==loc['branch_pc']and e['path']==loc['branch_path']]
   proof=[payload_at(t,loc,e,acts,returns,ev)for e in vs];actual=[e['condition']for e in vs]
   status='UNKNOWN'if any(z is None for z in proof)else'MATCH'if actual==want else'CONFLICT'
   by.append({'branch_node_id':loc['branch_node_id'],'expected':want,'actual':actual,'operand_proofs':proof,'status':status})
  result['branches']=by;result['branch_status']='UNKNOWN'if any(z['status']=='UNKNOWN'for z in by)else'CONFLICT'if any(z['status']=='CONFLICT'for z in by)else'MATCH'
 save(p/'actual-dual-guard-observation.json',result);return result

def disk_guard(p):
 need(shutil.disk_usage(p).free>=64*1024*1024,'E_RESOURCE','temporary storage below explicit 64MiB diagnostic safety floor')

def compact_transport(ws,src,rev,lock,p):
 # Same fixed existing transport checks; avoid writing a duplicate full
 # translate stdout. Actual translator and independent loader run unchanged.
 p.mkdir();core=ws.impl.engine.core;b=ws.impl.engine.lower(src);s=sha(b);h=lock['checked_ir_sha256']
 need(lock['standard_source_sha256']==sha(src)and lock['transport_source_sha256']==s and raw(core)==prior.FIXED,'E_PIN','exact original authority source transport/core')
 sp=save(p/'source.json',b);x,rc=prior.command(None,'translate',[core,'translate',sp,'--expect-source-sha',s,'--revision',rev])
 need(rc==0 and x and x.get('ok')and x['independent_transport_verified']and x['checked_ir_sha256']==h==sha(x['ir']),'E_PIN','exact actual independently checked transport')
 ir=x['ir'];f=ir['functions'][ir['entry']]
 need(ir['schema']==5 and not ir['imports']and not ir.get('atomic_regions')and not ir.get('constraints')and all(not fn['effect_mask']and not fn['may_pause']and not fn['requires_atomic']and not fn['type_params']for fn in ir['functions'])and f['exits']==['value'],'E_SCOPE','pure ordinary monomorphic root normal value exit only')
 ip=save(p/'checked-ir.json',ir);y,yr=prior.command(None,'check-ir',[core,'check-ir',ip,'--expect-ir-sha',h,'--revision',rev])
 need(yr==0 and y and y.get('ok')and y['checked_ir_sha256']==y['checked_ir_raw_sha256']==h and y['entry']==f['id']and y['revision']==rev,'E_PIN','independent actual root IR verification')
 rec={**lock,'actual_revision':rev,'entry':f['id'],'core_sha256':raw(core),'checked_functions':len(ir['functions']),'checked_instructions':sum(len(z['code'])for z in ir['functions'])}
 return {'sp':sp,'ip':ip,'core':core,'h':h,'s':s,'rev':rev,'root':f['id'],'receipt':rec,'ir':ir}

def evaluate(ws,snap,src,rev,wire,reg,sites,literals,tg,tv,bg,bv,p,a):
 p.mkdir();disk_guard(p)
 with tempfile.TemporaryDirectory(prefix='dual-guard-checked-',dir=p)as td:
  t=compact_transport(ws,src,rev,wire,Path(td)/'transport');disk_guard(p);f=t['ir']['functions'][t['ir']['entry']]
  need(f['exits']==['value']and not f['type_params']and typed.check_type(f['returns'])and type(f['returns'])is dict and 'sum'in f['returns'],'E_SCOPE','exact closed typed root')
  t['type']=f['returns'];loc=checked_sites(t,sites,literals); bgm={sha(x['args']):x for x in bg};rows=[]
  for g in tg:
   disk_guard(p);q=bgm[sha(g['args'])];rows.append(observe(t,loc,g,tv[g['id']],q,bv[q['id']],p/g['id'],a))
  save(p/'transport-receipt.json',t['receipt']);save(p/'checked-local-guard-sites.json',loc)
  return loc,rows,t['receipt']

def necessary(accepted,bad,locs):
 rows=[];conf=set()
 for a,b in zip(accepted,bad):
  if a.get('branch_status')!='MATCH'or a.get('typed_status')!='MATCH'or b.get('branch_status')=='UNKNOWN'or a['input_sha256']!=b['input_sha256']:continue
  bm={r['branch_node_id']:r for r in b['branches']}
  for r in a['branches']:
   s=bm.get(r['branch_node_id'])
   if s is None or len(r['expected'])!=1 or len(r['operand_proofs'])!=1 or len(s['operand_proofs'])!=1 or r['expected']!=s['expected']:continue
   u,v=r['operand_proofs'][0],s['operand_proofs'][0]
   if not u or not v or u['actual_i64_operand']!=v['actual_i64_operand'] or u['callsite']!=v['callsite'] or u['actual_callee_input']!=v['actual_callee_input']:continue
   k=r['branch_node_id'];rows.append({'input_sha256':a['input_sha256'],'branch_node_id':k,'actual_i64_operand':u['actual_i64_operand'],'independently_expected_condition':r['expected'][0],'accepted_operand_witness':u,'rejected_operand_witness':v})
   if s['status']=='CONFLICT':conf.add(k)
 return rows,sorted(conf)

def solve(family,locs,rows,a):
 decl=[('p0','Int'),('p1','Int')];names={s['branch_node_id']:'p'+str(i)for i,s in enumerate(locs)};by={s['branch_node_id']:s for s in locs};guards=[]
 for n in names.values():guards.extend([smt.expr('<=',smt.integer(family['min']),n),smt.expr('<=',n,smt.integer(family['max']))])
 for r in rows:
  k=r['branch_node_id'];e=smt.expr(OPS[by[k]['comparison']],smt.integer(r['actual_i64_operand']),names[k]);guards.append(e if r['independently_expected_condition']else smt.expr('not',e))
 if {r['branch_node_id']for r in rows}!=set(names):return {'status':'UNKNOWN','reason':'independent exact operand evidence missing one selected threshold'}
 try:s=smt.Solver(decl,a.solver_ms);first=s.run(guards,True)
 except OSError:return {'status':'UNKNOWN','reason':'solver unavailable'}
 z={'status':'UNKNOWN','first':first}
 if first['status']!='sat':z['reason']='no or unknown solution for explicit threshold constraints';return z
 vs=[first['model'][n]for n,_ in decl]
 need(all(type(v)is int and family['min']<=v<=family['max']for v in vs)and all(predicate(by[r['branch_node_id']]['comparison'],r['actual_i64_operand'],vs[int(names[r['branch_node_id']][1])])==r['independently_expected_condition']for r in rows),'E_EVIDENCE','solver threshold model violates exact local constraints')
 if a.max_queries<2:z['reason']='alternative threshold exclusion query budget insufficient';return z
 alt=s.run(guards+[smt.expr('or',*[smt.expr('distinct',n,smt.integer(v))for (n,_),v in zip(decl,vs)])],True);z['alternative']=alt
 if alt['status']=='sat':
  av=[alt['model'][n]for n,_ in decl];need(av!=vs and all(type(v)is int and family['min']<=v<=family['max']for v in av)and all(predicate(by[r['branch_node_id']]['comparison'],r['actual_i64_operand'],av[int(names[r['branch_node_id']][1])])==r['independently_expected_condition']for r in rows),'E_EVIDENCE','alternative SAT model not a distinct valid pair')
 if alt['status']!='unsat':z['reason']='multiple or undecided threshold models in explicit family';return z
 z.update(status='UNIQUE_LOCAL_THRESHOLD_PAIR',values=vs);return z

def invoke(a,Workspace,exact_config,read_json,cli):
 need(all(raw(m.__file__)==PINS[k]for k,m in [('gap',gap),('pair',pair),('flow',flow),('typed',typed),('branch',branch),('smt',smt)]),'E_ENGINE','exact existing locked diagnosis components')
 cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')==typed.PROFILE,'E_SCOPE','exact pure locked ordinary authority')
 need(1<=a.trace_limit<=16384 and 1<=a.budget<=5000000 and 1<=a.solver_ms<=1000 and 1<=a.max_queries<=2,'E_RESOURCE','bounded explicit actual/solve')
 r=read_json(a.request);rh=raw(a.request)
 need(type(r)is dict and set(r)=={'schema','diagnostic_scope','original_policy_sha256','sites','typed_goals','branch_goals','family'}and r['schema']==SCHEMA and r['diagnostic_scope']==gap.DIAGNOSTIC_SCOPE and rh==a.request_sha256,'E_SCOPE','explicit separate pure diagnostic/finite threshold repair')
 fam=r['family'];need(type(fam)is dict and set(fam)=={'min','max'}and type(fam['min'])is type(fam['max'])is int and smt.LO<=fam['min']<=fam['max']<=smt.HI,'E_INPUT','exact explicit i64 threshold interval')
 tg,bg=r['typed_goals'],r['branch_goals'];need(type(tg)is list and type(bg)is list and 1<=len(tg)==len(bg)<=4,'E_RESOURCE','bounded whole independent goal sets')
 need(not a.output.exists(),'E_OUTPUT','new private diagnostics');out=a.output;out.mkdir();ws=Workspace(cfg,write=False)
 try:
  import flat_profile
  pin=read_json(a.pin);snap=ws.read(pin);sc=typed.scope(ws,snap);need(r['original_policy_sha256']==sc['approved_policy_sha256'],'E_STALE','original policy pin')
  g=snap['gate'];reg=snap['relation_report']['identity_registry'];pr=snap['relation_report']['library_lock_provenance'];sites=gap.inspect(snap,r['sites'],pr)
  tv,tp=typed.previous.goal_views(cli,tg,out);bv,bp=branch.goal_views(cli,bg,out)
  tkeys={(tv[q['id']]['root_def_id'],sha(q['args']))for q in tg};bkeys={(bv[q['id']]['root_def_id'],sha(q['args']))for q in bg};existing={(q['entry'],sha(q['args']))for q in ws.impl.policy.doc['cases']}
  need(len(tkeys)==len(tg)==len(bkeys)and tkeys==bkeys and not(tkeys&existing),'E_SCOPE','explicit complete separate finite omitted diagnostic directory only')
  locs={(s['owner_definition'],s['branch_path'])for s in sites};need(all({(selector(c)['def_id'],selector(c)['source_path'])for c in d['channels']}==locs for d in bv.values()),'E_SCOPE','exact independent local branch selectors')
  pre=save(out/'independent-goals-before-draft-observation.json',{'program':pin,'request_sha256':rh,'typed_goal_pins':tp,'branch_goal_pins':bp,'explicit_family':fam,'sites':sites});ph=raw(pre)
  base,aa,bt=evaluate(ws,snap,snap['source'],pin['revision'],{'standard_source_sha256':sha(snap['source']),'transport_source_sha256':g['transport_source_sha256'],'checked_ir_sha256':g['checked']['checked_ir_sha256']},reg,sites,[s['old_literal']['value']for s in sites],tg,tv,bg,bv,out/'accepted',a)
  disk_guard(out);cache={};bad,ch=pair.compound(snap,sites,[s['new_literal']for s in sites],pr,cache);prep=ws.impl.engine.prepare(bad,pin['revision']+1);flat_profile.approval.require_approved(prep['impact'])
  loc,bb,tx=evaluate(ws,snap,bad,pin['revision']+1,{'standard_source_sha256':sha(bad),'transport_source_sha256':prep['transport_source_sha256'],'checked_ir_sha256':prep['check']['checked_ir_sha256']},reg,sites,[s['new_literal']['value']for s in sites],tg,tv,bg,bv,out/'bad-draft',a)
  need(raw(pre)==ph,'E_PIN','frozen independent goals changed')
  rows,conflict=necessary(aa,bb,loc);res=solve(fam,loc,rows,a)
  expected_plan={'solver':res,'independent_necessary_constraints':rows,'actual_conflict_branch_ids':conflict,'family_cardinality_decimal':str((fam['max']-fam['min']+1)**2),'checked_sites':loc,'prediction_scope':'local checked comparisons only; future full root actual must separately verify'}
  fp=save(out/'repair-prediction-before-repaired-actual.json',expected_plan);fh=raw(fp);proposal=None;actual=None
  if res['status']=='UNIQUE_LOCAL_THRESHOLD_PAIR'and set(conflict)=={s['branch_node_id']for s in loc} and all(x['typed_status']=='MATCH'and x['branch_status']=='MATCH'for x in aa):
   disk_guard(out);vals=res['values'];candidate,ch2=pair.compound(snap,sites,[{'op':'const','value':v}for v in vals],pr,cache);cp=ws.impl.engine.prepare(candidate,pin['revision']+1);flat_profile.approval.require_approved(cp['impact'])
   need(raw(fp)==fh,'E_PIN','repair prediction changed before actual')
   cl,cc,ct=evaluate(ws,snap,candidate,pin['revision']+1,{'standard_source_sha256':sha(candidate),'transport_source_sha256':cp['transport_source_sha256'],'checked_ir_sha256':cp['check']['checked_ir_sha256']},reg,sites,vals,tg,tv,bg,bv,out/'repair',a)
   disk_guard(out);gate=gap.original_gate(ws,snap,candidate,cp,sc,out/'repair',ct);actual={'candidate_source_sha256':sha(candidate),'transport':ct,'actual':cc,'original_gate':gate,'individual_original_leaf_transforms':ch2}
   if all(x['typed_status']==x['branch_status']=='MATCH'for x in cc)and gate['status']=='TESTED':
    proposal={'action':'DISCARD_BAD_DRAFT_RESTORE_ACCEPTED'if sha(candidate)==sha(snap['source'])else'REVIEW_ISOLATED_THRESHOLD_PAIR','values':vals,'node_ids':[s['node_id']for s in sites],'candidate_source_sha256':sha(candidate),'preview_token':None,'publication':'NOT_PUBLISHED'}
  need(ws.read(pin)==snap and typed.scope(ws,snap)==sc and typed.previous.goal_views(cli,tg)[1]==tp and branch.goal_views(cli,bg)[1]==bp and raw(pre)==ph and raw(fp)==fh and raw(a.request)==rh,'E_STALE','original authority or independent goal changed')
  outrow={'ok':True,'schema':'bind.standard-locked-dual-guard-repair-report-v1','program':pin,'status':'VERIFIED_UNIQUE_LOCAL_DUAL_THRESHOLD_REPAIR'if proposal else'UNKNOWN','original_policy_sha256':sc['approved_policy_sha256'],'typed_goal_pins':tp,'branch_goal_pins':bp,'original_transport':bt,'bad_draft_transport':tx,'accepted':aa,'bad_draft':bb,'repair_prediction':expected_plan,'prediction_sha256':fh,'repaired_candidate':actual,'proposal':proposal,'approval_granted':False,'publication':'NOT_PUBLISHED','scope':'full explicit local threshold family but finite independently approved exact observed scalar inputs; no general causation, root proof beyond actual cases, bad original Gate not rerun by this tool or publishable operation'}
  save(out/'standard-locked-dual-guard-repair.json',outrow);return outrow,0
 finally:ws.close()
