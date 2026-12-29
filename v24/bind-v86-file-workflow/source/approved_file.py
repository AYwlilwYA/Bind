#!/usr/bin/env python3
"""Use an already independently approved Bind 0.1 finite file-case without writing JSON.
No new authority: original exact Project/policy, Gate, host provider and ProgramPin own every invocation.
"""
import argparse,hashlib,json,os,shutil,stat,subprocess,sys,tempfile
from pathlib import Path

def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(x):return hashlib.sha256(canon(x)).hexdigest()
def fail(code,message,detail=None):
 e=ValueError(message);e.code=code;e.detail=detail;raise e
def need(ok,code,message):
 if not ok:fail(code,message)
def read(p):
 p=Path(p);need(p.is_file() and not p.is_symlink()and p.stat().st_size<=64*1024*1024,'E_INPUT','regular bounded workspace/pin/policy object required')
 def pairs(xs):
  d={}
  for k,v in xs:
   need(k not in d,'E_INPUT','duplicate JSON field');d[k]=v
  return d
 return json.loads(p.read_bytes(),object_pairs_hook=pairs,parse_constant=lambda x:fail('E_INPUT','nonfinite JSON'))
def invoke(bind,*args):
 x=subprocess.run([str(bind),*map(str,args)],capture_output=True,text=True,timeout=300)
 try:d=json.loads(x.stdout)
 except ValueError:fail('E_ENGINE','original CLI returned non-JSON',x.stderr[-500:])
 if x.returncode or not d.get('ok'):fail(d.get('code','E_ENGINE'),d.get('error','original CLI refused'),d)
 return d

def verified_bind(path):
 # Resolve a PATH launcher to its actual local installed executable; never
 # send an authorized input or output endpoint to an unpinned arbitrary file.
 b=Path(path).resolve();need(b.is_file()and os.access(b,os.X_OK),'E_INPUT','installed bind executable required');root=b.parent.parent;manifest=b.parent/'PACK-MANIFEST.json';need(manifest.is_file()and not manifest.is_symlink(),'E_PIN','exact installed CLI manifest required');m=read(manifest);rel=str(b.relative_to(root));row=m.get('files',{}).get(rel,{})
 with b.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
 need(m.get('paths_relative_to')=='extraction root'and str(m.get('schema','')).startswith('bind-public-pack-v')and m.get('entry')==rel and row.get('sha256')==digest and row.get('bytes')==b.stat().st_size and row.get('mode')==oct(b.stat().st_mode&0o777),'E_PIN','exact installed CLI manifest identity required')
 return b

def accepted(bind,ws,pin):
 # The original exact Project read checks the caller's selected current pin,
 # all engine/policy identity and accepted history. No grants are passed.
 before=read(ws);p=read(pin);q=invoke(bind,'project','standard','--workspace',ws,'--pin',pin)
 impl=q.get('implementation',{});need(q.get('program')==p and impl.get('fresh_execution') is False and impl.get('internal_adapter')=='standard-0.1-workbench-direct-file-locked','E_SCOPE','existing independently approved ordinary file scope required')
 policy=read(before['policy']);need(read(ws)==before and read(pin)==p and before.get('approved_spec_sha256')==impl.get('approved_spec_sha256')==sha(policy),'E_PIN','exact approved policy/workspace/pin changed')
 e=policy.get('execution',{});need(e.get('schema')=='bind-standard-file-io-scope-v1'and e.get('grant')in ('stdlib-stream','stdlib-readonly','stdlib-writeonly')and sha(e)==q['project']['file_execution_scope_sha256'],'E_POLICY','exact independently approved file policy required')
 cases=policy.get('cases',[]);need(len(cases)==impl['finite_case_count'] and set(e['cases'])=={c['id']for c in cases},'E_POLICY','case identity differs')
 return before,p,q,policy

def approved_input_snapshot(path,expected):
 # The original CLI chooses a finite case by actual args+bytes, not by our
 # selected display ID. Verify the intended bytes BEFORE any output can
 # publish, then pass an exclusive private snapshot to that same CLI. Thus
 # a different independently approved case with the same arguments cannot
 # accidentally publish its output under this selected case name.
 need(type(expected)is str and len(expected)<=2*256*1024,'E_POLICY','finite approved input bytes required')
 try:fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 except OSError as e:fail('E_IO','explicit input endpoint failed: '+str(e))
 try:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode) and a.st_size<=256*1024,'E_RESOURCE','bounded authorized regular input required')
  with os.fdopen(fd,'rb',closefd=False)as q:data=q.read(256*1024+1)
  b=os.fstat(fd);need(len(data)<=256*1024 and (a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(b.st_dev,b.st_ino,b.st_size,b.st_mtime_ns,b.st_ctime_ns),'E_STALE','authorized input changed during snapshot')
 finally:os.close(fd)
 need(data.hex()==expected,'E_POLICY','selected exact approved case input differs; no execution or output attempted')
 return data

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--bind',type=Path,help='exact existing installed executable; default bind on PATH');ap.add_argument('--workspace',type=Path,required=True);ap.add_argument('--pin',type=Path,required=True);sp=ap.add_subparsers(dest='action',required=True);sp.add_parser('cases');r=sp.add_parser('run');r.add_argument('--case',required=True);r.add_argument('--grant',required=True,choices=['stdlib-stream','stdlib-readonly','stdlib-writeonly'],help='explicit per-run grant, must match existing approved scope');r.add_argument('--input',type=Path);r.add_argument('--output',type=Path);a=ap.parse_args()
 try:
  path=a.bind or shutil.which('bind');need(path is not None,'E_INPUT','bind executable not on PATH; supply --bind');bind=verified_bind(path)
  cfg,p,q,policy=accepted(bind,a.workspace,a.pin);e=policy['execution'];grant=e['grant'];has_input=grant in ('stdlib-readonly','stdlib-stream');has_output=grant in ('stdlib-writeonly','stdlib-stream')
  if a.action=='cases':
   # Read only case IDs and necessary endpoint requirements, not approved raw
   # input/output contents and not arbitrary private file-system data.
   out={'ok':True,'program':p,'approved_spec_sha256':cfg['approved_spec_sha256'],'grant_required_per_run':grant,'input_required':has_input,'output_required':has_output,'cases':[{'id':c['id'],'entry':c['entry'],'expected_outcome':c['expected'].get('case')if isinstance(c['expected'],dict)else None}for c in policy['cases']],'limits':'only exact independently approved finite arguments and file bytes; listing grants nothing'}
  else:
   need(a.grant==grant and (a.input is not None)==has_input and (a.output is not None)==has_output,'E_FFI_DENIED','explicit exact grant and required endpoints must match approved scope')
   cs=[c for c in policy['cases']if c['id']==a.case];need(len(cs)==1,'E_POLICY','exact approved case id required');case=cs[0]
   # Actual original `bind run` requires args; copy exactly the existing
   # case args to an ephemeral local transport file, never derive policy or
   # confirm consent from the data. The explicit input is bounded and copied
   # once to prevent a different approved case from running under this name;
   # the actual output path goes only to the original CLI provider.
   with tempfile.TemporaryDirectory(prefix='bind-approved-file-user-') as td:
    arg=Path(td)/'args.json';arg.write_bytes(canon(case['args']))
    o=['run','--standard','bind-0.1','--workspace',a.workspace,'--pin',a.pin,'--args-file',arg,'--entry',case['entry'],'--allow-host',a.grant]
    if has_input:
     data=approved_input_snapshot(a.input,e['cases'][a.case]['input_hex']);ip=Path(td)/'input';ip.write_bytes(data);o+=['--stdlib-input',ip]
    if has_output:o+=['--stdlib-output',a.output]
    z=invoke(bind,*o)
   need(z.get('program')==p and z.get('file_case')==a.case and z.get('file_execution_scope_sha256')==sha(e),'E_VALIDATOR','actual result does not identify selected accepted case; output may already exist; do not retry automatically')
   out={'ok':True,'program':p,'case':a.case,'result':z['core']['value'],'input_snapshot_sha256':z['input_snapshot_sha256'],'published_output_sha256':z['live_output_sha256'],'fresh_gate_case_count':z['fresh_gate_case_count'],'live_grant_source':z['live_grant_source'],'actual_steps':z['core']['steps'],'actual_receipt':z}
  print(json.dumps(out,ensure_ascii=False,sort_keys=True));return 0
 except (ValueError,OSError,KeyError,subprocess.TimeoutExpired)as e:
  print(json.dumps({'ok':False,'code':getattr(e,'code','E_INPUT'),'error':str(e),'detail':getattr(e,'detail',None)},ensure_ascii=False,sort_keys=True));return 2
if __name__=='__main__':sys.exit(main())
