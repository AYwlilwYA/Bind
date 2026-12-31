"""Reproduce bounded CSV source/independent IR matrix using exact original V37 core.
No Store, Gate, native or project authority. Source-only standalone runner.
"""
import argparse,hashlib,json,os,resource,runpy,subprocess
from pathlib import Path
MIB=1024**2
def need(v,m):
 if not v:raise RuntimeError(m)
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(x):return hashlib.sha256(canon(x)).hexdigest()
def raw(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def obj(p,x):
 with p.open('xb') as f:f.write(canon(x))
def same(a,b,keys):
 for k in keys:need(k in a and k in b and canon(a[k])==canon(b[k]),'receipt mismatch '+k)
def invoke(out,stem,argv,cap):
 argv=list(map(str,argv));obj(out/(stem+'.argv.json'),argv)
 def limit():resource.setrlimit(resource.RLIMIT_FSIZE,(cap,cap))
 env={'PATH':'/usr/bin:/bin','LC_ALL':'C','PYTHONDONTWRITEBYTECODE':'1','HOME':str(out),'TMPDIR':str(out),'TMP':str(out),'TEMP':str(out)}
 with (out/(stem+'.stdout')).open('xb') as a,(out/(stem+'.stderr')).open('xb') as b:
  try:r=subprocess.run(argv,cwd=out,env=env,stdin=subprocess.DEVNULL,stdout=a,stderr=b,timeout=120,preexec_fn=limit)
  except subprocess.TimeoutExpired:obj(out/(stem+'.status.json'),{'timeout':120});raise
 obj(out/(stem+'.status.json'),dict(rc=r.returncode,file_cap=cap))
 need(r.returncode==0 and (out/(stem+'.stderr')).stat().st_size==0,'actual refusal '+stem)
 x=json.loads((out/(stem+'.stdout')).read_bytes());need(x.get('ok') is True,'actual refusal '+stem);return x
def main():
 p=argparse.ArgumentParser()
 p.add_argument('--core',type=Path,required=True);p.add_argument('--stdlib',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
 p.add_argument('--stage',choices=('small','negative','state','bounds','extra','medium','bootstrap'),required=True)
 a=p.parse_args();CORE=a.core.resolve();out=a.output.resolve();stage=a.stage
 need(raw(CORE)=='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8','original core bytes differ')
 home=Path(__file__).resolve().parent
 deps=[]
 for q,h in [(home/'Bind.CSV.Stream.Portable@1.json','4abac997f092441280ae0606636393ae13aff6f4589453923bc1cd5446deb981'),(a.stdlib,'0e2c2add94c217565bd6d29af1b2d7380b558c4f107f7fb78ae292b960a161d9'),(home/'Bind.UTF8.Portable@1.json','974c0a376ec1694fc109f9e5f9a46da3e369e1796cd0849cc9aee7df4f31d437')]:
  x=json.loads(q.read_bytes());need(sha(x)==h,'package canonical identity differs');deps.append(x)
 fixture=runpy.run_path(str(home/'fixtures.py'),run_name='independent_fixture')
 os.umask(0o077);out.mkdir()
 try:
  roots=[];genuine={}
  for name,sh,ih,functions,schema in [
   ('start','b3e32ab5092358cc35eaa58ed8f228de54dcfa1d14a5691def83de30e158de1e','ae68a7b099f228bb7d28253b65b085d758c31725ec7541f98987d15ff19c297a',5,1),
   ('feed','7a9a9fa44445c45b6303778d2fe30fa6a74186be0296da234c95494477c5245d','132d3c2e58068c69c0dda453a98ef0580584c38dcc322c52b13bcec50b2580fc',16,5),
   ('finish','34d12bb774ec5b543765e77fda69f5336e9a22ca2636f9ea357097a3c3b35a7c','d9577230400f9e27d6d73f3ac3c29152a2da3fd4fee8824b6f52a55da6aba981',15,5)]:
   bundle=dict(schema='bind-bundle-v1',entry={'package':'Bind.CSV.Stream.Portable','version':'1','def':name},packages=deps)
   source=out/(name+'.source.json');obj(source,bundle);need(raw(source)==sh,'exact original assembled source differs')
   c=invoke(out,name+'-check',[CORE,'check',source,'--expect-source-sha',sh,'--revision','1'],16*1024)
   t=invoke(out,name+'-translate',[CORE,'translate',source,'--expect-source-sha',sh],512*1024)
   ir=out/(name+'.ir.json');obj(ir,t['ir']);need(raw(ir)==ih and c['checked_ir_sha256']==t['checked_ir_sha256']==ih,'IR digest')
   i=invoke(out,name+'-checkir',[CORE,'check-ir',ir,'--expect-ir-sha',ih,'--revision','1'],16*1024)
   need(i['checked_ir_raw_sha256']==ih and i['input_schema']==schema and c['functions']==i['functions']==functions and c['effect_mask']==i['effect_mask']==0 and c['requires_atomic'] is i['requires_atomic'] is False and c['may_pause'] is i['may_pause'] is False,'static scope')
   same(c,i,('ports','returns','exits','type_params','entry','checked_ir_sha256'))
   if name=='start':
    bootstrap={}
    initial={'utf8':{'closed':False,'offset':0,'pending':[]},'scan_offset':0,'mode':0,'opening':-1,'cr':-1,'row_start':0,'raw_row_bytes':0,'field':[],'row':[],'pending_row':False}
    for route,argv in [('source',[CORE,'run',source,'--expect-source-sha',sh]),('ir',[CORE,'run-ir',ir,'--expect-ir-sha',ih,'--revision','1'])]:
     ap=out/(name+'-'+route+'.args.json');obj(ap,{})
     r=invoke(out,name+'-'+route,argv+['--args-file',ap,'--mode','interpreted','--budget','15000000','--max-frames','120'],16*1024)
     static=c if route=='source' else i
     same(static,r,('entry','ports','returns','exits','functions','type_params','identity_profile','checked_ir_sha256','checked_ir_serializable','independent_transport_verified','effect_mask','requires_atomic','may_pause','revision','revision_scope','mode','requested_mode','source_kind','source_sha256','source_schema','input_schema','input_raw_sha256','checked_ir_raw_sha256','returns_canonical_scalar_type','resolved_graph_sha256'))
     need(r['status']=='returned' and type(r['steps']) is int and 0<r['steps']<=15000000 and type(r['peak_frames']) is int and 0<r['peak_frames']<=120 and r['effect_mask']==0 and r['requires_atomic'] is False and r['may_pause'] is False,'start scope')
     need(r['host_admission']=={'default_deny':True,'external_effects_transactional':False,'input_endpoint_configured':False,'output_endpoint_configured':False,'profiles':[],'scope':'all_checked_imports_exact_registry_signature'},'start nohost')
     need(canon(r['value'])==canon(initial),'independent startup state differs')
     genuine[route]=r['value'];bootstrap[route]=r
    same(bootstrap['source'],bootstrap['ir'],('entry','ports','returns','exits','functions','type_params','status','mode','requested_mode','effect_mask','requires_atomic','may_pause','host_admission','steps','peak_frames','value','reason','value_encoding'))
    obj(out/'BOOTSTRAP.json',dict(pairs=1,actual_invocations=2,steps=bootstrap['source']['steps'],peak=bootstrap['source']['peak_frames'],value=genuine['source']))
   else:roots.append(dict(name=name,source=source,ir=ir,sh=sh,ih=ih,source_receipt=c,ir_receipt=i))
  summary=[];failures=[];counter=0
  def step(label,root,states,chunk=None):
   nonlocal counter
   pair={}
   for route in ('source','ir'):
    args={'state':states[route]}
    if chunk is not None:args['bytes']=list(chunk)
    stem=f'{counter:05d}-{route}';ap=out/(stem+'.args.json');obj(ap,args)
    opts=['--args-file',ap,'--mode','interpreted','--budget','15000000','--max-frames','120']
    argv=([CORE,'run',root['source'],'--expect-source-sha',root['sh'],*opts] if route=='source' else [CORE,'run-ir',root['ir'],'--expect-ir-sha',root['ih'],'--revision','1',*opts])
    r=invoke(out,stem,argv,2*MIB if stage in ('bounds','medium') else 16*1024)
    c=root['source_receipt'] if route=='source' else root['ir_receipt']
    same(c,r,('entry','ports','returns','exits','functions','type_params','identity_profile','checked_ir_sha256','checked_ir_serializable','independent_transport_verified','effect_mask','requires_atomic','may_pause','revision','revision_scope','mode','requested_mode','source_kind','source_sha256','source_schema','input_schema','input_raw_sha256','checked_ir_raw_sha256','returns_canonical_scalar_type','resolved_graph_sha256'))
    need(r['status']=='returned' and type(r['steps']) is int and 0<r['steps']<=15000000 and type(r['peak_frames']) is int and 0<r['peak_frames']<=120,'runtime scope')
    need(r['host_admission']=={'default_deny':True,'external_effects_transactional':False,'input_endpoint_configured':False,'output_endpoint_configured':False,'profiles':[],'scope':'all_checked_imports_exact_registry_signature'},'nohost')
    pair[route]=r
   x,y=pair['source'],pair['ir'];same(x,y,('entry','ports','returns','exits','functions','type_params','status','mode','requested_mode','effect_mask','requires_atomic','may_pause','host_admission','steps','peak_frames','value','reason','value_encoding'))
   obj(out/f'{counter:05d}.pair.json',dict(label=label,steps=x['steps'],peak=x['peak_frames'],value_sha=sha(x['value'])))
   counter+=1
   return {k:v['value'] for k,v in pair.items()}
  def ok(v):
   need(v['source']['case']=='Ok','unexpected typed error '+str(v['source'])[:150])
   return {k:x['value']['state'] for k,x in v.items()},v['source']['value']['rows']
  def final_state(n):
   return dict(utf8=dict(closed=True,offset=n,pending=[]),scan_offset=n,mode=0,opening=-1,cr=-1,row_start=n,raw_row_bytes=0,field=[],row=[],pending_row=False)
  def valid(name,raw,expected,chunks):
   state=dict(genuine);rows=[]
   for j,c in enumerate(chunks):
    v=step(f'{name}:feed{j}',roots[0],state,c);state,new=ok(v);rows+=new
   v=step(f'{name}:finish',roots[1],state);state,new=ok(v);rows+=new
   need(rows==expected and state['source']==final_state(len(raw)), 'valid oracle rows/final state mismatch '+name)
   return rows
  def variant(x):
   if isinstance(x,tuple):return {'case':x[0],'value':variant(x[1])}
   if isinstance(x,dict):return {k:variant(v) for k,v in x.items()}
   return x
  def negative(name,chunks,where,error,prefix):
   state=dict(genuine);rows=[]
   for j,c in enumerate(chunks):
    v=step(f'{name}:feed{j}',roots[0],state,c)
    if v['source']['case']=='Error':
     need(where=='feed' and j==len(chunks)-1 and v['source']=={'case':'Error','value':variant(error)} and rows==prefix,'negative feed oracle mismatch '+name);return
    state,new=ok(v);rows+=new
   need(where=='finish','expected feed error missing '+name)
   v=step(f'{name}:finish',roots[1],state);need(v['source']=={'case':'Error','value':variant(error)} and rows==prefix,'negative finish oracle mismatch '+name)
  cases=[]
  if stage in ('small','bounds'):
   for name,blob,expected in fixture['valid_cases']():
    if stage=='small' and len(blob)<=32:
     # All two-chunk cuts plus one-shot; deduplicate exact partitions, not inputs.
     ps=[('whole',[blob])]+[(f'cut{i}',[blob[:i],blob[i:]]) for i in range(len(blob)+1)]
     if len(blob)>2:ps.append(('bytewise',[bytes([x]) for x in blob]))
    elif stage=='bounds' and len(blob)>32:ps=[('4096',[blob[i:i+4096] for i in range(0,len(blob),4096)])]
    else:continue
    for pname,chunks in ps:cases.append((name+':'+pname,lambda n=name+':'+pname,r=blob,e=expected,c=chunks:valid(n,r,e,c)))
  if stage in ('negative','bounds'):
   for name,chunks,where,error,prefix in fixture['invalid_cases']():
    large=name in ('row_over','column_over','chunk_over')
    if large!=(stage=='bounds'):continue
    cases.append((name,lambda n=name,c=chunks,w=where,e=error,p=prefix:negative(n,c,w,e,p)))
  if stage=='state':
   import copy
   for name,prefix,mutation,diag in fixture['STATE_CONTROLS']:
    def control(n=name,p=prefix,m=mutation,d=diag):
     states=dict(genuine)
     if p:states,_=ok(step(n+':prefix',roots[0],states,p))
     states={k:{**copy.deepcopy(v),**m} for k,v in states.items()}
     v=step(n,roots[0],states,[])
     need(v['source']=={'case':'Error','value':{'case':'InvalidState','value':d}},'state oracle mismatch '+n)
    cases.append((name,control))
  if stage=='extra':
   def err(k,v):return {'case':'Error','value':{'case':k,'value':v}}
   def closed():
    states,_=ok(step('closed:finish',roots[1],genuine))
    for root,chunk in [(roots[0],[]),(roots[1],None)]:
     v=step('closed:'+root['name'],root,states,chunk);need(v['source']==err('Closed',None),'closed oracle')
   def overflow():
    n=9223372036854775807
    states={k:{**v,'scan_offset':n,'row_start':n,'utf8':{'closed':False,'offset':n,'pending':[]}} for k,v in genuine.items()}
    v=step('offset-overflow',roots[0],states,[97]);need(v['source']==err('OffsetOverflow',None),'overflow oracle')
   def protocol():
    states={k:{**v,'utf8':{'closed':False,'offset':1,'pending':[97]}} for k,v in genuine.items()}
    v=step('utf8-invalid-state',roots[0],states,[]);need(v['source']==err('Utf8Protocol',{'case':'InvalidState','value':'pending_lead_or_complete'}),'protocol oracle')
   cases.extend([('closed',closed),('offset-overflow',overflow),('utf8-invalid-state',protocol)])
  if stage=='medium':
   blob,logical,intent=fixture['medium_case']()
   obj(out/'MEDIUM-FIXTURE.json',dict(bytes=len(blob),raw_sha=hashlib.sha256(blob).hexdigest(),logical_sha=sha(logical),independent=intent))
   for size in (4096,1024):
    def medium(n=size):
     rows=valid('medium:'+str(n),blob,logical,[blob[i:i+n] for i in range(0,len(blob),n)])
     got=dict(count=len(rows),total_cents=sum(int(r[2])*int(r[3]) for r in rows))
     need(got==intent,'medium independent reconciliation mismatch');obj(out/f'MEDIUM-{n}.json',dict(count=got['count'],total_cents=got['total_cents'],rows_sha=sha(rows),raw_bytes=len(blob),chunk=n))
    cases.append(('medium:'+str(size),medium))
  for name,fn in cases:
   first=counter
   try:
    fn();summary.append(dict(name=name,first=first,last=counter,pass_=True))
   except Exception as e:
    failures.append(dict(name=name,first=first,last=counter,error=str(e)));obj(out/'FIRST-FAILURE.json',failures[-1]);break
   obj(out/f'CASE-{len(summary):04d}.json',summary[-1])
  obj(out/'RESULT.json',dict(ok=not failures,stage=stage,completed=summary,failures=failures,planned=len(cases),paired_calls=counter,bootstrap_pairs=1,bootstrap_invocations=2))
  need(not failures,'matrix failed; retain first failure and ledger')

 finally:
  need(raw(CORE)=='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8','core bytes changed')
  with (out/'ACTUAL.sha256').open('x') as f:
   for q in sorted(out.iterdir()):
    if q.is_file() and q.name!='ACTUAL.sha256':f.write(raw(q)+'  '+q.name+'\n')
if __name__=='__main__':main()
