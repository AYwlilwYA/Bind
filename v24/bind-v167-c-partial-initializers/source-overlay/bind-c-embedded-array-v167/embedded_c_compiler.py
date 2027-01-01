"""Reuse reviewed exact V48 project source-set/compiler admission. No new parser."""
import re,tempfile
from pycparser import c_ast,CParser,c_generator
import embedded_c_deps as S
from embedded_c_deps import P,need,can,sha
def source_set(src):
 m,raw=S.read(src)
 need(set(m)=={'schema','project','header','units','entry'}and m['schema']=='bind-c-embedded-array-project-v1'and re.fullmatch('[A-Za-z0-9_.-]{1,80}',m['project']),'E_INPUT','exact closed C project manifest')
 def row(r,suffix):
  need(isinstance(r,dict)and set(r)=={'path','sha256'}and isinstance(r['path'],str)and re.fullmatch('[A-Za-z_][A-Za-z0-9_]*'+re.escape(suffix),r['path']),'E_INPUT','adjacent exact simple C/header filename')
  b=S.B.checked_input(src.parent/r['path'],128*1024);need(sha(b)==r['sha256'],'E_PIN','source member SHA differs');return r['path'],b
 hn,hb=row(m['header'],'.h');need(type(m['units'])is list and 2<=len(m['units'])<=8,'E_RESOURCE','explicit 2-8 closed compilation units')
 files={hn:hb}
 for q in m['units']:
  n,b=row(q,'.c');need(n not in files,'E_INPUT','unique C source filename');files[n]=b
 need(sum(map(len,files.values()))<=256*1024 and m['entry'] and set(m['entry'])=={'unit','symbol'}and m['entry']['unit'] in files and m['entry']['unit']!=hn,'E_INPUT','bounded project/entry')
 return m,raw,files
def compiler(src):
 m,raw,files=source_set(src);hn=m['header']['path'];cpp=S.B.command;gcc=S.B.GCC;gen=c_generator.CGenerator()
 need(b'#'not in files[hn]and b'\x00'not in files[hn]and b'\\\n'not in files[hn]and b'??'not in files[hn],'E_UNSUPPORTED','closed header contains declarations only, no macros/directives')
 for n,b in files.items():
  if n==hn:continue
  first,sep,body=b.partition(b'\n');need(first.rstrip(b'\r')==('#include "'+hn+'"').encode()and sep and b'#'not in body and b'\x00'not in b and b'\\\n'not in b and b'??'not in b,'E_UNSUPPORTED','one exact project header include, no other directives/trigraph/splice')
 with tempfile.TemporaryDirectory(prefix='bind-c-embedded-project-')as td:
  w=P(td)
  for n,b in files.items():(w/n).write_bytes(b)
  rc,o,err=cpp([gcc,'--version'],w);version=o.decode().splitlines()[0];need(rc==0 and '14.2.0'in version,'E_ENGINE','exact GCC14.2 compiler')
  rc,o,err=cpp([gcc,'-dumpmachine'],w);need(rc==0 and o.strip()==b'x86_64-linux-gnu','E_ENGINE','exact actual LP64 target')
  rc,o,err=cpp([gcc,'-dM','-E','-x','c','/dev/null'],w)
  for k,v in [('__SIZEOF_LONG__','8'),('__SIZEOF_POINTER__','8'),('__SIZEOF_INT__','4'),('__CHAR_BIT__','8')]:
   need(rc==0 and re.search(rb'^#define '+k.encode()+rb' '+v.encode()+rb'$',o,re.M),'E_ABI','actual GCC LP64 changed')
  rc,o,err=cpp([gcc,'-std=c11','-E','-P','-nostdinc','-x','c',hn],w);need(rc==0,'E_C_CHECK','actual GCC header preprocess')
  header=CParser().parse(o.decode());hh=sha(o);signature=[gen.visit(x)for x in header.ext];nodes=list(header.ext);owners={};receipts={};objs=[]
  for n in files:
   if n==hn:continue
   flags=['-std=c11','-pedantic-errors','-Werror=incompatible-pointer-types','-Werror=discarded-qualifiers','-Werror=int-conversion','-Werror=implicit-function-declaration','-Werror=return-type','-nostdinc']
   rc,o,err=cpp([gcc,*flags,'-fsyntax-only',n],w);need(rc==0,'E_C_CHECK','actual GCC TU rejected '+n+': '+err.decode(errors='replace')[:1200])
   rc,o,err=cpp([gcc,'-std=c11','-E','-P','-nostdinc',n],w);need(rc==0 and len(o)<=256*1024,'E_C_CHECK','actual project preprocess failed')
   t=CParser().parse(o.decode());need([gen.visit(x)for x in t.ext[:len(signature)]]==signature,'E_IDENTITY','TU actual header AST differs')
   for x in t.ext[len(signature):]:nodes.append(x);owners[id(x)]=n
   obj=n+'.o';rc,a,e=cpp([gcc,*flags,'-O0','-c',n,'-o',obj],w);need(rc==0,'E_C_CHECK','actual GCC compilation refused '+n+': '+e.decode(errors='replace')[:1000]);objs.append(obj)
   receipts[n]={'preprocessed_sha256':sha(o),'object_sha256':sha((w/obj).read_bytes())}
  rc,o,err=cpp([gcc,'-r','-o','linked.o',*objs],w);need(rc==0,'E_C_CHECK','actual multi-TU relocation link failed')
  rc,o,err=cpp(['/usr/bin/nm','-u','linked.o'],w);need(rc==0 and not o.strip(),'E_UNSUPPORTED','closed actual object linkage required; unresolved symbol')
  linkhash=sha((w/'linked.o').read_bytes())
 m2,rr,ff=source_set(src);need(rr==raw and ff==files,'E_PIN','source set changed')
 return c_ast.FileAST(nodes),owners,m,raw,{'driver':version,'target':'x86_64-linux-gnu','driver_sha256':sha(P(gcc).read_bytes()),'header_preprocessed_sha256':hh,'units':receipts,'relocatable_closed_link_sha256':linkhash,'actual_external_undefined_symbols':[]}
