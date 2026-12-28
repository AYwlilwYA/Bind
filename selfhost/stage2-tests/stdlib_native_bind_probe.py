"""Native selfhost stdlib provider validation; local synthetic files only."""
import hashlib,json,os,subprocess,tempfile,time,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'.codegen-tmp/stdlib-units'
STAGING=ROOT.parent/'bind-stdlib-aot-staging'
REF=STAGING/'build/bind'; REFRECEIPT=STAGING/'evidence/compile-receipt.json'
GEN=D/'stdlib-generator.elf'; TARGET=D/'linked-target.elf'; BAD=D/'bad_signature-target.elf'
BUILDER=ROOT/'experiments/build_generated_stdlib_units.py'
LOCK=D/'provider-lock.json'
DEST=ROOT/'stage2-evidence/codegen/stdlib-native-bind-results.json'
sha=lambda f:hashlib.sha256(Path(f).read_bytes()).hexdigest()
enc=lambda x:json.dumps(x,separators=(',',':'),ensure_ascii=False)
read=lambda p:json.loads(Path(p).read_bytes())
def run(argv):
    p=subprocess.run(list(map(str,argv)),text=True,capture_output=True,timeout=120)
    try:r=json.loads(p.stdout)
    except Exception as e:raise AssertionError((p.returncode,str(argv[0]),p.stdout[:1000],p.stderr[-1000:])) from e
    assert p.returncode==(0 if r['ok'] else 1),r
    return r
def default(mode,**kwargs):return dict({'mode':mode,'x':-123,'count':16,'fake':None,'left':[],'right':[]},**kwargs)
def native_provider_receipt(r):
    lock=read(LOCK)['providers']
    for field,name in [('provider','c_provider.o'),('callback_provider','event_provider.o'),('stdlib_host_provider','stdlib_host.o'),('stdlib_cpp_provider','stdlib_cpp_provider.o')]:
        if field not in r:continue # transport error before capability setup
        expected=lock[name]; assert r[field]['object_sha256']==expected['sha256']
        for k in ('package','version','abi'):assert r[field][k]==expected[k]
def compare(a,b,expected=None,code=None):
    native_provider_receipt(b)
    assert b['mode']=='native_async_aot' and b['ok']==a['ok']
    if code:assert a['code']==b['code']==code,(a,b)
    else:assert a['ok'] and a['value']==b['value']==expected,(a,b)
    for k in ('outcome','cells','commits','events','late_events','value','path','steps'):
        assert a.get(k)==b.get(k),(k,a.get(k),b.get(k))
    if b.get('execution',{}).get('steps'):
        assert b['execution']['native_regions']>0 and a['execution']['steps']==b['execution']['steps']
def disasm_bytes(path,symbol):
    cmd=['objdump','-d','--insn-width=16',f'--disassemble={symbol}',str(path)]
    text=subprocess.check_output(cmd,text=True)
    data=[]
    for line in text.splitlines():
        m=re.match(r'^\s*[0-9a-f]+:\s*((?:[0-9a-f]{2}(?:\s+|$))+)',line)
        if m:data.extend(int(x,16) for x in m.group(1).split())
    assert data,(path,symbol)
    return bytes(data)
def symbol_extent(path,symbol):
    rows=subprocess.check_output(['nm','-S','--defined-only',str(path)],text=True).splitlines()
    x=[l.split() for l in rows if l.split() and l.split()[-1]==symbol and len(l.split())==4]
    assert len(x)==1,(symbol,path,x)
    return int(x[0][0],16),int(x[0][1],16)
def machine_evidence():
    # Provider-object SHA is authoritative (same .o input, not recompiled).
    # For representative actual function symbols also compare bytes. Relative
    # external relocation fields legitimately differ after final linking.
    rows={}
    for obj,sym in [('c_provider.o','add_adapter'),('event_provider.o','publish_work'),
                    ('stdlib_host.o','read_stream'),('stdlib_cpp_provider.o','bind_cpp_format_adapter'),
                    ('stdlib_cpp_provider.o','bind_cpp_join_adapter')]:
        ob=STAGING/'build'/obj; strings=[disasm_bytes(p,sym)for p in (ob,REF,TARGET)]
        sizes=[symbol_extent(p,sym)[1]for p in (ob,REF,TARGET)]
        assert len(set(sizes))==1 and all(len(x)==sizes[0]for x in strings),(sym,sizes,list(map(len,strings)))
        # Report *actual* equality/differences; do not pretend unrelocated
        # provider machine data is identical to final executable addresses.
        row={'symbol':sym,'object':obj,'object_sha256':sha(ob),'bytes':sizes[0],
            'object_code_sha256':hashlib.sha256(strings[0]).hexdigest(),
            'reference_code_sha256':hashlib.sha256(strings[1]).hexdigest(),
            'target_code_sha256':hashlib.sha256(strings[2]).hexdigest(),
            'all_machine_bytes_equal':len(set(strings))==1,
            'reference_vs_target_changed_byte_offsets':[i for i,(a,b)in enumerate(zip(strings[1],strings[2]))if a!=b]}
        if sym=='add_adapter':assert row['all_machine_bytes_equal'],row
        rows[sym]=row
    return rows
def no_artifact(argv,out,contains):
    p=subprocess.run(list(map(str,argv)),text=True,capture_output=True,timeout=60)
    assert p.returncode!=0 and not out.exists(),p.stdout
    assert contains in p.stderr,(contains,p.stderr[-1200:])
    return {'error_contains':contains,'no_artifact':True}
if __name__=='__main__':
    assert all(x.is_file()for x in (GEN,TARGET,BAD,LOCK))
    records=read(LOCK)
    build=read(D/'linked-target-build.json'); badbuild=read(D/'bad_signature-target-build.json')
    for receipt,artifact,name in [(build,TARGET,'linked'),(badbuild,BAD,'bad_signature')]:
        assert receipt['artifact_sha256']==sha(artifact)
        assert receipt['provider_manifest']==records['providers'] and receipt['provider_reference']==records['reference']
        descriptor=read(D/f'{name}-descriptor-native.json')['value']
        assert receipt['unit_source_sha256']=={u['name']:hashlib.sha256(u['source'].encode()).hexdigest()for u in descriptor['units']}
        syms=subprocess.check_output(['nm','-C',artifact],text=True)
        assert 'VM::Impl::step(' not in syms and 'VM::step(' not in syms and 'bind::lower(' not in syms and 'bind_selfhost_resume_' in syms
    vm_prefix=[REF,'run',D/'linked-source.json','--scheduler','--max-frames','256']
    elf_prefix=[TARGET]; rows=[]
    local=['--allow-host','stdlib-local']; cpp=['--allow-host','stdlib-cpp']; builtin=['--allow-host','builtin-c']
    with tempfile.TemporaryDirectory(prefix='stdlib-probe-',dir=D) as d:
        tmp=Path(d)
        def both(label,mode,flags=(),expected=None,code=None,**kwargs):
            args=tmp/'args.json';args.write_text(enc(default(mode,**kwargs)))
            a=run([*vm_prefix,'--args-file',args,*flags])
            b=run([*elf_prefix,'--args-file',args,*flags])
            compare(a,b,expected,code)
            rows.append({'case':label,'expected_code':code,'expected_value':expected,'vm':a,'native':b})
            print('PASS',label,code or expected,flush=True)
            return a,b
        both('C++ actual formatting and binary join','cpp',cpp,expected={'formatted':[45,49,50,51],'joined':[45,49,50,51,0,255]})
        both('same C provider arithmetic','builtin',builtin,expected=17,x=12)
        both('explicit combined independent grants','cpp',cpp+builtin+local,expected={'formatted':[45,49,50,51],'joined':[45,49,50,51,0,255]})
        both('denied C++','cpp',code='E_FFI_DENIED')
        both('wrong provider grant','cpp',builtin,code='E_FFI_DENIED')
        both('denied C','builtin',cpp,code='E_FFI_DENIED')
        both('denied IO','copy',cpp,code='E_FFI_DENIED')
        both('negative random size','random',local,code='E_FFI_CALL',count=-1)
        both('over-limit random','random',local,code='E_FFI_CALL',count=1000000)
        both('over-limit C++ join','oversize',cpp,code='E_FFI_CALL',left=[1]*40000,right=[2]*40000)
        both('forged resource','forged',local,code='E_TYPE',fake={'$ref':{'heap':1,'id':1}})
        both('output not configured','no_output',local,code='E_FFI_CALL')
        raw=bytes([0,255,17,128,1]);inp=tmp/'input.bin';inp.write_bytes(raw)
        both('double close','double_close',local+['--stdlib-input',inp],code='E_FFI_HANDLE')
        deterministic=[]
        for machine,cmd in [('vm',vm_prefix),('native',elf_prefix)]:
            def invoke(mode,flags):return run([*cmd,'--args',enc(default(mode)),*flags])
            wrong=tmp/f'{machine}-wrong';r=invoke('wrong_mode',local+['--stdlib-output',wrong])
            assert not r['ok'] and r['code']=='E_FFI_CALL' and wrong.read_bytes()==b''
            rows.append({'case':machine+' wrong-stream mode','result':r,'output_empty':True})
            out=tmp/f'{machine}-copy';lo_wall=int(time.time()*1000);lo_mono=int(time.monotonic()*1000)
            r=invoke('copy',local+['--stdlib-input',inp,'--stdlib-output',out])
            hi_wall=int(time.time()*1000);hi_mono=int(time.monotonic()*1000)
            assert r['ok'] and out.read_bytes()==raw
            v=r['value']
            assert v['first']==[0,255,17] and v['rest']==[128,1] and v['eof']==[] and v['written']==5
            assert lo_wall-1000<=v['wall']<=hi_wall+1000 and lo_mono-1000<=v['mono']<=hi_mono+1000
            assert len(v['random'])==16 and all(type(x)==int and 0<=x<=255 for x in v['random'])
            if machine=='native':native_provider_receipt(r);assert r['execution']['native_regions']>0
            deterministic.append({k:v[k]for k in ('first','rest','eof','written')})
            rows.append({'case':machine+' actual binary file/EOF/clock/entropy','result':r,'output_sha256':sha(out),
                         'wall_bounds':[lo_wall,hi_wall],'mono_bounds':[lo_mono,hi_mono]})
            existing=tmp/f'{machine}-existing';existing.write_bytes(b'untouched')
            reject=invoke('copy',local+['--stdlib-input',inp,'--stdlib-output',existing])
            assert not reject['ok'] and reject['code']=='E_IO' and existing.read_bytes()==b'untouched'
            no_grant=tmp/f'{machine}-unauth';reject2=invoke('copy',['--stdlib-input',inp,'--stdlib-output',no_grant])
            assert not reject2['ok'] and reject2['code']=='E_INPUT' and not no_grant.exists()
            fifo=tmp/f'{machine}-fifo';os.mkfifo(fifo)
            symlink=tmp/f'{machine}-symlink';symlink.symlink_to(inp)
            for invalid in (fifo,symlink):
                reject3=invoke('copy',local+['--stdlib-input',invalid,'--stdlib-output',no_grant])
                assert not reject3['ok'] and reject3['code']=='E_IO' and not no_grant.exists()
            rows.append({'case':machine+' explicit endpoint no overwrite/FIFO/symlink/no grant','ok':True})
            cancelled=tmp/f'{machine}-cancelled';r=invoke('wait_copy',local+['--stdlib-input',inp,'--stdlib-output',cancelled,'--cancel','[{"delay":1,"priority":0}]'])
            assert not r['ok'] and r['code']=='E_CANCELLED' and cancelled.read_bytes()==b''
            rows.append({'case':machine+' cancellation before IO','result':r,'output_empty':True})
            print('PASS',machine,'file/EOF/clock/entropy + wrong mode/path/cancel',flush=True)
        assert deterministic[0]==deterministic[1]
        a=run([REF,'run',D/'bad_signature-source.json','--scheduler',*cpp])
        b=run([BAD,*cpp]);compare(a,b,code='E_FFI_SIGNATURE')
        rows.append({'case':'actual forged stable manifest signature','vm':a,'native':b})
        # Deliberate compiler refusals, not a successful ELF treated as pass.
        for name in ('java','future_version'):
            z=read(D/f'{name}-descriptor-native.json')['value']; assert z['code']=='E_UNSUPPORTED' and not z['ok'] and 'source' not in z
            rows.append({'case':name+' native codegen refused','result':z})
        z=read(D/'atomic-lower.json')['value'];assert z['code']=='E_ATOMIC' and not z['ok']
        rows.append({'case':'foreign call in atomic source checker refused','result':z})
        # The generic build driver receives only host-owned lock and exact
        # compiler descriptor; tamper, missing provider, traversal and
        # altered manifest have no artifact and cannot start g++.
        desc=D/'bad_signature-descriptor-native.json'
        alt=tmp/'providers';alt.mkdir()
        for file in ('bind','aot.o','c_provider.o','event_provider.o','stdlib_host.o','stdlib_cpp_provider.o'):
            (alt/file).write_bytes((STAGING/'build'/file).read_bytes())
        def build_cmd(descriptor,output,lock=LOCK,provider_dir=alt):
            return ['python',BUILDER,descriptor,output,'--runtime-root',ROOT,'--provider-dir',provider_dir,
                    '--provider-lock',lock,'--reference-receipt',REFRECEIPT]
        out=tmp/'bad-artifact'
        (alt/'stdlib_host.o').write_bytes((alt/'stdlib_host.o').read_bytes()+b'tamper')
        rows.append({'case':'modified stdlib C object',**no_artifact(build_cmd(desc,out),out,'trusted provider object differs')})
        (alt/'stdlib_host.o').write_bytes((STAGING/'build/stdlib_host.o').read_bytes())
        (alt/'stdlib_cpp_provider.o').unlink()
        rows.append({'case':'missing exact C++ provider object',**no_artifact(build_cmd(desc,out),out,'trusted provider object missing')})
        (alt/'stdlib_cpp_provider.o').write_bytes((STAGING/'build/stdlib_cpp_provider.o').read_bytes())
        forged_lock=read(LOCK);forged_lock['providers']['stdlib_cpp_provider.o']['operations'].append('raw_symbol')
        p=tmp/'forged-lock';p.write_text(enc(forged_lock))
        rows.append({'case':'untrusted provider manifest',**no_artifact(build_cmd(desc,out,p),out,'invalid pinned provider manifest')})
        forged_unit=read(desc);forged_unit['value']['units'][0]['name']='../unsafe.cpp';p=tmp/'forged-unit';p.write_text(enc(forged_unit))
        rows.append({'case':'unsafe target compiler unit name',**no_artifact(build_cmd(p,out),out,'unsafe or duplicate')})
        assert not (tmp.parent/'unsafe.cpp').exists()
    evidence={'scope':'Actual Bind source linker/front end and real native compiler-generated explicit units, same exact trusted provider objects as independent reference CLI. Local synthetic I/O only; OS clock and entropy validated by bounds/shape rather than false equality. Java AOT explicitly out of scope.',
              'source_sha256':sha(D/'linked-source.json'),'actual_bind_ir_sha256':sha(D/'linked-ir.json'),'compiler_graph_sha256':sha(ROOT/'compiler/wave2-drafts/codegen_async_stdlib_units.json'),
              'compiler_elf_sha256':sha(GEN),'provider_lock':records,'native_builds':[build,badbuild],
              'machine_code':machine_evidence(),'rows':rows,'case_count':len(rows)}
    DEST.write_text(json.dumps(evidence,indent=2,ensure_ascii=False)+'\n')
    print('PASS',len(rows),sha(DEST),flush=True)
