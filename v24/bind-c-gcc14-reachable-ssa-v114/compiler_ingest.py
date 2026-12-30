"""Explicit GCC14 LP64 closed scalar compiler-SSA source profile.
Compiles only an enumerated local source/header closure in private staging.
No user-supplied compiler IR, compiler flags, plugins, executable, linker or host authority.
"""
import pathlib,os,re,sys,shutil,subprocess,tempfile,hashlib,json,time
from ssa_bridge import *
GCC=pathlib.Path('/usr/bin/x86_64-linux-gnu-gcc-14');CC1=pathlib.Path('/usr/libexec/gcc/x86_64-linux-gnu/14/cc1');GCC_SHA='a23ecab8ff08f09ad8c80602c2c5df7f49e09c25905cb8975902e101bf72635f';CC1_SHA='02675980109a4a5496cddf67d5286de57942759edc830deaa525e36f9a2a0291';SC='bind-c-gcc14-reachable-ssa-project-v1';H=lambda p:sha(p.read_bytes());SAFE=re.compile(r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*\Z');ID=re.compile(r'[A-Za-z][A-Za-z0-9_]{0,63}\Z')
def rel(x):
 need(isinstance(x,str)and SAFE.fullmatch(x)and not any(k in ('.','..')for k in x.split('/')),'unsafe relative source path '+str(x));return pathlib.PurePosixPath(x)
def local(root,x):
 q=root
 for i in rel(x).parts:
  q=q/i;need(not q.is_symlink(),'symlink source path '+x)
 need(q.is_file(),'ordinary local source/header required '+x);return q
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d,'duplicate manifest key '+k);d[k]=v
 return d
def lex_directives(s):
 # C translation phase line splicing followed by comments-as-whitespace.
 s=s.replace('\\\r\n','').replace('\\\n','');out=[];i=0;quote=None
 while i<len(s):
  c=s[i]
  if quote:
   out.append(c);i+=1
   if c=='\\' and i<len(s):out.append(s[i]);i+=1
   elif c==quote:quote=None
  elif c in ('"',"'"):quote=c;out.append(c);i+=1
  elif s.startswith('//',i):
   j=s.find('\n',i);i=len(s)if j<0 else j;out.append(' ')
  elif s.startswith('/*',i):
   j=s.find('*/',i+2);need(j>=0,'unterminated source comment');out.append(' '+('\n'*s[i:j+2].count('\n')));i=j+2
  else:out.append(c);i+=1
 return ''.join(out)
def source_gate(data,name):
 need(len(data)<=2*1024*1024,'source unit too large '+name)
 try:s=data.decode('utf-8')
 except UnicodeDecodeError:raise Refuse('UTF8 source required '+name)
 need('\0'not in s,'NUL source');need('%:'not in s and '??='not in s,'alternate preprocessing directive token outside profile')
 clean=lex_directives(s);need('##'not in clean,'token-pasting macro outside explicit closed source profile')
 diagnosis=0
 for line in clean.splitlines():
  if not line.lstrip().startswith('#'):continue
  m=re.match(r'^\s*#\s*([A-Za-z_][A-Za-z0-9_]*)\b(.*)$',line);need(m,'unrecognized preprocessing directive')
  k,a=m.groups()
  if k=='pragma':
   a=a.strip(); permitted={0:'GCC diagnostic push',1:'GCC diagnostic ignored "-Wdiv-by-zero"',2:'GCC diagnostic pop'}
   need(a==permitted[diagnosis],'only exact balanced GCC division diagnostic pragmas allowed')
   diagnosis=(diagnosis+1)%3;continue
  need(diagnosis==0,'conditional preprocessing inside GCC diagnostic group outside profile')
  need(k in ('include','define','undef','if','ifdef','ifndef','elif','else','endif','error'),'unsupported source directive '+k)
  if k=='include':
   q=re.fullmatch(r'\s*(?:<([^>]+)>|"([^"]+)")\s*',a);need(q,'literal closed include required');rel(q.group(1)or q.group(2))
 need(diagnosis==0,'unbalanced GCC diagnostic pragmas')
 need(not re.search(r'\b(?:__has_include(?:_next)?|__has_embed|_Pragma|__pragma)\b',clean),'unsupported source probe/pragma')
 need(not re.search(r'\b(?:asm|__asm|__asm__)\s*\(',clean),'inline assembly outside scalar source profile')
 return data
def ingest(manifest,out,core):
 need(GCC.is_file()and CC1.is_file()and H(GCC)==GCC_SHA and H(CC1)==CC1_SHA,'exact official GCC14 installation required')
 manifest=pathlib.Path(manifest);need(manifest.is_file()and not manifest.is_symlink(),'regular manifest required');manifest=manifest.resolve();root=manifest.parent;raw=manifest.read_bytes();need(len(raw)<=256*1024,'bounded manifest');m=json.loads(raw,object_pairs_hook=unique);need(set(m)=={'schema','project_id','units','files','include_dirs','defines','entry'},'exact explicit manifest fields');need(m['schema']==SC and ID.fullmatch(m['project_id']),'explicit closed SSA profile and project namespace');need(isinstance(m['files'],list)and 1<=len(m['files'])<=256 and len(set(m['files']))==len(m['files']),'enumerated unique source/header closure');need(isinstance(m['units'],list)and 1<=len(m['units'])<=64,'bounded scalar translation units');need(isinstance(m['entry'],str)and re.fullmatch(NAME,m['entry']),'fixed external entry symbol')
 files={n:source_gate(local(root,n).read_bytes(),n)for n in m['files']};need(sum(map(len,files.values()))<=8*1024*1024,'bounded source closure bytes');units=[];seen=set()
 for u in m['units']:
  need(set(u)=={'id','path'}and ID.fullmatch(u['id'])and u['id']not in seen and u['path']in files and u['path'].endswith('.c'),'unique actual C translation unit');seen.add(u['id']);units.append((u['id'],u['path']))
 inc=m['include_dirs'];need(isinstance(inc,list)and len(inc)<=16 and len(set(inc))==len(inc),'bounded include roots');[rel(x)for x in inc]
 defs=m['defines'];need(isinstance(defs,dict)and len(defs)<=32,'bounded fixed macro definitions');need(all(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*',k)and type(v)is int and -2**31<=v<2**31 for k,v in defs.items()),'only explicit integer macro definitions')
 out=pathlib.Path(out);need(not out.exists()and out.parent.is_dir(),'new output directory required');proof={};unitdata=[]
 with tempfile.TemporaryDirectory(prefix='bind-gcc14-ssa-',dir='/tmp')as td:
  t=pathlib.Path(td);src=t/'src';src.mkdir();builddir=t/'build';builddir.mkdir()
  for n,b in files.items():p=src/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  env={'PATH':'/usr/bin:/bin','LC_ALL':'C','LANG':'C','HOME':str(t),'TMPDIR':str(t)};opts=['-std=gnu11','-O0','-ffreestanding','-fno-builtin','-nostdinc','-fno-ident','-fno-record-gcc-switches']+['-D'+n+'='+str(v)for n,v in sorted(defs.items())]+['-I'+str(src/k)for k in inc]
  for uid,name in units:
   d=builddir/uid;d.mkdir();asm=d/'unit.s';dep=d/'unit.d';cmd=[str(GCC),*opts,'-S','-fdump-tree-original-raw','-fdump-tree-ssa-raw','-MMD','-MF',str(dep),str(src/name),'-o',str(asm)];p=subprocess.run(cmd,cwd=src,env=env,capture_output=True,timeout=30);need(p.returncode==0,'actual official GCC compiler refused '+name+': '+p.stderr.decode('utf-8','replace')[:1600]);rr=list(d.glob('*.original'));ss=list(d.glob('*.ssa'));need(len(rr)==len(ss)==1,'actual official GCC emitted exact tree/SSA dumps');rd=rr[0].read_bytes();sd=ss[0].read_bytes();need(len(rd)+len(sd)<=16*1024*1024,'bounded compiler dump');assembly=asm.read_text();need(not re.search(r'(?m)^\s*(?:\.type\s+[^,]+,\s*@object|\.(?:comm|lcomm|set|equ|weak|symver|data|bss)\b|\.section\s+(?!\.note\.GNU-stack\b|\.text\b))',assembly),'compiler emitted non-function object/alias outside closed scalar authority');dp=dep.read_text().replace('\\\n',' ');need(':'in dp,'actual GCC dependency output');used=[]
   for s in dp.split(':',1)[1].split():
    q=pathlib.Path(s);q=q if q.is_absolute()else src/q
    try:r=q.resolve().relative_to(src).as_posix()
    except ValueError:raise Refuse('compiler dependency outside exact source closure')
    need(r in files and q.read_bytes()==files[r],'actual compiler dependency mismatch '+r);used.append(r)
   need(name in used,'actual source dependency required');unitdata.append((uid,rd.decode(),sd.decode()));proof[uid]={'source':name,'actual_dependencies':sorted(used),'official_raw_ast_sha256':sha(rd),'official_ssa_sha256':sha(sd),'official_assembly_sha256':sha(asm.read_bytes()),'compiler_nonfunction_objects_refused':True,'compiler_stderr':p.stderr.decode('utf-8','replace'),'original_raw':rd,'ssa_raw':sd}
  g,map_=build_reachable(m['project_id'],unitdata,m['entry']);b=can(g);candidate=t/'candidate.json';candidate.write_bytes(b)
  co=pathlib.Path(core);need(co.is_file()and H(co)=='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8','exact trusted core profile required');r=subprocess.run([str(co),'check',str(candidate),'--expect-source-sha',sha(b)],capture_output=True,timeout=30);j=json.loads(r.stdout);need(r.returncode==0 and j['ok'],'actual complete ordinary checker rejected: '+str(j.get('message')))
  need(manifest.read_bytes()==raw and all(local(root,n).read_bytes()==v for n,v in files.items())and H(GCC)==GCC_SHA and H(CC1)==CC1_SHA and H(co)=='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8','actual source/compiler/core changed before publication');out.mkdir(mode=0o700);(out/'source.json').write_bytes(b);(out/'map.json').write_bytes(can(map_));(out/'checked-source.json').write_bytes(can(j));docs=out/'compiler-evidence';docs.mkdir()
  for uid,p in proof.items():(docs/(uid+'.original.raw')).write_bytes(p.pop('original_raw'));(docs/(uid+'.ssa.raw')).write_bytes(p.pop('ssa_raw'))
  receipt={'ok':True,'profile':SC,'compiler':'GCC 14.2.0 LP64 pinned official tree/SSA dump','gcc_sha256':GCC_SHA,'cc1_sha256':CC1_SHA,'core_sha256':H(co),'manifest_sha256':sha(raw),'source_inputs':{k:sha(v)for k,v in files.items()},'actual_compiler_units':proof,'actual_source_sha256':sha(b),'actual_functions':len(map_['actual_functions']),'ordinary_source_only':True,'authority':'new candidate, no existing source or Project changed','arbitrary_c_supported':False};(out/'receipt.json').write_bytes(can(receipt));return receipt
if __name__=='__main__':
 try:print(json.dumps(ingest(*sys.argv[1:]),sort_keys=True))
 except(Refuse,OSError,ValueError,KeyError,TypeError,subprocess.TimeoutExpired)as e:print(json.dumps({'ok':False,'code':'E_C_GCC_SSA_PROFILE','error':str(e)},sort_keys=True));sys.exit(1)
