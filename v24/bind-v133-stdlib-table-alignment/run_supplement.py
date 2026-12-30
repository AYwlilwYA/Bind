import hashlib,json,pathlib,sys,os,subprocess
P=pathlib.Path(__file__).resolve().parent;K=pathlib.Path(sys.argv[1]).resolve(); B=K/'bind-public-cli-release-v130-next/bind';core=K/'bind-v37-flow-fix/bind-core-flow-fix';H=lambda b:hashlib.sha256(b).hexdigest();load=lambda p:json.loads(p.read_bytes());env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'};d=P/'proof/supplement';d.mkdir()
cases=P/'examples/stock-supplement-cases.json';assert H(cases.read_bytes())=='cc500852b2ed5aa75f9245a95306ff484ed1051cba01816e6d1730f096faa68a'
ir=P/'proof/app/checked-ir.json'; ic=load(P/'proof/app/check-ir.json')
rows=[]
for x in load(cases):
 a=d/(x['id']+'.args.json');a.write_text(json.dumps(x['args'],sort_keys=True,separators=(',',':')))
 cmds=[[B,'run','--package',P/'examples/Example.StockSnapshotReconciliation@1.json','--package-entry','reconcile','--library-dir',P/'proof/libs','--library-lock',P/'examples/Stock.lock.json','--core',core,'--core-sha256',H(core.read_bytes()),'--args-file',a],[core,'run-ir',ir,'--expect-ir-sha',ic['checked_ir_sha256'],'--args-file',a]]
 vals=[]
 for typ,cmd in zip(('source','ir'),cmds):
  q=subprocess.run([str(v)for v in cmd],capture_output=True,env=env,timeout=90);f=d/(x['id']+'.'+typ+'.json');f.write_bytes(q.stdout);z=load(f);assert q.returncode==0 and z['ok'],z;vals.append(z.get('core',z))
 assert vals[0]['value']==vals[1]['value']==x['expected'] and vals[0]['steps']==vals[1]['steps'],(x['id'],vals[0]['value'],x['expected']);rows.append(dict(id=x['id'],steps=vals[0]['steps'],match=True));print(x['id'],'PASS',flush=True)
(d/'results.json').write_text(json.dumps(rows,indent=2)+'\n')
