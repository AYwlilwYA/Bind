#!/usr/bin/env python3
"""Reusable explicit actual call-flow v2 observation, separate from old CLI.

Run the pinned new interpreted core and independently checked IR; compare
actual traces, verify data provenance and optionally compare exact existing
approved goal view. Read-only source and target; no authority publication.
"""
from pathlib import Path
import argparse,hashlib,json,os,subprocess,sys
from types import SimpleNamespace
from call_flow_evidence import *
CORE_SHA='ee11a4aa7f8cc9af3e2e43cac17787cad6869dd59e676e4dc09f7ed0f951c4aa'
def raw(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def parse(p):
    def pairs(xs):
        d={}
        for k,v in xs:need(k not in d,'duplicate JSON key');d[k]=v
        return d
    return json.loads(Path(p).read_bytes(),object_pairs_hook=pairs)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--release',required=True,type=Path)
    p.add_argument('--core',required=True,type=Path)
    p.add_argument('--source',required=True,type=Path)
    q=p.add_mutually_exclusive_group();q.add_argument('--args');q.add_argument('--args-file',type=Path)
    p.add_argument('--output',required=True,type=Path);p.add_argument('--trace-limit',type=int,default=1024)
    p.add_argument('--approved-target',type=Path);p.add_argument('--approved-target-sha256')
    a=p.parse_args()
    need(raw(a.core)==CORE_SHA,'actual V35 core pin differs, no fallback')
    need(1<=a.trace_limit<=16384,'trace limit outside bound')
    need(bool(a.approved_target)==bool(a.approved_target_sha256),'explicit independent approved target and SHA pair required')
    need(a.output.parent.is_dir()and not os.path.lexists(a.output),'new observation output directory required')
    sys.path[:0]=[str(a.release/'bind-public-cli-release-v28-next'),str(a.release/'bind-object-model-unify')]
    import flow_view,flow_evidence,goal_trace_alignment
    source=parse(a.source);args=parse(a.args_file)if a.args_file else json.loads(a.args or '{}')
    need(isinstance(args,dict),'ordinary stable input args object required')
    target,pin=flow_evidence.target_object(a,parse)
    if target:
        need(goal_trace_alignment.has_profile(target)and not goal_trace_alignment.identity_profile(target),'explicit synchronous runtime-leaf goal only')
    a.output.mkdir()
    def save(name,x):
        f=a.output/name;f.write_bytes(canon(x));return f
    def call(name,*argv):
        r=subprocess.run([str(a.core),*map(str,argv)],capture_output=True,timeout=120)
        need(raw(a.core)==CORE_SHA,'core bytes changed during execution')
        x=json.loads(r.stdout);save(name,{'returncode':r.returncode,'actual':x})
        return r.returncode,x
    src=save('source.json',source);rc,tr=call('translate.json','translate',src,'--expect-source-sha',sha(source))
    need(rc==0 and tr['ok']and tr['independent_transport_verified'],'actual source compilation refused')
    ir=tr['ir'];ip=save('checked-ir.json',ir);h=raw(ip)
    need(h==tr['checked_ir_sha256'],'actual checked wire digest differs')
    rc,chk=call('check-ir.json','check-ir',ip,'--expect-ir-sha',h,'--revision','1')
    need(rc==0 and chk['ok']and chk['checked_ir_sha256']==h==chk['checked_ir_raw_sha256'],'independent checked-IR loader refused')
    argfile=save('args.json',args);common=['--args-file',argfile,'--budget','100000','--trace-limit',a.trace_limit,'--revision','1','--call-flow-trace']
    rv,src_run=call('actual-source.json','run',src,'--expect-source-sha',sha(source),*common)
    ri,ir_run=call('actual-ir.json','run-ir',ip,'--expect-ir-sha',h,*common)
    need(rv==ri and src_run.get('value')==ir_run.get('value')and src_run.get('code')==ir_run.get('code')and src_run['steps']==ir_run['steps'],'actual source/IR execution differs')
    need(src_run.get('trace',{}).get('events')==ir_run.get('trace',{}).get('events'),'actual source/IR event traces differ')
    if src_run.get('trace',{}).get('schema')!=SCHEMA:
        result={'ok':False,'code':'E_TARGET_UNSUPPORTED','reason':src_run.get('message','actual new call-flow trace not admitted')}
        save('report.json',result);print(json.dumps(result));return 1
    lock={'core_sha256':CORE_SHA,'raw_program_sha256':raw(src),'kind':'source','expected_canonical_sha256':sha(source),'revision':1,'authority':None}
    j=journal(lock,source['entry'],'actual-v35-observation',args,src_run,rv,a.trace_limit);save('journal.json',j)
    lk={'core_sha256':CORE_SHA,'raw_program_sha256':h,'kind':'checked-ir','expected_canonical_sha256':h,'revision':1,'authority':None}
    ji=journal(lk,source['entry'],'actual-v35-observation',args,ir_run,ri,a.trace_limit);save('ir-journal.json',ji)
    evidence=Evidence(j,ir,CORE_SHA);graph=evidence.report();save('causal-v2.json',graph)
    actual_ir_evidence=Evidence(ji,ir,CORE_SHA);ig=actual_ir_evidence.report();save('ir-causal-v2.json',ig)
    need(graph['status']==ig['status']and [(e['kind'],e['evidence'])for e in graph['edges']]==[(e['kind'],e['evidence'])for e in ig['edges']],'independent causal graphs differ')
    report={'ok':graph['status']=='verified_complete','trace_profile':SCHEMA,'core_sha256':CORE_SHA,'checked_ir_sha256':h,'actual_result':src_run.get('value'),'actual_code':src_run.get('code'),'logical_steps':src_run['steps'],'source_ir_trace_equal':True,'causal_status':graph['status'],'data_dependency_query':'call_flow_evidence.reach_data on causal-v2.json; occurrence-based, not equal-payload identity'}
    if target:
        need(flow_evidence.target_object(a,parse)==(target,pin),'independent goal changed during observation')
        program={'store_id':None,'revision':'sha256:'+sha(source),'snapshot_sha256':None,'source_schema':1,'source_sha256':sha(source)}
        checked={'program':program,'checked_ir_sha256':h,'checked_ir_raw_sha256':h,'resolved_graph_sha256':tr.get('resolved_graph_sha256'),'scope_root_def_id':source['entry'],'compiler_sha256':CORE_SHA,'checker_sha256':CORE_SHA}
        flow=flow_view.derive(source,ir,program,checked,None,'full');save('flow.json',flow)
        alignment,_,_,causal,_,_=flow_evidence.components()
        obs,leaf=goal_trace_alignment.align_runtime_case(target,flow,j,evidence,graph,alignment,causal)
        save('approved-target.json',target);save('goal-observations.json',obs);save('goal-runtime-alignment.json',leaf)
        report.update(approved_target_sha256=sha(target),approved_target_pin=pin,actual_goal_status=obs['status'],actual_goal_causal_status=leaf['causal']['status'])
        report['ok']=report['ok']and obs['status']=='observed_match'
        if obs['status']=='conflict':report['code']='E_FLOW_CONFLICT'
    if not report['ok']and 'code'not in report:report['code']='E_PENDING'
    save('report.json',report);print(json.dumps(report,ensure_ascii=False));return 0 if report['ok']else 1
if __name__=='__main__':
    try:raise SystemExit(main())
    except (ValueError,KeyError,TypeError,OSError,RuntimeError) as e:
        print(json.dumps({'ok':False,'code':getattr(e,'code','E_CALL_FLOW_EVIDENCE'),'error':str(e)}));raise SystemExit(1)
