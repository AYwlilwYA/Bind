"""Compare the narrow mixed i64/i32 record candidate with actual C and independent IR."""
import pathlib,sys,json,hashlib,subprocess,os,random,copy
P=pathlib.Path;K,T,B=map(P,sys.argv[1:])
sys.path.insert(0,str(K/'bind-public-cli-release-v186-next'))
import direct_translation_candidate as D
core=K/'bind-v37-flow-fix/bind-core-flow-fix'
can=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
h=lambda b:hashlib.sha256(b).hexdigest()
def run(mode,raw,*args):
 fd=os.memfd_create('mixed-record',0)
 try:
  os.write(fd,raw);os.lseek(fd,0,0);q=subprocess.run([str(core),mode,'/proc/self/fd/'+str(fd),*args],pass_fds=(fd,),capture_output=True,timeout=15);assert not q.stderr;return q.returncode,json.loads(q.stdout)
 finally:os.close(fd)
s=json.loads((T/'standard.json').read_text());o=json.loads((T/'origin.json').read_text());w=D.checked_transport_for_target(s);b=can(w)
assert h(b)==o['standard_preflight']['transport_source_sha256'];rc,tr=run('translate',b);assert rc==0 and tr['independent_transport_verified'];ir=can(tr['ir']);assert h(ir)==o['standard_preflight']['core']['checked_ir_sha256'];assert run('check-ir',ir)[0]==0
fields=o['actual_clang']['fields'];assert fields['count']['canonical']=='int' and fields['count']['actual_offset_bits']==64 and fields['total']['canonical']=='long' and fields['total']['actual_offset_bits']==0
assert all(f['actual_record_size_bytes']==16 and f['actual_record_alignment_bytes']==8 for f in fields.values())
rng=random.Random(725);xs=list(range(-128,128))+[-2**63,-2**63+1,2**63-2,2**63-1]+[rng.randrange(-2**63,2**63)for _ in range(64)]
oracle=lambda x:8+2*(-2147483647 if x<0 else 2147483647)
inp=''.join(f'{x}\n'for x in xs).encode();expected=''.join(f'{oracle(x)}\n'for x in xs).encode()
for mode in ('gcc','ubsan'):
 q=subprocess.run([str(B/(mode+'.elf'))],input=inp,capture_output=True,timeout=10,env={**os.environ,'UBSAN_OPTIONS':'halt_on_error=1:print_stacktrace=0'});assert q.returncode==0 and not q.stderr and q.stdout==expected
for x in xs:
 for mode,raw in [('run',b),('run-ir',ir)]:
  rc,z=run(mode,raw,'--args',json.dumps({'p0':x}));assert rc==0 and z['value']==oracle(x) and z['effect_mask']==0,(x,mode,z)
bad=copy.deepcopy(w)
def replace(x):
 if isinstance(x,dict):
  if x.get('op')=='const_int'and x.get('bits_hex')=='80000001':x.clear();x.update({'op':'const','value':-2147483647});return True
  return any(replace(v)for v in x.values())
 if isinstance(x,list):return any(replace(v)for v in x)
 return False
assert replace(bad);rc,z=run('check',can(bad));assert rc and z['code']=='E_TYPE' and fields['count']['field_id']in z['message'],z
print(json.dumps({'cases':len(xs),'actual_C_UBSan':2*len(xs),'actual_Source_IR':2*len(xs),'wrong_width_refusal':z,'checked_ir_sha256':h(ir),'inputs_sha256':h(inp),'outputs_sha256':h(expected)},sort_keys=True))
