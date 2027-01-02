"""Defined original direct C/UBSan and new source/independent IR checks."""
import pathlib,sys,json,os,subprocess,hashlib,random
P=pathlib.Path;K,S,B=map(P,sys.argv[1:]);C=K/'bind-v37-flow-fix/bind-core-flow-fix'
wire=(S/'source.json').read_bytes();m=json.loads((S/'map.json').read_text());r=json.loads((S/'receipt.json').read_text());a=m['actual_functions'][0]
assert len(m['actual_functions'])==1 and a['actual_byte_loads']==1 and a['actual_byte_stores']==2 and a['actual_lifetime_ends']==1 and a['actual_pointer_additions']==0 and a['actual_stack_regions']==[{'extent':2,'name':'a','region_index':0}]
h=lambda b:hashlib.sha256(b).hexdigest();can=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode();assert h(wire)==r['actual_source_sha256']==m['source_sha256']
def act(mode,b,extra):
 fd=os.memfd_create('arrayref-checked',0)
 try:
  os.write(fd,b);os.lseek(fd,0,0)
  p=subprocess.run([str(C),mode,'/proc/self/fd/'+str(fd),*extra],pass_fds=(fd,),capture_output=True,timeout=20);assert not p.stderr
  return p.returncode,json.loads(p.stdout)
 finally:os.close(fd)
rc,tr=act('translate',wire,[]);assert rc==0 and tr['independent_transport_verified'];ir=can(tr['ir']);assert h(ir)==tr['checked_ir_sha256']
rc,ck=act('check-ir',ir,[]);assert rc==0 and ck['checked_ir_sha256']==h(ir)
port={p['name']:p['portID']for p in a['parameters']}
def args(f,v,i):return json.dumps({port[n]:{'type':{'kind':'int','bits':64,'signed':False},'bits_hex':f'{a:016x}'}for n,a in [('flag',f),('x',v),('idx',i)]})
rng=random.Random(552);cases=[(f,v,i)for v in range(256)for f,i in [(0,0),(1,1)]]+[(rng.randrange(2),rng.getrandbits(64),0)for _ in range(32)]+[(1,2**64-1,1)]
inp=''.join(f'{f} {v} {i}\n'for f,v,i in cases).encode();expected=''.join(str((v+i)%256)+'\n'for f,v,i in cases).encode()
for mode in ('gcc','ubsan'):
 p=subprocess.run([str(B/(mode+'.elf'))],input=inp,capture_output=True,timeout=10);assert p.returncode==0 and not p.stderr and p.stdout==expected
for f,v,i in cases:
 e=(v+i)%256;row=[]
 for mode,b in [('run',wire),('run-ir',ir)]:
  rc,z=act(mode,b,['--args',args(f,v,i)]);assert rc==0 and z['effect_mask']==0 and int(z['value']['bits_hex'],16)==e
  row.append(z['steps'])
 assert row[0]==row[1]
for f,v,i in [(0,1,1),(1,1,2),(1,1,2**64-1),(0,1,2)]:
 for mode,b in [('run',wire),('run-ir',ir)]:
  rc,z=act(mode,b,['--args',args(f,v,i)]);assert rc and z['code']=='E_BOUNDS'
print(json.dumps({'cases':len(cases),'actual_c_ubsan':2*len(cases),'actual_source_ir':2*len(cases),'runtime_bounds_or_init_refusal':8,'same_steps':True,'wire_sha256':h(wire),'checked_ir_sha256':h(ir)},sort_keys=True))
