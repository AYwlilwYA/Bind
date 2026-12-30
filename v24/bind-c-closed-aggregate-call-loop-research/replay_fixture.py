import pathlib,sys,json,hashlib,subprocess,runpy,time,collections,os,resource
P=pathlib.Path;ADDON=P(__file__).resolve().parent
if len(sys.argv)!=5 or sys.flags.optimize:raise ValueError('usage: replay_fixture.py KIT FIXTURE REIMPORT-ROOT EXECUTION-DIR (no -O)')
K=P(sys.argv[1]).resolve(strict=True);FRT=P(sys.argv[2]).resolve(strict=True);S=P(sys.argv[3]).resolve(strict=True);A=P(sys.argv[4]).resolve(strict=True);CLI=K/'bind-public-cli-release-v130-next';DRIVER=K/'bind-v137-detached-pure-batch/bind-detached-pure-batch';CORE=K/'bind-v37-flow-fix/bind-core-flow-fix'
F=FRT/'FROZEN-EXPECTED.json'
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def j(p):return json.loads(p.read_bytes())
def h(p):return sha(p.read_bytes())
assert h(F)=='c1bc2421518c3e80c6b020bfcb2e2c4cff0df1d7c1b9d80de408017fc5a2f06d'and all((S/(n+'-reimport')/'SUCCESS.json').is_file()for n in ('original','edited'))
assert h(K/'SCOPED-MANIFEST.json')=='652a0a9cb48105719390183a9e16bd5872f82321bf09b36f4e703f88c70ed5eb' and h(CLI/'PACK-MANIFEST.json')=='239b248965c64292cf624890ca628ee443d3dc32ab7379c795aeb877133a0921' and h(CLI/'bind')=='ac80df3452fe62408397502ee5885a3a1bc10fa05b6517178e8bc8e8ce737f94'
assert h(DRIVER)=='5907caab71ad222debd12704d1874d90ca7ca71f622f457cacc0a0295ec7720f'and h(CORE)=='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'and h(CLI/'project_batch_gate.py')=='715e30399fd9fe2865300dfab7302d4f3d8cbda1ed5a6a8fea49963296e87a79'
sys.path[:0]=[str(CLI),str(K/'bind-flat-authority-next/src')];runpy.run_path(str(CLI/'bind'),run_name='aggregate_runtime')
import project_batch_gate as batch
U8={'kind':'int','bits':8,'signed':False}
def u8(x):return {'type':U8,'bits_hex':format(x,'02x')}
def un(x):assert x['type']==U8 and len(x['bits_hex'])==2;return int(x['bits_hex'],16)
def plain(v):
 assert set(v)=={'f_277089d91c0bdf4f2e6862ba','f_58190ffabf981aa3956f64e7'}
 assert type(v['f_58190ffabf981aa3956f64e7'])is int
 return {'value':{'bytes':[un(x)for x in v['f_277089d91c0bdf4f2e6862ba']], 'processed':v['f_58190ffabf981aa3956f64e7']}}
def transport(x):
 return ('OWN-AGGREGATE-CALL-1 '+str(x['amount1'])+' '+str(x['count1'])+' '+str(x['amount2'])+' '+str(x['count2'])+' '+str(len(x['bytes']))+' '+ ' '.join(map(str,x['bytes']))+'\n').encode()
def manifest(cs):return can({'schema':'bind-pure-case-batch-v1','cases':[{k:c[k]for k in ('id','entry','args')}for c in cs]})
expected=j(F);assert len(expected)==123 and not (A/'SUMMARY.json').exists()
built=j(A/'BUILT.json')
(A/'REPLAY_STARTED').open('xb').write(b'Own fixture one-use replay; partial unless SUMMARY.json exists. No authority.\n')
env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','UBSAN_OPTIONS':'halt_on_error=1'}
def execute(cmd,base):
 start=time.monotonic();r=subprocess.run(cmd,capture_output=True,timeout=180,env=env);elapsed=time.monotonic()-start
 (base.parent/(base.name+'.json')).write_bytes(r.stdout);(base.parent/(base.name+'.stderr')).write_bytes(r.stderr)
 return r,j(base.parent/(base.name+'.json')),elapsed
allres={}
for n,canon_sha,ir_sha in [('original','febbf7771f8555b5a57de5825852e67a5175cba8ddb6e303b806a8be246366ff','2613dacbb0f7d45224318da8f270ddcec4ccd51c4c0cf3faa66f81b2b134b52b'),('edited','d6a27dbc21625762524b9f8ebbe423783e0d82f3f320535988210dbf766f8776','9ddc2fe09faf51ae86293677636ccdbcd74548298a038486437c050b45b9ed8a')]:
 G=A/n;exe_sha=built[n]['ubsan'];assert h(G/'selected-c-normal')==built[n]['normal'] and not (G/'RESULTS.json').exists() and not (G/'progress.json').exists();ck=j(G/'check.json')['core'];ir=j(G/'checked-ir.json');ih=ck['checked_ir_sha256'];ss=ck['source_sha256'];rg=ck['resolved_graph_sha256'];entry=ck['entry'];assert h(G/'canonical.json')==canon_sha and h(G/'transport.json')==ss and h(G/'checked-ir.json')==ih==ir_sha and h(G/'selected-c')==exe_sha and h(G/'program.c')==h(FRT/n/'program.c')
 # Only compare external names using actual compiler-derived identities, not importer input.
 proof=j(S/(n+'-reimport')/'proof.json');assert [(x['name'],x['port'])for x in proof['actual_ordered_ports']]==[('l_0','p1'),('l_1','p2'),('l_2','p3'),('l_3','p4'),('l_4','p5')]
 assert [p['id']for p in ck['ports']]==['p1','p2','p3','p4','p5']
 normalstackrows=[s.split('	')for s in (G/'normal.su').read_text().splitlines()];normalbound=sum(int(s[1])for s in normalstackrows)
 assert all(s[2]in ('static','dynamic,bounded')for s in normalstackrows) and normalbound<resource.getrlimit(resource.RLIMIT_STACK)[0]//4
 stackrows=[s.split('\t')for s in (G/'own_protocol.su').read_text().splitlines()];bound=sum(int(s[1])for s in stackrows)
 assert all(s[2]in ('static','dynamic,bounded')for s in stackrows) and bound<resource.getrlimit(resource.RLIMIT_STACK)[0]//4
 (G/'stack-proof.json').write_bytes(can(dict(rows=stackrows,conservative_sum=bound,normal_rows=normalstackrows,normal_conservative_sum=normalbound,stack_soft_limit=resource.getrlimit(resource.RLIMIT_STACK)[0])))
 cases=[]
 for x in expected:
  a=x['input'];assert len(a['bytes'])<=16385 and (len(a['bytes'])<16385 or 0<=a['count1']<=2 and 0<=a['count2']<=2)
  cases.append(dict(id=x['id'],entry=entry,args={'p1':u8(a['amount1']),'p2':u8(a['amount2']),'p3':[u8(v)for v in a['bytes']],'p4':a['count1'],'p5':a['count2']},expected={k:v for k,v in x[n].items()if k not in ('stage','index')},input=a))
 groups=[];group=[]
 for c in cases:
  if len(manifest([c]))>1024*1024:
   if group:groups.append(('batch',group));group=[]
   groups.append(('single',[c]));continue
  z=group+[c]
  if group and (len(z)>10 or len(manifest(z))>1024*1024):groups.append(('batch',group));group=[c]
  else:group=z
 if group:groups.append(('batch',group))
 (G/'planned-groups.json').write_bytes(can([dict(route=m,ids=[c['id']for c in cs],bytes=len(manifest(cs)))for m,cs in groups]))
 rows=[];times=collections.defaultdict(float)
 for ix,(route,cs)in enumerate(groups):
  assert os.statvfs('/tmp').f_bavail*os.statvfs('/tmp').f_frsize>=1.5*1024**3,'live disk floor'
  out={}
  if route=='batch':
   raw=manifest(cs);ph=sha(raw);p=G/(f'{ix:03d}-batch.json');p.write_bytes(raw)
   for mode,ip in [('source',G/'transport.json'),('ir',G/'checked-ir.json')]:
    cmd=[str(DRIVER),'run-batch'if mode=='source'else'run-ir-batch',str(ip)]
    if mode=='source':cmd+=['--expect-source-sha',ss]
    cmd+=['--expect-ir-sha',ih,'--revision','1','--budget','15000000','--batch-file',str(p),'--expect-batch-sha',ph]
    r,x,dt=execute(cmd,G/(f'{ix:03d}-{mode}'));times[mode]+=dt
    assert r.returncode==0 and not r.stderr,(r.returncode,r.stderr,x)
    out[mode]=batch.validate_batch_envelope(x,name=mode,cases=cs,ir=ir,rev=1,ss=ss,ih=ih,resolved=rg,bh=ph,admission='source_checked_then_independently_verified_v5')
  else:
   c=cs[0];p=G/(f'{ix:03d}-args.json');p.write_bytes(can(c['args']))
   for mode,ip in [('source',G/'transport.json'),('ir',G/'checked-ir.json')]:
    cmd=[str(CORE),'run'if mode=='source'else'run-ir',str(ip),'--entry',entry,'--args-file',str(p),'--revision','1','--budget','15000000']
    cmd+=['--expect-source-sha',ss]if mode=='source'else['--expect-ir-sha',ih]
    r,x,dt=execute(cmd,G/(f'{ix:03d}-{mode}'));times[mode]+=dt
    assert (r.returncode==0)==x['ok']and not r.stderr and x['checked_ir_sha256']==ih and x['entry']==entry and x['revision']==1 and x['effect_mask']==0 and x['independent_transport_verified'] is True and x['source_kind']==('bundle_source'if mode=='source'else'checked_ir_only') and x['source_sha256']==(ss if mode=='source'else None) and x['input_raw_sha256']==(ss if mode=='source'else ih)and x['resolved_graph_sha256']==(rg if mode=='source'else None) and x['requested_mode']==x['mode']=='interpreted' and x['steps']<=15000000 and x['requires_atomic'] is False and x['may_pause'] is False
    out[mode]=[dict(id=c['id'],entry=entry,args_sha256=sha(can(c['args'])),result=x)]
  batch.compare_batches(out['source'],out['ir'])
  for c,s,i in zip(cs,out['source'],out['ir']):
   want=c['expected'];v=s['result'];got=plain(v['value'])if v['ok']else{'trap':v['code']}
   assert got==want,(n,c['id'],got,want)
   raw=transport(c['input']);b=G/c['id'];(G/(c['id']+'.c-input')).write_bytes(raw)
   t=time.monotonic();r=subprocess.run([str(G/'selected-c')],input=raw,capture_output=True,timeout=20,env=env);times['c']+=time.monotonic()-t
   (G/(c['id']+'.c-stdout')).write_bytes(r.stdout);(G/(c['id']+'.c-stderr')).write_bytes(r.stderr)
   if 'trap'in want:
    assert r.returncode==70 and not r.stdout and r.stderr.decode().strip()==want['trap'],(n,c['id'],r.returncode,r.stderr)
   else:
    assert r.returncode==0 and not r.stderr
    text=r.stdout.decode('ascii').split();assert text[0]=='OWN-AGGREGATE-CALL-1'and int(text[2])==len(text)-3
    z={'value':{'processed':int(text[1]),'bytes':list(map(int,text[3:]))}};assert z==want,(n,c['id'],z,want)
   t=time.monotonic();normal=subprocess.run([str(G/'selected-c-normal')],input=raw,capture_output=True,timeout=20,env=env);times['c_normal']+=time.monotonic()-t
   (G/(c['id']+'.normal-stdout')).write_bytes(normal.stdout);(G/(c['id']+'.normal-stderr')).write_bytes(normal.stderr)
   assert (normal.returncode,normal.stdout,normal.stderr)==(r.returncode,r.stdout,r.stderr),(n,c['id'],'normal vs UBSan mismatch')
   rows.append(dict(id=c['id'],actual=got,source_ir_steps=v['steps'],c_returncode=r.returncode,c_normal_returncode=normal.returncode,route=route))
  print(n,ix,route,len(rows),'exact',flush=True);(G/'progress.json').write_bytes(can(rows))
 assert len(rows)==123
 (G/'RESULTS.json').write_bytes(can(rows));(G/'SUMMARY.json').write_bytes(can(dict(actual_cases=len(rows),actual_result_classes=dict(collections.Counter(x['actual'].get('trap','value')for x in rows)),route_counts=dict(collections.Counter(x['route']for x in rows)),source_ir_steps_total=sum(x['source_ir_steps']for x in rows),seconds=dict(times),actual_conservative_stack_bound=bound)))
 allres[n]=rows
 assert h(G/'selected-c')==exe_sha and h(G/'selected-c-normal')==built[n]['normal'] and h(G/'canonical.json')==canon_sha and h(G/'checked-ir.json')==ir_sha
assert sum(a['actual']!=b['actual']for a,b in zip(allres['original'],allres['edited']))==39
(A/'SUMMARY.json').write_bytes(can(dict(actual_cases_each=123,actual_C_cases=246,actual_UBSan_cases=246,actual_VM_cases=246,actual_independent_IR_cases=246,actual_all_exact=True,actual_changed_behavior=39,actual_original_graph_imported=True,actual_edited_graph_imported=True,no_native=True,no_authority=True,valid_C_representation_bound=16385)))
print((A/'SUMMARY.json').read_text())
