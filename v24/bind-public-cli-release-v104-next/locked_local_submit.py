"""Exact read-only local signature reproposal across explicit accepted lock revisions.
No lock resolution, no automatic lock upgrade, no changed dependency selection.
Original locked Project and native Gate remain sole publication authority.
"""
from __future__ import annotations
import copy
from flat_profile import need,sha,canon,pin,at,Error
import standard_upgrade_project as locked
import standard_direct_large as base
MAX_HISTORY=16
MAX_DEPS=256

def provenance(s):return s['relation_report']['library_lock_provenance']
def lockrows(s):return {v['id']:v for v in provenance(s)['locked_dependencies']}
def appcoord(s):
 a=provenance(s)['app'];return a['id']+'@'+a['version']
def normalized(d):
 q=copy.deepcopy(d);q.pop('program');return q

def dependency_facts(s,f):
 """Existing exact semantic walker on bounded target dependency closure; not an index.
 No guessed dynamic target or metadata from unverified package files."""
 wire,_,_=base.wire_from_direct(s['source']);orig,defs=base.up.views(wire);can=base.canonical_defs(s);lock=lockrows(s)
 queue=[f];seen=set();out=[]
 while queue:
  x=queue.pop()
  if x in seen:continue
  need(x in defs and len(seen)<MAX_DEPS,'E_RESOURCE','bounded exact target dependency closure')
  seen.add(x);o=orig[x];pkg=o['package'];edges=[]
  for path,k,n in base.bn.walk(defs[x]):
   if k=='expr' and n['op'] in ('call','closure'):
    dst=base.bn.Q.target_q(o,n['target']);need(dst in defs,'E_REFERENCE','exact target dependency missing');edges.append({'path':list(path),'target':dst,'kind':n['op']});queue.append(dst)
   elif k=='expr' and n['op']=='invoke':raise Error('E_DYNAMIC','dynamic dependency scope cannot be reproposed across lock revision')
   elif k=='closure_type'and 'target'in n:
    dst=base.bn.Q.target_q(o,n['target']);need(dst in defs,'E_REFERENCE','exact callable type target dependency missing');edges.append({'path':list(path),'target':dst,'kind':'closure_type'});queue.append(dst)
  out.append({'definition_id':x,'definition_sha256':sha(can[x]),'package':pkg,'version':o['version'],'locked_dependency':lock.get(pkg),'edges':edges})
 return sorted(out,key=lambda x:x['definition_id'])

def binding_facts(s,d,req):
 ds=base.canonical_defs(s);sites={z['call_node_id']:z for z in d['sites']};out={}
 for z in req['bindings']:
  i=z['call_node_id'];need(i in sites,'E_STALE','exact signature binding site missing');v=z['value']
  if v['op']=='const':continue
  owner=sites[i]['owner'];pid=v.get('id');need(v['op']=='ref'and isinstance(pid,str)and pid in ds[owner]['ports'],'E_PENDING','lock-local reproposal requires literal or exact declared input PortID; no guessed local binding')
  out[i]={'owner':owner,'port_id':pid,'declaration':ds[owner]['ports'][pid]}
 return out

def lock_delta(prev,s):
 old=prev['relation_report']['lock_revisions'];new=s['relation_report']['lock_revisions'];need(new[:len(old)]==old and len(new)-len(old)in (0,1),'E_PIN','exact accepted lock ancestry differs')
 prior=lockrows(prev);after=lockrows(s);need(set(prior)==set(after),'E_PIN','unexpected lock membership delta');changed=[{'id':i,'old':prior[i],'new':after[i]}for i in sorted(prior)if prior[i]!=after[i]]
 rows=new[len(old):]
 if changed:
  need(len(rows)==1 and rows[0]['base_program']==pin(prev) and rows[0]['before_provenance_sha256']==sha(provenance(prev)) and rows[0]['after_provenance_sha256']==sha(provenance(s)),'E_PIN','changed lock requires actual explicit accepted revision')
 else:need(not rows and canon(provenance(prev))==canon(provenance(s)),'E_PIN','old immutable lock provenance changed without explicit revision')
 allowed={}
 if rows:
  draft=rows[0]['draft']
  for z in draft['app_call_retargets']:
   a=z['old_target'];b=z['new_target'];oldid=a['package']+'@'+a['version']+'::'+a['def'];newid=b['package']+'@'+b['version']+'::'+b['def'];need(draft['definition_mapping'][oldid]==newid,'E_PIN','actual explicit lock target mapping differs')
   allowed[(z['definition_id'],tuple(z['path']))]=(oldid,newid,rows[0]['draft_sha256'])
 return changed,allowed

def shell(node,key):
 if isinstance(node,dict):need(key in node,'E_STALE','ancestor child changed');return {k:v for k,v in node.items()if k!=key}
 if isinstance(node,list):need(type(key)is int and 0<=key<len(node),'E_STALE','ancestor position changed');return {'length':len(node),'other_items':[[i,v]for i,v in enumerate(node)if i!=key]}
 raise Error('E_STALE','ancestor structure changed')

def context_changes(prev,s,d,allowed):
 a=base.canonical_defs(prev);b=base.canonical_defs(s);out=[]
 for z in d['sites']:
  f=z['owner'];path=tuple(z['path'])
  need(f in a and f in b,'E_STALE','actual app caller definition disappeared')
  for j,k in enumerate(path):
   pp=path[:j];old=at(a[f],pp);new=at(b[f],pp);x=shell(old,k);y=shell(new,k)
   if canon(x)==canon(y):continue
   # Only the explicitly accepted lock revision may change an enclosing
   # canonical call target. Every other sibling/ancestor fact must be exact.
   if (f,pp) in allowed and isinstance(old,dict)and isinstance(new,dict) and old.get('op')==new.get('op')=='call':
    o,n,digest=allowed[f,pp]
    need(old.get('target')==o and new.get('target')==n and isinstance(x,dict)and isinstance(y,dict)and canon({**x,'target':n})==canon(y),'E_CONFLICT','enclosing call differs beyond explicitly accepted lock retarget')
    out.append({'definition_id':f,'path':list(pp),'old_target':o,'new_target':n,'accepted_lock_draft_sha256':digest,'local_site_node_id':z['call_node_id']})
   else:raise Error('E_CONFLICT','local call ancestor or sibling changed outside explicit accepted lock mapping')
 return out

def compare_candidate(a,pa,b,pb,d):
 x,px,_=base.wire_from_direct(a);y,py,_=base.wire_from_direct(b);_,da=base.up.views(x);_,db=base.up.views(y)
 f=d['design']['definition_id'];need(canon(da[f])==canon(db[f]),'E_DIFF','reproposed local helper ABI behavior differs')
 for z in d['sites']:
  i=z['call_node_id'];l=base.tn.resolve(pa['identity_registry'],i);r=base.tn.resolve(pb['identity_registry'],i);need(l['definition_id']==r['definition_id']==z['owner']and canon(at(da[z['owner']],l['path']))==canon(at(db[z['owner']],r['path'])),'E_DIFF','reproposed local call edge behavior differs')
 return {'old_provisional_ports':[i for i,v in px['live'].items()if v['definition_id']==f and v['name']==d['design']['new_port']],'current_proposed_ports':[i for i,v in py['live'].items()if v['definition_id']==f and v['name']==d['design']['new_port']]}

def reconcile(ws,oldpin,newpin,req,token,max_bytes):
 need(ws.kind=='flat'and ws.c.get('edit_profile')==locked.PROFILE and type(ws.impl.profile)is locked.Profile,'E_SCOPE','exact ordinary lock revision authority required')
 need(req.get('op')=='standard_signature_add_v1','E_UNSUPPORTED','only explicit local signature edit across accepted lock revisions; lock upgrade itself requires fresh explicit design')
 need(type(max_bytes)is int and 4096<=max_bytes<=262144,'E_RESOURCE','bounded exact lock reproposal output')
 old=ws.read(oldpin,historical=True);cur=ws.read(newpin)
 need(oldpin['store_id']==newpin['store_id']and type(oldpin['revision'])is int and type(newpin['revision'])is int and 0<newpin['revision']-oldpin['revision']<=MAX_HISTORY,'E_STALE','same StoreID and bounded newer accepted history required')
 p=ws.impl.profile;oc,op,or_=p.plan(old,req);need(or_['preview_token']==token,'E_STALE','exact historical original preview token differs')
 od,_=base.signature_design(old,req['design']);need(sha(od)==req['draft_sha256'],'E_STALE','exact old signature draft')
 target=od['design']['definition_id'];need(target.split('::',1)[0]==appcoord(old),'E_SCOPE','app-owned signature only; never edits locked dependencies')
 need(all(z['owner'].split('::',1)[0]==appcoord(old)for z in od['sites']),'E_SCOPE','all touched call sites must be app-owned')
 deps=dependency_facts(old,target);refs=binding_facts(old,od,req);history=[];chain=[cur];v=cur
 while v['revision']>old['revision']:
  v=ws.impl.historical(old['store_id'],v['revision']-1,v['parent']);chain.append(v)
 need(pin(v)==oldpin,'E_STALE','exact accepted ancestry differs')
 prev=old;last=None;lock_changes=[];retargets=[]
 for v in reversed(chain[:-1]):
  actual,allowed=lock_delta(prev,v);lock_changes.extend(actual)
  try:
   now=dependency_facts(v,target)
   need(canon(now)==canon(deps),'E_CONFLICT','selected local target dependency closure/locked version changed; no automatic guessing')
   nd,_=base.signature_design(v,req['design'])
   need(canon(normalized(nd))==canon(normalized(od)),'E_CONFLICT','old selected signature/call site facts changed')
   need(canon(binding_facts(v,nd,req))==canon(refs),'E_CONFLICT','explicit selected binding source changed')
   mapped=context_changes(prev,v,od,allowed);retargets.extend(mapped)
  except Error as e:
   try:current_deps=dependency_facts(v,target) if target in base.canonical_defs(v)else []
   except Error as dep_error:current_deps={'unresolved':True,'code':dep_error.code,'error':str(dep_error)}
   out={'ok':False,'code':'E_CONFLICT','error':str(e),'source_error_code':e.code,'base_program':oldpin,'current_program':newpin,'conflict_program':pin(v),'old_dependency_facts':deps,'current_dependency_facts':current_deps,'accepted_lock_changes':lock_changes,'committed':False}
   need(len(canon(out))+1<=max_bytes,'E_BUDGET','bounded conflict output');return out,1
  history.append({'program':pin(v),'same_local_dependencies':True,'same_exact_signature_sites':True,'explicit_enclosing_retargets':mapped})
  prev=v;last=nd
 need(lock_changes and last is not None,'E_SCOPE','actual intervening accepted lock revision required')
 newreq=copy.deepcopy(req);newreq['draft_sha256']=sha(last);nc,np,nr=p.plan(cur,newreq)
 need(canon(nr['library_lock_provenance'])==canon(provenance(cur))and canon(nr['lock_revisions'])==canon(cur['relation_report']['lock_revisions']),'E_LIBRARY_LOCK','candidate would change current accepted lock authority')
 alloc=compare_candidate(oc,or_,nc,nr,od)
 reg=cur['relation_report']['identity_registry'];accepted=set(reg['live'])|set(reg['retired'])
 old_n=or_['change']['allocated_node_ids'];new_n=nr['change']['allocated_node_ids'];need(not(accepted&set(new_n)),'E_DIFF','new provisional node identity collides with accepted lock authority')
 accepted_ports={i for fn in base.canonical_defs(cur).values()for i in fn['ports']}|set(cur['source']['retired_ports'])
 need(not(accepted_ports&set(alloc['current_proposed_ports'])),'E_DIFF','new provisional static PortID collides with accepted authority')
 ws.read(newpin)
 out={'ok':True,'status':'reproposed_checked_candidate_execution_pending','base_program':oldpin,'current_program':newpin,'historical_preview_token':token,'new_request':newreq,'new_preview':nr,'accepted_lock_changes':lock_changes,'explicit_enclosing_retargets':retargets,'unchanged_local_dependency_facts':deps,'history_checks':history,'provisional_port_allocations':alloc,'old_provisional_node_ids':old_n,'new_provisional_node_ids':new_n,'old_provisional_nodes_now_accepted':sorted(set(old_n)&accepted),'accepted_identity_rebound':False,'old_lock_sha256':sha(provenance(old)['ordinary_lock']),'current_lock_sha256':sha(provenance(cur)['ordinary_lock']),'candidate_lock_sha256':sha(nr['library_lock_provenance']['ordinary_lock']),'dependency_version_selected_by_reproposal':False,'committed':False,'scope':'exact local target and caller subtree only; enclosing target change is prior explicit accepted lock mapping, not guessed; fresh original source/IR/native Gate and CAS required'}
 need(len(canon(out))+1<=max_bytes,'E_BUDGET','bounded exact lock reproposal output');return out,0
