#!/usr/bin/env python3
"""Read-only test-only verification of one current graph prediction."""
import argparse,base64,gzip,hashlib,json,os,stat,subprocess,sys
from pathlib import Path
BIND_SHA='0b8232e0cdb3ba50e059ce60429721252e59de98fb06538ccb25c820c4faf2cd'
FLOW_SHA='4314ef4c10a90c087ee4b161fa04e91c01dc4b2c73f2a433061266a994031c04'
ROOT_SHA='300ad5075f7b85ba05320a3e9574b4f96b01f621a330fc5c910e9b7043ca437d'
PATH_SHA='96e0dcef94a749a0465279cb582899b3cbc7f5009ecca9a094d5c2c63e6f45d2'
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def need(x,m):
    if not x:raise ValueError(m)
def cap(p,digest=None,limit=8*1024*1024):
    p=Path(p);need(p.is_absolute()and p.resolve()==p,'exact canonical input')
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        a=os.fstat(fd);sig=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
        need(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and a.st_size<=limit,'bounded regular single-link input')
        with os.fdopen(os.dup(fd),'rb')as f:b=f.read(limit+1)
        need(len(b)==a.st_size and sig(a)==sig(os.fstat(fd))==sig(p.lstat())and p.resolve()==p and (digest is None or sha(b)==digest),'captured exact input changed')
        return b,sig(a)
    finally:os.close(fd)
def j(b):
    def pairs(xs):
        d={}
        for k,v in xs:need(k not in d,'duplicate field');d[k]=v
        return d
    return json.loads(b,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('invalid JSON constant')))
def main():
    a=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('bind','locator','local-pin','prediction','prediction-report','catalog','checked-source','checked-ir','intent','output'):
        a.add_argument('--'+n,type=Path,required=True)
    for n in ('prediction-sha256','intent-sha256','case'):a.add_argument('--'+n,required=True)
    a.add_argument('--expected-i64',required=True,type=int);a.add_argument('--witness',type=int,default=0)
    a.add_argument('--test-only',action='store_true',required=True,help='explicit new pure test input, not approved Gate or commit')
    x=a.parse_args();out=x.output;raw=None;w=None;actual_test_count=0
    try:
        need(-(1<<63)<=x.expected_i64<(1<<63),'explicit independent i64 result')
        b=x.bind;loc=x.locator;pf=x.local_pin;db=loc.parent/'program.sqlite';policy=loc.parent/'policy.json';wal=loc.parent/'program.sqlite-wal';caps={}
        def add(p,digest=None,limit=8*1024*1024):
            z=cap(p,digest,limit);caps[p]=(z,limit);return z[0]
        def obj(p):return j(caps[p][0][0])
        add(b,BIND_SHA);lc=j(add(loc));pin=j(add(pf));pol=j(add(policy,lc['policy_raw_sha256']));add(db,limit=64*1024*1024)
        need(lc['schema']=='bind-local-source-development-locator-v1'and lc['store_id']==pin['store_id'],'exact original normal current locator')
        if os.path.lexists(wal):add(wal,limit=0)
        p=j(add(x.prediction,x.prediction_sha256));report=j(add(x.prediction_report,p['prediction_stdout_sha256']))
        need(p['ok']is True and p['status']=='PREDICTED_WITNESSES_NOT_EXECUTED'and p['actual_current_node_reconfirmed']is True and p['runtime_verified']is False and p['approval_granted']is False and p['committed']is False and p['program']==pin and report['program']==pin and report['target']==p['target'] and report['witnesses']==p['witnesses']and report['runtime_verified_by_wrapper']is False,'exact original current unexecuted prediction')
        need(0<=x.witness<len(p['witnesses']),'explicit witness index')
        w=p['witnesses'][x.witness];args=w['root_args'];target=p['target'];need(w['status']=='PREDICTED_NOT_EXECUTED'and target['kind']=='stable_graph_node','one actual stable root selected, not detached')
        need(all(c['args']!=args for c in pol['cases']),'test-only must be a new non-Gate input')
        # Independently supplied goal and expectation, not taken from the
        # candidate output. Prior rule case confirms the explicit class value;
        # it does NOT approve these new actual args.
        intent=j(add(x.intent,x.intent_sha256));goal=intent['cases'][x.case]
        old=[c for c in pol['cases']if c['id']==x.case];need(len(old)==1 and old[0]['expected']==x.expected_i64 and old[0]['entry']==target['definition_id'],'explicit independent numeric case-class reference')
        need(set(goal)=={'counts','relations'}and set(goal['counts'])==set(intent['roles']),'complete independent role/count reference')
        cat=j(add(x.catalog));source=add(x.checked_source);irraw=add(x.checked_ir);ir=j(irraw);si=sha(source);ih=sha(irraw)
        need(ih==sha(canon(ir))==target['checked_ir_sha256']==report['checked_ir_sha256']and cat['ok']and cat['status']=='STATIC_CATALOG_ONLY'and cat['program']==cat['catalog']['program']==pin and cat['catalog']['checked_ir_sha256']==ih and cat['database_write']is False and cat['host_granted']is False and cat['native_admitted']is False,'actual same current pure checked evidence')
        root=ir['functions'][ir['entry']];entry=root['id'];need(entry==target['definition_id']and ir['schema']==5 and ir['imports']==ir['constraints']==ir['atomic_regions']==[]and all(f['effect_mask']==0 and not f['may_pause']and not f['requires_atomic']for f in ir['functions']),'pure actual schema5 root')
        # Verify exact original solver receipt and the predicted branch prefix.
        matches=[]
        for attempt in report['attempts']:
            if attempt['returncode']!=0:continue
            strat=attempt['strategy'];need(attempt['solver_source_sha256']==(ROOT_SHA if strat=='unique_root_call'else PATH_SHA)and strat in ('unique_root_call','bounded_paths'),'known exact actual solver')
            n=attempt['stdout'];need(type(n)is str and Path(n).name==n,'exact original solver receipt filename')
            rs=j(add(x.prediction_report.parent/n,attempt['stdout_sha256']))
            need(rs['ok']and rs['checked_ir_sha256']==ih and rs['approval_granted']is False and rs['committed']is False,'actual unexecuted solver result')
            if strat=='unique_root_call'and rs['candidate_root_args']==args:
                need(rs['program']==pin and rs['stable_branch']['node_id']==target['node_id']and rs['stable_branch']['node_sha']==target['node_sha256'],'same stable solver target')
                predicted=[]
                for v in rs['conditions']:
                    q=root['code'][v['pc']];need(q['op']=='jump_false'and q['path']==v['path'],'actual checked predicted branch origin')
                    predicted.append({'pc':v['pc'],'path':v['path'],'condition':v['desired'],'successor_pc':v['pc']+1 if v['desired']else q['a']})
                matches.append(predicted)
            if strat=='bounded_paths':
                for q in rs['paths']:
                    if q.get('candidate_root_args')==args and q['status']=='PREDICTED_WITNESS_NOT_EXECUTED':matches.append(q['branch_decisions'])
        need(len(matches)==1 and matches[0][-1]['pc']==target['checked_pc']and matches[0][-1]['path']==target['source_path']and matches[0][-1]['condition']is target['condition'],'one exact prior predicted checked branch prefix');pred=matches[0]
        att=Path(lc['local_build_attestation']);ad=j(add(att,lc['local_build_attestation_sha256']));core=att.parent/'bind-core';add(core,lc['core_sha256'],64*1024*1024)
        need(ad['core_sha256']==lc['core_sha256']and ad['authority_granted']is False,'exact originally attested pure core')
        d=b.parent;r=d.parent;fp=d/'source_local_flow.py';add(fp,FLOW_SHA)
        sys.path[:0]=[str(r/'bind-flat-authority-next/src'),str(r/'bind-object-model-v30-next'),str(r/'bind-object-model-unify'),str(d)]
        import source_local_flow as flow
        need(Path(flow.__file__)==fp,'exact original flow adapter')
        for n,v in flow.PINS.items():add(d/n,v)
        ref,life,*_=flow.load(d,{q:v[0]for q,v in caps.items()},sha)
        need(out.is_absolute()and out.resolve()==out and out.parent.is_dir()and not os.path.lexists(out) and not any(out.is_relative_to(q.parent)for q in (b,loc,pf,x.prediction,x.prediction_report,x.catalog,x.checked_ir,x.checked_source)),'fresh external evidence directory')
        out.mkdir(mode=0o700);outid=out.stat().st_dev,out.stat().st_ino;raw=gzip.open(out/'commands.jsonl.gz','xb',compresslevel=9)
        def watch():
            need(out.resolve()==out and (out.stat().st_dev,out.stat().st_ino)==outid and all(cap(z,limit=lim)==v for z,(v,lim)in caps.items())and (wal in caps or not os.path.lexists(wal)),'original evidence or current authority changed')
            ref.sidecar_state(db,{(v[0][1][0],v[0][1][1])for z,v in caps.items()if z.name not in ('program.sqlite-wal','program.sqlite-shm')})
        def record(n,b,err=b'',rc=0,argv=None):
            raw.write(canon({'name':n,'raw_b64':base64.b64encode(b).decode(),'sha256':sha(b),'stderr_b64':base64.b64encode(err).decode(),'rc':rc,'argv':list(map(str,argv))if argv else None})+b'\n');raw.flush()
        def run(n,cmd):
            watch();v=subprocess.run(list(map(str,cmd)),capture_output=True,timeout=120,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'});record(n,v.stdout,v.stderr,v.returncode,cmd);watch()
            need(v.returncode==0 and not v.stderr,'actual original '+n+' refused');z=j(v.stdout);need(z['ok']is True,'actual original '+n+' unavailable');return z
        base=[sys.executable,'-B',b,'project','source-local'];flags=['--locator',loc,'--local-pin',pf]
        q=out/'query.request.json'
        def query(n,req):
            q.write_bytes(canon(req));record(n+'-request',q.read_bytes());z=run(n,[*base,'query',*flags,'--request-file',q]);need(z['program']==pin,'actual selected current Pin differs');return z
        first=query('current-node',{'relation':'node','node_id':target['node_id'],'max_bytes':8192})
        nd=first['node'];need(nd['definition_id']==entry and nd['node_id']==target['node_id']and nd['node_sha']==target['node_sha256']and nd['kind']=='stmt','actual selected stable node changed')
        nodes=query('current-node-list',{'relation':'node-list','definition_id':entry,'max_bytes':65536});need(nodes['next_cursor']is None,'bounded whole local node list required')
        live={z['node_id']:z for z in nodes['nodes']};fs=ir['functions'];anchors=cat['catalog']['anchors']
        # Verify all independently designated app call roles against actual
        # checked target and catalogue; root anchor fingerprints are additionally
        # freshly checked against the live node list.
        roles={}
        for k,e in intent['roles'].items():
            z=[q for q in anchors if all(q.get(n)==v for n,v in e.items())];need(len(z)==1,'ambiguous independent role anchor');z=z[0]
            owner=next(q for q in fs if q['id']==z['caller']);op=owner['code'][z['checked_pc']]
            need(op['op']=='call'and op['path']==z['source_path']and fs[op['a']]['id']==z['callee'],'actual checked role call origin')
            if z['caller']==entry:
                l=live.get(z['node_id']);need(l and l['node_sha']==z['node_sha256'],'current root stable role fingerprint changed')
            roles[k]=z
        checked=run('current-check',[*base,'check',*flags]);need(checked['program']==pin and checked['core']['source_sha256']==si and checked['core']['checked_ir_sha256']==ih and checked['core']['effect_mask']==0,'live current checked source/IR identity differs')
        ci=run('independent-check-ir',[core,'check-ir',x.checked_ir,'--expect-ir-sha',ih,'--revision',pin['revision']]);need(ci['checked_ir_sha256']==ci['checked_ir_raw_sha256']==ci['input_raw_sha256']==ih and ci['source_kind']=='checked_ir_only'and ci['independent_transport_verified']is True and ci['effect_mask']==0 and not ci['may_pause']and not ci['requires_atomic'],'actual separate independent checked IR')
        ap=out/'args.json';ap.write_bytes(canon(args));record('test-only-args',ap.read_bytes());add(ap)
        records=[]
        for n,mode,f,key,dig in [('source','run',x.checked_source,'--expect-source-sha',si),('ir','run-ir',x.checked_ir,'--expect-ir-sha',ih)]:
            z=run(n,[core,mode,f,key,dig,'--args-file',ap,'--revision',pin['revision'],'--budget',4000000,'--trace-limit',16384])
            actual_test_count+=1
            need(z['status']=='returned' and z['entry']==entry and z['revision']==pin['revision'] and z['input_raw_sha256']==dig and z['checked_ir_sha256']==ih and z['source_kind']==('bundle_source'if n=='source'else'checked_ir_only')and z['effect_mask']==0 and not z['may_pause']and not z['requires_atomic']and z['independent_transport_verified']is True and z['host_admission']['default_deny']is True and z['host_admission']['profiles']==[],'actual bounded test-only execution identity');records.append(z)
        u,v=records;need(ref.prior.outcome(u)==ref.prior.outcome(v)and {k:q for k,q in u['trace'].items()if k!='program'}=={k:q for k,q in v['trace'].items()if k!='program'},'Source/IR actual outcomes or event stream differ')
        t={'rev':pin['revision'],'ir':ir,'root':entry,'h':ih};l=life(t,u,16384);need(l is not None and l==life(t,v,16384),'incomplete actual original lifecycle');acts,rets=l
        branches=[{'pc':q['pc'],'path':q['path'],'condition':q['condition'],'successor_pc':q['successor_pc']}for q in u['trace']['events']if q['kind']=='branch'and q['definition']==entry]
        prefix=branches[:len(pred)];actual_branch_matches=prefix==pred
        reached={}
        for k,z in roles.items():
            reached[k]=[e for e in acts.values()if e['definition']==z['callee']and e.get('callsite',{}).get('definition')==z['caller']and e['callsite']['pc']==z['checked_pc']and e['callsite']['path']==z['source_path']]
        counts={k:len(v)for k,v in reached.items()};bad_counts=[k for k,n in goal['counts'].items()if counts[k]!=n];bad_order=[]
        for a,b0 in goal['relations']:
            aa,bb=reached[a],reached[b0]
            if len(aa)!=1 or len(bb)!=1 or aa[0]['parent_context']!=bb[0]['parent_context']or rets[aa[0]['context']]['seq']>=bb[0]['seq']:bad_order.append([a,b0])
        final=query('reconfirm-current-node',{'relation':'node','node_id':target['node_id'],'max_bytes':8192});need(final==first,'current stable node changed during actual execution')
        watch();same=u['value']==x.expected_i64 and type(u['value'])is int
        result={'schema':'bind-actual-root-witness-v1','ok':True,'prediction_status':'PREDICTED_NOT_EXECUTED','status':'MATCH'if same and actual_branch_matches and not bad_counts and not bad_order else'CONFLICT','program':pin,'target':target,'actual_root_args':args,'actual_value':u['value'],'independent_expected':x.expected_i64,'independent_intent_sha256':x.intent_sha256,'independent_case_class':x.case,'actual_branch_events':branches,'predicted_branch_prefix_matches':actual_branch_matches,'actual_role_counts':counts,'count_conflicts':bad_counts,'order_conflicts':bad_order,'independent_order_count':len(goal['relations']),'actual_source_ir_complete_lifecycle':True,'actual_test_only_executions':actual_test_count,'original_gate_case':False,'original_policy_changed':False,'all_inputs_proved':False,'approval_granted':False,'database_write':False,'committed':False}
        record('summary',canon(result));print(canon(result).decode());return 0 if result['status']=='MATCH'else 2
    except Exception as e:
        print(canon({'schema':'bind-actual-root-witness-v1','ok':False,'prediction_status':'PREDICTED_NOT_EXECUTED','status':'UNKNOWN','reason':str(e),'actual_test_only_executions':actual_test_count,'approval_granted':False,'database_write':False,'committed':False}).decode());return 2
    finally:
        if raw:raw.close()
if __name__=='__main__':raise SystemExit(main())
