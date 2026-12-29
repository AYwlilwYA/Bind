"""Bounded actual GNU C preprocessing, only explicitly declared closed inputs.

No macro evaluator, no arbitrary compiler command/path/flags from source.
The calling C projection checks the actual expanded AST, not macro names.
"""
from __future__ import annotations
import hashlib,json,os,re,resource,selectors,signal,subprocess,tempfile,time
from pathlib import Path,PurePosixPath
PROFILE='bind-gcc-cpp-closed-v1'
CAPSULE='bind-c-lp64-capsule-v1'
DRIVER=Path('/usr/bin/gcc')
STD={'stdint.h','stdbool.h','limits.h'}
MAX_OUTPUT=4*1024*1024;MAX_ERR=256*1024;MAX_LINES=200000
MACRO_MAX=512;MAX_MACRO_BODY=2048;MAX_TUS=32;TIMEOUT=8
ENV={'PATH':'/usr/bin:/bin','LANG':'C','LC_ALL':'C','TZ':'UTC','SOURCE_DATE_EPOCH':'0'}
NAME=re.compile(r'[A-Za-z][A-Za-z0-9_]*\Z')
IMPLEMENTATION_NAME=re.compile(r'_[A-Za-z][A-Za-z0-9_]*\Z')
C11_RESERVED={'_Alignas','_Alignof','_Atomic','_Bool','_Complex','_Generic','_Imaginary','_Noreturn','_Static_assert','_Thread_local','_Pragma'}
# Explicit exclusions for this closed ordinary hosted linkage profile, not
# a claim to enumerate every possible host library's implementation symbols.
LINK_RESERVED={'_start','_init','_fini','_DYNAMIC','_GLOBAL_OFFSET_TABLE_','_end','_edata','_etext','_bss_start','_fdata','_ftext','_gp','_init_array_start','_fini_array_start','_Exit','_exit','_setjmp','_longjmp'}
def implementation_symbol_spelling(n):
 return isinstance(n,str)and len(n)<=128 and IMPLEMENTATION_NAME.fullmatch(n)and n not in C11_RESERVED|LINK_RESERVED and not n.startswith(('_IO_','_Unwind_'))
MARK=re.compile(r'^#\s+(\d+)\s+"([^"\\]+)"(?:[ \t]+([0-9 ]+))?[ \t]*$')
SCOPE='manifest literal quoted and explicitly mapped project-angle includes + pinned ABI capsule + conventional guards and bounded ordinary macros; expanded AST only; no arbitrary CPP directives or host system headers'
class CppError(Exception):
 def __init__(self,code,message,location='$'):self.code=code;self.message=message;self.location=location;super().__init__(message)
 def data(self):return {'ok':False,'code':self.code,'error':self.message,'path':self.location}
def need(ok,code,msg,p='$'):
 if not ok:raise CppError(code,msg,p)
def rawsha(p):
 h=hashlib.sha256()
 with open(p,'rb')as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def capsule(abi):
 need(abi in ('lp64-signed-char','lp64-unsigned-char'),'E_ABI','exact supported GNU LP64 char ABI')
 # No declarations are emitted by these projection capsules. The existing
 # exact LP64 parser prelude supplies the canonical typedefs. The actual GCC
 # compiler comparison uses its real local headers, not these capsules.
 macro={}
 for w in (8,16,32,64):
  hi=(1<<(w-1))-1;u=(1<<w)-1;suffix='L'if w==64 else '';us='UL'if w==64 else'U'if w==32 else''
  macro[f'INT{w}_MAX']=str(hi)+suffix
  macro[f'INT{w}_MIN']=f'(-{hi}{suffix} - 1{suffix})'
  macro[f'UINT{w}_MAX']=str(u)+us
 lim={'CHAR_BIT':'8','SCHAR_MIN':'(-127 - 1)','SCHAR_MAX':'127','UCHAR_MAX':'255',
      'CHAR_MIN':'(-127 - 1)'if abi=='lp64-signed-char'else'0','CHAR_MAX':'127'if abi=='lp64-signed-char'else'255',
      'SHRT_MIN':'(-32767 - 1)','SHRT_MAX':'32767','USHRT_MAX':'65535',
      'INT_MIN':'(-2147483647 - 1)','INT_MAX':'2147483647','UINT_MAX':'4294967295U',
      'LONG_MIN':'(-9223372036854775807L - 1L)','LONG_MAX':'9223372036854775807L','ULONG_MAX':'18446744073709551615UL',
      'LLONG_MIN':'(-9223372036854775807LL - 1LL)','LLONG_MAX':'9223372036854775807LL','ULLONG_MAX':'18446744073709551615ULL'}
 bools={'bool':'_Bool','true':'1','false':'0'}
 def header(n,values):
  guard='BIND_CPP_CAPSULE_'+n.replace('.','_').upper()
  return ('#ifndef '+guard+'\n#define '+guard+'\n'+''.join('#define '+k+' '+v+'\n'for k,v in sorted(values.items()))+'#endif\n').encode()
 return {n:header(n,v)for n,v in [('stdint.h',macro),('stdbool.h',bools),('limits.h',lim)]}
def identity(abi):
 need(DRIVER.exists(),'E_ENGINE','trusted local /usr/bin/gcc preprocessor unavailable')
 driver=DRIVER.resolve();need(driver.is_file()and driver.parent==Path('/usr/bin')and re.fullmatch(r'(?:[A-Za-z0-9_.-]+-)?gcc(?:-[0-9]+)?',driver.name),'E_ENGINE','fixed installed GCC driver unavailable')
 cmd=[str(driver),'-print-prog-name=cc1']
 try:r=subprocess.run(cmd,capture_output=True,env=ENV,timeout=3,check=False)
 except (OSError,subprocess.TimeoutExpired):raise CppError('E_ENGINE','cannot resolve trusted GCC cc1')
 need(r.returncode==0 and len(r.stdout)<=4096 and not r.stderr,'E_ENGINE','cannot resolve exact local GCC cc1')
 try:cc1=Path(r.stdout.decode('ascii').strip()).resolve(strict=True)
 except (OSError,UnicodeError):raise CppError('E_ENGINE','local cc1 executable path unavailable')
 need(Path(r.stdout.decode('ascii').strip()).is_absolute()and cc1.is_file()and str(cc1).startswith(('/usr/lib/gcc/','/usr/libexec/gcc/')),'E_ENGINE','cc1 must be installed GCC helper, no source-selected path')
 caps=capsule(abi);doc={'profile':PROFILE,'driver_sha256':rawsha(driver),'cc1_sha256':rawsha(cc1),'capsule':CAPSULE,'capsule_sha256':digest({k:hashlib.sha256(v).hexdigest()for k,v in caps.items()})}
 return doc,driver,cc1,caps

def implementation_owners(p,driver,cc1,caps):
 """Explicit project-owned header macro AND external symbol declarations.
 Single-leading underscore declarations are a closed implementation
 namespace, not a host link/FFI or arbitrary builtin grant.
 """
 macro_doc=p.doc.get('project_header_implementation_macros',{});symbol_doc=p.doc.get('project_header_implementation_symbols',{})
 need(isinstance(macro_doc,dict)and len(macro_doc)<=128 and isinstance(symbol_doc,dict)and len(symbol_doc)<=128,'E_SCHEMA','bounded explicit project header implementation ownership maps')
 if not macro_doc and not symbol_doc:return {},{},None
 by_id={h:q for q,h in p.headers.items()};owners={};symbols={}
 reserved={'bool','true','false',*C11_RESERVED,*p.width_typedefs,*p.width_macro_types}
 for c in caps.values():reserved.update(x.decode()for x in re.findall(rb'^#define ([A-Za-z_][A-Za-z0-9_]*)',c,re.M))
 flag='-fsigned-char'if p.abi=='lp64-signed-char'else'-funsigned-char'
 with tempfile.TemporaryDirectory(prefix='bind-cpp-predefines-')as td:
  t=Path(td);q=t/'empty.c';q.write_bytes(b'')
  raw=bounded_cpp([str(driver),'-dM','-E','-x','c','-std=c11','-m64',flag,'-nostdinc','-undef','-Werror','-B',str(cc1.parent)+'/',str(q)],t)
 defines=set()
 for line in raw.decode('ascii').splitlines():
  m=re.match(r'^#define ([A-Za-z_][A-Za-z0-9_]*)',line)
  need(m is not None,'E_ENGINE','unexpected actual GCC predefined macro output');defines.add(m[1])
 reserved|=defines
 for doc,out,kind in ((macro_doc,owners,'macro'),(symbol_doc,symbols,'symbol')):
  for h,names in doc.items():
   need(h in by_id and isinstance(names,list)and names and len(names)<=MACRO_MAX,'E_SCHEMA','explicit nonempty authorized '+kind+' list by real HeaderID')
   for n in names:
    safe=isinstance(n,str)and len(n)<=128 and IMPLEMENTATION_NAME.fullmatch(n)
    if kind=='symbol':safe=implementation_symbol_spelling(n)
    need(safe and n not in reserved and n not in owners and n not in symbols,'E_UNSUPPORTED','implementation '+kind+' is not unique project-owned single-underscore name or is toolchain reserved',by_id[h])
    out[n]=by_id[h]
 need(len(owners)+len(symbols)<=MACRO_MAX,'E_RESOURCE','bounded implementation header ownership')
 return owners,symbols,{'actual_predefined_names':sorted(defines),'actual_predefines_sha256':hashlib.sha256(raw).hexdigest()}
def project_guard(p,lines,path,owners):
 non=[i for i,x in enumerate(lines)if x.strip()]
 if not non:return None,lines
 a,z=non[0],non[-1];m=re.fullmatch(r'\s*#\s*ifndef\s+(_[A-Za-z][A-Za-z0-9_]*)\s*',lines[a])
 if m is None:return p.guard_reader(lines,path)
 n=m[1];need(owners.get(n)==path,'E_REF','implementation include guard requires exact authorized owner HeaderID',path)
 need(len(non)>=3 and re.fullmatch(r'\s*#\s*define\s+'+re.escape(n)+r'\s*',lines[non[1]]) and re.fullmatch(r'\s*#\s*endif\s*',lines[z]),'E_UNSUPPORTED','only exact outer conventional include guard',path)
 out=list(lines);out[a]=out[non[1]]=out[z]='';need(not any(re.search(r'\b'+re.escape(n)+r'\b',x)for x in out),'E_UNSUPPORTED','include-guard macro used in semantic source',path)
 return n,out

def preflight(p,doc):
 expected,driver,cc1,caps=identity(p.abi)
 need(doc==expected,'E_ENGINE','explicit preprocessor/ABI capsule pin does not match installed exact trusted GCC')
 need(len(p.units)<=MAX_TUS,'E_RESOURCE','CPP project translation-unit limit')
 owners,symbols,predefined=implementation_owners(p,driver,cc1,caps);owned_definitions=set()
 # Explicit project-angle spelling -> stable declared HeaderID. Derive
 # detached include roots from the real header path; source does not supply
 # filesystem include flags. Reject any ambiguity or standard shadow.
 raw_angles=p.doc.get('project_angle_headers',{});need(isinstance(raw_angles,dict)and len(raw_angles)<=128,'E_SCHEMA','bounded explicit project angle header map')
 by_header={h:path for path,h in p.headers.items()};angles={};roots=set()
 for name,h in sorted(raw_angles.items()):
  q=str(p.safe_rel(name));need(q==name and isinstance(h,str)and h in by_header and PurePosixPath(name).name not in STD|{'bind_checked_width.h','bind_checked32.h'},'E_REF','project angle header must identify exact manifest header, not reserved system/adapter name')
  parts=PurePosixPath(by_header[h]).parts;suffix=PurePosixPath(name).parts
  need(len(parts)>=len(suffix)and parts[-len(suffix):]==suffix,'E_REF','project angle name must be a literal suffix of the declared header path')
  root='/'.join(parts[:-len(suffix)]);roots.add(root);angles[name]={'header_id':h,'path':by_header[h]}
 roots=sorted(roots)
 for root in roots:
  for name in STD:
   q=str(PurePosixPath(root)/name)
   need(not os.path.lexists(p.root/q),'E_REF','project angle root shadows pinned ABI capsule '+q)
 def resolve(name,candidates,expected=None):
  for q in dict.fromkeys(candidates):
   if q in p.headers:
    need(expected is None or q==expected,'E_REF','explicit project angle header would be shadowed: '+name)
    return q
   need(not os.path.lexists(p.root/q),'E_REF','undeclared local file shadows include '+q)
  need(False,'E_REF','header outside explicit closed manifest: '+name)
 # Validate all explicit mappings even if an include is not exercised.
 for name,row in angles.items():resolve(name,[str(PurePosixPath(root)/name)for root in roots],row['path'])
 # Same C phase-2 restrictions as old profile. Phase-3 comments are replaced
 # with one space for directive inspection, not lexed as executable tokens.
 # Reject multiline block comments on directive logical lines conservatively:
 # actual GNU CPP retains exact source line markers, but directives spanning
 # such comments could otherwise make a preflight scanner disagree.
 lines={};guards={};guardnames=set();macro_rows=[];include_rows=[];edges={k:[]for k in p.raw}
 pat=p.width_comment_pattern
 for name,raw in p.raw.items():
  try:text=raw.decode('utf8')
  except UnicodeError:raise CppError('E_INPUT','UTF-8 project text required',name)
  need(not any(ord(c)<32 and c not in '\t\r\n'for c in text)and not re.search(r'\\(?:[ \t]*\r?\n|u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8})|\?\?[=/\'()!<>-]|\r(?!\n)',text),'E_UNSUPPORTED','line splice/trigraph/UCN/control/lone CR prohibited',name)
  # Multiline comments elsewhere are ordinary whitespace. Entire comments
  # are removed before scanning identifiers/directives. To avoid ambiguous
  # comment-spanning directives, refuse any multiline comment with a # token
  # on either adjacent physical line (regardless of # in literal).
  for m in pat.finditer(text):
   z=m.group()
   if z.startswith('/*')and '\n'in z:
    start=text.rfind('\n',0,m.start())+1;end=text.find('\n',m.end());end=len(text)if end<0 else end
    need('#'not in text[start:m.start()]and '#'not in text[m.end():end],'E_UNSUPPORTED','directive spanning block comment prohibited',name)
  text=pat.sub(lambda m:' 'if m.group().startswith(('/*','//'))else m.group(),text)
  need(text.isascii(),'E_UNSUPPORTED','ordinary ASCII execution/preprocessing tokens only',name)
  need(not re.search(r'%\s*:',text),'E_UNSUPPORTED','digraph directive/token-paste forms prohibited',name)
  # A # may occur only in a recognized actual directive. Unsupported builtin
  # inputs, _Pragma and token paste cannot be manufactured by admitted macros.
  def mask_literal(m):return ' 'if not m.group().startswith(('/*','//'))else m.group()
  stripped=pat.sub(mask_literal,text)
  need(not re.search(r'\b(?:__[A-Za-z0-9_]*|_Pragma)\b',stripped),'E_UNSUPPORTED','preprocessor builtin/reserved pragma tokens prohibited',name)
  ls=text.splitlines()
  if name in p.headers:
   guard,ls=project_guard(p,ls,name,owners);guards[name]=guard
   if guard in owners:owned_definitions.add(guard)
   if guard:need(guard not in guardnames and not guard.startswith('BIND_CPP_CAPSULE_'),'E_UNSUPPORTED','duplicate or reserved include guard',name);guardnames.add(guard)
  lines[name]=ls
 reserved={'bool','true','false',*C11_RESERVED,*p.width_typedefs,*p.width_macro_types}
 for c in caps.values():
  reserved.update(re.findall(rb'^#define ([A-Za-z][A-Za-z0-9_]*)',c,re.M))
 reserved={x.decode()if isinstance(x,bytes)else x for x in reserved}
 need(not guardnames&reserved,'E_UNSUPPORTED','standard capsule macro cannot be a project include guard')
 for name,ls in lines.items():
  local_defs=set()
  for i,line in enumerate(ls,1):
   where=f'{name}:{i}'
   clean=pat.sub(lambda m:' ',line)
   need(not any(re.search(r'\b'+re.escape(g)+r'\b',clean)for g in guardnames),'E_UNSUPPORTED','include guard is not a semantic macro',where)
   if not line.lstrip().startswith('#'):
    need('#'not in clean,'E_UNSUPPORTED','unexpected preprocessing token',where);continue
   inc=re.fullmatch(r'\s*#\s*include\s*(<[^>\r\n]+>|"[^"\r\n]+")\s*',line)
   if inc:
    tok=inc[1]
    if tok.startswith('<'):
     target=tok[1:-1]
     if target in STD:include_rows.append({'from':name,'logical_line':i,'capsule':target});continue
     need(target in angles,'E_REF','angle header is neither pinned ABI capsule nor explicit project header',where)
     q=resolve(target,[str(PurePosixPath(root)/target)for root in roots],angles[target]['path']);edges[name].append(q);include_rows.append({'from':name,'logical_line':i,'project_angle_name':target,'to_header_id':p.headers[q],'to':q});continue
    rel=str(p.safe_rel(tok[1:-1]));local=str(PurePosixPath(name).parent/rel)
    need(PurePosixPath(rel).name not in STD|{'bind_checked_width.h','bind_checked32.h'},'E_REF','reserved standard/adapter header cannot be project-owned',where)
    target=resolve(rel,[local,rel,*[str(PurePosixPath(root)/rel)for root in roots]]);edges[name].append(target);include_rows.append({'from':name,'logical_line':i,'to_header_id':p.headers[target],'to':target});continue
   md=re.fullmatch(r'\s*#\s*define\s+([A-Za-z_][A-Za-z0-9_]*)(.*)',line)
   need(md is not None,'E_UNSUPPORTED','only literal includes, exact outer guards and ordinary macros; unknown directive',where)
   macro=md[1];tail=md[2]
   if macro.startswith('_'):
    need(owners.get(macro)==name and macro not in owned_definitions,'E_REF','implementation macro requires exact uniquely authorized owner header',where);owned_definitions.add(macro)
   need(macro not in reserved and macro not in local_defs and not macro.startswith(('bindw_','bw_','BIND_CPP_CAPSULE_')),'E_UNSUPPORTED','duplicate or reserved semantic macro name',where);local_defs.add(macro)
   params=None
   if tail.startswith('('):
    close=tail.find(')');need(close>=0,'E_UNSUPPORTED','ordinary macro parameter list',where);text=tail[1:close].strip();params=[]if not text else [x.strip()for x in text.split(',')]
    need(all(NAME.fullmatch(x)for x in params)and len(params)==len(set(params))and len(params)<=32 and not set(params)&reserved,'E_UNSUPPORTED','ordinary unique named macro parameters, no variadics/reserved names',where);body=tail[close+1:].strip()
   else:
    need(tail and tail[0].isspace(),'E_UNSUPPORTED','ordinary object macro replacement required',where);body=tail.strip()
   need(0<len(body.encode())<=MAX_MACRO_BODY and '#'not in body and '...'not in body,'E_UNSUPPORTED','bounded ordinary replacement, no stringification/token paste/variadics',where)
   macro_rows.append({'name':macro,'kind':'object'if params is None else'function','parameters':params,'from':name,'logical_line':i,'replacement_sha256':hashlib.sha256(body.encode()).hexdigest()})
   need(len(macro_rows)<=MACRO_MAX,'E_RESOURCE','project macro count limit')
 need(set(owners)==owned_definitions,'E_REF','authorized implementation macro names must each be defined exactly once by their real owner header')
 # Reject all cycles rather than relying on a particular include-guard ordering.
 need(len(include_rows)<=4096,'E_RESOURCE','project include edge limit')
 heights={}
 def visit(q,stack):
  need(q not in stack and len(stack)<32,'E_UNSUPPORTED','cycle or excessive include depth',q)
  if q not in heights:heights[q]=1+max((visit(j,stack+[q])for j in edges[q]),default=0)
  need(len(stack)+heights[q]<=32,'E_RESOURCE','excessive include depth',q);return heights[q]
 for q in p.units.values():visit(q,[])
 return {'pins':expected,'driver':driver,'cc1':cc1,'caps':caps,'macros':macro_rows,'declared_include_edges':include_rows,'project_angle_headers':angles,'project_angle_roots':roots,'implementation_macro_owners':{n:p.headers[q]for n,q in sorted(owners.items())},'implementation_symbol_owners':{n:p.headers[q]for n,q in sorted(symbols.items())},'predefined':predefined,'reserved_unexpanded':sorted({x.decode()for c in caps.values()for x in re.findall(rb'^#define ([A-Za-z_][A-Za-z0-9_]*)',c,re.M)}),'units':{}}
def limits():
 resource.setrlimit(resource.RLIMIT_CPU,(5,6))
 resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2))
 resource.setrlimit(resource.RLIMIT_CORE,(0,0))
def bounded_cpp(cmd,cwd):
 start=time.monotonic()
 try:proc=subprocess.Popen(cmd,cwd=cwd,env=ENV,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True,preexec_fn=limits)
 except OSError as e:raise CppError('E_ENGINE','trusted GCC CPP failed to start: '+str(e))
 buffers={'stdout':bytearray(),'stderr':bytearray()};sel=selectors.DefaultSelector();complete=False
 for k in buffers:sel.register(getattr(proc,k),selectors.EVENT_READ,k)
 try:
  while sel.get_map():
   left=TIMEOUT-(time.monotonic()-start);need(left>0,'E_RESOURCE','CPP wall deadline exceeded')
   ready=sel.select(left)
   need(bool(ready),'E_RESOURCE','CPP wall deadline exceeded')
   for key,_ in ready:
    k=key.data;z=os.read(key.fileobj.fileno(),65536)
    if not z:sel.unregister(key.fileobj);continue
    buffers[k]+=z;need(len(buffers[k])<=(MAX_OUTPUT if k=='stdout'else MAX_ERR),'E_RESOURCE','CPP output exceeded bound')
  try:rc=proc.wait(timeout=max(.01,TIMEOUT-(time.monotonic()-start)))
  except subprocess.TimeoutExpired:raise CppError('E_RESOURCE','CPP wall deadline exceeded')
  need(rc==0,'E_CPP','actual trusted GCC CPP rejected input: '+bytes(buffers['stderr'])[:2000].decode('utf8','replace'))
  need(not buffers['stderr'],'E_CPP','actual trusted GCC CPP diagnostic rejected')
  complete=True;return bytes(buffers['stdout'])
 finally:
  sel.close()
  if not complete:
   # A driver can exit while a descendant still holds an output pipe.
   # On any failure kill the dedicated group, not just the live driver.
   try:os.killpg(proc.pid,signal.SIGKILL)
   except ProcessLookupError:pass
   proc.wait()
  for k in buffers:getattr(proc,k).close()
def expand(p,u):
 state=p.cpp;expected,driver,cc1,caps=identity(p.abi);need(expected==state['pins']and driver==state['driver']and cc1==state['cc1'],'E_ENGINE','actual preprocessor identity changed')
 with tempfile.TemporaryDirectory(prefix='bind-cpp-closed-')as td:
  r=Path(td);src=r/'project';cap=r/'capsule';src.mkdir();cap.mkdir()
  for name,raw in p.raw.items():
   q=src/name;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(raw)
  for name,raw in caps.items():(cap/name).write_bytes(raw)
  flag='-fsigned-char'if p.abi=='lp64-signed-char'else'-funsigned-char'
  # -iquote is deliberately not -I: angle headers cannot be shadowed by project.
  root_paths=[str(src/q)for q in state['project_angle_roots']]
  # Explicit derived roots only; original relative locations preserved,
  # no alias copying of headers or host/system search.
  args=['-E','-x','c','-std=c11','-m64',flag,'-nostdinc','-undef','-Werror','-fno-working-directory','-fno-canonical-system-headers','-fdiagnostics-color=never','-B',str(cc1.parent)+'/', '-iquote',str(src),*[x for q in root_paths for x in ('-I',q)],'-isystem',str(cap),p.units[u]]
  raw=bounded_cpp([str(driver),*args],src)
  text=raw.decode('utf8');rows=[];markers=[];entries=[];current=None;lineno=0;seen_caps=set();stdint_row=None
  def resolve(name):
   if name in ('<built-in>','<command-line>'):return ('pseudo',name)
   q=Path(name);q=(q if q.is_absolute()else src/q).resolve()
   try:
    rel=str(q.relative_to(src))
    if rel in p.raw:return ('source',rel)
   except ValueError:pass
   try:
    rel=str(q.relative_to(cap))
    if rel in caps:return ('capsule',rel)
   except ValueError:pass
   raise CppError('E_REF','actual CPP line marker outside declared project/capsule')
  for line in text.splitlines():
   if line.startswith('#'):
    m=MARK.fullmatch(line);need(m is not None,'E_CPP','unexpected actual preprocessing directive/output')
    previous=current;previous_line=lineno;current=resolve(m[2]);lineno=int(m[1]);flags=[]if not m[3]else [int(x)for x in m[3].split()]
    need(all(x in (1,2,3,4)for x in flags),'E_CPP','unknown actual GCC line marker flag');markers.append({'scope':current[0],'path':current[1],'line':lineno,'flags':flags})
    if 1 in flags and current[0]=='source'and current[1]in p.headers:
     entries.append({'entered_header_id':p.headers[current[1]],'path':current[1],'prior_marker_path':previous[1]if previous else None,'prior_next_line':previous_line})
    if current[0]=='capsule':
     if current[1]=='stdint.h'and 'stdint.h'not in seen_caps:stdint_row=len(rows)
     seen_caps.add(current[1])
   else:
    need(current is not None,'E_CPP','unattributed preprocessor output')
    if current[0]=='source':rows.append((line,current[1],lineno))
    else:need(not line.strip(),'E_CPP','non-macro code emitted from pseudo/system capsule')
    lineno+=1
   need(len(rows)<=MAX_LINES and len(markers)<=MAX_LINES,'E_RESOURCE','expanded source line/marker limit')
  # Primitive-only TUs need no unrelated capsule. stdint typedefs are
  # injected at the actual first stdint marker, never before it.
  after,_,_,_=identity(p.abi);need(after==expected,'E_ENGINE','actual preprocessor identity changed during expansion')
  normalized={'rows':[[s,q,n]for s,q,n in rows],'markers':markers}
  state['units'][u]={'input_unit':p.units[u],'expanded_ast_text_sha256':hashlib.sha256('\n'.join(x[0]for x in rows).encode()).hexdigest(),'expanded_with_origins_sha256':digest(normalized),'actual_marker_count':len(markers),'actual_marker_sha256':digest(markers),'actual_header_entries':entries,'actual_capsule_headers':sorted(seen_caps),'stdint_type_prelude_before_source_row':stdint_row,'expanded_lines':len(rows),'expanded_bytes':sum(len(x[0].encode())for x in rows),'origin_scope':'actual GCC line markers; not per-token macro call provenance','argv_profile':[{'value':('<pinned-cc1-dir>/'if x==str(cc1.parent)+'/'else '<exact-capsule>'if x==str(cap)else '<detached-project>'+x[len(str(src)):]if x==str(src)or x.startswith(str(src)+'/')else x)}for x in args]}
  need(sum(x['expanded_bytes']for x in state['units'].values())<=16*1024*1024,'E_RESOURCE','aggregate expanded project byte limit')
  return rows
def receipt(state):
 out={'profile':PROFILE,'pins':state['pins'],'declared_include_edges':state['declared_include_edges'],'project_angle_headers':state['project_angle_headers'],'project_angle_roots':state['project_angle_roots'],'macros':state['macros'],'actual_units':state['units'],'scope':SCOPE,'actual_cpp':True,'source_rule':'real expanded AST checked; expanded text is a derived view, never macro or C source authority'}
 if state['implementation_macro_owners']:out['implementation_macro_owners']=state['implementation_macro_owners'];out['actual_detached_predefines']=state['predefined']
 if state['implementation_symbol_owners']:out['implementation_symbol_owners']=state['implementation_symbol_owners'];out['actual_detached_predefines']=state['predefined']
 return out
if __name__=='__main__':
 import argparse
 a=argparse.ArgumentParser();a.add_argument('--identity',required=True,choices=['lp64-signed-char','lp64-unsigned-char'])
 x=a.parse_args();print(json.dumps(identity(x.identity)[0],sort_keys=True,indent=2))
