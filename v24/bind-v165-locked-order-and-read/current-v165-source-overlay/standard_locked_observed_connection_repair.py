"""Automatic finite two-record receiver family from independently approved
consumer selectors and a supplied exact bad draft. Original authority admits
edits/Gate only; no assumed-correct reference execution. Actual observed
direct call port sequence, not unrestricted data-causation inference."""
from pathlib import Path
import copy,itertools,stat
from experiments.object_view import Error,need,sha,canon
from standard_goal_workflow import raw,save,prior
from goal_leaf_profile import selector
import standard_locked_paired_connection_diagnosis as pair
import standard_locked_workflow_goal_review as flow
import standard_locked_typed_goal_review as typed
import standard_locked_dual_guard_alignment as render
import flow_diagram as graph
SCHEMA='bind.standard-locked-observed-connection-repair-v1'
FAMILY='two-current-draft-distinct-record-receivers-cartesian'
PINS={'pair':'d1df1317d6482e45f55d646b458ab9db83c482ce16056ba1cf4bf06bb03b43f2','flow':pair.PINS['flow'],'typed':pair.PINS['typed'],'render':'c90aa24ed5b062520695dfe4a66bd8d13ad03d34cfdfd97d5f238b9f4d8df887','graph':'4b36382cbb34f2b1baf659732d54c4e24b1ffad4f19c0483295ef3aba5651fa5'}
def register(subs):
 p=subs.add_parser('standard-locked-observed-connection-repair',help='from independently approved consumer port goals and a supplied bad draft derive bounded record connection family and observed alignment graph; no publish')
 for k in ('workspace','pin','request','draft','output'):p.add_argument('--'+k,type=Path,required=True)
 for k in ('request-sha256','draft-sha256'):p.add_argument('--'+k,required=True)
 p.add_argument('--trace-limit',type=int,default=16384);p.add_argument('--budget',type=int,default=4000000)
def locate(snap,draft,views):
 import standard_direct_large as direct
 reg=snap['relation_report']['identity_registry'];src=snap['source'];lock=snap['relation_report']['library_lock_provenance'];ds=direct.defs_raw(src)
 try:dd=direct.defs_raw(draft)
 except (TypeError,KeyError,AttributeError,Error):return None,'draft definitions absent or ambiguous'
 ss=[{(selector(c)['def_id'],selector(c)['port_id'])for c in d['channels']}for d in views.values()]
 if not ss or any(len(d['channels'])!=1 for d in views.values())or len(ss[0])!=1 or any(x!=ss[0]for x in ss):return None,'one same independently approved consumer port selector required'
 target,abi=next(iter(ss[0]));ps=dd.get(target,{}).get('ports',{});ports=[i for i,v in ps.items()if v['abi_name']==abi and v['type']=='i64']
 if len(ports)!=1:return None,'exact i64 draft consumer PortID absent or ambiguous'
 pid=ports[0];locs={}
 for i,r in reg['live'].items():
  key=(r['definition_id'],tuple(r['path']),r['kind'])
  if key in locs:return None,'ambiguous current stable node registry'
  locs[key]=i
 sites=[]
 # A complete source diff below ensures newly inserted/removed call sites
 # cannot be hidden by traversing the current immutable registry.
 for (f,p,kind),cid in locs.items():
  if kind!='expr' or f not in dd:continue
  try:call=flow.at(dd[f],p)
  except (TypeError,KeyError,IndexError):continue
  if type(call)is not dict or call.get('op')!='call'or call.get('target')!=target:continue
  if f.split('::')[0]!=lock['app']['id']+'@'+lock['app']['version']:return None,'consumer has a non-owned static call'
  args=call.get('args',[]);js=[j for j,x in enumerate(args)if x['port_id']==pid]
  if len(js)!=1:return None,'consumer call port edge absent or ambiguous'
  j=js[0];ap=p+('args',j,'value');lp=ap+('args',0);v=args[j]['value']
  if v.get('op')!='prim'or v.get('name')!='get'or len(v.get('args',[]))!=2 or not pair.ref(v['args'][0])or v['args'][1].get('op')!='const'or type(v['args'][1].get('value'))is not str:return None,'unsupported selected record-field argument'
  aid=locs.get((f,ap,'expr'));nid=locs.get((f,lp,'expr'))
  try:old=flow.at(ds[f],lp)
  except (TypeError,KeyError,IndexError):return None,'no exact current stable reference address'
  if not aid or not nid or not pair.ref(old):return None,'current stable call/argument/receiver identities absent'
  sites.append({'node_id':nid,'old_node_sha':sha(old),'owner_definition':f,'leaf_path':list(lp),'argument_node_id':aid,'call_node_id':cid,'callee_definition':target,'consumer_port_id':pid,'consumer_abi_port':abi,'field':v['args'][1]['value'],'draft_ref':v['args'][0],'authority_old_ref':old})
 if len(sites)!=2 or len({s['node_id']for s in sites})!=2 or len({s['owner_definition']for s in sites})!=1 or len({s['field']for s in sites})!=1:return None,'exact two owned receiver sites at same field/consumer required'
 sites.sort(key=lambda s:(0,int(s['node_id'][1:]))if s['node_id'].startswith('N')and s['node_id'][1:].isdigit()else(1,s['node_id']))
 allowed=sorted([s['draft_ref']for s in sites],key=canon)
 if allowed[0]==allowed[1]:return None,'two distinct already connected draft receiver references required'
 # Original source is only an exact edit/lock admission baseline. Candidate
 # alternatives are derived solely from the bad draft's current references.
 expected=copy.deepcopy(src);defs=direct.defs_raw(expected)
 for s in sites:flow.at(defs[s['owner_definition']],s['leaf_path'][:-1])[s['leaf_path'][-1]]=s['draft_ref']
 if canon(expected)!=canon(draft):return None,'supplied complete draft contains other source changes'
 return {'sites':sites,'family':[list(x)for x in itertools.product(allowed,repeat=2)],'supplied_bad_values':[s['draft_ref']for s in sites],'exact_whole_draft_sha256':sha(expected),'scope':'source location and complete diff only; actual checked port/trace evidence not yet claimed'},None
def anchors(actual,sites):
 by={s['argument_node_id']:s for s in sites};out=[]
 if not actual or any(r.get('status')=='UNKNOWN' or not r.get('complete_event_stream') or not r.get('actual_source_ir_agreement') for r in actual):return [],'actual complete workflow unavailable'
 for row in actual:
  if any(x['status']!='MATCH'for x in row.get('relations',[])):return [],'explicit workflow order relations not matched; no local scalar-only correction'
  for ch in row['observations']:
   if len(ch['expected'])!=len(ch['actual']):return [],'actual occurrence cardinality differs'
   for i,(w,x)in enumerate(zip(ch['expected'],ch['actual'])):
    if type(w)is type(x['value'])and w==x['value']:continue
    s=by.get(x['argument_node_id'])
    if not s or x['call_node_id']!=s['call_node_id']or x['consumer_port_id']!=s['consumer_port_id']or x['consumer_definition']!=s['callee_definition']or x['caller_definition']!=s['owner_definition']or type(w)is not int or type(x['value'])is not int:return [],'mismatching actual port not uniquely anchored at selected receiver'
    out.append({'goal_id':row['goal_id'],'channel':ch['channel'],'occurrence':i,'receiver_node_id':s['node_id'],'expected':w,'actual_bad':x})
 return out,None
def restored(rows,issues):
 ix={(r['goal_id'],c['channel'],i):o for r in rows for c in r.get('observations',[])for i,o in enumerate(c['actual'])}
 for z in issues:
  x=ix.get((z['goal_id'],z['channel'],z['occurrence']))
  if not x or type(x['value'])is not type(z['expected'])or x['value']!=z['expected']or any(x[k]!=z['actual_bad'][k]for k in ('argument_node_id','call_node_id','consumer_port_id','caller_definition','consumer_definition')):return False
 return True
def view(found,bad,winner,reason,input_hashes):
 v={'scope':'actual synchronous call occurrences and scalar values compared to independent target; observed sequence is not arbitrary causal dataflow','locations':found,'reason':reason,'actual_bad_original_gate':bad['original_gate']if bad else None,'actual_candidate_original_gate':winner['original_gate']if winner else None,'verified_candidate_refs':winner['values']if winner else None,'workflow':[],'typed_final':[]}
 if not bad:return v
 cs={r['goal_id']:r for r in winner['workflow']}if winner else {}
 for row in bad['workflow']:
  rr={'goal_id':row['goal_id'],'input_sha256':input_hashes[row['goal_id']],'bad_status':row['status'],'actual_candidate_status':cs.get(row['goal_id'],{}).get('status','UNKNOWN'),'rows':[]}
  for ch in row.get('observations',[]):
   after=next((q for q in cs.get(row['goal_id'],{}).get('observations',[])if q['channel']==ch['channel']),None)
   if len(ch['actual'])!=len(ch['expected']):rr['unknown_reason']='actual occurrence count differs';continue
   for i,(w,x)in enumerate(zip(ch['expected'],ch['actual'])):
    y=after['actual'][i]if after and len(after['actual'])==len(ch['actual']) else None
    rr['rows'].append({'ordinal':i+1,'channel':ch['channel'],'independent_expected_value':w,'bad_actual':x,'bad_status':'MATCH'if type(w)is type(x['value'])and w==x['value']else'CONFLICT','candidate_actual':y,'candidate_status':'UNKNOWN'if y is None else'MATCH'if type(w)is type(y['value'])and w==y['value']else'CONFLICT'})
  v['workflow'].append(rr)
 cf={r['goal_id']:r for r in winner['final']}if winner else{}
 for x in bad['final']:
  z=cf.get(x['goal_id']);need(x.get('input_sha256',input_hashes[x['goal_id']])==input_hashes[x['goal_id']],'E_PIN','typed observation input differs');v['typed_final'].append({'goal_id':x['goal_id'],'input_sha256':input_hashes[x['goal_id']],'bad_status':x['status'],'bad_observations':x.get('observations',[]),'candidate_status':z['status']if z else'UNKNOWN','candidate_observations':z.get('observations',[])if z else[]})
 return v
def diagram(v):
 a=graph.attr
 colors={'MATCH':('#14804A','#ECFDF3'),'CONFLICT':('#C52332','#FFF1F1'),'UNKNOWN':('#64748B','#F1F5F9'),'TARGET':('#2563EB','#EFF6FF')}
 lines=['digraph BindObservedConnection {','graph '+a(rankdir='TB',bgcolor='white',labelloc='t',label='独立目标对齐：真实消费端口调用序列\n实际错误草案 → 独立要求 → 已执行候选（若有）',fontname='sans-serif',fontsize=15,nodesep=.20,ranksep=.25,pad=.16)+';','node '+a(shape='box',style='rounded,filled',fontname='sans-serif',fontsize=10,margin='.09,.07')+';']
 def node(n,s,status,shape='box'):
  c,f=colors[status];lines.append(n+' '+a(label=s,color=c,fillcolor=f,shape=shape)+';')
 def edge(x,y,**kw):lines.append(x+' -> '+y+' '+a(**kw)+';')
 def same(*xs):lines.append('{rank=same;'+';'.join(xs)+';}')
 for n,s,st in [('badtitle','实际错误草案'if v['actual_bad_original_gate']else'未执行草案','CONFLICT'if v['actual_bad_original_gate']and v['actual_bad_original_gate']['status']=='REJECTED'else'UNKNOWN'),('targettitle','独立批准的要求','TARGET'),('aftertitle','实际候选'if v['actual_candidate_original_gate']else'候选未验证','MATCH'if v['actual_candidate_original_gate']and v['actual_candidate_original_gate']['status']=='TESTED'else'UNKNOWN')]:node(n,s,st)
 same('badtitle','targettitle','aftertitle');edge('badtitle','targettitle',style='invis');edge('targettitle','aftertitle',style='invis')
 last=('badtitle','targettitle','aftertitle')
 sites={s['argument_node_id']:(i,s)for i,s in enumerate((v.get('locations')or{}).get('sites',[]))}
 for j,w in enumerate(v['workflow']):
  names=(f'bc{j}',f'tc{j}',f'ac{j}');case_label=w['goal_id']+' · '+w['input_sha256'][:10]
  for n,st,prefix in zip(names,('UNKNOWN','TARGET','UNKNOWN'),('实际调用样例','独立调用要求','候选调用样例')):node(n,prefix+'\n'+case_label,st)
  same(*names)
  for x,y in zip(last,names):edge(x,y,style='invis')
  last=names
  need(len(w['rows'])<=32,'E_RESOURCE','bounded local display occurrence count')
  for i,r in enumerate(w['rows']):
   pre,tg,post=f'b{j}_{i}',f't{j}_{i}',f'a{j}_{i}';x=r['bad_actual'];y=r['candidate_actual'];known=sites.get(x['argument_node_id']);ref=known[1]['draft_ref']['id']+'.'+known[1]['field']if known else'未知引用'
   def info(z):return f"{z['call_node_id']} / {z['argument_node_id']} / {z['consumer_port_id']}\nPC {z['checked_call_pc']} · seq {z['seq']}"
   node(pre,f"#{r['ordinal']} · {x['value']} · {ref}\n{info(x)}",r['bad_status'])
   node(tg,f"#{r['ordinal']} · 期望值 {r['independent_expected_value']}\n独立调用次序，不指定引用", 'TARGET')
   cr=v.get('verified_candidate_refs');cref=cr[known[0]]['id']+'.'+known[1]['field']if known and cr else '未知引用'
   node(post,f"#{r['ordinal']} · 实际值 {y['value']} · {cref}\n{info(y)}"if y else f"#{r['ordinal']} · 未执行候选",r['candidate_status'])
   same(pre,tg,post);edge(pre,tg,style='dashed',color=colors[r['bad_status']][0],constraint='false');edge(tg,post,style='dashed',color=colors[r['candidate_status']][0],constraint='false')
   for k,(x0,x1) in enumerate(zip(last,(pre,tg,post))):edge(x0,x1,style='invis'if i==0 or k==1 or (k==2 and y is None)else'solid',color='#A6A6A6',arrowhead='none'if k==1 else'normal')
   last=(pre,tg,post)
 # Final typed observations: display differing values only, full details
 # remain in structured view; never infer any target from implementation.
 pre,tg,post=[],[],[]
 for z in v['typed_final']:
  candidates={x['channel']:x for x in z['candidate_observations']}
  for x in z['bad_observations']:
   if x['status']!='CONFLICT':continue
   y=candidates.get(x['channel']);pre.append(f"{x['channel']}: {x['actual']}");tg.append(f"{x['channel']}: {x['expected']}");post.append(f"{x['channel']}: {y['actual']}"if y else f"{x['channel']}: 未执行")
  if not pre:pre.append('最终值观察：'+z['bad_status']);tg.append('独立最终值');post.append('最终值观察：'+z['candidate_status'])
 for n,values,st,title in [('badfinal',pre,'CONFLICT'if any(z['bad_status']=='CONFLICT'for z in v['typed_final'])else'UNKNOWN','错误草案实际'),('targetfinal',tg,'TARGET','独立要求'),('afterfinal',post,'MATCH'if v['actual_candidate_original_gate']and v['actual_candidate_original_gate']['status']=='TESTED'else'UNKNOWN','候选实际（或未知）')]:node(n,title+'\n'+('\n'.join(values[:8])or'无完整最终观察'),st)
 same('badfinal','targetfinal','afterfinal');edge('badfinal','targetfinal',style='invis');edge('targetfinal','afterfinal',style='invis')
 typed_inputs={z['input_sha256']for z in v['typed_final']};workflow_inputs={z['input_sha256']for z in v['workflow']}
 if typed_inputs:
  header='另一个独立最终值测试（不同输入；不连接上方调用链）'if not typed_inputs&workflow_inputs else'独立最终值测试（独立观察；不连接上方调用链）'
  node('typedsection',header+'\n'+' · '.join(z['goal_id']+' '+z['input_sha256'][:10]for z in v['typed_final']),'TARGET',shape='note')
  edge(last[1],'typedsection',style='invis',minlen='2');edge('typedsection','targetfinal',style='invis')
 else:edge(last[1],'targetfinal',style='invis',minlen='2')
 node('legend','实线：实际观察的先后（不是任意数据因果）\n虚线：比较实际与独立要求；灰色：未知/未执行。\n原规则门禁：错误 '+str((v['actual_bad_original_gate']or{}).get('status','UNKNOWN'))+'；候选 '+str((v['actual_candidate_original_gate']or{}).get('status','UNKNOWN')),'UNKNOWN',shape='note')
 edge('targetfinal','legend',style='invis');lines.append('}');return ('\n'.join(lines)+'\n').encode()
def invoke(a,Workspace,exact_config,read_json,cli):
 need(all(raw(m.__file__)==PINS[k]for k,m in [('pair',pair),('flow',flow),('typed',typed),('render',render),('graph',graph)]),'E_ENGINE','exact original actual workflow/candidate/render components')
 cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')==typed.PROFILE,'E_SCOPE','exact locked ordinary authority')
 need(1<=a.trace_limit<=16384 and 1<=a.budget<=5000000,'E_RESOURCE','bounded actual workflow')
 r=read_json(a.request);rh=raw(a.request);need(type(r)is dict and set(r)=={'schema','workflow_goals','final_goals','family'}and r['schema']==SCHEMA and r['family']==FAMILY and rh==a.request_sha256,'E_SCOPE','exact explicit two-existing-reference diagnostic family')
 gs,fs=r['workflow_goals'],r['final_goals'];need(type(gs)is list and 1<=len(gs)<=3 and type(fs)is list and 1<=len(fs)<=3 and len(gs)+len(fs)<=4,'E_RESOURCE','complete bounded approved workflow/final catalog')
 need(a.draft.is_file()and stat.S_ISREG(a.draft.stat().st_mode)and a.draft.stat().st_size<=2*1024*1024,'E_RESOURCE','bounded full draft');dh=raw(a.draft);draft=read_json(a.draft);need(dh==a.draft_sha256==raw(a.draft),'E_PIN','exact supplied draft bytes')
 need(not a.output.exists(),'E_OUTPUT','new private output');render.repair.disk_guard(a.output.parent);out=a.output;out.mkdir();ws=Workspace(cfg,write=False)
 try:
  pin=read_json(a.pin);snap=ws.read(pin);scope=typed.scope(ws,snap);proof=snap['relation_report']['library_lock_provenance']
  gv,gp=flow.goal_views(cli,gs);fv,fp=typed.previous.goal_views(cli,fs);approved={(x['entry'],sha(x['args']))for x in ws.impl.policy.doc['cases']}
  need(all((vv[x['id']]['root_def_id'],sha(x['args']))in approved for seq,vv in ((gs,gv),(fs,fv))for x in seq),'E_SCOPE','exact original Gate cases only')
  before=save(out/'independent-before-location.json',{'program':pin,'request_sha256':rh,'draft_raw_sha256':dh,'workflow_goal_pins':gp,'final_goal_pins':fp,'explicit_family':FAMILY});bh=raw(before)
  found,why=locate(snap,draft,gv);loc=save(out/'family-before-actual.json',{'independent_before_sha256':bh,'automatic':found,'reason':why,'actual_claimed':False});lh=raw(loc)
  bad=None;rows=[];issues=[];proposal=None;winner=None
  if found:
   cache={};sites=found['sites'];bv=found['supplied_bad_values']
   bad=pair.candidates(ws,snap,scope,sites,bv,proof,gs,gv,fs,fv,out/'bad',a,cache)
   if bad.get('candidate_source_sha256'):
    need(bad['candidate_source_sha256']==found['exact_whole_draft_sha256']==sha(draft),'E_PIN','actual draft is not exact supplied source')
    issues,why=anchors(bad['workflow'],sites)
   else:
    need(bad['status'] in ('UNKNOWN','REFUSED'),'E_EVIDENCE','missing actual checked source')
    why='supplied draft cannot be verified in existing checked scope'
   rows=[bad]
   p=save(out/'actual-conflict-anchors-before-candidates.json',{'draft_sha256':sha(draft),'family_sha256':lh,'actual_anchors':issues,'reason':why});ph=raw(p)
   if {q['receiver_node_id']for q in issues}=={s['node_id']for s in sites} and bad.get('workflow_status')=='CONFLICT'and bad.get('final_status')=='CONFLICT'and bad['original_gate']['status']=='REJECTED':
    for i,vals in enumerate(found['family']):
     if vals==bv:continue
     render.repair.disk_guard(out);need(raw(loc)==lh and raw(p)==ph and raw(before)==bh,'E_STALE','frozen actual anchors/family changed')
     rows.append(pair.candidates(ws,snap,scope,sites,vals,proof,gs,gv,fs,fv,out/('candidate-'+str(i)),a,cache))
    wins=[q for q in rows if q['status']=='ALL_MATCH']
    if len(wins)==1 and all(q['status']in ('REFUSED','ALL_MATCH')for q in rows)and restored(wins[0]['workflow'],issues):
     winner=wins[0];proposal={'action':'REVIEW_ISOLATED_RECORD_CONNECTION_PAIR','values':winner['values'],'node_ids':[s['node_id']for s in sites],'candidate_source_sha256':winner['candidate_source_sha256'],'original_gate':winner['original_gate'],'preview_token':None,'publication':'NOT_PUBLISHED'}
     why='one declared pair restored both actual observed call anchors and independent workflow/final plus original Gate'
    else:why='bounded actual family ambiguous or incomplete'
   else:why=why or'independent actual workflow does not identify both distinct receiver conflicts; no candidate selection'
   need(raw(p)==ph,'E_STALE','frozen actual anchor report changed')
  need(ws.read(pin)==snap and typed.scope(ws,snap)==scope and flow.goal_views(cli,gs)[1]==gp and typed.previous.goal_views(cli,fs)[1]==fp and raw(before)==bh and raw(loc)==lh and raw(a.request)==rh and raw(a.draft)==dh,'E_STALE','original authority/independent goal or draft changed')
  need(len({x['id']for x in gs+fs})==len(gs)+len(fs),'E_SCOPE','distinct workflow and final evidence ids')
  v=view(found,bad,winner,why,{x['id']:sha(x['args'])for x in gs+fs});vp=save(out/'alignment-view.json',v);dp=out/'alignment.dot';sp=out/'alignment.svg';dp.write_bytes(diagram(v));sp.write_bytes(render.safe_svg(dp.read_bytes()))
  z={'ok':True,'schema':'bind.standard-locked-observed-connection-repair-report-v1','program':pin,'status':'VERIFIED_UNIQUE_OBSERVED_CONNECTION_PAIR_REPAIR'if proposal else'UNKNOWN','reason':why,'original_policy_sha256':scope['approved_policy_sha256'],'workflow_goal_pins':gp,'final_goal_pins':fp,'automatic_locations':found,'family_proof_sha256':lh,'supplied_draft_raw_sha256':dh,'actual_bad':bad,'actual_conflict_anchors':issues,'candidates':rows,'proposal':proposal,'alignment':{'view_sha256':raw(vp),'dot_sha256':raw(dp),'svg_sha256':raw(sp)},'approval_granted':False,'publication':'NOT_PUBLISHED','scope':'actual current bad draft direct scalar input observations and independently approved ordered values; four existing-ref choices; no accepted reference result, arbitrary data causation, or production commit'}
  save(out/'standard-locked-observed-connection-repair.json',z);return z,0
 finally:ws.close()
