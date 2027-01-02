"""Closed C embedded array standard projection, exact official AST + actual GCC."""
from pathlib import Path
from embedded_c_bridge import Import,can,sha,need,Reject
from embedded_c_compiler import compiler,source_set
from embedded_c_clang import inspect
from embedded_c_reverse import Emit
def ingest(p,prefix,version):
 t,owners,m,raw,c=compiler(p);i=Import(t,owners,m,prefix,version);w=i.run();cl=inspect(p,i)
 o={'schema':'bind-c-embedded-array-origin-v1','manifest':m,'compiler':c,'actual_clang':cl,'struct':i.st,'functions':i.defs,'entry':i.entry,'prefix':i.prefix,'version':i.version,'calls':i.calls,'fields':i.fields,'guards':i.guards,'wire_sha256':sha(can(w))}
 if i.loops:o['loop_contracts']=i.loops
 return w,o
def identity(o):
 return {**{k:o[k]for k in ('struct','functions','entry','prefix','version')},'actual_clang_functions':o['actual_clang']['functions'],'actual_clang_fields':o['actual_clang']['fields'],**({'loop_contracts':o['loop_contracts']}if 'loop_contracts'in o else {})}
