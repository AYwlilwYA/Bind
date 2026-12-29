#!/usr/bin/env python3
"""Run narrow source-preview checks. No network, user workspace or host grants."""
import argparse, hashlib,json,shutil,subprocess,tempfile
from pathlib import Path
R=Path(__file__).resolve().parent
B=R/'bind-public-cli-release-v24-next/bind'
p=argparse.ArgumentParser()
p.add_argument('--core',type=Path,default=R/'core-source/build/bind-core')
p.add_argument('--exact-core',type=Path,help='optional independently supplied original 5ffbc V24 kit executable, needed for JS')
p.add_argument('--product-core',type=Path,help='optional freshly built product-shape alternate, use build-product.sh')
a=p.parse_args()
def invoke(*args,core=a.core):
    sha=hashlib.sha256(core.read_bytes()).hexdigest()
    r=subprocess.run([str(B),*map(str,args),'--core',str(core.resolve()),'--core-sha256',sha],text=True,capture_output=True,check=True)
    v=json.loads(r.stdout);assert v['ok'],v
    return v
summary={'source_core_sha256':hashlib.sha256(a.core.read_bytes()).hexdigest()}
with tempfile.TemporaryDirectory(prefix='bind-v25-smoke-') as raw:
    d=Path(raw);lib=d/'lib';lib.mkdir()
    percent=R/'bind-v25-stdlib-percent/generated'
    for f in [percent/'Bind.Percent@1.json',R/'v19-stdlib-json/generated/Bind.Std@9.json']:
        shutil.copy2(f,lib/f.name)
    lock=d/'percent.lock.json'
    options=['--package',percent/'PercentApp@1.json','--package-entry','percent.encode_text','--library-dir',lib]
    invoke('package-lock',*options,'--output',lock)
    assert json.loads(lock.read_bytes())==json.loads((percent/'library.lock.json').read_bytes())
    summary['package_lock_matches']=True
    result=invoke('run',*options,'--library-lock',lock,'--args','{"value":"雪/ ","limit":30}','--budget',100000)['core']['value']
    assert result=={'case':'Ok','value':'%E9%9B%AA%2F%20'}
    summary['percent']=result['value']
    merge=R/'bind-v25-merge/generated'
    result=invoke('run','--package',merge/'MergeApp@1.json','--package-entry','merge_numbers','--library-dir',merge,'--library-lock',merge/'library.lock.json','--args','{"base":{"a":1},"left":{"a":1,"b":2},"right":{"a":3},"limit":20}','--budget',200000)['core']['value']
    assert result['case']=='Ok' and result['value']['entries']=={'a':3,'b':2}
    summary['merge']=result['value']['entries']
    maint=R/'bind-v25-maintenance-review'
    result=invoke('run','--package',maint/'fixtures/CauseApp@1.json','--package-entry','main','--library-dir',maint/'src','--library-lock',maint/'fixtures/library.lock.json','--args-file',maint/'fixtures/synthetic.json','--budget',2000000)['core']['value']
    assert result['case']=='Ok'
    before=result['value']['before_causes']['entries']['consumer.mod'];after=result['value']['after_causes']['entries']['consumer.mod']
    assert before==['a.mod','b.mod'] and after==['b.mod']
    summary['maintenance_synthetic_cause']=[before,after]
    fixtures=[('range','total','def total(n:int)->int:\n    acc=0\n    for i in range(n):\n        acc=acc+i\n    return acc\n',{'n':6},15),
              ('map','price','def price(stock:dict[str,int], name:str)->int:\n    if name in stock:\n        return stock[name]\n    return -1\n',{'stock':{'x':5},'name':'x'},5)]
    for profile,fn,source,args,expected in fixtures:
        f=d/(profile+'.py');f.write_text(source);g=d/(profile+'.bind.json')
        invoke('translate-language','--from','python','--to','bind','--profile','python-'+profile,'--source',f,'--entry',fn,'-o',g)
        assert invoke('run','--source',g,'--args',json.dumps(args))['core']['value']==expected
        out=d/(profile+'_out.py')
        invoke('translate-language','--from','bind','--to','python','--profile','python-'+profile,'--source',g,'-o',out)
        # Independent Python execution of the synthetic source and public
        # generated module, never executes arbitrary external input.
        script='import importlib.util,json,sys; s=importlib.util.spec_from_file_location("fixture",sys.argv[1]); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); print(json.dumps(getattr(m,sys.argv[2])(**json.loads(sys.argv[3]))))'
        for path in (f,out):
            assert json.loads(subprocess.check_output(['python3','-c',script,str(path),fn,json.dumps(args)],cwd=d,text=True))==expected
        summary['python_'+profile]=expected
    if a.exact_core:
        assert hashlib.sha256(a.exact_core.read_bytes()).hexdigest()=='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73'
        out=d/'arith.mjs'
        invoke('compile-target','--source',R/'bind-unified-value-core-probe/examples/arithmetic.json','--target','js','-o',out,core=a.exact_core)
        js=json.loads(subprocess.check_output(['node',str(out),'--args','{"x":41,"y":13}'],text=True))
        assert js['ok'] and js['value']==28 and js['steps']==8
        summary['exact_core_js']={'value':28,'steps':8}
    if a.product_core:
        src=R/'bind-v25-product-types/fixtures/generic-transform.json'
        result=invoke('run','--source',src,'--args','{}',core=a.product_core)['core']
        expected={'first':{'item':True,'tag':1},'second':{'item':'hello','tag':2}}
        assert result['value']==expected and result['steps']==22
        ir=R/'bind-v25-product-types/fixtures/final-generic-transform.ir.json'
        raw=json.dumps(json.loads(ir.read_bytes()),ensure_ascii=False,separators=(',',':'),sort_keys=True).encode()
        digest=hashlib.sha256(raw).hexdigest()
        got=json.loads(subprocess.check_output([str(a.product_core.resolve()),'run-ir',str(ir),'--expect-ir-sha',digest,'--revision','1','--args','{}']))
        assert got['ok'] and got['value']==expected and got['steps']==22
        summary['product_alternate']={'value':expected,'steps':22,'sha256':hashlib.sha256(a.product_core.read_bytes()).hexdigest()}
print(json.dumps({'ok':True,**summary},sort_keys=True,ensure_ascii=False))
