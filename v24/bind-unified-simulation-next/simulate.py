#!/usr/bin/env python3
"""Finite, explicit virtual-input exploration and re-execution of the real Bind CLI.
No expression evaluator, branch predictor, hidden host grant or fabricated path.
"""
import argparse, hashlib, itertools, json, pathlib, subprocess, tempfile, sys
from copy import deepcopy
MAX_CASES=32
MAX_RECEIPT=8*1024*1024
MAX_TOTAL=24*1024*1024
def require(ok,message):
    if not ok: raise ValueError(message)
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')
def sha_bytes(x):return hashlib.sha256(x).hexdigest()
def sha_file(p):
    h=hashlib.sha256()
    with pathlib.Path(p).open('rb') as f:
        for block in iter(lambda:f.read(65536),b''):h.update(block)
    return h.hexdigest()
def pairs(xs):
    d={}
    for k,v in xs:
        require(k not in d,'duplicate JSON key '+k);d[k]=v
    return d
def read(p):
    path=pathlib.Path(p);require(path.stat().st_size<=MAX_RECEIPT,'simulation input/journal exceeds transport bound')
    return json.loads(path.read_bytes(),object_pairs_hook=pairs,parse_float=lambda _:(_ for _ in ()).throw(ValueError('floating point not Bind transport')),parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite input')))
def write_new(p,x):
    with pathlib.Path(p).open('xb') as f:f.write(canonical(x)+b'\n')
def checked_lock(p,expected,evidence_path,evidence_sha,revision):
    if not evidence_path:
        require(not evidence_sha,'evidence SHA without evidence file');return None
    require(evidence_sha and sha_file(evidence_path)==evidence_sha,'checked evidence hash mismatch')
    x=read(evidence_path);ch=x['checked'];pin=x['program']
    require(x['schema']=='bind.checked-program-evidence-v1' and ch['program']==pin,'invalid checked evidence pin')
    require(pin['revision']==revision and ch['checked_ir_sha256']==expected and ch['checked_ir_raw_sha256']==sha_file(p),'actual IR or runtime revision differs from pinned evidence')
    return {'program_pin':pin,'evidence_sha256':evidence_sha,'scope':'previous_checked_evidence_exact_ir_projection_not_live_store_lookup'}
FIELDS={'args','scheduler','cells','post','cancel','budget','quantum','max_frames','until','max_turns','trace_limit'}
DEFAULT={'args':{},'scheduler':False,'cells':{},'post':[],'cancel':[],'budget':10000000,'quantum':1,'max_frames':65536,'until':None,'max_turns':10000000,'trace_limit':1024}
def checked_scenario(x):
    require(set(x)==FIELDS,'invalid case settings')
    require(type(x['scheduler']) is bool and isinstance(x['args'],dict) and isinstance(x['cells'],dict) and isinstance(x['post'],list) and isinstance(x['cancel'],list),'malformed case data')
    for k in ('budget','quantum','max_frames','max_turns','trace_limit'):
        require(type(x[k]) is int and 0<x[k]<=2**63-1,k+' must be positive exact integer')
    require(x['quantum']<=65536 and x['max_frames']<=65536 and x['trace_limit']<=16384,'case limit outside profile')
    require(x['until'] is None or type(x['until']) is int and 0<=x['until']<=2**63-1,'invalid until')
    require(x['scheduler'] or (not x['cells'] and not x['post'] and not x['cancel'] and x['until'] is None and x['quantum']==1),'virtual settings require scheduler:true')
    return x
def expand(suite):
    require(suite.get('schema')=='bind.simulation-cases-v1' and set(suite)<= {'schema','entry','defaults','cases'},'invalid scenario schema')
    require(isinstance(suite['entry'],str) and suite['entry'] and isinstance(suite['cases'],list),'entry/cases required')
    defaults=suite.get('defaults',{});require(set(defaults)<=FIELDS,'unsupported default field')
    result=[];seen=set()
    for item in suite['cases']:
        require(isinstance(item,dict) and set(item)<=FIELDS|{'id','choices'},'unknown case field')
        name=item['id'];require(isinstance(name,str) and name and len(name)<=128 and name not in seen,'invalid/duplicate case identity');seen.add(name)
        base={**deepcopy(DEFAULT),**deepcopy(defaults),**deepcopy({k:v for k,v in item.items() if k in FIELDS})}
        choices=item.get('choices',{});require(isinstance(choices,dict),'choices must be an object')
        keys=sorted(choices)
        total=1
        for k in keys:
            require(k in FIELDS-{'args'} or k.startswith('arg.') and len(k)>4,'choice target must be a setting or arg.PORT')
            require(isinstance(choices[k],list) and choices[k],'choice domain must be explicit nonempty list')
            total*=len(choices[k]);require(total+len(result)<=MAX_CASES,'explicit finite case domain exceeds 32')
        for index,values in enumerate(itertools.product(*(choices[k] for k in keys))):
            x=deepcopy(base)
            for k,v in zip(keys,values):
                if k.startswith('arg.'):x['args'][k[4:]]=v
                else:x[k]=v
            result.append((name if not keys else name+'/'+str(index),checked_scenario(x)))
    require(result and len(result)<=MAX_CASES,'no cases or too many cases')
    return result
def run_case(core,program,lock,entry,case):
    require(sha_file(core)==lock['core_sha256'] and sha_file(program)==lock['raw_program_sha256'],'core/program changed before execution')
    cmd=[str(core),'run-ir' if lock['kind']=='checked-ir' else 'run',str(program),'--entry',entry,'--revision',str(lock['revision']),
         '--expect-ir-sha' if lock['kind']=='checked-ir' else '--expect-source-sha',lock['expected_canonical_sha256'],
         '--budget',str(case['budget']),'--max-frames',str(case['max_frames']),'--trace-limit',str(case['trace_limit'])]
    for k in ('cells','post','cancel'):require(len(canonical(case[k]))<=65536,'virtual option transport exceeds 64 KiB; split explicit scenario')
    if case['scheduler']:
        cmd+=['--scheduler','--quantum',str(case['quantum']),'--max-turns',str(case['max_turns']),
              '--cells',canonical(case['cells']).decode(),'--post',canonical(case['post']).decode(),'--cancel',canonical(case['cancel']).decode()]
        if case['until'] is not None:cmd+=['--until',str(case['until'])]
    with tempfile.TemporaryDirectory(prefix='bind-sim-') as d:
        f=pathlib.Path(d)/'args.json';encoded=canonical(case['args']);require(len(encoded)<=MAX_RECEIPT,'simulation argument transport exceeds 8 MiB');f.write_bytes(encoded)
        try:p=subprocess.run(cmd+['--args-file',str(f)],capture_output=True,timeout=45)
        except subprocess.TimeoutExpired:return {'status':'unknown_host_timeout','trace_available':False}
    require(sha_file(core)==lock['core_sha256'] and sha_file(program)==lock['raw_program_sha256'],'core/program changed during execution')
    if len(p.stdout)+len(p.stderr)>MAX_RECEIPT:return {'status':'unknown_output_bound','trace_available':False}
    try:x=json.loads(p.stdout,object_pairs_hook=pairs)
    except (ValueError,UnicodeError):return {'status':'unknown_invalid_core_transport','exit':p.returncode,'trace_available':False}
    key='checked_ir_sha256' if lock['kind']=='checked-ir' else 'source_sha256'
    require(x.get(key)==lock['expected_canonical_sha256'] and x.get('input_raw_sha256')==lock['raw_program_sha256'] and x.get('revision')==lock['revision'],'actual run identity mismatch')
    t=x.get('trace');available=isinstance(t,dict) and t.get('schema')=='bind.actual-flow-trace-v1' and isinstance(t.get('events'),list) and isinstance(t.get('branches'),list)
    if available:
        require(t['program_revision']==lock['revision'] and t['program'].get(key)==lock['expected_canonical_sha256'] and t['program']['entry']==entry,'trace pin mismatch')
    return {'status':'actual_execution','exit':p.returncode,'trace_available':available,'actual':x,'stderr':p.stderr.decode('utf-8','replace')}
def build_lock(args):
    core=pathlib.Path(args.core).resolve();program=pathlib.Path(args.program).resolve()
    require(sha_file(core)==args.core_sha256,'actual core SHA mismatch')
    proof=checked_lock(program,args.expected_sha256,args.checked_evidence,args.evidence_sha256,args.revision)
    require(not proof or args.kind=='checked-ir','checked evidence requires checked IR')
    return core,program,{'core_sha256':args.core_sha256,'raw_program_sha256':sha_file(program),
        'kind':args.kind,'expected_canonical_sha256':args.expected_sha256,'revision':args.revision,'authority':proof}
def journal_for(lock,entry,name,case,result):
    data={'schema':'bind.virtual-reexecution-journal-v1','scope':'isolated_interpreted_simulation_not_live_effect_replay',
          'lock':lock,'entry':entry,'case':name,'args_sha256':sha_bytes(canonical(case['args'])),'input':case,'result':result,
          'result_sha256':sha_bytes(canonical(result))}
    data['journal_sha256']=sha_bytes(canonical(data));return data
def explore(args):
    core,program,lock=build_lock(args);suite=read(args.scenarios);cases=expand(suite)
    out=pathlib.Path(args.output);out.mkdir(parents=False,exist_ok=False)
    rows={};summaries=[];complete=True;total=0
    for i,(name,case) in enumerate(cases):
        r=run_case(core,program,lock,suite['entry'],case);journal=journal_for(lock,suite['entry'],name,case,r)
        size=len(canonical(journal))+1
        if total+size>MAX_TOTAL:
            complete=False;break
        file=f'case-{i:03d}.json';write_new(out/file,journal);total+=size
        available=r.get('trace_available',False);complete=complete and available
        summary={'case':name,'file':file,'journal_sha256':journal['journal_sha256'],'status':r['status'],'trace_available':available}
        if r.get('actual'):
            summary['outcome']=r['actual'].get('status');summary['code']=r['actual'].get('code');summary['business_ok']=r['actual'].get('ok')
        if available:
            t=r['actual']['trace'];complete=complete and t['coverage_complete']
            summary.update(event_stream_complete=t['event_stream_complete'],coverage_complete=t['coverage_complete'],omitted_events=t['omitted_events'])
            for branch in t['branches']:
                k=(branch['definition'],branch['pc']);row=rows.setdefault(k,{x:branch[x] for x in ('definition','pc','path','true_successor_pc','false_successor_pc')})
                require(all(row[q]==branch[q] for q in ('path','true_successor_pc','false_successor_pc')),'branch locator conflict')
                for direction in ('true','false'):
                    n=branch[direction+'_count'];row[direction+'_count']=row.get(direction+'_count',0)+n
                    if n:row.setdefault(direction+'_cases',[]).append(name)
        summaries.append(summary)
    for row in rows.values():
        a,b=row.get('true_count',0),row.get('false_count',0)
        row['status']='observed_both' if a and b else 'observed_true_only' if a else 'observed_false_only' if b else 'not_observed'
    result={'schema':'bind.actual-path-exploration-v1','lock':lock,'entry':suite['entry'],'scenario_sha256':sha_file(args.scenarios),
        'configured_cases':len(cases),'recorded_cases':len(summaries),'coverage_complete_for_executed_cases':complete and len(summaries)==len(cases),
        'scope':'finite_explicit_input_domain_only_unobserved_not_impossible','cases':summaries,'branches':list(rows.values())}
    all_actual=len(summaries)==len(cases) and all(s['trace_available'] for s in summaries)
    result['all_cases_actually_traced']=all_actual
    write_new(out/'summary.json',result);print(json.dumps({'ok':all_actual,'recorded':len(summaries),'configured':len(cases),'coverage_complete_for_executed_cases':result['coverage_complete_for_executed_cases'],'summary':str(out/'summary.json')},ensure_ascii=False));return 0 if all_actual else 1
def replay(args):
    core,program,lock=build_lock(args);x=read(args.journal)
    require(x.get('schema')=='bind.virtual-reexecution-journal-v1' and x['lock']==lock,'journal schema or independent program/core lock mismatch')
    digest=x.pop('journal_sha256');require(sha_bytes(canonical(x))==digest and sha_bytes(canonical(x['result']))==x['result_sha256'],'journal checksum mismatch')
    require(x['result'].get('trace_available',False),'original run had no actual trace to compare')
    actual=run_case(core,program,lock,x['entry'],checked_scenario(x['input']));same=actual==x['result']
    result={'schema':'bind.virtual-reexecution-receipt-v1','journal_sha256':digest,'actual_sha256':sha_bytes(canonical(actual)),
        'expected_sha256':x['result_sha256'],'identical_actual_observations':same,'actual':actual,
        'scope':'same virtual input and interpreted core re-executed; bounded observation match is not recovery of unrecorded steps'}
    write_new(args.output,result);print(json.dumps({'ok':same,'identical_actual_observations':same,'output':args.output}));return 0 if same else 1
def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='cmd',required=True)
    for mode in ('explore','replay'):
        q=sub.add_parser(mode);q.add_argument('--core',required=True);q.add_argument('--core-sha256',required=True)
        q.add_argument('--program',required=True);q.add_argument('--kind',choices=['source','checked-ir'],required=True)
        q.add_argument('--expected-sha256',required=True);q.add_argument('--revision',type=int,required=True)
        q.add_argument('--checked-evidence');q.add_argument('--evidence-sha256');q.add_argument('--output',required=True)
        q.add_argument('--scenarios' if mode=='explore' else '--journal',required=True)
    a=p.parse_args()
    try:return explore(a) if a.cmd=='explore' else replay(a)
    except (ValueError,KeyError,OSError) as e:print(json.dumps({'ok':False,'code':'E_SIMULATION_INPUT','message':str(e)},ensure_ascii=False));return 1
if __name__=='__main__':sys.exit(main() or 0)
