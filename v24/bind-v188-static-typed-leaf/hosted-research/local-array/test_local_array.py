"""Defined C/UBSan vs original standard transport and independent checked IR."""
import pathlib,sys,json,os,subprocess,hashlib,random
P=pathlib.Path;K,STD,BIN=map(P,sys.argv[1:]);L=K/'bind-public-cli-release-v186-next';C=K/'bind-v37-flow-fix/bind-core-flow-fix';sys.path.insert(0,str(L));import direct_translation_candidate as D
src=json.loads(STD.read_text());origin=json.loads(P(str(STD)+'.origin.json').read_text());x=origin['standard_preflight'];h=lambda b:hashlib.sha256(b).hexdigest();can=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
wire=can(D.checked_transport_for_target(src));assert h(wire)==x['transport_source_sha256']
def act(mode,b,extra):
 fd=os.memfd_create('bound-array-check',0)
 try:
  os.write(fd,b);os.lseek(fd,0,0)
  p=subprocess.run([str(C),mode,'/proc/self/fd/'+str(fd),*extra],pass_fds=(fd,),capture_output=True,timeout=20);z=json.loads(p.stdout);assert not p.stderr
  return p.returncode,z
 finally:os.close(fd)
rc,tr=act('translate',wire,[]);assert rc==0 and tr['independent_transport_verified'] and tr['checked_ir_sha256']==x['core']['checked_ir_sha256'];ir=can(tr['ir']);assert h(ir)==tr['checked_ir_sha256']
rc,ck=act('check-ir',ir,[]);assert rc==0 and ck['checked_ir_sha256']==tr['checked_ir_sha256']
port={p['name']:p['portID']for p in origin['compiler_metadata']['map']['actual_functions'][0]['parameters']}
def args(f,v,i):return json.dumps({port[n]:{'type':{'kind':'int','bits':64,'signed':False},'bits_hex':f'{a:016x}'}for n,a in [('flag',f),('x',v),('idx',i)]})
rng=random.Random(552);cases=[(f,v,i)for v in range(256)for f,i in [(0,0),(1,1)]]+[(rng.randrange(2),rng.getrandbits(64),0)for _ in range(32)]+[(1,2**64-1,1)]
inp=''.join(f'{f} {v} {i}\n'for f,v,i in cases).encode();expected=''.join(str((v+i)%256)+'\n'for f,v,i in cases).encode()
for mode in ('gcc','ubsan'):
 p=subprocess.run([str(BIN/(mode+'.elf'))],input=inp,capture_output=True,timeout=10);assert p.returncode==0 and not p.stderr and p.stdout==expected
for f,v,i in cases:
 e=(v+i)%256;row=[]
 for mode,b in [('run',wire),('run-ir',ir)]:
  rc,z=act(mode,b,['--args',args(f,v,i)]);assert rc==0 and z['effect_mask']==0 and int(z['value']['bits_hex'],16)==e
  row.append(z['steps'])
 assert row[0]==row[1]
# These invalid/undefined C inputs are tested on Bind only, never executed by C.
for f,v,i in [(0,1,1),(1,1,2),(1,1,2**64-1),(0,1,2)]:
 for mode,b in [('run',wire),('run-ir',ir)]:
  rc,z=act(mode,b,['--args',args(f,v,i)]);assert rc and z['code']=='E_BOUNDS'
print(json.dumps({'defined_cases':len(cases),'c_ubsan_calls':2*len(cases),'source_ir_calls':2*len(cases),'runtime_bounds_or_init_refusal':8,'same_steps':True,'wire_sha256':h(wire),'checked_ir_sha256':h(ir)},sort_keys=True))
