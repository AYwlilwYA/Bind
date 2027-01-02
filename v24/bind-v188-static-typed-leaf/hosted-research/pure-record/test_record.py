"""Actual GCC/UBSan, typed record static negatives, and original independent IR regression."""
import pathlib,sys,json,os,subprocess,copy,hashlib,random
P=pathlib.Path;K,S,B=map(P,sys.argv[1:]);C=K/'bind-v37-flow-fix/bind-core-flow-fix';sys.path.insert(0,str(K/'bind-public-cli-release-v186-next'));import direct_translation_candidate as D
s=json.loads((S/'standard.json').read_text());o=json.loads((S/'origin.json').read_text());w=D.checked_transport_for_target(s);can=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def act(mode,b,extra=[]):
 fd=os.memfd_create('pure-record-check',0)
 try:
  os.write(fd,b);os.lseek(fd,0,0);p=subprocess.run([str(C),mode,'/proc/self/fd/'+str(fd),*extra],pass_fds=(fd,),capture_output=True,timeout=20);assert not p.stderr
  return p.returncode,json.loads(p.stdout)
 finally:os.close(fd)
wire=can(w);assert hashlib.sha256(wire).hexdigest()==o['standard_preflight']['transport_source_sha256']
rc,tr=act('translate',wire);assert rc==0 and tr['independent_transport_verified'];ir=can(tr['ir']);assert hashlib.sha256(ir).hexdigest()==o['standard_preflight']['core']['checked_ir_sha256']
rc,ck=act('check-ir',ir);assert rc==0
fields=o['actual_clang']['fields'];assert fields['base']['canonical']==fields['amount']['canonical']=='long' and fields['base']['actual_offset_bits']==0 and fields['amount']['actual_offset_bits']==64
def helper(w):return next(p['defs']['set_amount']for p in w['packages']if 'set_amount'in p['defs'])
bad=copy.deepcopy(w);helper(bad)['body'][0]['value']['args'][1]['value']='F_typo_unknown_member'
rc,z=act('check',can(bad));assert rc and z['code']=='E_TYPE' and z['message']=='unknown record field'
bad=copy.deepcopy(w);helper(bad)['body'][1]['value']['args'][2]['fields'][fields['amount']['field_id']]={'op':'const','value':'wrong_type'}
rc,z=act('check',can(bad));assert rc and z['code']=='E_TYPE' and 'text' in z['message']
lo=-(2**62)-1;hi=2**62-2;rng=random.Random(602);xs=list(range(-128,128))+[lo,lo+1,hi-1,hi]+[rng.randrange(lo,hi+1)for _ in range(64)]
inp=''.join(f'{n}\n'for n in xs).encode();expected=''.join(f'{2+2*n}\n'for n in xs).encode()
for mode in ('gcc','ubsan'):
 q=subprocess.run([str(B/(mode+'.elf'))],input=inp,capture_output=True,timeout=10);assert q.returncode==0 and not q.stderr and q.stdout==expected
for n in xs:
 row=[]
 for mode,b in [('run',wire),('run-ir',ir)]:
  rc,z=act(mode,b,['--args',json.dumps({'p0':n})]);assert rc==0 and z['effect_mask']==0 and z['value']==2+2*n
  row.append(z['steps'])
 assert row[0]==row[1]
for n in (lo-1,hi+1,-2**63,2**63-1):
 for mode,b in [('run',wire),('run-ir',ir)]:
  rc,z=act(mode,b,['--args',json.dumps({'p0':n})]);assert rc and z['code']=='E_OVERFLOW'
print(json.dumps({'defined_cases':len(xs),'actual_c_ubsan_calls':len(xs)*2,'actual_source_ir_calls':len(xs)*2,'checked_overflow_refusals':8,'static_record_refusals':2,'independent_oracle':True,'steps_equal':True},sort_keys=True))
