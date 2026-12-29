#!/usr/bin/env python3
"""Explicit independently validated varying-file workflow over an existing Bind Project.
Original exact file scope is not expanded. Original real compile Gate + separate approved contract
+ private execution + exact result validation precede exclusive output publication.
"""
import argparse,hashlib,importlib.util,json,os,stat,sys,tempfile,uuid,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent;HELPER_SHA='f8d027ac5f2dc5bd22344655174953f33d732bc4cfd737ff0551223d70ec4d12';VALIDATOR_SHA='4e7fa3fb94a5372c95fc79051a6c76e25c84b61b089ed938615f080734a8d619'
def rawhash(p):
 with Path(p).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(name,expected):
 p=HERE/(name+'.py')
 if not p.is_file()or p.is_symlink()or rawhash(p)!=expected:raise RuntimeError('exact independently versioned tool component missing: '+name)
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
A=load('approved_file',HELPER_SHA);V=load('csv_contract',VALIDATOR_SHA);need=A.need;fail=A.fail;read=A.read;sha=A.sha;canon=A.canon

def snapshot(path,limit):
 try:fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 except OSError as e:fail('E_IO','explicit input refused: '+str(e))
 try:
  st=os.fstat(fd);need(stat.S_ISREG(st.st_mode)and st.st_size<=limit,'E_RESOURCE','bounded authorized regular input required')
  with os.fdopen(fd,'rb',closefd=False)as h:raw=h.read(limit+1)
  after=os.fstat(fd);need(len(raw)<=limit and (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns),'E_STALE','input changed during bounded snapshot')
  return raw
 finally:os.close(fd)

def publish(path,data):
 # Same-directory temporary inode then atomic hard-link; no overwrite even
 # if another process creates destination after initial check. Link is the
 # publication point; the private temporary inode cleanup is never rollback.
 p=Path(path).absolute();need(p.name not in ('','.','..'),'E_OUTPUT','new named output required')
 try:df=os.open(p.parent,os.O_DIRECTORY|os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
 except OSError as e:fail('E_IO','explicit destination parent refused: '+str(e))
 name='.bind-property-'+uuid.uuid4().hex;created=False;published=False
 try:
  fd=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=df);created=True
  with os.fdopen(fd,'wb')as f:f.write(data);f.flush();os.fsync(f.fileno())
  try:os.link(name,p.name,src_dir_fd=df,dst_dir_fd=df,follow_symlinks=False);published=True
  except OSError as e:fail('E_OUTPUT','exclusive publication refused: '+str(e))
  expected_sha=hashlib.sha256(data).hexdigest();publication={'published':True,'sha256':expected_sha}
  try:
   os.fsync(df);original=os.stat(name,dir_fd=df,follow_symlinks=False);parent=os.fstat(df);actual_parent=os.stat(p.parent,follow_symlinks=False)
   readfd=os.open(p.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=df)
   with os.fdopen(readfd,'rb')as check:actual=os.fstat(check.fileno());received=check.read(len(data)+1)
   if not ((original.st_dev,original.st_ino)==(actual.st_dev,actual.st_ino) and (parent.st_dev,parent.st_ino)==(actual_parent.st_dev,actual_parent.st_ino)and stat.S_ISREG(actual.st_mode)and received==data):fail('E_OUTPUT','already published, destination was concurrently changed; do not retry blindly',publication)
  except OSError as e:fail('E_OUTPUT','already published, destination verification/durability failed; do not retry blindly: '+str(e),publication)
 finally:
  if created:
   try:os.unlink(name,dir_fd=df)
   except OSError:pass
  os.close(df)
 return hashlib.sha256(data).hexdigest()

def accepted_contract(a,bind):
 cfg,p,q,old=A.accepted(bind,a.workspace,a.pin);doc=read(a.contract)
 need(sha(doc)==a.approved_contract_sha256,'E_POLICY','independently approved contract canonical SHA differs');need(doc.get('validator_sha256')==VALIDATOR_SHA,'E_POLICY','exact independent validator SHA required')
 try:V.validate_contract(doc)
 except ValueError as e:fail('E_POLICY',str(e))
 need(doc['program']==p and doc['previous_approved_spec_sha256']==cfg['approved_spec_sha256']and old['execution']['grant']==doc['grant']=='stdlib-stream' and all(c['entry']==doc['entry']for c in old['cases']),'E_POLICY','contract must pin exact accepted ProgramPin, old Gate, root and existing stream-only capability')
 return cfg,p,q,old,doc

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--bind',type=Path);ap.add_argument('--workspace',type=Path,required=True);ap.add_argument('--pin',type=Path,required=True);ap.add_argument('--contract',type=Path,required=True);ap.add_argument('--approved-contract-sha256',required=True);ap.add_argument('--grant',required=True,choices=['stdlib-stream']);ap.add_argument('--input',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--minimum',type=int,required=True);a=ap.parse_args()
 try:
  path=a.bind or shutil.which('bind');need(path is not None,'E_INPUT','bind not on PATH; supply installed executable');bind=A.verified_bind(path);need(not os.path.lexists(a.output),'E_OUTPUT','destination exists; no overwrite')
  cfg,p,q,old,doc=accepted_contract(a,bind);need(a.grant==doc['grant'],'E_FFI_DENIED','explicit per-run stream grant required')
  raw=snapshot(a.input,doc['input_limit'])
  try:expected,expected_bytes=V.oracle(doc,raw,a.minimum)
  except ValueError as e:fail('E_CONTRACT_INPUT',str(e))
  # Compilation of the accepted Project still executes its old full finite
  # independent source/IR/native Gate. No live user endpoint is sent to it.
  with tempfile.TemporaryDirectory(prefix='bind-property-private-')as td:
   d=Path(td);exe=d/'app.elf';manifest=Path(str(exe)+'.manifest.json');co=A.invoke(bind,'compile','--standard','bind-0.1','--workspace',a.workspace,'--pin',a.pin,'--output',exe);m=read(manifest)
   need(co['program']==p and co['approved_spec_sha256']==cfg['approved_spec_sha256'] and co['checked_ir_sha256']==q['implementation']['checked_ir_sha256'] and co['native_case_count']==q['implementation']['finite_case_count'] and rawhash(exe)==co['artifact_sha256'] and rawhash(manifest)==co['manifest_sha256'] and m['program']==p and m['artifact_sha256']==co['artifact_sha256'] and m['checked_ir_sha256']==co['checked_ir_sha256'] and m['build_time_grants']==[],'E_PIN','exact native artifact and original independent Gate receipt required')
   ip=d/'input';ip.write_bytes(raw);op=d/'output';arg=d/'args.json';arg.write_bytes(canon({'minimum':a.minimum}));x=A.invoke(exe,'--args-file',arg,'--revision',p['revision'],'--budget',doc['runtime_budget'],'--allow-host',a.grant,'--stdlib-input',ip,'--stdlib-output',op)
   h=x.get('atomic_output',{});need(x.get('checked_ir_sha256')==co['checked_ir_sha256']and x.get('revision')==p['revision']and x.get('independent_transport_verified')is True and x.get('native_regions',0)>0 and x.get('source_kind')=='checked_ir_only' and x.get('input_schema')==5 and x.get('input_raw_sha256')==co['checked_ir_sha256'] and x.get('checked_ir_raw_sha256')==co['checked_ir_sha256'] and x.get('entry')==doc['entry'] and x.get('effect_mask')==64 and ip.read_bytes()==raw and h.get('graph_path')is False,'E_PIN','private actual native execution receipt differs')
   if x.get('value')!=expected or not op.is_file()or op.is_symlink()or h.get('published')is not True:fail('E_CONTRACT_OUTPUT','actual private execution violates independently approved return/publication property; no live output',{'actual':x.get('value'),'expected':expected,'checked_ir_sha256':x.get('checked_ir_sha256')})
   actual=snapshot(op,doc['output_limit'])
   if actual!=expected_bytes or h.get('read_bytes')!=len(raw)or h.get('staged_bytes')!=len(actual):fail('E_CONTRACT_OUTPUT','actual private output bytes or counters violate independent property; no live output',{'actual_result':x['value'],'expected_result':expected,'actual_private_output_sha256':hashlib.sha256(actual).hexdigest(),'expected_output_sha256':hashlib.sha256(expected_bytes).hexdigest(),'actual_output_bytes':len(actual),'expected_output_bytes':len(expected_bytes),'published_live':False})
   # Recheck current exact ProgramPin and independent original policy before
   # publication; there is no claim of an external filesystem CAS with a
   # future graph revision. Output receipt binds to the executed exact pin.
   cfg2,p2,q2,old2,doc2=accepted_contract(a,bind);need(p2==p and doc2==doc and cfg2==cfg,'E_STALE','accepted or approved contract changed before publication')
   outsha=publish(a.output,actual)
  out={'ok':True,'status':'PUBLISHED_AFTER_INDEPENDENT_PROPERTY_CHECK','program':p,'old_approved_spec_sha256':cfg['approved_spec_sha256'],'independent_contract_sha256':sha(doc),'validator_sha256':VALIDATOR_SHA,'explicit_grant':a.grant,'input_sha256':hashlib.sha256(raw).hexdigest(),'published_output_sha256':outsha,'value':expected,'original_gate_cases':co['native_case_count'],'artifact_sha256':co['artifact_sha256'],'checked_ir_sha256':co['checked_ir_sha256'],'actual_steps':x['steps'],'actual_native_regions':x['native_regions'],'actual_receipt':x,'original_project_gate_not_replaced':True,'source_scope':'existing exact native artifact, independently approved additional bounded contract, private provider execution, separate exclusive output publication'}
  print(json.dumps(out,ensure_ascii=False,sort_keys=True));return 0
 except (ValueError,OSError,KeyError,RuntimeError)as e:
  print(json.dumps({'ok':False,'code':getattr(e,'code','E_INPUT'),'error':str(e),'detail':getattr(e,'detail',None)},ensure_ascii=False,sort_keys=True));return 2
if __name__=='__main__':sys.exit(main())
