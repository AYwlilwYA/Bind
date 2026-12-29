#!/usr/bin/env python3
"""V27 source-preview examples. No network or existing workspace mutation."""
import argparse,hashlib,json,shutil,subprocess,tempfile,sqlite3
from pathlib import Path
R=Path(__file__).resolve().parent
B=R/'bind-public-cli-release-v24-next/bind'
p=argparse.ArgumentParser()
p.add_argument('--exact-core-tests',action='store_true',help='requires separately installed exact stable core at default location')
p.add_argument('--typescript-dir',type=Path,help='exact separately prepared official TypeScript 5.9.3 package (no npm archive published here)')
a=p.parse_args()
raw=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
def call(exe,*args,fail=None):
    r=subprocess.run([str(exe),*map(str,args)],capture_output=True,text=True)
    out=json.loads(r.stdout)
    if fail:assert r.returncode and not out['ok'] and out['code']==fail,(args,out)
    else:assert r.returncode==0 and out['ok'],(args,out,r.stderr)
    return out
def rows(db):
    with sqlite3.connect(db) as c:return {t:c.execute('SELECT * FROM '+t+' ORDER BY 1').fetchall()for t in ('head','history','approved')}
summary={}
desc=call(B,'new-project','--template','hello','--describe');assert desc['demo_cases'][0]['expected']=='hello bind'
summary['template_describe']=desc['demo_cases'][0]['expected']
with tempfile.TemporaryDirectory(prefix='bind-v27-public-smoke-') as work:
    d=Path(work);source=R/'docs/examples/add.bind.json'
    view=d/'view.txt'
    call(B,'text','view','--source',source,'--output',view)
    assert 'return (a + b)' in view.read_text()
    rt=call(B,'text','roundtrip','--source',source,'--text-file',view)
    assert rt['canonical_bytes_identical']
    summary['text_roundtrip_exact']=True
    cpp=d/'overload.cpp';cpp.write_text('namespace mylib {\nint pick(int x){return x+1;}\nlong pick(long x){return x+2;}\nint via(int x){return pick(x);}\n}\n')
    descriptor=d/'cpp.json'
    call('python3',R/'bind-cpp-semantic-v27/inspect_cpp.py','--source',cpp,'--namespace','mylib','--output',descriptor)
    c=json.loads(descriptor.read_bytes())
    assert len(c['functions'])==3 and c['runtime_scope'].startswith('declaration')
    assert c['observed_call_edges']
    summary['cpp']={'functions':len(c['functions']),'observed_call_edges':len(c['observed_call_edges']),'runtime_scope':c['runtime_scope']}
    if a.exact_core_tests or a.typescript_dir:
        core=R/'bind-native-v19-gc-resource-runtime-kit/shared/bind-core'
        assert raw(core)=='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73'
    if a.exact_core_tests:
        hello=d/'hello';call(B,'new-project','--template','hello','--directory',hello)
        assert call(B,'run','--source',hello/'main.bind.json','--args','{}')['core']['value']=='hello bind'
        add=d/'add';call(B,'new-project','--template','add','--directory',add,'--demo-policy','add-three-cases-v1')
        ws=add/'workspace.json';db=add/'project.sqlite';before=rows(db)
        v=d/'local.txt';vreceipt=call(B,'text','view','--workspace',ws,'--definition','add','--output',v)
        pin=d/'pin.json';pin.write_text(json.dumps(vreceipt['program']))
        text=v.read_text();bad=d/'bad.txt';good=d/'good.txt'
        bad.write_text(text.replace('(a + b)','(a - b)'));good.write_text(text.replace('(a + b)','(b + a)'))
        def change(mode,f,token=None,fail=None):
            opts=['--preview-token',token] if token else []
            return call(B,'text',mode,'--workspace',ws,'--pin',pin,'--definition','add','--text-file',f,*opts,fail=fail)
        badp=change('preview',bad);change('commit',bad,badp['preview']['preview_token'],fail='E_VALIDATOR')
        assert rows(db)==before
        goodp=change('preview',good);change('commit',good,goodp['preview']['preview_token'])
        after=rows(db);assert before['approved']==after['approved'] and len(after['history'])==len(before['history'])+1
        r=call(B,'run','--workspace',ws,'--args','{"a":2,"b":3}')
        assert r['program']['revision']==2 and r['core']['value']==5
        summary['new_project_and_text_edit']={'hello':'hello bind','add':5,'revision':2,'bad_edit':'E_VALIDATOR','approved_unchanged':True}
        l=R/'bind-v25-merge/generated';permissions=d/'licenses.json'
        permissions.write_text(json.dumps({'Bind.Merge@1':'LicenseRef-MITNC-1.0','MergeApp@1':'LicenseRef-MITNC-1.0'}))
        arc=d/'merge.pack.json'
        call(B,'package-pack','--package',l/'MergeApp@1.json','--package-entry','merge_numbers','--library-dir',l,'--library-lock',l/'library.lock.json','--license-file',permissions,'--output',arc)
        dest=d/'installed';call(B,'package-install','--archive',arc,'--archive-sha256',raw(arc),'--directory',dest)
        v=call(B,'run','--package',dest/'MergeApp@1.json','--package-entry','merge_numbers','--library-dir',dest,'--library-lock',l/'library.lock.json','--args','{"base":{"a":1},"left":{"a":1,"b":2},"right":{"a":3},"limit":20}')['core']['value']
        assert v['case']=='Ok' and v['value']['entries']=={'a':3,'b':2}
        summary['local_package_distribution']=v['value']['entries']
        l=R/'bind-v27-immutable-data'
        v=call(B,'run','--package',l/'fixtures/InventoryImmutable@1.json','--package-entry','library_update','--library-dir',l/'src','--library-lock',l/'fixtures/library.lock.json','--args-file',l/'fixtures/args-10.json')['core']
        assert v['value']==json.loads((l/'fixtures/expected-10.json').read_bytes())
        summary['ordinary_immutable_update']={'rows':len(v['value']),'steps':v['steps']}
    if a.typescript_dir:
        t=d/'ts';t.mkdir();shutil.copy2(R/'bind-typescript-ast-v27/bind_i64.mts',t/'bind_i64.mts')
        src=t/'add.mts';src.write_text('import { add } from "./bind_i64.mjs";\nexport function total(a:bigint,b:bigint):bigint { return add(a,b); }\n')
        out=t/'add.bind.json'
        receipt=call(B,'translate-language','--from','typescript','--to','bind','--profile','typescript-checked-i64-sdk','--entry','total','--source',src,'--typescript-dir',a.typescript_dir,'-o',out)
        assert receipt['typescript_version']=='5.9.3'
        assert call(B,'run','--source',out,'--args','{"a":3,"b":4}')['core']['value']==7
        summary['official_ts_ast']=7
print(json.dumps({'ok':True,**summary},sort_keys=True,ensure_ascii=False))
