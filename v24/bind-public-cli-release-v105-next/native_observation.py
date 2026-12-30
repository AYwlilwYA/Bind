#!/usr/bin/env python3
"""Exact host-pinned native artifact trace receipt, not a virtual journal.

Explicit local capture runs a caller-selected trusted, hash-pinned executable.
The downstream query validates retained manifest/stdout and source/IR identity;
it never executes the executable or claims a signature/proof of remote origin.
"""
from pathlib import Path
import argparse,hashlib,json,os,re,stat,struct,subprocess,sys,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'bind-object-model-unify'))
from experiments.object_view import Error,need,canon,sha
CORE='82389505f5b022a9dcfb98950114385f9d32bc0fa4daca5a301d06305468dc6e'
KIT='bbb1eb72d05e9efb870a15b567792118506d0f5369f83918df92103eb0097968'
HELPER='6a265e538925f3b931c1e05d76668707449102ceb1a1e6aee9ce77098d1564b5'
DRIVER='b434c88b9be626403c86a67009fa91e0844ce698ccbf13cb18b2ba7b90b66837'
VERIFIED={CORE:('bind-native-v18-trace-next/shared_native_compile.py',HELPER,KIT,DRIVER),'5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73':('bind-native-v19-gc-resource-next/shared_native_compile.py','aca478f5bfe962a700dc7596745abe34729aa6dfccd3274620139e27c2db15f1','5bfaaf00858db55d6e2f63889d101929f3ee0ef33ab9ea4158626afe6b53fefa','4f9985204d8ad66f1dabf4b3ed6c9ddc57acf70fbd04190555c21794a2bb6cfe')}
SCHEMA='bind.native-artifact-observation-v1';SCOPE='native_actual_shared_gate_dispatch'
MAX=24*1024*1024
def digest(b):return hashlib.sha256(b).hexdigest()
def hex64(v):return isinstance(v,str)and re.fullmatch('[0-9a-f]{64}',v)is not None
def strict(b):
 def unique(pairs):
  d={}
  for k,v in pairs:
   need(k not in d,'E_PIN','duplicate JSON field in native evidence');d[k]=v
  return d
 try:return json.loads(b,object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
 except (UnicodeError,ValueError)as e:raise Error('E_PIN','invalid native evidence JSON')from e
def require_manifest(m,art):
 need(isinstance(m,dict)and m.get('schema')=='bind-public-shared-native-executable-v1'and m.get('artifact_kind')=='ELF64_ET_DYN_PIE'and m.get('target')=='linux-x86_64'and m.get('standalone_executable')is True,'E_PIN','exact public shared native executable manifest required')
 engine=m.get('core_sha256');need(engine in VERIFIED,'E_PIN','native trace only exact independently verified historical/current runtime')
 helper,helper_sha,kit_sha,driver_sha=VERIFIED[engine]
 need(m.get('direct_component_sha256')=={helper:helper_sha},'E_PIN','exact native trace compiler/helper differs')
 l=m['executable_link'];q=l['actual_independent_check'];c=m['core_receipt'];p=m['program'];ir=m['checked_ir_sha256'];raw=m['checked_ir_raw_sha256']
 need(hex64(art)and m.get('target_file_sha256')==l.get('executable_sha256')==art,'E_PIN','actual native artifact digest mismatch')
 need(l.get('core_sha256')==engine and l.get('runtime_kit_sha256')==kit_sha and l.get('driver_sha256')==driver_sha and l.get('checked_wire_schema')==5 and l['runtime_abi'].get('trace')is True and l['runtime_abi'].get('trace_profile')=='exact_verified_shared_gate_actual_flow_v1' and l['runtime_abi'].get('interpreter_fallback')is False,'E_TARGET_UNSUPPORTED','exact independent wire5 native trace scope required')
 need(hex64(ir)and ir==raw==l.get('embedded_checked_ir_sha256')==l.get('checked_ir_raw_sha256')==m['native_manifest'].get('checked_ir_sha256')==q.get('checked_ir_sha256')==q.get('checked_ir_raw_sha256')==c.get('checked_ir_sha256') and q.get('independent_transport_verified')is True and c.get('independent_transport_verified')is True,'E_PIN','same checked artifact transport required')
 need(set(p)=={'store_id','revision','snapshot_sha256','source_sha256','source_schema'}and p['store_id']is None and p['snapshot_sha256']is None and hex64(p['source_sha256'])and p['revision']=='sha256:'+p['source_sha256'] and c.get('source_sha256')==p['source_sha256'],'E_SCOPE','native observation currently immutable source file view only')
 need(m.get('mode')in ('native_direct_shared_activation','native_direct_shared_scheduler'),'E_PIN','native execution profile differs')
 return m
def validate_actual(a,m,setting,rc):
 need(isinstance(a,dict),'E_PIN','actual native receipt object required')
 t=a.get('trace');need(isinstance(t,dict)and isinstance(t.get('program'),dict),'E_PIN','actual native trace/program object required');p=t['program']
 need(isinstance(a,dict)and type(rc)is int and (rc==0)==(a.get('ok')is True) and a.get('requested_mode')=='native-required' and a.get('mode')==m['mode'] and a.get('source_kind')=='checked_ir_only' and a.get('source_sha256')is None and a.get('independent_transport_verified')is True,'E_PIN','not exact native-required actual receipt')
 ir=m['checked_ir_sha256'];need(a.get('input_schema')==5 and a.get('input_raw_sha256')==a.get('checked_ir_raw_sha256')==a.get('checked_ir_sha256')==p.get('checked_ir_raw_sha256')==p.get('checked_ir_sha256')==ir,'E_PIN','actual native checked digest differs')
 need(t.get('schema')=='bind.actual-flow-trace-v1'and t.get('scope')==SCOPE and a.get('entry')==m['core_receipt']['entry']==p.get('entry')and a.get('revision')==t.get('program_revision')==p.get('revision') and p.get('source_sha256')is None,'E_PIN','actual native scope/entry or revision differs')
 need(type(a.get('native_regions'))is int and a['native_regions']>0 and type(a.get('steps'))is int and a['steps']>0 and t.get('event_limit')==setting['trace_limit'],'E_PIN','no observed actual native dispatch or trace limit differs')
 need(a.get('host_admission',{}).get('default_deny')is True and a.get('host_admission',{}).get('profiles')==[],'E_TARGET_UNSUPPORTED','native observation has external host grants')
 need(setting['scheduler']==(a['mode']=='native_direct_shared_scheduler'),'E_PIN','actual scheduler profile differs')
 if setting['scheduler']:need(a['execution']['quantum']==setting['quantum'],'E_PIN','actual scheduler quantum differs')
def unpack(receipt,graph,ir):
 need(isinstance(receipt,dict)and set(receipt)=={'schema','capture_scope','artifact_sha256','manifest_utf8','manifest_sha256','stdout_utf8','stdout_sha256','input','args_sha256','returncode'}and receipt['schema']==SCHEMA and receipt['capture_scope']=='explicit_local_artifact_execution_host_pinned_not_rerun','E_PIN','exact native observation receipt required')
 need(isinstance(receipt['manifest_utf8'],str)and isinstance(receipt['stdout_utf8'],str),'E_PIN','raw manifest/stdout text required')
 mraw=receipt['manifest_utf8'].encode('utf-8');araw=receipt['stdout_utf8'].encode('utf-8')
 need(len(mraw)+len(araw)<=MAX and digest(mraw)==receipt['manifest_sha256'] and digest(araw)==receipt['stdout_sha256'],'E_PIN','raw native manifest or stdout digest differs')
 m=require_manifest(strict(mraw),receipt['artifact_sha256']);a=strict(araw);setting=receipt['input'];need(isinstance(setting,dict)and set(setting)=={'args','scheduler','quantum','trace_limit','budget','max_frames','cells'} and sha(setting['args'])==receipt['args_sha256'],'E_PIN','native execution input pin differs')
 need(isinstance(setting['args'],dict)and isinstance(setting['cells'],dict)and type(setting['scheduler'])is bool and all(type(setting[k])is int and setting[k]>0 for k in ('quantum','trace_limit','budget','max_frames')) and 1<=setting['trace_limit']<=16384,'E_PIN','native invocation settings shape differs')
 validate_actual(a,m,setting,receipt['returncode'])
 c=graph['checked'];need(m['program']==graph['program']and ir.get('schema')==5 and sha(ir)==c['checked_ir_sha256']==c['checked_ir_raw_sha256']==m['checked_ir_sha256'] and c.get('compiler_sha256')==m['core_sha256'] and c.get('checker_sha256')==m['core_sha256'],'E_PIN','native artifact source/checked projection pin mismatch')
 return m['program'],a,receipt['args_sha256'],m['core_sha256'],{'artifact_sha256':receipt['artifact_sha256'],'manifest_sha256':receipt['manifest_sha256'],'stdout_sha256':receipt['stdout_sha256'],'runtime_scope':SCOPE,'native_regions':a['native_regions'],'observation_kind':'host-pinned exact external native artifact trace; not rerun, not replay/causal journal'}
def read_bound(p,limit):
 with Path(p).open('rb')as f:b=f.read(limit+1)
 need(len(b)<=limit,'E_RESOURCE','native observation file exceeds bound');return b
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--artifact',type=Path,required=True);p.add_argument('--artifact-sha256',required=True);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--manifest-sha256',required=True);p.add_argument('--args',default='{}');p.add_argument('--scheduler',action='store_true');p.add_argument('--cells',default='{}');p.add_argument('--quantum',type=int,default=1);p.add_argument('--budget',type=int,default=1000000);p.add_argument('--max-frames',type=int,default=256);p.add_argument('--trace-limit',type=int,default=512);p.add_argument('--output',type=Path,required=True);z=p.parse_args()
 need(not os.path.lexists(z.output)and z.output.parent.is_dir(),'E_OUTPUT','new native receipt output only')
 need(1<=z.trace_limit<=16384 and 1<=z.budget<=10000000 and 1<=z.quantum<=1000000 and 1<=z.max_frames<=65536,'E_RESOURCE','bounded explicit native capture settings')
 args=strict(z.args);cells=strict(z.cells);need(isinstance(args,dict)and isinstance(cells,dict)and (z.scheduler or not cells),'E_INPUT','named args and only explicit scheduler local cells')
 ar=read_bound(z.artifact,64*1024*1024);mr=read_bound(z.manifest,MAX);need(digest(ar)==z.artifact_sha256 and digest(mr)==z.manifest_sha256,'E_PIN','explicit artifact/manifest hash differs')
 need(ar[:6]==b'\x7fELF\x02\x01'and struct.unpack_from('<HH',ar,16)==(3,62),'E_PIN','expected executable AMD64 ELF PIE')
 m=require_manifest(strict(mr),z.artifact_sha256)
 need(z.scheduler==(m['mode']=='native_direct_shared_scheduler'),'E_TARGET_UNSUPPORTED','select exact explicit scheduler mode')
 setting={'args':args,'scheduler':z.scheduler,'quantum':z.quantum,'trace_limit':z.trace_limit,'budget':z.budget,'max_frames':z.max_frames,'cells':cells}
 # Execute only the exact bytes explicitly selected by the host. A pinned
 # local executable is intentionally trusted by its caller, not sandboxed
 # or cryptographically attested here; never execute any receipt-supplied path.
 with tempfile.TemporaryDirectory(prefix='bind-native-observation-')as d:
  x=Path(d)/'artifact';x.write_bytes(ar);x.chmod(0o700)
  f=Path(d)/'args.json';f.write_bytes(canon(args))
  cmd=[str(x),'--entry',m['core_receipt']['entry'],'--args-file',str(f),'--budget',str(z.budget),'--max-frames',str(z.max_frames),'--trace-limit',str(z.trace_limit),'--expect-ir-sha',m['checked_ir_sha256']]
  if z.scheduler:cmd+=['--scheduler','--quantum',str(z.quantum),'--cells',canon(cells).decode()]
  # Bounded real stdout/stderr files, never subprocess output as evaluation
  # or tool instructions. Resource limits are the same actual checked driver.
  out=Path(d)/'stdout';err=Path(d)/'stderr'
  with out.open('wb')as o,err.open('wb')as e:q=subprocess.run(cmd,cwd=d,stdout=o,stderr=e,timeout=30)
  raw=read_bound(out,MAX);stderr=read_bound(err,65536);need(not stderr,'E_GATE','native trace capture stderr nonempty')
  need(digest(x.read_bytes())==z.artifact_sha256,'E_PIN','captured executable changed')
 a=strict(raw);validate_actual(a,m,setting,q.returncode)
 receipt={'schema':SCHEMA,'capture_scope':'explicit_local_artifact_execution_host_pinned_not_rerun','artifact_sha256':z.artifact_sha256,'manifest_utf8':mr.decode('utf-8'),'manifest_sha256':z.manifest_sha256,'stdout_utf8':raw.decode('utf-8'),'stdout_sha256':digest(raw),'input':setting,'args_sha256':sha(args),'returncode':q.returncode}
 data=canon(receipt);need(len(data)<=MAX,'E_RESOURCE','native observation envelope too large')
 with z.output.open('xb')as f:f.write(data)
 print(json.dumps({'ok':True,'observation_sha256':digest(data),'artifact_sha256':z.artifact_sha256,'native_regions':a['native_regions'],'scope':SCOPE,'output':str(z.output)}))
if __name__=='__main__':
 try:main()
 except (Error,KeyError,ValueError,TypeError,struct.error,OSError,subprocess.TimeoutExpired)as e:print(json.dumps({'ok':False,'code':getattr(e,'code','E_PIN'),'error':str(e)}));raise SystemExit(1)
