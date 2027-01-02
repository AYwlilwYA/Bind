"""Explicit finite synthetic Gate acceptance, never a production/spec approval.
Requires fixture selection and an independent deliberate test-rule acceptance flag.
"""
import pathlib,sys,json,subprocess,hashlib,os,tempfile
P=pathlib.Path;D=P(__file__).resolve().parent
from hosted_leaf import safe_output
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
ENV={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
def need(c,m):
    if not c:raise ValueError(m)
def call(cli,cwd,args,ok=True,receipt=None):
    p=subprocess.run([str(cli),*map(str,args)],cwd=cwd,capture_output=True,env=ENV,timeout=45)
    if receipt is not None:
        for suffix,data in [('stdout',p.stdout),('stderr',p.stderr),('rc',(str(p.returncode)+'\n').encode())]:
            with (receipt.parent/(receipt.name+'.'+suffix)).open('xb')as f:f.write(data)
    x=json.loads(p.stdout);need((p.returncode==0)==ok and x.get('ok')is ok and not p.stderr,str(x));return x
def write(p,x):
    with p.open('x')as f:json.dump(x,f,sort_keys=True)
def args(bs,init=None):
    return {'bytes':[{'type':{'kind':'int','bits':8,'signed':False},'bits_hex':f'{v:02x}'}for v in bs],'initialized':[True]*len(bs)if init is None else init}
def expected(e):return {'type':{'kind':'int','bits':64,'signed':False},'bits_hex':f'{e:016x}'}
def run(kit,source,mode,out):
    source=source.resolve();kit=kit.resolve();out=safe_output(source,kit,out)
    cli=kit/'bind-public-cli-release-v186-next/bind'
    need(H(cli)=='8c11a275dcf11eaaeb93aabf6e61d23d53a8b77d8c2f37dc2ba6d1220d4ad01f','exact formal CLI required')
    data={'tally':('6d032b8c3de945705dfe80172c501eacd4306d06fff3b993727b38bf57e56bb0','6ff86b3c7f832cbdaf94efac015edc9b09cbcf4c35487f17f9f97f7c386396b6','4bbda6dd989bd4b03617e7e3bee94144992f726c5cbb957c4bf7aba524cd45fb'),
          'early':('1665928c914542c57255d5174551823ba20b4238c5a6538e5fe765e162f7d2ac','c7338dd1f9d9d0380b5f3cdf508bacdc95cc6f6fc6c2bb74b050a73a6d6c581f','94351153eaa18a629fbc9025c307d63008e5b76252a722ef351320115a54545b')}
    need(mode in data,'only the two exact synthetic fixtures admitted')
    sh,ph,ir=data[mode];policy=D/('policy-'+mode+'.test.json')
    need(H(source)==sh and H(policy)==ph,'exact generated fixture and independent rule bytes required')
    out.mkdir(mode=0o700)
    def plan(p,cwd,receipt=None):
        x=call(cli,cwd,['project','plan','--source',source,'--policy',p],receipt=receipt)
        need(x['approval_granted']is False and x['workspace_created']is False and x['source_sha256']==sh and x['checked_ir_sha256']==ir and x['original_case_count']==8,'actual pure plan scope differs')
        return x
    x=plan(policy,out);write(out/'test-plan.json',x)
    y=call(cli,out,['project','start','--source',source,'--policy',policy,'--approved-spec-sha256',x['policy_sha256']])
    need(y['program_scope']=='initial_accepted_receipt'and y['head_program']['source_sha256']==sh and y['head_program']['revision']==1,'new genuine accepted program required')
    need(y['gate']['status']=='tested'and len(y['gate']['cases'])==8 and all(c['actual_sha256']==c['expected_sha256']for c in y['gate']['cases']),'actual independently passed eight cases')
    write(out/'test-start.json',y)
    before={n:H(out/n)for n in ('program.sqlite','pin.json','workspace.json')}
    cases=json.loads(policy.read_text())['cases']
    if mode=='tally':
        vals=[([10,11,31,32,200,201,219,220],None,462),([201]*64,None,12864),([255]*64,None,0),([31,31,31,32],None,93),(list(range(64)),None,441)]
    else:vals=[([100,255,200],[True,True,False],100),([99,100,101,255,254],None,202),([0,254,255,1],None,255),([254]*64,None,16256),([1]*63+[255],None,63)]
    for i,(bs,init,e)in enumerate(vals):cases.append({'id':'novel-'+str(i),'args':args(bs,init),'expected':expected(e)})
    for c in cases:
        z=call(cli,out,['project','run','--pin',out/'pin.json','--args',json.dumps(c['args'],separators=(',',':'))])
        val=z.get('value')or z.get('core',{}).get('value')or z.get('result',{}).get('value')
        need(val==c['expected'],'actual persisted project result differs '+c['id'])
    need(before=={n:H(out/n)for n in before},'read-only project runs modified persisted authority')
    negative=None
    if mode=='tally':
        # Preserve actual failed-store evidence; never erase or retry it in place.
        dead=out/'negative-control';dead.mkdir(mode=0o700)
        p=json.loads(policy.read_text());p['cases'][1]['expected']['bits_hex']='0000000000000018'
        p['provenance']+=' Intentionally wrong expected value; refusal-only negative test.'
        wrong=out/'negative-policy.json';write(wrong,p)
        np=plan(wrong,dead,dead/'plan')
        z=call(cli,dead,['project','start','--source',source,'--policy',wrong,'--approved-spec-sha256',np['policy_sha256']],False,dead/'start')
        need(z['code']=='E_VALIDATOR'and z['head_program']is None and not (dead/'pin.json').exists(),'wrong independent rule must not accept')
        inventory=[{'name':f.name,'bytes':f.stat().st_size,'sha256':H(f)}for f in sorted(dead.iterdir())if f.is_file()]
        write(dead/'retained-directory.json',inventory)
        negative={'code':z['code'],'reason':z['error'],'no_pin':True,'no_head':True,'partial_db_retained':(dead/'program.sqlite').exists()}
    summary={'scope':'test-only independent finite rules accepted explicitly; not production approval','mode':mode,'actual_gate_cases':8,'actual_persisted_project_runs':len(cases),'persisted_artifacts_unchanged_after_read':True,'original_source_sha256':sh,'negative':negative}
    write(out/'test-summary.json',summary);print(json.dumps(summary,sort_keys=True))
if __name__=='__main__':
    need(len(sys.argv)==6 and sys.argv[5]=='--accept-synthetic-test-rules','usage: KIT STANDARD tally|early NEW_PROJECT_DIR --accept-synthetic-test-rules')
    run(P(sys.argv[1]),P(sys.argv[2]),sys.argv[3],P(sys.argv[4]))
