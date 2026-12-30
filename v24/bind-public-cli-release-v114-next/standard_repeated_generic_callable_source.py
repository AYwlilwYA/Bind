"""Explicit Bind 0.1 detached concrete closed Float check/run/native.
One canonical source, no accepted authority/host/implicit core migration.
Native output requires actual source+independent IR+native validation input.
"""
from pathlib import Path
import hashlib,json,os,stat,subprocess,tempfile,types,re,shutil
CORE_SHA='6e0f4578d6f10eeb134a8a558a285ea9b12349079f43918f2758ebd7e376b59e'
REL=Path('bind-v112-repeated-generic-callable-native-candidate')
MANIFEST_SHA='0a46ae2c7b00e73647cdb3ef2536086b1ca768abc3acbe0552a5a6b779273565'
STANDARD='bind-0.1';MAX=1024*1024
SCOPE='detached_independently_checked_repeated_rank1_concrete_generic_callable_native_candidate'
ALLOWED={'command','standard','source','core','core_sha256','core_explicit','args','args_file','mode','budget',
         'target','emit','output','manifest','native_check_args_file'}
EMPTY_FLAGS={'role_control','historical','scheduler','refine_roles','single_image','native_resource_report'}
def chosen(args):
    return getattr(args,'standard',None)==STANDARD and getattr(args,'core_sha256',None)==CORE_SHA and args.command in ('check','run','compile')
def invoke(args,*,root,read_json,rawsha,sha,canon,file_pin,get_flat_project,need,publish_files):
    need(chosen(args)and args.core_explicit and args.source is not None,'E_INPUT','explicit installed closed Float native candidate and detached canonical source only')
    for k,v in vars(args).items():
        if k in ALLOWED:continue
        need(v is None or (k in EMPTY_FLAGS and v is False)or(k=='allow_host'and v==[]),'E_INPUT','detached closed Float excludes '+k)
    need(getattr(args,'mode','interpreted')=='interpreted','E_INPUT','use compile for native artifact; run remains sealed interpreted')
    need(args.command!='check' or all(getattr(args,k,None)is None for k in ('args','args_file','budget')),'E_INPUT','check is read-only')
    root=Path(root).resolve();base=root/REL;mp=base/'runtime-manifest.json'
    need(mp.is_file()and rawsha(mp)==MANIFEST_SHA,'E_ENGINE','exact closed Float native runtime manifest')
    manifest=read_json(mp)
    def verify_runtime():
        need(rawsha(mp)==MANIFEST_SHA and manifest['core_sha256']==CORE_SHA,'E_ENGINE','closed Float native manifest identity')
        for r,h in manifest['files'].items():
            p=root/r
            need(p.is_file()and p.resolve().is_relative_to(root)and rawsha(p)==h,'E_ENGINE','exact closed Float runtime file differs '+r)
        sm=base/'SOURCE.sha256';need(rawsha(sm)==manifest['source_manifest_sha256'],'E_ENGINE','exact compiler source manifest')
        for line in sm.read_text().splitlines():
            h,r=line.split('  ',1);p=base/r
            need(p.is_file()and p.resolve().is_relative_to(base)and rawsha(p)==h,'E_ENGINE','exact compiler source differs '+r)
    verify_runtime()
    # The independent verifier is also reconstructible from its own locked source.
    def verify_independent_source():
        independent=root/'bind-v112-repeated-generic-callable-verifier';sm=independent/'SOURCE.sha256'
        need(rawsha(sm)==manifest['independent_source_manifest_sha256'],'E_ENGINE','exact independent compiler source manifest')
        for line in sm.read_text().splitlines():
            h,r=line.split('  ',1);p=independent/r
            need(p.is_file()and p.resolve().is_relative_to(independent)and rawsha(p)==h,'E_ENGINE','exact independent compiler source differs '+r)
    verify_independent_source()
    core=(root/manifest['core']).resolve()
    need(Path(args.core).resolve()==core and rawsha(core)==CORE_SHA and os.access(core,os.X_OK),'E_ENGINE','exact installed D core path and identity')
    if args.command=='compile':
        need(args.target in ('amd64','x86_64') and args.emit=='executable' and args.native_check_args_file is not None,
             'E_INPUT','explicit native executable requires AMD64 target and --native-check-args-file')
        out=Path(args.output).absolute();side=Path(args.manifest).absolute()if args.manifest else Path(str(out)+'.manifest.json')
        need(out!=side and out.resolve()!=side.resolve()and not any(p.resolve().is_relative_to(root)for p in (out,side)),
             'E_OUTPUT','new distinct output paths outside immutable install required')
        need(all(p.parent.is_dir()and not os.path.lexists(p)for p in (out,side)),'E_OUTPUT','output exists or parent missing')
    else:need(not getattr(args,'native_check_args_file',None),'E_INPUT','native validation input only for explicit compile')
    st=args.source.stat();need(stat.S_ISREG(st.st_mode)and st.st_size<=8*MAX,'E_RESOURCE','bounded canonical source')
    digest=rawsha(args.source);source=read_json(args.source)
    def same():need(rawsha(args.source)==digest and rawsha(core)==CORE_SHA,'E_STALE','canonical source or exact D core changed')
    same()
    import standard_entry
    need(standard_entry.source_implementation(source,need)==standard_entry.DIRECT_LARGE and source.get('types')=={}
         and source.get('role_scope')==[] and not source.get('constraints'),'E_SCOPE','role-free canonical direct Bind 0.1 source only')
    get_flat_project(standard_entry.DIRECT_LARGE)
    import standard_direct_large as direct
    from typed_bundle_profile import eligibility
    wire,_,_=direct.wire_from_direct(source);orig,defs=direct.up.views(wire);direct.up.locs(wire,orig,defs)
    transport=direct.up.lower(wire);entry,origins=eligibility(transport);tsha=sha(transport)
    need(len(canon(transport))<=MAX,'E_RESOURCE','bounded derived source')
    def exec_json(cmd):
        try:z=subprocess.run(list(map(str,cmd)),capture_output=True,timeout=120)
        except subprocess.TimeoutExpired:need(False,'E_RESOURCE','exact closed Float execution deadline')
        need(len(z.stdout)<=8*MAX,'E_RESOURCE','bounded actual receipt');x=json.loads(z.stdout);same()
        need(type(x)is dict and type(x.get('ok'))is bool and x['ok']==(z.returncode==0) and x.get('revision')==1,'E_ENGINE','actual receipt status/revision')
        need(x['ok'],x.get('code','E_TYPE'),x.get('message','actual closed Float refused'))
        return x
    with tempfile.TemporaryDirectory(prefix='bind-standard-closed-float-native-') as td:
        w=Path(td)
        def call(op,data,extra=()):
            is_ir=op in ('check-ir','run-ir');p=w/('ir.json'if is_ir else'source.json');p.write_bytes(canon(data))
            x=exec_json([core,op,p,'--expect-'+('ir'if is_ir else'source')+'-sha',sha(data),'--revision','1',*extra])
            need(x.get('input_raw_sha256'if is_ir else'source_sha256')==sha(data)
                 and x.get('independent_transport_verified')is True and x.get('checked_ir_serializable')is True,
                 'E_PIN','actual exact independent source/IR identity')
            return x
        ck=call('check',transport);tr=call('translate',transport);ir=tr['ir'];ih=sha(ir);ic=call('check-ir',ir)
        need(set(ir)=={'schema','source_schema','functions','imports','constraints','atomic_regions','entry'} and ir['schema']==5 and ir['source_schema']==1
             and ir['imports']==ir['constraints']==ir['atomic_regions']==[] and len(canon(ir))<=MAX and 0<len(ir['functions'])<=64
             and sum(len(f['code'])for f in ir['functions'])<=4096,'E_SCOPE','bounded independently checked closed Float schema5')
        need(ir['functions'][ir['entry']]['id']==entry==ck['entry']==tr['entry']==ic['entry'] and
             ck['checked_ir_sha256']==tr['checked_ir_sha256']==ic['checked_ir_sha256']==ic['checked_ir_raw_sha256']==ih
             and ck['effect_mask']==ic['effect_mask']==129 and ck['requires_atomic'] is False and ck['may_pause'] is True
             and all(f['id'] in origins and (not f['type_params'] or (f['index']!=ir['entry'] and f['effect_mask'] in (0,128))) and f['exits']==['value'] and not f['requires_atomic'] and not f['effect_mask']&~129 for f in ir['functions']),
             'E_SCOPE','only independently checked local closed Float finite generic callable')
        reader=root/manifest['proof_reader']
        ip=w/'proof-input.json';ip.write_bytes(canon(ir))
        z=subprocess.run([str(reader),str(ip),ih],capture_output=True,timeout=120)
        need(z.returncode==0 and len(z.stdout)<=MAX,'E_GATE','independent generic data seed reader refused')
        proof=json.loads(z.stdout)
        need(proof.get('checked_ir_sha256')==proof.get('checked_ir_raw_sha256')==ih and proof.get('status')=='COMPLETE_STATIC_SEEDS'
             and proof.get('generic_call_sites',0)>0 and proof.get('complete_positive_sites')==proof.get('generic_call_sites')
             and proof.get('unknown_sites')==0 and proof.get('approval_granted') is False and proof.get('activation_types_observed') is False,
             'E_GATE','exact independently checked concrete seed proof required')
        rows=proof.get('proof_rows',[])
        need(proof.get('schema')=='bind.checked-closed-float-repeated-generic-callable-seed-proof-v1'
             and proof.get('precise_direct_creation_projection')=='supported_straight_line_only'
             and len(rows)==proof['complete_positive_sites']
             and any(type(r.get('precise_callable_instance')) is dict for r in rows),
             'E_GATE','precise higher-order creation projection required')
        for r in rows:
            instance=r.get('precise_callable_instance')
            if instance is not None:
                need(type(instance) is dict and instance.get('runtime_activation_observed') is False
                     and instance.get('resolved_callable_signature')==instance.get('actual_creation_remaining_signature')
                     and type(instance.get('creation_pc')) is int and instance['creation_pc']<r['pc']
                     and type(instance.get('invoke_pcs')) is list and 1<=len(instance['invoke_pcs'])<=16
                     and all(type(pc)is int and pc>=0 for pc in instance['invoke_pcs'])
                     and instance['invoke_pcs']==sorted(set(instance['invoke_pcs'])),
                     'E_GATE','exact static generic callable instance')
        response={'ok':True,'status':'standard_source_checked_not_business_accepted','standard':{'standard_id':STANDARD,'scope':SCOPE,'authority':'detached_canonical_source','authorization_granted':False,'automatic_migration':False},
                  'program':file_pin(source),'transport_program':file_pin(transport),'transport_source_sha256':tsha,'engine':{'sha256':CORE_SHA},
                  'core':ck,'actual_independent_ir':ic,'business_accepted':False,'workspace_created':False,'native_admitted':False,'checked_generic_callable_proof':proof}
        if args.command=='check':verify_runtime();verify_independent_source();same();return response,0
        selected=args.native_check_args_file if args.command=='compile'else args.args_file
        if selected is not None:
            st=selected.stat();need(stat.S_ISREG(st.st_mode)and st.st_size<=MAX,'E_RESOURCE','bounded explicit data file')
            ah=rawsha(selected);payload=read_json(selected);need(rawsha(selected)==ah,'E_STALE','argument file changed')
        else:
            raw=args.args if args.args is not None else '{}';need(len(raw.encode())<=MAX,'E_RESOURCE','bounded raw arguments')
            from library_lock import parse
            payload=parse(raw)
        data=canon(payload);need(len(data)<=MAX,'E_RESOURCE','bounded canonical arguments')
        ap=w/'validation-args.json';ap.write_bytes(data)
        budget=15000000 if args.command=='compile'or args.budget is None else args.budget
        need(type(budget)is int and 0<budget<=15000000,'E_RESOURCE','bounded validation fuel')
        flags=('--args-file',str(ap),'--budget',str(budget))
        a=call('run',transport,flags);b=call('run-ir',ir,flags)
        def valid(x,native):
            need(x.get('status')=='returned' and x.get('entry')==entry and x.get('checked_ir_sha256')==ih and x.get('effect_mask')==129
                 and x.get('closed_float_plan')=='sealed_independent_concrete_local_v1' and x.get('managed_gc',{}).get('limit')==65536
                 and x.get('host_admission',{}).get('profiles')==[] and x.get('host_admission',{}).get('default_deny')is True
                 and (x.get('native_regions',0)>0 if native else x.get('native_regions')==0),
                 'E_GATE','exact sealed source/IR/native bounded result')
            if native:need(x.get('mode')=='native_direct_shared_activation'and x.get('closed_float_native_plan')=='sealed_same_independent_concrete_local_native_v1','E_GATE','actual generated native continuation required')
            else:need(x.get('mode')=='interpreted','E_GATE','actual sealed interpreted result')
        valid(a,False);valid(b,False)
        same_fields=('value','steps','peak_frames','reason','managed_gc')
        need(all(a.get(k)==b.get(k)for k in same_fields),'E_GATE','source and independent IR differ')
        if args.command=='run':
            verify_runtime();verify_independent_source();same();response.update(status='standard_source_executed_not_business_accepted',core=a,actual_independent_ir=b,actual_independent_check=ic);return response,0
        # Native emission uses exact installed independent C compiler and
        # full checked source again. No callers supply raw IR or machine code.
        ep=root/manifest['emitter'];mod=types.ModuleType('_exact_closed_float_emit');mod.__file__=str(ep)
        exec(compile(ep.read_bytes(),str(ep),'exec'),mod.__dict__)
        raw,obj,gen=mod.generate(ir,transport,root/manifest['independent_core'],root)
        need(raw==canon(ir)and gen['checked_ir_sha256']==ih,'E_PIN','generated object exact source/independent IR identity')
        objp=w/'regions.o';objp.write_bytes(obj);exe=w/'program.elf'
        km=read_json(root/manifest['native_kit_manifest'])
        for p,q in (km['toolchain']|km['system_link_inputs']).items():
            need(str(Path(p).resolve())==q['resolved']and rawsha(p)==q['sha256'],'E_ENGINE','exact system native link input differs')
        driver=root/manifest['driver'];runtime=[root/p for p in manifest['runtime_objects']]
        need(shutil.disk_usage(w).free>=32*MAX,'E_RESOURCE','insufficient temporary native build space')
        cmd=[km['compiler'],*km['flags'],'-o',exe,driver,objp,*runtime,*km['link_tail']]
        z=subprocess.run(list(map(str,cmd)),capture_output=True,timeout=120)
        need(z.returncode==0,'E_LINK','actual fixed native link refused: '+z.stderr.decode(errors='replace')[-1000:])
        expected=[p.resolve()for p in [driver,objp,*runtime]];actual=[];systems=set()
        for line in z.stdout.decode().splitlines():
            p=Path(line.strip())
            if p.resolve()in expected:actual.append(p.resolve())
            else:
                need(str(p)in km['system_link_inputs'],'E_ENGINE','unlocked actual system link input');systems.add(str(p))
        need(actual==expected and systems==set(km['system_link_inputs']),'E_PIN','actual object/system link order differs')
        audit=_audit(objp,exe,gen,need,rawsha)
        native=exec_json([exe,*flags,'--revision','1']);valid(native,True)
        need(all(a.get(k)==native.get(k)for k in same_fields),'E_GATE','actual native validation input result/ticks/GC differs')
        data=exe.read_bytes();need(len(data)<=16*MAX and rawsha(exe)==audit['elf_sha256'],'E_PIN','actual native image changed after audit')
        verify_runtime();verify_independent_source();same()
        if selected is not None:need(rawsha(selected)==ah,'E_STALE','native validation argument file changed')
        need(out.resolve()!=side.resolve()and not any(p.resolve().is_relative_to(root)for p in (out,side)),'E_OUTPUT','output destination changed into install or duplicate path')
        receipt={'schema':'bind-detached-repeated-generic-callable-closed-float-native-executable-v1','standard_id':STANDARD,'source_sha256':sha(source),'transport_source_sha256':tsha,
                 'checked_ir_sha256':ih,'core_sha256':CORE_SHA,'runtime_manifest_sha256':MANIFEST_SHA,'target':'amd64','native_abi':'detached root/revision1 named exact typed args',
                 'executable_sha256':audit['elf_sha256'],'object_sha256':gen['object_sha256'],'actual_link_input_trace':z.stdout.decode().splitlines(),
                 'linked_audit':audit,'generated':gen,'validation_args_sha256':sha(payload),'actual_source':a,'actual_independent_ir':b,'actual_native':native,
                 'business_accepted':False,'workspace_created':False,'all_inputs_proved':False,'checked_generic_callable_proof':proof}
        publish_files([(out,data,0o755),(side,canon(receipt)+b'\n')])
        response.update(status='compiled_detached_native_not_business_accepted',native_admitted=True,output=str(out),manifest=str(side),artifact_sha256=audit['elf_sha256'],
                        actual_source=a,actual_independent_ir=b,actual_native=native)
        return response,0

def _audit(obj,exe,gen,need,rawsha):
    def read(cmd):return subprocess.check_output(cmd,text=True,timeout=30)
    names={x.split()[-1]for x in read(['nm','-u',str(obj)]).splitlines()}
    need(names==set(gen['gate_symbols'])and not names&{'bind_host_closure','bind_host_invoke','bind_host_foreign','bind_host_primitive'},'E_LINK','exact strict gate symbols')
    rel=read(['readelf','-Wr',str(obj)])
    need('R_X86_64_PLT32'in rel and all('R_X86_64_PLT32'in x for x in rel.splitlines()if ' R_X86_64_'in x),'E_LINK','exact managed gate relocations')
    syms=read(['nm','-S','--defined-only',str(exe)])
    sections=read(['readelf','-WS',str(exe)])
    row=next(x for x in sections.splitlines()if re.search(r'\s\.rodata\s+PROGBITS\s+',x))
    z=re.search(r'\.rodata\s+PROGBITS\s+([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+([0-9a-fA-F]+)',row)
    addr,off,size=map(lambda q:int(q,16),z.groups());image=exe.read_bytes()
    markers={}
    for name in ('bind_host_large_typed_plan_ir_sha256','bind_host_float_plan_ir_sha256','bind_host_closed_float_plan_ir_sha256','bind_host_width_plan_ir_sha256'):
        rows=[x for x in syms.splitlines()if x.split()[-1]==name]
        if name=='bind_host_width_plan_ir_sha256' and not gen['native_width_plan_ir_sha256']:
            need(not rows,'E_LINK','spurious width marker');continue
        need(len(rows)==1,'E_LINK','missing exact compiled marker')
        p,n,*_=rows[0].split();p=int(p,16);n=int(n,16)
        need(n==65 and addr<=p and p+n<=addr+size and image[off+p-addr:off+p-addr+n]==gen['checked_ir_sha256'].encode()+b'\0','E_LINK','exact readonly embedded checked IR marker differs')
        markers[name]=gen['checked_ir_sha256']
    stack=next(x for x in read(['readelf','-Wl',str(exe)]).splitlines()if 'GNU_STACK'in x)
    need('RWE'not in stack and ' RW 'in stack,'E_LINK','native executable stack forbidden')
    return {'elf_sha256':rawsha(exe),'gate_symbols':sorted(names),'markers':markers,'relocation_kind':'R_X86_64_PLT32','noexec_stack':stack.strip()}
