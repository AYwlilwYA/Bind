"""Safe peripheral route selection for inbound C, not a language profile."""
from __future__ import annotations
import copy,hashlib,json,os,re,stat,subprocess,sys,types
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
C=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
SCALAR='c-i64';STRUCTURED='c-lp64-structured-switch-project-v1';ARRAY='c-lp64-embedded-array-project'
MANIFESTS={'bind-c-structured-switch-project-v1':STRUCTURED,'bind-c-embedded-array-project-v1':ARRAY}
OTHER={'bind-c-closed-callback-project-v1':'c-lp64-closed-callback-project-v1'}
BRIDGE='9e95d8192e807fac3a721426c2249bdc735a06b1fb1073e3c6ac690ca12d19bd'
VENDOR='25feda4260eddaf4c3010a8fd5893637fb8203479a869522497e3dc54a9f85d4'
MAX_INPUT=4*1024*1024
class Refusal(ValueError):
 def __init__(self,code,error):super().__init__(error);self.code=code
def need(ok,code,error):
 if not ok:raise Refusal(code,error)
def decode(raw):
 def pairs(xs):
  d={}
  for k,v in xs:
   need(k not in d,'E_INPUT','duplicate JSON member: '+k);d[k]=v
  return d
 def bad(x):raise Refusal('E_INPUT','nonfinite JSON not allowed')
 try:return json.loads(raw,object_pairs_hook=pairs,parse_constant=bad)
 except Refusal:raise
 except (ValueError,UnicodeError)as e:raise Refusal('E_INPUT','invalid JSON source manifest')from e
def stamp(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink)
def anchors(p):
 rows=[]
 for d in reversed(p.parents):
  s=d.lstat();need(stat.S_ISDIR(s.st_mode),'E_PIN','no symlink C input parent')
  rows.append((str(d),s.st_dev,s.st_ino,s.st_mode))
 return rows
def capture(p,cap):
 try:return _capture(p,cap)
 except OSError as e:raise Refusal('E_PIN','C source capture failed: '+str(e))from e
def _capture(p,cap):
 p=Path(p).absolute()
 need(p.resolve()==p,'E_PIN','exact regular C source path, no symlink or ambiguous parent')
 before=anchors(p);fd=os.open(p,os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC|os.O_NOFOLLOW)
 try:
  s=os.fstat(fd);need(stat.S_ISREG(s.st_mode)and s.st_nlink==1 and s.st_size<=cap,'E_RESOURCE','bounded single-link regular C source input')
  with os.fdopen(fd,'rb',closefd=False)as f:raw=f.read(cap+1)
  need(len(raw)<=cap and stamp(os.fstat(fd))==stamp(s)and stamp(p.lstat())==stamp(s)and anchors(p)==before,'E_STALE','C input changed during capture')
 finally:os.close(fd)
 return p,cap,raw,stamp(s),before
def validate_manifest(doc,path,profile,rows):
 if profile==STRUCTURED:
  need(set(doc)=={'schema','header','files'}and isinstance(doc['header'],str)and isinstance(doc['files'],dict)and 2<=len(doc['files'])<=12 and doc['header']in doc['files'],'E_INPUT','exact structured C header/files manifest required')
  fs=doc['files'];hd=doc['header'];limit=524288
 elif profile==ARRAY:
  need(set(doc)=={'schema','project','header','units','entry'}and isinstance(doc['header'],dict)and set(doc['header'])=={'path','sha256'}and isinstance(doc['units'],list)and 2<=len(doc['units'])<=8,'E_INPUT','exact embedded C header/units/entry manifest required')
  hd=doc['header']['path'];need(isinstance(hd,str),'E_INPUT','header filename')
  fs={hd:doc['header']['sha256']}
  for q in doc['units']:
   need(isinstance(q,dict)and set(q)=={'path','sha256'}and isinstance(q['path'],str)and q['path']not in fs,'E_INPUT','exact unique adjacent C unit')
   fs[q['path']]=q['sha256']
  limit=256*1024
 else:raise Refusal('E_C_AUTO','unreviewed manifest route')
 need(re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*\.h',hd) is not None,'E_INPUT','simple adjacent header')
 total=0
 for n,digest in sorted(fs.items()):
  need((n==hd or re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*\.c',n))and isinstance(digest,str)and re.fullmatch('[0-9a-f]{64}',digest),'E_INPUT','simple locked adjacent source member')
  q=capture(path.parent/n,128*1024);need(H(q[2])==digest,'E_PIN','C source member hash differs: '+n);rows.append(q);total+=len(q[2])
 need(total<=limit,'E_RESOURCE','bounded C source closure')
 return {'source_format':doc['schema'],'member_count':len(fs),'member_sha256':fs}
def scalar_shape(root,raw):
 # Run exact original bridge AST shape in isolated interpreter; no C execution
 # and no import of vendor into the process that will run original adapter.
 need(isinstance(globals().get('_SELF_BYTES'),bytes),'E_ENGINE','exact verified selector code unavailable')
 cmd=[sys.executable,'-I','-S','-B','-c',_SELF_BYTES.decode('utf-8'),'--scalar-shape',str(root)]
 try:r=subprocess.run(cmd,input=raw,capture_output=True,timeout=30,env={'PATH':'/usr/bin:/bin','LC_ALL':'C','LANG':'C','TZ':'UTC','PYTHONDONTWRITEBYTECODE':'1'})
 except subprocess.TimeoutExpired:raise Refusal('E_TIMEOUT','actual pinned C AST shape inspection timed out')
 need(not r.stderr and len(r.stdout)<=65536,'E_ENGINE','actual isolated C AST shape diagnostic differs')
 try:x=decode(r.stdout)
 except Refusal:raise Refusal('E_ENGINE','actual pinned C AST shape returned invalid receipt')
 need(isinstance(x,dict)and type(x.get('ok'))is bool and (r.returncode==0)==x['ok'],'E_ENGINE','actual AST shape exit/receipt differ')
 return x
def scalar_child(root):
 root=Path(root).resolve();v=root/'bind-public-cli-release-v169-next/vendor';m=v/'PYCPARSER-MANIFEST.json';b=root/'bind-selfhost-v2/experiments/c-bidir/bridge.py'
 need(m.is_file()and H(m.read_bytes())==VENDOR and b.is_file()and H(b.read_bytes())==BRIDGE,'E_ENGINE','exact original C AST dependencies differ')
 for n,h in decode(m.read_bytes())['files'].items():
  p=v/n;need(p.is_file()and p.resolve().is_relative_to(v.resolve())and H(p.read_bytes())==h,'E_ENGINE','exact original C AST vendor file differs')
 bb=b.read_bytes();need(H(bb)==BRIDGE,'E_ENGINE','exact C bridge bytes changed')
 sys.path.insert(0,str(v));mod=types.ModuleType('_bind_c_auto_scalar');mod.__file__=str(b);exec(compile(bb,str(b),'exec'),mod.__dict__)
 raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT,'E_RESOURCE','bounded C shape source')
 try:
  text=raw.decode('utf-8');code,_=mod.preprocess(text);tree=mod.c_parser.CParser().parse(code);defs={};protos={}
  for item in tree.ext[2:]:
   mod.req(isinstance(item,(mod.c_ast.FuncDef,mod.c_ast.Decl)),'E_UNSUPPORTED','only closed scalar C functions')
   d=item.decl if isinstance(item,mod.c_ast.FuncDef)else item
   sig=mod.fn_signature(d);name=d.name
   mod.req(name not in mod.HELPERS and name not in ('bind_trap','main'),'E_REF','not an ordinary scalar entry')
   mod.req(name not in protos or protos[name]==sig,'E_TYPE','conflicting declarations')
   protos[name]=sig
   if isinstance(item,mod.c_ast.FuncDef):
    mod.req(name not in defs,'E_REF','duplicate definition')
    defs[name]=sig
  mod.req(defs and set(defs)==set(protos),'E_REF','closed scalar function set required')
  need(len(defs)<=128,'E_RESOURCE','bounded automatic scalar shape')
  return {'ok':True,'ast':'original pinned c-i64 bridge preprocess + pycparser function signature AST','functions':sorted(defs),'declared_scalar_types':['int64_t','bool','_Bool']}
 except mod.BridgeError as e:return {'ok':False,'code':e.code,'error':str(e)}
 except (ValueError,mod.c_parser.ParseError)as e:return {'ok':False,'code':'E_C_SHAPE','error':str(e)[:2000]}
def candidate_list():
 return [{'profile':SCALAR,'shape':'single closed int64_t/bool C source'},
         {'profile':STRUCTURED,'shape':'explicit locked structured scalar C source-set manifest'},
         {'profile':ARRAY,'shape':'explicit locked initialized embedded-array C manifest'},
         {'profile':'c-fixed32','shape':'explicit fixed32 scalar adapter, not selected automatically'},
         {'profile':'c-lp64-local-struct','shape':'explicit closed struct adapter, not selected automatically'},
         {'profile':'c-lp64-closed-callback-project-v1','shape':'explicit known callback source-set, not selected automatically'}]
def fail(code,error,info):
 return {'ok':False,'code':code,'error':error,'published':False,'business_accepted':False,'workspace_created':False,'auto_selection':info},1
def invoke(a,root,original,publish):
 info={'status':'refused','candidate_profiles':candidate_list(),'no_fallback':True,'abi_inferred':False}
 try:
  need(a.from_language=='c' and a.to_language=='bind' and a.standard=='bind-0.1' and a.profile is None,'E_C_AUTO','automatic route applies only to C → Bind 0.1')
  need(a.source_dialect=='c11'and a.source_abi=='lp64-signed-char','E_FOREIGN_DIALECT','automatic C selection requires explicit c11 and lp64-signed-char; ABI/dialect never inferred')
  need(a.output is not None and not any((a.apply_to,a.standard_base_source,a.identity_map,a.map,a.expect_map_sha256,a.pin,a.editable_projection)),'E_INPUT','automatic selection creates only a new source candidate; explicit maps/reverse/edit require original profile')
  src=capture(a.source,MAX_INPUT);rows=[src];p,_,raw,*_=src
  need(a.expect_input_sha256 is None or a.expect_input_sha256==H(raw),'E_PIN','C selection input hash differs')
  if p.suffix=='.json':
   doc=decode(raw);need(isinstance(doc,dict)and isinstance(doc.get('schema'),str),'E_C_AUTO','no exact C project manifest schema; choose existing explicit input route')
   schema=doc['schema'];profile=MANIFESTS.get(schema)
   if profile is None:
    info['declared_schema']=schema
    if schema in OTHER:info['declared_candidate']=OTHER[schema]
    raise Refusal('E_C_AUTO','source manifest has no independently reviewed automatic route; use appropriate explicit profile')
   info.update({'basis':'explicit exact C manifest schema; original chosen AST adapter retains full admission',**validate_manifest(doc,p,profile,rows)})
   if profile==STRUCTURED:need(a.c_struct_namespace and a.entry and a.target_package and a.target_version,'E_INPUT','structured project requires explicit namespace, entry, target package and version')
   else:need(a.target_package and a.target_version and a.entry is None and a.c_struct_namespace is None,'E_INPUT','embedded array manifest contains entry; specify target package/version only')
  elif p.suffix=='.c':
   ast=scalar_shape(root,raw);info['basis']='actual original scalar pycparser AST shape; selected adapter retains full admission';info['actual_ast']=ast
   if not ast['ok'] and ast.get('code')in ('E_ENGINE','E_RESOURCE','E_TIMEOUT','E_PIN'):raise Refusal(ast['code'],ast.get('error','actual AST infrastructure refusal'))
   need(ast['ok'],'E_C_AUTO','raw C source does not fit the unique automatic int64_t/bool scalar shape; choose an explicit compatible adapter')
   need(a.target_package and a.target_version,'E_INPUT','explicit target package/version required')
   need((a.entry in ast['functions'])if a.entry is not None else len(ast['functions'])==1,'E_C_AUTO','multiple scalar entry candidates; specify --entry exactly')
   profile=SCALAR
  else:raise Refusal('E_C_AUTO','provide one .c file or known explicit .json C project manifest; no directory guessing')
  def verify():
   for q in rows:
    need(capture(q[0],q[1])==q,'E_STALE','C source identity/bytes changed after automatic selection: '+q[0].name)
  verify();b=copy.copy(a);b.profile=profile;b.expect_input_sha256=H(raw)
  info.update({'status':'selected','selected_profile':profile,'input_sha256':H(raw),'candidate_profiles':[x for x in candidate_list()if x['profile']==profile]})
  def guarded_publish(files):verify();return publish(files)
  result,rc=original(b,guarded_publish)
  info['status']='selected_checked'if rc==0 and result.get('ok')else 'selected_adapter_refused'
  return {**result,'auto_selection':info},rc
 except Refusal as e:return fail(e.code,str(e),info)
if __name__=='__main__':
 try:
  need(len(sys.argv)==3 and sys.argv[1]=='--scalar-shape','E_INPUT','exact scalar AST helper invocation')
  o=scalar_child(sys.argv[2])
 except Refusal as e:o={'ok':False,'code':e.code,'error':str(e)}
 except Exception as e:o={'ok':False,'code':'E_ENGINE','error':'actual scalar AST inspection failed: '+str(e)[:1000]}
 print(C(o).decode());sys.exit(0 if o['ok']else 1)

