"""Explicit existing V35 scalar observer on already checked Graph wizard origin.
Never treats schema5 refusal as a verified path. No authority mutation.
"""
import json,sys
from pathlib import Path
from types import SimpleNamespace
H=Path(__file__).resolve().parent;R=H.parent
sys.path[:0]=[str(R/'bind-object-model-v30-next'),str(R/'bind-object-model-unify')]
from experiments.object_view import need,sha
import standard_multi_goal_workflow as multi
import branch_witness as bw
from standard_goal_workflow import raw,read,save,command,FIXED
def main():
 p,request,out=map(Path,sys.argv[1:]);q=read(request);v=q['approved'];pin=q['program'];args=q['args'];c=p/'checked';lock=read(c/'standard-transport-lock.json');origin=read(p/'graph-goal-origin-binding.json')
 need(origin['current_program']==pin and origin['approved_target_sha256']==v['pin']['approved_sha256']==sha(v['object'])and lock['standard_source_sha256']==pin['source_sha256']and lock['actual_program_revision']==pin['revision'],'E_PIN','exact actual wizard origin/transport required')
 reject=read(p/'actual/trace-actual-source.stdout');need(reject['code']=='E_TARGET_UNSUPPORTED'and reject['checked_ir_sha256']==lock['actual_checked_ir_sha256'],'E_SCOPE','only explicit original typed-observer wire scope refusal')
 ir=read(c/'checked-ir.json');doc=read(c/'source.json');h=sha(ir);core=Path(q['core']);trace=R/'bind-v35-call-flow/bind-core-call-flow-v35';need(h==lock['actual_checked_ir_sha256']and sha(doc)==lock['derived_transport_sha256']and raw(core)==FIXED and raw(trace)==bw.CORE and raw(multi.__file__)=='8e5a07d658638c4b900def9738d5966072c31b9adb336128548933e65964828b','E_PIN','exact existing scalar proof components')
 need(ir['schema']==1 and not ir['imports']and not ir.get('constraints')and not ir.get('atomic_regions')and all(not f['effect_mask']and not f['may_pause']and not f['requires_atomic']and not f['type_params']and f['returns']in ('i64','bool')and all(x['type']in ('i64','bool')for x in f['ports'])for f in ir['functions']),'E_SCOPE','only exact pure scalar schema1 linked graph')
 root=ir['functions'][ir['entry']]['id'];need(root==v['payload']['root_def_id'],'E_PIN','exact independent root')
 out.mkdir();x,rc=command(out,'v35-translate',[trace,'translate',c/'source.json','--expect-source-sha',sha(doc)]);need(rc==0 and x['ok']and x['ir']==ir and x['checked_ir_sha256']==h and x['independent_transport_verified'],'E_PIN','V35 independently translated exact checked IR')
 x,rc=command(out,'v35-check-ir',[trace,'check-ir',c/'checked-ir.json','--expect-ir-sha',h,'--revision',pin['revision']]);need(rc==0 and x['ok']and x['checked_ir_sha256']==x['checked_ir_raw_sha256']==h and x['revision']==pin['revision'],'E_PIN','V35 exact revision check')
 t={'sp':c/'source.json','ip':c/'checked-ir.json','ir':ir,'h':h,'doc':doc,'core':core,'trace':trace,'rev':pin['revision'],'root':root}
 pred=multi.fixed_prediction(t,args,SimpleNamespace(max_states=12000,solver_ms=150,loop_backedges=16));pr=out/'prediction.json';save(pr,pred);ph=raw(pr)
 r=multi.actual(t,out/'actual',args,pred['prediction'],16384);need(raw(pr)==ph,'E_PIN','frozen scalar path prediction changed');a=multi.align(t,r,args,v['payload'])
 result={'status':a['status'],'case_id':a.get('case_id'),'actual_value':r.get('value'),'observations':a.get('observations',[]),'relations':a.get('relations',[]),'observer_profile':'EXPLICIT_V35_SCALAR_CALL_FLOW','actual_source_ir_agreement':r['status']=='VERIFIED_COMPLETE','scope':'existing V35 scalar complete predicted/observed path; independent old approval unchanged','reason':a.get('reason')}
 save(out/'receipt.json',result);print(json.dumps({'ok':True,**result},ensure_ascii=False))
if __name__=='__main__':main()
