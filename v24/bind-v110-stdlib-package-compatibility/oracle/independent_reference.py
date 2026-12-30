"""Independent fixed range compatibility review, no Bind execution or resolver."""
import re
def v(k,x):return {'case':k,'value':x}
def error(k,i=-1,p=''):return v('Error',dict(kind=k,index=i,id=p))
def label(x):return 1<=len(x.encode())<=128
def digest(x):return bool(re.fullmatch('[0-9a-f]{64}',x))
def version(x):
 if not label(x):return None
 m=re.fullmatch(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?',x)
 if not m:return None
 major,minor,patch,pre,build=m.groups();pre=pre.split('.')if pre else [];build=build.split('.')if build else []
 if len(pre)>32 or len(build)>32 or any(len(x)>64 for x in [major,minor,patch,*pre,*build])or any(x.isdigit()and len(x)>1 and x[0]=='0'for x in pre):return None
 return (int(major),int(minor),int(patch),1 if not pre else 0,tuple((0,int(x))if x.isdigit()else(1,x)for x in pre))
def evaluate(candidates,requirements,current):
 if len(candidates)>64:return error('candidate_count')
 if len(requirements)>64:return error('requirement_count')
 if len(current)>32:return error('current_count')
 locked={}
 for i,p in enumerate(current):
  k=p['id']
  if not label(k)or not label(p['coordinate_version']):return error('current_identity',i,k)
  if not digest(p['canonical_sha256']):return error('current_digest',i,k)
  if k in locked:return error('duplicate_current',i,k)
  locked[k]=p
 reqs={}
 for i,q in enumerate(requirements):
  k=q['id']
  if not label(k)or not label(q['requester']):return error('requirement_identity',i,k)
  lo=version(q['lower']);hi=version(q['upper'])
  if lo is None:return error('lower_semver',i,k)
  if hi is None:return error('upper_semver',i,k)
  if lo>hi:return error('range',i,k)
  if any(old['requester']==q['requester']for _,old,_,_ in reqs.get(k,[])):return error('duplicate_requirement',i,k)
  reqs.setdefault(k,[]).append((i,q,lo,hi))
 seen=set();versions=[]
 for i,p in enumerate(candidates):
  k=p['id'];coord=p['coordinate_version'];sha=p['canonical_sha256']
  if not label(k)or not label(coord):return error('candidate_identity',i,k)
  if not digest(sha):return error('candidate_digest',i,k)
  sem=version(p['semver'])
  if sem is None:return error('candidate_semver',i,k)
  if (k,coord)in seen:return error('duplicate_candidate',i,k)
  seen.add((k,coord));old=locked.get(k)
  if old and old['coordinate_version']==coord and old['canonical_sha256']!=sha:return error('locked_digest_conflict',i,k)
  versions.append(sem)
 out=[];comparisons=0
 for i,(p,sem)in enumerate(zip(candidates,versions)):
  k=p['id'];old=locked.get(k);state='not_locked'if old is None else ('same_exact_lock'if old['coordinate_version']==p['coordinate_version']else'different_version')
  failed=[];qs=reqs.get(k,[])
  for j,q,lo,hi in qs:
   if comparisons>=256:return error('comparison_budget',i,k)
   comparisons+=1
   if not ((sem>lo or(q['include_lower']and sem==lo))and(sem<hi or(q['include_upper']and sem==hi))):failed.append(j)
  status='unconstrained'if not qs else ('blocked'if failed else 'eligible')
  out.append(dict(candidate=p,lock_state=state,matched_constraints=len(qs),failed_requirement_indices=failed,status=status))
 groups=[]
 for k,qs in reqs.items():
  matching=[x for x in out if x['candidate']['id']==k];eligible=sum(x['status']=='eligible'for x in matching)
  status='no_candidate'if not matching else ('compatible_options'if eligible else'no_compatible_candidate')
  groups.append(dict(id=k,candidate_count=len(matching),eligible_count=eligible,required_count=len(qs),status=status))
 return v('Ok',dict(candidates=out,packages=groups,comparisons=comparisons,current=current))
