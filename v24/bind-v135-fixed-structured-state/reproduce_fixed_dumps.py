"""Research-only packaging bootstrap for exact already-generated GCC dumps.

No C compiler invocation or arbitrary source import. Run only trusted
local reviewed project code. This packaging bootstrap is new and has not
yet had an end-to-end clean checkout replay.
"""
import argparse,hashlib,importlib.util,json,pathlib,runpy,sys
P=pathlib.Path
HERE=P(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(c,m):
 if not c:raise ValueError(m)
def exact(p,h):
 p=P(p).absolute();need(p.is_file()and p.resolve()==p and sha(p)==h,'exact regular dependency differs: '+str(p));return p
def module(p,name,h):
 p=exact(p,h);spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
PINS={
 'v24/bind-v95-http-sqlite-snapshot/src/sqlite_provider.c':'d833c521a403bc93f8c390f838d8fe97a704493c261e7b6dddcfe5685509cc64',
 'v24/bind-v95-http-sqlite-snapshot/include/sqlite3_opaque_api_cut.h':'9944ebb946df81b8f0aa59aa2839714cb9c315c1955b62df38715cd38f5f0853',
 'v24/core-source/include/bind_c_abi.h':'27166496c4e894fa9acd13a2fc02a0b45c3b3d324f48b082b6db2d5e73cb0704',
 'v24/bind-c-gcc14-byte-memory/memory_ssa.py':'cc5ad4ce3ef468c3ead8a9000068bbba691df224f3288f4abd954aa462afe0a6',
 'v24/bind-c-gcc14-byte-memory/scalar_base.py':'460d67a93376cbcfacd0dc98b4967c03f5516be67daa17c1ccc25ad044634200',
 'v24/bind-c-gcc14-byte-memory/scalar-dependency/ssa_bridge.py':'95a40d43e8f5c52e60b3ed1d807ebb28132ad43dc5744d5478da90057f3da053',
 'v24/bind-v123-readonly-span5/ssa/readonly_span_ssa.py':'ec8cdf1c3a2537f3d11bd254d8dd325cfce17d4d1a3618fa94a5909623371fb0',
 'v24/bind-v131-fixed-repo-readonly-codec/readonly_codec_lowerer.py':'2ba14743e91b99217a83472e561e6a60c38d0dd337df44697eb26de279fb9042',
 'v24/bind-v131-fixed-repo-readonly-codec/SYSTEM-HEADER-LOCK.json':'8e3576f6a6fd5d02d87818b6cbfca8250b5b58835d38549a2c1d137e7fc7e979'}
RAW='e49e8e6a9acafd48b252771dd25d793cc9f47334f1c3718d57d69fe0b2b9dd99'
SSA='0d200dcf06837b699aacb524b430d4d52fbe63ce92a26294250c645d059e8674'
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--public',type=P,required=True);p.add_argument('--raw',type=P,required=True);p.add_argument('--ssa',type=P,required=True);p.add_argument('--output',type=P,required=True);a=p.parse_args()
 public=a.public.resolve();out=a.output.absolute();need(out.parent.is_dir()and out.parent.resolve()==out.parent and not out.exists()and not out.is_relative_to(public),'fresh external local output')
 for n,h in PINS.items():exact(public/n,h)
 exact('/usr/bin/x86_64-linux-gnu-gcc-14','a23ecab8ff08f09ad8c80602c2c5df7f49e09c25905cb8975902e101bf72635f')
 exact('/usr/libexec/gcc/x86_64-linux-gnu/14/cc1','02675980109a4a5496cddf67d5286de57942759edc830deaa525e36f9a2a0291')
 raw=exact(a.raw,RAW);ssa=exact(a.ssa,SSA)
 # Explicitly bind public inner lowerer under the exact research module
 # name required by unchanged tested structured_ssa.py. Inner functions
 # are byte-identical to the tested private file; only its unrelated CLI
 # main was removed for public V131.
 L=module(HERE/'gcc_structured_layout.py','gcc_structured_layout','6a6316dfe6ea4c0e2b0d25414187881e2f5319d87432483009ad68973f6fd608')
 module(public/'v24/bind-v131-fixed-repo-readonly-codec/readonly_codec_lowerer.py','readonly_codec_calls_v2',PINS['v24/bind-v131-fixed-repo-readonly-codec/readonly_codec_lowerer.py'])
 S=module(HERE/'structured_ssa.py','structured_ssa','627b0a2e47b0ba4b03d7477b4d9d8b2d81347e4a5c94c6d0f56a5f2a28fb672a')
 layout=L.audit(L.sections(raw.read_text(),'params_decode',True),L.sections(ssa.read_text(),'params_decode',False));layout.update(raw_sha256=RAW,ssa_sha256=SSA)
 # The tests did not publish raw dumps/layout/graph, only their hashes.
 need(L.sha(L.can(layout))=='8aa30a8e6768e722dbdb9e892f8b25bf8b7c08199d5707f52584128456296913','exact prior layout rederive differs')
 out.mkdir(mode=0o700);lp=out/'layout.json';lp.open('xb').write(L.can(layout))
 sys.argv=[str(S.__file__),'--public',str(public),'--raw',str(raw),'--ssa',str(ssa),'--layout',str(lp),'--output',str(out/'graph')]
 S.main()
 need(sha(out/'graph/wire.json')=='80b9f1b2f3579ae4f8a429e631e1e933c538804651e9607f915662f60818b28c','exact tested wire hash differs')
 print(json.dumps({'ok':True,'detached_wire_only':True,'business_accepted':False,'checked_graph_created':False,'reproduction_scope':'fixed exact compiler dumps and original source only; no authority'}))
if __name__=='__main__':main()
