# render_checked.py (public portable static generation wrapper; not the actual historical harness)
from pathlib import Path as P
import argparse,hashlib,json,os,re,resource,stat,subprocess,sys,types
H=P(__file__).resolve().parent
MODULE_PINS = {'bind_checked_width.h': '2fa94fa78cbd341fdffeb09f49e61e7499808a05023dea3ae7386b74c23d35fc', 'emit_c_value.py': 'e518b11e87388e673431c3eae5e4ad82ccd27ec2f2d856bb33fe420b025d5997', 'storage_proof.py': '618d06f1187de684b9254f82e503cf2a8057b69d2a985b3df891f122e6f9c4c2', 'typed_cfg.py': '8b8b9653263d4b160a2c84534e894fcebf8b756f2036090c8bc345f1a2b1de9d', 'value_protocol.py': '328d5543744cc7f4f363145ec6e48f3daf393d350ee4bc6ffaf8a550b37860ce'}
def need(x,m):
    if not x:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def info(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def capture(p,cap):
    p=p.absolute();s=p.lstat()
    need(p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_size<=cap,'bounded exact regular input')
    with p.open('rb')as f:
        need(info(os.fstat(f.fileno()))==info(s),'exact input fd')
        b=f.read(s.st_size+1)
        need(len(b)==s.st_size and info(os.fstat(f.fileno()))==info(s),'exact input read')
    need(info(p.lstat())==info(s),'unchanged input path')
    return b,info(s)
def write(p,b):
    with p.open('xb')as f:f.write(b)
def source_modules(mods):
    names=('typed_cfg','storage_proof','emit_c_value','value_protocol')
    need(all(n not in sys.modules for n in names),'no ambient helper aliases')
    need(set(mods)==set(MODULE_PINS) and all(sha(mods[n][0])==d for n,d in MODULE_PINS.items()),'exact held helper source')
    loaded={}
    try:
        for n in names:
            f=n+'.py';p=H/f;m=types.ModuleType(n);m.__file__=str(p);m.__package__=''
            loaded[n]=m;sys.modules[n]=m
            exec(compile(mods[f][0],str(p),'exec',dont_inherit=True,optimize=0),m.__dict__)
            need(sys.modules.get(n)is m and P(m.__file__)==p,'exact loaded helper identity')
        need(all(sys.modules.get(n)is m for n,m in loaded.items()),'exact loaded dependency identities')
    except BaseException:
        for n,m in loaded.items():
            if sys.modules.get(n)is m:del sys.modules[n]
        raise
    return tuple(loaded[n]for n in names)
def cap_receipts():resource.setrlimit(resource.RLIMIT_FSIZE,(16<<20,16<<20))
def main():
    need(sys.flags.isolated and not sys.flags.optimize and sys.dont_write_bytecode,'use python3 -I -S -B')
    a=argparse.ArgumentParser(description='Detached research C export from independently checked pure schema5 IR; no C execution.')
    a.add_argument('--core',type=P,required=True);a.add_argument('--expect-core-sha256',required=True)
    a.add_argument('--ir',type=P,required=True);a.add_argument('--expect-ir-sha256',required=True);a.add_argument('--output',type=P,required=True)
    x=a.parse_args();core=x.core.absolute();ip=x.ir.absolute();out=x.output.absolute()
    need(type(MODULE_PINS)is dict and len(MODULE_PINS)==5,'materialized own source pins required')
    for d in (x.expect_core_sha256,x.expect_ir_sha256):need(re.fullmatch('[0-9a-f]{64}',d) is not None,'exact SHA256 required')
    mods={n:capture(H/n,1<<20)for n in MODULE_PINS}
    need(all(sha(mods[n][0])==d for n,d in MODULE_PINS.items()),'exact own renderer helpers')
    cb,cs=capture(core,256<<20);raw,si=capture(ip,16<<20)
    need(sha(cb)==x.expect_core_sha256 and sha(raw)==x.expect_ir_sha256 and cs[2]&0o111,'exact local core and IR identity')
    # The caller must independently verify its actual core/toolkit origin.
    # A user supplied hash is a local pin, not a signature/authority.
    need(out.parent.resolve()==out.parent and not os.path.lexists(out),'new exact output path')
    Q,SP,E,V=source_modules(mods)
    ir=Q.strict(raw);need(Q.can(ir)==raw,'canonical checked IR bytes')
    sigs,pfs,edges=Q.inspect_ir(ir)
    out.mkdir(mode=0o700);anchor=info(out.lstat())[:3]
    def guard():need(out.resolve()==out and info(out.lstat())[:3]==anchor,'owned output anchor')
    scratch=out/'scratch';scratch.mkdir(mode=0o700)
    env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','HOME':str(out),'TMPDIR':str(scratch),'PYTHONDONTWRITEBYTECODE':'1'}
    argv=[str(core),'check-ir',str(ip),'--expect-ir-sha',x.expect_ir_sha256,'--revision','1']
    guard();write(out/'check-ir.argv.json',Q.can(argv))
    with (out/'check-ir.stdout').open('xb')as so,(out/'check-ir.stderr').open('xb')as se:
        p=subprocess.run(argv,cwd=out,env=env,stdin=subprocess.DEVNULL,stdout=so,stderr=se,timeout=120,check=False,preexec_fn=cap_receipts)
    guard();write(out/'check-ir.rc',str(p.returncode).encode()+b'\n')
    check_stdout,_=capture(out/'check-ir.stdout',16<<20);check_stderr,_=capture(out/'check-ir.stderr',16<<20)
    need(p.returncode==0 and check_stderr==b'','actual local original check-ir refused')
    rec=Q.strict(check_stdout)
    need(rec['ok']is True and rec['status']=='checked'and rec['steps']==0 and rec['checked_ir_sha256']==x.expect_ir_sha256 and rec['checked_ir_raw_sha256']==x.expect_ir_sha256 and rec['input_raw_sha256']==x.expect_ir_sha256 and type(rec['input_schema'])is int and rec['input_schema']==5 and rec['source_kind']=='checked_ir_only'and rec['source_sha256']is None and rec['source_schema']is None and rec['independent_transport_verified']is True and rec['checked_ir_serializable']is True and type(rec['effect_mask'])is int and rec['effect_mask']==0 and rec['may_pause']is False and rec['requires_atomic']is False and rec['entry']==ir['functions'][ir['entry']]['id']and rec['functions']==len(ir['functions']),'exact independently checked pure IR receipt')
    caps=E.prepare_private_scalar_lists(ir,sigs,pfs)
    proofs=[SP.analyze(Q,E,f,p,s)for f,p,s in zip(ir['functions'],pfs,sigs,strict=True)]
    frames=[p['new_model_frame_bytes']for p in proofs]
    def depth(i):return frames[i]+max([depth(j)for j in edges[i]]or[0])
    chain=max(map(depth,range(len(frames))))
    need(max(frames)<=1<<20 and chain<=2<<20,'unchanged modeled frame and chain caps')
    c,m=E.render(ir);need(m['conservative_local_value_bytes']==frames and m['conservative_call_chain_value_bytes']==chain and Q.can(m['private_scalar_list_capacity_proof'])==Q.can(caps),'exact renderer/capacity/allocation proof')
    code=(c+V.emit(ir)).encode();need(Q.can(E.prepare_private_scalar_lists(ir,sigs,pfs))==Q.can(caps)and len(code)<=16<<20,'exact protocol caps')
    need(capture(core,256<<20)==(cb,cs)and capture(ip,16<<20)==(raw,si)and all(capture(H/n,1<<20)==z for n,z in mods.items()),'local exact source and helper identities unchanged')
    guard();write(out/'program.c',code);write(out/'bind_checked_width.h',mods['bind_checked_width.h'][0])
    write(out/'target-metrics.json',Q.can({'generated_only':True,'compiled':False,'runtime':False,'frame_model_bytes':frames,'call_chain_model_bytes':chain,'capacity_proof':caps,'input_ir_sha256':x.expect_ir_sha256,'program_sha256':sha(code),'native_Bind':False,'source_authority_verified_here':False}))
    print('Generated local C source only. Independent compiler stack/ABI and behavior review still required.')
if __name__=='__main__':main()