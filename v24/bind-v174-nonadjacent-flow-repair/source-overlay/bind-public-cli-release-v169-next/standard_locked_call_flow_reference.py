"""Exact locked current multi-module call/return flow, separately supplied reference.
No target approval, graph edit, provider/host grant or inferred typed payload.
"""
import hashlib,json,os,stat,math
from pathlib import Path
from experiments.object_view import need,sha,canon,Error
from standard_goal_workflow import raw,save,read,prior
SCHEMA='bind.standard-locked-call-flow-reference-v1'
CAP=128*1024
CORE='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
PROFILE='standard-0.1-workbench-direct-large-locked'
H=Path(__file__).resolve().parent
# Exact lower-level guards copied from V162 ordinary flow and goal facade.
# No dependency on either higher-level dispatcher and no alternative authority.
CAPS=(4*1024*1024,16*1024*1024)
def stamp(path,cap):
 p=Path(path);need(p.is_absolute() and p.resolve()==p,'E_INPUT','canonical regular external authority path required')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_size<=cap and a.st_blocks*512<=cap,'E_RESOURCE','bounded independent regular authority file required')
  h=hashlib.sha256();n=0
  while True:
   b=os.read(fd,1024*1024)
   if not b:break
   n+=len(b);need(n<=cap,'E_RESOURCE','authority size changed');h.update(b)
  ident=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink)
  need(n==a.st_size and ident(a)==ident(os.fstat(fd))==ident(p.stat(follow_symlinks=False)),'E_STALE','authority changed during read')
  return h.hexdigest(),ident(a)
 finally:os.close(fd)

def sidecar_state(db, protected):
 # SQLite read-only WAL-mode sync may create empty WAL and normal SHM.
 # Never recover, delete, checkpoint, tolerate non-empty WAL or aliases.
 need(not os.path.lexists(str(db)+'-journal'),'E_STALE','SQLite journal present; no recovery')
 used=set(protected);total=Path(db).stat(follow_symlinks=False).st_size;out={}
 for name,limit in (('wal',0),('shm',64*1024)):
  q=Path(str(db)+'-'+name)
  if not os.path.lexists(q):out[name]=None;continue
  st=q.stat(follow_symlinks=False)
  need(q.resolve()==q and stat.S_ISREG(st.st_mode) and st.st_nlink==1 and (st.st_dev,st.st_ino) not in used,'E_STALE','SQLite synchronization alias or nonregular sidecar')
  need(st.st_size<=limit and st.st_blocks*512<=limit,'E_STALE','non-empty WAL or unsupported SHM; no recovery')
  used.add((st.st_dev,st.st_ino));total+=st.st_size
  out[name]={'bytes':st.st_size,'dev':st.st_dev,'inode':st.st_ino}
 need(total<=64*1024*1024,'E_RESOURCE','bounded SQLite aggregate')
 return out

def metadata(db,pin,policy):
 # Fixed original columns; no BLOB returned to Python before bounds.
 for table in ('approved','head'):
  z=db.execute('SELECT type,length(sql) FROM main.sqlite_schema WHERE name=?',(table,)).fetchall()
  expect={'approved':'CREATE TABLE approved(single INTEGER PRIMARY KEY CHECK(single=1),digest TEXT,data BLOB)','head':'CREATE TABLE head(single INTEGER PRIMARY KEY CHECK(single=1),id TEXT,rev INTEGER,digest TEXT,snapshot BLOB)'}[table]
  need(len(z)==1 and z[0][0]=='table' and z[0][1]==len(expect) and db.execute('SELECT sql FROM main.sqlite_schema WHERE name=?',(table,)).fetchone()==(expect,),'E_SCOPE','exact original table schema required')
  need(db.execute('SELECT count(*) FROM main.'+table).fetchone()==(1,),'E_STORE','single original current authority row')
 a=db.execute("SELECT typeof(single),single=1,typeof(digest),length(digest),digest=?,typeof(data),CASE WHEN typeof(data)='blob' THEN length(data) ELSE NULL END FROM main.approved WHERE single=1",(policy,)).fetchone()
 b=db.execute("SELECT typeof(single),single=1,typeof(id),length(id),id=?,typeof(rev),rev=?,typeof(digest),length(digest),digest=?,typeof(snapshot),CASE WHEN typeof(snapshot)='blob' THEN length(snapshot) ELSE NULL END FROM main.head WHERE single=1",(pin['store_id'],pin['revision'],pin['snapshot_sha256'])).fetchone()
 need(a is not None and a[:6]==('integer',1,'text',64,1,'blob'),'E_POLICY','exact current independently approved row required')
 need(b is not None and b[:11]==('integer',1,'text',len(pin['store_id']),1,'integer',1,'text',64,1,'blob'),'E_STALE','exact current head required')
 need(type(a[6]) is int and 0<a[6]<=CAPS[0] and type(b[11]) is int and 0<b[11]<=CAPS[1],'E_RESOURCE','bounded approved policy and snapshot BLOB')
 return a,b
def fail_pairs(xs):
 d={}
 for k,v in xs:
  need(k not in d,'E_INPUT','duplicate JSON key');d[k]=v
 return d

def bad_number(_):raise Error('E_INPUT','nonfinite JSON')

def finite_float(x):
 v=float(x);need(math.isfinite(v),'E_INPUT','nonfinite JSON');return v

def pin_shape(x):
 need(type(x)is dict and set(x)=={'store_id','revision','snapshot_sha256','source_sha256','source_schema'},'E_PIN','exact ordinary ProgramPin fields required')
 need(type(x['store_id'])is str and 0<len(x['store_id'])<=128 and type(x['revision'])is int and x['revision']>0 and x['source_schema']=='bind-standard-bundle-v0.1' and all(type(x[k])is str and len(x[k])==64 and all(c in '0123456789abcdef' for c in x[k])for k in ('snapshot_sha256','source_sha256')),'E_PIN','exact typed ordinary ProgramPin')

def identity(s):return (s.st_dev,s.st_ino,s.st_size,s.st_mode,s.st_mtime_ns,s.st_ctime_ns)

def capture(path,cap=128*1024,parse=True):
 p=Path(path);need(p.is_absolute()and p.resolve()==p,'E_INPUT','explicit canonical regular local file path')
 try:
  fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
  with os.fdopen(fd,'rb')as f:
   s=os.fstat(f.fileno());need(stat.S_ISREG(s.st_mode)and s.st_size<=cap,'E_RESOURCE','bounded regular input')
   b=f.read(cap+1);s2=os.fstat(f.fileno())
  need(len(b)==s.st_size and identity(s)==identity(s2)==identity(p.stat(follow_symlinks=False)),'E_STALE','captured local input changed')
 except OSError as e:raise Error('E_INPUT','cannot capture explicit local file')from e
 digest=hashlib.sha256(b).hexdigest()
 try:v=json.loads(b,object_pairs_hook=fail_pairs,parse_constant=bad_number,parse_float=finite_float)if parse else None
 except (ValueError,UnicodeError,RecursionError)as e:raise Error('E_INPUT','invalid bounded JSON')from e
 return {'path':p,'identity':identity(s),'sha':digest,'doc':v,'cap':cap,'parse':parse}

def output_identity(path):
 p=Path(path).absolute();s=p.stat(follow_symlinks=False)
 need(p.resolve()==p and stat.S_ISDIR(s.st_mode),'E_STALE','canonical private output directory changed')
 return (s.st_dev,s.st_ino,s.st_mode)

def new_output(path):
 p=Path(path).absolute();need(p.parent.resolve()==p.parent and p.parent.is_dir()and not os.path.lexists(p),'E_OUTPUT','new canonical private output only');p.mkdir(mode=0o700)
 return output_identity(p)

def capture_input(p,*a,**kw):return capture(Path(p).absolute(),*a,**kw)

def shape(x,names):need(type(x)is dict and set(x)==set(names),'E_INPUT','exact locked flow reference fields')
def local(p):
 p=Path(p).absolute();need(p.resolve()==p and not p.is_relative_to(H.parent),'E_SCOPE','canonical local path outside installed kit');return p
def locate(src):
 by={};defs={}
 for p in src['packages']:
  pref=p['id']+'@'+p['version']+'::'
  for mod,tab in [(None,p.get('defs',{})),*[(m,v['defs'])for m,v in p.get('modules',{}).items()]]:
   for n,obj in tab.items():
    f=pref+n;need(f not in by,'E_SCOPE','unique canonical definition/module ownership')
    by[f]={'package':p['id'],'version':p['version'],'module':mod};defs[f]=obj
 return by,defs
def at(x,path):
 for k in path:x=x[k]
 return x
def catalog(s,ir,authority):
 by,defs=locate(s['source']);app=authority['app'];own=lambda f: (by[f]['package'],by[f]['version'])==(app['id'],app['version'])
 fs=ir['functions'];need(ir['schema']==5 and len(fs)<=512 and sum(len(f['code'])for f in fs)<=25000 and all(f['id']in by and f['index']==i for i,f in enumerate(fs)),'E_SCOPE','bounded original checked schema5 canonical definitions')
 reg=s['relation_report']['identity_registry']['live'];need(len(reg)<=50000,'E_RESOURCE','bounded stable registry')
 idx={}
 for n,r in reg.items():
  if r['kind']!='expr':continue
  key=(r['definition_id'],prior.path_text(r['definition_id'],r['path']));need(key not in idx,'E_SCOPE','unique stable expression origin');idx[key]=(n,r)
 rows={};pcs={}
 for f in fs:
  if not own(f['id']):continue
  need(not f['type_params'],'E_SCOPE','closed app caller signature; locked generic provider not projected')
  for i in f['code']:
   if i['op']!='call':continue
   fid=f['id'];target=fs[i['a']]['id'];z=idx.get((fid,i['path']))
   need(z is not None,'E_SCOPE','exact stable app call source anchor')
   nid,r=z;v=at(defs[fid],r['path'])
   need(v['op']=='call'and v['target']==target and nid not in rows and (fid,i['pc'])not in pcs,'E_EVIDENCE','canonical stable checked app call target differs')
   row={'node_id':nid,'node_sha256':sha(v),'caller':fid,'callee':target,'caller_module':by[fid]['module'],'callee_module':by[target]['module'],'callee_package':by[target]['package'],'callee_version':by[target]['version'],'boundary':'APP'if own(target)else'LOCKED_LIBRARY','checked_pc':i['pc'],'source_path':i['path']}
   rows[nid]=row;pcs[(fid,i['pc'])]=row
 need(len(rows)<=512 and len(canon(rows))<=CAP,'E_RESOURCE','bounded app call anchor catalog')
 return rows,pcs,by
def validate_reference(req,rows,policy,root):
 shape(req,('schema','cases','repair')if 'repair'in req else ('schema','cases'));repair_spec(req);need(req['schema']==SCHEMA and type(req['cases'])is list and len(req['cases'])<=8,'E_INPUT','static catalog or up to eight original policy case references')
 seen=set();out=[]
 for q in req['cases']:
  shape(q,('case_id','occurrences','relations'));cid=q['case_id'];need(type(cid)is str and cid in policy and cid not in seen and policy[cid][0]['entry']==root,'E_INPUT','exact original root Gate case ID')
  seen.add(cid);occ={};rel=[]
  need(type(q['occurrences'])is list and 1<=len(q['occurrences'])<=32 and type(q['relations'])is list and len(q['relations'])<=32,'E_INPUT','bounded explicit independent occurrence/order reference')
  for z in q['occurrences']:
   shape(z,('node_id','node_sha256','count'));n=z['node_id'];need(type(n)is str and n in rows and n not in occ and z['node_sha256']==rows[n]['node_sha256'],'E_STALE','exact current stable app callsite reference')
   need(type(z['count'])is int and 0<=z['count']<=1024,'E_INPUT','explicit bounded occurrence count');occ[n]=z['count']
  for z in q['relations']:
   shape(z,('from','to','kind'));a,b=z['from'],z['to']
   need(type(a)is str and type(b)is str and a!=b and a in occ and b in occ and occ[a]==occ[b]==1 and z['kind']=='same_direct_parent_return_before_activation' and z not in rel,'E_INPUT','exact singleton same-parent return-before-activation reference only')
   rel.append(z)
  out.append((cid,occ,rel))
 return out
def observe(t,case,gate,occ,rel,pcs,by,authority,out,a,lifecycle,watch):
 out.mkdir(mode=0o700);ap=save(out/'args.json',case['args']);xs=[]
 for name,file,key,d in [('source',t['sp'],'--expect-source-sha',t['s']),('ir',t['ip'],'--expect-ir-sha',t['h'])]:
  watch();v,rc=prior.command(out,name,[t['core'],'run'if name=='source'else'run-ir',file,key,d,'--args-file',ap,'--revision',t['rev'],'--budget',a.budget,'--trace-limit',a.trace_limit]);watch()
  if rc or not v or not v.get('ok')or v.get('status')!='returned':return {'status':'UNKNOWN','reason':'actual normal return unavailable','component':name,'code':v.get('code')if v else None}
  need(v['entry']==t['root']and v['revision']==t['rev']and v['checked_ir_sha256']==t['h']and v['input_raw_sha256']==raw(file)and (v['source_sha256']==t['s']if name=='source'else v['checked_ir_raw_sha256']==t['h']),'E_PIN','actual checked current source/IR identity')
  need(v['trace']['program'].get('source_sha256'if name=='source'else'checked_ir_sha256')==d,'E_PIN','actual trace program identity');xs.append(v)
 x,y=xs
 need(prior.outcome(x)==prior.outcome(y)and canon(x['value'])==canon(y['value'])and {k:v for k,v in x['trace'].items()if k!='program'}=={k:v for k,v in y['trace'].items()if k!='program'},'E_EVIDENCE','actual source/IR outcome/trace differs')
 need(sha(x['value'])==gate['actual_sha256']==gate['expected_sha256']==sha(case['expected']),'E_EVIDENCE','actual original Gate expected result differs')
 base={'actual_source_ir_agreement':True,'original_gate_case_result_verified':True,'actual_result_sha256':sha(x['value']),'actual_steps':x['steps'],'retained_events':len(x['trace']['events']),'total_events':x['trace']['total_events'],'source_trace_sha256':sha(x['trace']),'ir_trace_sha256':sha(y['trace'])}
 try:
  lp=lifecycle(t,x,a.trace_limit);rp=lifecycle(t,y,a.trace_limit)
 except Error as e:
  if e.code!='E_SCOPE':raise
  return {**base,'status':'UNKNOWN','reason':'unsupported original synchronous lifecycle','complete_validated_lifecycle':False}
 if lp is None or rp is None:return {**base,'status':'UNKNOWN','reason':'incomplete original event lifecycle','complete_validated_lifecycle':False}
 need(lp==rp,'E_EVIDENCE','complete source/IR validated lifecycle differs')
 acts,rets=lp;app=authority['app'];own=lambda f:(by[f]['package'],by[f]['version'])==(app['id'],app['version'])
 hierarchy=[];counts={n:[]for n in occ}
 for ctx,e in acts.items():
  if e['parent_context'] is None:
   hierarchy.append({'kind':'ROOT','context':ctx,'definition':e['definition'],'module':by[e['definition']]['module'],'activation_seq':e['seq'],'return_seq':rets[ctx]['seq']});continue
  p=e['callsite']
  if not own(p['definition']):continue # locked internals excluded from projected hierarchy
  a0=pcs.get((p['definition'],p['pc']))
  need(a0 is not None and a0['callee']==e['definition']and a0['source_path']==p['path'],'E_EVIDENCE','actual app boundary stable source call identity differs')
  row={'kind':'CALL_RETURN','site':a0,'context':ctx,'parent_context':e['parent_context'],'activation_seq':e['seq'],'return_seq':rets[ctx]['seq']}
  hierarchy.append(row);n=a0['node_id']
  if n in counts:counts[n].append(row)
 need(len(hierarchy)<=2048 and len(canon(hierarchy))<=2*1024*1024,'E_RESOURCE','bounded actual projected hierarchy')
 results=[{'node_id':n,'expected':v,'actual':len(counts[n]),'status':'MATCH'if len(counts[n])==v else'CONFLICT'}for n,v in occ.items()];relations=[]
 for z in rel:
  aa,bb=counts[z['from']],counts[z['to']]
  if len(aa)!=1 or len(bb)!=1:relations.append({**z,'status':'UNKNOWN','reason':'exact singleton occurrence missing or ambiguous'});continue
  u,v=aa[0],bb[0];same=u['parent_context']==v['parent_context'];before=u['return_seq']<v['activation_seq']
  relations.append({**z,'status':'MATCH'if same and before else'CONFLICT','left_return_seq':u['return_seq'],'right_activation_seq':v['activation_seq'],'same_direct_parent':same})
 states=[r['status']for r in results+relations];status='UNKNOWN'if'UNKNOWN'in states else'CONFLICT'if'CONFLICT'in states else'MATCH'
 return {**base,'status':status,'complete_validated_lifecycle':True,'hierarchy':hierarchy,'occurrence_reference':results,'relation_reference':relations,'scope':'actual synchronous app call/return and locked boundary only; no payload or data-dependence inference'}
def repair_spec(req):
 if 'repair'not in req:return None
 r=req['repair'];shape(r,('family','max_candidates'))
 need(r['family'] in ('app-root-i64-ge-missing-call-v1','app-adjacent-total-call-order-swap-v1','app-total-call-order-move-v1') and type(r['max_candidates'])is int and 1<=r['max_candidates']<=4,'E_INPUT','explicit bounded app root guard proposal family')
 need(type(req['cases'])is list and 1<=len(req['cases'])<=4,'E_INPUT','one to four independent original Gate cases for repair')
 return r
def derive_missing_guard(s,t,cases,actual,policy,rows):
 # A complete observed missing required occurrence is not guessed from an
 # UNKNOWN relation. Only exactly that absent endpoint can explain UNKNOWN.
 missing=set()
 for (cid,oc,re),a in zip(cases,actual):
  if a.get('complete_validated_lifecycle')is not True or a.get('actual_source_ir_agreement')is not True or a.get('original_gate_case_result_verified')is not True:return None
  bad=[z for z in a['occurrence_reference']if z['status']!='MATCH']
  if any(z['status']!='CONFLICT'or z['expected']!=1 or z['actual']!=0 for z in bad):return None
  absent={z['node_id']for z in bad}
  if any(z['status']!=('UNKNOWN'if z['from']in absent or z['to']in absent else'MATCH')for z in a['relation_reference']):return None
  missing|=absent
 if len(missing)!=1:return None
 selected=rows[next(iter(missing))];root=t['root']
 if selected['caller']!=root or selected['boundary']!='APP':return None
 by,defs=locate(s['source']);body=defs[root];reg=s['relation_report']['identity_registry']['live'];site=reg[selected['node_id']]['path']
 f=next(z for z in t['ir']['functions']if z['id']==root);code=f['code'];eligible=[]
 for j,k in enumerate(site):
  prefix=site[:j]
  if k!='body'or not prefix:continue
  node=at(body,prefix)
  if type(node)is not dict or node.get('op')!='activate'or node.get('mode')!='once':continue
  q=node.get('cond',{});args=q.get('args')
  if q.get('op')!='prim'or q.get('name')!='ge'or type(args)is not list or len(args)!=2:continue
  l,r=args
  if type(l)is not dict or type(r)is not dict or set(l)!={'op','id'}or l['op']!='ref'or set(r)!={'op','value'}or r['op']!='const'or type(r['value'])is not int or not -(1<<63)<=r['value']<1<<63:continue
  port=body['ports'].get(l['id'])
  if not port or port['type']!='i64':continue
  checked=[x for x in f['ports']if x['id']==port['abi_name']and x['type']=='i64']
  if len(checked)!=1:continue
  cp=prefix+['cond'];lp=cp+['args',1];ids=[n for n,z in reg.items()if z['definition_id']==root and z['kind']=='expr'and z['path']==lp]
  if len(ids)!=1:continue
  pcs=[i['pc']for i in code if i['op']=='prim'and i.get('primitive')=='ge'and i['path']==prior.path_text(root,cp)and i['b']==2]
  if len(pcs)!=1:continue
  pc=pcs[0]
  if pc<2 or pc+1>=len(code):continue
  ld,ct,br=code[pc-2],code[pc-1],code[pc+1]
  if not(ld['op']=='load'and ld['a']==checked[0]['slot']and ld['path']==prior.path_text(root,cp+['args',0])and ct['op']=='const'and type(ct.get('literal'))is int and ct['literal']==r['value']and ct['path']==prior.path_text(root,lp)and br['op']=='jump_false'and br['path']==prior.path_text(root,prefix)and pc+1<selected['checked_pc']<br['a']):continue
  eligible.append((ids[0],lp,l['id'],port['abi_name'],r['value'],ct['pc']))
 if len(eligible)!=1:return None
 nid,path,port,abi,current,pc=eligible[0]
 values={current};inputs=[]
 for cid,_,_ in cases:
  args=policy[cid][0]['args'];v=args.get(abi)
  if type(v)is not int or not -(1<<63)<=v<1<<63:return None
  values.add(v);inputs.append({'case_id':cid,'input_sha256':sha(args),'value':v})
 if not 2<=len(values)<=4:return None
 return {'guard_node_id':nid,'definition_id':root,'path':path,'formal_port_id':port,'abi_name':abi,'checked_guard_literal_pc':pc,'operator':'ge','current':current,'values':sorted(values),'selected_missing_callsite':selected,'candidate_input_evidence':inputs}
def propose_repair(s,p,t,cases,actual,policy,rows,pcs,by,auth,req,out,a,ws,locked,lifecycle,watch):
 import copy
 base={'status':'UNKNOWN','reason':None,'proposal':None,'candidates':[],'whole_original_gate_reexecuted':False,'candidate_authority':'NOT_APPROVED_NOT_ACCEPTED','publication':'NOT_PUBLISHED'}
 def stop(reason):return {**base,'reason':reason}
 fam=derive_missing_guard(s,t,cases,actual,policy,rows)
 if fam is None:return stop('no unique complete required missing app call under exact root i64 ge literal guard')
 if len(fam['values'])>req['max_candidates']:return stop('incomplete explicit finite threshold budget')
 nid=fam['guard_node_id'];root=fam['definition_id'];path=fam['path'];_,d=locate(s['source']);old=at(d[root],path)
 need(old=={'op':'const','value':fam['current']},'E_PIN','exact stable original root literal')
 plans=[{'value':v,'request':None if v==fam['current']else{'op':'standard_replace_leaf_v1','node_id':nid,'old_node_sha':sha(old),'value':{'op':'const','value':v}}}for v in fam['values']]
 out.mkdir(mode=0o700);frozen=save(out/'family-before-runtime.json',{'base_program':p,'family':fam,'plans':plans,'original_policy_sha256':s['approved_spec_sha'],'independent_reference_raw_sha256':a.request_sha256,'candidate_authority':'NOT_APPROVED_NOT_ACCEPTED'})
 fh=raw(frozen);base['frozen_family_sha256']=fh;base['family']=fam
 g0=s['gate'];reg=s['relation_report']['identity_registry'];lock=s['relation_report']['library_lock_provenance']
 for i,z in enumerate(plans):
  watch();need(raw(frozen)==fh,'E_STALE','explicit frozen threshold family changed')
  v=z['value'];rq=z['request']
  if rq is None:
   base['candidates'].append({'value':v,'kind':'RETAIN_CURRENT','status':'CONFLICT_MISSING_OCCURRENCE','cases':[{'case_id':x['case_id'],'status':x['status'],'occurrence_reference':x['occurrence_reference'],'relation_reference':x['relation_reference']}for x in actual]});continue
  q=out/('candidate-%02d'%i);q.mkdir(mode=0o700)
  b,prep,pv=ws.impl.profile.plan(s,rq);ws.impl.profile.require_ready(pv,pv['preview_token']);watch()
  exp=copy.deepcopy(s['source']);_,defs=locate(exp);at(defs[root],path[:-1])[path[-1]]=rq['value']
  need(canon(exp)==canon(b)and pv['program']==p and pv['request']==rq and pv['identity_registry']==reg and pv['library_lock_provenance']==lock and pv['candidate_source_sha256']==sha(b)and pv['candidate_revision']==p['revision']+1 and pv['engine_pins']==g0['pins']and pv['approved_spec_sha256']==g0['spec_sha'],'E_DIFF','original locked stable single literal preview, same lock/Gate authority and registry')
  save(q/'original-preview.json',pv);save(q/'detached-source.json',b)
  try:
   gt,_=ws.impl.profile.validate(s,b,prep,pv);watch()
  except Exception as e:
   if getattr(e,'code',None)!='E_VALIDATOR':raise
   ev=getattr(e,'evidence',None)
   if ev is not None:save(q/'original-gate-refusal.json',ev)
   base['candidates'].append({'value':v,'kind':'DETACHED_NOT_APPROVED','status':'GATE_REJECTED','reason':str(e)});continue
  need(gt['status']=='tested'and gt['program_sha']==sha(b)and gt['spec_sha']==g0['spec_sha']and gt['pins']==g0['pins']and gt['checked']==prep['check']and gt['projection']==prep['projection']and len(gt['cases'])==len(policy),'E_EVIDENCE','actual full original candidate Gate')
  cmap={}
  for (cid,(x,y)),r0 in zip(policy.items(),gt['cases']):
   need(cid==r0['id']and x['entry']==r0['entry']and r0['args_sha256']==y['args_sha256']==sha(x['args'])and r0['actual_sha256']==r0['expected_sha256']==y['expected_sha256']==sha(x['expected'])==sha(r0['actual']['value']),'E_EVIDENCE','exact candidate full original approved case results');cmap[cid]=(x,r0)
  gp=save(q/'full-original-gate.json',gt);base['whole_original_gate_reexecuted']=True
  tt=locked.previous.transport(ws,b,pv['candidate_revision'],{'standard_source_sha256':sha(b),'transport_source_sha256':gt['transport_source_sha256'],'checked_ir_sha256':gt['checked']['checked_ir_sha256']},q/'checked');tt['ir']=read(tt['ip']);watch()
  ir=copy.deepcopy(t['ir']);fn=next(z0 for z0 in ir['functions']if z0['id']==root);pc=fam['checked_guard_literal_pc'];need(fn['code'][pc]['op']=='const'and fn['code'][pc]['literal']==fam['current'],'E_PIN','exact old checked literal')
  fn['code'][pc]['literal']=v
  if canon(ir)!=canon(tt['ir']):base['candidates'].append({'value':v,'kind':'DETACHED_NOT_APPROVED','status':'UNKNOWN','reason':'candidate changed checked IR beyond exact literal'});continue
  ss={**s,'source':b,'gate':gt};cr,cp,cb=catalog(ss,tt['ir'],auth)
  if cr!=rows or cp!=pcs or cb!=by:base['candidates'].append({'value':v,'kind':'DETACHED_NOT_APPROVED','status':'UNKNOWN','reason':'candidate changed original app/locked callsite catalog'});continue
  observed=[]
  for j,(cid,oc,re)in enumerate(cases):
   x,y=cmap[cid];a0=observe(tt,x,y,oc,re,cp,cb,auth,q/('case-%02d'%j),a,lifecycle,watch);a0['case_id']=cid
   save(q/('case-%02d'%j)/'observation.json',a0);observed.append(a0);watch()
  state='MATCH'if all(x['status']=='MATCH'and x.get('complete_validated_lifecycle')is True and x.get('actual_source_ir_agreement')is True and x.get('original_gate_case_result_verified')is True for x in observed)else'CONFLICT'if all(x['status']in ('MATCH','CONFLICT') and x.get('complete_validated_lifecycle')is True for x in observed)else'UNKNOWN'
  base['candidates'].append({'value':v,'kind':'DETACHED_NOT_APPROVED','status':state,'cases':observed,'request':rq,'candidate_source_sha256':sha(b),'candidate_checked_ir_sha256':tt['h'],'original_gate_sha256':raw(gp),'original_gate_case_count':len(cmap),'preview_sha256':sha(pv)})
  watch();need(raw(frozen)==fh,'E_STALE','frozen finite family changed during review')
 wins=[x for x in base['candidates']if x['status']=='MATCH']
 if len(wins)!=1 or len(base['candidates'])!=len(plans)or any(x['status']not in ('MATCH','CONFLICT','CONFLICT_MISSING_OCCURRENCE','GATE_REJECTED')for x in base['candidates']):return stop('no unique completely evaluated Gate+independent flow correction')
 w=wins[0];base.update(status='UNIQUE_DETACHED_LOCKED_FLOW_GUARD_REPAIR',proposal={'base_program':p,'request':w['request'],'candidate_source_sha256':w['candidate_source_sha256'],'candidate_checked_ir_sha256':w['candidate_checked_ir_sha256'],'original_gate_sha256':w['original_gate_sha256'],'original_gate_case_count':w['original_gate_case_count'],'candidate_authority':'NOT_APPROVED_NOT_ACCEPTED','publication':'NOT_PUBLISHED','next':'Normal explicit preview and separately confirmed original Gate/CAS. No automatic commit.'})
 return base
def propose_order_repair(s,p,t,cases,actual,policy,rows,pcs,by,auth,req,out,a,ws,locked,lifecycle,watch):
 base={'status':'UNKNOWN','reason':None,'proposal':None,'candidates':[],'whole_original_gate_reexecuted':False,'candidate_authority':'NOT_APPROVED_NOT_ACCEPTED','publication':'NOT_PUBLISHED'}
 def stop(reason):return {**base,'reason':reason}
 general=req['family']=='app-total-call-order-move-v1'
 if req['max_candidates']<(3 if general else 2):return stop('incomplete explicit retain/move family budget'if general else'incomplete explicit retain/swap family budget')
 pairs=set()
 for x in actual:
  if x.get('complete_validated_lifecycle')is not True or x.get('actual_source_ir_agreement')is not True or x.get('original_gate_case_result_verified')is not True or any(q['status']!='MATCH'for q in x['occurrence_reference']):return stop('original complete independently selected occurrences required')
  if any(q['status'] not in ('MATCH','CONFLICT') for q in x['relation_reference']):return stop('unresolved independent order')
  for q in x['relation_reference']:
   if q['status']=='CONFLICT':
    if q.get('same_direct_parent')is not True or q['left_return_seq']<q['right_activation_seq']:return stop('not exact same-parent reversed return-before-activation')
    pairs.add((q['to'],q['from'])) # actual earlier, desired earlier currently later
 if len(pairs)!=1:return stop('no unique independently required reversed app pair')
 earlier,later=next(iter(pairs));h=H/'ordinary_locked_call_swap.py'
 need(h.resolve()==h and raw(h)=='675f7ccc66b775ab10f5de157197987d6d6b26b6428d4a1b73710fb4e11df0fa','E_ENGINE','exact existing locked statement-move adapter')
 import ordinary_locked_call_swap as swap
 need(Path(swap.__file__).resolve()==h and raw(h)=='675f7ccc66b775ab10f5de157197987d6d6b26b6428d4a1b73710fb4e11df0fa','E_ENGINE','exact imported locked statement-move adapter')
 try:
  rqs=swap.requests_for_sites(s,earlier,later) if general else [swap.request_for_sites(s,earlier,later)]
  # All crossed same-parent calls validated against original actual checked
  # IR before evaluating a complete finite candidate family.
  for rq in rqs:swap.derive(s,rq,t['ir'])
 except Exception as e:
  if getattr(e,'code',None) not in ('E_SCOPE','E_EDIT'):raise
  return stop('existing locked statement move safety subset refused: '+str(e))
 out.mkdir(mode=0o700);frozen=save(out/'family-before-runtime.json',{'base_program':p,'actual_earlier_call':earlier,'required_earlier_call':later,**({'requests':rqs,'finite_family':'retain or move one endpoint across intervening calls'}if general else{'request':rqs[0]}),'original_policy_sha256':s['approved_spec_sha'],'independent_reference_raw_sha256':a.request_sha256,'candidate_authority':'NOT_APPROVED_NOT_ACCEPTED'})
 fh=raw(frozen);base['frozen_family_sha256']=fh
 base['candidates'].append({'kind':'RETAIN_CURRENT','status':'CONFLICT','cases':actual})
 for index,rq in enumerate(rqs):
  watch();need(raw(frozen)==fh,'E_STALE','frozen finite candidate family changed')
  watch();b,prep,pv=swap.plan(ws.impl.profile,s,rq);ws.impl.profile.require_ready(pv,pv['preview_token']);watch()
  proof=s['relation_report']['library_lock_provenance'];old=s['gate'];reg=pv['identity_registry']
  need(pv['program']==p and pv['request']==rq and pv['candidate_source_sha256']==sha(b)and pv['library_lock_provenance']==proof and pv['engine_pins']==old['pins']and pv['approved_spec_sha256']==old['spec_sha'],'E_PIN','exact original locked candidate preview/authority')
  q=out/('candidate-%02d'%index if general else 'candidate');q.mkdir(mode=0o700);save(q/'original-preview.json',pv);save(q/'detached-source.json',b)
  try:
   g,_=ws.impl.profile.validate(s,b,prep,pv);watch()
  except Exception as e:
   if getattr(e,'code',None)!='E_VALIDATOR':raise
   ev=getattr(e,'evidence',None)
   if ev is not None:save(q/'original-gate-refusal.json',ev)
   base['candidates'].append({'kind':'DETACHED_NOT_APPROVED','status':'GATE_REJECTED','reason':str(e),'request':rq}if general else{'kind':'DETACHED_NOT_APPROVED','status':'GATE_REJECTED','reason':str(e)})
   if general:continue
   return stop('original independent Gate refused exact statement move')
  need(g['status']=='tested'and g['program_sha']==sha(b)and g['spec_sha']==old['spec_sha']and g['pins']==old['pins']and g['checked']==prep['check']and g['projection']==prep['projection']and len(g['cases'])==len(policy),'E_EVIDENCE','actual full original candidate Gate')
  cmap={}
  for (cid,(x,y)),z in zip(policy.items(),g['cases']):
   need(cid==z['id']and x['entry']==z['entry']and z['args_sha256']==y['args_sha256']==sha(x['args'])and z['actual_sha256']==z['expected_sha256']==y['expected_sha256']==sha(x['expected'])==sha(z['actual']['value']),'E_EVIDENCE','exact candidate full approved Gate values');cmap[cid]=(x,z)
  gp=save(q/'full-original-gate.json',g);base['whole_original_gate_reexecuted']=True
  tt=locked.previous.transport(ws,b,pv['candidate_revision'],{'standard_source_sha256':sha(b),'transport_source_sha256':g['transport_source_sha256'],'checked_ir_sha256':g['checked']['checked_ir_sha256']},q/'checked');tt['ir']=read(tt['ip']);watch()
  ss={**s,'source':b,'gate':g,'relation_report':{**s['relation_report'],'identity_registry':reg}}
  cr,cp,cb=catalog(ss,tt['ir'],auth)
  stable=lambda z:{k:v for k,v in z.items()if k not in ('checked_pc','source_path')}
  need(cb==by and set(cr)==set(rows)and all(stable(cr[n])==stable(rows[n])for n in rows),'E_DIFF','original stable callsite identities, content and module ownership preserved')
  observed=[]
  for i,(cid,oc,re)in enumerate(cases):
   x,y=cmap[cid];z=observe(tt,x,y,oc,re,cp,cb,auth,q/('case-%02d'%i),a,lifecycle,watch);z['case_id']=cid
   save(q/('case-%02d'%i)/'observation.json',z);observed.append(z);watch()
  state='MATCH'if all(z['status']=='MATCH'and z.get('complete_validated_lifecycle')is True and z.get('actual_source_ir_agreement')is True and z.get('original_gate_case_result_verified')is True for z in observed)else'CONFLICT'if all(z['status']in ('MATCH','CONFLICT')and z.get('complete_validated_lifecycle')is True for z in observed)else'UNKNOWN'
  base['candidates'].append({'kind':'DETACHED_NOT_APPROVED','status':state,'cases':observed,'request':rq,'candidate_source_sha256':sha(b),'candidate_checked_ir_sha256':tt['h'],'original_gate_sha256':raw(gp),'original_gate_case_count':len(cmap),'preview_sha256':sha(pv),**({'request':rq}if general else{})})
  watch();need(raw(frozen)==fh,'E_STALE','frozen retain/swap family changed')
 watch();need(raw(frozen)==fh,'E_STALE','frozen finite candidate family changed')
 wins=[z for z in base['candidates']if z['status']=='MATCH']
 if len(wins)!=1 or len(base['candidates'])!=len(rqs)+1 or any(z['status']not in ('MATCH','CONFLICT','GATE_REJECTED')for z in base['candidates']):return stop('no unique fully matched original Gate and independent call-order candidate')
 w=wins[0]
 base.update(status='UNIQUE_DETACHED_LOCKED_FLOW_ORDER_REPAIR',proposal={'base_program':p,'request':w['request']if general else rqs[0],'candidate_source_sha256':w['candidate_source_sha256'],'candidate_checked_ir_sha256':w['candidate_checked_ir_sha256'],'original_gate_sha256':w['original_gate_sha256'],'original_gate_case_count':w['original_gate_case_count'],'candidate_authority':'NOT_APPROVED_NOT_ACCEPTED','publication':'NOT_PUBLISHED','next':'Normal existing statement_move preview and separate explicit Gate/CAS confirmation; no automatic commit.'})
 return base
def invoke(a,Workspace,exact_config,read_json,cli,locked,lifecycle):
 cfgp=local(a.workspace);pinp=local(a.pin);reqp=local(a.request);out=local(a.output)
 need(not os.path.lexists(out)and out.parent.resolve()==out.parent and out.parent.is_dir(),'E_OUTPUT','new external output directory')
 parent_id=output_identity(out.parent)
 cfg0=exact_config(cfgp);need(cfg0['kind']=='flat'and cfg0.get('edit_profile')==PROFILE and cfg0['core_sha256']==CORE,'E_SCOPE','exact current locked ordinary authority')
 db=local(cfg0['database']);pp=local(cfg0['policy']);core=Path(cfg0['core']).absolute()
 need(core==H.parent/'bind-v37-flow-fix/bind-core-flow-fix'and raw(core)==CORE,'E_ENGINE','exact fixed original installed core')
 refs=[capture_input(cfgp),capture_input(pinp),capture_input(reqp),capture_input(pp,4*1024*1024)]
 need(refs[2]['sha']==a.request_sha256,'E_PIN','exact independently supplied reference bytes')
 p=refs[1]['doc'];pin_shape(p);need(p['store_id']==cfg0['store_id'] and sha(refs[3]['doc'])==cfg0['approved_spec_sha256'],'E_PIN','exact current Store/policy')
 paths=[cfgp,pinp,reqp,pp,db];stamps={q:stamp(q,64*1024*1024 if q==db else 4*1024*1024)for q in paths}
 need(all(stamps[r['path']][0]==r['sha'] for r in refs),'E_STALE','captured JSON bytes differ from full initial file stamp')
 protected={v[1][:2]for v in stamps.values()};need(len(protected)==len(paths) and all(not out.is_relative_to(q.parent)for q in paths),'E_OUTPUT','external distinct evidence/authority paths')
 need(1<=a.budget<=5000000 and 1<=a.trace_limit<=16384,'E_RESOURCE','bounded original execution/trace')
 def unchanged():
  need(exact_config(cfgp)==cfg0 and all(stamp(q,64*1024*1024 if q==db else 4*1024*1024)==z for q,z in stamps.items()),'E_STALE','captured original authority or independent reference changed')
  sidecar_state(db,protected);need(raw(core)==CORE,'E_ENGINE','fixed core changed')
 unchanged();ws=Workspace(cfg0,write=False);outid=None
 try:
  unchanged();conn=ws.impl.db;need(ws.impl.readonly is True and conn.execute('PRAGMA query_only').fetchone()==(1,),'E_SCOPE','actual original read-only locked Workspace')
  version=conn.execute('PRAGMA data_version').fetchone();need(not conn.in_transaction and all(r[1]=='main'for r in conn.execute('PRAGMA database_list').fetchall()),'E_SCOPE','no existing read transaction or attached database')
  conn.execute('BEGIN')
  try:
   pins=metadata(conn,p,cfg0['approved_spec_sha256']);s=ws.read(p,False);auth=locked.scope(ws,s)
   need(conn.in_transaction and metadata(conn,p,cfg0['approved_spec_sha256'])==pins,'E_STALE','exact original locked read transaction')
  finally:
   if conn.in_transaction:conn.execute('ROLLBACK')
  def watch():
   unchanged();need(conn.execute('PRAGMA data_version').fetchone()==version,'E_STALE','original locked authority changed');ws.impl.engine.verify_pins()
   if outid is not None:need(output_identity(out)==outid and output_identity(out.parent)==parent_id,'E_STALE','private evidence directory changed')
  watch();g=s['gate'];policy={}
  for x,y in zip(ws.impl.policy.doc['cases'],g['cases']):
   need(x['id']==y['id'] and y['args_sha256']==sha(x['args'])and y['actual_sha256']==y['expected_sha256']==sha(x['expected']),'E_PIN','exact original Gate cases')
   policy[x['id']]=(x,y)
  need(len(policy)==len(g['cases'])==len(ws.impl.policy.doc['cases']),'E_PIN','complete original Gate catalogue')
  need(output_identity(out.parent)==parent_id,'E_STALE','private evidence parent changed');outid=new_output(out);watch()
  t=locked.previous.transport(ws,s['source'],p['revision'],{'standard_source_sha256':sha(s['source']),'transport_source_sha256':g['transport_source_sha256'],'checked_ir_sha256':g['checked']['checked_ir_sha256']},out/'checked')
  t['ir']=read(t['ip']);rows,pcs,by=catalog(s,t['ir'],auth);watch()
  static={'program':p,'checked_ir_sha256':t['h'],'app':auth['app'],'locked_dependencies':auth['locked_dependencies'],'anchors':list(rows.values()),'scope':'static checked app call origins and locked boundary only; not actual execution'}
  save(out/'catalog.json',static)
  cases=validate_reference(refs[2]['doc'],rows,policy,t['root']);actual=[]
  for i,(cid,oc,re)in enumerate(cases):
   x,y=policy[cid];r=observe(t,x,y,oc,re,pcs,by,auth,out/('case-%02d'%i),a,lifecycle,watch)
   r['case_id']=cid;save(out/('case-%02d'%i)/'observation.json',r);actual.append(r);watch()
  states=[x['status']for x in actual];status='STATIC_CATALOG_ONLY'if not actual else'UNKNOWN'if'UNKNOWN'in states else'CONFLICT'if'CONFLICT'in states else'MATCH'
  result={'ok':True,'schema':'bind.standard-locked-call-flow-reference-report-v1','program':p,'status':status,'catalog':static,'independent_reference_sha256':refs[2]['sha'],'independent_reference_authority':'SEPARATE_EXPLICIT_NOT_APPROVED','actual_cases':actual,'execution_performed':bool(actual),'approval_granted':False,'database_write':False,'publication':'NOT_PUBLISHED'}
  repair=repair_spec(refs[2]['doc'])
  if repair is not None:
   repair_fn=propose_order_repair if repair['family'] in ('app-adjacent-total-call-order-swap-v1','app-total-call-order-move-v1') else propose_repair
   result['repair']=repair_fn(s,p,t,cases,actual,policy,rows,pcs,by,auth,repair,out/'repair',a,ws,locked,lifecycle,watch)
  need(ws.read(p,False)==s and locked.scope(ws,s)==auth,'E_STALE','original exact accepted lock/snapshot changed');watch()
 finally:ws.close()
 unchanged();need(output_identity(out)==outid and output_identity(out.parent)==parent_id,'E_STALE','private evidence output changed')
 # Large result bounded, retained raw evidence is private. Explicit no publication.
 need(len(canon(result))<=4*1024*1024,'E_RESOURCE','bounded report output')
 save(out/'call-flow-reference.json',result);return result,0
