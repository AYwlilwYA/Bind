"""Beginner explicit stdin terminal project adapter. It does not implement application logic,
change language semantics, approve production rules, or replace the original Gate."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,tempfile
DEMO='terminal-stdin-nine-cases-v1'
T='bind-v92-terminal-stdin-application/'
FILES={
 T+'example/app.json':'d5a4aacf55dbcdc84411ba4fbe0461f29b803980c371a34c8521fb2d217823eb',
 T+'example/cases.json':'d8b576e9218b0cad0e3764e137d760760651fc2f79c4145ef8153013fca38d80',
 T+'example/expected.lock.json':'e6acdfce7a5d0e89147188fb39837d298ad359c061c4d8127017fcc975300a65',
 'bind-v35-stdlib-args/library/Bind.Args@1.json':'769781e0d7eba3e8ee30dec42d199f2d9c95066391e123e9bb3594cc4f94a401',
 'v15-standard-library/stdlib/Bind.Std@9.json':'5e5892f2fb0796284a59fe86fa95af7b5a9bd55972ba03e3310e7425e7e39d32',
 T+'build_terminal.py':'4aa890fa6f888cd6fa7ed30daf5988a4aba841690bec2246f14b88faf6367942',
}
def fail(code,error,**kw):return {'ok':False,'code':code,'error':error,**kw},1
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def pinned(q,result,rel):
 p=q.verified_pack_file(result['root'],result['current_cli'],rel)
 if q.digest(p)!=FILES[rel]:raise ValueError('Reviewed terminal dependency changed: '+rel)
 return p
def demo(q,result):
 files={rel:pinned(q,result,rel) for rel in FILES if not rel.endswith('build_terminal.py')}
 cases=json.loads(files[T+'example/cases.json'].read_bytes())
 policy={'schema':'bind-approved-flat-workspace-v1','revision':1,'ordinary_rule_pins':None,'provenance':'Public synthetic stdin terminal practice cases; explicit demo acceptance only. No production approval or host grant.','cases':[{**c,'entry':'Example.BCountCLI@1::main'}for c in cases]}
 digest=hashlib.sha256(canon(policy)).hexdigest()
 readable=[]
 for c in cases:
  raw=bytes(c['args']['stdin_bytes']); n=len(raw)
  preview={'stdin_byte_count':n,'stdin_sha256':hashlib.sha256(raw).hexdigest(),'stdin_hex_preview':raw[:32].hex(' '),'stdin_preview_truncated':n>32}
  if n>32 and raw==raw[:1]*n:preview['stdin_exact_repeated_byte']={'hex':raw[:1].hex(),'count':n}
  if n<=32:
   try:preview['stdin_text']=raw.decode('utf8')
   except UnicodeDecodeError:preview['stdin_text']=None
  readable.append({'id':c['id'],'argv':c['args']['argv'],**preview,'stdout':bytes(c['expected']['stdout']).decode('utf8'),'stderr':bytes(c['expected']['stderr']).decode('utf8'),'exit_code':c['expected']['exit_code']})
 desc={'ok':True,'template':'terminal-stdin','standard':'bind-0.1','demo_policy':DEMO,'policy_sha256':digest,'cases':readable,'files_created':False,'approval_granted':False,'host_granted':False,'scope':'Pure ordinary locked practice project. Explicit Linux x86-64 terminal stdin target: raw bytes from inherited fd0 through EOF, maximum 16384 bytes. No arbitrary host permissions; explicit demo acceptance only.'}
 return files,policy,desc
def make(a,result,q):
 try:files,policy,desc=demo(q,result)
 except (OSError,ValueError,KeyError,TypeError)as e:return fail('E_ENGINE','Exact reviewed stdin terminal template unavailable: '+str(e))
 if a.editable or a.accept_example_policy or (a.demo_policy not in (None,DEMO)):
  return fail('E_INPUT','Use only the named stdin terminal demo policy; no legacy editor or generic approval flags')
 if a.describe:
  if a.directory or a.demo_policy:return fail('E_INPUT','Read-only --describe takes neither directory nor approval')
  return desc,0
 if a.demo_policy!=DEMO:return fail('E_APPROVAL','Review the nine synthetic cases, then explicitly choose --demo-policy '+DEMO,demo=desc)
 if a.directory is None:return fail('E_INPUT','Choose a fresh project directory')
 dest=a.directory.absolute();root=Path(result['root'])
 if not dest.name or dest.parent.resolve()!=dest.parent or not dest.parent.is_dir() or dest.resolve().is_relative_to(root) or os.path.lexists(dest):return fail('E_OUTPUT','Choose a fresh project directory outside the installed kit; no overwrite')
 stage=Path(tempfile.mkdtemp(prefix='.bind-stdin-terminal-project-',dir=dest.parent))
 try:
  lib=stage/'library';lib.mkdir()
  shutil.copyfile(files[T+'example/app.json'],stage/'initial.package.json')
  shutil.copyfile(files[T+'example/expected.lock.json'],stage/'library.lock.json')
  for rel,p in files.items():
   if not rel.startswith(T):shutil.copyfile(p,lib/p.name)
  (stage/'policy.json').write_bytes(canon(policy)+b'\n')
  (stage/'input.json').write_bytes(b'{"argv":[],"stdin_bytes":[]}\n')
  (stage/'README.md').write_text("""# Bind stdin terminal practice project

The accepted workspace is the program authority. initial.package.json is only
the initial package input; editing that file does not change the accepted graph.
The local library lock pins dependencies, not permission. The nine synthetic
practice cases were accepted explicitly; they are not production approval.

From this directory, use your installed current Bind command:

    bind project compile --target terminal-stdin --output bcount
    printf 'hello\\nworld\\n' | ./bcount
    ./bcount < sample.txt
    ./bcount --help </dev/null
    ./bcount --bad </dev/null

The executable counts raw bytes and LF newlines, not Unicode characters.
It reads inherited stdin to EOF (including --help), max 16384 bytes, and writes
normal stdout/stderr and process exit status. An additional byte or read error
fails with status 125, without app output, rather than truncating.
It is a single Linux x86-64 ELF with ordinary system dynamic libraries; Python
and the Bind build tools are construction-side only. ProgramPin and workspace
files are managed by Bind; do not change them by hand. Use the existing original
workspace graph/editor and preview/commit gates to make real changes.
Default project compile remains the Bind JSON tool; --target terminal is the
old argv-only application target which never reads stdin.
""",encoding='utf8')
  # The original Store configuration records absolute paths. Publish a fresh
  # input directory exclusively first; never rename an accepted Store/locator.
  q.exclusive_publish(stage,dest)
 except (OSError,ValueError)as e:return fail('E_OUTPUT','Unable to publish fresh terminal project input: '+str(e))
 finally:
  if stage.is_dir():shutil.rmtree(stage)
 args=('init','--standard','bind-0.1','--package',files[T+'example/app.json'],'--package-entry','main','--library-dir',dest/'library','--library-lock',dest/'library.lock.json','--policy',dest/'policy.json','--approved-spec-sha256',desc['policy_sha256'],'--workspace',dest/'workspace.json','--database',dest/'program.sqlite')
 x,rc=q.delegation(result['current_cli'],*args)
 if rc or not x.get('ok'):return {**x,'directory':str(dest),'demo_inputs_published':True,'accepted_pin_written':False,'scope':'Original init failed; input directory retained without automatic retry, cleanup or overwrite.'},rc or 1
 if x.get('program',{}).get('source_sha256')!='358dfea22f5233e96e09b9891eb33b7a4547f65734f63db9a8fa8a600944b427':
  return fail('E_PIN','Original init accepted a different exact graph; reviewed terminal pin not published. Do not retry; inspect actual accepted workspace.',directory=str(dest),accepted_program=x.get('program'))
 try:q.save_exact_pin(dest/'pin.json',x['program'])
 except (OSError,ValueError,KeyError):return fail('E_PIN_PUBLISH_AFTER_INIT','Original init accepted; exact Pin was not published. Use project current-pin --output NEW, do not retry creation.',directory=str(dest),accepted_program=x.get('program'))
 return {**x,'template':'terminal-stdin','directory':str(dest),'local_pin_file':str(dest/'pin.json'),'local_workspace':str(dest/'workspace.json'),'demo_policy':DEMO,'host_granted':False,'next':['cd '+str(dest),'bind project compile --target terminal-stdin --output bcount',"printf 'hello\\nworld\\n' | ./bcount"]},0
def compile(a,result,q,workspace):
 if a.single_image:return fail('E_INPUT','Terminal target does not combine with the existing multi-entry --single-image mode')
 root=Path(result['root']);output=a.output.absolute();manifest=(a.manifest or Path(str(output)+'.manifest.json')).absolute()
 for p in (output,manifest):
  if p.resolve().is_relative_to(root) or p.parent.resolve()!=p.parent or not p.parent.is_dir() or os.path.lexists(p):
   return fail('E_OUTPUT','Use new output and manifest paths outside the kit; no overwrite')
 if output==manifest:return fail('E_OUTPUT','Executable and manifest must have distinct paths')
 try:builder=pinned(q,result,T+'build_terminal.py')
 except (OSError,ValueError,KeyError,TypeError)as e:return fail('E_ENGINE','Exact installed terminal builder unavailable: '+str(e))
 cmd=[sys.executable,'-I','-B',str(builder),'--public-cli',result['current_cli'],'--public-cli-sha256',result['entry_sha256'],'--workspace',str(workspace),'--pin',str(a.pin.absolute()),'--output',str(output),'--manifest',str(manifest)]
 try:p=subprocess.run(cmd,capture_output=True,text=True,timeout=300,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'});x=json.loads(p.stdout)
 except (OSError,ValueError,subprocess.TimeoutExpired)as e:return fail('E_ENGINE','Exact terminal construction returned no verified receipt: '+str(e))
 if p.returncode or not x.get('ok'):return x,p.returncode or 1
 if not output.is_file()or not manifest.is_file()or q.digest(output)!=x.get('artifact_sha256')or q.digest(manifest)!=x.get('manifest_sha256'):return fail('E_ENGINE','Published terminal artifacts no longer match construction receipt')
 return {**x,'target':'terminal-stdin','output':str(output),'manifest':str(manifest),'run_directly':str(output),'platform':'Linux x86-64, system dynamic libraries','application_output':'Inherited stdin bytes to EOF (maximum 16384), normal stdout/stderr and exit status; no Bind or Python on recipient required beyond ordinary system dynamic libraries.'},0
