"""Portable deliberate repeat of ONLY the exact synthetic example, not arbitrary foreign effects."""
import argparse,hashlib,json,os,pathlib,resource,subprocess,sys
P=pathlib.Path;HERE=P(__file__).resolve().parent
def need(x,m):
    if not x:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def save(p,b):
    with p.open('xb')as f:f.write(b)
def bounded(p,cap):
    need(p.resolve()==p and p.is_file()and not p.is_symlink()and p.stat().st_size<=cap,'exact bounded local file')
    with p.open('rb')as f:raw=f.read(cap+1)
    need(len(raw)<=cap,'bounded input');return raw
def main():
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'trusted isolated Python')
    a=argparse.ArgumentParser(description=__doc__)
    for n in ('kit','build','expected','output'):a.add_argument('--'+n,type=P,required=True)
    for n in ('approved-review-sha256','approved-build-sha256'):a.add_argument('--'+n,required=True)
    a.add_argument('--grant',action='append',default=[]);a.add_argument('--accept-repeat-synthetic-only',action='store_true',required=True);x=a.parse_args()
    ops=['select_value','signed_lt'];need(x.accept_repeat_synthetic_only and sorted(x.grant)==ops,'explicit synthetic repeat plus exact grants')
    k=x.kit.absolute();b=x.build.absolute();o=x.output.absolute()
    need(k.resolve()==k and b.resolve()==b and o.parent.resolve()==o.parent and not o.exists()and not o.is_symlink()and not o.is_relative_to(k)and not o.is_relative_to(b),'new external output')
    expected=bounded(x.expected.absolute(),65536);need(sha(expected)=='d5d68adaf0e97cef6c128ebd7eee3632c7563b17733deb884d03273f1b0b5b2e','exact independent model')
    # Explicitly limit replay to the exact reviewed own C/Bind fixture, not any
    # user C library that happens to expose operations with these names.
    pins={'descriptor.json':'60ff7dc5b25457fc79745db963874c321782b27792e657ca7e25582e207aa029','scalars.c':'e5cd7594e787b05504601ed3e68ce5abe14189f8863dff80281729c621a01993','scalars.h':'72ad49a6a53d104b274d862ed79d1a1ad09eae552f7438c2e282c7d822eb03d8','adapter.c':'acbdbc5ba499817f48f7046a4f902f92400cf2e8938f3eba690599b46bc829ce','transport.json':'89115b733fd4000a3c89d407db9993ead8da98a18656703823b5a962e9f65cbe','checked-ir.json':'0702f093a55681c65bf96189d184a952eebaf79051262e847a6d017343bd283b'}
    need(all(sha(bounded(b/'input'/n,1024*1024))==h for n,h in pins.items()),'only this exact synthetic program may be repeated')
    need(sha(bounded(b/'input/review.json',1024*1024))==x.approved_review_sha256 and sha(bounded(b/'build.json',1024*1024))==x.approved_build_sha256,'exact explicit review/build')
    o.mkdir(mode=0o700);(o/'scratch').mkdir(mode=0o700)
    env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','HOME':str(o),'TMPDIR':str(o/'scratch'),'PYTHONDONTWRITEBYTECODE':'1'}
    def invoke(name,argv):
        def limit():resource.setrlimit(resource.RLIMIT_FSIZE,(65536,65536))
        save(o/(name+'.argv.json'),can(list(map(str,argv))))
        with (o/(name+'.stdout')).open('xb')as f,(o/(name+'.stderr')).open('xb')as e:
            rc=subprocess.run(argv,cwd=o,env=env,stdin=subprocess.DEVNULL,stdout=f,stderr=e,timeout=180,preexec_fn=limit).returncode
        save(o/(name+'.status.json'),can({'rc':rc}));return rc
    def run(name,route,g,args):
        ap=o/(name+'.args.json');save(ap,can(args))
        dest=o/(name+'-run');argv=['/usr/bin/python3','-I','-S','-B',HERE/'bindc_sdk.py','run','--kit',k,'--build',b,'--approved-review-sha256',x.approved_review_sha256,'--approved-build-sha256',x.approved_build_sha256,'--route',route,'--args',ap,'--output',dest]
        for gname in g:argv+=['--grant',gname]
        rc=invoke(name,argv);return rc,dest
    def receipt(name,dest):
        raw=(o/(name+'.stdout')).read_bytes();need(raw==(dest/'run.stdout').read_bytes(),'exact actual returned raw')
        need(not (o/(name+'.stderr')).stat().st_size and not (dest/'run.stderr').stat().st_size,'actual stderr')
        return json.loads(raw)
    rows=json.loads(expected);need(len(rows)==22,'exact model')
    observed=['Bind.Research.CScalar@1::native.select_value','Bind.Research.CScalar@1::native.signed_lt']
    try:
        for name,route,g in [('no-grant-source','source',[]),('no-grant-ir','ir',[]),('partial-grant','source',['select_value'])]:
            rc,dest=run(name,route,g,rows[0]['args']);r=receipt(name,dest);need(rc==1 and r['ok']is False and r['code']=='E_FFI_DENIED','original registry denied preflight')
        for name,g in [('unknown-grant',['wrong']),('duplicate-grant',['select_value','select_value'])]:
            rc,dest=run(name,'source',g,rows[0]['args']);need(rc!=0 and not dest.exists()and b'explicit reviewed operation names only' in (o/(name+'.stderr')).read_bytes(),'wrapper grant refusal before output')
        summaries=[]
        for j,row in enumerate(rows):
            pair={}
            for route in ('source','ir'):
                name=f'{j:02d}-{route}';rc,dest=run(name,route,ops,row['args']);need(rc==0,'actual run failed '+name)
                r=receipt(name,dest);need(r['ok']is True and r['route']==route and r['entry']=='Example.CQuote@1::quote'and r['effect_mask']==64 and r['operations_granted']==ops and r['observed_foreign_calls']==observed and can(r['value'])==can(row['expected']),'full actual independent expected/foreign identity '+name)
                need(type(r['steps'])is int and 0<r['steps']<=15000000 and type(r['peak_frames'])is int and 0<r['peak_frames']<=120,'actual resource receipt')
                pair[route]=r
            need(all(can(pair['source'][key])==can(pair['ir'][key])for key in pair['source']if key!='route'),'source/IR full parity')
            summaries.append({'index':j,'args':row['args'],'source':pair['source'],'ir':pair['ir']})
        save(o/'RESULT.json',can({'ok':True,'actual_pairs':22,'actual_executions':44,'registry_denied':3,'wrapper_denied':2,'cases':summaries,'synthetic_explicit_grant_only':True,'portable_full_physical_metadata_guard':False}))
    finally:
        files=sorted(p for p in o.rglob('*')if p.is_file()and p.name!='ACTUAL.sha256')
        save(o/'ACTUAL.sha256',''.join(sha(p.read_bytes())+'  '+p.relative_to(o).as_posix()+'\n'for p in files).encode())
if __name__=='__main__':main()
