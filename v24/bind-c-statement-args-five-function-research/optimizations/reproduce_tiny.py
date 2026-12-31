#!/usr/bin/env python3
"""One self-owned tiny fixture reproducer; not a Bind or general C user CLI.
Trusted local compiler/library explicitly selected. Exact file hashes are
observations, not compiler authenticity, business approval or a sandbox.
"""
from __future__ import annotations
import argparse,ctypes,hashlib,json,os,re,shlex,stat,subprocess,sys
from pathlib import Path
if not(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):raise SystemExit('Use python3 -I -S -B for this isolated example')
ROOT=Path(__file__).resolve().parent
PINS={'forest.py':'a37e1c657d23622186cf6214749ca35549a6f25325580c14424e7a021cad4f8f','cfg_compact.py':'7107f94a925f6f50ca0f7eb3cf37d63ce5549e56d4ca6655e600532725055d92','typed_cfg_contract.py':'ed94d8ebc3e9b8fc825546880c96ab051b7828eb1d8a024368f5c87294c975ef','capture_ast.py':'f8806c40c2c644bd8c34b67ef2d8ff863f6d90f70d9d8382dfe29ad19502a391','gcc_typed_cfg.py':'afde5875e8b9e7593bd56d34a44c1b245760213f8b13c94c137c9a1ae3a6059d','examples/tiny.c':'9deeb4b86af599a2866f4e165125ba2c91bc4a18c7ca8ac32346749b47163ee9','examples/EXPECTED.json':'4ac48b50e5fa63ceebc0fb5573984b30686e9e75111671546fefc68961074d5b'}
MAX_OUTPUT=2*1024*1024
class Refusal(RuntimeError):pass
def need(ok,msg):
 if not ok:raise Refusal(msg)
def H(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for x in iter(lambda:f.read(1024*1024),b''):h.update(x)
 return h.hexdigest()
def fi(p):
 s=p.lstat();need(stat.S_ISREG(s.st_mode) and not p.is_symlink(),'actual regular selected file required')
 return {'sha256':H(p),'bytes':s.st_size,'mode':oct(stat.S_IMODE(s.st_mode)),'device':s.st_dev,'inode':s.st_ino,'mtime_ns':s.st_mtime_ns,'ctime_ns':s.st_ctime_ns,'nlink':s.st_nlink}
def selected(v):
 p=Path(v);need(p.is_absolute(),'explicit absolute trusted local tool path required');q=p.resolve(strict=True);need(q.is_file(),'selected tool missing');return q

def reproduce(gcc_arg,clang_arg,work_arg):
 gcc=selected(gcc_arg);clang=selected(clang_arg);work=Path(work_arg)
 need(work.is_absolute() and str(work)==work_arg and not work.exists() and not work.is_symlink() and work.parent.resolve(strict=True)==work.parent,'explicit fresh absolute workdir with exact parent required')
 need(not work.is_relative_to(ROOT) and not ROOT.is_relative_to(work),'workdir separate from source directory')
 for n,h in PINS.items():need((ROOT/n).resolve()==ROOT/n and H(ROOT/n)==h,'exact example source/helper bytes differ: '+n)
 need(not (ROOT/'__pycache__').exists(),'clean example source without unselected pyc')
 sys.path.insert(0,str(ROOT));import gcc_typed_cfg as g,typed_cfg_contract as c
 need(Path(g.__file__).absolute()==ROOT/'gcc_typed_cfg.py' and Path(c.__file__).absolute()==ROOT/'typed_cfg_contract.py','exact helper imports')
 work.mkdir(mode=0o700);stage='setup'
 def wr(n,data):
  with (work/n).open('xb')as f:f.write(data);f.flush();os.fsync(f.fileno())
 def js(n,obj):wr(n,(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode())
 def record_manifest():
  files=[]
  for p in sorted(work.rglob('*')):
   if p.is_symlink():raise Refusal('unexpected linked work file')
   if p.is_file() and p.name!='ACTUAL.sha256':files.append(H(p)+'  '+p.relative_to(work).as_posix()+'\n')
  wr('ACTUAL.sha256',''.join(files).encode())
 try:
  tmp=work/'compiler-tmp';tmp.mkdir(mode=0o700)
  env={'PATH':os.defpath,'LANG':'C','LC_ALL':'C','HOME':str(work),'TMPDIR':str(tmp)}
  before_src={n:fi(ROOT/n)for n in PINS};tools={'gcc':fi(gcc),'libclang':fi(clang)}
  def run(n,argv):
   nonlocal stage
   stage=n;argv=list(map(str,argv));js(n+'.argv.json',{'argv':argv,'env':env,'cwd':str(work)})
   try:r=subprocess.run(argv,cwd=work,env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=60)
   except subprocess.TimeoutExpired as e:
    wr(n+'.stdout',e.stdout or b'');wr(n+'.stderr',e.stderr or b'');wr(n+'.rc',b'timeout\n');raise Refusal('tool deadline: '+n)from e
   wr(n+'.stdout',r.stdout);wr(n+'.stderr',r.stderr);wr(n+'.rc',(str(r.returncode)+'\n').encode());need(r.returncode==0 and len(r.stdout)+len(r.stderr)<=MAX_OUTPUT,'actual tool refused or exceeded capture bound: '+n);return r.stdout,r.stderr
  for n in ('tiny.c','EXPECTED.json'):wr(n,(ROOT/'examples'/n).read_bytes())
  own_before={n:fi(work/n)for n in ('tiny.c','EXPECTED.json')};js('PRE-RUN.json',{'source_and_independent_expectations':own_before,'source_helper_identity':before_src,'selected_tools':tools})
  version,_=run('gcc-version',[gcc,'--version']);need(b'14.2.0' in version.splitlines()[0],'only demonstrated GCC 14.2.0 driver form admitted')
  answer,_=run('gcc-cc1',[gcc,'-print-prog-name=cc1']);text=answer.decode('utf-8').strip();need(text and '\n'not in text,'exact cc1 query response');cc1=selected(text);tools['cc1']=fi(cc1)
  js('TOOLCHAIN.json',{'gcc_path':str(gcc),'cc1_path':str(cc1),'libclang_path':str(clang),'tools':tools,'authenticity':'trusted local selection, hashes observed, no external authentication'})
  _,verbose=run('compile',[gcc,'-v','-std=c11','-O0','-fno-inline','-fPIC','-fdump-tree-ssa-details-blocks','-c','tiny.c','-o','tiny.o'])
  # Real driver -v compile diagnostic contains the invoked exact cc1 path.
  invocations=[]
  for line in verbose.decode('utf-8').splitlines():
   if line.startswith(' '):
    words=shlex.split(line)
    if words and Path(words[0]).name=='cc1':invocations.append(words)
  need(len(invocations)==1 and Path(invocations[0][0]).resolve()==cc1,'actual driver cc1 invocation must match selected cc1');js('actual-cc1-argv.json',invocations[0])
  dumps=list(work.glob('tiny.c.*.ssa'));need(len(dumps)==1 and dumps[0].name=='tiny.c.022t.ssa' and dumps[0].stat().st_size<=g.MAX_CAPTURE,'only actual admitted GCC SSA dump naming/shape')
  stdout,_=run('clang-ast',[sys.executable,'-I','-S','-B',ROOT/'capture_ast.py','tiny.c',clang,tools['libclang']['sha256']]);ast=json.loads(stdout);need('19.1.7'in ast['version'] and ast['diagnostics']==0,'only demonstrated official libclang 19.1.7 clean AST admitted');wr('clang-ast.json',stdout)
  run('native-link',[gcc,'-v','-shared','tiny.o','-o','tiny.so']);stage='native-fixture'
  native_before=fi(work/'tiny.so');lib=ctypes.CDLL(str(work/'tiny.so'));need(ctypes.sizeof(ctypes.c_long)==8 and ctypes.sizeof(ctypes.c_bool)==1,'actual native scalar width')
  expected=json.loads((work/'EXPECTED.json').read_bytes());rows=[]
  for case in expected['cases']:
   f=getattr(lib,case['function']);f.restype=ctypes.c_long;f.argtypes=[ctypes.c_bool,ctypes.c_long,ctypes.c_long]if len(case['args'])==3 else [ctypes.c_long];v=f(*case['args']);need(type(v)is int and v==case['expected'],'actual native C disagrees with frozen independent case');rows.append({'function':case['function'],'returned':v,'matches':True})
  need(len(rows)==10 and fi(work/'tiny.so')==native_before,'exact 10 native fixture values and binary identity');js('NATIVE-RESULT.json',{'scope':'own native C only, no Bind runtime','cases':rows,'count':len(rows)})
  stage='typed-cfg-adapter';receipt={'schema':'own-official-capture-v1','source_sha256':H(work/'tiny.c'),'gcc_sha256':tools['gcc']['sha256'],'cc1_sha256':tools['cc1']['sha256'],'libclang_sha256':tools['libclang']['sha256'],'ssa_sha256':H(dumps[0]),'ast_sha256':H(work/'clang-ast.json'),'actual_compile_argv_sha256':H(work/'compile.argv.json'),'actual_native_argv_sha256':H(work/'native-link.argv.json'),'toolchain_ledger_sha256':H(work/'TOOLCHAIN.json')};js('CAPTURE-RECEIPT.json',receipt);rp=work/'CAPTURE-RECEIPT.json';rh=H(rp);out=[]
  for name,(body,types,origin)in g.derive((work/'tiny.c').read_bytes(),dumps[0].read_bytes(),(work/'clang-ast.json').read_bytes(),rp.read_bytes(),rh).items():
   try:
    cfg=g.derive_function(name,body,types,origin);raw=c.canon(cfg);sha=hashlib.sha256(raw).hexdigest();wr(name+'.cfg.json',raw);v=c.verify(raw,expected_raw_sha256=sha,expected_origin='compiler_capture');res={'name':name,'verify':'PASS','cfg_sha256':sha,'phi_count':v['phi_count'],'blocks':len(v['blocks']),'edges':sum(map(len,v['edges'].values())),'origin_authentication':v['origin_authentication']}
    try:
     opt=c.optimize(raw,expected_raw_sha256=sha,expected_origin='compiler_capture');res['optimize']='PASS_DETACHED_FRAGMENTS';js(name+'.fragments.json',{k:z for k,z in opt.items()if k!='scalar_storage_planning_only'});res['fragments_sha256']=H(work/(name+'.fragments.json'))
    except c.Refusal as e:res.update(optimize='REFUSED',optimize_code=e.code,optimize_message=str(e))
   except (g.Refusal,c.Refusal)as e:res={'name':name,'verify':'REFUSED','code':e.code,'message':str(e)}
   out.append(res)
  js('ADAPTER-RESULT.json',{'results':out,'pure_origin_authentication':False,'bind_runtime_executed':False})
  by={r['name']:r for r in out};need(set(by)=={'identity','select_value','unsupported_add'} and by['identity']['verify']=='PASS' and by['identity']['optimize']=='PASS_DETACHED_FRAGMENTS' and by['identity']['phi_count']==0 and by['select_value']['verify']=='PASS' and by['select_value']['phi_count']==1 and by['select_value']['optimize']=='REFUSED' and by['select_value']['optimize_code']=='E_SCOPE' and by['unsupported_add']['verify']=='REFUSED' and by['unsupported_add']['code']=='E_SCOPE','actual typed CFG results outside admitted finite example contract')
  stage='identity-after';need({n:fi(ROOT/n)for n in PINS}==before_src and {n:fi(work/n)for n in own_before}==own_before and {'gcc':fi(gcc),'cc1':fi(cc1),'libclang':fi(clang)}==tools,'selected source/tool/fixture identities changed')
  result={'ok':True,'actual_native_C_cases':len(rows),'actual_original_bind_runtime':False,'typed_cfg_results':out,'compiler_provenance_self_authenticated':False,'source_and_tool_identities_unchanged':True};js('RESULT.json',result);record_manifest();return result
 except BaseException as e:
  if not(work/'RESULT.json').exists():js('RESULT.json',{'ok':False,'stage':stage,'error':str(e),'no_retry':True,'actual_original_bind_runtime':False})
  if not(work/'ACTUAL.sha256').exists():record_manifest()
  raise
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--gcc',required=True);p.add_argument('--libclang',required=True);p.add_argument('--workdir',required=True);a=p.parse_args();print(json.dumps(reproduce(a.gcc,a.libclang,a.workdir),sort_keys=True,separators=(',',':')))
