#!/usr/bin/env python3
"""Fresh C11 graph roundtrip on original V175 adapter + new narrow declaration.
Usage: python3 -I -S -B test-conditional-initializer.py PRIOR_SWITCH CLANG_META_DIR FRESH_INSTALL OUTPUT
OUTPUT must be a new directory outside installed/source roots.
Actual installed checker is read-only; edited graph is detached, not accepted.
"""
import copy, hashlib, importlib.util, json, os, pathlib, shutil, subprocess, sys
P=pathlib.Path
prior_file,clang_dir,root,out=map(lambda x:P(x).absolute(),sys.argv[1:])
source=P(__file__).resolve().parent; newfile=source/'structured_switch.py'
assert not out.exists() and out.parent.is_dir() and not any(out.is_relative_to(x)for x in [root,source,prior_file.parent,clang_dir])
C=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
H=lambda b:hashlib.sha256(b).hexdigest()
raw=lambda p:H(p.read_bytes())
R=lambda p:json.loads(p.read_bytes())
assert raw(prior_file)=='26021f00e5def805fce6bc4fbd5551ef72837d7121d711d5a68a6c49a60f2920'
assert raw(clang_dir/'clang_meta.py')=='48e73315a01c91d9784a01d1e4214d7207b354f3157f8e45c3052858d41a4697'
assert raw(newfile)=='b733bcc0d808d2d4d17c2bb623067e78753ea7a375d20d8624f5a8519f50833e'
auth=root/'bind-public-cli-release-v186-next'; bind=auth/'bind'; core=root/'bind-v37-flow-fix/bind-core-flow-fix'
assert raw(bind)=='8c11a275dcf11eaaeb93aabf6e61d23d53a8b77d8c2f37dc2ba6d1220d4ad01f'
assert raw(core)=='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
assert raw(root/'SCOPED-MANIFEST.json')=='42ecbffd765c363e43a8e04048f990e1cccbec1b7ea8fa61ca11a10aae12e11b'
assert raw(auth/'PACK-MANIFEST.json')=='4810bef537b48b03d94b8e1c2a89fd1392ea50f5f9c84c7afc3120a7ceee0ff6'
assert raw(root/'SCOPED-RECEIPT.json')=='d57b62bfc3913a04a4db814aef8f4de76362149ff8be3bcafd4dc3d304219e1c'
assert shutil.disk_usage('/tmp').free>=1568*1024**2
out.mkdir(); tmp=out/'tmp'; tmp.mkdir(); os.environ['TMPDIR']=str(tmp);os.environ['PYTHONDONTWRITEBYTECODE']='1';sys.dont_write_bytecode=True
ENV=dict(os.environ); E=out/'raw'; E.mkdir()
def save(p,x):
    with p.open('xb')as f:f.write(C(x))
sys.path.insert(0,str(clang_dir))
def load(name,p):
    spec=importlib.util.spec_from_file_location(name,p); m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m); return m
old=load('prior_structured_switch',prior_file);new=load('conditional_init_adapter',newfile)
n=0
def cmd(label,argv,code=None,data=None,as_json=True):
    global n
    n+=1; tag=E/f'{n:03d}-{label}'; argv=list(map(str,argv));save(tag.with_suffix('.argv.json'),argv)
    q=subprocess.run(argv,cwd=out,env=ENV,input=data,capture_output=True,timeout=120)
    tag.with_suffix('.stdout').write_bytes(q.stdout);tag.with_suffix('.stderr').write_bytes(q.stderr);tag.with_suffix('.rc').write_text(str(q.returncode))
    assert (q.returncode==0)==(code is None),(label,q.returncode,q.stdout[-400:],q.stderr[-400:])
    if not as_json:return q
    x=json.loads(q.stdout); assert x['ok']==(code is None),(label,x)
    if code:assert x['code']==code,(label,x)
    return x
def manifest(d,files):
    d.mkdir();
    for k,v in files.items():(d/k).write_bytes(v)
    p=d/'project.json'; save(p,{'schema':new.SCHEMA,'header':'billing.h','files':{k:H(v)for k,v in files.items()}})
    return p
def imp(m,p):return m.Import(p,'Billing.ConditionInit','Import.C.ConditionInit','1','settlement').run()
refusals={}
def refuse(label,fun,code,which=new):
    try:fun()
    except which.Refusal as ex:
        assert ex.code==code,(label,ex.code,str(ex))
        refusals[label]={'code':ex.code,'error':str(ex)}
    else:raise AssertionError((label,'unexpected acceptance'))
files={k:(source/'examples'/k).read_bytes()for k in ('billing.h','rate.c','settle.c')}
p=manifest(out/'original',files);assert R(p)==R(source/'examples/project.json')
cmd('gcc-syntax',['gcc','-std=c11','-pedantic-errors','-fsyntax-only',p.parent/'rate.c',p.parent/'settle.c'],as_json=False)
refuse('previous-adapter-valid-C',lambda:imp(old,p),'E_C_SCOPE',old)
wire,origin=imp(new,p);save(out/'wire.json',wire);save(out/'origin.json',origin)
f=next(x for x in origin['functions']if x['symbol']=='settlement')
assert [z['kind']for z in f['layout']]==['conditional-decl','compound-if','if-return','return']
assert f['locals']==[{'id':'l0','name':'rate','type':'i64','mutable':True}]
body=wire['packages'][0]['defs'][f['DefID']]['body']
assert body[0]=={'op':'bind','target':'l0','value':{'op':'const','value':0}} and body[1]['op']=='activate'
edited=copy.deepcopy(wire)
# Detached source graph edit, not an accepted ProgramPin: exact one leaf by its checked structural location.
b=edited['packages'][0]['defs'][f['DefID']]['body'][1]
leaf=b['else'][0]['body'][0]
assert leaf=={'op':'bind','target':'l0','value':{'op':'const','value':17}}
leaf['value']['value']=21
save(out/'edited-wire.json',edited)
for name,graph in [('reverse-original',wire),('reverse-edited',edited)]:
    output=new.emit(graph,origin); m=manifest(out/name,output)
    fresh,neworigin=imp(new,m)
    assert fresh==graph and new.identity(neworigin)==new.identity(origin)
    assert b'long rate = ' in output['settle.c'] and b' ? ' in output['settle.c']
# The unchanged original route still emits identical graph, origin and bytes.
normal=files['settle.c'].replace(b'long rate=mode==0L ?',b'long rate=7L;rate=mode==0L ?')
nm=manifest(out/'previous-accepted',{**files,'settle.c':normal})
ow,oo=imp(old,nm); nw,no=imp(new,nm)
assert ow==nw and oo==no and old.emit(ow,oo)==new.emit(nw,no)
# Exact safety boundaries: valid C statements outside our subset, and edited scaffold/target corruption.
for name,replacement,code in (
    ('const',b'const long rate=mode==0L ? 19L : (units==0L ? 17L : unit_rate(amount,units));return rate;', 'E_C_SCOPE'),
    ('self',b'long rate=mode==0L ? rate : 17L;return rate;', 'E_C_ID'),
    ('implicit-truth',b'long rate=mode ? 19L : 17L;return rate;', 'E_C_TYPE'),
    ('static',b'static long rate=1L;return rate;', 'E_C_SCOPE'),
    ('operand',b'long rate=(mode==0L ? 19L : 17L)+1L;return rate;', 'E_C_SCOPE'),
    ('multi',b'long rate=mode==0L ? 19L : 17L, result=1L;return rate+result;', 'E_C_SCOPE'),
):
    text=b'#include "billing.h"\nlong settlement(long amount,long units,long mode){'+replacement+b'}\n'
    mp=manifest(out/('negative-'+name),{**files,'settle.c':text})
    cmd('syntax-'+name,['gcc','-std=c11','-pedantic-errors','-fsyntax-only',mp.parent/'rate.c',mp.parent/'settle.c'],as_json=False)
    refuse(name,lambda:imp(new,mp),code)
for label,v,code in [('edited-scaffold',1,'E_C_SCOPE'),('edited-self',None,'E_C_ID'),('edited-target',None,'E_C_SCOPE')]:
    bad=copy.deepcopy(wire);z=bad['packages'][0]['defs'][f['DefID']]['body']
    if label=='edited-scaffold':z[0]['value']['value']=v
    elif label=='edited-self':z[1]['body'][0]['value']={'op':'ref','id':'l0'}
    else:z[1]['body'][0]['target']='l999'
    refuse(label,lambda:new.emit(bad,origin),code)
save(out/'refusals.json',refusals)
MIN=-(1<<63); MAX=(1<<63)-1
def domain(a,d,m):return m==0 or d==0 or not(a==MIN and d==-1)
def oracle(a,d,m,rev):
    assert domain(a,d,m)
    if m==0:r=19
    elif d==0:r=17 if rev==1 else 21
    else:r=(abs(a)//abs(d))*(-1 if (a<0)!=(d<0) else 1)
    return max(0,min(100,r))
cases=[(a,d,m)for a in (MIN,-101,-1,0,1,99,101,MAX)for d,m in ((0,0),(-1,0),(0,1),(-1,1),(1,1),(3,-1))if domain(a,d,m)]
assert len(cases)==47 and len(set(cases))==47
undefined=(MIN,-1,1)
args=lambda x:dict(zip(['p0','p1','p2'],x))
save(out/'independent-cases.json',{'cases':[{'args':args(x),'r1':oracle(*x,1),'r2':oracle(*x,2)}for x in cases],'undefined_C_never_executed':args(undefined)})
driver=out/'driver.c';driver.write_text('#include <stdio.h>\nextern long settlement(long,long,long);\nint main(void){long a,b,c;while(scanf("%ld %ld %ld",&a,&b,&c)==3)printf("%ld\\n",settlement(a,b,c));return 0;}\n')
data=''.join(f'{a} {d} {m}\n'for a,d,m in cases).encode()
for folder,rev in [('original',1),('reverse-original',1),('reverse-edited',2)]:
    for tag,options in [('gcc',[]),('ubsan',['-fsanitize=undefined','-fno-sanitize-recover=undefined'])]:
        exe=out/(folder+'-'+tag+'.elf'); src=out/folder
        cmd('build-'+exe.stem,['gcc','-std=c11','-pedantic-errors','-O1',*options,src/'rate.c',src/'settle.c',driver,'-o',exe],as_json=False)
        v=cmd('run-'+exe.stem,[exe],data=data,as_json=False);assert not v.stderr and list(map(int,v.stdout.splitlines()))==[oracle(*x,rev)for x in cases]
# Current genuine standard checker and independently checked transport/source/IR.
for path in (root/'bind-object-model-unify',root/'bind-object-model-v30-next',auth,root/'bind-flat-authority-next/src'):sys.path.insert(0,str(path))
import standard_direct_large as direct
assert P(direct.__file__).resolve()==auth/'standard_direct_large.py'
native={}
for rev,graph,wirefile in [(1,wire,out/'wire.json'),(2,edited,out/'edited-wire.json')]:
    check=cmd(f'check-real-r{rev}',[bind,'check','--standard','bind-0.1','--source',wirefile])
    assert not check['business_accepted'] and not check['workspace_created']
    rd=out/f'checked-r{rev}';rd.mkdir(); sp=rd/'transport.json'
    save(sp,direct.up.lower(graph)); sh=raw(sp);assert sh==check['transport_source_sha256']
    tr=cmd(f'translate-r{rev}',[core,'translate',sp,'--expect-source-sha',sh,'--revision',rev])
    ih=H(C(tr['ir']));assert tr['independent_transport_verified'] and ih==tr['checked_ir_sha256']==check['core']['checked_ir_sha256']
    ip=rd/'ir.json';save(ip,tr['ir'])
    cmd(f'check-ir-r{rev}',[core,'check-ir',ip,'--expect-ir-sha',ih,'--revision',rev])
    for i,x in enumerate(cases+[undefined]):
        ap=rd/f'args-{i}.json';save(ap,args(x)); want=not(x[2]==0 or x[1]==0)
        for tag,verb,path,key,sha in [('src','run',sp,'--expect-source-sha',sh),('ir','run-ir',ip,'--expect-ir-sha',ih)]:
            res=cmd(f'r{rev}-{tag}-{i}',[core,verb,path,key,sha,'--revision',rev,'--args-file',ap,'--budget','100000','--trace-limit','64'],code=None if domain(*x) else 'E_OVERFLOW')
            if not domain(*x):continue
            assert res['value']==oracle(*x,rev) and res['checked_ir_sha256']==ih and res['trace']['event_stream_complete']
            fn=next(z['DefID']for z in origin['functions']if z['symbol']=='unit_rate')
            calls=[j for j in res['trace']['events']if j['kind']=='activation' and j['definition']=='Import.C.ConditionInit@1::'+fn]
            assert len(calls)==int(want)
    native[str(rev)]={'defined_source_ir_pairs':len(cases),'undefined_checked_refusals':2,'checked_ir_sha256':ih}
assert shutil.disk_usage('/tmp').free>=1568*1024**2
save(out/'SUMMARY-GO.json',{'ok':True,'scope':'detached V175 AST adapter extension; genuine V186 read-only check, independent source/IR; no formal CLI integration or accepted graph Store; checked C11 LP64 top-level mutable long declaration only','defined_cases':len(cases),'gcc_ubsan_paths':6,'native':native,'reimport_both_exact':True,'older_accepted_fixture_byte_exact':True,'original_adapter_refusal':refusals['previous-adapter-valid-C'],'refusals':refusals,'commands':n,'source_sha256':raw(newfile),'no_production_approval':True})
print('GO',raw(out/'SUMMARY-GO.json'))
