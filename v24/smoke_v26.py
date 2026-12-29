#!/usr/bin/env python3
"""V26 synthetic local smoke. No external service, host grant or user state."""
import argparse,hashlib,json,subprocess,tempfile
from pathlib import Path
R=Path(__file__).resolve().parent
B=R/'bind-public-cli-release-v24-next/bind'
p=argparse.ArgumentParser()
p.add_argument('--target-tests',action='store_true',help='requires exact installed default 5ffbc core, Node and GCC')
p.add_argument('--installed-kit',type=Path,help='optional installed V26 kit containing retained synthetic interval evidence')
p.add_argument('--invariant-core',type=Path,help='optional freshly built V26 invariant alternate')
a=p.parse_args()
raw=lambda f: hashlib.sha256(f.read_bytes()).hexdigest()
def call(exe,*args,code=None):
    result=subprocess.run([str(exe),*map(str,args)],text=True,capture_output=True)
    d=json.loads(result.stdout)
    if code:assert result.returncode!=0 and not d['ok'] and d['code']==code,(args,d)
    else:assert result.returncode==0 and d['ok'],(args,d,result.stderr)
    return d
F=R/'v26-tests/fixtures'
summary={}
declaration=call(B,'inspect-c-declaration','--source',F/'signal.c','--namespace','libc','--abi','lp64-signed-char')
assert declaration['execution_authority']=='none'
assert declaration['display']==['signal(sig: i32, handler: CFn(i32)->unit)->CFn(i32)->unit']
summary['c_declaration']=declaration['display'][0]
with tempfile.TemporaryDirectory(prefix='bind-v26-smoke-') as tmp:
    d=Path(tmp)
    if a.target_tests:
        core=R/'bind-native-v19-gc-resource-runtime-kit/shared/bind-core'
        assert raw(core)=='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73','Use separately supplied exact installed runtime, not rebuilt core'
        c=d/'app.c';cbuild=call(B,'compile-target','--target','c','--source',R/'bind-unified-value-core-probe/examples/arithmetic.json','-o',c)
        assert raw(c)==cbuild['artifact_sha256']
        exe=d/'app';subprocess.run(['gcc','-std=gnu11','-O2','-fsanitize=undefined','-fno-sanitize-recover=undefined',str(c),'-o',str(exe)],check=True,capture_output=True)
        assert subprocess.check_output([str(exe),'41','13'],text=True).strip()=='28'
        summary['c_target_ubsan']=28
        js=d/'closed.mjs';src=F/'closed-map-sum.json'
        compiled=call(B,'compile-target','--target','js','--source',src,'-o',js)
        assert raw(js)==compiled['artifact_sha256']
        state={'editor':{'case':'Active','value':{'limit':5,'enabled':True}}}
        for name,values,expected in [
            ('updated',{'state':state,'key':'editor','limit':17,'kind':'update'},'Ok'),
            ('unknown',{'state':{},'key':'editor','limit':1,'kind':'update'},'Error')]:
            args=json.dumps(values)
            vm=call(B,'run','--source',src,'--args',args)['core']
            node=call('node',js,'--args',args)
            assert node['value']==vm['value'] and node['steps']==vm['steps'] and node['value']['case']==expected
            if expected=='Ok':assert node['value']['value']['entries']['editor']['value']['limit']==17
            else:assert node['value']['value']=={'case':'UnknownKey','value':'editor'}
            summary['js_'+name]={'value':node['value'],'steps':node['steps']}
    if a.installed_kit:
        d=a.installed_kit/'bind-public-cli-release-v26-next/evidence/v23/components/interval-prediction'
        e=d/'evidence';g=d/'fixtures/goal-approved-view.json';goal='25810a22ed80a3a92555916552e03076f4e5f65fc326e9ecacb80febb2776957'
        before=e/'actual-original';after=e/'actual-off-by-one';ir=e/'pre-off-by-one-checked-ir.json'
        result=call(B,'goal-diff','--before',before,'--before-sha256',raw(before/'manifest.json'),'--after',after,'--after-sha256',raw(after/'manifest.json'),'--after-ir',ir,'--after-ir-sha256',raw(ir),'--approved-target',g,'--approved-target-sha256',goal)
        assert result['counts']=={'regression':3,'retained_match':4,'unknown':6}
        summary['goal_diff']=result['counts']
    if a.invariant_core:
        core=a.invariant_core.resolve();f=R/'bind-v26-invariant-join/fixtures';out=[]
        for name in ('good-generic-select','good-branch-union'):
            ir=f/(name+'-exact.ir.json')
            digest=hashlib.sha256(json.dumps(json.loads(ir.read_bytes()),ensure_ascii=False,separators=(',',':'),sort_keys=True).encode()).hexdigest()
            for choose in (True,False):
                args=json.dumps({'choose':choose})
                source=call(core,'run',f/(name+'.json'),'--args',args)
                checked=call(core,'run-ir',ir,'--expect-ir-sha',digest,'--revision','1','--args',args)
                assert source['value']==checked['value'] and source['steps']==checked['steps']
                assert source['value']['value']['case']==('Money' if choose else 'UserID')
                out.append({'fixture':name,'choose':choose,'value':source['value'],'steps':source['steps']})
        call(core,'check',f/'wrong-select.json',code='E_TYPE')
        ir=f/'wrong-select-old.ir.json'
        digest=hashlib.sha256(json.dumps(json.loads(ir.read_bytes()),ensure_ascii=False,separators=(',',':'),sort_keys=True).encode()).hexdigest()
        call(core,'check-ir',ir,'--expect-ir-sha',digest,code='E_IR')
        summary['invariant']={'actual_core_sha256':raw(core),'source_ir_matching_runs':out,'wrong_source':'E_TYPE','old_invalid_ir':'E_IR'}
print(json.dumps({'ok':True,**summary},sort_keys=True,ensure_ascii=False))
