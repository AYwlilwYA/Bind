"""One ordinary read-only direct-context goal observer. No authority writer,
new GoalStore approval, inferred expectation, migration, or supplied trace."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,importlib.util,sys,stat
from experiments.object_view import need,sha,canon,Error
from standard_goal_workflow import raw
H=Path(__file__).resolve().parent
BOUNDED_READ_SHA='e05585b958830faa1058cb5a11661103db4839be6f389c95f9b6d6cab6e2a73b'
CONTEXT_SHA='e0091d8e3018e66575bdcc37e3e5843abb42d18d861efd899f2f354b451011be'
FIXED='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
LIFE_SHA='5a32a6adb8a234e262bd898be5766e84a3b25955bc7ffdf76fa5cf066289e010'
OUTLINE_SHA='2281e48a98bb41386515ca44c2decb76f11946c89b603242f33a7d08b8969661'
PROFILE='direct-parent-context'
ORIGIN='bind.standard-direct-context-origin-v1'
BINDING='bind.ordinary-goal-binding-v1'
HOST={'default_deny':True,'external_effects_transactional':False,'input_endpoint_configured':False,'output_endpoint_configured':False,'profiles':[],'scope':'all_checked_imports_exact_registry_signature'}
def components():
 for n,h in [('goal_direct_context.py',CONTEXT_SHA),('standard_local_closed_observed_flow.py',LIFE_SHA),('observed_alignment.py',OUTLINE_SHA)]:
  need(raw(H/n)==h,'E_ENGINE','exact original context observer component')
 import goal_direct_context as ctx
 import standard_local_closed_observed_flow as life
 import observed_alignment as outline
 for m,n,h in [(ctx,'goal_direct_context.py',CONTEXT_SHA),(life,'standard_local_closed_observed_flow.py',LIFE_SHA),(outline,'observed_alignment.py',OUTLINE_SHA)]:
  need(Path(m.__file__).resolve()==H/n and raw(H/n)==h,'E_ENGINE','exact imported context observer')
 return ctx,life,outline
def save(p,x):
 with p.open('xb')as f:f.write(canon(x))
 return p
def command(out,name,argv):
 need(shutil.disk_usage(out).free>=85*1024**2,'E_RESOURCE','bounded context evidence disk floor')
 save(out/(name+'.argv.json'),[str(z)for z in argv])
 try:
  p=subprocess.run([str(z)for z in argv],capture_output=True,timeout=120,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','TMPDIR':str(out)})
 except subprocess.TimeoutExpired as e:
  (out/(name+'.stdout')).write_bytes(e.stdout or b'');(out/(name+'.stderr')).write_bytes(e.stderr or b'');(out/(name+'.rc')).write_text('TIMEOUT\n');return None
 (out/(name+'.stdout')).write_bytes(p.stdout);(out/(name+'.stderr')).write_bytes(p.stderr);(out/(name+'.rc')).write_text(str(p.returncode)+'\n')
 need(len(p.stdout)+len(p.stderr)<=8*1024**2,'E_RESOURCE','bounded actual context evidence receipt')
 try:x=json.loads(p.stdout)
 except (ValueError,UnicodeError):return None
 return x if p.returncode==0 and not p.stderr and type(x)is dict and x.get('ok')is True else None
def typed_catalog(ws,snap,pin,out,ctx):
 g=snap['gate']
 need(sha(snap['source'])==pin['source_sha256']==g['program_sha'],'E_PIN','exact accepted canonical source')
 return detached_catalog(ws,snap['source'],g,pin['revision'],snap['relation_report']['identity_registry'],out,ctx)
def detached_catalog(ws,canonical,g,rev,registry,out,ctx):
 # Internal genuine original static verification; no candidate Pin created.
 out.mkdir(mode=0o700)
 engine=ws.impl.engine;engine.verify_pins();core=engine.core;need(raw(core)==engine.core_sha==FIXED,'E_ENGINE','exact original ordinary pure core')
 source=engine.lower(canonical);s=sha(source);h=g['checked']['checked_ir_sha256']
 need(s==g['transport_source_sha256'] and sha(canonical)==g['program_sha'],'E_PIN','exact canonical and derived source/Gate')
 sp=save(out/'transport.json',source)
 base=[sp,'--expect-source-sha',s,'--revision',rev]
 ck=command(out,'source-check',[core,'check',*base]);tr=command(out,'source-translate',[core,'translate',*base])
 need(ck==g['checked'] and tr is not None and sha(tr)==g['projection']['actual_translate_receipt_sha256'] and tr['checked_ir_sha256']==h and tr['source_sha256']==s and tr['resolved_graph_sha256']==ck['resolved_graph_sha256'],'E_PIN','actual exact original Gate static receipt differs')
 ir=tr['ir'];need(sha(ir)==h and ir['schema']==1,'E_SCOPE','exact checked plain ordinary schema1')
 ip=save(out/'checked-ir.json',ir)
 ic=command(out,'independent-check-ir',[core,'check-ir',ip,'--expect-ir-sha',h,'--revision',rev])
 need(ic is not None and ic['source_kind']=='checked_ir_only' and ic['checked_ir_raw_sha256']==ic['checked_ir_sha256']==ic['input_raw_sha256']==h and ic['source_sha256']is None and ic['entry']==ck['entry'] and ic['revision']==rev and ic['ports']==ck['ports'] and ic['returns']==ck['returns']and ic['exits']==ck['exits'] and ic['independent_transport_verified']is True,'E_PIN','actual independently checked exact IR differs')
 catalog=ctx.bind_catalog(None,{'source':canonical,'gate':g,'relation_report':{'identity_registry':registry}},ir);save(out/'catalog.json',catalog);engine.verify_pins()
 return {'catalog':catalog,'ir':ir,'sp':sp,'ip':ip,'s':s,'h':h,'core':core,'rev':rev,'check':ck,'resolved':ck['resolved_graph_sha256']}
def missing_direct_parent_witnesses(payload,case,catalog,r,acts,decode,missing,ctx,stream):
 # Pure private repair evidence. Only score_actual's already equal original
 # source/IR traces and complete validated lifecycle may reach this helper.
 # Never replace a missing approved occurrence in the alignment mapping.
 channels={z['id']:z['runtime_leaf']for z in payload['channels']}
 roots=[z for z in acts.values()if z['parent_context'] is None and z['definition']==payload['root_def_id']]
 if len(roots)!=1:return {}
 root=roots[0];rows=r.get('channels',{});out={};used=set()
 def match(a,site):
  return a['definition']==site['callee']and a.get('callsite')=={'definition':site['caller'],'path':site['source_path'],'pc':site['pc'],'kind':'call'}
 for cid,s in channels.items():
  row=rows.get(cid,{});want=case['observations'][cid]
  if row!={'status':'CONFLICT','reason':'exact complete channel occurrence count differs'}:continue
  if s['kind']!='activation_input'or s['ancestor_mode']!='direct_parent'or len(s['ancestor_chain'])<2 or len(want)!=1:continue
  chain=s['ancestor_chain'];site=s['site']
  if any(catalog['anchors'].get(q['node_id'])!=q for q in chain+[site]):continue
  a=root;path=[]
  for q in chain:
   xs=[z for z in acts.values()if z['parent_context']==a['context']and match(z,q)]
   if len(xs)!=1:break
   a=xs[0];path.append(a)
  if len(path)!=len(chain):continue
  expected=path[-1];common=path[-2]
  if expected['parent_context']!=common['context']or site['caller']!=expected['definition']:continue
  # Count ALL same exact static-site occurrences within the selected dynamic
  # grandparent scope BEFORE looking at input values. No cross-scope guessing.
  xs=[z for z in acts.values()if match(z,site)and z['parent_context']in acts and acts[z['parent_context']]['parent_context']==common['context']]
  if len(xs)!=1:continue
  event=xs[0];wrong=acts[event['parent_context']]
  if wrong['context']==expected['context']or wrong['definition']!=expected['definition']:continue
  siblings=[q for q in catalog['anchors'].values()if match(wrong,q)]
  if len(siblings)!=1 or siblings[0]['node_id']==chain[-1]['node_id']or siblings[0]['caller']!=common['definition']:continue
  # The positive missing proof requires zero occurrences under selected parent,
  # one other occurrence in the same independent dynamic ancestor scope.
  if any(z['parent_context']==expected['context']and match(z,site)for z in acts.values()):continue
  if event.get('inputs_complete')is not True or s['abi_name']not in event['inputs']:continue
  value=decode(event['inputs'][s['abi_name']])
  for field in s['value_path']:
   if type(value)is not dict or field not in value:value=missing;break
   value=value[field]
  if value is missing or not ctx.typed(value,s['value_type'])or canon(value)!=canon(want[0]['value']):continue
  if type(event['seq'])is not int or event['seq']<=0:continue
  # An event already aligned to another selected input is not an unmatched
  # displaced occurrence. Refuse duplicate witnesses instead of pairing.
  if event['context']in used or any(v.get('status')=='MATCH'and channels.get(k,{}).get('kind')=='activation_input'and v.get('context')==event['context']for k,v in rows.items()):return {}
  used.add(event['context'])
  out[cid]={'kind':'exact_missing_selected_parent_unique_sibling_occurrence','channel':cid,'expected_occurrence_id':want[0]['id'],'site_node_id':site['node_id'],'expected_parent_node_id':chain[-1]['node_id'],'actual_parent_node_id':siblings[0]['node_id'],'common_context':common['context'],'expected_parent_context':expected['context'],'actual_parent_context':wrong['context'],'actual_context':event['context'],'actual_seq':event['seq'],'typed_value_sha256':sha(value),'source_ir_stream_sha256':stream,'expected_selected_count':1,'actual_selected_count':0,'actual_same_scope_site_count':1}
 return out
def score_actual(t,out,args,policy_case,gate_case,payload,catalog,ctx,life,outline,limit,repair_evidence=False):
 out.mkdir(mode=0o700);ap=save(out/'args.json',args);entry=t['catalog']['root_def_id'];xs=[];trs=[]
 for kind,f,key,d in [('source',t['sp'],'--expect-source-sha',t['s']),('ir',t['ip'],'--expect-ir-sha',t['h'])]:
  x=command(out,kind,[t['core'],'run'if kind=='source'else'run-ir',f,key,d,'--entry',entry,'--args-file',ap,'--revision',t['rev'],'--budget','15000000','--trace-limit',limit])
  if x is None:return {'status':'UNKNOWN','reason':'original actual '+kind+' execution refused; raw preserved','actual_source_ir_agreement':False,'complete_validated_lifecycle':False,'all_selected_context_relations_resolved':False}
  expected={'ok':True,'status':'returned','reason':'value','mode':'interpreted','requested_mode':'interpreted','entry':entry,'revision':t['rev'],'revision_scope':'caller_runtime_label_not_store_authority','type_params':[],'exits':['value'],'ports':t['check']['ports'],'returns':t['check']['returns'],'effect_mask':0,'may_pause':False,'requires_atomic':False,'checked_ir_sha256':t['h'],'checked_ir_serializable':True,'independent_transport_verified':True,'identity_profile':'bind-canonical-json-v1','host_admission':HOST}
  ids={'source_kind':'bundle_source','source_schema':'bind-bundle-v1','input_schema':'bind-bundle-v1','admission_profile':'source_checked_then_independently_verified_ir','input_raw_sha256':t['s'],'source_sha256':t['s'],'resolved_graph_sha256':t['resolved'],'checked_ir_raw_sha256':None}if kind=='source'else{'source_kind':'checked_ir_only','input_schema':1,'input_raw_sha256':t['h'],'checked_ir_raw_sha256':t['h'],'source_sha256':None,'source_schema':None,'resolved_graph_sha256':None}
  need(all(k in x and canon(x[k])==canon(v)for k,v in (expected|ids).items())and type(x['steps'])is int and 0<x['steps']<=15000000 and type(x['peak_frames'])is int and (kind=='source'or x.get('admission_profile')is None),'E_EVIDENCE','exact original actual runtime identity or resource')
  need(canon(x['value'])==canon(policy_case['expected']) and x['steps']==gate_case['actual']['steps'] and x['peak_frames']==gate_case['actual']['peak_frames'],'E_EVIDENCE','actual current accepted Gate value/ticks/frames changed')
  if kind=='source':need(canon({k:v for k,v in x.items()if k!='trace'})==canon(gate_case['actual']),'E_EVIDENCE','full actual original stored Gate source receipt differs')
  tr=x.get('trace')
  if type(tr)is not dict or type(tr.get('program'))is not dict:return {'status':'UNKNOWN','reason':'original actual trace unavailable','actual_source_ir_agreement':False,'complete_validated_lifecycle':False,'all_selected_context_relations_resolved':False}
  keys=('identity_profile','source_kind','source_schema','source_sha256','resolved_graph_sha256','checked_ir_sha256','checked_ir_raw_sha256','revision','revision_scope','entry')
  need(tr['program']=={k:x[k]for k in keys if k in x},'E_PIN','exact program trace provenance')
  xs.append(x);trs.append(tr)
 diff={'admission_profile','checked_ir_raw_sha256','input_raw_sha256','input_schema','resolved_graph_sha256','source_kind','source_schema','source_sha256','trace'}
 need(canon({k:v for k,v in xs[0].items()if k not in diff})==canon({k:v for k,v in xs[1].items()if k not in diff})and canon({k:v for k,v in trs[0].items()if k!='program'})==canon({k:v for k,v in trs[1].items()if k!='program'}),'E_EVIDENCE','actual original source/independent IR execution or trace differs')
 inp={'fns':{f['id']:f for f in t['ir']['functions']}}
 a=life.lifecycle(inp,xs[0],limit,t['rev'],t['h'],entry);b=life.lifecycle(inp,xs[1],limit,t['rev'],t['h'],entry)
 if a is None or b is None:return {'status':'UNKNOWN','reason':'original lifecycle incomplete','actual_source_ir_agreement':True,'actual_steps':xs[0]['steps'],'complete_validated_lifecycle':False,'all_selected_context_relations_resolved':False}
 need(a==b,'E_EVIDENCE','actual validated lifecycle differs')
 roots=[z for z in a[0].values()if z['parent_context']is None]
 if len(roots)!=1 or roots[0].get('inputs_complete')is not True or set(roots[0]['inputs'])!=set(args):
  return {'status':'UNKNOWN','reason':'incomplete exact actual root arguments','actual_source_ir_agreement':True,'complete_validated_lifecycle':True,'all_selected_context_relations_resolved':False}
 vals={k:outline.decoded_outline(roots[0]['inputs'][k])for k in args}
 if any(z is outline.MISSING for z in vals.values()):return {'status':'UNKNOWN','reason':'root argument projection incomplete','actual_source_ir_agreement':True,'complete_validated_lifecycle':True,'all_selected_context_relations_resolved':False}
 need(canon(vals)==canon(args),'E_EVIDENCE','actual root typed arguments differ from exact approved selected case')
 r=ctx.align_validated_lifecycle(payload,catalog,args,*a,outline.decoded_outline,outline.MISSING,sha({k:v for k,v in trs[0].items()if k!='program'}))
 rel=r.get('relations',[])
 selected=[c for c in payload['cases']if c['input_sha256']==sha(args)]
 need(len(selected)==1,'E_PIN','exact selected independent target case')
 if repair_evidence is True:
  w=missing_direct_parent_witnesses(payload,selected[0],catalog,r,a[0],outline.decoded_outline,outline.MISSING,ctx,sha({k:v for k,v in trs[0].items()if k!='program'}))
  if w:r={**r,'missing_context_repair_witnesses':w}
 count=len(selected[0]['edges']);resolved=sum(x.get('status')in ('MATCH','CONFLICT')for x in rel)
 need(resolved<=len(rel)<=count,'E_EVIDENCE','bounded selected context relation projection')
 return {**r,'actual_source_ir_agreement':True,'actual_steps':xs[0]['steps'],'actual_trace_events':len(trs[0]['events']),'complete_validated_lifecycle':True,'selected_context_relation_count':count,'resolved_context_relation_count':resolved,'all_selected_context_relations_resolved':count>0 and len(rel)==count==resolved,'actual_result':xs[0]['value'],'original_case_value_verified':True,'approved_goal_only_not_implementation_approval':True}
def exact(x,keys):need(type(x)is dict and set(x)==set(keys),'E_INPUT','exact context workflow request')
def logical_goal_read(guard,wizard,cli,s,args):
 goal_guard(s['path'],[s]);guard.same(s)
 try:v=wizard.goal_call(cli,args)
 except BaseException as first:
  try:goal_guard(s['path'],[s]);guard.same(s)
  except BaseException as later:raise first from later
  raise
 goal_guard(s['path'],[s]);guard.same(s);return v
def goal_head(guard,wizard,cli,s):
 return logical_goal_read(guard,wizard,cli,s,['view','--store',s['path'],'--head'])
def approved(guard,wizard,cli,s,ref):
 h=goal_head(guard,wizard,cli,s)
 v=logical_goal_read(guard,wizard,cli,s,['view','--store',s['path'],'--approved','--revision',ref['approved_revision'],'--leaf-profile'])
 need(h==v['pin']==ref and sha(v['object'])==ref['approved_sha256'],'E_PIN','exact current original independent approved goal')
 return v
def old_shape_validate(doc,ctx):
 # Original validator only, never opens GoalStore.
 import goal_operations as go
 need(raw(go.AUTH)==go.AUTH_SHA,'E_ENGINE','exact original GoalStore structure validator')
 spec=importlib.util.spec_from_file_location('_direct_context_validate_only',go.AUTH);m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
 ctx.install(m.validate)(doc)
def current_gate(ws,snap,policy,pin):
 import standard_ordinary_goal_scope as ordinary
 need(ordinary.allowed(ws.c)==ordinary.GRAPH,'E_SCOPE','ordinary exact GraphMove only');ordinary.verify(ws,snap)
 g=snap['gate'];cases=ws.impl.policy.doc['cases']
 need(sha(policy['doc'])==g['spec_sha']==ws.impl.policy.hash==snap['approved_spec_sha'] and g['status']=='tested' and 1<=len(cases)==len(g['cases'])<=8,'E_PIN','exact complete original stored Gate catalogue')
 rows={}
 ck=g['checked']
 need(ck['ok']is True and ck['status']=='checked' and ck['source_kind']=='bundle_source' and ck['source_sha256']==ck['input_raw_sha256']==g['transport_source_sha256'] and ck['revision']==pin['revision'] and ck['checked_ir_serializable']is True and ck['independent_transport_verified']is True and ck['effect_mask']==0 and ck['may_pause']is False and ck['requires_atomic']is False,'E_PIN','exact original stored checked Gate identity')
 for p,r in zip(cases,g['cases']):
  exact(r,('id','entry','args_sha256','expected_sha256','actual_sha256','actual'))
  a=r['actual']
  need(type(a)is dict and set(a)==set(ck)|{'host_admission','peak_frames','reason','value','value_encoding'} and all(canon(a[k])==canon(x)for k,x in ck.items()if k not in ('status','steps')) and a['status']=='returned'and a['reason']=='value'and a['host_admission']==HOST and a['value_encoding']=='typed_inspection_v1 (fixed integer explicit bits; heap refs are inspection only)' and type(a['steps'])is int and 0<a['steps']<=15000000 and type(a['peak_frames'])is int and a['peak_frames']>0,'E_PIN','exact complete stored actual source receipt/provenance/resources')
  need(p['id'] not in rows and p['id']==r['id'] and p['entry']==r['entry']==a['entry'] and sha(p['args'])==r['args_sha256'] and sha(p['expected'])==r['expected_sha256']==r['actual_sha256']==sha(a['value']) and canon(p['expected'])==canon(a['value']),'E_PIN','exact ordered original independent Gate value digest')
  rows[p['id']]=(p,r)
 need({p['entry']for p,r in rows.values()}=={g['checked']['entry']},'E_SCOPE','one exact originally approved checked ordinary root')
 return rows
def external(path):
 p=Path(path).absolute()
 try:resolved=p.resolve();st=p.stat(follow_symlinks=False)
 except (OSError,RuntimeError)as e:raise Error('E_INPUT','explicit external context input unavailable')from e
 need(resolved==p and not p.is_relative_to(H.parent),'E_INPUT','normalized external ordinary context input outside sealed toolkit')
 need(stat.S_ISREG(st.st_mode)and st.st_nlink==1,'E_INPUT','external context file must be regular, non-aliased single link')
 return p
def distinct_external(refs):
 ids=set()
 for ref in refs:
  p=external(ref['path']);st=p.stat(follow_symlinks=False);key=(st.st_dev,st.st_ino)
  need(key not in ids,'E_INPUT','distinct external context files, no hardlink or path aliases')
  ids.add(key)
def sidecar_guard(path,refs,goal=False):
 # lstat each exact potential sidecar before SQLite can touch it. No
 # recovery, checkpoint, unlink, relink, chmod, or hostile-race claim.
 p=external(path);parent=p.parent
 need(parent.resolve()==parent and not parent.is_relative_to(H.parent),'E_INPUT','external SQLite sidecar parent required')
 keys=set()
 for q in [p,*[external(r['path'])for r in refs]]:
  st=q.stat(follow_symlinks=False);keys.add((st.st_dev,st.st_ino))
 for suffix in ('-wal','-shm','-journal'):
  q=Path(str(p)+suffix)
  try:st=q.lstat()
  except FileNotFoundError:continue
  except OSError as e:raise Error('E_STALE','SQLite sidecar cannot be safely checked')from e
  key=(st.st_dev,st.st_ino)
  need(not goal,'E_STALE','independent DELETE-mode GoalStore requires no WAL/SHM/journal before and after logical read')
  need(suffix!='-journal'and stat.S_ISREG(st.st_mode)and st.st_nlink==1 and q.parent==parent and q.resolve()==q and key not in keys,'E_STALE','program sidecar must be regular external uniquely linked and distinct from every protected reference')
  need(suffix!='-wal'or st.st_size==0,'E_STALE','nonempty authoritative WAL refused')
  need(suffix!='-shm'or (st.st_size<=64*1024 and st.st_blocks*512<=64*1024),'E_RESOURCE','bounded SQLite synchronization SHM')
  keys.add(key)
def goal_guard(path,refs):
 p=external(path);sidecar_guard(p,refs,True)
 # Original GoalStore.create uses the rollback journal mode. Require the
 # SQLite file header version for rollback-journal reads/writes, not WAL.
 try:
  fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
  with os.fdopen(fd,'rb')as f:
   st=os.fstat(f.fileno());header=f.read(100);st2=os.fstat(f.fileno())
  end=p.stat(follow_symlinks=False)
 except OSError as e:raise Error('E_INPUT','cannot read bounded GoalStore journal-mode header')from e
 need(stat.S_ISREG(st.st_mode)and st.st_nlink==st2.st_nlink==end.st_nlink==1 and (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)==(st2.st_dev,st2.st_ino,st2.st_size,st2.st_mtime_ns,st2.st_ctime_ns)==(end.st_dev,end.st_ino,end.st_size,end.st_mtime_ns,end.st_ctime_ns) and len(header)==100 and header[:16]==b'SQLite format 3\x00'and header[18:20]==b'\x01\x01','E_STALE','checkpointed rollback-journal GoalStore required')
 sidecar_guard(p,refs,True)
def capture_goal(guard,path):
 p=external(path);goal_guard(p,[])
 x=guard.capture_store(p);goal_guard(p,[x]);guard.same(x);return x
def all_sidecars(path,refs):
 distinct_external(refs)
 sidecar_guard(path,refs)
 for x in refs:
  if 'sqlite_stamp'in x:goal_guard(x['path'],refs)
def close_program(ws,path,refs):
 # Always close this read-only connection even after an unexpected check
 # failure. Preserve first exception and never manually touch sidecars.
 err=None
 try:all_sidecars(path,refs)
 except BaseException as e:err=e
 try:ws.close()
 except BaseException as e:
  if err is None:err=e
 try:all_sidecars(path,refs)
 except BaseException as e:
  if err is None:err=e
 if err is not None:raise err
def bounded_reader():
 p=H/'standard_ordinary_flow_query.py'
 need(raw(p)==BOUNDED_READ_SHA,'E_ENGINE','exact bounded original current read helper')
 import standard_ordinary_flow_query as bounded
 need(Path(bounded.__file__).resolve()==p and raw(p)==BOUNDED_READ_SHA,'E_ENGINE','exact imported bounded read helper')
 return bounded

def preflight(a,exact_config,read_json,guard,refs):
 w=guard.capture_input(external(a.workspace));p=guard.capture_input(external(a.pin));guard.pin_shape(p['doc']);cfg=exact_config(w['path'])
 need(cfg.get('edit_profile')=='standard-0.1-workbench-direct-graph-move' and p['doc']==read_json(p['path']),'E_SCOPE','exact ordinary GraphMove current Pin only')
 for field in ('database','policy','core'):
  # exact_config normalizes paths; independently refuse caller aliases
  # in the raw captured locator rather than trusting only the result.
  named=(w['path'].parent/w['doc'][field]).absolute()
  need(named.resolve()==named and named==cfg[field],'E_INPUT','normalized original locator path, no aliases')
 need(cfg['core']==H.parent/'bind-v37-flow-fix/bind-core-flow-fix','E_SCOPE','exact current sealed ordinary core locator')
 # Bound external primary + synchronization metadata before original constructor.
 dp=external(cfg['database']); protected={(q['identity'][0],q['identity'][1])for q in [w,p,*refs]}
 bounded=bounded_reader();bounded.stamp(dp,64*1024**2);bounded.sidecar_state(dp,protected|{(dp.stat().st_dev,dp.stat().st_ino)})
 policy=guard.capture(external(cfg['policy']),4*1024**2);db=guard.capture(dp,64*1024**2,False)
 all_sidecars(cfg['database'],[w,p,policy,db,*refs])
 stamp=guard.sqlite_stamp(cfg['database']);need(stamp[0]==db['identity'] and stamp[2]is None and (stamp[1]is None or stamp[1][2]==0),'E_STALE','checkpointed quiescent program main/empty WAL only')
 for q in [w,p,policy,db,*refs]:guard.same(q)
 op=None
 if a.output is not None:
  q=Path(a.output).absolute()
  need(q.resolve()==q and q.parent.resolve()==q.parent and q.parent.is_dir() and not os.path.lexists(q),'E_OUTPUT','exact normalized absent external context output')
  protected={H.parent,*[x['path'].parent for x in [w,p,policy,db,*refs]]}
  need(all(not q.is_relative_to(x)for x in protected),'E_OUTPUT','output must be outside sealed toolkit and protected authority/input directories')
  st=q.parent.stat(follow_symlinks=False);need(stat.S_ISDIR(st.st_mode),'E_OUTPUT','exact regular output parent')
  op={'path':q,'parent_identity':guard.identity(st),'protected':protected}
 return {'w':w,'p':p,'cfg':cfg,'policy':policy,'db':db,'stamp':stamp,'output':op}
def create_output(pre,guard):
 o=pre['output'];q=o['path']
 need(q.resolve()==q and q.parent.resolve()==q.parent and guard.identity(q.parent.stat(follow_symlinks=False))==o['parent_identity']and all(not q.is_relative_to(x)for x in o['protected'])and not os.path.lexists(q),'E_OUTPUT','exact prevalidated external output parent changed')
 return q,guard.new_output(q)
def begin(pre,Workspace,exact_config,guard,refs):
 w,p,cfg,policy,db,stamp=[pre[k]for k in ('w','p','cfg','policy','db','stamp')]
 allrefs=[w,p,policy,db,*refs]
 all_sidecars(cfg['database'],allrefs)
 for q in allrefs:guard.same(q)
 need(exact_config(w['path'])==cfg and guard.sqlite_stamp(cfg['database'])==stamp,'E_STALE','exact original inputs changed after output preflight')
 all_sidecars(cfg['database'],allrefs)
 try:ws=Workspace(cfg,write=False,local_query_current=True)
 except BaseException as first:
  try:all_sidecars(cfg['database'],allrefs)
  except BaseException as later:raise first from later
  raise
 try:
  all_sidecars(cfg['database'],allrefs)
  bounded=bounded_reader();snap,dvrow=bounded.read_current(ws,p['doc'],cfg['approved_spec_sha256']);dv=dvrow[0];rows=current_gate(ws,snap,policy,p['doc'])
  all_sidecars(cfg['database'],allrefs)
  st=guard.sqlite_stamp(cfg['database']);need(st[0]==stamp[0] and st[2]is None and (st[1]is None or st[1][2]==0),'E_STALE','original read-only main/authoritative WAL changed')
  return {'w':w,'p':p,'cfg':cfg,'policy':policy,'db':db,'ws':ws,'snap':snap,'rows':rows,'pin':p['doc'],'dv':dv,'stamp_before':stamp,'stamp_open':st}
 except BaseException as first:
  try:close_program(ws,cfg['database'],allrefs)
  except BaseException as later:raise first from later
  raise
def finish(v,refs,guard,exact_config):
 ws=v['ws'];cfg=v['cfg'];allrefs=[v['w'],v['p'],v['policy'],v['db'],*refs]
 all_sidecars(cfg['database'],allrefs)
 for q in allrefs:guard.same(q)
 current,dvrow=bounded_reader().read_current(ws,v['pin'],cfg['approved_spec_sha256'])
 need(exact_config(v['w']['path'])==cfg and guard.sqlite_stamp(cfg['database'])==v['stamp_open'] and dvrow==(v['dv'],) and current==v['snap'],'E_STALE','exact current original authority changed')
 all_sidecars(cfg['database'],allrefs)
 for q in allrefs:guard.same(q)
 need(ws.impl.db.execute('PRAGMA data_version').fetchone()[0]==v['dv'] and guard.sqlite_stamp(cfg['database'])==v['stamp_open'],'E_STALE','program changed before result')
 all_sidecars(cfg['database'],allrefs)
def closed_check(v,refs,guard):
 allrefs=[v['w'],v['p'],v['policy'],v['db'],*refs]
 close_program(v['ws'],v['cfg']['database'],allrefs)
 for q in allrefs:guard.same(q)
 all_sidecars(v['cfg']['database'],allrefs)
 st=guard.sqlite_stamp(v['cfg']['database'])
 need(st[0]==v['stamp_before'][0] and st[2]is None and (st[1]is None or st[1][2]==0),'E_STALE','program main or authoritative WAL changed after close')
 return {'program_main_raw_sha256':v['db']['sha'],'wal_before':v['stamp_before'][1]is not None,'wal_after':st[1]is not None,'goal_store_rollback_header_sidecars_absent_at_checks':True,'program_sidecar_regular_unique_lstat_at_checks':True,'scope':'trusted local quiescent read; original readonly SQLite may create empty WAL/SHM synchronization metadata, no checkpoint/removal; sampled boundary checks, not continuous absence or cross-DB atomicity'}
def wizard_invoke(a,Workspace,exact_config,read_json,cli):
 import standard_ordinary_goal_diagnose as guard
 import standard_goal_wizard as wizard
 ctx,_,_=components()
 need(a.action in ('catalog','preview')and a.output is not None and not a.allow_draft_save and a.preview_sha256 is None and a.origin_preview is None and a.origin_preview_sha256 is None and a.port==0,'E_SCOPE','context wizard only static catalog or whole document origin preview; use original goal draft/approve explicitly')
 need((a.action=='preview')==(a.request is not None and a.request_sha256 is not None),'E_INPUT','explicit exact whole independent context draft only for preview')
 if a.action=='catalog':need(a.request is None and a.request_sha256 is None,'E_INPUT','catalog has no target')
 store=capture_goal(guard,a.store);refs=[store];request=None
 if a.action=='preview':
  request=guard.capture_input(external(a.request));refs.append(request);need(request['sha']==a.request_sha256,'E_PIN','exact whole independently authored target bytes')
 pre=preflight(a,exact_config,read_json,guard,refs)
 head=goal_head(guard,wizard,cli,store)
 v=begin(pre,Workspace,exact_config,guard,refs)
 try:
  out,outid=create_output(pre,guard)
  t=typed_catalog(v['ws'],v['snap'],v['pin'],out/'checked',ctx);catalog=t['catalog']
  signed=ctx.origin_identity(v['snap'],catalog);need(signed['program']==v['pin'],'E_PIN','exact verified current program origin identity')
  if a.action=='catalog':report={'ok':True,'profile':PROFILE,'program':v['pin'],'goal_head':head,'catalog':catalog,'catalog_sha256':sha(catalog),'required_signed_origin':signed,'execution_performed':False,'approval_granted':False}
  else:
   doc=request['doc'];old_shape_validate(doc,ctx);need(doc['id']==head['target_id'],'E_PIN','independent goal target identity')
   need(ctx.signed_origin(doc)==signed,'E_PIN','whole independent target explicitly includes exact current origin before approval')
   checked=ctx.bind_catalog(doc,v['snap'],t['ir']);need({k:x for k,x in checked.items()if k!='document_sha256'}==catalog,'E_PIN','exact same static checked catalog')
   if head['approved_revision']>0:
    prior=approved(guard,wizard,cli,store,head)
    need(ctx.marker(prior['payload'])and ctx.signed_origin(prior['payload'])==signed,'E_SCOPE','existing context GoalStore fixed signed origin only; no migration')
   report={'ok':True,'schema':ORIGIN,'profile':PROFILE,'program':v['pin'],'goal_head':head,'original_policy_sha256':v['snap']['approved_spec_sha'],'catalog':catalog,'catalog_sha256':sha(catalog),'document':doc,'document_sha256':sha(doc),'signed_origin':signed,'request_raw_sha256':request['sha'],'status':'VALIDATED_UNAPPROVED_TARGET','execution_performed':False,'approval_granted':False}
   report['preview_sha256']=sha(report)
  need(len(canon(report))+1<=128*1024,'E_RESOURCE','complete serialized context catalog/origin preview exceeds later capture bound')
  if a.action=='preview':
   suggested=save(out/'explicit-approval-scope.json',{'scope':'direct-context-origin:'+report['preview_sha256'],'preview_sha256':report['preview_sha256'],'approval_granted':False})
   refs.append(guard.capture_input(suggested))
  need(goal_head(guard,wizard,cli,store)==head,'E_STALE','current independent goal changed')
  refs.extend(guard.evidence_tree(out/'checked'))
  finish(v,refs,guard,exact_config)
 except BaseException as first:
  try:close_program(v['ws'],v['cfg']['database'],[v['w'],v['p'],v['policy'],v['db'],*refs])
  except BaseException as later:raise first from later
  raise
 sync=closed_check(v,refs,guard);need(guard.output_identity(out)==outid,'E_STALE','output changed')
 save(out/'readonly-scope.json',sync)
 save(out/('origin-preview.json'if a.action=='preview'else'catalog-receipt.json'),report)
 return report,0
def diagnose_invoke(a,Workspace,exact_config,read_json,cli,state_page):
 import standard_ordinary_goal_diagnose as guard
 import standard_goal_wizard as wizard
 ctx,life,outline=components()
 need(a.action in ('catalog','analyze','repair')and (a.repair_request is not None)==(a.action=='repair') and a.branch_domain is None and a.execute_coverage is False and a.coverage_searches is None and a.independent_goal_catalog is None and a.seed is None and a.max_witnesses==4 and 1<=a.trace_limit<=16384,'E_SCOPE','direct-context ordinary catalog/analyze/explicit finite repair; no prediction/coverage')
 need((a.action in ('analyze','repair'))==(a.output is not None)and (1<=len(a.case)<=8 and len(set(a.case))==len(a.case)and a.offset==0 if a.action=='analyze'else not a.case)and (a.action!='repair'or a.offset==0),'E_INPUT','explicit bounded original case list or separate repair request')
 b=guard.capture_input(external(a.goal_binding));k=b['doc'];exact(k,('schema','profile','store','approved_receipt','origin_preview'))
 need(k['schema']==BINDING and k['profile']==PROFILE and all(type(k[z])is str for z in ('store','approved_receipt','origin_preview')),'E_INPUT','exact independent context binding')
 store=capture_goal(guard,k['store']);receipt=guard.capture(external(k['approved_receipt']));origin=guard.capture(external(k['origin_preview']));refs=[b,store,receipt,origin]
 request=guard.capture(external(a.repair_request))if a.action=='repair'else None
 if request is not None:refs.append(request)
 q=receipt['doc'];need(type(q)is dict and q.get('ok')is True and q.get('goal_operation')=='approve'and type(q.get('value'))is dict,'E_PIN','existing explicit original approval receipt')
 ref=q['value'];need(type(ref.get('approved_revision'))is int and ref['approved_revision']>0,'E_PIN','exact approved target reference')
 pre=preflight(a,exact_config,read_json,guard,refs)
 v=begin(pre,Workspace,exact_config,guard,refs);out=None
 try:
  ap=approved(guard,wizard,cli,store,ref);doc=ap['payload'];old_shape_validate(doc,ctx);o=origin['doc']
  need(type(o)is dict and o.get('ok')is True and o.get('schema')==ORIGIN and o.get('profile')==PROFILE and o.get('status')=='VALIDATED_UNAPPROVED_TARGET'and o.get('execution_performed')is False and o.get('approval_granted')is False and o.get('preview_sha256')==sha({k:x for k,x in o.items()if k!='preview_sha256'})and o.get('program')==v['pin']and o.get('original_policy_sha256')==v['snap']['approved_spec_sha']and o.get('document')==doc and o.get('document_sha256')==sha(doc)and o.get('catalog_sha256')==sha(o['catalog']),'E_PIN','exact current reviewed target origin (no migration)')
  draftpin=ap['receipt']['authorization']['draft_pin'];head=o['goal_head']
  need(head['store_id']==ref['store_id']==draftpin['store_id'] and head['target_id']==ref['target_id']==doc['id']==draftpin['target_id'] and head['approved_revision']==draftpin['base_approved_revision']and head['approved_sha256']==draftpin['base_approved_sha256'] and ref['approved_revision']==head['approved_revision']+1 and draftpin['draft_sha256']==sha(doc)and o['catalog']['checked_ir_sha256']==v['snap']['gate']['checked']['checked_ir_sha256']and o['catalog']['root_def_id']==doc['root_def_id']==v['snap']['gate']['checked']['entry'] and o['catalog']['source_sha256']==v['pin']['source_sha256'],'E_PIN','exact original authorized target/parent/current checked origin')
  signed=ctx.origin_identity(v['snap'],o['catalog'])
  scope='direct-context-origin:'+o['preview_sha256']
  need(ap['receipt']['authorization']['scope']==scope==ap['object']['authority']['scope'],'E_APPROVAL','original signed explicit approval scope binds the exact reviewed preview digest')
  need(signed['program']==v['pin'] and ctx.signed_origin(doc)==signed==o['signed_origin'] and ctx.signed_origin(ap['object'])==signed,'E_PIN','independent signed original payload and approved projection bind exact current program/IR/catalog/root; no recreated different origin')
  matched={i:[c for c in doc['cases']if c['input_sha256']==sha(p['args'])]for i,(p,g)in v['rows'].items()}
  rows=[{'id':i,'entry':p['entry'],'input_sha256':sha(p['args']),'target_status':'EXACT_UNIQUE_INPUT'if len(matched[i])==1 else'UNKNOWN'}for i,(p,g)in v['rows'].items()]
  report={'ok':True,'schema':'bind.standard-goal-diagnose-v1','route':'ORDINARY_DIRECT_CONTEXT_GOAL','program':v['pin'],'approved_goal':ref,'original_policy_sha256':v['snap']['approved_spec_sha'],'original_gate_receipt_case_count':len(rows),'stored_gate_canonical_sha256':sha(v['snap']['gate']),'signed_context_origin':signed,'whole_gate_reexecuted':False,'approval_granted':False,'publication':'NOT_PUBLISHED','prediction':{'status':'NOT_SUPPORTED'},'repair':{'status':'NOT_REQUESTED','proposal':None}}
  if a.action=='catalog':report.update(status='CATALOG_READY',cases=state_page(rows,a),observed={'status':'NOT_EXECUTED','actual_cases':0},independent_target={'status':'APPROVED_REFERENCE_VERIFIED_STATIC_REPLAY_NOT_YET_RUN'})
  elif a.action=='repair':
   path=H/'standard_direct_context_repair.py';need(raw(path)=='c50e15c8bb01a256dfb987430d1d218a7916feda8c1afdf80af6ec4c7cb02442','E_ENGINE','exact context detached repair component')
   import standard_direct_context_repair as repair
   need(Path(repair.__file__).resolve()==path and raw(path)=='c50e15c8bb01a256dfb987430d1d218a7916feda8c1afdf80af6ec4c7cb02442','E_ENGINE','exact imported context detached repair component')
   out,outid=create_output(pre,guard)
   r=repair.run(v,doc,o,ref,request,out,ctx,life,outline,a.trace_limit,typed_catalog,detached_catalog,score_actual,save)
   # Explicitly bounded retained output (not a hard disk cap). Capture every
   # regular output file once; original protected paths and final watch apply.
   repair.evidence_guard(out)
   for q in sorted(out.rglob('*')):
    if q.is_file():refs.append(guard.capture_input(q,4*1024**2,False))
   report.update(status=r['status'],repair=r,whole_original_gate_reexecuted=r['whole_original_gate_reexecuted'],observed={'status':'FINITE_DETACHED_REPAIR_COMPARISON','actual_cases':sum(x.get('actual_source_ir_agreement') is True for x in r.get('current_cases',[]))},independent_target={'status':'ORIGINAL_SIGNED_REFERENCE_ONLY_CANDIDATE_NOT_APPROVED'})
  elif len(a.case)>1:
   need(all(i in v['rows']for i in a.case),'E_INPUT','exact original approved case IDs');out,outid=create_output(pre,guard);items=[]
   if any(len(matched[i])!=1 for i in a.case):
    items=[{'id':i,'status':'UNKNOWN','reason':'non-unique independent selected input; batch not executed'}for i in a.case]
   else:
    t=typed_catalog(v['ws'],v['snap'],v['pin'],out/'checked',ctx);need(t['catalog']==o['catalog'],'E_STALE','actual current static catalog differs from exact reviewed origin')
    bound=ctx.bind_catalog(doc,v['snap'],t['ir']);refs.extend(guard.evidence_tree(out/'checked'))
    for j,i in enumerate(a.case):
     p,g=v['rows'][i];q=out/('case-%02d'%j);q.mkdir();r=score_actual(t,q/'actual',p['args'],p,g,doc,bound,ctx,life,outline,a.trace_limit);rp=save(q/'alignment.json',r);refs.extend(guard.evidence_tree(q))
     items.append({'id':i,'status':r['status'],'actual_source_ir_agreement':r.get('actual_source_ir_agreement',False),'complete_validated_lifecycle':r.get('complete_validated_lifecycle',False),'selected_context_relation_count':r.get('selected_context_relation_count'),'resolved_context_relation_count':r.get('resolved_context_relation_count'),'alignment_file':str(rp.relative_to(out)),'alignment_sha256':raw(rp)})
   counts={k:sum(x['status']==k for x in items)for k in ('MATCH','CONFLICT','UNKNOWN')}
   report.update(status='UNKNOWN'if counts['UNKNOWN']else'CONFLICT'if counts['CONFLICT']else'MATCH',case_rows=items,observed={'status':'FINITE_SELECTED_CONTEXT_OBSERVATION','actual_cases':sum(x.get('actual_source_ir_agreement') is True for x in items)},independent_target={'status':'FINITE_SELECTED_CONTEXT_COMPARISON','counts':counts})
  else:
   i=a.case[0];need(i in v['rows'],'E_INPUT','exact original approved case ID');out,outid=create_output(pre,guard)
   if len(matched[i])!=1:report.update(status='UNKNOWN',observed={'status':'NOT_EXECUTED','actual_cases':0},independent_target={'status':'UNKNOWN','reason':'no unique independently approved selected input'})
   else:
    t=typed_catalog(v['ws'],v['snap'],v['pin'],out/'checked',ctx);need(t['catalog']==o['catalog'],'E_STALE','actual current static catalog differs from exact reviewed origin')
    bound=ctx.bind_catalog(doc,v['snap'],t['ir']);p,g=v['rows'][i]
    r=score_actual(t,out/'actual',p['args'],p,g,doc,bound,ctx,life,outline,a.trace_limit);save(out/'alignment.json',r)
    refs.extend(guard.evidence_tree(out/'checked'));refs.extend(guard.evidence_tree(out/'actual'));refs.append(guard.capture_input(out/'alignment.json',4*1024**2))
    report.update(status=r['status'],observed={'status':'ACTUAL_SOURCE_IR_AGREEMENT'if r.get('actual_source_ir_agreement')else'UNKNOWN','actual_cases':1 if r.get('actual_source_ir_agreement')else 0},independent_target={'status':r['status'],'case_id':matched[i][0]['id'],'alignment':r},actual_report={'path':'alignment.json','sha256':raw(out/'alignment.json')})
  need(approved(guard,wizard,cli,store,ref)==ap,'E_STALE','exact current independent approval changed')
  finish(v,refs,guard,exact_config)
 except BaseException as first:
  try:close_program(v['ws'],v['cfg']['database'],[v['w'],v['p'],v['policy'],v['db'],*refs])
  except BaseException as later:raise first from later
  raise
 report['readonly_scope']=closed_check(v,refs,guard)
 if out is not None:
  need(guard.output_identity(out)==outid,'E_STALE','context output changed')
  save(out/'diagnostic.json',report)
 return report,0
