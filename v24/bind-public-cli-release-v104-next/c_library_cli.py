"""One public fixed reviewed C library catalogue; adapter selection is
metadata, never a host grant or arbitrary dynamic loader.
"""
from pathlib import Path
import hashlib,json
CAT_REL='bind-c-library-catalog-v88/reviewed_catalog.json'
CAT_SHA='c8ad842b6800f58738ee24b74f4416c3143fc9754fff51c7d00a62ceb5bb54b0'
BACKENDS={'existing-zlib-static-v87':('c_library_zlib_v87.py','417b92ea9b79f4c8508dd229160fc56c7d3a29333ab585c80e47c81d563ebc63'),'existing-sqlite-sealed-v42':('sqlite_library_backend.py','7ff556fd5804ceeb5538aaba6c30b96074450b2243672db39230c86a6e0c7668')}
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def catalog(root):
 p=root/CAT_REL
 if not p.is_file() or digest(p)!=CAT_SHA:raise ValueError('exact installed reviewed C library catalogue differs')
 x=json.loads(p.read_bytes())
 if x.get('schema')!='bind-reviewed-c-library-catalog-v1' or not isinstance(x.get('entries'),dict)or any(v.get('adapter')not in BACKENDS for v in x['entries'].values()):raise ValueError('unrecognized reviewed C library catalogue')
 return x['entries']
def register(subs):
 entries=catalog(Path(__file__).resolve().parent.parent);p=subs.add_parser('c-library',help='inspect and prepare exact reviewed existing C library capabilities (no grants)')
 a=p.add_subparsers(dest='c_library_action',required=True)
 a.add_parser('list',help='list exact locally reviewed library capabilities; no execution or grants')
 i=a.add_parser('inspect',help='actual reviewed header/provider and ELF symbol metadata, no code execution')
 i.add_argument('--library',choices=tuple(entries),required=True)
 i.add_argument('--symbol',action='append',default=[],help='optional exact C symbol, metadata only when not bound')
 g=a.add_parser('prepare',help='prepare the exact existing reviewed typed package and core; no runtime execution or grant')
 g.add_argument('--library',choices=tuple(entries),required=True)
 g.add_argument('--output',type=Path,required=True)
def invoke(a,*,root,read_json,canon,publish_files,need):
 entries=catalog(root)
 if a.c_library_action=='list':
  rows=[{'library':n,**{k:v[k]for k in ('package','machine_code','source_basis','grant_scope','grant','resource','endpoint_policy')if k in v}}for n,v in entries.items()]
  return {'ok':True,'status':'reviewed_local_catalog_metadata_only','catalog_sha256':CAT_SHA,'libraries':rows,'default_grants':[],'permission_granted':False,'foreign_execution':False},0
 need(a.library in entries,'E_SCOPE','exact reviewed library selection required')
 entry=entries[a.library];backend=entry['adapter'];name,pin=BACKENDS[backend];here=Path(__file__).resolve().parent
 need((here/name).is_file()and digest(here/name)==pin,'E_ENGINE','exact reviewed C library backend differs')
 if backend=='existing-zlib-static-v87':
  import c_library_zlib_v87 as z
  return z.invoke(a,root=root,read_json=read_json,canon=canon,publish_files=publish_files,need=need)
 if backend=='existing-sqlite-sealed-v42':
  import sqlite_library_backend as s
  return s.invoke(a,entry,CAT_SHA,root=root,read_json=read_json,canon=canon,publish_files=publish_files,need=need)
 need(False,'E_SCOPE','unknown reviewed library backend')
