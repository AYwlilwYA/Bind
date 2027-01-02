"""Narrow stable order of two adjacent total, pure app scalar calls in locked authority.
No new engine, persisted profile, permission, state/host effects or general move support.
"""
import copy
from pathlib import Path
from flat_profile import need,pin,sha,canon,at,file_sha
import standard_direct_large as direct
import standard_locked_project as locked
import standard_locked_import as locks
OP='standard_statement_move_v1'
H=Path(__file__).resolve().parent
MOVE_SHA='78dee46c59695f84357e0f16b302e08522b10c11cd0fd780e2adc92da300c433'
LIFE_SHA='5052a1b241ab12e7d79e1f3c8acd749f17c0dd2cc264cd88a33bbbf4e64fb5c2'
def original_components():
 p=H/'standard_graph_move.py';q=H/'standard_signature_lifecycle.py'
 need(p.resolve()==p and q.resolve()==q and p.is_file()and q.is_file()and file_sha(p)==MOVE_SHA and file_sha(q)==LIFE_SHA,'E_ENGINE','exact original lexical GraphMove components before import')
 import standard_signature_lifecycle as life
 need(Path(life.__file__).resolve()==q and file_sha(q)==LIFE_SHA,'E_ENGINE','exact imported original signature lifecycle')
 import standard_graph_move as move
 need(Path(move.__file__).resolve()==p and file_sha(p)==MOVE_SHA and move.prev is life and file_sha(q)==LIFE_SHA,'E_ENGINE','exact imported original lexical GraphMove components')
 return move
def scalar(v,t):return type(v)is bool if t=='bool'else type(v)is int and -(1<<63)<=v<1<<63 if t=='i64'else False
def scope(s):
 need(s['relation_report']['editor_profile']==direct.PROFILE and s['source']['types']=={}and s['source']['role_scope']==[],'E_SCOPE','exact pure locked canonical authority')
 proof=s['relation_report']['library_lock_provenance'];locks.validate(s['source'],proof,direct)
 original_components()
 return proof
def prefix(a,b):return len(a)<=len(b) and tuple(a)==tuple(b[:len(a)])
def total(f):
 # Exact checked total scalar straight-line subset. Checked type system
 # admits primitive inputs; no arithmetic, call, allocation, jump or effect.
 if f['effect_mask'] or f['may_pause'] or f['requires_atomic'] or f['type_params'] or f['exits']!=['value']or f['returns']not in ('bool','i64')or any(p['type']not in ('bool','i64')for p in f['ports']):return False
 slots={p['slot']for p in f['ports']};code=f['code']
 if not 2<=len(code)<=32 or code[-1]['op']!='end':return False
 for i in code[:-1]:
  op=i['op']
  if op=='load'and i['a']in slots:continue
  if op=='const'and (scalar(i.get('literal'),'i64')or scalar(i.get('literal'),'bool')):continue
  if op=='prim'and i.get('primitive')in ('eq','ne','lt','le','gt','ge','and','or','not'):continue
  return False
 return True
def derive_adjacent(s,req,ir):
 direct.bn.exact(req,('op','source_block_id','source_block_sha','first_statement_id','last_statement_id','destination_block_id','destination_block_sha','previous_statement_id','next_statement_id'))
 need(req['op']==OP and req['source_block_id']==req['destination_block_id'] and req['first_statement_id']==req['last_statement_id'],'E_SCOPE','locked subset of existing statement_move: one statement to immediately preceding gap')
 proof=scope(s);app=proof['app'];src=s['source'];reg=s['relation_report']['identity_registry'];defs=direct.canonical_defs(s)
 owner=lambda f:f.startswith(app['id']+'@'+app['version']+'::')
 need(ir['schema']==5 and ir['imports']==[]and not ir.get('atomic_regions')and not ir.get('constraints')and sha(ir)==s['gate']['checked']['checked_ir_sha256'],'E_SCOPE','exact original checked closed pure schema5')
 fs={f['id']:f for f in ir['functions']}
 bl=direct.tn.resolve(reg,req['source_block_id']);f=bl['definition_id'];block=tuple(bl['path']);need(bl['kind']=='block'and owner(f),'E_SCOPE','exact app-owned stable block')
 fn=defs[f];arr0=at(fn,list(block));need(type(arr0)is list and sha(arr0)==req['source_block_sha']==req['destination_block_sha'],'E_STALE','exact current original block fingerprint')
 earlier=direct.tn.resolve(reg,req['next_statement_id']);later=direct.tn.resolve(reg,req['first_statement_id'])
 need(all(z['definition_id']==f and z['kind']=='stmt'for z in (earlier,later))and tuple(earlier['path'][:-1])==tuple(later['path'][:-1])==block and type(earlier['path'][-1])is int and later['path'][-1]==earlier['path'][-1]+1,'E_SCOPE','exact adjacent existing statements')
 lo=earlier['path'][-1]
 need(len(canon(arr0[lo+1:lo+2]))<=65536,'E_RESOURCE','bounded complete source move')
 prev=[n for n,z in reg['live'].items()if z['definition_id']==f and z['kind']=='stmt'and tuple(z['path'])==block+(lo-1,)]if lo else [None]
 need(prev==[req['previous_statement_id']],'E_STALE','exact original immediately preceding gap')
 paths=[block+(lo,'value'),block+(lo+1,'value')];st=[at(fn,list(p[:-1]))for p in paths]
 need(all(z['op']=='bind'for z in st)and st[0]['target']!=st[1]['target'],'E_SCOPE','two distinct fresh app bind statements')
 calls=[at(fn,list(p))for p in paths];need(all(z['op']=='call'and owner(z['target'])for z in calls),'E_SCOPE','two app-only direct calls, no library movement')
 ids=[]
 for p in paths:
  ns=[n for n,z in reg['live'].items()if z['definition_id']==f and z['kind']=='expr'and tuple(z['path'])==p]
  need(len(ns)==1,'E_SCOPE','exact unique stable call source');ids.append(ns[0])
 move=original_components();facts=move.lexical(s,f);stids=[]
 for p in paths:
  ns=[n for n,z in reg['live'].items()if z['definition_id']==f and tuple(z['path'])==p[:-1]and z['kind']=='stmt']
  need(len(ns)==1,'E_SCOPE','unique stable bind statement')
  n=ns[0];need(facts.get(n,{}).get('access')=='declare','E_SCOPE','fresh local declaration, not reassignment');stids.append(n)
 caller=fs[f];checked_calls=[]
 for n,p,z in zip(ids,paths,calls):
  t=fs.get(z['target']);need(t is not None and total(t),'E_SCOPE','callee not in checked total pure scalar subset')
  cp=[i for i in caller['code']if i['op']=='call'and i['path']==prior_path(f,p)]
  need(len(cp)==1 and ir['functions'][cp[0]['a']]['id']==t['id'],'E_EVIDENCE','exact checked app call origin');ins=cp[0]
  ports=defs[z['target']]['ports'];args=z['args'];need(len(args)==len(ports)==len(t['ports'])==len(ins['edges'])and len({q['port_id']for q in args})==len(args),'E_SCOPE','exact complete static scalar arguments')
  for q,j in zip(args,ins['edges']):
   dest=ports[q['port_id']];cp0=t['ports'][j];x=q['value'];typ=dest['type']
   need(cp0['id']==dest['abi_name']and cp0['type']==typ and (x.get('op')=='const'and scalar(x.get('value'),typ)or x.get('op')=='ref'and x.get('id')in fn['ports']and fn['ports'][x['id']]['type']==typ),'E_SCOPE','immutable caller formal or typed literal only; no inter-call/local computation')
  checked_calls.append(ins['pc'])
 need(checked_calls[0]<checked_calls[1],'E_EVIDENCE','original checked call order')
 b=copy.deepcopy(src);target=direct.defs_raw(b)[f];arr=at(target,list(block));arr[lo],arr[lo+1]=arr[lo+1],arr[lo]
 inv=copy.deepcopy(b);ar=at(direct.defs_raw(inv)[f],list(block));ar[lo],ar[lo+1]=ar[lo+1],ar[lo];need(canon(inv)==canon(src),'E_DIFF','exact inverse is original canonical graph')
 r=copy.deepcopy(reg);changed=[];selected=[]
 for n,z in r['live'].items():
  p=tuple(z['path'])
  if z['definition_id']!=f or not prefix(block,p)or len(p)<=len(block)or p[len(block)]not in (lo,lo+1):continue
  if p[len(block)]==lo+1:selected.append(n)
  z['path']=list(block+(2*lo+1-p[len(block)],)+p[len(block)+1:]);need(canon(at(fn,list(p)))==canon(at(target,z['path'])),'E_DIFF','moved stable semantic object differs');changed.append(n)
 need(1<=len(selected)<=1024 and len(changed)<=1024,'E_RESOURCE','bounded exact moved and shifted semantic identities')
 wire,_,_=direct.wire_from_direct(b);added=direct.up.reindex(wire,r)
 need(not added and set(r['live'])==set(reg['live'])and r['retired']==reg['retired']and r['next_id']==reg['next_id'],'E_DIFF','no new/retired stable graph identity')
 after=move.lexical({**s,'source':b,'relation_report':{**s['relation_report'],'identity_registry':r}},f)
 need(canon(facts)==canon(after),'E_SCOPE','lexical binding/control target changed')
 locks.validate(b,proof,direct)
 return b,r,{'operation':'move_statement_range','locked_safety_scope':'adjacent_total_app_calls','source_block_id':req['source_block_id'],'destination_block_id':req['destination_block_id'],'source_range':[lo+1,lo+2],'destination_index':lo,'definition_id':f,'first_call_node_id':ids[0],'second_call_node_id':ids[1],'statement_ids':stids,'moved_node_ids':sorted(changed,key=direct.tn.serial),'allocated_node_ids':[],'retired_node_ids':[],'old_checked_call_pcs':checked_calls,'unchanged_binding_control_sha256':sha(facts),'exact_inverse_source':True,'scope':'two adjacent fresh bind calls, total checked scalar callees, immutable formals/literals; original Gate and explicit approval required'}
def request_for_sites(s,earlier,later):
 reg=s['relation_report']['identity_registry']['live'];a=reg.get(earlier);b=reg.get(later)
 need(a and b and a['kind']==b['kind']=='expr' and a['definition_id']==b['definition_id'],'E_SCOPE','exact app sibling call origins')
 p,q=tuple(a['path']),tuple(b['path'])
 need(len(p)>=3 and len(q)>=3 and p[-1]==q[-1]=='value'and type(p[-2])is int and type(q[-2])is int and p[:-2]==q[:-2]and p[-2]+1==q[-2],'E_SCOPE','only adjacent previous/following statement call origins')
 f=a['definition_id'];block=p[:-2]
 def find(path,kind):
  xs=[n for n,z in reg.items()if z['definition_id']==f and z['kind']==kind and tuple(z['path'])==path];need(len(xs)==1,'E_SCOPE','exact stable move anchor');return xs[0]
 bid=find(block,'block');before=find(p[:-1],'stmt');after=find(q[:-1],'stmt');prev=find(block+(p[-2]-1,),'stmt')if p[-2] else None
 h=sha(at(direct.canonical_defs(s)[f],list(block)))
 return {'op':OP,'source_block_id':bid,'source_block_sha':h,'first_statement_id':after,'last_statement_id':after,'destination_block_id':bid,'destination_block_sha':h,'previous_statement_id':prev,'next_statement_id':before}
def statement_order(s,reg,f,block,arr):
 need(len(arr)<=4096,'E_RESOURCE','bounded original block order')
 by={}
 for n,z in reg['live'].items():
  if z['definition_id']==f and z['kind']=='stmt'and tuple(z['path'][:-1])==block:
   k=z['path'][-1];need(type(k)is int and 0<=k<len(arr)and k not in by,'E_SCOPE','exact unique stable statement anchor');by[k]=n
 need(len(by)==len(arr),'E_SCOPE','exact original complete statement order')
 return [by[i]for i in range(len(arr))]
def derive(s,req,ir):
 # Keep exact previous adjacent planner and its compatibility receipt.
 direct.bn.exact(req,('op','source_block_id','source_block_sha','first_statement_id','last_statement_id','destination_block_id','destination_block_sha','previous_statement_id','next_statement_id'))
 need(req['op']==OP and req['source_block_id']==req['destination_block_id'] and req['first_statement_id']==req['last_statement_id'],'E_SCOPE','locked same-block single statement movement only')
 reg=s['relation_report']['identity_registry'];a=reg['live'].get(req['first_statement_id']);z=reg['live'].get(req['next_statement_id'])
 if a and z and a['kind']==z['kind']=='stmt'and a['definition_id']==z['definition_id']and a['path'][:-1]==z['path'][:-1]and type(a['path'][-1])is int and type(z['path'][-1])is int and a['path'][-1]==z['path'][-1]+1:
  return derive_adjacent(s,req,ir)
 bl=direct.tn.resolve(reg,req['source_block_id']);f=bl['definition_id'];block=tuple(bl['path'])
 need(bl['kind']=='block','E_SCOPE','exact original stable block')
 fn=direct.canonical_defs(s)[f];arr0=at(fn,list(block))
 need(type(arr0)is list and sha(arr0)==req['source_block_sha']==req['destination_block_sha'],'E_STALE','exact current original block fingerprint')
 ss=statement_order(s,reg,f,block,arr0)
 need(req['first_statement_id']in ss,'E_SCOPE','selected statement belongs to exact stable block')
 lo=ss.index(req['first_statement_id'])
 gaps=[i for i in range(len(ss)+1)if (ss[i-1]if i else None)==req['previous_statement_id']and(ss[i]if i<len(ss)else None)==req['next_statement_id']]
 need(len(gaps)==1,'E_STALE','exact existing adjacent destination anchors')
 gap=gaps[0]
 if gap==lo-1:return derive_adjacent(s,req,ir)
 # New range: at least two and at most seven crossed statements, with no
 # inserted/retired Nodes and no general cross-block/control/host move.
 j=gap-1 if gap>lo else gap
 need(2<=abs(j-lo)<=7,'E_SCOPE','locked nonadjacent move must cross two to seven exact pure app call statements')
 start,end=min(lo,j),max(lo,j)
 ids=[]
 for i in range(start,end+1):
  ns=[n for n,z in reg['live'].items()if z['definition_id']==f and z['kind']=='expr'and tuple(z['path'])==block+(i,'value')]
  need(len(ns)==1,'E_SCOPE','each crossed statement must have one exact stable direct call value');ids.append(ns[0])
 pcs=[]
 for a,b in zip(ids,ids[1:]):
  # Reuse every existing checked adjacent totality, type, ownership,
  # argument, fresh binding, lexical and resource guard. This is a
  # static derivation against the ORIGINAL state only, not publication of
  # intermediate moves or unaccepted authority.
  pair=request_for_sites(s,a,b);_,_,proof=derive_adjacent(s,pair,ir)
  aa,bb=proof['old_checked_call_pcs'];need(not pcs or pcs[-1]==aa,'E_EVIDENCE','exact contiguous checked call order')
  if not pcs:pcs.append(aa)
  pcs.append(bb)
 need(all(a<b for a,b in zip(pcs,pcs[1:])),'E_EVIDENCE','exact monotone original checked crossed call PCs')
 proof=scope(s);src=s['source'];move=original_components();facts=move.lexical(s,f)
 b=copy.deepcopy(src);target=direct.defs_raw(b)[f];arr=at(target,list(block));order=list(range(len(arr)))
 statement=arr.pop(lo);arr.insert(j,statement);q=order.pop(lo);order.insert(j,q)
 need(len(canon(statement))<=65536,'E_RESOURCE','bounded complete source move')
 inv=copy.deepcopy(b);ar=at(direct.defs_raw(inv)[f],list(block));ar.insert(lo,ar.pop(j));need(canon(inv)==canon(src),'E_DIFF','exact inverse is original canonical graph')
 perm={v:i for i,v in enumerate(order)};r=copy.deepcopy(reg);changed=[];selected=[]
 for n,z in r['live'].items():
  p=tuple(z['path'])
  if z['definition_id']!=f or not prefix(block,p)or len(p)<=len(block):continue
  k=p[len(block)];need(type(k)is int and k in perm,'E_STORE','exact original block index')
  if not start<=k<=end:continue
  if k==lo:selected.append(n)
  z['path']=list(block+(perm[k],)+p[len(block)+1:])
  need(canon(at(fn,list(p)))==canon(at(target,z['path'])),'E_DIFF','relocated stable semantic object differs');changed.append(n)
 need(1<=len(selected)<=1024 and len(changed)<=8192,'E_RESOURCE','bounded moved and crossed stable graph identities')
 wire,_,_=direct.wire_from_direct(b);added=direct.up.reindex(wire,r)
 need(not added and set(r['live'])==set(reg['live'])and r['retired']==reg['retired']and r['next_id']==reg['next_id'],'E_DIFF','no new/retired stable graph identity')
 after=move.lexical({**s,'source':b,'relation_report':{**s['relation_report'],'identity_registry':r}},f)
 need(canon(facts)==canon(after),'E_SCOPE','original lexical binding/control target changed')
 locks.validate(b,proof,direct)
 return b,r,{'operation':'move_statement_range','locked_safety_scope':'bounded_nonadjacent_total_app_calls','source_block_id':req['source_block_id'],'destination_block_id':req['destination_block_id'],'source_range':[lo,lo+1],'destination_index':j,'definition_id':f,'crossed_call_node_ids':ids,'crossed_statement_ids':ss[start:end+1],'moved_node_ids':sorted(changed,key=direct.tn.serial),'allocated_node_ids':[],'retired_node_ids':[],'old_checked_call_pcs':pcs,'unchanged_binding_control_sha256':sha(facts),'exact_inverse_source':True,'scope':'same block one fresh bind moved across 2..7 other checked total scalar app calls; immutable formal/literal inputs, no inferred dependencies; original Gate and explicit approval required; no all-input fuel or flow equivalence claim'}
def requests_for_sites(s,earlier,later):
 reg=s['relation_report']['identity_registry'];a=reg['live'].get(earlier);b=reg['live'].get(later)
 need(a and b and a['kind']==b['kind']=='expr'and a['definition_id']==b['definition_id'],'E_SCOPE','exact same-owner stable app call origins')
 p,q=tuple(a['path']),tuple(b['path']);need(len(p)>=3 and len(q)>=3 and p[-1]==q[-1]=='value'and type(p[-2])is int and type(q[-2])is int and p[:-2]==q[:-2]and 2<=q[-2]-p[-2]<=7,'E_SCOPE','exact bounded nonadjacent same-block endpoint calls')
 f=a['definition_id'];block=p[:-2];arr=at(direct.canonical_defs(s)[f],list(block));ss=statement_order(s,reg,f,block,arr)
 bis=[n for n,z in reg['live'].items()if z['definition_id']==f and z['kind']=='block'and tuple(z['path'])==block];need(len(bis)==1,'E_SCOPE','exact source/destination stable block')
 bid=bis[0];h=sha(arr);lo,hi=p[-2],q[-2]
 def make(i,g):return {'op':OP,'source_block_id':bid,'source_block_sha':h,'first_statement_id':ss[i],'last_statement_id':ss[i],'destination_block_id':bid,'destination_block_sha':h,'previous_statement_id':ss[g-1]if g else None,'next_statement_id':ss[g]if g<len(ss)else None}
 return [make(hi,lo),make(lo,hi+1)]
def prior_path(f,p):return '$/defs/'+f+'/'+('/'.join(str(x).replace('~','~0').replace('/','~1')for x in p))
def plan(profile,s,req):
 profile.verify_snapshot(s);engine=profile.engine;engine.verify_pins()
 need(type(engine)is locked.Engine and s['engine_pins']==engine.pins,'E_ENGINE','exact original locked engine, no new profile identity')
 proof=scope(s);tr=engine.call(engine.lower(s['source']),s['revision'],'translate')
 need(tr['checked_ir_sha256']==sha(tr['ir'])==s['gate']['checked']['checked_ir_sha256'],'E_PIN','exact original checked source/IR')
 b,r,c=derive(s,req,tr['ir']);rev=s['revision']+1;prep=engine.prepare(b,rev);tt=engine.call(engine.lower(b),rev,'translate')
 need(tt['checked_ir_sha256']==sha(tt['ir'])==prep['check']['checked_ir_sha256'],'E_PIN','actual original checker for candidate')
 old={q['id']:q for q in tr['ir']['functions']};new={q['id']:q for q in tt['ir']['functions']}
 need(set(old)==set(new)and all(canon(old[k])==canon(new[k])for k in old if k!=c['definition_id']),'E_DIFF','other checked functions unchanged')
 report={'schema':'bind-flat-preview-v1','editor_profile':s['relation_report']['editor_profile'],'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':rev,'change':c,'approval_impact':prep['impact'],'checked_receipt_sha256':sha(prep['check']),'engine_pins':engine.pins,'approved_spec_sha256':profile.policy.hash,'status':'needs_reapproval'if prep['impact']['pending_approval']else'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r,'library_lock_provenance':copy.deepcopy(proof),'locked_call_swap_editor_sha256':file_sha(Path(__file__).resolve())}
 report['preview_token']=None if prep['impact']['pending_approval']else sha(report)
 return b,prep,report
