import hashlib,json,os,sys,subprocess,pathlib
from pathlib import Path
T=Path(sys.argv[1]); L=Path(sys.argv[2]); P=T/'source/bind-public-cli-release-v169-next'; B=P/'bind'; E=T/'evidence'
C=T/'source/bind-v37-flow-fix/bind-core-flow-fix'; H='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
PIN=Path(sys.argv[3])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rows={}
def run(tag,args,ok=True):
    out=E/(tag+'.stdout');err=E/(tag+'.stderr')
    assert not out.exists()
    argv=[str(B)]+list(map(str,args))
    p=subprocess.run(argv,capture_output=True,timeout=180,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
    out.write_bytes(p.stdout);err.write_bytes(p.stderr)
    r=json.loads(p.stdout)
    rows[tag]={'argv':argv,'rc':p.returncode,'stdout_sha256':sha(out),'stderr_sha256':sha(err),'code':r.get('code')}
    (E/'progress.json').write_text(json.dumps(rows,indent=2))
    print(tag,p.returncode,r.get('code'),r.get('error',''),flush=True)
    assert not p.stderr and (p.returncode==0 and r.get('ok') is True if ok else p.returncode!=0 and r.get('ok') is False),(tag,r)
    return r
for v in (2,3):
    base=['--package',L/('Bind.Decimal.Fixed@'+str(v)+'.json'),'--package-entry','parse','--library-dir',L]
    basefile=E/('baseline'+('3' if v==3 else '')+'.stdout')
    legacy=json.loads(basefile.read_text());s=legacy['evidence']['checker'];oldbundle=s['core']['source_sha256']
    oldexplicit=json.loads((E/('baseline'+('3' if v==3 else '')+'-v37.stdout')).read_text())
    dest=E/f'v{v}-default.lock'; r=run(f'v{v}-default',['package-lock',*base,'--output',dest],False)
    assert r==legacy and not dest.exists()
    explicit=E/f'v{v}-explicit.lock';r=run(f'v{v}-explicit',['package-lock',*base,'--output',explicit,'--core',C,'--core-sha256',H]);assert r==oldexplicit
    standard=E/f'v{v}-standard.lock';r=run(f'v{v}-standard',['package-lock',*base,'--output',standard,'--standard','bind-0.1'])
    assert standard.read_bytes()==explicit.read_bytes() and r['checked_library_input']==oldexplicit['checked_library_input'] and r['checked_library_input']['derived_bundle_sha256']==oldbundle
    m=r['checked_standard'];assert m['core_sha256']==H and m['id']=='bind-0.1' and not r['business_approval'] and not r['runtime_execution']
    assert {k:x for k,x in r.items() if k!='checked_standard'}==oldexplicit
    check=run(f'v{v}-check',['check',*base,'--library-lock',standard,'--language-profile','pure-typed-exits-v37'])
    assert check['engine']['sha256']==H and check['core']['checked_ir_sha256']==m['checked_ir_sha256'] and check['core']['source_sha256']==oldbundle
    for name,arg,expected in [('ok',{'scale':2,'text':'19.95'},{'case':'Ok','value':{'scale':2,'units':1995}}),('precision',{'scale':2,'text':'0.001'},{'case':'Error','value':{'case':'Precision','value':{'offset':4,'scale':2}}})]:
        a=E/(f'{v}-{name}-input.json');a.write_text(json.dumps(arg))
        for route,lock in [('standard',standard),('explicit',explicit)]:
            x=run(f'v{v}-{name}-{route}',['run',*base,'--library-lock',lock,'--language-profile','pure-typed-exits-v37','--args-file',a])
            assert x['core']['value']==expected and x['core']['checked_ir_sha256']==m['checked_ir_sha256'] and x['engine']['sha256']==H
            if route=='standard': first=x
            else: assert x==first
    already=standard.read_bytes()
    r=run(f'v{v}-existing-output',['package-lock',*base,'--output',standard,'--standard','bind-0.1'],False)
    assert r['code']=='E_LIBRARY_LOCK' and standard.read_bytes()==already
    r=run(f'v{v}-asserted-standard-detached',['check',*base,'--library-lock',standard,'--standard','bind-0.1'],False)
    assert r['code']=='E_SCOPE'
base=['--package',L/'Bind.Decimal.Fixed@2.json','--package-entry','parse','--library-dir',L]
oldpin=sha(PIN)
for tag,extra in [
    ('core-conflict',['--standard','bind-0.1','--core',C]),
    ('hash-conflict',['--standard','bind-0.1','--core-sha256',H]),
    ('both-conflict',['--standard','bind-0.1','--core',C,'--core-sha256',H]),
    ('unknown-standard',['--standard','bind-9']),
    ('pin-conflict',['--standard','bind-0.1','--pin',PIN]),
    ('wrong-core-hash',['--core',C,'--core-sha256','0'*64]),
    ('legacy-core-without-hash',['--core',C]),
]:
    dest=E/(tag+'.lock');run(tag,['package-lock',*base,'--output',dest,*extra],False)
    assert not dest.exists()
assert sha(PIN)==oldpin
(E/'SUMMARY.json').write_text(json.dumps({'ok':True,'commands':rows,'old_pin_raw_sha256':oldpin,'old_pin_unchanged':True,'scope':'source projection only; no formal installation or business acceptance'},indent=2))
