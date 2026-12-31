"""Trusted local static provider build/run. Explicit approved review and operation grant; no project authority."""
import argparse,hashlib,json,os,pathlib,re,resource,stat,subprocess,sys
P=pathlib.Path;HERE=P(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import bindc as B
need=B.need;sha=B.sha;can=B.can;capture=B.capture;save=B.save
SDK_REL='bind-v130-source-build-inputs/core-source'
SDK_LEDGER='2a60fa46d8fd48503fd263295d4f32152651f253dbf66efd577886e266ac7de8'
CPPS=('frontend','selfhost_ir','load_v5','emit_v5','vm','ffi','heap','value_ops','json','digest','linker')
TOOLS={P('/usr/bin/x86_64-linux-gnu-gcc-14'):'a23ecab8ff08f09ad8c80602c2c5df7f49e09c25905cb8975902e101bf72635f',P('/usr/bin/x86_64-linux-gnu-g++-14'):'6b3696e4dcb85e1c949c732a02befa50e3983ecf94ce7e8e58d9d503b954b79d',P('/usr/libexec/gcc/x86_64-linux-gnu/14/cc1'):'02675980109a4a5496cddf67d5286de57942759edc830deaa525e36f9a2a0291',P('/usr/libexec/gcc/x86_64-linux-gnu/14/cc1plus'):'3064a74d411cc6a72fa3d8d2ce47d72925a42807d89d60618d8467b0eb10c948',P('/usr/libexec/gcc/x86_64-linux-gnu/14/collect2'):'ea31a4cebd9df1b6428c463428d461ccecfe66c897936409d5b2cde0b3af9e27',P('/usr/bin/x86_64-linux-gnu-as'):'07dd8551ea0aa065975e4dddb8e1bb7dc308d12d54eca22c3858db79467c7cb9',P('/usr/bin/x86_64-linux-gnu-ld'):'d2766988b6a1b1d1518cdc09242e726d1f24e151e16410ada3092b11ffd9081b',P('/usr/bin/x86_64-linux-gnu-nm'):'ddb55c0685721bf494aa2d090056b8b32a40614ad4464b305896f527d882c3c1',P('/usr/bin/x86_64-linux-gnu-objdump'):'96afb8521834982d0e711b5d6e9785252bf82129fb0106b93a6bd54d83fae11f'}
def jsonraw(b):
    def unique(rows):
        out={}
        for k,v in rows:need(k not in out,'duplicate JSON key');out[k]=v
        return out
    return json.loads(b,object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
def rel(n):
    need(type(n)is str and n and n.isascii() and not P(n).is_absolute()and P(n).as_posix()==n and all(x not in ('.','..')for x in P(n).parts),'exact relative path');return n
def sdkpins(k):
    B.kitpins(k)
    sdk=k/SDK_REL;raw=capture(HERE/'ORIGINAL-SDK.sha256');need(sha(raw)==SDK_LEDGER,'exact original SDK ledger')
    lines=raw.decode().splitlines();need(len(lines)==72,'SDK ledger rows')
    for line in lines:
        h,n=line.split('  ',1);need(sha(capture(sdk/rel(n)))==h,'original SDK member changed '+n)
    return sdk
def verify_review(path,expected,k):
    raw=capture(path/'review.json');need(sha(raw)==expected,'explicit exact reviewed digest')
    r=jsonraw(raw);need(can(r)==raw and r['schema']=='bindc-static-provider-review-v1' and r['current_approval']is r['provider_execution']is r['provider_compiler_signature_checked']is False,'original review-only scope')
    need(r['kit_component_pins']==B.PINS and r['sdk_source_ledger_sha256']==SDK_LEDGER and r['original_effect_mask']==64,'review base')
    fs=r['selected_files'];need(type(fs)is dict and len(fs)==15 and all(re.fullmatch('[0-9a-f]{64}',v)for v in fs.values()),'review file scope')
    # Only exact known review files, including one explicit provider package coordinate.
    coord=r['provider'];need(type(coord)is str and re.fullmatch('[A-Za-z][A-Za-z0-9_.]{0,63}@[1-9][0-9]{0,8}',coord),'provider coordinate')
    names={'provider.bindc','scalars.h','scalars.c','app.bind','descriptor.json','adapter.c','library/'+coord+'.json','app.package.json','library.lock.json','transport.json','checked-ir.json','lock-evidence.json','check.stdout','translate.stdout','check-ir.stdout'}
    need(set(fs)==names,'exact review files')
    blobs={n:capture(path/rel(n))for n in fs};need(all(sha(b)==fs[n]for n,b in blobs.items()),'review snapshot changed')
    ops=r['operations'];need(type(ops)is list and 1<=len(ops)<=4 and ops==sorted(set(ops))and all(re.fullmatch('[A-Za-z_][A-Za-z0-9_]{0,63}',v)for v in ops),'review operations')
    need(sha(blobs['checked-ir.json'])==r['original_checked_ir_sha256'] and sha(blobs['library.lock.json'])==r['original_library_lock_sha256'],'authority hashes')
    return raw,r,blobs
def outdir(p,k):
    p=p.absolute();need(p.parent.resolve()==p.parent and not p.exists()and not p.is_symlink()and not p.is_relative_to(k),'new real output outside kit');p.mkdir(mode=0o700);(p/'scratch').mkdir(mode=0o700);return p
def invoke(o,n,argv,cap=4*1024*1024,timeout=180,allow_failure=False):
    def limit():resource.setrlimit(resource.RLIMIT_FSIZE,(cap,cap))
    env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','HOME':str(o),'TMPDIR':str(o/'scratch'),'PYTHONDONTWRITEBYTECODE':'1'}
    save(o/(n+'.argv.json'),can(list(map(str,argv))))
    with (o/(n+'.stdout')).open('xb')as f,(o/(n+'.stderr')).open('xb')as e:
        rc=subprocess.run(argv,cwd=o,env=env,stdin=subprocess.DEVNULL,stdout=f,stderr=e,timeout=timeout,preexec_fn=limit).returncode
    save(o/(n+'.status.json'),can({'rc':rc}))
    need(allow_failure or (rc==0 and (o/(n+'.stderr')).stat().st_size==0),'actual failure '+n)
    return rc
def tools():
    need(all(v and sha(p.read_bytes())==v for p,v in TOOLS.items()),'exact reviewed compiler and binutils')
def build(a):
    k=a.kit.absolute();sdk=sdkpins(k);tools()
    raw,r,blobs=verify_review(a.review.absolute(),a.approved_review_sha256,k)
    need(not a.output.absolute().is_relative_to(a.review.absolute()),'output must not be inside reviewed snapshot')
    o=outdir(a.output,k);(o/'input').mkdir(mode=0o700);(o/'obj').mkdir(mode=0o700)
    save(o/'input/review.json',raw)
    for n,b in blobs.items():
        p=o/'input'/n;p.parent.mkdir(parents=True,exist_ok=True);save(p,b)
    source=capture(HERE/'trusted_embed.cpp');save(o/'trusted_embed.cpp',source)
    cc='/usr/bin/x86_64-linux-gnu-gcc-14';cxx='/usr/bin/x86_64-linux-gnu-g++-14'
    for n in CPPS:
        invoke(o,'sdk-'+n,[cxx,'-std=c++20','-O1','-g0','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),'-I'+str(sdk/'src'),'-c',sdk/'src'/(n+'.cpp'),'-o','obj/'+n+'.o'],32*1024*1024)
    for n,src in [('c_provider',sdk/'src/c_provider.c'),('scalars',o/'input/scalars.c'),('adapter',o/'input/adapter.c')]:
        invoke(o,'c-'+n,[cc,'-std=c11','-O2','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),'-I'+str(o/'input'),'-c',src,'-o','obj/'+n+'.o'])
    invoke(o,'embedding',[cxx,'-std=c++20','-O1','-g0','-Wall','-Wextra','-Werror','-I'+str(sdk/'include'),'-I'+str(sdk/'src'),'-c','trusted_embed.cpp','-o','obj/embed.o'])
    objects=sorted((o/'obj').glob('*.o'));need(len(objects)==15,'exact compiled closure')
    invoke(o,'link',[cxx,'-pthread','-Wl,-z,noexecstack','-Wl,--no-undefined','-o','runner',*objects],32*1024*1024)
    invoke(o,'provider-nm',['/usr/bin/x86_64-linux-gnu-nm','-P','obj/scalars.o']);invoke(o,'adapter-nm',['/usr/bin/x86_64-linux-gnu-nm','-P','obj/adapter.o'])
    invoke(o,'adapter-disasm',['/usr/bin/x86_64-linux-gnu-objdump','-dr','obj/adapter.o'])
    # Provider static closure: ordinary exported function symbols exact, no undefined.
    descriptor=jsonraw(blobs['descriptor.json']);syms={v['symbol']for v in descriptor['operations']}
    nm=[line.split()for line in (o/'provider-nm.stdout').read_text().splitlines()]
    need({x[0]for x in nm if x[1]=='T'}==syms and not any(x[1]=='U'for x in nm),'provider ordinary symbol closure')
    anm=[line.split()for line in (o/'adapter-nm.stdout').read_text().splitlines()]
    need({x[0]for x in anm if x[1]=='U'}==syms,'adapter exact ordinary external symbols')
    sdkpins(k);tools();verify_review(a.review.absolute(),a.approved_review_sha256,k)
    files={'runner':sha(capture(o/'runner',32*1024*1024)),'trusted_embed.cpp':sha(source),**{'obj/'+p.name:sha(capture(p,32*1024*1024))for p in objects}}
    m={'schema':'bindc-static-sdk-build-v1','review_sha256':a.approved_review_sha256,'operations':r['operations'],'provider':r['provider'],'sdk_ledger_sha256':SDK_LEDGER,'compiler_signature_checked':True,'provider_execution':False,'grant':[],'files':files}
    save(o/'build.json',can(m));print(can({'ok':True,'status':'built_no_grant','build_sha256':sha(can(m)),**m}).decode())
def run(a):
    k=a.kit.absolute();B.kitpins(k);b=a.build.absolute()
    raw,m,blobs=verify_review(b/'input',a.approved_review_sha256,k)
    buildraw=capture(b/'build.json');need(sha(buildraw)==a.approved_build_sha256,'explicit exact build digest')
    z=jsonraw(buildraw);need(can(z)==buildraw and z['schema']=='bindc-static-sdk-build-v1' and z['review_sha256']==a.approved_review_sha256 and z['provider']==m['provider'] and z['operations']==m['operations'] and z['compiler_signature_checked']is True and z['provider_execution']is False and z['grant']==[],'exact compiled snapshot')
    names={'runner','trusted_embed.cpp',*('obj/'+n+'.o'for n in (*CPPS,'c_provider','scalars','adapter','embed'))}
    need(set(z['files'])==names and all(sha(capture(b/rel(n),32*1024*1024))==h for n,h in z['files'].items()),'exact unchanged compiled build')
    need(len(a.grant)==len(set(a.grant))and set(a.grant)<=set(m['operations']),'explicit reviewed operation names only')
    args=capture(a.args,65536);need(type(jsonraw(args))is dict,'typed argument object')
    need(not a.output.absolute().is_relative_to(b),'output must not be inside build snapshot')
    o=outdir(a.output,k);save(o/'args.json',args)
    # Execute exactly one chosen route. No automatic source/IR replay or retry.
    rc=invoke(o,'run',[b/'runner',b/'input/transport.json',sha(blobs['transport.json']),b/'input/checked-ir.json',sha(blobs['checked-ir.json']),a.route,o/'args.json',sha(args),*a.grant],65536,120,True)
    out=(o/'run.stdout').read_bytes();need(len(out)<=65536,'bounded actual receipt');print(out.decode(),end='')
    # Any post-execution drift is a failure, never an automatic retry/rollback.
    B.kitpins(k);verify_review(b/'input',a.approved_review_sha256,k)
    need(capture(b/'build.json')==buildraw and all(sha(capture(b/rel(n),32*1024*1024))==h for n,h in z['files'].items()),'post-execution build drift; inspect actual receipt, no retry')
    return rc
if __name__=='__main__':
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'trusted isolated Python')
    p=argparse.ArgumentParser(description=__doc__);subs=p.add_subparsers(dest='cmd',required=True)
    q=subs.add_parser('build');q.add_argument('--kit',type=P,required=True);q.add_argument('--review',type=P,required=True);q.add_argument('--approved-review-sha256',required=True);q.add_argument('--output',type=P,required=True);B.add_local_pin_flags(q)
    q=subs.add_parser('run')
    for n in ('kit','build','args','output'):q.add_argument('--'+n,type=P,required=True)
    for n in ('approved-review-sha256','approved-build-sha256'):q.add_argument('--'+n,required=True)
    q.add_argument('--route',choices=('source','ir'),required=True);q.add_argument('--grant',action='append',default=[])
    B.add_local_pin_flags(q);a=p.parse_args();B.configure_local_pins(a)
    if a.cmd=='build':build(a)
    else:raise SystemExit(run(a))
