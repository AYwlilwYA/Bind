"""One actual V55 constructor for fresh external source; no new IDs inferred.

Only official adapter's resolved static DefID/name wire is wrapped. Its wire is
temporary compatibility transport, never the canonical published authority.
Reverse returns to that exact wire only after verified direct identity decode.
"""
from pathlib import Path
import hashlib,sys,copy
from normalize_translation_candidate import candidate,transport_for_evidence,Refusal
PINS={'standard_direct_large.py':'2cd8e8ccbeb450fc5507bad493c531cadbbaacde67ecbd85c42b8db574bb0d08','standard_large_project.py':'8313dd3fe0b03535e23ed60cfecf8d9e7e023bb624f6d8be8a1fe4fd667644ae','standard_bundle_nodes.py':'64d4dac83c8a11438666f7174a74e1655f1946e088c3319b3ccf0e2e06dde9f9','standard_semantic_nodes.py':'4fb2c2ad4e7f5f5d18c95469705245e2a4f24524fd0f3b2fb4e96d2c5098e4c8'}
def mod():
 here=Path(__file__).resolve().parent;root=here.parent
 # Same exact installed module used by actual public standard preflight.
 for n,digest in PINS.items():
  if not (here/n).is_file()or hashlib.sha256((here/n).read_bytes()).hexdigest()!=digest:raise Refusal('E_ENGINE','exact V55 standard constructor component differs: '+n)
 for p in (root/'bind-flat-authority-next/src',root/'bind-bundle-authority-probe',root/'bind-object-model-v30-next',root/'bind-object-model-unify'):
  if str(p)not in sys.path:sys.path.insert(0,str(p))
 import standard_direct_large as dp
 return dp
def initial(wire):
 d=mod();orig,defs=d.up.views(wire);pr=d.tp.initial(d.bn.port_view(defs));source=d.direct_from_wire(wire,pr);w2,r2,_=d.wire_from_direct(source)
 d.need(d.canon(pr)==d.canon(r2),'E_DIFF','actual fresh canonical constructor did not exactly invert registry')
 # Existing canonical compiler view may normalize a same-package qualified
 # target object into its equal local DefID string. Compare only that one
 # exact static reference spelling; reject all other wire changes.
 aliases=[]
 def diff(a,b,owner,path):
  if type(a)is type(b) and a==b:return
  if isinstance(a,dict) and isinstance(b,dict):
   d.need(set(a)==set(b),'E_DIFF','exact original wire object shape differs')
   for k in a:
    if k=='target' and a.get('op')==b.get('op') and a.get('op')in ('call','closure') and d.stable_target(owner,a[k])==d.stable_target(owner,b[k]):
     if a[k]!=b[k]:aliases.append({'owner':owner,'path':path+[k],'qualified_target':d.stable_target(owner,a[k])})
    else:diff(a[k],b[k],owner,path+[k])
  elif isinstance(a,list) and isinstance(b,list) and len(a)==len(b):
   for i,(x,y)in enumerate(zip(a,b)):diff(x,y,owner,path+[i])
  else:d.need(False,'E_DIFF','actual fresh canonical wire differs outside exact static target spelling')
 if d.canon(wire)!=d.canon(w2):
  ds1=d.defs_raw(wire);ds2=d.defs_raw(w2);d.need(set(ds1)==set(ds2),'E_DIFF','original exact definition identities differ')
  w1_meta=copy.deepcopy(wire);w2_meta=copy.deepcopy(w2)
  for s in (w1_meta,w2_meta):
   for p in s['packages']:
    if 'defs'in p:p['defs']={}
    for m in p.get('modules',{}).values():
     if 'defs'in m:m['defs']={}
  d.need(d.canon(w1_meta)==d.canon(w2_meta),'E_DIFF','canonicalization changed original program envelope')
  for owner,a in ds1.items():diff(a,ds2[owner],owner,[])
  d.need(bool(aliases),'E_DIFF','unproved original wire canonicalization')
 return source,pr,w2,aliases

def fresh(old,**kw):
 d=mod();wire,mig=candidate(old,**kw)
 try:source,pr,w2,aliases=initial(wire)
 except d.Error as e:raise Refusal(e.code,'actual direct standard constructor refused: '+str(e))from e
 direct_sha=d.sha(source)
 # Map old ABI name to newly assigned exact PortID; metadata is evidence only.
 edges=[]
 def scan(x,owner,path):
  if isinstance(x,list):
   for i,v in enumerate(x):scan(v,owner,path+[i])
  elif isinstance(x,dict):
   if x.get('op')in ('const','const_int'):return
   if x.get('op')in ('call','closure'):
    key='args'if x['op']=='call'else'captures';edges.append({'owner':owner,'path':path,'target':x['target'],'ordered_port_ids':[v['port_id']for v in x[key]]})
   for k,v in x.items():scan(v,owner,path+[k])
 for owner,fn in sorted(d.defs_raw(source).items()):scan(fn['body'],owner,['body'])
 mig={**mig,'ordered_static_edge_proof_sha256':d.sha(edges),'ordered_static_call_count':len(edges),'schema':'bind-external-standard-direct-candidate-v1','candidate_source_sha256':direct_sha,'compatibility_wire_sha256':d.sha(w2),'original_packaged_wire_sha256':mig['candidate_source_sha256'],'equivalent_static_target_spellings':aliases,'encoding_scope':'actual frozen V55 direct static PortID source; existing unresolved dynamic callable interface remains explicit named compatibility','fresh_port_identity_count':len(pr['live']),'fresh_port_identity_registry_sha256':d.sha(pr),'port_identity_allocation':'existing V55 initial once for new source, not previous ProgramPin migration','direct_source_exact_wire_inverse':True,'direct_source_exact_registry_inverse':True}
 return source,mig

def decode(s):
 d=mod()
 # Explicit latest direct source; never silently treat historical named source
 # as new canonical fresh one on reverse.
 d.need(s.get('port_encoding')==d.ENC,'E_SCHEMA','exact direct-static-v1 source required for fresh standard foreign projection')
 return d.wire_from_direct(s)

def inverse_wire_migration(mig):
 d=mod();d.need(mig.get('schema')=='bind-external-standard-direct-candidate-v1' and mig.get('direct_source_exact_wire_inverse')is True and mig.get('direct_source_exact_registry_inverse')is True,'E_PIN','exact prior fresh direct-origin evidence required')
 return {**mig,'candidate_source_sha256':mig['compatibility_wire_sha256']}

def restore_with_registry(wire,registry,labels,field_tombstones,expected):
 d=mod();out=d.direct_from_wire(wire,registry,labels,field_tombstones);w2,r2,l2=d.wire_from_direct(out)
 d.need(d.canon(w2)==d.canon(wire) and d.canon(r2)==d.canon(registry) and d.canon(l2)==d.canon(labels) and d.canon(out)==d.canon(expected),'E_ROUNDTRIP','actual foreign reimport not exact current canonical unique authority')
 return out

def checked_transport_for_target(s):
 # Use the same exact direct constructor and standard lower path used by the
 # public checker. Targets with roles are deliberately excluded until their
 # role meaning has an explicitly reviewed target-language mapping.
 d=mod();wire,_,_=decode(s);d.need(wire['types']=={} and wire['role_scope']==[] and s['retired_fields']=={},'E_SCOPE','foreign executable projection has no reviewed role scope mapping')
 lowered=d.up.lower(wire)
 d.need(d.canon(lowered)==d.canon(transport_for_evidence(wire)),'E_PIN','closed target transport differs from actual standard lowering')
 return lowered

def qualify_target_transport(lowered):
 """Old scalar C converter expects all call targets as coordinate objects.
 Explicitly qualify only existing static same-package call IDs using the
 actual V55 resolver; never guess dynamic targets. Executable target caller
 must independently check the whole original/qualified IR byte equality.
 """
 d=mod();q=copy.deepcopy(lowered);ds=d.defs_raw(q);rows=[]
 def walk(x,owner):
  if isinstance(x,list):
   for y in x:walk(y,owner)
  elif isinstance(x,dict):
   if x.get('op')in ('const','const_int'):return
   if x.get('op')=='call' and isinstance(x.get('target'),str):
    target=d.stable_target(owner,x['target']);d.need(target in ds,'E_REF','exact local static target absent')
    coord,n=target.split('::',1);p,v=coord.split('@',1)
    x['target']={'package':p,'version':v,'def':n};rows.append({'owner':owner,'qualified_DefID':target})
   for y in x.values():walk(y,owner)
 for f,fn in ds.items():walk(fn['body'],f)
 return q,rows
