"""Explicit source-local own-graph cold start. Original GraphMove/Gate/CAS."""
from pathlib import Path
import hashlib,importlib,json,os,copy
from types import SimpleNamespace

SCHEMA='bind-local-source-own-graph-review-v1'
LOCATOR='bind-local-source-own-graph-locator-v1'
RECOVERY='bind-local-source-own-graph-recovery-v1'
ORIGIN='bind-local-source-own-graph-origin-v1'
PINS={
 'standard_statement_project':'91582ac7dba4257077942bce860122c33b7c15f4b56914a10ce7a1406d4778ba',
 'standard_definition_project':'36953f3c615b35971af3a9a5e9c60b2ee1561d8710e8f51fcb21d033b46d5a88',
 'standard_existing_definition_project':'26be3628ef4d4e17d7311b7969b20c13dd8e6d4bb8b445e182cfeb4dbd9a5dcc',
 'standard_control_clipboard_project':'2b19ae194a1acba0bdc0da963832dd9e3a95c2fd89babba6c2d441f800f5e07e',
 'standard_signature_lifecycle':'5052a1b241ab12e7d79e1f3c8acd749f17c0dd2cc264cd88a33bbbf4e64fb5c2',
 'standard_graph_move':'78dee46c59695f84357e0f16b302e08522b10c11cd0fd780e2adc92da300c433',
 'source_local_locked':'874e319637bd6705273df9684c06b203b9d0adf434728cf45327c0ac4cd4c9f8',
 'project_multifile_text':'90a0f52cf478c1ab5a5b45cd313a8ddc8bda195effb761052101eb95dae26565',
 'project_policy_transition_review':'73a1db0f9c4f5db375a83d1acce3420d2095655d856f4d0d428639fe0ae9648a',
 'source_core_build':'79d783401d9fefd4dca8d6dda2c3e823edb119bc0b2e598a0365ccd82d7cbfa6',
 'standard_direct_large':'2cd8e8ccbeb450fc5507bad493c531cadbbaacde67ecbd85c42b8db574bb0d08'}
KEYS=dict(zip(list(PINS)[:6],('stable_statement_editor','definition_lifecycle_editor','existing_definition_migration_editor','graph_control_clipboard_editor','static_signature_lifecycle','graph_relocation_editor')))
INPUTS_SHA='374457c92d398ad8accf878bcebd2e0ad9c4c4e7f6ce3e3e36815e2e20f36ef5'
MAX=8*1024*1024
HERE=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def digest(x):return sha(canon(x))
def load(need,adapter_sha):
 paths={n:HERE/(n+'.py') for n in PINS}
 def exact(p,h):
  need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1 and sha(p.read_bytes())==h,'E_ENGINE','exact own-graph source component '+p.name)
 exact(Path(__file__).resolve(),adapter_sha)
 for n,p in paths.items():exact(p,PINS[n])
 exact(HERE/'SOURCE-CORE-INPUTS.json',INPUTS_SHA)
 ms={n:importlib.import_module(n)for n in paths}
 for n,p in paths.items():
  need(Path(ms[n].__file__).absolute()==p,'E_ENGINE','exact loaded own-graph module '+n);exact(p,PINS[n])
 exact(Path(__file__).resolve(),adapter_sha)
 L=ms['source_local_locked'];G=ms['standard_graph_move'];D=ms['standard_direct_large'];M=ms['project_multifile_text'];C=ms['project_policy_transition_review']
 need(G.base is D and G.prev is ms['standard_signature_lifecycle'] and G.clip is ms['standard_control_clipboard_project'] and G.st is ms['standard_statement_project'] and G.prev.prev is G.clip and G.clip.previous is ms['standard_existing_definition_project'] and G.clip.v is ms['standard_definition_project'] and G.clip.previous.v is G.clip.v and G.clip.v.st is G.st and G.st.base is D and G.clip.v.base is D and G.clip.previous.base is D,'E_ENGINE','exact graph move chain')
 def scope(s):
  L.require_scope(s)
  ds=D.defs_raw(s);e=s['entry'];root=e['package']+'@'+e['version']+'::'+e['def']
  coords=sorted({f.split('::')[0]for f in ds});packages=[p['id']+'@'+p['version'] for p in s['packages']]
  need(root in ds and 1<=len(coords)<=64 and len(coords)==len(packages) and set(coords)==set(packages) and len(ds)<=4096,'E_SCOPE','explicit all-own nonempty package graph')
  return {'schema':ORIGIN,'owned_coordinates':coords,'entry':root}
 def validate(s,origin):
  need(type(origin)is dict and set(origin)=={'schema','owned_coordinates','entry','initial_source_sha256'} and isinstance(origin['initial_source_sha256'],str) and len(origin['initial_source_sha256'])==64,'E_PIN','exact graph origin')
  need(scope(s)=={k:v for k,v in origin.items()if k!='initial_source_sha256'},'E_SCOPE','original owned package/root scope must remain exact')
 class Engine(G.Engine):
  def __init__(self,policy,att,expected):
   L.LocalEngine.__init__(self,policy,att,expected)
   extra={KEYS[n]:paths[n]for n in KEYS}
   self.components.update(extra);self.pins.update({KEYS[n]:PINS[n]for n in KEYS})
   self.components['local_own_graph_adapter']=Path(__file__).resolve();self.pins['local_own_graph_adapter']=adapter_sha
   self.verify_pins()
  def prepare(self,s,rev):
   scope(s);return super().prepare(s,rev)
 class Profile(G.Profile):
  local_own_graph=True
  def __init__(self,policy,att,expected):
   self.policy=policy;self.engine=Engine(policy,att,expected);self.before_snapshot=None
  def initialize(self,s):
   origin={**scope(s),'initial_source_sha256':digest(s)}
   g,r=super().initialize(s);return g,{**r,'local_graph_origin':origin}
  def verify_snapshot(self,s):
   origin=s['relation_report'].get('local_graph_origin');validate(s['source'],origin)
   if s['revision']==1:need(origin['initial_source_sha256']==digest(s['source']),'E_PIN','exact initial local own graph')
   return super().verify_snapshot(s)
  def plan(self,s,req):
   need(req.get('op') in ('standard_replace_leaf_v1','standard_statement_insert_v1',G.ORDER),'E_SCOPE','bounded own-graph existing edit operations only')
   origin=s['relation_report']['local_graph_origin'];validate(s['source'],origin)
   b,p,r=super().plan(s,req);validate(b,origin)
   r['local_graph_origin']=copy.deepcopy(origin);r.pop('preview_token');r['preview_token']=digest(r)
   return b,p,r
  def snapshot(self,source,rev,id,parent,receipt,report):
   s=super().snapshot(source,rev,id,parent,receipt,report);self.verify_snapshot(s)
   if self.before_snapshot is not None:self.before_snapshot(s)
   return s
 def query(s,req):
  need(req.get('relation') in ('standard-project','standard-definition','standard-ports','standard-refs','node','node-list','standard-block','standard-graph-edit-history'),'E_SCOPE','bounded original own-graph queries only')
  return G.query(s,req)
 return Profile,scope,query,M,C

def invoke(a,*,root,cli,get_flat_project,read_json,pin_validate,need,publish_files):
 root=Path(root).resolve();cli=Path(cli).resolve()
 Policy,_,_,_,_=get_flat_project('standard-0.1-workbench-direct-large-locked')
 import source_local_workspace as W
 need(Path(W.__file__).resolve()==HERE/'source_local_workspace.py','E_ENGINE','exact original source-local dispatcher')
 P,scope,_,M,C=load(need,W.GRAPH_SHA)
 def out(p):
  p=Path(p).absolute();need(p.resolve()==p and not p.is_relative_to(root) and p.parent.is_dir() and not os.path.lexists(p) and not M.reserved(p),'E_OUTPUT','fresh exact own-graph destination outside source')
  return p,M.directory(p.parent)
 def cap(p,limit=MAX,external=False):
  q,b,i=M.capture(p,limit);need(i['file_identity'][6]==1 and (not external or not q.is_relative_to(root)),'E_INPUT','single-link exact external input required')
  ob,z=C.capture(q,limit);need(ob==b and list(z)==i['file_identity'][:6],'E_STALE','own-graph input capture differs');return q,b,i
 def derive(sp,pp,att,attsha,dest,di):
  rows={}
  def add(p,limit=MAX,expected=None,external=False):
   q,b,i=cap(p,limit,external)
   if expected is not None:need(i['raw_sha256']==sha(b)==expected,'E_PIN','exact own-graph input component '+q.name)
   if q in rows:need(rows[q][0]==i,'E_STALE','duplicate captured path changed')
   else:
    need(all(i['file_identity'][:2]!=x[0]['file_identity'][:2]for x in rows.values()),'E_INPUT','distinct own-graph input inode')
    rows[q]=(i,limit,external)
   return q,b
  sp,sb=add(sp,external=True);pp,pb=add(pp,external=True);att,ab=add(att,65536,attsha,True)
  try:source=C.parse(sb);doc=C.parse(pb)
  except RecursionError:need(False,'E_RESOURCE','bounded JSON depth')
  for value in (source,doc):
   stack=[(value,0)];count=0
   while stack:
    item,depth=stack.pop();count+=1;need(depth<=96 and count<=300000,'E_RESOURCE','bounded JSON structure')
    if type(item)is dict:stack.extend((v,depth+1)for v in item.values())
    elif type(item)is list:stack.extend((v,depth+1)for v in item)
  # Parse bounded raw object input, original inverse is authoritative.
  need(len(sb)<=MAX and len(canon(source))<=MAX,'E_RESOURCE','bounded canonical own graph')
  origin={**scope(source),'initial_source_sha256':digest(source)}
  for n,h in PINS.items():add(HERE/(n+'.py'),MAX,h)
  add(HERE/'SOURCE-CORE-INPUTS.json',65536,INPUTS_SHA)
  add(HERE/'source_local_workspace.py');add(Path(__file__).resolve(),MAX,W.GRAPH_SHA);add(cli)
  for n,limit in [('compatibility.json',65536),('vm.cpp',MAX),('bind-core',64*1024*1024)]:add(att.parent/n,limit,external=True)
  policy=Policy(doc,digest(doc));profile=P(policy,att,attsha)
  for k,q in profile.engine.components.items():add(q,64*1024*1024,profile.engine.pins[k])
  need(profile.engine.core_sha==rows[att.parent/'bind-core'][0]['raw_sha256'],'E_PIN','exact captured local core')
  def watch():
   need(M.directory(dest.parent)==di,'E_STALE','own-graph output parent changed')
   for q,(i,limit,external)in rows.items():need(cap(q,limit,external)[2]==i,'E_STALE','own-graph reviewed input changed '+q.name)
  watch();pre=profile.engine.prepare(source,1);c=pre['check'];watch()
  need(c['effect_mask']==0 and c['independent_transport_verified'] is True and c['requires_atomic'] is False and c['may_pause'] is False,'E_SCOPE','actual original pure independent checked IR required')
  review={'schema':SCHEMA,'source':str(sp),'policy_path':str(pp),'policy':doc,'attestation':str(att),'attestation_sha256':attsha,'source_sha256':digest(source),'policy_sha256':policy.hash,'engine_pins_sha256':digest(profile.engine.pins),'checked_ir_sha256':c['checked_ir_sha256'],'graph_origin':origin,'destination':str(dest),'destination_parent':di,'captured_inputs':{str(q):i for q,(i,_,_)in rows.items()},'approval_granted':False,'workspace_created':False,'official_equivalence_claimed':False}
  return review,source,doc,watch
 if a.source_local_action=='graph-plan':
  dest,di=out(a.directory);rp,ri=out(a.review);need(dest!=rp,'E_OUTPUT','distinct review and workspace')
  r,_,_,watch=derive(a.graph_source,a.graph_policy,a.attestation,a.attestation_sha256,dest,di)
  raw=canon(r)+b'\n';need(len(raw)<=MAX,'E_RESOURCE','bounded review receipt');watch();need(M.directory(rp.parent)==ri,'E_STALE','review output parent changed');publish_files([(rp,raw)])
  q,z,_=cap(rp);need(q==rp and z==raw and M.directory(rp.parent)==ri,'E_OUTPUT','exact review output');watch()
  return {'ok':True,'review_file':str(rp),'review_sha256':sha(raw),'entry':r['graph_origin']['entry'],'owned_coordinates':r['graph_origin']['owned_coordinates'],'checked_ir_sha256':r['checked_ir_sha256'],'approval_granted':False,'workspace_created':False,'official_equivalence_claimed':False},0
 need(a.source_local_action=='start' and a.graph_review is True and a.accept_reviewed_rules is True and a.review is not None and a.review_sha256 is not None and not a.module_review and all(getattr(a,k,None)is None for k in ('attestation','attestation_sha256','package','entry','library_dir','library_lock','policy','approved_spec_sha256')),'E_INPUT','explicit own-graph reviewed rules and no manual inputs')
 rp,b,ri=cap(a.review,external=True);need(sha(b)==a.review_sha256,'E_PIN','exact own-graph review digest');old=C.parse(b);need(type(old)is dict and old.get('schema')==SCHEMA and old.get('approval_granted') is False,'E_PIN','exact non-approving graph review')
 dest,di=out(a.directory);r,source,doc,watch=derive(old['source'],old['policy_path'],old['attestation'],old['attestation_sha256'],dest,di)
 need(r==old and rp not in [Path(q)for q in r['captured_inputs']],'E_STALE','exact own-graph review changed')
 def reviewed_guard():
  watch();need(cap(rp,external=True)[2]==ri,'E_STALE','own-graph review changed')
 reviewed_guard()
 b=SimpleNamespace(source_local_action='start',directory=dest)
 reviewed={**r,'own_graph':True,'graph_source':source,'graph_policy':doc,'check_inputs':reviewed_guard}
 return W.invoke(b,root=root,cli=cli,get_flat_project=get_flat_project,read_json=read_json,pin_validate=pin_validate,need=need,publish_files=publish_files,reviewed=reviewed)
