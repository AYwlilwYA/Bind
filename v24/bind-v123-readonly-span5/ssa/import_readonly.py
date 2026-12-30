"""Fresh pinned official GCC14 single readonly span root.
Source + explicit extent contract -> ordinary canonical graph, no source execution.
No generic raw compiler dumps from caller. No compiling a final C executable.
"""
import argparse,hashlib,json,os,pathlib,re,stat,subprocess,sys,tempfile
P=pathlib.Path
GCC=P('/usr/bin/x86_64-linux-gnu-gcc-14');CC1=P('/usr/libexec/gcc/x86_64-linux-gnu/14/cc1')
GP='a23ecab8ff08f09ad8c80602c2c5df7f49e09c25905cb8975902e101bf72635f';CP='02675980109a4a5496cddf67d5286de57942759edc830deaa525e36f9a2a0291'
DP='1378c7c0149a4f1781533c9b468ab185611653cff2f4728b3a9b7745dd8dc769'
MEM={'memory_ssa.py':'cc5ad4ce3ef468c3ead8a9000068bbba691df224f3288f4abd954aa462afe0a6','memory_ingest.py':'4e93f3245bb86d38ed473da01af1f2ec56379f9dcba525ea38a9d85dd2716a0e','scalar_base.py':'460d67a93376cbcfacd0dc98b4967c03f5516be67daa17c1ccc25ad044634200','scalar-dependency/ssa_bridge.py':'95a40d43e8f5c52e60b3ed1d807ebb28132ad43dc5744d5478da90057f3da053'}
SC='bind-c-gcc14-readonly-span-candidate-v1'
def need(x,m):
 if not x:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d,'duplicate manifest key');d[k]=v
 return d
def capture(p,maxn):
 need(p.is_absolute()and p.resolve()==p,'exact non-symlink local path')
 fd=os.open(p,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode)and a.st_size<=maxn,'bounded regular file')
  with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(maxn+1)
  ident=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
  need(len(b)==a.st_size and len(b)<=maxn and ident(a)==ident(os.fstat(fd))==ident(p.lstat())and p.resolve()==p,'source identity changed')
  return b,ident(a)
 finally:os.close(fd)
def import_source(root,cli,manifest,output):
 root=root.absolute();cli=cli.absolute();manifest=manifest.absolute();output=output.absolute()
 need(root.resolve()==root and cli.resolve()==cli and cli.parent.parent==root and cli.name=='bind' and not os.path.lexists(output)and output.parent.resolve()==output.parent and output.parent.is_dir()and not output.is_relative_to(root),'exact installed current CLI and new independent output')
 watch={}
 def lock(p,maxn,h=None):
  p=P(p);r=capture(p,maxn);need(h is None or sha(r[0])==h,'exact pinned component differs: '+p.name)
  if p in watch:need(watch[p]==r,'component identity changed')
  watch[p]=r;return r[0]
 def unchanged():
  need(all(capture(p,len(r[0]))==r for p,r in watch.items()),'source/compiler/component changed')
 # Existing inspected original semantic compiler frontend and its closure.
 mem=root/'bind-c-gcc14-byte-memory'
 for n,h in MEM.items():lock(mem/n,1024*1024,h)
 lock(GCC,16*1024*1024,GP);lock(CC1,64*1024*1024,CP);lock(cli,8*1024*1024)
 sys.path[:0]=[str(mem),str(P(__file__).resolve().parent)]
 import memory_ingest as old,memory_ssa,scalar_base,readonly_span_ssa as mapper
 for m,n in ((old,'memory_ingest.py'),(memory_ssa,'memory_ssa.py'),(scalar_base,'scalar_base.py')):need(P(m.__file__).absolute()==mem/n,'actual imported official SSA component path')
 need(P(mapper.__file__).resolve()==P(__file__).resolve().with_name('readonly_span_ssa.py'),'exact own mapper path')
 lock(P(mapper.__file__).absolute(),1024*1024)
 raw=lock(manifest,256*1024);m=json.loads(raw,object_pairs_hook=unique)
 need(type(m)is dict and set(m)=={'schema','project_id','unit_id','source','entry','contract'} and m['schema']==SC and old.ID.fullmatch(m['project_id'])and old.ID.fullmatch(m['unit_id'])and re.fullmatch(old.NAME,m['entry']),'explicit bounded single readonly source manifest')
 name=m['source'];need(type(name)is str and re.fullmatch(r'[A-Za-z0-9_-]+\.c',name),'single ordinary local C source')
 p=manifest.parent/name;data=lock(p,128*1024);old.source_gate(data,name)
 # Deliberate initial no preprocessor/header/typedef aliases (no hidden
 # qualifier/attribute/macro transformations). Mature GCC is sole syntax/type
 # parser. This is just an unsupported lexical boundary, not grammar parsing.
 clean=old.lex_directives(data.decode('utf8'))
 need(not re.search(r'(?m)^\s*#',clean) and not re.search(r'\b(?:volatile|__volatile|__volatile__|restrict|__restrict|__restrict__|_Atomic|__attribute__|__attribute|__extension__|typedef)\b',clean),'preprocessor, qualifiers beyond const, attributes and aliases outside this initial explicit source scope')
 # Reject escaped alternate lexical spellings of qualifiers before actual GCC.
 need('\\'not in clean and '??'not in clean and '%:'not in clean,'unsupported alternate lexical spelling')
 dpath=cli.parent/'direct_translation_candidate.py';lock(dpath,1024*1024,DP)
 lock(cli.parent/'normalize_translation_candidate.py',1024*1024,'b3f3f75e4a2f5e8dbadacc9f0335735098c647c2abf20fc6efaa1ed014c28dd9')
 sys.path[:0]=[str(cli.parent),str(root/'bind-object-model-v30-next'),str(root/'bind-object-model-unify')]
 import direct_translation_candidate as direct
 need(P(direct.__file__).resolve()==dpath,'actual exact standard constructor path')
 for n,h in direct.PINS.items():lock(cli.parent/n,1024*1024,h)
 env0={'PATH':'/usr/bin:/bin','LC_ALL':'C','LANG':'C'}
 with tempfile.TemporaryDirectory(prefix='bind-gcc-readonly-span5-')as td:
  t=P(td);src=t/name;src.write_bytes(data);asm=t/'unit.s';dep=t/'unit.d'
  env={**env0,'HOME':str(t),'TMPDIR':str(t)}
  opts=['-std=gnu11','-O0','-ffreestanding','-fno-builtin','-nostdinc','-fno-ident','-fno-record-gcc-switches','-S','-fdump-tree-original-raw','-fdump-tree-ssa-raw','-MMD','-MF',str(dep),str(src),'-o',str(asm)]
  res=subprocess.run([str(GCC),*opts],cwd=t,env=env,capture_output=True,timeout=30);need(res.returncode==0,'actual official GCC refusal: '+res.stderr.decode('utf8','replace')[:1200])
  rr=list(t.glob('*.original'));ss=list(t.glob('*.ssa'));need(len(rr)==len(ss)==1,'exact original AST/SSA compiler outputs')
  r=rr[0].read_bytes();s=ss[0].read_bytes();need(len(r)+len(s)<=2*1024*1024,'bounded actual compiler raw evidence')
  assembly=asm.read_text();need(not re.search(r'(?m)^\s*(?:\.type\s+[^,]+,\s*@object|\.(?:comm|lcomm|set|equ|weak|symver|data|bss)\b|\.section\s+(?!\.note\.GNU-stack\b|\.text\b))',assembly),'compiler emitted global/object/alias or foreign section')
  deps=dep.read_text().replace('\\\n',' ').split(':',1);need(len(deps)==2 and len(deps[1].split())==1 and P(deps[1].strip()).resolve()==src,'exact single local compiler source dependency')
  need(src.read_bytes()==data,'actual staged source bytes differ')
  bundle,proof=mapper.build(m['project_id'],[(m['unit_id'],r.decode(),s.decode())],m['entry'],m['contract'])
  wire={**bundle,'schema':'bind-standard-bundle-v0.1','types':{},'role_scope':[]}
  g,registry,inverse,aliases=direct.initial(wire);need(can(inverse)==can(wire) and not aliases,'exact fresh canonical graph/PortID inverse')
  rawg=can(g);q=t/'candidate.json';q.write_bytes(rawg);digest=sha(rawg)
  check=subprocess.run([str(cli),'check','--standard','bind-0.1','--source',str(q)],capture_output=True,timeout=60);z=json.loads(check.stdout)
  need(check.returncode==0 and z.get('ok') is True and z.get('status')=='standard_source_checked_not_business_accepted' and z.get('program',{}).get('source_sha256')==digest and z.get('core',{}).get('independent_transport_verified')is True and z.get('business_accepted')is False and z.get('workspace_created')is False,'actual ordinary standard independent checker rejected')
  fn=g['packages'][0]['defs'][g['entry']['def']];byname={v['abi_name']:k for k,v in fn['ports'].items()}
  need(set(byname)==set(proof['port_names'].values())and len(byname)==3,'exact original C to graph stable PortID identities')
  proof['canonical_port_ids']={n:byname[a]for n,a in proof['port_names'].items()}
  proof.update(schema=SC,source_raw_sha256=sha(data),manifest_raw_sha256=sha(raw),original_raw_ast_sha256=sha(r),original_ssa_sha256=sha(s),source_candidate_sha256=digest,registry_sha256=sha(can(registry)),gcc_sha256=GP,cc1_sha256=CP,original_closure_member_sha256=MEM,actual_standard_preflight=z,authority_created=False,native_compiled=False)
  unchanged()
  # New standalone candidate only. No existing authority or source edits.
  output.mkdir(mode=0o700,exist_ok=False)
  for n,b in [('source.json',rawg),('origin.json',can(proof)),('original.raw',r),('ssa.raw',s)]:
   with (output/n).open('xb')as o:o.write(b);o.flush();os.fsync(o.fileno())
  return proof
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('kit','cli','manifest','output'):p.add_argument('--'+n,required=True,type=P)
 a=p.parse_args()
 try:print(can(import_source(a.kit,a.cli,a.manifest,a.output)).decode())
 except Exception as e:print(can({'ok':False,'error':str(e),'authority_created':False,'native_compiled':False}).decode());raise SystemExit(1)
if __name__=='__main__':main()
