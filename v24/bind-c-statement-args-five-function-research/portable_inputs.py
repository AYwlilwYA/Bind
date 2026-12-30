"""Source-only portable exact local dependency verifier and fresh compiler metadata wrapper.
Not runtime-tested after parameterization. Trusted local tools/repository only; no general untrusted compiler input admission or authority."""
import pathlib as P,hashlib,json,sys,os,subprocess,shlex,re,stat
Path=P.Path;HERE=Path(__file__).absolute().parent
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
can=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
PINS={
'v24/bind-v95-http-sqlite-snapshot/src/sqlite_provider.c':'d833c521a403bc93f8c390f838d8fe97a704493c261e7b6dddcfe5685509cc64',
'v24/bind-v95-http-sqlite-snapshot/include/sqlite3_opaque_api_cut.h':'9944ebb946df81b8f0aa59aa2839714cb9c315c1955b62df38715cd38f5f0853',
'v24/core-source/include/bind_c_abi.h':'27166496c4e894fa9acd13a2fc02a0b45c3b3d324f48b082b6db2d5e73cb0704',
'v24/bind-c-structured-control-project-v136/clang_meta.py':'48e73315a01c91d9784a01d1e4214d7207b354f3157f8e45c3052858d41a4697',
'v24/bind-v135-fixed-structured-state/gcc_structured_layout.py':'6a6316dfe6ea4c0e2b0d25414187881e2f5319d87432483009ad68973f6fd608',
'v24/bind-v135-fixed-structured-state/structured_ssa.py':'627b0a2e47b0ba4b03d7477b4d9d8b2d81347e4a5c94c6d0f56a5f2a28fb672a',
'v24/bind-v131-fixed-repo-readonly-codec/readonly_codec_lowerer.py':'2ba14743e91b99217a83472e561e6a60c38d0dd337df44697eb26de279fb9042',
'v24/bind-c-gcc14-byte-memory/memory_ssa.py':'cc5ad4ce3ef468c3ead8a9000068bbba691df224f3288f4abd954aa462afe0a6',
'v24/bind-c-gcc14-byte-memory/scalar_base.py':'460d67a93376cbcfacd0dc98b4967c03f5516be67daa17c1ccc25ad044634200',
'v24/bind-c-gcc14-byte-memory/scalar-dependency/ssa_bridge.py':'95a40d43e8f5c52e60b3ed1d807ebb28132ad43dc5744d5478da90057f3da053',
'v24/bind-v123-readonly-span5/ssa/readonly_span_ssa.py':'ec8cdf1c3a2537f3d11bd254d8dd325cfce17d4d1a3618fa94a5909623371fb0'}
RAW='e49e8e6a9acafd48b252771dd25d793cc9f47334f1c3718d57d69fe0b2b9dd99'
SSA='0d200dcf06837b699aacb524b430d4d52fbe63ce92a26294250c645d059e8674'
GCC=Path('/usr/bin/x86_64-linux-gnu-gcc-14');CC1=Path('/usr/libexec/gcc/x86_64-linux-gnu/14/cc1');CLANG=Path('/usr/lib/x86_64-linux-gnu/libclang-19.so.19')
def need(v,m):
 if not v:raise ValueError(m)
def file(p,h):
 p=p.absolute();need(p.is_file()and p.resolve()==p and H(p)==h,'exact regular source/tool dependency '+str(p));return p
def deps(public,addon):
 public=public.absolute();need(public.resolve()==public and addon.absolute()==public/'v24/bind-v135-fixed-structured-state','explicit exact prior public source directory')
 paths={n:file(public/n,h)for n,h in PINS.items()}
 lock=json.loads(file(HERE/'SYSTEM-DEPENDENCIES.json','6f3136afd1a57fad9ce1446737009ff189801a2327f17b849a015ae80e56fc67').read_bytes());need(len(lock['headers'])==133,'fixed local system include count')
 for p,x in lock['headers'].items():
  q=file(Path(p),x['sha256']);need(q.stat().st_size==x['bytes'],'system include extent')
 for p,k in [(GCC,'gcc'),(CC1,'cc1'),(CLANG,'libclang')]:file(p,lock[k])
 return paths,lock
def actual_paths(paths):
 p=list(paths.values());return p[0],p[1],p[2],p[3]
def actual_identity(p):return {'sha256':H(p),'bytes':p.stat().st_size}
def dep_rows(phase):
 txt=(phase/'compile/source.d').read_text().replace('\\\n',' ');return {str(Path(v).resolve()):actual_identity(Path(v).resolve())for v in shlex.split(txt.split(':',1)[1])}
def shape(meta):
 e={'statement_args':(14,['valid_sql','params_decode']),'valid_sql':(10,['memchr','utf8']),'params_decode':(30,['memcmp','le','le','le','utf8']),'utf8':(31,[]),'le':(5,[])}
 need(set(meta['functions'])==set(e),'exact actual selected compiler defs')
 need(all([x['callee']for x in meta['functions'][n]['calls']]==v[1]and meta['functions'][n]['signature']['defined'] and meta['functions'][n]['signature']['linkage']==2 for n,v in e.items()),'actual static call graph')
 need({n:(v['size'],v['alignment'])for n,v in meta['records'].items()}=={'BindCArg':(40,8),'BindCResult':(48,8),'Cell':(32,8),'Params':(1032,8)},'actual LP64 layouts')
 return {'functions':{n:{'gcc_ssa_blocks':v[0],'gcc_and_clang_call_sequence':v[1]}for n,v in e.items()}}
def verify(phase,public,addon):
 paths,lock=deps(public,addon);src,h1,h2,mod=actual_paths(paths)
 man=phase/'COMPILER-MANIFEST.json';doc=json.loads(man.read_bytes())
 expect={'compile/provider.c.005t.original','compile/provider.c.022t.ssa','compile/source.d','clang-metadata.json','GCC-DEPS.json'}
 need(set(doc)==expect and all(H(phase/n)==h for n,h in doc.items()),'exact fresh local compiler manifest')
 file(phase/'compile/provider.c.005t.original',RAW);file(phase/'compile/provider.c.022t.ssa',SSA)
 gcc=dep_rows(phase);want={**lock['headers'],**{str(p):actual_identity(p)for p in (src,h1,h2)}}
 need(gcc==want==json.loads((phase/'GCC-DEPS.json').read_bytes()),'actual GCC dependency closure')
 meta=json.loads((phase/'clang-metadata.json').read_bytes())
 need(meta['input_sha']=={str(p):H(p)for p in (src,h1,h2,mod,CLANG)},'actual Clang input tool and source identity')
 need(meta['actual_headers']=={**lock['headers'],**{str(p):actual_identity(p)for p in (h1,h2)}},'actual Clang include closure')
 need(meta['libclang_sha']==lock['libclang'],'actual libclang identity')
 return meta,shape(meta),H(man)
def main():
 need(len(sys.argv)==3 and not sys.flags.optimize,'usage: portable_inputs.py PUBLIC NEW_LOCAL_PHASE')
 public,phase=map(lambda s:Path(s).absolute(),sys.argv[1:]);addon=public/'v24/bind-v135-fixed-structured-state'
 need(not phase.exists()and phase.parent.resolve()==phase.parent and not phase.is_relative_to(public),'fresh own output outside public source tree')
 paths,lock=deps(public,addon);src,h1,h2,mod=actual_paths(paths)
 phase.mkdir();compile=phase/'compile';compile.mkdir();env={'PATH':'/usr/bin:/bin','LC_ALL':'C','TMPDIR':str(phase),'PYTHONDONTWRITEBYTECODE':'1'}
 file(HERE/'clang_probe.py','c6014e6b0f5f2a0aa9833772d0d559caf5c4f3fda02557b27afea9e1c9230fcc')
 cmds=[('gcc',[str(GCC),'-std=gnu11','-O0','-fno-builtin','-ffreestanding','-I'+str(h1.parent),'-I'+str(h2.parent),'-S','-fdump-tree-original-raw','-fdump-tree-ssa-raw','-MD','-MF','source.d',str(src),'-o','provider.s'],compile),('clang',[sys.executable,'-I','-B',str(HERE/'clang_probe.py'),str(phase),str(src),str(h1),str(h2),str(mod)],phase)]
 for name,cmd,cwd in cmds:
  p=subprocess.run(cmd,cwd=cwd,env=env,capture_output=True,timeout=120);(phase/(name+'.stdout')).write_bytes(p.stdout);(phase/(name+'.stderr')).write_bytes(p.stderr);need(p.returncode==0,'actual compiler metadata failed; retain draft')
 file(compile/'provider.c.005t.original',RAW);file(compile/'provider.c.022t.ssa',SSA)
 (phase/'GCC-DEPS.json').write_bytes(can(dep_rows(phase)))
 (phase/'COMPILER-MANIFEST.json').write_bytes(can({n:H(phase/n)for n in ('compile/provider.c.005t.original','compile/provider.c.022t.ssa','compile/source.d','clang-metadata.json','GCC-DEPS.json')}))
 verify(phase,public,addon);print('Fresh local compiler metadata only; no checked graph or execution.')
if __name__=='__main__':main()
