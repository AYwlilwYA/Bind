#!/usr/bin/env python3
"""Separate local source-built finite file execution, not a formal Project or native runtime.
Only an exact checked two-cursor file graph and explicit independently approved finite cases.
"""
import argparse,hashlib,json,os,re,stat,subprocess,sys,tempfile,uuid
from pathlib import Path
ENV={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
LIMIT=65536
ENTRY='Local.JsonFile@1::normalize'
POL='bind-local-file-finite-policy-v1'
CLOSURE_SHA='8b941246ed92c0ae06e28e054e1e5f83e9dd63feacde6787043e111cbaf2d8cb'
LIBS={
 ('Bind.Config.Input','1'):'a335428e845a0245e48ef9b03c6e0c9c811ed123db25a788368940e153d1f536',
 ('Bind.IO.InputCursor','1'):'fc8afbddfb2b81736a2914d458ab961e9f354ec58efcb34c7c7d9b5b2105aaad',
 ('Bind.IO.OutputCursor','1'):'3e7ed07be09dfd664d3c798c2ccbc9f87a5264e331c70534acc9287688efd13e',
 ('Bind.Std','9'):'0e2c2add94c217565bd6d29af1b2d7380b558c4f107f7fb78ae292b960a161d9',
}
IMPORTS={
 'Bind.IO.InputCursor@1::native.read_next':('Bind.StdInput','read_next',{'max':'i64'},{'list':'i64'}),
 'Bind.IO.OutputCursor@1::native.write_next':('Bind.StdOutput','write_next',{'bytes':{'list':'i64'}},'i64')
}
class Refusal(ValueError):
 def __init__(self,code,msg):self.code=code;super().__init__(msg)
def need(ok,code,msg):
 if not ok:raise Refusal(code,msg)
def h(raw):return hashlib.sha256(raw).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def exact(x,keys,code='E_POLICY'):need(type(x)is dict and set(x)==set(keys),code,'exact fields required')
def strict(raw):
 def pairs(a):
  x={}
  for k,v in a:need(k not in x,'E_INPUT','duplicate JSON field');x[k]=v
  return x
 return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda z: (_ for _ in ()).throw(Refusal('E_INPUT','nonfinite JSON field')))
def key(s):return (s.st_dev,s.st_ino,s.st_size,s.st_mode,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink)
def read_fd(fd,limit):
 a=os.fstat(fd);need(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and a.st_size<=limit,'E_RESOURCE','bounded ordinary single-link input required')
 with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(limit+1)
 need(len(b)==a.st_size and key(a)==key(os.fstat(fd)),'E_STALE','file changed during snapshot')
 return b,a
def capture(p,limit):
 p=Path(p).absolute();need(p.resolve(strict=True)==p,'E_INPUT','exact non-symlink source path')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  b,a=read_fd(fd,limit);need(key(a)==key(p.lstat()),'E_STALE','source path changed');return b
 finally:os.close(fd)
def sha_arg(x):need(type(x)is str and re.fullmatch(r'[0-9a-f]{64}',x),'E_PIN','explicit SHA-256 required');return x
def bounded_hex(x):
 need(type(x)is str and len(x)<=LIMIT*2 and re.fullmatch(r'[0-9a-f]*',x) and len(x)%2==0,'E_POLICY','bounded lowercase hex bytes')
 return bytes.fromhex(x)
def policy(doc):
 exact(doc,('schema','entry','grant','cases'))
 need(doc['schema']==POL and doc['entry']==ENTRY and doc['grant']=='stdlib-stream','E_SCOPE','only exact single-stream JSON normalization policy')
 need(type(doc['cases'])is list and 1<=len(doc['cases'])<=16,'E_POLICY','bounded finite independent cases required')
 seen=set()
 for c in doc['cases']:
  exact(c,('id','args','input_hex','expected','output_hex','budget'))
  need(type(c['id'])is str and re.fullmatch(r'[a-zA-Z0-9_-]{1,64}',c['id']) and c['id']not in seen,'E_POLICY','unique finite case');seen.add(c['id'])
  need(c['args']=={} and type(c['budget'])is int and 0<c['budget']<=50_000_000,'E_POLICY','zero arguments and bounded budget')
  bounded_hex(c['input_hex']);v=c['expected'];exact(v,('case','value'))
  if v['case']=='Ok':
   out=bounded_hex(c['output_hex']);need(type(v['value'])is int and v['value']==len(out),'E_POLICY','approved written bytes must match exact approved output')
  else:need(v['case']=='Error' and type(v['value'])is str and c['output_hex'] is None,'E_POLICY','typed Error expects no file publication')
 return doc
def bundle_check(s):
 exact(s,('schema','entry','packages'),'E_SCOPE')
 need(s['schema']=='bind-bundle-v1' and s['entry']=={'package':'Local.JsonFile','version':'1','def':'normalize'},'E_SCOPE','new exact detached graph entry')
 need(type(s['packages'])is list and len(s['packages'])==5,'E_SCOPE','exact four pure/source provider library coordinates plus app')
 found={}
 for p in s['packages']:
  n=(p['id'],p['version']);need(n not in found,'E_SCOPE','unique package');found[n]=h(canon(p))
 need(set(found)==set(LIBS)|{('Local.JsonFile','1')} and all(found[n]==v for n,v in LIBS.items()),'E_LIBRARY_LOCK','original library contents differ')
def call(core,*argv):
 p=subprocess.run([str(core),*map(str,argv)],env=ENV,capture_output=True,timeout=120)
 need(len(p.stdout)<=16*1024*1024,'E_RESOURCE','bounded original engine receipt')
 x=strict(p.stdout);need(type(x)is dict and x.get('ok')is True and p.returncode==0,x.get('code','E_ENGINE'),'original engine refused: '+str(x.get('message',x.get('error','unknown'))));return x
def admission(core,source,d):
 sha=h(source.read_bytes());check=call(core,'check',source,'--expect-source-sha',sha,'--revision',1)
 tr=call(core,'translate',source,'--expect-source-sha',sha,'--revision',1)
 ir=tr['ir'];irraw=canon(ir);dig=h(irraw)
 need(check['entry']==tr['entry']==ENTRY and check['effect_mask']==64 and check['independent_transport_verified']is True and tr['independent_transport_verified']is True and check['checked_ir_sha256']==tr['checked_ir_sha256']==dig and check['resolved_graph_sha256']==tr['resolved_graph_sha256'],'E_ENGINE','original independent checked IR identity required')
 need(ir['schema']==5 and ir['constraints']==[] and ir['atomic_regions']==[] and len(ir['imports'])==2,'E_SCOPE','exact checked cursor scope')
 found=set()
 for i in ir['imports']:
  need(i['id']in IMPORTS and i['id']not in found,'E_SCOPE','only exact checked file cursor imports');found.add(i['id']);p,o,params,returns=IMPORTS[i['id']]
  need(i['package']==p and i['operation']==o and i['version']=='1' and i['abi']=='bind-c-v1' and i['effect']=='external' and {x['id']:x['type']for x in i['ports']}==params and i['returns']==returns,'E_SCOPE','exact original checked cursor ABI')
 need(all(f['effect_mask']in (0,64)and f['requires_atomic']is False and all(i['op']not in ('closure','invoke','spawn','emit','wait','join','atomic')for i in f['code'])for f in ir['functions']),'E_SCOPE','only checked pure/static synchronous functions')
 wire=d/'checked.json';wire.write_bytes(irraw)
 ck=call(core,'check-ir',wire,'--expect-ir-sha',dig,'--revision',1)
 need(ck['entry']==ENTRY and ck['effect_mask']==64 and ck['checked_ir_sha256']==dig and ck['independent_transport_verified']is True and ck['source_kind']=='checked_ir_only','E_PIN','detached original checked IR verification required')
 return wire,dig,sha
def paired(core,source,wire,sha,dig,c,raw,d):
 need(raw==bounded_hex(c['input_hex']),'E_POLICY','live input bytes not equal independent approved case')
 d.mkdir(mode=0o700);arg=d/'args.json';arg.write_bytes(canon(c['args']))
 expected=c['expected'];out=None if c['output_hex']is None else bounded_hex(c['output_hex']);rows=[];actual_out=None
 for idx,(cmd,target,ek,ex)in enumerate((('run',source,'--expect-source-sha',sha),('run-ir',wire,'--expect-ir-sha',dig))):
  ip=d/f'input{idx}';ip.write_bytes(raw);op=d/f'output{idx}'
  x=call(core,cmd,target,ek,ex,'--revision',1,'--args-file',arg,'--budget',c['budget'],'--allow-host','stdlib-stream','--stdlib-input',ip,'--stdlib-output',op)
  r=x.get('atomic_output',{});ha=x.get('host_admission',{});need(ha.get('default_deny')is True and ha.get('profiles')==['stdlib-stream'] and ha.get('input_endpoint_configured')is True and ha.get('output_endpoint_configured')is True and x.get('mode')=='interpreted' and x.get('requested_mode')=='interpreted' and r.get('read_bytes')==len(raw),'E_SCOPE','actual exact scoped interpreted provider required')
  need(x['checked_ir_sha256']==dig and x['independent_transport_verified']is True and x['revision']==1 and x['entry']==ENTRY and x['effect_mask']==64 and x['value']==expected and ip.read_bytes()==raw and r.get('graph_path')is False,'E_VALIDATOR','original execution or independent expected value mismatch: '+c['id'])
  if out is None:need(not op.exists() and not r.get('published'),'E_VALIDATOR','Error case unexpectedly published output')
  else:
   actual_out=capture(op,LIMIT);need(actual_out==out and r.get('published')is True and r.get('staged_bytes')==len(out),'E_VALIDATOR','independent exact output byte mismatch: '+c['id'])
  rows.append(x)
 need(rows[1]['source_kind']=='checked_ir_only' and rows[1]['input_schema']==5 and rows[1]['input_raw_sha256']==dig and rows[0]['steps']==rows[1]['steps'] and rows[0]['atomic_output']==rows[1]['atomic_output'],'E_VALIDATOR','source vs checked IR actual host receipts differ')
 return rows,actual_out
def filename(n):need(type(n)is str and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}',n) and n not in ('.','..'),'E_INPUT','only direct child filename in explicit project directory');return n
def no_output(df,n):
 try:os.stat(n,dir_fd=df,follow_symlinks=False)
 except FileNotFoundError:return
 raise Refusal('E_OUTPUT','new output must not already exist')
def take(df,n):
 fd=os.open(n,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=df)
 try:
  b,st=read_fd(fd,LIMIT);need(key(st)==key(os.stat(n,dir_fd=df,follow_symlinks=False)),'E_STALE','input child changed');return b
 finally:os.close(fd)
def publish(df,n,out):
 no_output(df,n);tmp='.bind-file-'+uuid.uuid4().hex;created=False;published=False
 try:
  fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=df);created=True
  with os.fdopen(fd,'wb')as f:f.write(out);f.flush();os.fsync(f.fileno())
  os.link(tmp,n,src_dir_fd=df,dst_dir_fd=df,follow_symlinks=False);published=True
  # After exclusive publication, no operation may report a false rollback.
  return h(out)
 finally:
  if created:
   try:os.unlink(tmp,dir_fd=df)
   except OSError:pass
def main(argv):
 p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
 for k in ('core','core-sha256','build-receipt','bundle','approved-bundle-sha256','policy','approved-rules-sha256','project-dir','scratch','case','input','output'):
  p.add_argument('--'+k,required=True)
 p.add_argument('--grant',required=True,choices=('stdlib-stream',));a=p.parse_args(argv)
 core=Path(a.core).absolute();bp=Path(a.bundle).absolute();pp=Path(a.policy).absolute();project=Path(a.project_dir).absolute();scratch=Path(a.scratch).absolute()
 cb=capture(core,64*1024*1024);need(cb[:4]==b'\x7fELF' and h(cb)==sha_arg(a.core_sha256),'E_PIN','explicit exact locally built core SHA required')
 rp=Path(a.build_receipt).absolute();rb=capture(rp,65536);r=strict(rb)
 need(rp.parent/'build/bind-core'==core and r.get('schema')=='bind-local-file-core-build-v1' and r.get('source_closure_sha256')==CLOSURE_SHA and r.get('source_file_count')==76 and r.get('fresh_source_build')is True and r.get('core_sha256')==h(cb) and r.get('core_bytes')==len(cb) and all(r.get(k)is False for k in ('official_equivalence_claimed','authority_granted','native_target_admitted')),'E_PIN','explicit actual local source-build descriptor required; no formal installation authority')
 sb=capture(bp,1024*1024);pb=capture(pp,1024*1024)
 need(h(sb)==sha_arg(a.approved_bundle_sha256)and h(pb)==sha_arg(a.approved_rules_sha256),'E_POLICY','explicit exact bundle and independent rules SHA required')
 s=strict(sb);q=policy(strict(pb));need(canon(s)==sb and canon(q)==pb,'E_POLICY','canonical exact reviewed bytes required');bundle_check(s)
 cases={c['id']:c for c in q['cases']};need(a.case in cases,'E_POLICY','explicit independently approved case required')
 ip=filename(a.input);op=filename(a.output);need(ip!=op,'E_OUTPUT','distinct paths required')
 need(project.resolve(strict=True)==project and scratch.resolve(strict=True)==scratch and project.is_dir()and scratch.is_dir()and scratch!=project,'E_INPUT','distinct explicit existing project and private scratch directories')
 need(stat.S_IMODE(scratch.stat().st_mode)==0o700,'E_INPUT','owned private scratch must have mode 0700')
 df=os.open(project,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:
  need((os.fstat(df).st_dev,os.fstat(df).st_ino)==(project.stat().st_dev,project.stat().st_ino),'E_STALE','project directory changed')
  no_output(df,op);live=take(df,ip);need(live==bounded_hex(cases[a.case]['input_hex']),'E_POLICY','input is not an independently approved finite case')
  with tempfile.TemporaryDirectory(prefix='file-run-',dir=scratch)as td:
   d=Path(td);src=d/'source.json';src.write_bytes(sb);wire,dig,sha=admission(core,src,d);records=[]
   for i,c in enumerate(q['cases']):
    rr,_=paired(core,src,wire,sha,dig,c,bounded_hex(c['input_hex']),d/f'gate-{i}');records.append({'case':c['id'],'actual':rr[0]['value'],'steps':rr[0]['steps']})
   actual,out=paired(core,src,wire,sha,dig,cases[a.case],live,d/'live')
   need(capture(bp,1024*1024)==sb and capture(pp,1024*1024)==pb and capture(core,64*1024*1024)==cb and capture(rp,65536)==rb and take(df,ip)==live,'E_STALE','approved graph, rules, core, or live input changed before publication')
   need((os.fstat(df).st_dev,os.fstat(df).st_ino)==(project.stat().st_dev,project.stat().st_ino),'E_STALE','project directory changed before publication')
   if out is not None: osha=publish(df,op,out)
   else:no_output(df,op);osha=None
  print(json.dumps({'ok':True,'status':'PUBLISHED_AFTER_INDEPENDENT_FINITE_GATE' if out is not None else 'VERIFIED_ERROR_NO_PUBLICATION','formal_project':False,'native':False,'official_equivalence_claimed':False,'graph_sha256':h(sb),'rules_sha256':h(pb),'local_core_sha256':h(cb),'checked_ir_sha256':dig,'grant':'stdlib-stream','case':a.case,'input_sha256':h(live),'output_sha256':osha,'value':actual[1]['value'],'gate_cases':records,'actual_checked_ir':actual[1]},ensure_ascii=False));return 0
 finally:os.close(df)
if __name__=='__main__':
 try:raise SystemExit(main(sys.argv[1:]))
 except (ValueError,KeyError,TypeError,OSError,subprocess.SubprocessError)as e:
  print(json.dumps({'ok':False,'code':getattr(e,'code','E_INPUT'),'error':str(e)},ensure_ascii=False));raise SystemExit(1)
