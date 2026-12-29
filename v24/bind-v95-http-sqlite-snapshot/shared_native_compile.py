"""Map candidate same explicit managed direct native compile adapter. No source read,
C++ generation, provider build, grants, or interpreted fallback.
Consumes only the public command's already checked immutable IR."""
import hashlib,json,os,shutil,struct,subprocess,sys
from pathlib import Path
KIT='bind-v95-http-sqlite-snapshot/kit/manifest.json'
# Actual V16 independently built and native-verified kit. Historical exact kits use their own helper.
KIT_SHA='2ed3d842233f8a2e05c8bf2c1e699b23c4a2b0ce047985662eed962072bbd856'
EXACT_CORE='e221be26149e3f7067dcc3da11a3f2688ae14f34cf9d49b4ef2963d368ed2d9b'
MIN_FREE=15*1024*1024
class SharedNativeError(RuntimeError):
    def __init__(self,code,message):super().__init__(message);self.code=code
def need(ok,code,msg):
    if not ok:raise SharedNativeError(code,msg)
def digest(raw):return hashlib.sha256(raw).hexdigest()
def file_sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(1<<20),b''):h.update(chunk)
    return h.hexdigest()
def canon(obj):return json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
def parse(raw):
    def unique(pairs):
        d={}
        for k,v in pairs:
            need(k not in d,'E_PIN','duplicate checked JSON key: '+k);d[k]=v
        return d
    def invalid(x):raise SharedNativeError('E_PIN','nonfinite checked JSON: '+x)
    return json.loads(raw,object_pairs_hook=unique,parse_constant=invalid)
def locked_file(root,relative,sha):
    path=root/relative
    need(not Path(relative).is_absolute() and path.resolve().is_relative_to(root)
         and path.is_file() and file_sha(path)==sha,'E_ENGINE','shared runtime kit dependency mismatch: '+relative)
    return path
def verify_kit(root):
    root=root.resolve();p=locked_file(root,KIT,KIT_SHA);k=parse(p.read_bytes())
    need(k.get('schema')=='bind-public-shared-native-link-kit-v2','E_ENGINE','missing exact runtime kit')
    for f,h in k['files'].items():locked_file(root,f,h)
    need(file_sha(locked_file(root,'bind-native-v44-atomic-output-runtime-kit/rebind.json',k['portable_mapping_sha256']))==k['portable_mapping_sha256'],'E_ENGINE','V44 rebind source mapping differs')
    for f,v in (k['toolchain']|k['system_link_inputs']).items():
        p=Path(f)
        need(p.is_file() and str(p.resolve())==v['resolved'] and file_sha(p)==v['sha256'],
             'E_ENGINE','pinned system toolchain/link input differs: '+f)
    return k
def elf_header(raw,ty):
    need(len(raw)>=64 and raw[:6]==b'\x7fELF\x02\x01' and
         struct.unpack_from('<HH',raw,16)==(ty,62),'E_TARGET_UNSUPPORTED','wrong AMD64 ELF artifact type')
def verify_pie(raw):
    elf_header(raw,3)
    entry,phoff=struct.unpack_from('<QQ',raw,24);ents,n=struct.unpack_from('<HH',raw,54)
    need(ents==56 and 0<n<=64 and 64<=phoff and phoff+ents*n<=len(raw),'E_LINK','malformed program headers')
    interp=0;stack=0;entry_exec=False
    for i in range(n):
        typ,flags,offset,vaddr,_,filesz,memsz,_=struct.unpack_from('<IIQQQQQQ',raw,phoff+i*ents)
        need(offset+filesz<=len(raw),'E_LINK','program segment exceeds artifact')
        if typ==3:
            interp+=1
            need(raw[offset:offset+filesz]==b'/lib64/ld-linux-x86-64.so.2\0','E_LINK','unexpected dynamic interpreter')
        if typ==0x6474e551:
            stack+=1;need(not flags&1,'E_LINK','executable stack forbidden')
        if typ==1:
            need(flags&3!=3,'E_LINK','writable executable load segment forbidden')
            if flags&1 and vaddr<=entry<vaddr+memsz:entry_exec=True
    need(interp==stack==1 and entry_exec,'E_LINK','not the expected native PIE process')
def call(argv,work,code):
    try:
        r=subprocess.run(list(map(str,argv)),cwd=work,
            env={'PATH':'/usr/bin:/bin','LC_ALL':'C','LANG':'C','TZ':'UTC','TMPDIR':str(work)},
            capture_output=True,timeout=60)
    except subprocess.TimeoutExpired as e:raise SharedNativeError('E_TIMEOUT','shared compile tool timed out')from e
    need(len(r.stdout)<2*1024*1024 and len(r.stderr)<2*1024*1024,'E_RESOURCE','tool output exceeds bound')
    need(r.returncode==0,code,(r.stderr or r.stdout).decode(errors='replace')[-1500:])
    return r.stdout,r.stderr
def v5_native_width_requirements(functions):
    # Capability projection only, after/requiring real independent checked
    # IR admission. None = shape not supported; False = old narrow profile;
    # True = explicit new managed-width plan, including signature-only.
    scalars={'i64','bool','text','unit','any'}
    width_ops={'const_int','int_binary','bit_binary','bit_unary','shift','int_compare','cast_int'}
    def exact_int(t):
        return (isinstance(t,dict) and set(t)=={'kind','bits','signed'} and t['kind']=='int' and
                type(t['bits']) is int and t['bits'] in (8,16,32,64) and type(t['signed']) is bool)
    if not isinstance(functions,list):return None
    width=False;visited=0
    for f in functions:
        if not isinstance(f,dict) or not isinstance(f.get('type_params'),list) or not isinstance(f.get('ports'),list) or not isinstance(f.get('code'),list):
            return None
        if not all(isinstance(v,str) for v in f['type_params']):return None
        vars=set(f['type_params'])
        ts=[f.get('returns')]
        for port in f['ports']:
            if not isinstance(port,dict):return None
            ts.append(port.get('type'))
        for row in f['code']:
            if not isinstance(row,dict) or not isinstance(row.get('op'),str):return None
            op=row['op']
            if op in width_ops:width=True
            # Only actual type positions. An arbitrary Const JSON record
            # with a type/bits_hex key never becomes a type descriptor.
            if op in ('record','variant','match') and 'type' in row:ts.append(row['type'])
            if op=='const_int':
                v=row.get('literal')
                if not isinstance(v,dict) or set(v)!={'type','bits_hex'} or not exact_int(v['type']):return None
                h=v['bits_hex']
                if not isinstance(h,str) or len(h)!=v['type']['bits']//4 or any(c not in '0123456789abcdef' for c in h):return None
                ts.append(v['type'])
            if op=='cast_int':
                if not exact_int(row.get('to')):return None
                ts.append(row['to'])
            if op=='prim' and 'attempt' in row:
                a=row['attempt']
                if not isinstance(a,dict) or not isinstance(a.get('operands'),list):return None
                ts.append(a.get('result'));ts.extend(a['operands'])
        todo=list(ts)
        while todo:
            t=todo.pop();visited+=1
            if visited>1000000:return None
            if isinstance(t,str):
                if t not in scalars and t not in vars:return None
                continue
            if exact_int(t):width=True;continue
            if not isinstance(t,dict) or len(t)!=1:return None
            key,val=next(iter(t.items()))
            if key in ('list','map'):todo.append(val)
            elif key in ('record','sum') and isinstance(val,dict):todo.extend(val.values())
            else:return None
    return width
def v5_native_value_shapes(functions):
    return v5_native_width_requirements(functions) is not None
def readonly_input_ir(ir):
    imports=ir.get('imports')
    if ir.get('schema')!=5 or not isinstance(imports,list) or len(imports)!=1:return False
    i=imports[0]
    return isinstance(i,dict) and isinstance(i.get('id'),str) and i.get('index')==0 and i.get('package')=='Bind.StdInput' and i.get('version')=='1' and i.get('operation')=='read_next' and i.get('abi')=='bind-c-v1' and i.get('effect')=='external' and i.get('ports')==[{'id':'max','slot':0,'type':'i64'}] and i.get('returns')=={'list':'i64'}
def output_cursor_ir(p):
    imports=p.get('imports')
    if p.get('schema')!=5 or not isinstance(imports,list) or not 1<=len(imports)<=2:return False
    kinds=[]
    for k,i in enumerate(imports):
        if not isinstance(i,dict) or not isinstance(i.get('id'),str) or i.get('index')!=k or i.get('version')!='1' or i.get('abi')!='bind-c-v1' or i.get('effect')!='external':return False
        coord=i.get('package'),i.get('operation'),i.get('ports'),i.get('returns')
        if coord==('Bind.StdInput','read_next',[{'id':'max','slot':0,'type':'i64'}],{'list':'i64'}):kinds.append('read')
        elif coord==('Bind.StdOutput','write_next',[{'id':'bytes','slot':0,'type':{'list':'i64'}}],'i64'):kinds.append('write')
        else:return False
    return sorted(kinds) in (['write'],['read','write'])
def snapshot_session_ir(p):
    imports=p.get('imports')
    if p.get('schema')!=5 or not isinstance(imports,list) or len(imports) not in (1,3,5):return False
    seen=set()
    for k,i in enumerate(imports):
        if not isinstance(i,dict) or not isinstance(i.get('id'),str) or i.get('index')!=k or i.get('version')!='1' or i.get('abi')!='bind-c-v1' or i.get('effect')!='external':return False
        coord=i.get('package'),i.get('operation'),i.get('ports'),i.get('returns')
        if coord==('Bind.HttpTransport.LoopbackSequence','receive',[{'id':'max','slot':0,'type':'i64'}],{'list':'i64'}):seen.add('receive')
        elif coord==('Bind.HttpTransport.LoopbackSequence','reply',[{'id':'bytes','slot':0,'type':{'list':'i64'}}],'i64'):seen.add('reply')
        elif i.get('package')=='Bind.DB.SnapshotSession' and i.get('operation') in ('execute','query','publish') and i.get('ports')==[{'id':'request','slot':0,'type':{'list':'i64'}}] and i.get('returns')=={'list':'i64'}:seen.add(i['operation'])
        else:return False
    return len(seen)==len(imports) and seen in ({'query'},{'query','receive','reply'},{'execute','query','publish'},{'execute','query','publish','receive','reply'})
def snapshot_http_ir(p):
    return snapshot_session_ir(p) and any(x['package']=='Bind.HttpTransport.LoopbackSequence' for x in p['imports'])
def require_supported_execution_scope(ir):
    if snapshot_session_ir(ir):
        fs=ir.get('functions')
        need(not ir.get('constraints') and not ir.get('atomic_regions') and isinstance(fs,list) and
             v5_native_width_requirements(fs) is False and
             all(isinstance(f,dict) and type(f.get('effect_mask')) is int and not f['effect_mask']&~64 and not f.get('requires_atomic') and
             all(i.get('op') not in ('closure','invoke','emit','wait','spawn','join','atomic_begin','atomic_end') and
                 (i.get('op')!='prim' or i.get('primitive') not in ('alloc','read','write','cell_read','cell_write','context_id','group_new','group_close','group_cancel','now')) and
                 (i.get('op')!='foreign_call' or (type(i.get('a'))is int and 0<=i['a']<len(ir['imports']) and i.get('b')==1 and i.get('edges')==[0])) for i in f.get('code',[])) for f in fs),
             'E_TARGET_UNSUPPORTED','SQLite snapshot exact synchronous schema5 profile only')
        return False
    raise SharedNativeError('E_TARGET_UNSUPPORTED','SQLite snapshot native kit only exact query-only or publish session and optional exact sequential roles')
def build_shared(root,work,irfile,ir,raw_hash,canonical_hash,core,core_hash,program,core_receipt,checked):
    """Return linked bytes + evidence. Caller uses existing exclusive publish_files.
    All ProgramPin checks remain in the public authority and are also scoped here."""
    root=root.resolve();work=work.resolve()
    need(core_hash==EXACT_CORE,'E_ENGINE','shared native executable requires the exact built and attested same-ABI runtime core; historical core requires its matching kit')
    kit=verify_kit(root)
    need(core_hash==kit['core_sha256'] and file_sha(core)==core_hash,
         'E_ENGINE','shared native target requires the exact shared-gate core pin')
    need(set(program)=={'store_id','revision','snapshot_sha256','source_sha256','source_schema'},
         'E_PIN','exact ProgramPin required')
    need(core_receipt.get('ok') is True and core_receipt.get('checked_ir_serializable') is True and
         core_receipt.get('independent_transport_verified') is True and core_receipt.get('checked_ir_sha256')==canonical_hash,
         'E_PIN','no independently verified same checked IR')
    if checked is None:
        need(core_receipt.get('source_sha256')==program['source_sha256'],'E_PIN','source pin differs from actual checker')
    else:
        c=checked['checked']
        need(c['checked_ir_sha256']==canonical_hash and c['checked_ir_raw_sha256']==raw_hash and
             core_receipt.get('checked_ir_raw_sha256')==raw_hash and core_receipt.get('revision')==program['revision'],
             'E_PIN','workspace exact checked revision/bytes differ')
    raw=irfile.read_bytes()
    need(len(raw)<=1024*1024 and digest(raw)==raw_hash and digest(canon(ir))==canonical_hash and
         canon(parse(raw))==canon(ir),'E_PIN','actual checked IR/raw identity differs or exceeds 1MiB')
    need(type(ir.get('schema'))is int and ir['schema'] in (1,5),'E_TARGET_UNSUPPORTED',
         'shared target requires checked schema1 or independently checked pure/guarded/ordinary scheduler schema5 Program')
    width=require_supported_execution_scope(ir)
    stream=False;readonly=False;loopback=snapshot_session_ir(ir)
    need(loopback and checked is None,"E_TARGET_UNSUPPORTED","only explicit detached source with exact receive/reply pair; no stored authority replacement")
    if readonly:need(checked is None,'E_TARGET_UNSUPPORTED','read-only cursor native plan only explicit flat/linked source, no stored approval override')
    def resource_type(t):
        return isinstance(t,dict) and set(t)=={'resource'} and isinstance(t['resource'],str) and bool(t['resource'])
    resources=ir['schema']==1 and any(resource_type(i['returns']) or any(resource_type(p['type']) for p in i['ports']) for i in ir['imports'])
    if resources:
        need(checked is None,'E_TARGET_UNSUPPORTED','initial native resource target only explicit flat/linked source, no stored approval authority substitution')
    if ir['schema']==5:
        relations=ir.get('constraints');regions=ir.get('atomic_regions')
        stateful=bool(regions)
        kinds=('enter','return','commit') if stateful else ('enter','return')
        need(ir.get('source_schema')==1 and loopback and
             isinstance(relations,list) and isinstance(regions,list) and
             all(isinstance(c,dict) and c.get('boundary') in kinds for c in relations),
             'E_TARGET_UNSUPPORTED','shared schema5 target supports pure, ordinary local scheduler, or independently verified guarded state Program')
        if stateful:
            need(checked is None and all(isinstance(a,dict) and a.get('footprint_complete') is True for a in regions),
                 'E_TARGET_UNSUPPORTED','guarded atomic shared target initially requires flat source with independent complete region and relation evidence; no approved workspace fallback')
    need(shutil.disk_usage(work).free>=MIN_FREE+3*1024**2,'E_RESOURCE','insufficient reserve for native link')
    # Recheck exact raw transport through the same actual independent
    # loader, not a source retranslation or execution.
    cp,_=call([core,'check-ir',irfile,'--expect-ir-sha',canonical_hash],work,'E_TARGET_UNSUPPORTED')
    actual=parse(cp)
    need(actual.get('ok') is True and actual.get('independent_transport_verified') is True and
         actual.get('checked_ir_sha256')==canonical_hash and actual.get('checked_ir_raw_sha256')==raw_hash,
         'E_PIN','independent checked reload did not attest exact raw transport')
    canonical_file=work/'shared-embedded-ir.json';obj=work/'shared-regions.o';em=work/'shared-machine.json';exe=work/'shared-program.elf'
    for f in (canonical_file,obj,em,exe):need(not f.exists(),'E_OUTPUT','unexpected existing native scratch artifact')
    canonical_file.write_bytes(canon(ir))
    # Fresh isolated Python process; import only the exact frozen emitter
    # and its pinned existing encoding helpers. No ambient module state.
    script=('import sys,json,pathlib;sys.path.insert(0,sys.argv[1]);'
        'from direct_host import generate;'
        'p=pathlib.Path(sys.argv[2]);raw,obj,m=generate(json.loads(p.read_bytes()));'
        'assert raw==p.read_bytes();pathlib.Path(sys.argv[3]).write_bytes(obj);'
        'pathlib.Path(sys.argv[4]).write_text(json.dumps(m,sort_keys=True))')
    call([sys.executable,'-I','-B','-c',script,(root/kit['emitter']).parent,canonical_file,obj,em],
         work,'E_TARGET_UNSUPPORTED')
    machine=obj.read_bytes();m=parse(em.read_bytes())
    need(64<=len(machine)<=8*1024*1024 and m['object_sha256']==digest(machine) and
         m['checked_ir_sha256']==canonical_hash and m['static_native_entries']==len(ir['functions']),
         'E_PIN','direct machine emission receipt differs')
    if ir['schema']==5 and any(f['effect_mask']&(2|4|256) for f in ir['functions']):
        need(m.get('native_async_plan_ir_sha256')==canonical_hash and
             m.get('strict_prepared_site_consumption') is True and m.get('scheduler_required') is True,
             'E_PIN','v5 native scheduler plan identity/strict consumption receipt missing')
    if width:
        need(m.get('native_width_plan_ir_sha256')==canonical_hash and
             m.get('strict_prepared_site_consumption') is True and
             m.get('schema5_managed_width')=='shared_checked_integer_kernel_v1' and
             'bind_host_integer_site' in m.get('gate_symbols',[]),
             'E_PIN','v5 native width plan identity/strict integer gate receipt missing')
    if resources:
        need(m.get('native_resource_plan_ir_sha256')==canonical_hash and
             m.get('strict_prepared_site_consumption') is True and
             m.get('schema1_managed_resources')=='same_shared_hostregistry_opaque_resource_v1' and
             m.get('runtime_host_grants_default')==[] and
             'bind_host_resource_foreign_site' in m.get('gate_symbols',[]) and 'bind_host_primitive_site' in m.get('gate_symbols',[]),
             'E_PIN','native resource plan identity/strict gate receipt missing')
    else:
        need('native_resource_plan_ir_sha256' not in m,'E_PIN','unexpected native resource marker')
    need(m.get('native_snapshot_session_plan_ir_sha256')==canonical_hash and m.get('strict_prepared_site_consumption') is True and m.get('schema5_sqlite_snapshot_session')=='exact_schema5_snapshot_session_and_optional_sequential_v1' and m.get('runtime_host_grants_default')==[] and 'bind_host_snapshot_session_foreign_site' in m.get('gate_symbols',[]) and not any(x in m for x in ('native_session_plan_ir_sha256','native_sequence_plan_ir_sha256','native_server_plan_ir_sha256','native_loopback_plan_ir_sha256','native_readonly_plan_ir_sha256','native_stream_plan_ir_sha256','native_async_plan_ir_sha256','native_width_plan_ir_sha256','native_resource_plan_ir_sha256')),'E_PIN','exact loopback gate receipt differs')
    total=sum(len(f['code']) for f in ir['functions'])
    limit=8192 if snapshot_http_ir(ir) else 4096
    need(total<=limit and all(0<len(f['code'])<=4096 for f in ir['functions']) and m.get('native_total_ops')==total and m.get('native_total_ops_limit')==limit and m.get('native_function_ops_limit')==4096,'E_PIN','bounded session continuation capacity receipt differs')
    if stream:
        need(m.get('native_stream_plan_ir_sha256')==canonical_hash and m.get('strict_prepared_site_consumption') is True and m.get('schema5_stream_output')=='exact_schema5_atomic_output_cursor_v1' and m.get('runtime_host_grants_default')==[] and 'bind_host_stream_foreign_site' in m.get('gate_symbols',[]) and 'native_readonly_plan_ir_sha256' not in m,'E_PIN','stream plan receipt differs')
    elif readonly:
        need(m.get('native_readonly_plan_ir_sha256')==canonical_hash and m.get('strict_prepared_site_consumption') is True and
             m.get('schema5_readonly_input')=='exact_schema5_host_owned_readonly_cursor_v1' and m.get('runtime_host_grants_default')==[] and
             'bind_host_readonly_foreign_site' in m.get('gate_symbols',[]),'E_PIN','read-only native marker/strict gate receipt differs')
    else:need('native_readonly_plan_ir_sha256' not in m,'E_PIN','unexpected read-only native marker')
    elf_header(machine,1)
    need(kit.get('link_tail')==['-ldl'],'E_ENGINE','exact native resource link tail required')
    linker=[kit['compiler'],*kit['flags'],'-o',exe,root/kit['driver'],obj,
            *[root/f for f in kit['runtime_objects']],root/kit['archive'],*kit['link_tail']]
    need(shutil.disk_usage(work).free>=MIN_FREE+2*1024**2,'E_RESOURCE','insufficient reserve for exact shared link')
    trace,stderr=call(linker,work,'E_LINK')
    # Verify actual linker input trace: exact local object order with no
    # unexpected system input; same existing archive, never system libz.
    expected=[(root/kit['driver']).resolve(),obj.resolve(),*[ (root/f).resolve() for f in kit['runtime_objects']],(root/kit['archive']).resolve()]
    found=[];systems=set()
    for line in trace.decode().splitlines():
        path=Path(line.strip())
        if path.resolve() in expected:found.append(path.resolve())
        else:
            need(str(path) in kit['system_link_inputs'],'E_ENGINE','unlocked actual system linker input: '+str(path))
            systems.add(str(path))
    need(found==expected and systems==set(kit['system_link_inputs']),'E_PIN','actual native link input order/set differs')
    binary=exe.read_bytes();verify_pie(binary)
    need(verify_kit(root)==kit and file_sha(core)==core_hash and file_sha(irfile)==raw_hash and
         file_sha(obj)==m['object_sha256'] and file_sha(canonical_file)==canonical_hash,
         'E_PIN','checked/native dependencies changed during link')
    need(shutil.disk_usage(work).free>=MIN_FREE,'E_RESOURCE','link would cross reserved workspace floor')
    v5async=ir['schema']==5 and any(f['effect_mask']&(2|4|256) for f in ir['functions'])
    return binary,{'schema':'bind-shared-direct-link-v1','artifact_kind':'ELF64_ET_DYN_PIE',
       'runtime_kit_sha256':KIT_SHA,'core_sha256':core_hash,'checked_ir_raw_sha256':raw_hash,
       'embedded_checked_ir_sha256':canonical_hash,'input_object_sha256':m['object_sha256'],
       'native_manifest':m,'executable_sha256':digest(binary),'actual_independent_check':actual,
       'checked_wire_schema':ir['schema'],
       'constraint_relation_scope':('actual guarded transaction snapshot/commit semantics, not independent business approval'
                                     if ir['schema']==5 and ir.get('atomic_regions') else
                                     'ordinary checked runtime guard semantics, not independent business approval'),
       'constraint_relation_count':len(ir.get('constraints',[])),
       'native_admission':'fixed driver mints opaque v5 token only via actual independent loader and canonical digest' if ir['schema']==5 else 'exact independently loaded schema1 Program native table',
       'link_command':[str(x)for x in linker],'actual_link_input_trace':trace.decode().splitlines(),
       'link_stderr':stderr.decode(errors='replace'),'link_flags':kit['flags'],
       'linked_runtime_object_sha256':{p:kit['files'][p]for p in kit['runtime_objects']},
       'driver_sha256':kit['files'][kit['driver']],'static_archive_sha256':kit['files'][kit['archive']],
       'runtime_abi':{'arguments':'named JSON --args / --args-file','stdout':'typed JSON core receipt',
          **({'managed_width':{'exact_plan_ir_sha256':canonical_hash,'shared_kernel':'shared_checked_integer_kernel_v1',
                               'value':'canonical typed hex, legacy i64 unchanged','strict_prepared_site_consumption':True,
                               'direct_scalar_alu':False,'external_abi_width':False}} if width else {}),
          'limits':'invocation --budget positive i64, --max-frames 1..65536',
          'host_grants':('explicit --allow-host sqlite-snapshot-session and immutable input / exclusive new output as appropriate; composed source separately requires --allow-host stdlib-http-loopback-sequential and all endpoint/time/byte/count limits; default deny' if loopback else 'explicit --allow-host stdlib-writeonly or stdlib-stream with authorized output; atomic exclusive publication on concrete Ok' if stream else 'explicit --allow-host stdlib-readonly --stdlib-input FILE; no output; default deny' if readonly else 'explicit exact resource provider builtin-c or sqlite-memory; default deny; no automatic managed GC' if resources else ('no external grants in schema5 scheduler/guarded state' if ir['schema']==5 and (v5async or ir.get('atomic_regions')) else 'explicit invocation --allow-host builtin-c / zlib-*; default deny')),
          'owned_managed_gc':{'eligible':not ir['imports'] and not any(f['effect_mask']&64 for f in ir['functions']),
             'policy':'owned_managed_pressure_gc_v1','trusted_runtime_limit':'--heap-objects N, no foreign host grants',
             'shared_or_external_heap_auto':False,'resource_auto_cleanup':False},
          'revision':'invocation label not store authority; ProgramPin is build manifest',
          'typed_map':'concrete declared Map input is plain JSON entries; output typed inspection {type,entries}; Any raw object is Record',
          'scheduler_or_trace':not readonly,'trace':ir['schema']==5 and not readonly,
          'trace_profile':('exact_verified_shared_gate_actual_flow_v1' if ir['schema']==5 and not readonly else None),
          'scheduler':{'supported':ir['schema']==1 or bool(ir.get('atomic_regions')) or v5async,'required':m.get('scheduler_required') is True,
             'mode':'actual_shared_virtual_scheduler',
             'invocation':'explicit --scheduler or scheduler invocation options; guarded state v5 uses local --cells JSON; ordinary v5 has no external grants',
             **({'guarded_state_only':not v5async,'shared_cells_atomic_commit':True,'callbacks':False}
                if ir.get('atomic_regions') else {'shared_cells_atomic_commit_callbacks':False}),
             **({'schema5_scheduler_local_authority':True,'strict_prepared_site_consumption':True,'native_plan_ir_sha256':canonical_hash,'external_grants':False}
                if v5async else {})},
          'interpreter_fallback':False,
          'build_time_grants':[]}}
