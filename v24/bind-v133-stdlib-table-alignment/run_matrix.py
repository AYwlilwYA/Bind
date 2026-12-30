import hashlib,json,pathlib,sys,os,subprocess,time
P=pathlib.Path(__file__).resolve().parent;K=pathlib.Path(sys.argv[1]).resolve(); C=K/'bind-public-cli-release-v130-next';core=K/'bind-v37-flow-fix/bind-core-flow-fix';H=lambda b:hashlib.sha256(b).hexdigest();load=lambda p:json.loads(p.read_bytes()); env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
sys.path.insert(0,str(C));import library_lock as L
assert H(core.read_bytes())=='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
def call(args,out):
 t=time.monotonic();q=subprocess.run([str(a) for a in args],capture_output=True,env=env,timeout=150);out.write_bytes(q.stdout);out.with_suffix(out.suffix+'.stderr').write_bytes(q.stderr);return q.returncode,json.loads(q.stdout),round(time.monotonic()-t,4)
for kind,package,entry,lock,cs in [('lib',P/'library/Bind.Table.Alignment@1.json','align',P/'library/Alignment.lock.json',P/'examples/alignment-cases.json'),('app',P/'examples/Example.StockSnapshotReconciliation@1.json','reconcile',P/'examples/Stock.lock.json',P/'examples/stock-cases.json')]:
 d=P/'proof'/kind;d.mkdir(); bundle,evidence=L.assemble(load(package),entry,load(lock),P/'proof/libs');src=d/'bundle.json';src.write_bytes(L.canonical(bundle));assert H(src.read_bytes())==evidence['derived_bundle_sha256']
 ir=d/'checked-ir.json';rc,translation,secs=call([core,'translate',src,'--expect-source-sha',H(src.read_bytes())],d/'translate.json');assert rc==0,(kind,translation);print(kind,'translation keys',translation.keys(),flush=True)
 # translate driver outputs checked IR in 'ir' or direct checked IR document.
 if 'checked_ir' in translation:ir.write_bytes(L.canonical(translation['checked_ir']))
 elif 'ir' in translation:ir.write_bytes(L.canonical(translation['ir']))
 else:ir.write_bytes((d/'translate.json').read_bytes())
 rc,ic,_=call([core,'check-ir',ir],d/'check-ir.json');assert rc==0 and ic['ok'],ic
 rows=[]
 for n in load(cs):
  id=n['id'];a=d/(id+'.args.json');a.write_bytes(L.canonical(n['args']))
  q,b,t1=call([C/'bind','run','--package',package,'--package-entry',entry,'--library-dir',P/'proof/libs','--library-lock',lock,'--core',core,'--core-sha256',H(core.read_bytes()),'--args-file',a],d/(id+'.source.json'))
  x,ii,t2=call([core,'run-ir',ir,'--expect-ir-sha',ic['checked_ir_sha256'],'--args-file',a,'--budget','50000000'],d/(id+'.ir.json'))
  bv=b.get('core',b); success=q==x==0 and b.get('ok') and ii.get('ok') and bv.get('value')==ii.get('value')==n['expected'] and bv.get('steps')==ii.get('steps') and bv.get('checked_ir_sha256')==ii.get('checked_ir_sha256')
  rows.append(dict(id=id,success=bool(success),source_steps=bv.get('steps'),ir_steps=ii.get('steps'),source_seconds=t1,ir_seconds=t2,source_sha256=H((d/(id+'.source.json')).read_bytes()),ir_sha256=H((d/(id+'.ir.json')).read_bytes())))
  print(kind,id,'PASS' if success else 'FAIL',bv.get('steps'),t1,t2,flush=True)
  (d/'results.json').write_text(json.dumps(rows,indent=2)+'\n')
  if not success:
   print('source keys',bv.keys(),'ir keys',ii.keys(),'source error',b.get('code'),b.get('error'),'ir error',ii.get('code'),ii.get('error'),flush=True);sys.exit(1)
