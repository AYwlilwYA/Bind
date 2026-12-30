"""Ordinary Bind suite launcher: transport only, no assertion or test rules."""
from pathlib import Path
import hashlib,json,subprocess,sys,tempfile

CORE_PATH='bind-v50-scalar-witness/bind-core-witness'
CORE_SHA='58e69440d7ad00ff27373890e89a41038f80d589940ab441c195c1470943a009'
LIB_PATH='bind-v52-stdlib-test/library/Bind.Test@1.json'
LIB_SHA='69de9939cadcf41bb1ccc5c5614f9da8a2bd0c33d7a86ee9ef5e972a41b8ea23'

def register(subs):
    pp=subs.add_parser('test',help='run an ordinary Bind test suite against an exact locked package; no host grants')
    loc=pp.add_mutually_exclusive_group(required=True)
    loc.add_argument('--package',type=Path)
    loc.add_argument('--workspace',type=Path)
    pp.add_argument('--package-entry')
    pp.add_argument('--library-dir',type=Path)
    pp.add_argument('--library-lock',type=Path)
    pp.add_argument('--pin',type=Path)
    pp.add_argument('--entry',help='explicit exported ordinary suite DefID in accepted workspace')
    pp.add_argument('--standard',choices=('bind-0.1',))
    pp.add_argument('--budget',type=int)
    pp.add_argument('--native',action='store_true',help='compile exact same suite to native executable, never interpreter fallback')
    pp.add_argument('--core',type=Path)
    pp.add_argument('--core-sha256')

def invoke(a,root,cli,need,*,Workspace=None,exact_config=None,read_json=None,sha=None,canon=None):
    from library_lock import digest,parse
    # Load one normative ordinary package signature, not a duplicate schema.
    lib=parse((root/LIB_PATH).read_text())
    need(digest(lib)==LIB_SHA,'E_ENGINE','exact Bind.Test@1 ordinary library differs')
    expected=lib['modules']['test']['defs']['suite']['returns']
    if a.workspace is not None:
        from standard_test_workspace import invoke as workspace_test
        return workspace_test(a,Workspace=Workspace,exact_config=exact_config,read_json=read_json,sha=sha,canon=canon,need=need,cli=cli,expected=expected,lib_sha=LIB_SHA)
    need(a.library_dir is not None and a.library_lock is not None and a.pin is None and a.entry is None and a.standard is None,
         'E_INPUT','ordinary package test requires library lock/directory; workspace flags require accepted standard authority')
    a.package_entry=a.package_entry or 'tests'
    a.budget=50000000 if a.budget is None else a.budget

    need(bool(a.core)==bool(a.core_sha256),'E_INPUT','explicit compatible implementation core requires exact pin')
    core=a.core or root/CORE_PATH
    pin=a.core_sha256 or CORE_SHA
    flags=['--package',str(a.package),'--package-entry',a.package_entry,'--library-dir',str(a.library_dir),'--library-lock',str(a.library_lock),'--core',str(core),'--core-sha256',pin]
    def call(cmd):
        try:r=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=180)
        except subprocess.TimeoutExpired:need(False,'E_RESOURCE','test invocation time limit');raise
        try:x=parse(r.stdout)
        except Exception:need(False,'E_ENGINE','test invocation did not return ordinary JSON receipt');raise
        need(isinstance(x,dict),'E_ENGINE','invalid test invocation receipt')
        return x,r.returncode
    def result_core(q):return q.get('core',q)
    def rawsha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
    checked,rc=call([sys.executable,cli,'check',*flags])
    if rc or not checked.get('ok'):return checked,rc or 1
    ck=result_core(checked)
    libs=checked.get('library_input')
    need(isinstance(libs,dict) and {'id':'Bind.Test','version':'1','sha256':LIB_SHA} in libs.get('packages',[]),'E_TEST_CONTRACT','test entry must use exact locked Bind.Test@1 package')
    need(ck.get('returns')==expected and ck.get('ports')==[] and ck.get('type_params')==[] and ck.get('independent_transport_verified') is True,'E_TEST_CONTRACT','test entry must return exact ordinary suite result with no parameters')
    sha=ck.get('checked_ir_sha256')
    need(isinstance(sha,str) and len(sha)==64,'E_ENGINE','test checked program lacks exact IR identity')
    compile_receipt=None
    if a.native:
        with tempfile.TemporaryDirectory(prefix='bind-test-native-') as directory:
            exe=Path(directory)/'tests'
            compile_receipt,rc=call([sys.executable,cli,'compile',*flags,'--target','x86_64','--emit','shared-native-executable','--output',exe])
            if rc or not compile_receipt.get('ok'):return compile_receipt,rc or 1
            need(compile_receipt.get('library_input')==libs and compile_receipt.get('checked_ir_sha256')==sha,'E_PIN','test authority changed between check and compile')
            manifest=Path(compile_receipt['manifest'])
            need(rawsha(exe)==compile_receipt.get('executable_sha256') and rawsha(manifest)==compile_receipt.get('manifest_sha256'),'E_PIN','native test executable or sidecar differs')
            q,rc=call([exe,'--budget',str(a.budget),'--args','{}'])
    else:
        q,rc=call([sys.executable,cli,'run',*flags,'--budget',str(a.budget),'--args','{}'])
        if not rc and q.get('ok'):need(q.get('library_input')==libs,'E_PIN','test authority changed between check and run')
    core_result=result_core(q)
    if rc or not q.get('ok'):
        # Fatal runtime/checker failure is not an ordinary assertion failure.
        return {'ok':False,'code':q.get('code',core_result.get('code','E_EXECUTE')),'execution':'native' if a.native else 'interpreted','core':core_result,'check':ck,'library_input':libs},rc or 1
    need(core_result.get('returns')==expected and core_result.get('checked_ir_sha256')==sha and core_result.get('independent_transport_verified') is True,'E_PIN','executed test differs from exact independently checked suite')
    value=core_result.get('value')
    need(isinstance(value,dict) and value.get('case') in ('Passed','Failed','Invalid'),'E_TEST_CONTRACT','suite result case differs')
    tag=value['case']
    result={'ok':tag=='Passed','execution':'native' if a.native else 'interpreted','test':value,'core':core_result,'check':ck,'library_input':libs}
    if compile_receipt is not None:result['compile']=compile_receipt
    if tag!='Passed':result['code']='E_TEST_FAILED' if tag=='Failed' else 'E_TEST_INVALID'
    return result,0 if tag=='Passed' else 1
