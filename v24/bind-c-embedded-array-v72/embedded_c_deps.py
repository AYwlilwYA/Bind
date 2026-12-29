"""Closed C11 LP64 struct values and known local data-pointer aliases via
ordinary records and cells; pycparser AST + independent actual GCC checks.
No numerical pointer, arbitrary ABI, external memory or code execution."""
from __future__ import annotations
import argparse,copy,hashlib,json,os,pathlib,re,subprocess,sys,tempfile
from pycparser import c_ast
P=pathlib.Path;HERE=P(__file__).resolve().parent
# Reuse the already reviewed GCC+pycparser adapter, not a C syntax parser.
root=HERE.parent
if not (root/'bind-c-callback-v35').is_dir():
 root=P(os.environ.get('BIND_STRUCT_READONLY_ROOT','/dev/null'))
for rel,digest in {'bind-c-callback-v35/callback_bridge.py':'c0daaaecab537954ed33e29012048f7e2b637519fef9e7dbfef5bd94006f257b','bind-c-function-types/declare.py':'856f3f78e4105bb062367e1a63021cf1e2476692be07ed3cbd9b222dd3d8a5cf','bind-cpp-semantic-v27/inspect_cpp.py':'dfdc9af263fbe5e428d4c954eab994cfdc8b5ee8db735209994948c7a4e45043'}.items():
 if hashlib.sha256((root/rel).read_bytes()).hexdigest()!=digest:raise RuntimeError('exact installed C AST/compiler dependency required')
sys.path.insert(0,str(root/'bind-c-callback-v35'))
import callback_bridge as B
C= B.decl
CORE='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73'
PROFILE='c-lp64-local-struct-v1'
LONG='long';BOOL='condition'
Reject=B.Reject;need=B.need;can=B.can;sha=B.sha;name=B.name;ref=B.ref;const=B.const;end=B.end;read=B.read
def const(v):return {'op':'const','value':v}if isinstance(v,str)else B.const(v)
def prim(n,*a):return {'op':'prim','name':n,'args':list(a)}
def bind(i,v):return {'op':'bind','target':i,'value':v}
