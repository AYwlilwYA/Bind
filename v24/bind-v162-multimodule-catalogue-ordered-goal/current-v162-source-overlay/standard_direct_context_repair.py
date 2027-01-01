"""Bounded detached causal guard repair for exact ordinary direct-context."""
import copy,stat
from pathlib import Path
from experiments.object_view import need,sha,canon,Error
from standard_goal_workflow import raw
H=Path(__file__).resolve().parent
SCHEMA='bind.direct-context-repair-request-v1'
FAMILY='incoming-literal-equality-guard-v1'
ORDERED_FAMILY='incoming-literal-ordered-guard-v1'
PIN_DIRECT='2cd8e8ccbeb450fc5507bad493c531cadbbaacde67ecbd85c42b8db574bb0d08'
PIN_PATH='54736f975b5a6b1bddf3dda88bf47f57d8c20907296979c90cfad543a9464c37'
def components():
 for n,h in [('standard_direct_large.py',PIN_DIRECT),('typed_node_goal_repair.py',PIN_PATH)]:
  need(raw(H/n)==h,'E_ENGINE','exact original direct graph path component')
 import standard_direct_large as direct
 import typed_node_goal_repair as path
 need(Path(direct.__file__).resolve()==H/'standard_direct_large.py' and Path(path.__file__).resolve()==H/'typed_node_goal_repair.py' and raw(direct.__file__)==PIN_DIRECT and raw(path.__file__)==PIN_PATH,'E_ENGINE','exact original graph path components')
 return direct,path.path_text
def shape(x,keys):need(type(x)is dict and set(x)==set(keys),'E_INPUT','exact detached context request')
def check_request(r,ref,o,v):
 shape(r,('schema','candidate_family','original_policy_sha256','approved_goal_sha256','origin_preview_sha256','case_ids','max_candidates'))
 need(r['schema']==SCHEMA and r['candidate_family'] in (FAMILY,ORDERED_FAMILY) and r['original_policy_sha256']==v['snap']['approved_spec_sha'] and r['approved_goal_sha256']==ref['approved_sha256'] and r['origin_preview_sha256']==o['preview_sha256'],'E_PIN','exact independent reviewed current goal and original policy')
 ids=r['case_ids'];need(type(ids)is list and 1<=len(ids)<=8 and all(type(i)is str and i in v['rows']for i in ids) and len(set(ids))==len(ids) and type(r['max_candidates'])is int and 1<=r['max_candidates']<=4,'E_INPUT','bounded explicit original approved cases and candidate limit')
 return ids
def at(o,p):
 for k in p:o=o[k]
 return o
def i64(x):return type(x)is int and -(1<<63)<=x<(1<<63)
def one(xs):return xs[0]if len(xs)==1 else None
def node(reg,f,p,k='expr'):
 return one([n for n,v in reg['live'].items()if v['definition_id']==f and v['path']==p and v['kind']==k])
def evidence_guard(out):
 rows=list(out.rglob('*'));need(len(rows)<=2048,'E_RESOURCE','bounded detached context evidence paths')
 total=out.stat().st_blocks*512
 for p in rows:
  s=p.lstat();need(stat.S_ISREG(s.st_mode)or stat.S_ISDIR(s.st_mode),'E_EVIDENCE','regular detached evidence only');total+=s.st_blocks*512
 need(total<=32*1024*1024,'E_RESOURCE','bounded retained detached context evidence')
def derive(s,t,doc,observed,verified_missing_sites=(),family=FAMILY):
 need(family in (FAMILY,ORDERED_FAMILY),'E_SCOPE','explicit original finite guard family')
 allowed={'eq'} if family==FAMILY else {'lt','le','gt','ge'}
 direct,path_text=components();reg=s['relation_report']['identity_registry'];defs=direct.defs_raw(s['source']);anchors=t['catalog']['anchors'];ir=t['ir'];fns={f['id']:f for f in ir['functions']}
 # Only actual complete relation conflicts, never value/global-order inference.
 chosen=set(verified_missing_sites)
 for case,r in observed:
  if r.get('status')!='CONFLICT':continue
  occ={q['id']:cid for cid,rows in case['observations'].items()for q in rows}
  channels={z['id']:z['runtime_leaf']for z in doc['channels']}
  for e in r['relations']:
   if e['status']!='CONFLICT'or e['kind']!='same_direct_parent_before':continue
   a=channels[occ[e['from']]];b=channels[occ[e['to']]]
   if a['kind']!='return_value'or b['kind']!='activation_input'or a['site']['caller']!=b['site']['caller']:return None
   chosen.add(b['site']['node_id'])
 if len(chosen)!=1:return None
 site=anchors[next(iter(chosen))];f=site['caller'];loc=reg['live'][site['node_id']];p=loc['path'];body=defs[f];code=fns[f]['code']
 eligible=[]
 for j in range(len(p)):
  prefix=p[:j]
  if p[j]!='body' or not prefix:continue
  d=at(body,prefix)
  if type(d)is not dict or d.get('op')!='activate'or d.get('mode')!='once':continue
  q=d.get('cond',{})
  if q.get('op')!='prim'or q.get('name') not in allowed or type(q.get('args'))is not list or len(q['args'])!=2:continue
  for li in (0,1):
   a,b=q['args'][1-li],q['args'][li]
   if type(a)is not dict or type(b)is not dict or set(a)!={'op','id'}or a['op']!='ref'or set(b)!={'op','value'}or b['op']!='const'or not i64(b['value']):continue
   port=body['ports'].get(a['id'])
   if not port or port['type']!='i64':continue
   checked=one([x for x in fns[f]['ports']if x['id']==port['abi_name']and x['type']=='i64'])
   if checked is None:continue
   cp=prefix+['cond'];lp=cp+['args',li];nid=node(reg,f,lp)
   if nid is None:continue
   pc=one([i for i,x in enumerate(code)if x['op']=='prim'and x.get('primitive')==q['name']and x['path']==path_text(f,cp)and x['b']==2])
   if pc is None or pc<2 or pc+1>=len(code):continue
   ordered=[code[pc-2],code[pc-1]];l=ordered[li];q0=ordered[1-li];br=code[pc+1]
   if not (l['op']=='const'and i64(l.get('literal'))and l['literal']==b['value']and l['path']==path_text(f,lp)and q0['op']=='load'and q0['a']==checked['slot']and q0['path']==path_text(f,cp+['args',1-li])and br['op']=='jump_false'and br['path']==path_text(f,prefix)and pc+1<site['pc']<br['a']):continue
   eligible.append((nid,f,lp,a['id'],checked['slot'],b['value'],site,l['pc'],q['name'],li))
 if len(eligible)!=1:return None
 nid,f,lp,pid,slot,current,site,lpc,operator,literal_index=eligible[0]
 incoming=[];values=set()
 if f==t['catalog']['root_def_id']:return None
 for a in anchors.values():
  if a['callee']!=f:continue
  ports=[x for x in a['ordered_ports']if x['port_id']==pid and x['slot']==slot and x['type']=='i64']
  if len(ports)!=1:return None
  caller=a['caller'];cl=reg['live'][a['node_id']]['path'];call=at(defs[caller],cl)
  if call.get('op')!='call'or call.get('target')!=f or type(call.get('args'))is not list:return None
  arg=one([i for i,x in enumerate(call['args'])if x['port_id']==pid])
  if arg is None or arg!=slot:return None
  va=call['args'][arg]['value']
  if type(va)is not dict or set(va)!={'op','value'}or va['op']!='const'or not i64(va['value']):return None
  ap=cl+['args',arg,'value'];ci=one([x for x in fns[caller]['code']if x['op']=='const'and x['path']==path_text(caller,ap)and i64(x.get('literal'))and x['literal']==va['value']and x['pc']<a['pc']])
  if ci is None:return None
  incoming.append({'site':a,'argument_path':ap,'checked_literal_pc':ci['pc'],'port_id':pid,'value':va['value']});values.add(va['value'])
 if not 2<=len(values)<=4 or current not in values:return None
 out={'node_id':nid,'owner':f,'path':lp,'port_id':pid,'current':current,'values':sorted(values),'checked_conflict_callsite':site,'checked_guard_literal_pc':lpc,'incoming':incoming}
 if family==ORDERED_FAMILY:out.update(candidate_family=family,checked_comparator=operator,literal_operand_index=literal_index,candidate_values_scope='exact existing incoming i64 literal arguments plus retained current; no inferred output or new threshold')
 return out
def current_witness_sites(doc,rs,complete):
 # Existing fully resolved original causal conflict remains unchanged. This
 # additional branch is only the exact displaced-occurrence class. Every
 # unresolved relation must depend on a uniquely witnessed missing endpoint;
 # no UNKNOWN is promoted to a resolved MATCH or CONFLICT.
 if complete(rs):return [],{}
 channels={z['id']:z['runtime_leaf']for z in doc['channels']};chosen=set();proofs={}
 for case,r in rs:
  if complete([(case,r)]):continue
  if not (r.get('actual_source_ir_agreement')is True and r.get('complete_validated_lifecycle')is True and r.get('original_case_value_verified')is True and r.get('status')=='CONFLICT'):return None,None
  rows=r.get('channels',{});w=r.get('missing_context_repair_witnesses',{})
  if set(rows)!=set(channels)or type(w)is not dict or not w:return None,None
  bad={k for k,v in rows.items()if v.get('status')!='MATCH'}
  if bad!=set(w):return None,None
  occ={q['id']:cid for cid,vals in case['observations'].items()for q in vals}
  missing={q['expected_occurrence_id']:cid for cid,q in w.items()}
  if len(missing)!=len(w)or any(occ.get(i)!=cid for i,cid in missing.items()):return None,None
  rel=r.get('relations',[])
  if len(rel)!=len(case['edges'])or [{k:x[k]for k in ('kind','from','to')}for x in rel]!=case['edges']or r.get('selected_context_relation_count')!=len(rel):return None,None
  if any(x['status']not in ('MATCH','CONFLICT','UNKNOWN')or (x['status']=='UNKNOWN')!=(sum(y in missing for y in (x['from'],x['to']))==1)for x in rel):return None,None
  # Each missing witness must independently violate a specific required
  # same-parent-before relation to a still aligned return from the same caller.
  for cid,q in w.items():
   s=channels[cid];want=case['observations'][cid]
   if rows[cid]!={'status':'CONFLICT','reason':'exact complete channel occurrence count differs'}or s['kind']!='activation_input'or len(want)!=1 or q['kind']!='exact_missing_selected_parent_unique_sibling_occurrence'or q['site_node_id']!=s['site']['node_id']or q['expected_occurrence_id']!=want[0]['id']or q['typed_value_sha256']!=want[0]['value_sha256']or q['expected_parent_context']==q['actual_parent_context']or q['expected_selected_count']!=1 or q['actual_selected_count']!=0 or q['actual_same_scope_site_count']!=1:return None,None
   def supports(e):
    if e['status']!='UNKNOWN'or e['kind']!='same_direct_parent_before'or e['to']!=q['expected_occurrence_id']:return False
    cid0=occ.get(e['from']);a=channels.get(cid0,{})
    return a.get('kind')=='return_value'and a['site']['caller']==s['site']['caller']and rows[cid0]['status']=='MATCH'and rows[cid0].get('parent_context')==q['expected_parent_context']
   supported=[e for e in rel if supports(e)]
   if len(supported)!=1:return None,None
   chosen.add(q['site_node_id'])
  proofs[case['id']]=w
 return sorted(chosen),proofs
def candidate_rows(ws,g,p,source,v):
 old=v['snap']['gate'];pcs=[p for p,_ in v['rows'].values()]
 need(g['status']=='tested'and g['program_sha']==sha(source)and g['spec_sha']==old['spec_sha']==ws.impl.policy.hash and g['pins']==ws.impl.engine.pins and g['checked']==p['check'] and g['projection']==p['projection']and len(g['cases'])==len(pcs),'E_EVIDENCE','actual full original candidate Gate')
 rows={}
 for q,r in zip(pcs,g['cases']):
  shape(r,('id','entry','args_sha256','expected_sha256','actual_sha256','actual'))
  need(q['id']==r['id']and q['entry']==r['entry']==r['actual']['entry']and sha(q['args'])==r['args_sha256'] and sha(q['expected'])==r['expected_sha256']==r['actual_sha256']==sha(r['actual']['value']) and canon(q['expected'])==canon(r['actual']['value']),'E_EVIDENCE','exact ordered actual candidate original Gate cases')
  rows[q['id']]=(q,r)
 return rows
def run(v,doc,o,ref,request,out,ctx,life,outline,limit,typed_catalog,detached_catalog,score_actual,save):
 from flat_profile import approval,Error as FlatError
 ids=check_request(request['doc'],ref,o,v);ws=v['ws'];s=v['snap'];eng=ws.impl.engine
 base={'status':'UNKNOWN','reason':None,'proposal':None,'whole_original_gate_reexecuted':False,'candidates':[],'scope':'finite detached comparison to exact original current approved target; candidate NOT APPROVED; no new ProgramPin, no publish/commit'}
 def stop(reason):return {**base,'reason':reason}
 matches={i:[c for c in doc['cases']if c['input_sha256']==sha(v['rows'][i][0]['args'])]for i in ids}
 if any(len(q)!=1 for q in matches.values()):return stop('missing or ambiguous independently approved selected input')
 t=typed_catalog(ws,s,v['pin'],out/'current-checked',ctx);need(t['catalog']==o['catalog'],'E_STALE','exact original current approved catalog')
 bound=ctx.bind_catalog(doc,s,t['ir'])
 def evaluate(tt,bb,rows,parent):
  parent.mkdir();arr=[]
  for k,i in enumerate(ids):
   p,g=rows[i];dest=parent/('case-%02d'%k);dest.mkdir();r=score_actual(tt,dest/'actual',p['args'],p,g,doc,bb,ctx,life,outline,limit,repair_evidence=True);save(dest/'alignment.json',r);evidence_guard(out)
   arr.append((matches[i][0],r))
  return arr
 def complete(xs):
  return all(r.get('actual_source_ir_agreement') is True and r.get('complete_validated_lifecycle') is True and r.get('all_selected_context_relations_resolved') is True and r.get('original_case_value_verified') is True and r.get('status')in ('MATCH','CONFLICT')and len(r.get('channels',{}))==len(doc['channels'])and all(c.get('status')=='MATCH'for c in r['channels'].values())for _,r in xs)
 def summary(xs):return [{'id':i,'status':r.get('status'),'selected_context_relations':r.get('selected_context_relation_count'),'resolved_context_relations':r.get('resolved_context_relation_count'),'actual_source_ir_agreement':r.get('actual_source_ir_agreement')}for i,(_,r)in zip(ids,xs)]
 rs=evaluate(t,bound,v['rows'],out/'current-cases');base['current_cases']=summary(rs)
 verified_missing_sites,witnesses=current_witness_sites(doc,rs,complete)
 if verified_missing_sites is None or not any(r['status']=='CONFLICT'for _,r in rs):return stop('no complete distinguishing independently approved current causal conflict')
 if witnesses:base['current_missing_context_witnesses']=witnesses
 family_kind=request['doc']['candidate_family'];family=derive(s,t,doc,rs,verified_missing_sites,family_kind)
 if family is None:return stop('no unique supported checked incoming literal equality guard' if family_kind==FAMILY else 'no unique supported checked incoming literal ordered guard')
 current=family['current'];nid=family['node_id'];direct,_=components();orig=direct.canon_node(s,nid);need(orig=={'op':'const','value':current},'E_PIN','exact stable current literal node')
 plans=[{'value':x,'request':None if x==current else {'op':'standard_replace_leaf_v1','node_id':nid,'old_node_sha':sha(orig),'value':{'op':'const','value':x}}}for x in family['values']]
 frozen={'base_program':v['pin'],'approved_goal':ref,'signed_origin':o['signed_origin'],'repair_request_raw_sha256':request['sha'],'family':family,'plans':plans,'selected_case_ids':ids,'candidate_origin':'DETACHED_NOT_APPROVED'}
 if witnesses:frozen['current_missing_context_witnesses']=witnesses
 f=save(out/'frozen-before-candidate-runtime.json',frozen);fh=raw(f);base['frozen_family_sha256']=fh
 if len(plans)>request['doc']['max_candidates']:return stop('incomplete explicit finite candidate budget')
 for k,item in enumerate(plans):
  need(raw(f)==fh,'E_STALE','frozen candidate family changed')
  val=item['value'];rq=item['request']
  if rq is None:base['candidates'].append({'value':val,'status':'CONFLICT','cases':summary(rs),'kind':'RETAIN_CURRENT'});continue
  sub=out/('candidate-%02d'%k);sub.mkdir()
  b,p,pv=ws.impl.profile.plan(s,rq);approval.require_approved(p['impact'])
  expected=copy.deepcopy(s['source']);fn=direct.defs_raw(expected)[family['owner']];lp=family['path'];at(fn,lp[:-1])[lp[-1]]=rq['value']
  need(canon(b)==canon(expected)and pv['identity_registry']==s['relation_report']['identity_registry'] and pv['program']==v['pin'] and pv['candidate_revision']==s['revision']+1 and p['revision']==pv['candidate_revision']and pv['status']=='checked_candidate_execution_pending'and pv['candidate_source_sha256']==sha(b),'E_DIFF','original exact single stable literal preview and all identities preserved')
  save(sub/'original-preview.json',pv);save(sub/'detached-source.json',b)
  try:g=eng.verify(b,p)
  except FlatError as ex:
   if ex.code!='E_VALIDATOR':raise
   ev=getattr(ex,'evidence',None)
   if type(ev)is dict:save(sub/'original-gate-refusal.json',ev)
   # Conservative first scope: true original Gate refusal stops as UNKNOWN
   # (do not claim a complete resolved family based on incomplete proof).
   return stop('original Gate refused candidate; no proposal')
  rows=candidate_rows(ws,g,p,b,v);gp=save(sub/'full-original-gate.json',g);base['whole_original_gate_reexecuted']=True
  tt=detached_catalog(ws,b,g,p['revision'],pv['identity_registry'],sub/'checked',ctx)
  comparable=lambda q:{k:v for k,v in q.items()if k not in ('source_sha256','checked_ir_sha256')}
  expected_ir=copy.deepcopy(t['ir']);fn=one([z for z in expected_ir['functions']if z['id']==family['owner']]);lp=family['checked_guard_literal_pc']
  need(fn is not None and 0<=lp<len(fn['code'])and fn['code'][lp]['pc']==lp and fn['code'][lp]['op']=='const'and fn['code'][lp]['literal']==current,'E_PIN','exact checked original candidate literal')
  fn['code'][lp]['literal']=val
  if comparable(tt['catalog'])!=comparable(t['catalog']) or canon(tt['ir'])!=canon(expected_ir):
   base['candidates'].append({'value':val,'status':'UNKNOWN','reason':'candidate static anchor/ABI changed or independent checked IR differs beyond exact literal','kind':'DETACHED_NOT_APPROVED'});continue
  # Only internal comparison of unchanged original selectors with genuine
  # candidate checked anchors. Original signed payload is never rewritten.
  cb={**tt['catalog'],'document_sha256':sha(doc)}
  cs=evaluate(tt,cb,rows,sub/'cases')
  status='MATCH'if complete(cs)and all(r['status']=='MATCH'for _,r in cs)else 'CONFLICT'if complete(cs)and any(r['status']=='CONFLICT'for _,r in cs)else'UNKNOWN'
  base['candidates'].append({'value':val,'status':status,'kind':'DETACHED_NOT_APPROVED','cases':summary(cs),'candidate_source_sha256':sha(b),'candidate_checked_ir_sha256':tt['h'],'original_gate_sha256':raw(gp),'original_gate_case_count':len(rows),'request':rq,'preview_sha256':sha(pv)})
  evidence_guard(out)
 wins=[q for q in base['candidates']if q['status']=='MATCH']
 if len(wins)==1 and len(base['candidates'])==len(plans)and all(q['status']in ('MATCH','CONFLICT')for q in base['candidates']):
  q=wins[0];base.update(status='UNIQUE_DETACHED_CONTEXT_GUARD_REPAIR',reason=None,proposal={'base_program':v['pin'],'request':q['request'],'candidate_source_sha256':q['candidate_source_sha256'],'candidate_checked_ir_sha256':q['candidate_checked_ir_sha256'],'original_gate_sha256':q['original_gate_sha256'],'original_gate_case_count':q['original_gate_case_count'],'candidate_authority':'NOT_APPROVED_NOT_ACCEPTED','publication':'NOT_PUBLISHED','next':'Normal fresh preview and independent explicit approval/commit; no automatic action.'})
 else:base['reason']='no unique fully resolved finite correction'
 need(raw(f)==fh,'E_STALE','frozen candidate family changed before result')
 return base
