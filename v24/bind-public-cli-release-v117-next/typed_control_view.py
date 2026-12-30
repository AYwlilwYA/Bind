"""Read-only pinned V49 mixed typed control view for actual Studio."""
from pathlib import Path
from types import SimpleNamespace
import tempfile
from experiments.object_view import need,sha,canon
import typed_pattern_view as tp
import typed_control_witness as cw
TP='51ad665cfa661556a36dedfb1ec94eab71eddc06efd2e50f81b581626cc12026'
CW='13ead50a33a2c0d8e170f4381e0491d3bc0f6d5ede613853efe13a3c3c2817f0'
def register(subs):
 p=subs.add_parser('typed-control-view',help='current pinned exact mixed branch/match projection view')
 sub=p.add_subparsers(dest='typed_control_action',required=True)
 for k in ('info','run'):
  q=sub.add_parser(k);g=q.add_mutually_exclusive_group(required=True);g.add_argument('--source',type=Path);g.add_argument('--workspace',type=Path);q.add_argument('--pin',type=Path,required=True);q.add_argument('--goal-store',type=Path)
  if k=='run':
   q.add_argument('--request',type=Path,required=True);q.add_argument('--approved-goal-pin',type=Path);q.add_argument('--output',type=Path,required=True);q.add_argument('--max-inputs',type=int,default=64);q.add_argument('--max-static-steps',type=int,default=30000);q.add_argument('--trace-limit',type=int,default=2048);q.add_argument('--verify-all-for-unreachable',action='store_true')
def invoke(a,Workspace,exact_config,read_json,pin_validate,file_pin,ROOT,cli):
 need(tp.raw(tp.__file__)==TP and tp.raw(cw.__file__)==CW,'E_ENGINE','exact frozen V46/V49 required')
 pin=read_json(a.pin);base=SimpleNamespace(source=a.source,workspace=a.workspace,pin=a.pin,goal_store=a.goal_store,typed_pattern_action='info')
 info,_=tp.invoke(base,Workspace,exact_config,read_json,pin_validate,file_pin,ROOT,cli)
 gp=info['approved_goal_pin'];info['approved_cases']=[]
 if gp:
  x=tp.command([cli,'goal','view','--store',a.goal_store,'--approved','--revision',gp['approved_revision']])['value'];need(x['pin']['approved_sha256']==gp['approved_sha256']==sha(x['object']),'E_PIN','exact independent approved goal differs')
  if x['object']['root_def_id']==info['entry']:info['approved_cases']=[{'id':c['id'],'input_sha256':c['input_sha256']}for c in x['object']['cases']]
  else:gp=None;info['approved_goal_pin']=None
 info['scope']='exact ordered projection of every visit to selected sites; no skipped visits, unselected sites omitted; path does not imply business approval'
 ws=None;fixed=None;reg=None
 try:
  if a.workspace:
   cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')=='typed-node-edit-v1'and not cfg.get('source_profile'),'E_SCOPE','explicit typed-node workspace required')
   ws=Workspace(cfg);snap=ws.read(pin);source=snap['source'];reg=snap['relation_report']['identity_registry'];fixed=ws.impl.engine.core;need(tp.raw(fixed)==tp.FIXED and ws.impl.engine.core_sha==tp.FIXED,'E_ENGINE','exact fixed workspace core required')
  else:source=read_json(a.source);pin_validate(pin,file_pin(source))
  need(sha(source)==pin['source_sha256'],'E_PIN','actual source differs')
  core=ROOT/'bind-v39-typed-match-flow/bind-core-typed-match-flow';need(tp.raw(core)==tp.ev.CORE,'E_ENGINE','exact V39 observation core required')
  with tempfile.TemporaryDirectory(prefix='typed-control-view-')as td:
   w=Path(td);sp=tp.save(w/'source.json',source);ir,ip=tp.actual_ir(core,sp,source,w);ih=sha(ir)
   if fixed:
    x=tp.command([fixed,'translate',sp,'--expect-source-sha',sha(source)]);need(x['independent_transport_verified']and x['ir']==ir,'E_SCOPE','actual fixed authority checked wire differs')
    x=tp.command([fixed,'check-ir',ip,'--expect-ir-sha',ih,'--revision',1]);need(x['checked_ir_raw_sha256']==ih,'E_PIN','actual fixed independent IR differs')
   sites=cw.table(ir);inv={(r['definition_id'],tp.path_of(r['definition_id'],r['path'])):n for n,r in reg['live'].items()}if reg else {}
   controls=[]
   for (d,pc,path),i in sites.items():
    k='branch'if i['op']=='jump_false'else'match';m=next((s for s in info['sites']if s['definition_id']==d and s['pc']==pc and s['source_path']==path),None)
    controls.append({'def_id':d,'pc':pc,'source_path':path,'kind':k,'values':[False,True]if k=='branch'else[a['case']for a in i['arms']],'node_id':inv.get((d,path)),'case_node_ids':m['case_node_ids']if m else {}})
   need(0<len(controls)<=128,'E_SCOPE','bounded checked mixed control sites')
   info['control_sites']=controls
   if a.typed_control_action=='run':
    req=read_json(a.request);need(type(req)is dict and set(req)=={'schema','baseline','axes','target','goal_case_id'}and req['schema']=='bind.typed-control-view-v1','E_INPUT','exact finite input mixed projection request')
    q={k:req[k]for k in ('baseline','axes','target')};q.update(schema='bind.typed-control-witness-v1',goal=None)
    if a.approved_goal_pin:
     need(a.goal_store and gp and read_json(a.approved_goal_pin)==gp,'E_STALE','exact independent approval changed or unavailable')
     q['goal']={'store':str(a.goal_store.resolve()),'revision':gp['approved_revision'],'approved_sha256':gp['approved_sha256'],'case_id':req['goal_case_id']}
    else:need(req['goal_case_id'] is None,'E_SCOPE','case selection requires independently approved goal')
    rp=tp.save(w/'request.json',q);v=cw.run(cli,sp,rp,a.output,a.max_inputs,a.max_static_steps,a.trace_limit,a.verify_all_for_unreachable)
    out=cw.summary(v,a.output);out.pop('evidence',None);out.pop('selected_input',None);out.pop('actual_value',None)
    out['selected_input_json']=canon(v['selected_input']).decode()if v['selected_input']is not None else None
    out['actual_value_json']=canon(v['actual']['value']).decode()if v.get('actual',{}).get('status')=='actual_complete'else None
    plan=tp.read(a.output/'prediction.json');need(tp.raw(a.output/'prediction.json')==v['prediction_raw_sha256']and plan['checked_ir_sha256']==ih and tp.read(a.output/'checked-ir.json')==ir,'E_PIN','frozen mixed prediction checked IR differs')
    keys={cw.key(r)for r in req['target']}
    def cards(rows):
     result=[]
     for r in rows:
      if cw.key(r)not in keys:continue
      site=next((s for s in controls if cw.key(s)==cw.key(r)),None);need(site,'E_PIN','selected checked control identity differs')
      node=site['node_id']if r['kind']=='branch'else site['case_node_ids'].get(r['value'])or site['node_id']
      result.append({**{k:r[k]for k in ('def_id','pc','source_path','kind','value','dispatch_index','successor_pc')},'payload_json':canon(r['payload']).decode()if 'payload'in r else None,'node_id':node})
     need(len(result)<=64,'E_RESOURCE','bounded selected projection cards');return result
    predicted=None
    if v['selected_input']is not None:
     rows=[r for r in plan['rows']if r['args_sha256']==sha(v['selected_input'])];need(len(rows)==1,'E_PIN','selected frozen prediction identity differs');predicted=rows[0]['mixed_control']
    out['predicted_projection_cards']=cards(predicted or []);out['actual_projection_cards']=cards(v.get('actual_mixed_control',[]));out['predicted_full_control_count']=len(predicted)if predicted is not None else None
    out['fixed_source_ir_compatible_runs']=[]
    if fixed:
     tags=[]
     if v['status']=='VERIFIED_PROJECTED_CONTROL_PATH':tags=['candidate-actual']
     elif v['status']=='PROVEN_UNREACHABLE_UNDER_EXPLICIT_FINITE_DOMAIN':tags=['domain-actual-'+str(i)for i in range(v['domain_count'])]
     for tag in tags:
      p=a.output/tag;j=tp.read(p/'source-journal.json');z=tp.read(p/'checked-ir-journal.json');need(j['args']==z['args']and tp.read(p/'checked-ir.json')==ir,'E_PIN','actual fixed-core witness bytes differ')
      opts=['--args',canon(j['args']).decode(),'--revision',1,'--budget',1000000]
      x=tp.command([fixed,'run',sp,'--expect-source-sha',sha(source),*opts]);y=tp.command([fixed,'run-ir',ip,'--expect-ir-sha',ih,*opts])
      need(all((f['value'],f['steps'],f['checked_ir_sha256'])==(j['actual']['value'],j['actual']['steps'],ih)for f in (x,y,z['actual'])),'E_EVIDENCE','fixed authority actual source/IR differs')
      out['fixed_source_ir_compatible_runs'].append(tag)
    out['goal_cards']=None
    alignment=v.get('approved_goal_alignment')
    if alignment:
     obs=alignment['observations'];rels=alignment['relations'];out['goal_cards']={'observations':[{'channel':r['channel'],'occurrence':r['occurrence'],'status':r['status'],'expected_json':canon(r['expected']).decode(),'actual_json':canon(r['actual']).decode()if 'actual'in r else None}for r in obs[:64]],'relations':[{k:r.get(k)for k in ('from','to','kind','status','reason')}for r in rels[:128]],'omitted':max(0,len(obs)-64)+max(0,len(rels)-128)}
    info['witness']=out
   if ws:ws.read(pin)
   else:pin_validate(pin,file_pin(read_json(a.source)))
   if a.typed_control_action=='run'and a.approved_goal_pin:need(tp.goal_info(cli,a.goal_store)==gp,'E_STALE','independent goal changed during view')
   need(len(canon(info))<=1024*1024,'E_RESOURCE','bounded current mixed path result');return info,0
 finally:
  if ws:ws.close()
