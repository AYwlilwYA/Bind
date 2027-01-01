#!/usr/bin/env python3
"""Thin local ordinary Bind development workflow. The existing catalog, lock,
checker, Project Gate and CAS remain authoritative. No downloads or grants."""
import argparse,ctypes,errno,hashlib,importlib.util,json,os,subprocess,sys,tempfile,stat
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def fail(code,msg,detail=None):
 e=ValueError(msg);e.code=code;e.detail=detail;raise e
def need(x,msg,code='E_INPUT'):
 if not x:fail(code,msg)
def read(p):
 p=Path(p);need(p.is_file()and not p.is_symlink()and p.stat().st_size<=64*1024*1024,'bounded regular input required')
 raw=p.read_bytes()
 def unique(pairs):
  z={}
  for k,v in pairs:
   need(k not in z,'duplicate JSON key '+k);z[k]=v
  return z
 def bad(v):fail('E_INPUT','nonfinite JSON')
 return json.loads(raw,object_pairs_hook=unique,parse_constant=bad)
def write(p,x):
 p=Path(p)
 with p.open('xb')as f:f.write(canonical(x)+b'\n')
def publish_dir(src,dst):
 # Existing Linux toolchain: exclusive publication, never replace even an
 # empty directory created by another process after initial validation.
 libc=ctypes.CDLL(None,use_errno=True)
 need(hasattr(libc,'renameat2'),'exclusive directory publication unavailable on this OS','E_OUTPUT')
 rename=libc.renameat2;rename.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint];rename.restype=ctypes.c_int
 if rename(-100,os.fsencode(src),-100,os.fsencode(dst),1)!=0:
  x=ctypes.get_errno();fail('E_OUTPUT','exclusive project/plan publication refused: '+os.strerror(x))
def snapshot(p,expected,out):
 raw=Path(p).read_bytes();need(json.loads(raw)==expected,'source changed between read and snapshot','E_STALE')
 with out.open('xb')as f:f.write(raw)
def module(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def raw_sha(path):
 with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def manifest_entry(root,path):
 p=Path(path);need(p.is_file()and not p.is_symlink()and p.parent.parent==root,'regular installation manifest required','E_PIN')
 m=read(p);rel=m.get('entry');need(isinstance(rel,str),'installation manifest missing entry','E_PIN')
 entry=root/rel;need(entry.parent==p.parent and entry.name=='bind' and entry.is_file() and not entry.is_symlink()and entry.resolve()==entry,'manifest entry outside exact installed CLI directory','E_PIN')
 files=m.get('files');need(isinstance(files,dict)and rel in files,'installed CLI missing from exact manifest','E_PIN')
 row=files[rel];need(entry.stat().st_size==row.get('bytes')and oct(entry.stat().st_mode&0o777)==row.get('mode')and raw_sha(entry)==row.get('sha256')and os.access(entry,os.X_OK),'actual exact installed CLI identity','E_PIN')
 need(m.get('paths_relative_to')=='extraction root'and str(m.get('schema','')).startswith('bind-public-pack-v'),'installed manifest schema/relative paths required','E_PIN')
 return entry,m

def current_manifest(root):
 # No version ordering, timestamp or directory-name inference. A current pack
 # must explicitly list *every* other installed public manifest as exact
 # historical bytes, and must not list itself. A missing/forked/extra manifest
 # is an ambiguous installation, not an opportunity to choose a newer name.
 paths=sorted(root.glob('*/PACK-MANIFEST.json'),key=lambda p:p.stat().st_size,reverse=True)
 need(paths and len(paths)<=256,'no bounded exact installed manifest set','E_PIN')
 need(all(p.is_file()and not p.is_symlink()and p.parent.resolve()==p.parent for p in paths),'manifest must be a regular file in extraction root','E_PIN')
 observed={str(p.relative_to(root)):p for p in paths};matches=[]
 for p in paths:
  # Size ordering only improves search order; coverage is the actual criterion.
  m=read(p);files=m.get('files',{});r=str(p.relative_to(root))
  declared={k for k in files if k.endswith('/PACK-MANIFEST.json') and len(Path(k).parts)==2}
  if declared!=set(observed)-{r}:continue
  # A true exact containing manifest excludes forks; all prior bytes, sizes
  # and modes must agree. No mutation or active version marker is inferred.
  for k in sorted(declared):
   q=observed[k];row=files[k];need(q.stat().st_size==row.get('bytes')and oct(q.stat().st_mode&0o777)==row.get('mode')and raw_sha(q)==row.get('sha256'),'installed historical manifest differs: '+k,'E_PIN')
  prev=m.get('previous_public_cli_manifest_sha256')
  need(not declared or sum(files[k].get('sha256')==prev for k in declared)==1,'exact previous manifest identity missing or ambiguous','E_PIN')
  # Candidate authenticates exact other bytes. A second valid containing
  # head would have to authenticate this candidate too, a digest cycle.
  # No filename order is used as a rule.
  matches.append(p)
  break
 need(len(matches)==1,'no unique containing installation manifest; use explicit --bind with verified manifest or repair installed files','E_PIN')
 return matches[0]

def local_entry(app,entry):
 need(isinstance(entry,str)and entry and entry.strip()==entry,'exact application entry required','E_LINK')
 if '::' not in entry:return entry
 coordinate,sep,local=entry.partition('::')
 need(coordinate==app.get('id','')+'@'+app.get('version','') and local and '::'not in local,'qualified entry must belong to the exact application package','E_LINK')
 return local

CSV_ENTRY='bind-v84-stdlib-csv/catalog-entry.json'
CSV_SOURCE='bind-v84-stdlib-csv/library/Bind.CSV@1.json'
def current_csv_extension(root,manifest):
 # The chosen exact CLI manifest, not the largest version or a mutable
 # historical catalog, determines whether the new ordinary package exists.
 files=manifest['files']
 present=[k in files for k in (CSV_ENTRY,CSV_SOURCE)]
 if not any(present):return {}
 need(all(present),'incomplete installed CSV catalog extension','E_PIN')
 def exact(k):
  p=root/k;v=files[k]
  need(p.is_file()and not p.is_symlink()and root in p.resolve().parents and p.stat().st_size==v['bytes'] and oct(stat.S_IMODE(p.stat().st_mode))==v['mode'] and sha(p.read_bytes())==v['sha256'],'installed catalog extension identity differs: '+k,'E_PIN')
  return read(p)
 ext=exact(CSV_ENTRY);x=exact(CSV_SOURCE)
 need(ext.get('schema')=='bind-installed-catalog-extension-v1'and set(ext)=={'schema','row'},'exact CSV catalog extension schema','E_PIN')
 row=ext['row'];defs={n:v for mod in x['modules'].values()for n,v in mod['defs'].items()}
 def walk(v):
  if isinstance(v,dict):
   yield v
   for z in v.values():yield from walk(z)
  elif isinstance(v,list):
   for z in v:yield from walk(z)
 need(all(not mod.get('imports')for mod in x['modules'].values()) and all(v.get('op')not in ('foreign_call','spawn','join','emit','wait','atomic','invoke') and not(v.get('op') in ('call','closure')and isinstance(v.get('target'),dict)and 'package'in v['target']and (v['target'].get('package'),v['target'].get('version'))!=('Bind.CSV','1'))for v in walk(x)),'new CSV package carries unexpected dependency/provider/effect references','E_PIN')
 exp=[{'name':n,'params':defs[n]['params'],'returns':defs[n]['returns'],'type_params':defs[n].get('type_params',[]),'declared_definition_found':True}for n in x['exports']]
 need(x['id']=='Bind.CSV'and x['version']=='1'and row['coordinate']=='Bind.CSV@1'and row['id']==x['id']and row['version']==x['version']and row['source_path']==CSV_SOURCE and row['raw_sha256']==files[CSV_SOURCE]['sha256']and row['canonical_sha256']==sha(canonical(x))and row['bytes']==files[CSV_SOURCE]['bytes']and row['exports']==exp and row['modules_package'] is True and row['scope']=='pure'and row['source_visibility']=='full-install-only'and row['direct_source_package_references']==[]and row['declared_provider_references']==[],'exact new ordinary package catalog facts differ','E_PIN')
 return {row['coordinate']:row}

# Versioned, release-reviewed exact inventory. No runtime glob of candidate
# package objects, mutable directories, aliases or version ordering.
CURRENT_EXTENSION='bind-v107-current-library-workflow/catalog-extension.json'
CURRENT_EXTENSION_SHA='dec81086ca2da298faa463b2bc8258dbf1e55d0f549620f7cb204c9d899c3e8b'
STATS_EXTENSION='bind-v108-stats-library-catalog/catalog-extension.json'
STATS_EXTENSION_SHA='cb70e8146760c8c13b2be1a4de97d9b9ba36662151136ecf859b0295234077c5'
STATS_SOURCE='bind-v81-stdlib-stats/library/Bind.Stats.Integer@1.json'
DISTANCE_EXTENSION='bind-v109-distance-library-catalog/catalog-extension.json'
DISTANCE_EXTENSION_SHA='6331ea1a3c1c0794c92823a3bd2f2cbbb25ecf8ca80c3cf9dc57cc138a233632'
DISTANCE_SOURCE='bind-v82-stdlib-distance/library/Bind.Text.Distance@1.json'
SHA256_EXTENSION='bind-v99-stdlib-sha256/catalog-extension.json'
SHA256_EXTENSION_SHA='93c433ae102267f822122d21cc5402f7afa66450e182d59a2ab364e3bb214c69'
SHA256_SOURCE='bind-v99-stdlib-sha256/library/Bind.Hash.SHA256@1.json'
BASE64URL_EXTENSION='bind-v101-stdlib-base64url/catalog-extension.json'
BASE64URL_EXTENSION_SHA='7f330470e067083b6965ff8d24deb5234e3faddc07a99133b66df60a00d4d7ec'
BASE64URL_SOURCE='bind-v101-stdlib-base64url/library/Bind.Binary.Base64URL@1.json'
ENVTEXT_EXTENSION='bind-v102-stdlib-envtext/catalog-extension.json'
ENVTEXT_EXTENSION_SHA='afda9b488e609205328f95f96fd4cacc86c7c627f0a5cea50997e01889c4963a'
ENVTEXT_SOURCE='bind-v102-stdlib-envtext/library/Bind.Config.EnvText@1.json'
DELIMITER_EXTENSION='bind-v103-stdlib-delimiter-stream/catalog-extension.json'
DELIMITER_EXTENSION_SHA='7b57a599570753225383c7fad1096aa1b71c4f6e920238d7f6e2a2febe5b4b75'
DELIMITER_SOURCE='bind-v103-stdlib-delimiter-stream/library/Bind.Binary.DelimiterStream@1.json'
LINEDIFF_EXTENSION='bind-v104-stdlib-line-diff/catalog-extension.json'
LINEDIFF_EXTENSION_SHA='da0de6165abde0bc72aa955c82e941244f9a6433b2646566f4ffcdb3c24f1640'
LINEDIFF_SOURCE='bind-v104-stdlib-line-diff/library/Bind.Text.LineDiff@1.json'
DEPENDENCY_EXTENSION='bind-v105-stdlib-dependency-graph/catalog-extension.json'
DEPENDENCY_EXTENSION_SHA='057634da44c0f0599840016269f8da669347958c5d73423e0aa3bb750db1443e'
DEPENDENCY_SOURCE='bind-v105-stdlib-dependency-graph/library/Bind.Graph.Dependency@1.json'
JSON_POINTER_EXTENSION='bind-v107-stdlib-json-pointer/catalog-extension.json'
JSON_POINTER_EXTENSION_SHA='92339431387c2d0d00afc89500ee7033cd51e19a6fb951f2d5af9d730dfecf19'
JSON_POINTER_SOURCE='bind-v107-stdlib-json-pointer/library/Bind.JSON.Pointer@1.json'
JSON_MERGE_PATCH_EXTENSION='bind-v108-stdlib-json-merge-patch/catalog-extension.json'
JSON_MERGE_PATCH_EXTENSION_SHA='5ba623bb47591aa0a694d4b0e35b410d345082c710cd1c30747e73a3c28c57cf'
JSON_MERGE_PATCH_SOURCE='bind-v108-stdlib-json-merge-patch/library/Bind.JSON.MergePatch@1.json'
CSV_HEADER_EXTENSION='bind-v109-stdlib-csv-header/catalog-extension.json'
CSV_HEADER_EXTENSION_SHA='5b5ebcb621451e5b96ac3394a488f2d8b83b1b3fce12d8547118edba7906123b'
CSV_HEADER_SOURCE='bind-v109-stdlib-csv-header/library/Bind.CSV.Header@1.json'
PACKAGE_COMPATIBILITY_EXTENSION='bind-v110-stdlib-package-compatibility/catalog-extension.json'
PACKAGE_COMPATIBILITY_EXTENSION_SHA='1e689a44a6dc188e1af0af09d866257af8e59a7fccf9a93ceb028ccc91fa6e8b'
PACKAGE_COMPATIBILITY_SOURCE='bind-v110-stdlib-package-compatibility/library/Bind.Package.Compatibility@1.json'
CSV_CONTRACT_EXTENSION='bind-v111-stdlib-csv-contract/catalog-extension.json'
CSV_CONTRACT_EXTENSION_SHA='d49576a4681e040c0e281a4cae5553f2cca928a7e6c6a2526a223854f1024943'
CSV_CONTRACT_SOURCE='bind-v111-stdlib-csv-contract/library/Bind.CSV.Contract@1.json'
TABLE_KEY_INTEGRITY_EXTENSION='bind-v112-stdlib-table-key-integrity/catalog-extension.json'
TABLE_KEY_INTEGRITY_EXTENSION_SHA='3425e37febf3e332e98d5d6730d8d0d10ad0e90b9d3ca47f124346780f90aa15'
TABLE_KEY_INTEGRITY_SOURCE='bind-v112-stdlib-table-key-integrity/library/Bind.Table.KeyIntegrity@1.json'
URL_REFERENCE_EXTENSION='bind-v113-stdlib-url-reference/catalog-extension.json'
URL_REFERENCE_EXTENSION_SHA='adbc1a31060ecb2199b68e2b90ddf8453be154698a3f838325e14bdead08c756'
URL_REFERENCE_SOURCE='bind-v113-stdlib-url-reference/library/Bind.Url.Reference@1.json'
TABLE_ALIGNMENT_EXTENSION='bind-v133-stdlib-table-alignment/catalog-extension.json'
TABLE_ALIGNMENT_EXTENSION_SHA='021b9f60a7321c3765f7cc72f072da238ec54c86aa64d5859373c91308501d0a'
TABLE_ALIGNMENT_SOURCE='bind-v133-stdlib-table-alignment/library/Bind.Table.Alignment@1.json'
PORTABLE_STREAM_EXTENSION='bind-v147-portable-stream-catalog/catalog-extension.json'
PORTABLE_STREAM_EXTENSION_SHA='8d273ffd4cd51463f9c64eae38ab14222bf6011d6fd7cd45e7b759815e2c7476'
PORTABLE_UTF8_SOURCE='bind-csv-stream-portable-research/Bind.UTF8.Portable@1.json'
PORTABLE_CSV_SOURCE='bind-csv-stream-portable-research/Bind.CSV.Stream.Portable@1.json'
JSON_PATCH_EXTENSION='bind-v148-json-patch-catalog/catalog-extension.json'
JSON_PATCH_EXTENSION_SHA='e8b05df51586ed3db16dbb2f544c6ff993c40b5b371c300fab38f16982dfc245'
JSON_PATCH_SOURCE='bind-json-patch-source-candidate/library/Bind.JSON.Patch@1.json'
TIME_DURATION_EXTENSION='bind-v149-time-duration-catalog/catalog-extension.json'
TIME_DURATION_EXTENSION_SHA='ee4281be3e8fab889c537fb4b5065e4549298cd90c459ebcea17aa411ed3a787'
TIME_DURATION_SOURCE='bind-v149-time-duration-catalog/library/Bind.Time.Duration@1.json'
IPV4_EXTENSION='bind-v150-ipv4-network-catalog/catalog-extension.json'
IPV4_EXTENSION_SHA='3683b5a541021ad36cf754b7bead35d592af6de4a6f9d097612166daad90b292'
IPV4_SOURCE='bind-v150-ipv4-network-catalog/library/Bind.Net.IPv4@1.json'
IPV6_EXTENSION='bind-v152-ipv6-network-catalog/catalog-extension.json'
IPV6_EXTENSION_SHA='93bec6be93196387bfbfa8720159f1f36b5a9ac7939ca8c0b61d3d4240d9ad65'
IPV6_SOURCE='bind-v152-ipv6-network-catalog/library/Bind.Net.IPv6@1.json'
MAP_PATCH_EXTENSION='bind-v154-map-patch-catalog/catalog-extension.json'
MAP_PATCH_EXTENSION_SHA='2f1b41d952a4173d495f576c12ed9ba024b52391522697cf411a905faca07c8d'
MAP_PATCH_SOURCE='bind-v154-map-patch-catalog/library/Bind.Data.MapPatch@1.json'
DATA_INDEX_EXTENSION='bind-v161-data-index-catalog/catalog-extension.json'
DATA_INDEX_EXTENSION_SHA='13fdba57c2d13623ceb0d9bc746fdea4d7e4219c9ab56e20ecad95b28128f9b9'
DATA_INDEX_SOURCE='bind-v161-data-index-catalog/library/Bind.Data.Index@1.json'
STANDARD_PURE_CORE='bind-v37-flow-fix/bind-core-flow-fix'
STANDARD_PURE_CORE_SHA='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
def exact_manifest_file(root,manifest,relative,expected_sha=None):
 p=root/relative;row=manifest.get('files',{}).get(relative)
 need(isinstance(relative,str)and not Path(relative).is_absolute()and '..'not in Path(relative).parts and isinstance(row,dict),'exact current manifest member missing: '+str(relative),'E_PIN')
 need(p.is_file()and not p.is_symlink()and p.resolve()==p and p.stat().st_size==row.get('bytes')and oct(stat.S_IMODE(p.stat().st_mode))==row.get('mode')and raw_sha(p)==row.get('sha256')and (expected_sha is None or row.get('sha256')==expected_sha),'exact current installed member differs: '+relative,'E_PIN')
 return p

def current_catalog_extensions(root,manifest,resolver):
 # The complete old exact inventory remains required. The new extension
 # is all-or-none under the chosen exact manifest, never inferred by glob.
 docs=[read(exact_manifest_file(root,manifest,CURRENT_EXTENSION,CURRENT_EXTENSION_SHA))]
 files=manifest['files'];present=[k in files for k in (STATS_EXTENSION,STATS_SOURCE)]
 if any(present):
  need(all(present),'incomplete installed Stats catalogue extension','E_PIN')
  ext=read(exact_manifest_file(root,manifest,STATS_EXTENSION,STATS_EXTENSION_SHA))
  need(isinstance(ext,dict)and set(ext)=={'schema','rows'}and ext['schema']=='bind-current-installed-library-extension-v1'and isinstance(ext['rows'],list)and len(ext['rows'])==1 and ext['rows'][0].get('coordinate')=='Bind.Stats.Integer@1'and ext['rows'][0].get('source_path')==STATS_SOURCE,'exact Stats extension coordinate inventory required','E_PIN')
  docs.append(ext)
 present=[k in files for k in (DISTANCE_EXTENSION,DISTANCE_SOURCE)]
 if any(present):
  need(all(present),'incomplete installed Distance catalogue extension','E_PIN')
  ext=read(exact_manifest_file(root,manifest,DISTANCE_EXTENSION,DISTANCE_EXTENSION_SHA))
  need(isinstance(ext,dict)and set(ext)=={'schema','rows'}and ext['schema']=='bind-current-installed-library-extension-v1'and isinstance(ext['rows'],list)and len(ext['rows'])==1 and ext['rows'][0].get('coordinate')=='Bind.Text.Distance@1'and ext['rows'][0].get('source_path')==DISTANCE_SOURCE,'exact Distance extension coordinate inventory required','E_PIN')
  docs.append(ext)
 present=[k in files for k in (SHA256_EXTENSION,SHA256_SOURCE)]
 if any(present):
  need(all(present),'incomplete installed SHA256 catalogue extension','E_PIN')
  ext=read(exact_manifest_file(root,manifest,SHA256_EXTENSION,SHA256_EXTENSION_SHA))
  need(isinstance(ext,dict)and set(ext)=={'schema','rows'}and ext['schema']=='bind-current-installed-library-extension-v1'and isinstance(ext['rows'],list)and len(ext['rows'])==1 and ext['rows'][0].get('coordinate')=='Bind.Hash.SHA256@1'and ext['rows'][0].get('source_path')==SHA256_SOURCE,'exact SHA256 extension coordinate inventory required','E_PIN')
  docs.append(ext)
 present=[k in files for k in (BASE64URL_EXTENSION,BASE64URL_SOURCE)]
 if any(present):
  need(all(present),'incomplete installed Base64URL catalogue extension','E_PIN')
  ext=read(exact_manifest_file(root,manifest,BASE64URL_EXTENSION,BASE64URL_EXTENSION_SHA))
  need(isinstance(ext,dict)and set(ext)=={'schema','rows'}and ext['schema']=='bind-current-installed-library-extension-v1'and isinstance(ext['rows'],list)and len(ext['rows'])==1 and ext['rows'][0].get('coordinate')=='Bind.Binary.Base64URL@1'and ext['rows'][0].get('source_path')==BASE64URL_SOURCE,'exact Base64URL extension coordinate inventory required','E_PIN')
  docs.append(ext)
 present=[k in files for k in (ENVTEXT_EXTENSION,ENVTEXT_SOURCE)]
 if any(present):
  need(all(present),'incomplete installed EnvText catalogue extension','E_PIN')
  ext=read(exact_manifest_file(root,manifest,ENVTEXT_EXTENSION,ENVTEXT_EXTENSION_SHA))
  need(isinstance(ext,dict)and set(ext)=={'schema','rows'}and ext['schema']=='bind-current-installed-library-extension-v1'and isinstance(ext['rows'],list)and len(ext['rows'])==1 and ext['rows'][0].get('coordinate')=='Bind.Config.EnvText@1'and ext['rows'][0].get('source_path')==ENVTEXT_SOURCE,'exact EnvText extension coordinate inventory required','E_PIN')
  docs.append(ext)
 present=[k in files for k in (DELIMITER_EXTENSION,DELIMITER_SOURCE)]
 if any(present):
  need(all(present),'incomplete installed Delimiter catalogue extension','E_PIN')
  ext=read(exact_manifest_file(root,manifest,DELIMITER_EXTENSION,DELIMITER_EXTENSION_SHA))
  need(isinstance(ext,dict)and set(ext)=={'schema','rows'}and ext['schema']=='bind-current-installed-library-extension-v1'and isinstance(ext['rows'],list)and len(ext['rows'])==1 and ext['rows'][0].get('coordinate')=='Bind.Binary.DelimiterStream@1'and ext['rows'][0].get('source_path')==DELIMITER_SOURCE,'exact Delimiter extension coordinate inventory required','E_PIN')
  docs.append(ext)
 present=[k in files for k in (LINEDIFF_EXTENSION,LINEDIFF_SOURCE)]
 if any(present):
  need(all(present),'incomplete installed LineDiff catalogue extension','E_PIN')
  ext=read(exact_manifest_file(root,manifest,LINEDIFF_EXTENSION,LINEDIFF_EXTENSION_SHA))
  need(isinstance(ext,dict)and set(ext)=={'schema','rows'}and ext['schema']=='bind-current-installed-library-extension-v1'and isinstance(ext['rows'],list)and len(ext['rows'])==1 and ext['rows'][0].get('coordinate')=='Bind.Text.LineDiff@1'and ext['rows'][0].get('source_path')==LINEDIFF_SOURCE,'exact LineDiff extension coordinate inventory required','E_PIN')
  docs.append(ext)
 present=[k in files for k in (DEPENDENCY_EXTENSION,DEPENDENCY_SOURCE)]
 if any(present):
  need(all(present),'incomplete installed Dependency catalogue extension','E_PIN')
  ext=read(exact_manifest_file(root,manifest,DEPENDENCY_EXTENSION,DEPENDENCY_EXTENSION_SHA))
  need(isinstance(ext,dict)and set(ext)=={'schema','rows'}and ext['schema']=='bind-current-installed-library-extension-v1'and isinstance(ext['rows'],list)and len(ext['rows'])==1 and ext['rows'][0].get('coordinate')=='Bind.Graph.Dependency@1'and ext['rows'][0].get('source_path')==DEPENDENCY_SOURCE,'exact LineDiff extension coordinate inventory required','E_PIN')
  docs.append(ext)
 present=[k in files for k in (JSON_POINTER_EXTENSION,JSON_POINTER_SOURCE)]
 if any(present):
  need(all(present),'incomplete installed JSON Pointer catalogue extension','E_PIN')
  ext=read(exact_manifest_file(root,manifest,JSON_POINTER_EXTENSION,JSON_POINTER_EXTENSION_SHA))
  need(isinstance(ext,dict)and set(ext)=={'schema','rows'}and ext['schema']=='bind-current-installed-library-extension-v1'and isinstance(ext['rows'],list)and len(ext['rows'])==1 and ext['rows'][0].get('coordinate')=='Bind.JSON.Pointer@1'and ext['rows'][0].get('source_path')==JSON_POINTER_SOURCE,'exact JSON Pointer extension coordinate inventory required','E_PIN')
  docs.append(ext)
 present=[k in files for k in (JSON_MERGE_PATCH_EXTENSION,JSON_MERGE_PATCH_SOURCE)]
 if any(present):
  need(all(present),'incomplete installed JSON MergePatch catalogue extension','E_PIN')
  ext=read(exact_manifest_file(root,manifest,JSON_MERGE_PATCH_EXTENSION,JSON_MERGE_PATCH_EXTENSION_SHA))
  need(isinstance(ext,dict)and set(ext)=={'schema','rows'}and ext['schema']=='bind-current-installed-library-extension-v1'and isinstance(ext['rows'],list)and len(ext['rows'])==1 and ext['rows'][0].get('coordinate')=='Bind.JSON.MergePatch@1'and ext['rows'][0].get('source_path')==JSON_MERGE_PATCH_SOURCE,'exact JSON MergePatch extension coordinate inventory required','E_PIN')
  docs.append(ext)
 present=[k in files for k in (CSV_HEADER_EXTENSION,CSV_HEADER_SOURCE)]
 if any(present):
  need(all(present),'incomplete installed CSV Header catalogue extension','E_PIN')
  ext=read(exact_manifest_file(root,manifest,CSV_HEADER_EXTENSION,CSV_HEADER_EXTENSION_SHA))
  need(isinstance(ext,dict)and set(ext)=={'schema','rows'}and ext['schema']=='bind-current-installed-library-extension-v1'and isinstance(ext['rows'],list)and len(ext['rows'])==1 and ext['rows'][0].get('coordinate')=='Bind.CSV.Header@1'and ext['rows'][0].get('source_path')==CSV_HEADER_SOURCE,'exact CSV Header extension coordinate inventory required','E_PIN')
  docs.append(ext)
 present=[k in files for k in (PACKAGE_COMPATIBILITY_EXTENSION,PACKAGE_COMPATIBILITY_SOURCE)]
 if any(present):
  need(all(present),'incomplete installed Package Compatibility catalogue extension','E_PIN')
  ext=read(exact_manifest_file(root,manifest,PACKAGE_COMPATIBILITY_EXTENSION,PACKAGE_COMPATIBILITY_EXTENSION_SHA))
  need(isinstance(ext,dict)and set(ext)=={'schema','rows'}and ext['schema']=='bind-current-installed-library-extension-v1'and isinstance(ext['rows'],list)and len(ext['rows'])==1 and ext['rows'][0].get('coordinate')=='Bind.Package.Compatibility@1'and ext['rows'][0].get('source_path')==PACKAGE_COMPATIBILITY_SOURCE,'exact Package Compatibility extension coordinate inventory required','E_PIN')
  docs.append(ext)
 present=[k in files for k in (CSV_CONTRACT_EXTENSION,CSV_CONTRACT_SOURCE)]
 if any(present):
  need(all(present),'incomplete installed CSV Contract catalogue extension','E_PIN')
  ext=read(exact_manifest_file(root,manifest,CSV_CONTRACT_EXTENSION,CSV_CONTRACT_EXTENSION_SHA))
  need(isinstance(ext,dict)and set(ext)=={'schema','rows'}and ext['schema']=='bind-current-installed-library-extension-v1'and isinstance(ext['rows'],list)and len(ext['rows'])==1 and ext['rows'][0].get('coordinate')=='Bind.CSV.Contract@1'and ext['rows'][0].get('source_path')==CSV_CONTRACT_SOURCE,'exact CSV Contract extension coordinate inventory required','E_PIN')
  docs.append(ext)
 present=[k in files for k in (TABLE_KEY_INTEGRITY_EXTENSION,TABLE_KEY_INTEGRITY_SOURCE)]
 if any(present):
  need(all(present),'incomplete installed Table KeyIntegrity catalogue extension','E_PIN')
  ext=read(exact_manifest_file(root,manifest,TABLE_KEY_INTEGRITY_EXTENSION,TABLE_KEY_INTEGRITY_EXTENSION_SHA))
  need(isinstance(ext,dict)and set(ext)=={'schema','rows'}and ext['schema']=='bind-current-installed-library-extension-v1'and isinstance(ext['rows'],list)and len(ext['rows'])==1 and ext['rows'][0].get('coordinate')=='Bind.Table.KeyIntegrity@1'and ext['rows'][0].get('source_path')==TABLE_KEY_INTEGRITY_SOURCE,'exact Table KeyIntegrity extension coordinate inventory required','E_PIN')
  docs.append(ext)
 present=[k in files for k in (URL_REFERENCE_EXTENSION,URL_REFERENCE_SOURCE)]
 if any(present):
  need(all(present),'incomplete installed URL Reference catalogue extension','E_PIN')
  ext=read(exact_manifest_file(root,manifest,URL_REFERENCE_EXTENSION,URL_REFERENCE_EXTENSION_SHA))
  need(isinstance(ext,dict)and set(ext)=={'schema','rows'}and ext['schema']=='bind-current-installed-library-extension-v1'and isinstance(ext['rows'],list)and len(ext['rows'])==1 and ext['rows'][0].get('coordinate')=='Bind.Url.Reference@1'and ext['rows'][0].get('source_path')==URL_REFERENCE_SOURCE,'exact URL Reference extension coordinate inventory required','E_PIN')
  docs.append(ext)
 present=[k in files for k in (TABLE_ALIGNMENT_EXTENSION,TABLE_ALIGNMENT_SOURCE)]
 if any(present):
  need(all(present),'incomplete installed Table Alignment catalogue extension','E_PIN')
  ext=read(exact_manifest_file(root,manifest,TABLE_ALIGNMENT_EXTENSION,TABLE_ALIGNMENT_EXTENSION_SHA))
  need(isinstance(ext,dict)and set(ext)=={'schema','rows'}and ext['schema']=='bind-current-installed-library-extension-v1'and isinstance(ext['rows'],list)and len(ext['rows'])==1 and ext['rows'][0].get('coordinate')=='Bind.Table.Alignment@1'and ext['rows'][0].get('source_path')==TABLE_ALIGNMENT_SOURCE,'exact Table Alignment extension coordinate inventory required','E_PIN')
  docs.append(ext)
 present=[k in files for k in (PORTABLE_STREAM_EXTENSION,PORTABLE_UTF8_SOURCE,PORTABLE_CSV_SOURCE)]
 if any(present):
  need(all(present),'incomplete installed Portable UTF8/CSV catalogue extension','E_PIN')
  ext=read(exact_manifest_file(root,manifest,PORTABLE_STREAM_EXTENSION,PORTABLE_STREAM_EXTENSION_SHA))
  need(isinstance(ext,dict)and set(ext)=={'schema','rows'}and ext['schema']=='bind-current-installed-library-extension-v1'and isinstance(ext['rows'],list)and len(ext['rows'])==2 and [(r.get('coordinate'),r.get('source_path'))for r in ext['rows']]==[('Bind.CSV.Stream.Portable@1',PORTABLE_CSV_SOURCE),('Bind.UTF8.Portable@1',PORTABLE_UTF8_SOURCE)],'exact Portable UTF8/CSV extension coordinate inventory required','E_PIN')
  docs.append(ext)
 present=[k in files for k in (JSON_PATCH_EXTENSION,JSON_PATCH_SOURCE)]
 if any(present):
  need(all(present),'incomplete installed JSON Patch catalogue extension','E_PIN')
  ext=read(exact_manifest_file(root,manifest,JSON_PATCH_EXTENSION,JSON_PATCH_EXTENSION_SHA))
  need(isinstance(ext,dict)and set(ext)=={'schema','rows'}and ext['schema']=='bind-current-installed-library-extension-v1'and isinstance(ext['rows'],list)and len(ext['rows'])==1 and ext['rows'][0].get('coordinate')=='Bind.JSON.Patch@1'and ext['rows'][0].get('source_path')==JSON_PATCH_SOURCE,'exact JSON Patch extension coordinate inventory required','E_PIN')
  docs.append(ext)
 present=[k in files for k in (TIME_DURATION_EXTENSION,TIME_DURATION_SOURCE)]
 if any(present):
  need(all(present),'incomplete installed Time Duration catalogue extension','E_PIN')
  ext=read(exact_manifest_file(root,manifest,TIME_DURATION_EXTENSION,TIME_DURATION_EXTENSION_SHA))
  need(isinstance(ext,dict)and set(ext)=={'schema','rows'}and ext['schema']=='bind-current-installed-library-extension-v1'and isinstance(ext['rows'],list)and len(ext['rows'])==1 and ext['rows'][0].get('coordinate')=='Bind.Time.Duration@1'and ext['rows'][0].get('source_path')==TIME_DURATION_SOURCE,'exact Time Duration extension coordinate inventory required','E_PIN')
  docs.append(ext)
 present=[k in files for k in (IPV4_EXTENSION,IPV4_SOURCE)]
 if any(present):
  need(all(present),'incomplete installed IPv4 catalogue extension','E_PIN')
  ext=read(exact_manifest_file(root,manifest,IPV4_EXTENSION,IPV4_EXTENSION_SHA))
  need(isinstance(ext,dict)and set(ext)=={'schema','rows'}and ext['schema']=='bind-current-installed-library-extension-v1'and isinstance(ext['rows'],list)and len(ext['rows'])==1 and ext['rows'][0].get('coordinate')=='Bind.Net.IPv4@1'and ext['rows'][0].get('source_path')==IPV4_SOURCE,'exact IPv4 extension coordinate inventory required','E_PIN')
  docs.append(ext)
 present=[k in files for k in (IPV6_EXTENSION,IPV6_SOURCE)]
 if any(present):
  need(all(present),'incomplete installed IPv6 catalogue extension','E_PIN')
  ext=read(exact_manifest_file(root,manifest,IPV6_EXTENSION,IPV6_EXTENSION_SHA))
  need(isinstance(ext,dict)and set(ext)=={'schema','rows'}and ext['schema']=='bind-current-installed-library-extension-v1'and isinstance(ext['rows'],list)and len(ext['rows'])==1 and ext['rows'][0].get('coordinate')=='Bind.Net.IPv6@1'and ext['rows'][0].get('source_path')==IPV6_SOURCE,'exact IPv6 extension coordinate inventory required','E_PIN')
  docs.append(ext)
 present=[k in files for k in (MAP_PATCH_EXTENSION,MAP_PATCH_SOURCE)]
 if any(present):
  need(all(present),'incomplete installed MapPatch catalogue extension','E_PIN')
  ext=read(exact_manifest_file(root,manifest,MAP_PATCH_EXTENSION,MAP_PATCH_EXTENSION_SHA))
  need(isinstance(ext,dict)and set(ext)=={'schema','rows'}and ext['schema']=='bind-current-installed-library-extension-v1'and isinstance(ext['rows'],list)and len(ext['rows'])==1 and ext['rows'][0].get('coordinate')=='Bind.Data.MapPatch@1'and ext['rows'][0].get('source_path')==MAP_PATCH_SOURCE,'exact MapPatch extension coordinate inventory required','E_PIN')
  docs.append(ext)
 present=[k in files for k in (DATA_INDEX_EXTENSION,DATA_INDEX_SOURCE)]
 if any(present):
  need(all(present),'incomplete installed Data.Index catalogue extension','E_PIN')
  ext=read(exact_manifest_file(root,manifest,DATA_INDEX_EXTENSION,DATA_INDEX_EXTENSION_SHA))
  need(isinstance(ext,dict)and set(ext)=={'schema','rows'}and ext['schema']=='bind-current-installed-library-extension-v1'and isinstance(ext['rows'],list)and len(ext['rows'])==1 and ext['rows'][0].get('coordinate')=='Bind.Data.Index@1'and ext['rows'][0].get('source_path')==DATA_INDEX_SOURCE,'exact Data.Index extension coordinate inventory required','E_PIN')
  docs.append(ext)
 for doc in docs:need(isinstance(doc,dict)and set(doc)=={'schema','rows'}and doc['schema']=='bind-current-installed-library-extension-v1'and isinstance(doc['rows'],list)and len(doc['rows'])<=64,'bounded explicit installed extension inventory required','E_PIN')
 rows={};seen=set();paths=set()
 for spec in [row for doc in docs for row in doc['rows']]:
  need(isinstance(spec,dict)and set(spec)=={'coordinate','source_path','raw_sha256','canonical_sha256','bytes','mode','scope','purpose_zh','exact_source_dependencies','exact_imports'},'exact catalogue row schema','E_PIN')
  k=spec['coordinate'];rel=spec['source_path'];need(k not in seen and rel not in paths,'ambiguous explicit catalogue coordinate/path','E_PIN');seen.add(k);paths.add(rel)
  # An explicitly enumerated historical package is visible only when this
  # chosen installation manifest authenticates its actual source bytes.
  if rel not in manifest['files']:continue
  source=exact_manifest_file(root,manifest,rel,spec['raw_sha256']);mr=manifest['files'][rel];need(mr['bytes']==spec['bytes']and mr['mode']==spec['mode'],'extension source size/mode differs: '+k,'E_PIN')
  x=read(source);pc=resolver.L.package_coordinate(x);need('@'.join(pc)==k and sha(canonical(x))==spec['canonical_sha256'] and isinstance(x.get('modules'),dict),'exact extension package coordinate/canonical source differs: '+k,'E_PIN')
  deps=sorted({'@'.join(dest)for dest,_,_ in resolver.sites(x)if dest!=pc})
  need(deps==spec['exact_source_dependencies'],'exact extension semantic dependency facts differ: '+k,'E_PIN')
  defs={};imports=[]
  for name,mod in sorted(x['modules'].items()):
   for n,d in mod.get('defs',{}).items():
    need(n not in defs,'extension duplicate definition: '+k,'E_PIN');defs[n]=d
   for n,d in sorted(mod.get('imports',{}).items()):imports.append({'module':name,'name':n,'declaration':d})
  need(imports==spec['exact_imports']and spec['scope']in ('pure','host')and bool(imports)==(spec['scope']=='host'),'extension import/scope differs: '+k,'E_PIN')
  ops=set()
  def walk(z):
   if isinstance(z,dict):
    if isinstance(z.get('op'),str):ops.add(z['op'])
    for v in z.values():walk(v)
   elif isinstance(z,list):
    for v in z:walk(v)
  walk(x)
  need(spec['scope']!='pure' or not ops&{'foreign_call','spawn','join','emit','wait','atomic','invoke'},'unexpected effectful/dynamic source in pure extension: '+k,'E_PIN')
  exports=x.get('exports');need(isinstance(exports,list)and len(exports)==len(set(exports))and all(n in defs for n in exports),'exact extension exports differ: '+k,'E_PIN')
  exp=[{'name':n,'params':defs[n]['params'],'returns':defs[n]['returns'],'type_params':defs[n].get('type_params',[]),'declared_definition_found':True}for n in exports]
  providers=[{'package':q['declaration']['package'],'version':q['declaration']['version'],'abi':q['declaration']['abi'],'module':q['module'],'name':q['name']}for q in imports]
  rows[k]={'coordinate':k,'id':pc[0],'version':pc[1],'purpose_zh':spec['purpose_zh'],'category':'当前安装精确普通包','scope':spec['scope'],'source_visibility':'full-install-only','source_path':rel,'raw_sha256':spec['raw_sha256'],'canonical_sha256':spec['canonical_sha256'],'bytes':spec['bytes'],'modules_package':True,'exports':exp,'direct_source_package_references':deps,'declared_provider_references':providers,'declared_provider_import_modules':[q['module']for q in imports],'selected_public_source_paths':[],'reviewed_tree_exact_paths':[],'selected_source_missing_transitive_packages':[],'usage_boundary_zh':'源包已按安装清单精确查验；按实际入口检查，无隐含宿主权限或业务批准。'}
 return rows

class Workflow:
 def __init__(self,root,bind=None):
  self.root=Path(root).resolve();need(self.root.is_dir(),'installed extraction root required','E_PIN')
  if bind is None:manifest=current_manifest(self.root)
  else:
   requested=Path(bind).absolute();need(requested.is_file()and not requested.is_symlink(),'explicit installed CLI path required','E_PIN')
   requested=requested.resolve();need(self.root in requested.parents,'explicit installed CLI outside extraction root','E_PIN');manifest=requested.parent/'PACK-MANIFEST.json'
  self.bind,m=manifest_entry(self.root,manifest);rel=str(self.bind.relative_to(self.root));self.manifest_sha=raw_sha(manifest)
  if bind is not None:need(self.bind==requested,'explicit CLI differs from exact manifest entry','E_PIN')
  self.cli_sha=m['files'][rel]['sha256'];self.catalog_dir=self.root/'bind-v82-library-catalog';self.catalog=read(self.catalog_dir/'catalog.json');self.rows={r['coordinate']:r for r in self.catalog['packages']}
  # Catalog is the previously published exact V61 index carried by V62; it
  # does not silently claim any newer package. Its own stage verifies V61 history.
  for name in ('catalog.py','catalog.json'):
   q=self.catalog_dir/name;key=str(q.relative_to(self.root));need(key in m['files']and sha(q.read_bytes())==m['files'][key]['sha256'],'installed catalog identity','E_PIN')
  self.cat=module(self.catalog_dir/'catalog.py','installed_library_catalog_v82')
  self.extensions=current_csv_extension(self.root,m);need(not set(self.extensions)&set(self.rows),'new catalog extension collides with original historical coordinate','E_PIN');self.rows.update(self.extensions)
  # Existing actual semantic package resolver, not a parallel dependency parser.
  q=self.bind.parent/'package_resolution.py';key=str(q.relative_to(self.root));need(key in m['files']and sha(q.read_bytes())==m['files'][key]['sha256'],'installed package resolver identity','E_PIN')
  sys.path.insert(0,str(self.root/'bind-object-model-unify'));sys.path.insert(0,str(self.bind.parent))
  self.resolver=module(q,'installed_package_resolution')
  extension=current_catalog_extensions(self.root,m,self.resolver)
  need(not set(extension)&set(self.rows),'current extension collides with exact historical coordinate','E_PIN')
  self.extensions.update(extension);self.rows.update(extension)
  for row in extension.values():need(all(d in self.rows for d in row['direct_source_package_references']),'current extension has no exact catalogue dependency: '+row['coordinate'],'E_PIN')
  self.standard_core_manifest=m
  exact_manifest_file(self.root,m,STANDARD_PURE_CORE,STANDARD_PURE_CORE_SHA)
  self.prepared_core={'path':STANDARD_PURE_CORE,'sha256':STANDARD_PURE_CORE_SHA}
 def typed_flags(self):
  path=exact_manifest_file(self.root,self.standard_core_manifest,STANDARD_PURE_CORE,STANDARD_PURE_CORE_SHA)
  return ['--core',path,'--core-sha256',STANDARD_PURE_CORE_SHA]

 def cli(self,*a):
  cmd=[str(self.bind),*list(map(str,a))]
  p=subprocess.run(cmd,capture_output=True,text=True,timeout=300)
  try:x=json.loads(p.stdout)
  except ValueError:fail('E_ENGINE','actual CLI returned non-JSON',p.stderr[-1000:])
  if p.returncode or not x.get('ok'):fail(x.get('code','E_ENGINE'),x.get('error',x.get('message','actual CLI refused')),x)
  return x
 def call_scope(self,d,pin=None):
  cfg=d/'workspace.json'
  need(cfg.is_file(),'accepted standard workspace required','E_SCOPE')
  p=Path(pin)if pin else d/'project.pin'
  need(p.is_file(),'explicit accepted ProgramPin file required','E_PIN')
  return ['--standard','bind-0.1','--workspace',cfg,'--pin',p]
 def find(self,query,all=False):
  q=query.casefold()
  rs=[r for r in self.rows.values()if (all or r['scope']in ('pure','mixed','host'))and q in ' '.join([r['coordinate'],r['purpose_zh'],r['category'],*(e['name']for e in r['exports'])]).casefold()]
  return {'ok':True,'catalog_release':self.catalog['release'],'current_installed_catalog_extensions':sorted(self.extensions),'cli_entry':str(self.bind.relative_to(self.root)),'cli_sha256':self.cli_sha,'manifest_sha256':self.manifest_sha,'matches':[{'coordinate':r['coordinate'],'purpose':r['purpose_zh'],'scope':r['scope'],'source_visibility':r['source_visibility'],'exports':[e['name']for e in r['exports']]}for r in rs]}
 def prepare(self,a):
  dest=Path(a.directory).absolute();need(not os.path.lexists(dest),'new project directory required; no overwrite','E_OUTPUT');need(dest.parent.is_dir(),'project parent must exist')
  app=read(a.package);args=read(a.args_file);a.entry=local_entry(app,a.entry);coords=sorted({'@'.join(k)for k,path,fn in self.resolver.sites(app)if k!=self.resolver.L.package_coordinate(app)})
  requested=sorted(set(a.add));need(len(requested)==len(a.add),'duplicate requested package')
  need(bool(a.policy)==bool(a.approved_spec_sha256),'new standard project requires policy and explicit approved canonical SHA')
  need(not a.library_upgrades or a.policy,'upgrade scope only on explicitly approved new standard project')
  policy=None
  if a.policy:
   policy=read(a.policy);need(sha(canonical(policy))==a.approved_spec_sha256,'approved canonical policy SHA differs','E_POLICY')
  # New detached work staged completely before publishing directory. No
  # automatic edits to owned source; app references exact library coordinates.
  with tempfile.TemporaryDirectory(prefix='.bind-prepare-',dir=dest.parent)as td:
   t=Path(td)/'project';t.mkdir();snapshot(a.package,app,t/'app.json');snapshot(a.args_file,args,t/'args.json')
   if coords or requested:
    import contextlib,io
    with contextlib.redirect_stdout(io.StringIO()):
     self.cat.stage(self.catalog,self.rows,self.root,t/'library',sorted(set(coords+requested)),False)
   else:(t/'library').mkdir()
   lock=self.cli('package-lock','--package',t/'app.json','--package-entry',a.entry,'--library-dir',t/'library','--output',t/'library.lock.json',*self.typed_flags())
   need(lock['checked_library_input']['grant_source']=='none_from_library_lock'and lock['business_approval']is False,'actual lock ungranted evidence','E_PIN')
   check=self.cli('check','--package',t/'app.json','--package-entry',a.entry,'--library-dir',t/'library','--library-lock',t/'library.lock.json',*self.typed_flags())
   need(check['engine']['sha256']==self.prepared_core['sha256'] and check['core']['effect_mask']==0 and not check['core'].get('may_pause') and not check['core'].get('requires_atomic') and check['core']['independent_transport_verified'] is True,'exact chosen standard pure checked entry required before run','E_SCOPE')
   write(t/'check.receipt.json',check)
   actual=self.cli('run','--package',t/'app.json','--package-entry',a.entry,'--library-dir',t/'library','--library-lock',t/'library.lock.json','--args-file',t/'args.json',*self.typed_flags())
   need(actual['library_input']['lock_sha256']==lock['lock_sha256']and actual['library_input']['application_sha256']==lock['application_sha256']and actual['core']['effect_mask']==0 and actual['engine']['sha256']==self.prepared_core['sha256'] and actual['core']['checked_ir_sha256']==check['core']['checked_ir_sha256'] and actual['core']['independent_transport_verified'] is True,'pure detached entry exact lock/app/core/checked graph required','E_SCOPE')
   locked=[x['id']+'@'+x['version']for x in lock['lock']['packages']]
   evidence={'ok':True,'schema':'bind-library-project-prepared-v1','entry':a.entry,'cli_sha256':self.cli_sha,'cli_entry':str(self.bind.relative_to(self.root)),'manifest_sha256':self.manifest_sha,'catalog_release':self.catalog['release'],'current_installed_catalog_extensions':sorted(self.extensions),'direct_source_coordinates':coords,'explicit_requested_staging':requested,'staged_coordinates':sorted(p.stem for p in (t/'library').glob('*.json')),'locked_coordinates':locked,'explicit_staged_not_referenced_by_lock':sorted(set(requested)-set(locked)),'lock_sha256':lock['lock_sha256'],'application_sha256':lock['application_sha256'],'detached_only':True,'prepared_core':self.prepared_core,'prepared_checked_ir_sha256':check['core']['checked_ir_sha256'],'grant_source':'none_from_library_lock','business_approval':False,'value':actual['core']['value'],'steps':actual['core']['steps']}
   write(t/'package-lock.receipt.json',lock);write(t/'detached-run.receipt.json',actual);write(t/'workflow.json',evidence)
   if policy is not None:snapshot(a.policy,policy,t/'policy.json')
   need(not os.path.lexists(dest),'project destination appeared during preparation','E_OUTPUT')
   publish_dir(t,dest)
  if policy is not None:
   # Original CLI forms actual canonical authority at final locator.
   cmd=['init','--standard','bind-0.1','--package',dest/'app.json','--package-entry',a.entry,'--library-dir',dest/'library','--library-lock',dest/'library.lock.json','--workspace',dest/'workspace.json','--database',dest/'project.db','--policy',dest/'policy.json','--approved-spec-sha256',a.approved_spec_sha256]
   if a.library_upgrades:cmd+=['--library-upgrades']
   x=None
   try:
    x=self.cli(*cmd);write(dest/'init.receipt.json',x);write(dest/'project.pin',x['program'])
    write(dest/'accepted-init.json',{'accepted':True,'program':x['program'],'gate_cases':len(x['gate']['cases']),'post_run_status':'not_yet_verified'})
    need(read(dest/'workspace.json')['core_sha256']==self.prepared_core['sha256'],'actual accepted Project implementation differs from explicitly prepared standard core','E_GATE')
    y=self.cli('run',*self.call_scope(dest),'--args-file',dest/'args.json');write(dest/'accepted-run.receipt.json',y)
    need(y['program']==x['program']and y['core']['value']==evidence['value'] and y['core']['checked_ir_sha256']==evidence['prepared_checked_ir_sha256'],'actual accepted run differs from detached checked entry','E_GATE')
   except ValueError as ex:
    report={'code':getattr(ex,'code','E_ENGINE'),'message':str(ex),'detail':getattr(ex,'detail',None),'accepted':x is not None,'program':x['program']if x else None}
    write(dest/'acceptance-error.json',report)
    if x is not None:fail('E_POST_RUN','Project already accepted by original Gate; post-init run refused, do not recreate or discard',report)
    raise
   evidence={**evidence,'detached_only':False,'business_approval':'explicit supplied policy; actual original Gate','program':x['program'],'gate_cases':len(x['gate']['cases']),'library_upgrades_enabled':bool(a.library_upgrades),'accepted_run_value':y['core']['value']}
   write(dest/'accepted-workflow.json',evidence)
  return evidence
 def run(self,a):
  d=Path(a.directory).resolve();meta=read(d/'workflow.json');args=Path(a.args_file)if a.args_file else d/'args.json'
  if (d/'workspace.json').exists():return self.cli('run',*self.call_scope(d,a.pin),'--args-file',args)
  need(a.pin is None,'detached project has no ProgramPin','E_PIN')
  flags=[]
  if 'prepared_core' in meta:
   need(meta['prepared_core']==self.prepared_core and isinstance(meta.get('prepared_checked_ir_sha256'),str),'unknown prepared core identity','E_PIN')
   need(sha(canonical(read(d/'app.json')))==meta['application_sha256']and sha(canonical(read(d/'library.lock.json')))==meta['lock_sha256'],'prepared exact app/lock changed; create explicit new project instead','E_PIN')
   flags=self.typed_flags()
  z=self.cli('run','--package',d/'app.json','--package-entry',meta['entry'],'--library-dir',d/'library','--library-lock',d/'library.lock.json','--args-file',args,*flags)
  if flags:need(z['engine']['sha256']==self.prepared_core['sha256']and z['core']['checked_ir_sha256']==meta['prepared_checked_ir_sha256'] and z['core']['effect_mask']==0 and z['core']['independent_transport_verified'] is True,'prepared exact pure runtime differs','E_PIN')
  return z
 def upgrade_plan(self,a):
  d=Path(a.directory).resolve();out=Path(a.output).absolute();need(not os.path.lexists(out)and out.parent.is_dir(),'new plan directory required','E_OUTPUT')
  scope=self.call_scope(d,a.pin);base=read(Path(a.pin)if a.pin else d/'project.pin')
  q=self.cli('query',*scope,'--request',json.dumps({'relation':'standard-project','max_bytes':65536},separators=(',',':')))
  proof=q.get('library_lock_provenance');need(proof is not None and 'lock_revision_count'in q,'workspace lacks explicit original library-upgrades scope','E_SCOPE')
  before=proof['ordinary_lock'];byid={r['id']:r for r in before['packages']};need(len(byid)==len(before['packages']),'initial upgrade scope requires one exact version per identity','E_SCOPE')
  chosen={}
  for k in a.replace:
   need(k in self.rows and '@'in k,'unknown exact replacement coordinate','E_LIBRARY_LOCK');row=self.rows[k];i=row['id']
   need(i in byid,'adding/removing accepted dependency needs distinct explicit migration; no automatic update','E_LIBRARY_LOCK')
   need(i not in chosen and byid[i]['version']!=row['version'],'explicit different version required once per identity','E_LIBRARY_LOCK');chosen[i]=row
  need(bool(chosen),'explicit replacement coordinate required')
  with tempfile.TemporaryDirectory(prefix='.bind-lock-plan-',dir=out.parent)as td:
   t=Path(td)/'plan';t.mkdir()
   import contextlib,io
   with contextlib.redirect_stdout(io.StringIO()):self.cat.stage(self.catalog,self.rows,self.root,t/'library',[row['coordinate']for row in chosen.values()],False)
   new={'schema':'bind-library-lock-v1','packages':sorted([{'id':i,'version':chosen[i]['version'],'sha256':chosen[i]['canonical_sha256']}if i in chosen else x for i,x in byid.items()],key=lambda x:(x['id'],x['version']))}
   design={'schema':'bind-standard-lock-upgrade-design-v1','expected_lock_sha256':sha(canonical(before)),'new_lock':new,'replacement_packages':[read(t/'library'/(row['coordinate']+'.json'))for row in chosen.values()]}
   write(t/'design.json',design);write(t/'candidate.lock.json',new);write(t/'base.pin',base)
   rq={'relation':'standard-lock-upgrade-draft','design':design,'max_bytes':65536};write(t/'draft-request.json',rq)
   draft=self.cli('query',*scope,'--request-file',t/'draft-request.json')
   need(draft['draft']['base_program']==base and draft['draft_sha256']==sha(canonical(draft['draft'])),'exact original draft identity','E_PIN')
   request={'op':'standard_lock_upgrade_v1','design':design,'draft_sha256':draft['draft_sha256']};write(t/'request.json',request)
   result=self.cli('preview',*scope,'--request-file',t/'request.json');preview=result['preview']
   need(preview['program']==base and preview['status']=='checked_candidate_execution_pending'and preview['runtime_cases']=='not_run_in_preview'and preview['candidate_source_sha256']==draft['draft']['candidate_source_sha256'],'actual original preview not matching exact draft','E_PIN')
   write(t/'draft.json',draft);write(t/'preview.json',result)
   summary={'ok':True,'status':'NOT_PUBLISHED','base_program':base,'draft_sha256':draft['draft_sha256'],'preview_token':preview['preview_token'],'changed_packages':draft['draft']['changed_packages'],'app_call_retargets':len(draft['draft']['app_call_retargets']),'retained_port_mapping':len(draft['draft']['retained_port_mapping']),'original_business_gate':'not_run_in_preview','grant_source':'none_from_library_lock'}
   write(t/'plan.json',summary);need(not os.path.lexists(out),'plan destination appeared','E_OUTPUT');publish_dir(t,out)
  return summary
 def upgrade_commit(self,a):
  d=Path(a.directory).resolve();plan=Path(a.plan).resolve();out=Path(a.output_pin).absolute();receipt=Path(str(out)+'.receipt.json');need(not os.path.lexists(out)and not os.path.lexists(receipt)and out.parent.is_dir(),'new distinct output pin and receipt required','E_OUTPUT')
  meta=read(plan/'plan.json');base=read(plan/'base.pin');req=read(plan/'request.json')
  need(meta['status']=='NOT_PUBLISHED'and meta['base_program']==base and meta['preview_token']==a.approve_preview,'explicit exact displayed preview token required','E_STALE')
  # Actual re-preview from the same historical base, no manual source write,
  # then existing commit runs original Gate and CAS. Old pin never overwritten.
  scope=self.call_scope(d,plan/'base.pin')
  p=self.cli('preview',*scope,'--request-file',plan/'request.json')['preview']
  need(p['preview_token']==a.approve_preview and p['program']==base,'original current preview identity differs','E_STALE')
  x=self.cli('commit',*scope,'--request-file',plan/'request.json','--preview-token',a.approve_preview)
  try:write(out,x['program']);write(receipt,x)
  except OSError as e:fail('E_OUTPUT','commit already published by original Gate; save returned accepted ProgramPin explicitly: '+str(e),{'published':True,'program':x['program'],'receipt':x})
  return {'ok':True,'status':'PUBLISHED_BY_ORIGINAL_GATE_CAS','program':x['program'],'old_pin_unchanged':True,'new_pin_file':str(out),'receipt_file':str(out)+'.receipt.json'}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True);p.add_argument('--bind',type=Path);subs=p.add_subparsers(dest='action',required=True)
 q=subs.add_parser('find');q.add_argument('query');q.add_argument('--all',action='store_true')
 q=subs.add_parser('prepare');q.add_argument('--package',type=Path,required=True);q.add_argument('--entry',required=True);q.add_argument('--directory',type=Path,required=True);q.add_argument('--args-file',type=Path,required=True);q.add_argument('--add',action='append',default=[]);q.add_argument('--policy',type=Path);q.add_argument('--approved-spec-sha256');q.add_argument('--library-upgrades',action='store_true')
 q=subs.add_parser('run');q.add_argument('--directory',type=Path,required=True);q.add_argument('--pin',type=Path);q.add_argument('--args-file',type=Path)
 q=subs.add_parser('upgrade-plan');q.add_argument('--directory',type=Path,required=True);q.add_argument('--pin',type=Path);q.add_argument('--replace',action='append',required=True);q.add_argument('--output',type=Path,required=True)
 q=subs.add_parser('upgrade-commit');q.add_argument('--directory',type=Path,required=True);q.add_argument('--plan',type=Path,required=True);q.add_argument('--approve-preview',required=True);q.add_argument('--output-pin',type=Path,required=True)
 a=p.parse_args()
 try:
  w=Workflow(a.root,a.bind)
  if a.action=='find':x=w.find(a.query,a.all)
  elif a.action=='prepare':x=w.prepare(a)
  elif a.action=='run':x=w.run(a)
  elif a.action=='upgrade-plan':x=w.upgrade_plan(a)
  else:x=w.upgrade_commit(a)
  print(json.dumps(x,ensure_ascii=False,sort_keys=True))
 except (ValueError,OSError,KeyError)as e:
  print(json.dumps({'ok':False,'code':getattr(e,'code','E_INPUT'),'error':str(e),'detail':getattr(e,'detail',None)},ensure_ascii=False,sort_keys=True));return 2
if __name__=='__main__':sys.exit(main())
