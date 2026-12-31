"""Trusted local scalar compatibility review helper; no execution/authority in prepare."""
import argparse,ast,hashlib,json,os,pathlib,re,resource,stat,subprocess,sys
P=pathlib.Path
HERE=P(__file__).resolve().parent
PINS={'bind-public-cli-release-v147-next/bind':'2c6b8176214efcbbcb1540fb59c8003f107fcc2e223254b4eb511bb103b744c6','bind-v37-flow-fix/bind-core-flow-fix':'72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8','bind-public-cli-release-v147-next/project_text_bootstrap.py':'eeda9e0509ceab829cd7b588d999e9721d98b856f7a376bdb6608e7214c61765','bind-public-cli-release-v147-next/text_projection.py':'56715ea957217f40624fdba927c42cdca2b9e19fad4e0e6a2fe97a699cc84bd7','bind-public-cli-release-v147-next/library_lock.py':'79dcd6a149814b855eb46c9e5e814bd1f61d165296469449f70014a28274459b','bind-public-cli-release-v147-next/package_resolution.py':'38781a7ec112a9452c6c0af4eea642f323f4765f9c9a474f776efb865be62b4c','bind-object-model-unify/experiments/object_view.py':'9f1cbc7d029493edec53f93208052bc21d947b7399b9a1d794f3eea8f8881b4c'}
def need(x,m):
    if not x:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def capture(path,limit=1024*1024):
    p=P(path).absolute();need(p.resolve()==p,'exact regular path, no symlinks')
    fd=os.open(p,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,'rb')as f:
        a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and 0<a.st_size<=limit,'bounded regular input')
        b=f.read(a.st_size+1);z=os.fstat(f.fileno())
    ident=lambda x:(x.st_dev,x.st_ino,x.st_mode,x.st_nlink,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
    need(len(b)==a.st_size and ident(a)==ident(z)==ident(p.lstat()),'input changed during capture')
    return b
def add_local_pin_flags(parser):
    parser.add_argument('--local-scope-sha256',required=True)
    parser.add_argument('--local-receipt-sha256',required=True)
def configure_local_pins(a):
    for name,value in [('SCOPED-MANIFEST.json',a.local_scope_sha256),('SCOPED-RECEIPT.json',a.local_receipt_sha256)]:
        need(re.fullmatch('[0-9a-f]{64}',value) is not None,'explicit independently verified local digest')
        PINS[name]=value
def kitpins(k):
    scope_name='SCOPED-MANIFEST.json';receipt_name='SCOPED-RECEIPT.json'
    need(scope_name in PINS and receipt_name in PINS,'explicit local scope and receipt required')
    raw={n:capture(k/n,32*1024*1024) for n in PINS}
    need(all(sha(b)==PINS[n] for n,b in raw.items()),'exact V147 sealed components')
    def unique(rows):
        result={}
        for key,value in rows:
            need(key not in result,'duplicate local metadata key');result[key]=value
        return result
    def read(n):
        return json.loads(raw[n],object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
    m=read(scope_name);r=read(receipt_name)
    need(m['schema']=='bind-v147-scoped-kit-study-v1' and r['release']=='V147' and r['ok'] is True and r['manifest_and_active_source_unchanged_since_final_actual'] is True,'verified local V147 release metadata')
    need(r['fixed_scope_manifest_sha256']==PINS[scope_name] and r['original_manifest_sha256']==m['original_manifest_sha256'] and r['active_cli_sha256']==PINS['bind-public-cli-release-v147-next/bind'],'receipt/scope and active CLI relation')
    need(type(m['files']) is dict and r['selected_original_members']==len(m['files']) and r['selected_original_bytes']==m['selected_bytes'],'receipt scope inventory relation')
    for name in raw:
        if name in (scope_name,receipt_name):continue
        entry=m['files'][name]
        need(entry['sha256']==PINS[name] and type(entry['bytes']) is int and entry['bytes']==len(raw[name]) and entry['mode']==oct(stat.S_IMODE((k/name).lstat().st_mode)),'scope selected component identity '+name)
    ledger=capture(HERE/'ORIGINAL-SDK.sha256')
    need(sha(ledger)=='2a60fa46d8fd48503fd263295d4f32152651f253dbf66efd577886e266ac7de8','exact original SDK ledger')
    lines=ledger.decode('ascii').splitlines();need(len(lines)==72,'original SDK inventory')
    for line in lines:
        digest,name=line.split('  ',1)
        name='bind-v130-source-build-inputs/core-source/'+name
        b=capture(k/name);entry=m['files'][name]
        need(sha(b)==digest==entry['sha256'] and type(entry['bytes']) is int and entry['bytes']==len(b) and entry['mode']==oct(stat.S_IMODE((k/name).lstat().st_mode)),'scope selected original SDK identity '+name)
def save(p,b):
    with p.open('xb')as f:f.write(b)
def literal(n):
    need(type(n)is ast.Constant and type(n.value)is str and n.value.isascii() and 0<len(n.value)<=128,'explicit ASCII literal')
    return n.value
def call(n,name,count=None):
    need(type(n)is ast.Call and type(n.func)is ast.Name and n.func.id==name and not n.keywords and (count is None or len(n.args)==count),'explicit '+name+' call')
    return n.args
def descriptor(raw,header,source):
    need(len(raw)<=16384 and raw.isascii(),'bounded ASCII descriptor')
    tree=ast.parse(raw.decode('ascii'));need(sum(1 for _ in ast.walk(tree))<=512 and 2<=len(tree.body)<=5,'bounded descriptor AST')
    need(all(type(n)is ast.Expr for n in tree.body),'descriptor only')
    package,version=map(literal,call(tree.body[0].value,'provider',2))
    # Existing scalar descriptors remain byte-identical. This additive metadata
    # spelling is a separate explicit ordinary C pointer/length contract, not a Bind profile.
    first=tree.body[1].value
    if type(first)is ast.Call and type(first.func)is ast.Name and first.func.id=='operation_bytes_inout':
        need(len(tree.body)==2,'one explicit mutable span operation only')
        a=call(first,'operation_bytes_inout',4)
        op,sym,port=map(literal,a[:3]);bound=a[3]
        need(type(bound)is ast.Constant and type(bound.value)is int and 1<=bound.value<=4096,'exact bounded byte capacity')
        return {'schema':'bindc-static-provider-research-v2','package':package,'version':version,'abi':'bind-c-v1','effect':'external','c_abi':'sysv-amd64-lp64-c11','header_sha256':sha(header),'provider_source_sha256':sha(source),'operations':[{'id':op,'symbol':sym,'ports':[{'id':port,'c_type':'uint8_t*'}],'returns':'size_t','physical_parameters':['uint8_t*','size_t'],'length_source':'input_byte_length','return_protocol':'updated_prefix_bytes','bound':bound.value,'memory_contract':{'private_mutable_copy':True,'no_escape':True,'no_read_write_beyond_input_length':True,'result_length_at_most_input':True,'input_value_unchanged':True}}]}
    ops=[]
    for n in tree.body[1:]:
        a=call(n.value,'operation');need(4<=len(a)<=11,'operation with named physical ports')
        id,symbol,returns=map(literal,a[:3]);ports=[]
        for port in a[3:]:
            name,t=map(literal,call(port,'port',2));ports.append({'id':name,'c_type':t})
        ops.append({'id':id,'symbol':symbol,'returns':returns,'ports':ports})
    return {'schema':'bindc-scalar-static-provider-research-v1','package':package,'version':version,'abi':'bind-c-v1','effect':'external','c_abi':'sysv-amd64-lp64-c11','header_sha256':sha(header),'provider_source_sha256':sha(source),'operations':ops}
def package(d,imports):
    defs={};imps={}
    for op in d['operations']:
        name=op['id'];imp=imports[name];target='native.'+name
        imps[target]=imp
        defs[name]={'params':imp['params'],'returns':imp['returns'],'body':[{'op':'end','value':{'op':'call','target':target,'args':[{'port':p['id'],'value':{'op':'ref','id':p['id']}}for p in op['ports']]}}]}
    return {'id':d['package'],'version':d['version'],'exports':sorted(defs),'modules':{'native':{'defs':defs,'imports':imps}}}
def prepare(a):
    k=a.kit.absolute();out=a.output.absolute();need(k.resolve()==k and out.parent.resolve()==out.parent and not out.exists()and not out.is_symlink()and not out.is_relative_to(k),'fresh outside kit output')
    kitpins(k);q=k/'bind-public-cli-release-v147-next';o=k/'bind-object-model-unify';core=k/'bind-v37-flow-fix/bind-core-flow-fix'
    sys.path[:0]=[str(HERE),str(q),str(o)]
    import generate as G,project_text_bootstrap as T,text_projection as TP,library_lock as L,package_resolution as R
    import experiments.object_view as V
    for m,p in [(G,HERE/'generate.py'),(T,q/'project_text_bootstrap.py'),(TP,q/'text_projection.py'),(L,q/'library_lock.py'),(R,q/'package_resolution.py'),(V,o/'experiments/object_view.py')]:
        need(P(m.__file__).resolve()==p,'exact module origin')
    need(sha(capture(HERE/'generate.py'))=='d648fe774f1a48ea4d5f959f4cc8c444e3693212570e73e9b316237fec7a7c76'and R.L is L and T.text is TP,'exact helper pins')
    inputs={'provider.bindc':capture(a.provider,16384),'scalars.h':capture(a.header,65536),'scalars.c':capture(a.source,65536),'app.bind':capture(a.application,65536)}
    d=descriptor(inputs['provider.bindc'],inputs['scalars.h'],inputs['scalars.c']);dr=can(d)
    if d['schema']=='bindc-static-provider-research-v2':
        import generate_bytes as GB
        need(P(GB.__file__).resolve()==HERE/'generate_bytes.py' and sha(capture(HERE/'generate_bytes.py'))=='ee6f32053f2b26892eb06e3e4fea81d70c52445137702d5ea9bdab0840ffca71','exact mutable byte generator')
        adapter,imps=GB.generate(dr,inputs['scalars.h'],inputs['scalars.c'],sha(dr))
    else:
        adapter,imps=G.generate(dr,inputs['scalars.h'],inputs['scalars.c'],sha(dr))
    imports=L.parse(imps);lib=package(d,imports)
    need(a.package!=d['package'],'no application/provider coordinate collision')
    out.mkdir(mode=0o700);(out/'library').mkdir(mode=0o700);(out/'scratch').mkdir(mode=0o700)
    for n,b in inputs.items():save(out/n,b)
    save(out/'descriptor.json',dr);save(out/'adapter.c',adapter)
    coord=d['package']+'@'+d['version'];name=coord+'.json';save(out/'library'/name,L.canonical(lib))
    # Authentic original lock/pin, text reader, semantic discovery and assembler.
    lock=L.pin(out/'library',[coord]);app,params,ports=T.source_draft(inputs['app.bind'],a.package,a.version,a.entry,lock,out/'library',access_sugar=False)
    discovered,refs=R.discover(app,out/'library');need(L.canonical(discovered)==L.canonical(lock),'exact semantic library references')
    bundle,evidence=L.assemble(app,a.entry,lock,out/'library');need(V.canon(bundle)==L.canonical(bundle)and evidence['grant_source']=='none_from_library_lock','actual original assembly identity')
    save(out/'app.package.json',L.canonical(app));save(out/'library.lock.json',L.canonical(lock));source=L.canonical(bundle);save(out/'transport.json',source);save(out/'lock-evidence.json',can({'evidence':evidence,'refs':refs,'params':params,'ports':ports}))
    sh=sha(source)
    def invoke(n,argv,limit):
        env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','HOME':str(out),'TMPDIR':str(out/'scratch'),'PYTHONDONTWRITEBYTECODE':'1'}
        save(out/(n+'.argv.json'),can(list(map(str,argv))))
        def cap():resource.setrlimit(resource.RLIMIT_FSIZE,(limit,limit))
        with (out/(n+'.stdout')).open('xb')as f,(out/(n+'.stderr')).open('xb')as e:
            rc=subprocess.run(argv,cwd=out,env=env,stdin=subprocess.DEVNULL,stdout=f,stderr=e,timeout=120,preexec_fn=cap).returncode
        save(out/(n+'.status.json'),can({'rc':rc}))
        need(rc==0 and (out/(n+'.stderr')).stat().st_size==0,'original refusal '+n)
        r=L.parse(capture(out/(n+'.stdout'),limit));need(r['ok']is True,'original refusal '+n);return r
    c=invoke('check',[core,'check',out/'transport.json','--expect-source-sha',sh,'--revision','1'],65536)
    t=invoke('translate',[core,'translate',out/'transport.json','--expect-source-sha',sh],1024*1024)
    ir=L.canonical(t['ir']);ih=sha(ir);need(c['checked_ir_sha256']==t['checked_ir_sha256']==ih,'actual checked IR identity')
    save(out/'checked-ir.json',ir);i=invoke('check-ir',[core,'check-ir',out/'checked-ir.json','--expect-ir-sha',ih,'--revision','1'],65536)
    for key in ('entry','ports','returns','functions','effect_mask','may_pause','requires_atomic','checked_ir_sha256'):
        need(can(c[key])==can(i[key]),'original checked parity '+key)
    need(i['independent_transport_verified']is True and t['ir']['schema']==1 and c['effect_mask']==64 and c['may_pause']is True and c['requires_atomic']is False,'actual external-only scope')
    # Actual original foreign imports exactly match declared reviewed operations (no extra provider/glob).
    actual={x['operation']:{'package':x['package'],'version':x['version'],'operation':x['operation'],'abi':x['abi'],'params':{p['id']:p['type']for p in x['ports']},'returns':x['returns']}for x in t['ir']['imports']}
    need(actual==imports and len(actual)==len(t['ir']['imports']) and all(x['effect']=='external'for x in t['ir']['imports']),'exact declared import authority required')
    kitpins(k)
    for n,p in [('provider.bindc',a.provider),('scalars.h',a.header),('scalars.c',a.source),('app.bind',a.application)]:need(capture(p,65536)==inputs[n],'source input changed')
    selected=['provider.bindc','scalars.h','scalars.c','app.bind','descriptor.json','adapter.c','library/'+name,'app.package.json','library.lock.json','transport.json','checked-ir.json','lock-evidence.json','check.stdout','translate.stdout','check-ir.stdout']
    review={'schema':'bindc-static-provider-review-v1','kit_component_pins':PINS,'selected_files':{n:sha(capture(out/n))for n in selected},'application_entry':c['entry'],'provider':coord,'operations':sorted(imports),'original_library_lock_sha256':L.digest(lock),'original_checked_ir_sha256':ih,'original_effect_mask':64,'current_approval':False,'provider_execution':False,'provider_compiler_signature_checked':False,'sdk_source_ledger_sha256':sha(capture(HERE/'ORIGINAL-SDK.sha256')),'review_scope':'exact external provider source, explicit separate future build/grant required; no Store or project authority'}
    save(out/'review.json',can(review));print(can({'ok':True,'status':'review_only','review_sha256':sha(can(review)),**review}).decode())
if __name__=='__main__':
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'trusted isolated Python')
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='command',required=True);q=s.add_parser('prepare')
    for n in ('kit','provider','header','source','application','output'):q.add_argument('--'+n,type=P,required=True)
    for n in ('package','version','entry'):q.add_argument('--'+n,required=True)
    add_local_pin_flags(q);a=p.parse_args();configure_local_pins(a);prepare(a)
