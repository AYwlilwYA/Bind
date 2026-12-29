#!/usr/bin/env python3
"""Actual strong causal synthetic target repair, explicit call-flow-v2, original old Gate/CAS."""
import hashlib,json,os,sqlite3,subprocess,sys,tempfile
from pathlib import Path
r=Path(sys.argv[1]).resolve();cli=r/'bind-public-cli-release-v31-next/bind'
if not cli.is_file():cli=r/'bind-public-cli-release-v24-next/bind'
f=Path(__file__).resolve().parent.parent/'v30-tests/goal-repair'
canon=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def go(*a,fail=None):
    p=subprocess.run([str(cli),*map(str,a)],capture_output=True,text=True,timeout=240)
    x=json.loads(p.stdout)
    if fail:assert p.returncode and not x['ok'] and x['code']==fail,x
    else:assert not p.returncode and x['ok'],x
    return x
def rows(db):
    with sqlite3.connect(db)as c:return {t:c.execute('SELECT * FROM '+t+' ORDER BY 1').fetchall()for t in ('head','history','approved')}
with tempfile.TemporaryDirectory(prefix='bind-v31-causal-repair-test-')as t:
    d=Path(t);ws=d/'ws.json';db=d/'program.sqlite';p1=d/'pin.json';p2=d/'pin2.json'
    core=r/'bind-native-v19-gc-resource-runtime-kit/shared/bind-core';cs=hashlib.sha256(core.read_bytes()).hexdigest()
    assert cs=='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73'
    policy=f/'policy.json';ps=hashlib.sha256(canon(json.loads(policy.read_text())).encode()).hexdigest()
    initial=go('init','--source',f/'source.json','--policy',policy,'--approved-spec-sha256',ps,'--workspace',ws,'--database',db,'--core',core,'--core-sha256',cs,'--edit-profile','node-edit-v1')
    p1.write_text(canon(initial['program']));before=rows(db)
    # This is a synthetic fixture owner, NOT the user's business approval.
    # New random key in a fresh temporary directory, omitted from all results.
    key=os.urandom(32);kp=d/'synthetic-key';kp.write_bytes(key);kp.chmod(0o600)
    def goal(name,draft):
        g=d/(name+'.sqlite');doc=json.loads(draft.read_text())
        go('goal','init','--store',g,'--target-id',doc['id'],'--host-key-fingerprint',hashlib.sha256(key).hexdigest())
        v=go('goal','draft','--store',g,'--document',draft,'--leaf-profile')['value']
        dp=d/(name+'-draft-pin.json');dp.write_text(canon(v))
        a=go('goal','approve','--store',g,'--draft-pin',dp,'--host-key-file',kp,'--actor','synthetic-fixture-owner','--scope','finite-test-only','--note','independent-fixture-not-user-intent','--leaf-profile')['value']
        return g,a['approved_sha256']
    strong=goal('strong',f/'goal-draft.json')
    baseline={g:hashlib.sha256(g.read_bytes()).hexdigest()for g,_ in (strong,)}
    def cmd(g,req,name,pin=p1,profile=True):
        return ['--workspace',ws,'--pin',pin,'--goal-store',g[0],'--goal-revision','1','--approved-target-sha256',g[1],'--request',canon(req),'--evidence-dir',d/name,*(['--flow-profile','call-flow-v2']if profile else [])]
    req=json.loads((f/'request.json').read_text());amb=json.loads((f/'request-ambiguous.json').read_text())
    legacy=go('node-goal-repair','diagnose',*cmd(strong,req,'legacy',profile=False),fail='E_PENDING')['diagnosis']
    assert legacy['status']=='UNKNOWN' and legacy['proposal'] is None
    for request,name in ((amb,'ambiguous-unknown'),({**req,'trace_limit':8},'trace-unknown')):
        unknown=go('node-goal-repair','diagnose',*cmd(strong,request,name),fail='E_PENDING')['diagnosis']
        assert unknown['status']=='UNKNOWN' and unknown['proposal'] is None and rows(db)==before
    a=go('node-goal-repair','diagnose',*cmd(strong,req,'unique'))['diagnosis']
    assert a['status']=='unique_tested_candidate';prop=a['proposal']
    assert prop['edit']['old']=='gt' and prop['edit']['new']=='ge' and prop['edit']['node_id']==req['sites'][0]['node_id']
    assert rows(db)==before
    c=go('node-goal-repair','commit',*cmd(strong,req,'commit'),'--repair-token',prop['repair_token'],'--preview-token',prop['preview_token'],'--candidate-sha256',prop['candidate_source_sha256'])['diagnosis']
    assert c['status']=='committed';p2.write_text(canon(c['new_program']))
    v=go('run','--workspace',ws,'--pin',p2,'--args','{"qty":3,"price":37,"voucher":0}')
    assert v['core']['value']==106
    old=go('run','--workspace',ws,'--pin',p1,'--historical','--args','{"qty":3,"price":37,"voucher":0}')
    assert old['core']['value']==116 and rows(db)['approved']==before['approved']
    assert all(hashlib.sha256(g.read_bytes()).hexdigest()==h for g,h in baseline.items())
    print(json.dumps({'ok':True,'legacy_strong_goal':'UNKNOWN','explicit_call_flow_v2_strong_goal':'unique_matched_and_committed','ambiguous':'UNKNOWN','truncated':'UNKNOWN','unique_winner':prop['edit']['node_id'],'old_result':116,'new_result':106,'original_approval_and_goal_bytes_unchanged':True,'scope':'synthetic independently specified finite test only, no actual user approval'},sort_keys=True))
