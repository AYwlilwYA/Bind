"""Actual hello native ELF stdout proof and fixed-console boundary tests."""
from pathlib import Path
import hashlib,json,subprocess,os,tempfile
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'.codegen-tmp/console';ART=ROOT/'compiler/console-draft/hello-bind.elf'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
cases=[]
def check(label,flags,expected,code=None):
 p=subprocess.run([ART,*map(str,flags)],capture_output=True,timeout=15)
 grant='console' in flags
 receipt=json.loads(p.stderr if grant else p.stdout)
 if grant:assert p.stdout==expected,(label,p.stdout,expected)
 else:assert b'hello bind\n' not in p.stdout and p.stderr==b''
 if code:assert p.returncode==1 and receipt['code']==code and not receipt['ok'],(label,receipt,p.returncode)
 else:assert p.returncode==0 and receipt['ok'] and receipt['value'] is None and receipt['execution']['native_regions']>0
 cases.append({'label':label,'exit':p.returncode,'stdout_utf8':p.stdout.decode('utf-8'),'stderr_receipt':receipt if grant else None,'ungranted_receipt':None if grant else receipt})
 print('PASS',label,p.returncode,repr(p.stdout[:70]),flush=True);return receipt
if __name__=='__main__':
 grant=['--allow-host','console'];entry=['--entry','Bind.Console@1::println']
 r=check('actual hello stdout',grant,b'hello bind\n')
 assert r['execution']['steps']==7 and r['console_provider']['object_sha256']==sha(D/'console_provider.o')
 check('no authority',[],b'',code='E_FFI_DENIED')
 check('wrong authority',['--allow-host','stdlib-cpp'],b'',code='E_FFI_DENIED')
 text='你好，Bind — %s 100%'
 check('actual UTF8 and literal percent',grant+entry+['--args',json.dumps({'text':text})],text.encode()+b'\n')
 check('empty line',grant+entry+['--args','{"text":""}'],b'\n')
 check('no arbitrary printf or callback authority',grant+entry+['--args','{"text":"%n %s %p"}'],b'%n %s %p\n')
 with tempfile.TemporaryDirectory(dir=D,prefix='console-probe-') as tmp:
  args=Path(tmp)/'args.json';args.write_text(json.dumps({'text':'x'*65537}))
  check('over-limit console bytes',grant+entry+['--args-file',args],b'',code='E_FFI_BOUNDS')
 # The provider must report a write failure, not die from SIGPIPE. Pipe has
 # no reader before child starts; only stderr carries structured receipt.
 rd,wr=os.pipe();os.close(rd)
 try:
  p=subprocess.run([ART,*grant],stdout=wr,stderr=subprocess.PIPE,timeout=15)
 finally:os.close(wr)
 z=json.loads(p.stderr);assert p.returncode==1 and z['code']=='E_FFI_CALL' and not z['ok'],z
 cases.append({'label':'closed stdout pipe','exit':p.returncode,'receipt':z});print('PASS closed stdout',z['code'])
 build=json.loads((D/'hello-build.json').read_bytes());assert build['artifact_sha256']==sha(ART)
 out={'scope':'Actual independent native generated ELF writes stdout using fixed C11 provider, no returned-text substitution. Console grant routes receipts to stderr; missing grant has structured error on stdout but no printing.',
       'app_bytes':(ROOT/'compiler/console-draft/hello-bind.app@1.json').stat().st_size,'library_bytes':(ROOT/'compiler/console-draft/Bind.Console@1.json').stat().st_size,
       'bundle_bytes':(ROOT/'compiler/console-draft/hello-bind.bundle.json').stat().st_size,'linked_graph_bytes':(D/'linked-source.json').stat().st_size,
       'app_expression_control_nodes':3,'library_expression_control_nodes':4,'actual_ir_instructions':7,'actual_bind_ir_sha256':sha(D/'actual-ir.json'),
       'codegen_execution_mode':json.loads((D/'generated-descriptor-loaded-vm.json').read_bytes())['mode'],'build_receipt':build,
       'cases':cases,'graph_png_sha256':sha(ROOT/'compiler/console-draft/hello-bind-graph.png')}
 dest=ROOT/'stage2-evidence/codegen/hello-console-real-native.json';dest.write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
 print('PASS',len(cases),sha(dest))
