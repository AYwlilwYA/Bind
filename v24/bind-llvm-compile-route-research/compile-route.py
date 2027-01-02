#!/usr/bin/env python3
"""Read-only original Bind LLVM command navigation; never compile or accept."""
import argparse,hashlib,json,os,shlex,stat,subprocess,sys
from pathlib import Path
class Refusal(ValueError):
 def __init__(self,code,msg):super().__init__(msg);self.code=code
def need(ok,code,msg):
 if not ok:raise Refusal(code,msg)
def exact(p):
 need(p.is_absolute() and p.resolve()==p,'E_INPUT','absolute exact path required');return p
def capture(p,limit):
 exact(p);fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 key=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
 try:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and 0<a.st_size<=limit,'E_INPUT','bounded regular exact input')
  with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(a.st_size+1)
  need(len(b)==a.st_size and key(a)==key(os.fstat(fd))==key(p.lstat()),'E_STALE','input changed during read')
  return b,key(a)
 finally:os.close(fd)
def H(b):return hashlib.sha256(b).hexdigest()
def jsonfile(p,limit):
 b,k=capture(p,limit);return json.loads(b),k
def original_guide(cli,sha,argv,cwd):
 r=subprocess.run([str(cli),'project','guide',*argv,'--max-bytes','8192'],cwd=cwd,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},capture_output=True,timeout=120)
 need(len(r.stdout)<=8192 and not r.stderr,'E_ENGINE','bounded original guide response required')
 x=json.loads(r.stdout)
 if r.returncode or not x.get('ok'):raise Refusal(x.get('code','E_ENGINE'),x.get('error','original guide refused'))
 need(x.get('current_cli_sha256')==sha and x.get('authorization_granted')is False and x.get('automatic_migration')is False,'E_ENGINE','exact original guide identity or scope differs')
 return x
def route_options(g,destination):
 route=g.get('route',{})
 need(route.get('registered')is True and route.get('route')==destination and route.get('schema_source')=='actual_current_registered_argparse_not_execution_admission'and route.get('next_offset')is None,'E_ENGINE','actual original route declaration missing')
 return {x['destination']:x for x in route['options']}
def has(opts,name,flag,choices=()):
 v=opts.get(name,{})
 need(flag in v.get('names',[]) and all(x in v.get('choices',[])for x in choices),'E_ENGINE','required original option missing: '+flag)
def main(a):
 cli=exact(a.bind)
 raw,cli_key=capture(cli,2*1024*1024);sha=H(raw)
 need(os.access(cli,os.X_OK),'E_INPUT','explicit executable Bind path required (not Bash builtin)')
 out=exact(a.output);manifest=Path(str(out)+'.manifest.json')
 need(out.suffix=='.o'and out.parent.is_dir()and not os.path.lexists(out)and not os.path.lexists(manifest),'E_OUTPUT','new .o and manifest output only')
 need(sha==a.bind_sha256,'E_PIN','selected executable SHA must match your verified tool')
 opt=a.opt[1:];selected_inputs={}
 if a.mode=='workspace':
  cwd=exact(a.workspace)
  need(cwd.is_dir(),'E_INPUT','existing workspace directory required')
  ws=cwd/'workspace.json';pin=exact(a.pin)
  cfg,wkey=jsonfile(ws,65536);p,pkey=jsonfile(pin,65536);selected_inputs={ws:wkey,pin:pkey}
  g=original_guide(cli,sha,['--route','project/compile'],cwd);opts=route_options(g,'project/compile')
  has(opts,'optimization','-O',(opt,));has(opts,'target','--target',('freestanding-object',));has(opts,'pin','--pin');has(opts,'output','--output')
  # Source parser navigation explicitly does not grant accepted authority.
  accepted=original_guide(cli,sha,['--feature','native_compile','--workspace',str(ws),'--pin',str(pin)],cwd)
  cap=accepted.get('accepted_capabilities',{});f=cap.get('features',[])
  need(not g.get('source_preview',False)and not accepted.get('source_preview',False)and cap.get('program')==p and cap.get('compatibility_route')=='exact_current_accepted_engine_no_migration'and cap.get('selected_pin_read_only')is False and len(f)==1 and f[0].get('id')=='native_compile'and f[0].get('status')=='requires_explicit_request_and_original_gate','E_SCOPE','actual current accepted native route not confirmed')
  need(cfg.get('edit_profile')=='standard-0.1-workbench-direct-graph-move','E_SCOPE','current LLVM -O workspace route requires the original GraphMove profile; general native capability does not imply this optimizer')
  args=[str(cli),'project','compile','--pin',str(pin),'--target','freestanding-object','-O'+opt,'--output',str(out)]
  scope='formal_current_accepted_workspace_original_gate_required'
 else:
  src=exact(a.source);att=exact(a.attestation)
  data,skey=jsonfile(src,4*1024*1024);araw,akey=capture(att,1024*1024);selected_inputs={src:skey,att:akey}
  need(type(data)is dict and data.get('schema')==1,'E_SCOPE','detached source schema1 only; never supply an accepted graph snapshot or workspace database')
  need(H(araw)==a.attestation_sha256,'E_PIN','exact existing attestation digest required')
  cwd=out.parent
  g=original_guide(cli,sha,['--route','project/source-local/compile'],cwd);opts=route_options(g,'project/source-local/compile')
  has(opts,'optimization','-O',(opt,));has(opts,'target','--target',('x86_64',));has(opts,'source','--source');has(opts,'attestation','--attestation');has(opts,'attestation_sha256','--attestation-sha256');has(opts,'output','-o')
  args=[str(cli),'project','source-local','compile','--source',str(src),'--attestation',str(att),'--attestation-sha256',a.attestation_sha256,'-O'+opt,'--target','x86_64','-o',str(out)]
  scope='detached_source_no_workspace_authority'
 need(capture(cli,2*1024*1024)[1]==cli_key,'E_STALE','selected executable changed')
 for p,k in selected_inputs.items():need(capture(p,4*1024*1024)[1]==k,'E_STALE','selected input changed')
 need(not os.path.lexists(out)and not os.path.lexists(manifest),'E_OUTPUT','destination appeared')
 return {'ok':True,'status':'original_command_plan_only','scope':scope,'opt':a.opt,'original_opt':'-O'+opt,'working_directory':str(cwd),'argv':args,'command':shlex.join(args),'source_preview':g.get('source_preview',False),'authority_granted':False,'native_execution':False,'compilation_performed':False,'note':'Use the displayed original command to request compilation; original exact scope, independent checks, Gate and output protections still decide. This plan does not approve or predict a successful compile.'}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
 q=p.add_subparsers(dest='mode',required=True)
 for name in ('workspace','detached'):
  s=q.add_parser(name,allow_abbrev=False,help='accepted formal workspace'if name=='workspace'else'explicit unattached source schema1')
  s.add_argument('--bind',required=True,type=Path,help='absolute verified Bind executable, not shell builtin')
  s.add_argument('--bind-sha256',required=True,help='exact CLI SHA from your verified tool')
  s.add_argument('--opt',required=True,choices=('O0','O1','O2','O3','Os'),help='O0 no optimization; O2 common balance; maps to original -O')
  s.add_argument('--output',required=True,type=Path,help='new absolute .o; plan only, no output created')
  if name=='workspace':s.add_argument('--workspace',required=True,type=Path);s.add_argument('--pin',required=True,type=Path)
  else:s.add_argument('--source',required=True,type=Path);s.add_argument('--attestation',required=True,type=Path);s.add_argument('--attestation-sha256',required=True)
 try:
  need(sys.dont_write_bytecode,'E_INPUT','use Python -B')
  result=main(p.parse_args());rc=0
 except Refusal as e:result={'ok':False,'code':e.code,'error':str(e),'compilation_performed':False,'authority_granted':False};rc=2
 except (OSError,ValueError,KeyError,subprocess.TimeoutExpired)as e:result={'ok':False,'code':'E_INPUT','error':str(e),'compilation_performed':False,'authority_granted':False};rc=2
 print(json.dumps(result,indent=2,ensure_ascii=False));sys.exit(rc)
