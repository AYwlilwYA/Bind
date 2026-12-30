"""One public fixed reviewed C library catalogue; adapter selection is
metadata, never a host grant or arbitrary dynamic loader.
"""
from pathlib import Path
import hashlib,json,importlib.util
CONNECTIONS_REL='bind-c-library-connections-v130/connections.py'
CONNECTIONS_SHA='c9534d13cce29acb6a641a1e1bee78ae812178326167500ee70964a2ca28d025'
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
 i.add_argument('--connections',action='store_true',help='compact readonly crosswalk for one exact reviewed C symbol; no execution grant')
 i.add_argument('--connection-source',type=Path,help='optional exact declaration-only C source cut to verify against actual header')
 i.add_argument('--expect-connection-source-sha256',help='required exact raw digest when supplying a declaration source cut')
 i.add_argument('--connection-namespace',help='optional exact reviewed external namespace assertion')
 i.add_argument('--connection-abi',help='optional exact reviewed external ABI assertion')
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
 connections=None
 if a.c_library_action=='inspect':
  related=any(v is not None for v in (a.connection_source,a.expect_connection_source_sha256,a.connection_namespace,a.connection_abi))
  need(not related or a.connections,'E_INPUT','connection options require explicit --connections')
  if a.connections:
   q=here.parent/CONNECTIONS_REL;need(q.is_file()and digest(q)==CONNECTIONS_SHA,'E_ENGINE','exact readonly C connection component differs')
   sp=importlib.util.spec_from_file_location('bind_c_reviewed_connections_v130',q);connections=importlib.util.module_from_spec(sp);sp.loader.exec_module(connections)
   connections.validate_request(a,need)
 if backend=='existing-zlib-static-v87':
  import c_library_zlib_v87 as z
  try:r,rc=z.invoke(a,root=root,read_json=read_json,canon=canon,publish_files=publish_files,need=need)
  except Exception as e:
   if connections is not None and getattr(e,'code',None)=='E_SCOPE'and str(e)=='exact unique C symbols actually declared in reviewed header':
    return connections.reject(a.symbol[0],'selected C symbol absent from actual reviewed library header; no capability admitted')
   raise
  if connections is not None and rc==0:return connections.invoke(a,r,root=root,here=here,canon=canon,publish_files=publish_files,need=need)
  return r,rc
 if backend=='existing-sqlite-sealed-v42':
  import sqlite_library_backend as s
  return s.invoke(a,entry,CAT_SHA,root=root,read_json=read_json,canon=canon,publish_files=publish_files,need=need)
 need(False,'E_SCOPE','unknown reviewed library backend')
