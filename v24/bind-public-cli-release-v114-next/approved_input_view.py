"""Pinned read-only V47 approved-input witness for actual Studio."""
from pathlib import Path
from types import SimpleNamespace
import tempfile
from experiments.object_view import need,sha,canon
import typed_pattern_view as tp
import approved_input_witness as aw
TP='51ad665cfa661556a36dedfb1ec94eab71eddc06efd2e50f81b581626cc12026'
AW='15721a34469efa12f4c7f0631d0ed3d2dd83284bd52216869fb66f7377bec229'
def register(subs):
 p=subs.add_parser('approved-input-view',help='current pinned approved input workbench; no edit authority')
 sub=p.add_subparsers(dest='approved_input_action',required=True)
 for k in ('info','run'):
  q=sub.add_parser(k);g=q.add_mutually_exclusive_group(required=True);g.add_argument('--source',type=Path);g.add_argument('--workspace',type=Path);q.add_argument('--pin',type=Path,required=True);q.add_argument('--goal-store',type=Path,required=True)
  if k=='run':
   q.add_argument('--request',type=Path,required=True);q.add_argument('--approved-goal-pin',type=Path,required=True);q.add_argument('--output',type=Path,required=True);q.add_argument('--max-inputs',type=int,default=64);q.add_argument('--max-static-steps',type=int,default=4096);q.add_argument('--trace-limit',type=int,default=2048)
def invoke(a,Workspace,exact_config,read_json,pin_validate,file_pin,ROOT,cli):
 need(tp.raw(tp.__file__)==TP and tp.raw(aw.__file__)==AW,'E_ENGINE','exact frozen V46/V47 required')
 pin=read_json(a.pin);base=SimpleNamespace(source=a.source,workspace=a.workspace,pin=a.pin,goal_store=a.goal_store,typed_pattern_action='info')
 info,_=tp.invoke(base,Workspace,exact_config,read_json,pin_validate,file_pin,ROOT,cli)
 gp=info['approved_goal_pin'];need(gp is not None,'E_SCOPE','no host-selected current independently approved typed goal')
 g=tp.command([cli,'goal','view','--store',a.goal_store,'--approved','--revision',gp['approved_revision']])['value']
 need(g['pin']['approved_sha256']==gp['approved_sha256']==sha(g['object']),'E_PIN','actual approved goal differs')
 need(g['object']['root_def_id']==info['entry'],'E_SCOPE','actual independent goal root differs')
 info['approved_cases']=[{'id':x['id'],'input_sha256':x['input_sha256']}for x in g['object']['cases']]
 info['approved_cross_case_order']='UNKNOWN';info['scope']='approved concrete input identity only; predicted order is not an independently approved order'
 if a.approved_input_action=='info':return info,0
 need(read_json(a.approved_goal_pin)==gp,'E_STALE','current approved goal pin changed')
 req=read_json(a.request);need(type(req)is dict and set(req)=={'schema','baseline','axes','case_id','match'}and req['schema']=='bind.approved-input-witness-v1','E_INPUT','exact finite witness request; no goal-store path authorized')
 ws=None;fixed=None
 try:
  if a.workspace:
   cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')=='typed-node-edit-v1'and not cfg.get('source_profile'),'E_SCOPE','explicit typed-node workspace required')
   ws=Workspace(cfg);snap=ws.read(pin);source=snap['source'];fixed=ws.impl.engine.core;need(tp.raw(fixed)==tp.FIXED and ws.impl.engine.core_sha==tp.FIXED,'E_ENGINE','exact fixed workspace core required')
  else:source=read_json(a.source);pin_validate(pin,file_pin(source))
  need(sha(source)==pin['source_sha256'],'E_PIN','actual source differs')
  with tempfile.TemporaryDirectory(prefix='approved-input-view-')as td:
   w=Path(td);sp=tp.save(w/'source.json',source);rp=tp.save(w/'request.json',req)
   v=aw.run(cli,sp,rp,a.goal_store,gp['approved_revision'],gp['approved_sha256'],a.output,a.max_inputs,a.max_static_steps,a.trace_limit)
   result=aw.summary(v,a.output);result.pop('evidence',None);result.pop('selected_input',None);result.pop('actual_value',None)
   result['selected_input_json']=canon(v['selected_input']).decode()if v['selected_input']is not None else None
   result['actual_value_json']=canon(v['actual']['value']).decode()if v.get('actual',{}).get('status')=='actual_complete'else None
   plan=tp.read(a.output/'prediction.json');need(tp.raw(a.output/'prediction.json')==v['prediction_raw_sha256'],'E_PIN','frozen prediction differs')
   ir=tp.read(a.output/'checked-ir.json');ih=sha(ir);need(ih==plan['checked_ir_sha256'],'E_PIN','checked IR differs')
   def card(m):
    site=next((s for s in info['sites']if s['definition_id']==m['definition']and s['source_path']==m['path']and s['pc']==m['pc']),None)
    need(site is not None,'E_PIN','actual checked site differs')
    return {'definition_id':m['definition'],'path':m['path'],'pc':m['pc'],'case':m['case'],'payload_json':canon(m['payload']).decode(),'case_node_id':site['case_node_ids'].get(m['case'])}
   predicted=(plan['prediction']or{}).get('matches',[]);result['predicted_match_cards']=[card(m)for m in predicted[:128]];result['predicted_match_omitted']=max(0,len(predicted)-128)
   actual=v.get('actual',{}).get('matches',[])if v['status']=='VERIFIED_PREDICTED_ACTUAL_PATH'else []
   result['actual_match_cards']=[card(m)for m in actual[:128]];result['actual_match_omitted']=max(0,len(actual)-128)
   result['fixed_source_ir_compatible']=False
   if fixed:
    x=tp.command([fixed,'translate',sp,'--expect-source-sha',sha(source)]);need(x['independent_transport_verified']and x['ir']==ir,'E_SCOPE','actual fixed authority checked wire differs')
    ip=tp.save(w/'wire.json',ir);c=tp.command([fixed,'check-ir',ip,'--expect-ir-sha',ih,'--revision',1]);need(c['checked_ir_raw_sha256']==ih,'E_PIN','actual fixed independent IR differs')
    if v['status']=='VERIFIED_PREDICTED_ACTUAL_PATH':
     j=tp.read(a.output/'candidate-actual'/'source-journal.json');z=tp.read(a.output/'candidate-actual'/'checked-ir-journal.json');opts=['--args',canon(j['args']).decode(),'--revision',1,'--budget',1000000]
     x=tp.command([fixed,'run',sp,'--expect-source-sha',sha(source),*opts]);y=tp.command([fixed,'run-ir',ip,'--expect-ir-sha',ih,*opts])
     need(all((f['value'],f['steps'],f['checked_ir_sha256'])==(j['actual']['value'],j['actual']['steps'],ih)for f in (x,y,z['actual'])),'E_EVIDENCE','fixed authority and actual observer differ')
     result['fixed_source_ir_compatible']=True
   alignment=v.get('approved_goal_alignment');result['goal_cards']=None
   if alignment:
    obs=alignment['observations'];rels=alignment['relations'];result['goal_cards']={'observations':[{'channel':r['channel'],'occurrence':r['occurrence'],'status':r['status'],'expected_json':canon(r['expected']).decode(),'actual_json':canon(r['actual']).decode()if 'actual'in r else None}for r in obs[:64]],'relations':[{k:r.get(k)for k in ('from','to','kind','status','reason')}for r in rels[:128]],'omitted':max(0,len(obs)-64)+max(0,len(rels)-128)}
   if ws:ws.read(pin)
   else:pin_validate(pin,file_pin(read_json(a.source)))
   need(tp.goal_info(cli,a.goal_store)==gp,'E_STALE','independent goal changed during view')
   info['witness']=result;need(len(canon(info))<=1024*1024,'E_RESOURCE','bounded actual approved witness view');return info,0
 finally:
  if ws:ws.close()
