"""Explicit external translator candidate -> Bind 0.1 standard source envelope.
No execution, source language inference, IR conversion, workspace mutation,
implicit legacy migration or authority claim. Actual standard Gate owns admission."""
from __future__ import annotations
import copy,hashlib,json,re
SCHEMA='bind-standard-bundle-v0.1'
NORMATIVE_SHA='a89f4c878f649afe7d8a2b0b69dcefcc20fb57cb742d03e8f2c5e71884244bd3'
ID=re.compile(r'[A-Za-z][A-Za-z0-9_.-]{0,127}\Z')
VERSION=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\Z')
class Refusal(ValueError):
 def __init__(self,code,message):super().__init__(message);self.code=code
def need(x,code,msg):
 if not x:raise Refusal(code,msg)
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(x):return hashlib.sha256(canon(x)).hexdigest()
def coord(id,version):
 need(isinstance(id,str)and ID.fullmatch(id)and isinstance(version,str)and VERSION.fullmatch(version)and version.lower()not in ('latest','head','stable'),'E_COORD','exact package/version required')
 return id,version
def partition(p):
 out={}
 for n,d in p.get('defs',{}).items():
  need(n not in out,'E_DEF','duplicate local DefID');out[n]=('package',d)
 for mod,m in p.get('modules',{}).items():
  for n,d in m.get('defs',{}).items():
   need(n not in out,'E_DEF','duplicate module DefID');out[n]=(mod,d)
 return out
def candidate(source,*,expected_source_sha256,package=None,version=None,module_map=None,exports=None,entry=None,locked_bundle=None,source_origin_sha=None):
 """Only deterministic explicit object packaging. The return envelope is an
 unadmitted candidate and cannot authorize the standard workspace or runtime.
 source_origin_sha points to a separate external translation proof/map;
 no foreign dialect/ABI or provenance embedded as new language semantics.
 """
 need(isinstance(source,dict),'E_SCHEMA','actual translator source object required');original=sha(source)
 need(isinstance(expected_source_sha256,str)and expected_source_sha256==original,'E_PIN','exact translator output candidate hash required')
 need(source_origin_sha is None or isinstance(source_origin_sha,str)and re.fullmatch('[0-9a-f]{64}',source_origin_sha),'E_PIN','exact optional prior origin evidence hash')
 if source.get('schema')==SCHEMA:raise Refusal('E_STANDARD','source already standard; no migration of an existing ProgramPin')
 if source.get('schema')==1:
  need(set(source)=={'schema','entry','defs'}and isinstance(source['defs'],dict)and source['entry']in source['defs'],'E_SCOPE','legacy flat source must be exactly closed standalone ordinary graph; do not omit constraints/imports')
  coord(package,version);need(entry==source['entry'],'E_ENTRY','exact explicitly selected original DefID required')
  need(isinstance(module_map,dict)and set(module_map)==set(source['defs']) and all(isinstance(v,str)and v and len(v)<=1024 for v in module_map.values()),'E_MODULE','explicit module mapping for every original DefID')
  need(isinstance(exports,list)and len(set(exports))==len(exports)and set(exports)<=set(source['defs'])and entry in exports,'E_EXPORT','explicit original exported DefIDs including entry required')
  need(locked_bundle is None,'E_SCOPE','closed flat graph cannot silently add libraries')
  mods={}
  for f,d in source['defs'].items():mods.setdefault(module_map[f],{'defs':{}})['defs'][f]=copy.deepcopy(d)
  app={'id':package,'version':version,'exports':exports.copy(),'modules':mods}
  b={'schema':'bind-bundle-v1','entry':{'package':package,'version':version,'def':entry},'packages':[app]}
  need({f:d for f,(_,d)in partition(app).items()}==source['defs'],'E_IDENTITY','ordinary definition data changed in packaging')
  mode='explicit_closed_flat_to_ordinary_package'
 elif source.get('schema')=='bind-bundle-v1':
  need(set(source)=={'schema','entry','packages'} and all(x is None for x in (package,version,module_map,exports,entry,locked_bundle)),'E_SCOPE','existing bundle exact package/entry; no overrides')
  b=copy.deepcopy(source);mode='exact_bundle_envelope'
 else:
  need(set(source)<={'id','version','exports','defs','modules','imports'}and 'id'in source and 'version'in source and 'exports'in source and (source.get('defs')or source.get('modules')),'E_SCHEMA','ordinary package or exact bundle required')
  coord(source['id'],source['version']);need(all(x is None for x in (package,version,module_map,exports))and isinstance(entry,str) and entry in source['exports'],'E_ENTRY','existing package exact explicit entry required')
  need(isinstance(locked_bundle,dict)and set(locked_bundle)=={'schema','entry','packages'} and locked_bundle['schema']=='bind-bundle-v1'and locked_bundle['entry']=={'package':source['id'],'version':source['version'],'def':entry}and [p for p in locked_bundle['packages']if p['id']==source['id']and p['version']==source['version']]==[source],'E_LOCK','actual existing library_lock.assemble result required; never infer dependencies')
  b=copy.deepcopy(locked_bundle);mode='exact_assembled_package_envelope'
 need(isinstance(b['packages'],list)and b['packages'],'E_SCHEMA','actual package set required')
 c={'schema':SCHEMA,'entry':copy.deepcopy(b['entry']),'packages':copy.deepcopy(b['packages']),'types':{},'role_scope':[]}
 ids={};coordinates=set()
 for p in c['packages']:
  id,v=coord(p.get('id'),p.get('version'));need((id,v)not in coordinates,'E_COORD','duplicate package');coordinates.add((id,v))
  for f,(mod,d)in partition(p).items():
   q=id+'@'+v+'::'+f;need(q not in ids,'E_DEF','duplicate qualified DefID');ids[q]={'local_DefID':f,'module':mod,'definition_sha256':sha(d)}
 root=c['entry'];need(set(root)=={'package','version','def'}and root['package']+'@'+root['version']+'::'+root['def']in ids,'E_ENTRY','actual standard root missing')
 rec={'schema':'bind-external-standard-candidate-v1','status':'unadmitted_candidate_requires_actual_standard_gate','normative_standard_sha256':NORMATIVE_SHA,'encoding_scope':'historical named-edge encoding preserved; no normative direct PortID proof','source_origin_sha256':source_origin_sha,'source_object_sha256':original,'ordinary_bundle_sha256':sha(b),'candidate_source_sha256':sha(c),'mode':mode,'definition_id_map':ids,'package_layout':[{ 'id':p['id'],'version':p['version'],'exports':copy.deepcopy(p['exports']),'modules':sorted(p.get('modules',{}))}for p in c['packages']],'types_inferred':False,'role_scope_inferred':False,'historical_source_unchanged':True,'legacy_pin_not_carried_forward':True,'source_language_semantics_added':False,'workspace_mutated':False}
 return c,rec
def transport_for_evidence(c):
 """Read-only derived historical ordinary bundle for independent proof.
 Actual standard lower/engine is authoritative; this is not standard Gate."""
 need(set(c)=={'schema','entry','packages','types','role_scope'}and c['schema']==SCHEMA and c['types']=={}and c['role_scope']==[],'E_SCOPE','only empty explicit role additions')
 return {'schema':'bind-bundle-v1','entry':copy.deepcopy(c['entry']),'packages':copy.deepcopy(c['packages'])}
def inverse_for_legacy_flat(c,receipt,prior_source):
 """Recover mapped flat graph for existing language-specific inverse adapter.
 Requires exact historical source and same package/module membership; no
 external target additions, standard role meaning or unrepresentable edits.
 Adapter must actual reimport and normalize equality before delivery.
 """
 need(receipt['mode']=='explicit_closed_flat_to_ordinary_package'and receipt['source_object_sha256']==sha(prior_source),'E_PIN','exact prior historical translation and receipt')
 need(set(c)=={'schema','entry','packages','types','role_scope'}and c['schema']==SCHEMA and c['types']=={}and c['role_scope']==[]and len(c['packages'])==1,'E_SCOPE','no role/library change in flat source inverse')
 p=c['packages'][0];layout=receipt['package_layout'];need(len(layout)==1 and set(p)=={'id','version','exports','modules'}and {'id':p['id'],'version':p['version'],'exports':p['exports'],'modules':sorted(p['modules'])}==layout[0]and all(isinstance(v,dict)and set(v)=={'defs'}for v in p['modules'].values()),'E_SCOPE','package/export/module envelope changed; no silent dropped data')
 root=c['entry'];need(root=={'package':p['id'],'version':p['version'],'def':prior_source['entry']}and root['def'] in p.get('exports',[]),'E_ENTRY','exact root identity')
 ds=partition(p);ids=receipt['definition_id_map'];need(set(ds)==set(prior_source['defs'])and len(ids)==len(ds),'E_IDENTITY','source definition set changed')
 for f,(mod,d)in ds.items():
  k=p['id']+'@'+p['version']+'::'+f
  need(k in ids and ids[k]['module']==mod and ids[k]['local_DefID']==f,'E_IDENTITY','ordinary package/module/DefID changed')
 return {'schema':1,'entry':prior_source['entry'],'defs':{f:copy.deepcopy(d)for f,(_,d)in ds.items()}}
