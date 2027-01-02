"""Compare graph-derived C/UBSan and old/new checked Bind source+IR to independent formulas."""
import pathlib,sys,json,os,subprocess,hashlib,random
P=pathlib.Path;K,BASE,NEW,BIN=map(P,sys.argv[1:]);C=K/'bind-v37-flow-fix/bind-core-flow-fix';sys.path.insert(0,str(K/'bind-public-cli-release-v186-next'));import direct_translation_candidate as D
can=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def act(mode,b,extra=[]):
 fd=os.memfd_create('reverse-record-check',0)
 try:
  os.write(fd,b);os.lseek(fd,0,0);p=subprocess.run([str(C),mode,'/proc/self/fd/'+str(fd),*extra],pass_fds=(fd,),capture_output=True,timeout=20);assert not p.stderr
  return p.returncode,json.loads(p.stdout)
 finally:os.close(fd)
lo=-(2**62)-1;hi=2**62-5;rng=random.Random(721);xs=list(range(-128,128))+[lo,lo+1,hi-1,hi]+[rng.randrange(lo,hi+1)for _ in range(64)]
inp=''.join(f'{x}\n'for x in xs).encode();expected=''.join(f'{8+2*x}\n'for x in xs).encode()
for mode in ('gcc','ubsan'):
 q=subprocess.run([str(BIN/(mode+'.elf'))],input=inp,capture_output=True,timeout=10);assert q.returncode==0 and not q.stderr and q.stdout==expected
for npath,add,eh in [(BASE,2,'f505bd6b616195406693b9abc90f08d17b76d5843a438cc180efbcba71e9df69'),(NEW,8,'2d154161e63b9dd65d3a2e498b4ba6a005caf255fc65105e3ca2b9caae49b22d')]:
 s=json.loads(npath.read_text());wire=can(D.checked_transport_for_target(s));rc,tr=act('translate',wire);assert rc==0 and tr['independent_transport_verified'];ir=can(tr['ir']);assert hashlib.sha256(ir).hexdigest()==eh
 rc,ck=act('check-ir',ir);assert rc==0
 for v in xs:
  row=[]
  for mode,b in [('run',wire),('run-ir',ir)]:
   rc,z=act(mode,b,['--args',json.dumps({'p0':v})]);assert rc==0 and z['effect_mask']==0 and z['value']==add+2*v
   row.append(z['steps'])
  assert row[0]==row[1]
 if add==8:
  for v in (-(2**62)-5,hi+1,-2**63,2**63-1):
   for mode,b in [('run',wire),('run-ir',ir)]:
    rc,z=act(mode,b,['--args',json.dumps({'p0':v})]);assert rc and z['code']=='E_OVERFLOW'
print(json.dumps({'shared_defined_cases':len(xs),'actual_old_source_ir':2*len(xs),'actual_new_source_ir':2*len(xs),'actual_generated_c_ubsan':2*len(xs),'all_defined_outputs_shift_plus6':True,'edited_overflow_refusals':8,'steps_each_exact':True},sort_keys=True))
