#!/usr/bin/env python3
"""Unified read-only root branch prediction on exact checked-IR evidence."""
import argparse,hashlib,json,os,stat,subprocess,sys
from pathlib import Path
ROOT_SHA='300ad5075f7b85ba05320a3e9574b4f96b01f621a330fc5c910e9b7043ca437d'
PATH_SHA='96e0dcef94a749a0465279cb582899b3cbc7f5009ecca9a094d5c2c63e6f45d2'
def sha(x):return hashlib.sha256(x).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def need(v,m):
    if not v:raise ValueError(m)
def parse(b):
    def pairs(xs):
        d={}
        for k,v in xs:need(k not in d,'duplicate input key');d[k]=v
        return d
    return json.loads(b,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('invalid JSON constant')))
def capture(p,expected,limit=4*1024*1024):
    p=Path(p);need(p.is_absolute()and p.resolve()==p,'exact canonical input path')
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        a=os.fstat(fd);sig=lambda z:(z.st_dev,z.st_ino,z.st_mode,z.st_nlink,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
        need(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and a.st_size<=limit,'bounded regular single-link input')
        with os.fdopen(os.dup(fd),'rb')as f:b=f.read(limit+1)
        need(len(b)==a.st_size and sig(a)==sig(os.fstat(fd))==sig(p.lstat())and p.resolve()==p and sha(b)==expected,'input identity/SHA changed')
        return b,sig(a)
    finally:os.close(fd)
def source_path(f,p):return '$/defs/'+f+'/'+('/'.join(str(x).replace('~','~0').replace('/','~1')for x in p))
def reason_class(s):
    if any(q in s for q in ('no feasible','inconsistent','empty Bool')):return 'NO_WITNESS_IN_SUPPLIED_DOMAIN'
    if 'control path cap' in s:return 'CONTROL_PATH_LIMIT'
    if 'multiple structural routes' in s:return 'MULTIPLE_STRUCTURAL_PATHS'
    if any(q in s for q in ('locked/dynamic','unsupported non-leaf','unsupported pure callee')):return 'UNSUPPORTED_CALL_SCOPE'
    if any(q in s for q in ('unsupported','not a simple','not a supported','backward','loop','nonformal')):return 'UNSUPPORTED_IR'
    if any(q in s for q in ('SHA','digest','identity','fingerprint','exact','same explicit')):return 'IDENTITY_OR_SCOPE_REFUSED'
    return 'UNMODELED_OR_REFUSED'
def main():
    a=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    a.add_argument('--request',required=True,type=Path);a.add_argument('--request-sha256',required=True);a.add_argument('--output',required=True,type=Path);x=a.parse_args()
    out=x.output;attempts=[];target=None
    try:
        req0=capture(x.request,x.request_sha256);req=parse(req0[0])
        need(set(req)=={'schema','target','program','root_domain','max_control_paths','strategy','evidence','solvers'}and req['schema']=='bind-root-prediction-v1','exact explicit unified request')
        goal=req['target'];kind=goal['kind'];graph=kind=='stable_graph_node'
        need(kind in ('stable_graph_node','detached_checked_path')and type(goal['condition'])is bool and type(goal['definition_id'])is str and req['max_control_paths']in (4,8),'explicit target')
        need(set(goal)==({'kind','definition_id','node_id','node_sha256','condition'}if graph else {'kind','definition_id','source_path','condition'}),'exact target identity fields')
        need(req['strategy']in ('auto','unique_root_call','bounded_paths')and (graph or req['strategy']!='unique_root_call'),'explicit supported strategy')
        ev=req['evidence'];sol=req['solvers'];need(set(ev)==({'ir','independent_receipt','catalog','nodes'}if graph else {'ir','independent_receipt'})and set(sol)=={'unique_root_call','bounded_paths'},'exact required evidence and solver paths')
        entries={**ev,**sol};caps={}
        for k,z in entries.items():
            need(type(z)is dict and set(z)=={'path','sha256'},'explicit input path and digest')
            if k in sol:need(z['sha256']==(ROOT_SHA if k=='unique_root_call'else PATH_SHA),'exact reviewed solver source SHA')
            caps[k]=capture(z['path'],z['sha256'])
        ir=parse(caps['ir'][0]);rc=parse(caps['independent_receipt'][0]);ih=sha(canon(ir))
        need(ih==ev['ir']['sha256']==rc['checked_ir_sha256']==rc['checked_ir_raw_sha256']==rc['input_raw_sha256']and rc['ok']is True and rc['source_kind']=='checked_ir_only'and rc['independent_transport_verified']is True and rc['effect_mask']==0 and not rc['may_pause']and not rc['requires_atomic'],'exact actual independent checked receipt')
        root=ir['functions'][ir['entry']];need(ir['schema']==5 and root['id']==goal['definition_id']==rc['entry']and ir['imports']==ir['constraints']==ir['atomic_regions']==[]and all(f['effect_mask']==0 and not f['requires_atomic']and not f['may_pause']for f in ir['functions']),'pure exact checked schema5 root')
        if graph:
            cat=parse(caps['catalog'][0]);nodes=parse(caps['nodes'][0])
            p=req['program'];need(type(p)is dict and cat['ok']is True and nodes['ok']is True and cat['status']=='STATIC_CATALOG_ONLY'and cat['program']==cat['catalog']['program']==nodes['program']==p and cat['catalog']['checked_ir_sha256']==ih and rc['revision']==p['revision'],'same explicit graph Pin and checked evidence')
            ns=[z for z in nodes['nodes']if z['node_id']==goal['node_id']and z['definition_id']==root['id']and z['kind']=='stmt'and z['node_sha']==goal['node_sha256']]
            need(len(ns)==1,'selected stable node fingerprint differs or absent');path=source_path(root['id'],ns[0]['path'])
        else:
            need(req['program'] is None,'detached input has no ProgramPin');path=goal['source_path']
        branch=[z for z in root['code']if z['op']=='jump_false'and z['path']==path];need(len(branch)==1,'exact selected checked root branch')
        target={'kind':kind,'definition_id':root['id'],'node_id':goal.get('node_id'),'node_sha256':goal.get('node_sha256'),'source_path':path,'checked_pc':branch[0]['pc'],'condition':goal['condition'],'checked_ir_sha256':ih}
        need(out.is_absolute()and out.resolve()==out and out.parent.is_dir()and not os.path.lexists(out)and not any(out.is_relative_to(Path(z['path']).parent)for z in entries.values()),'fresh external evidence directory')
        out.mkdir(mode=0o700);out_id=out.stat().st_dev,out.stat().st_ino
        def watch():
            need((out.stat().st_dev,out.stat().st_ino)==out_id and out.resolve()==out and capture(x.request,x.request_sha256)==req0 and all(capture(z['path'],z['sha256'])==caps[k]for k,z in entries.items()),'captured identity changed')
        def run(strategy):
            watch();p=out/(strategy+'.goal.json')
            if strategy=='unique_root_call':
                r={'schema':'bind-root-inverse-domain-v1','definition':root['id'],'branch_node_id':goal['node_id'],'branch_condition':goal['condition'],'root_domain':req['root_domain']}
                names=('ir','catalog','nodes')
            else:
                r={'schema':'bind-root-path-inverse-goal-v1','definition':root['id'],'branch_source_path':path,'condition':goal['condition'],'root_domain':req['root_domain'],'max_control_paths':req['max_control_paths']}
                names=('ir','independent_receipt')
            p.write_bytes(canon(r));gsha=sha(p.read_bytes())
            argv=[sys.executable,'-B',sol[strategy]['path']]
            for n in names:
                opt='receipt'if n=='independent_receipt'else n
                argv+=['--'+opt,ev[n]['path'],'--'+opt+'-sha256',ev[n]['sha256']]
            argv+=['--goal',str(p),'--goal-sha256',gsha]
            z=subprocess.run(argv,capture_output=True,timeout=30,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
            so=out/(strategy+'.stdout');se=out/(strategy+'.stderr');so.write_bytes(z.stdout);se.write_bytes(z.stderr)
            watch();need(sha(p.read_bytes())==gsha and len(z.stdout)<=4*1024*1024,'exact bounded solver result')
            attempt={'strategy':strategy,'solver_source_sha256':sol[strategy]['sha256'],'derived_goal_sha256':gsha,'stdout':so.name,'stdout_sha256':sha(z.stdout),'stderr':se.name,'stderr_sha256':sha(z.stderr),'returncode':z.returncode};attempts.append(attempt)
            need(not z.stderr and z.returncode in (0,2),'actual solver process refused')
            d=parse(z.stdout);need(type(d['ok'])is bool and (z.returncode==0)==d['ok']and d['approval_granted']is False and d['committed']is False and d['enumerated_candidate_root_inputs']==0,'actual bounded solver receipt')
            if strategy=='unique_root_call':
                if d['ok']:
                    bs=d['stable_branch'];need(d['program']==req['program']and d['checked_ir_sha256']==ih and bs['node_id']==target['node_id']and bs['node_sha']==target['node_sha256']and bs['pc']==target['checked_pc']and bs['condition']is target['condition'],'same selected stable graph target result')
                    return d,[{'root_args':d['candidate_root_args'],'status':'PREDICTED_NOT_EXECUTED'}],[]
                return d,[],[reason_class(d.get('reason',''))]
            if 'target'in d:
                t=d['target'];need(d['checked_ir_sha256']==ih and t['definition']==root['id']and t['path']==path and t['pc']==target['checked_pc']and t['condition']is target['condition'],'same exact checked target result')
            paths=d.get('paths',[])
            pred=[{'root_args':q['candidate_root_args'],'branch_decisions':q['branch_decisions'],'status':'PREDICTED_NOT_EXECUTED'}for q in paths if q['status']=='PREDICTED_WITNESS_NOT_EXECUTED']
            why=[reason_class(q.get('reason',''))for q in paths if q['status']=='UNKNOWN']
            if not pred and not why:
                why=['NO_WITNESS_IN_SUPPLIED_DOMAIN']if paths else [reason_class(d.get('reason',''))]
            return d,pred,why
        strategy=req['strategy']
        if strategy=='auto':strategy='unique_root_call'if graph else'bounded_paths'
        d,pred,why=run(strategy)
        if req['strategy']=='auto'and strategy=='unique_root_call'and not pred and why==['MULTIPLE_STRUCTURAL_PATHS']:
            d,pred,why=run('bounded_paths')
        watch();summary={'schema':'bind-root-prediction-report-v1','ok':bool(pred),'status':'PREDICTED_WITNESSES_NOT_EXECUTED'if pred and not why else 'PARTIAL_PREDICTION_NOT_EXECUTED'if pred else'UNKNOWN','target':target,'program':req['program'],'request_sha256':x.request_sha256,'checked_ir_sha256':ih,'witnesses':pred,'unknown_reasons':sorted(set(why)),'attempts':attempts,'enumerated_root_candidates':0,'current_head_reconfirmed_by_wrapper':False,'runtime_verified_by_wrapper':False,'all_inputs_proved':False,'approval_granted':False,'database_write':False,'committed':False}
        (out/'report.json').write_bytes(canon(summary)+b'\n');print(canon(summary).decode());return 0 if pred else 2
    except Exception as e:
        out0={'schema':'bind-root-prediction-report-v1','ok':False,'status':'UNKNOWN','reason':str(e),'unknown_reasons':[reason_class(str(e))],'target':target,'attempts':attempts,'runtime_verified_by_wrapper':False,'all_inputs_proved':False,'approval_granted':False,'database_write':False,'committed':False}
        print(canon(out0).decode());return 2
if __name__=='__main__':raise SystemExit(main())
