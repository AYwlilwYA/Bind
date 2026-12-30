"""Explicit detached Bind 0.1 concrete closed Float interpreter.
No accepted workspace, business policy, authority mutation or native target.
The single canonical source remains authority; lowering is ephemeral.
"""
from pathlib import Path
import os,stat,json,subprocess,tempfile
CORE_SHA='e264308532870509c1dca45812665499ff6454ca5164017105428b3ddef65a5d'
CORE_REL=Path('bind-v110-generic-callable-interpreted-candidate/bind-core')
READER_SHA='0ce888cb472e44e635f11daef06c51e6155770ddd817e0c4b65f15fdc7928a9f'
SOURCE_SHA='e0f0cd52db220a15b2c09151f77df72ae6ed40f573e5ef727755df0b81836b35'
MAX=1024*1024
STANDARD='bind-0.1'
SCOPE='detached_independently_checked_float_concrete_rank1_generic_callable'
ALLOWED={'command','standard','source','core','core_sha256','core_explicit','args','args_file','mode','budget'}
EMPTY_FLAGS={'role_control','historical','scheduler','refine_roles'}
def chosen(args):
    return getattr(args,'standard',None)==STANDARD and getattr(args,'core_sha256',None)==CORE_SHA and args.command in ('check','run')
def invoke(args,*,root,read_json,rawsha,sha,canon,file_pin,get_flat_project,need):
    need(chosen(args) and getattr(args,'core_explicit',False) and args.source is not None,
         'E_INPUT','explicit installed concrete closed Float core and detached canonical source only')
    for k,v in vars(args).items():
        if k in ALLOWED:continue
        need(v is None or (k in EMPTY_FLAGS and v is False) or (k=='allow_host' and v==[]),
             'E_INPUT','closed Float detached source excludes '+k)
    need(args.command=='run' or all(getattr(args,k,None)is None for k in ('args','args_file','budget')),
         'E_INPUT','check is read-only')
    need(getattr(args,'mode','interpreted')=='interpreted','E_TARGET_UNSUPPORTED','closed Float candidate only interpreted')
    core=(Path(root)/CORE_REL).resolve()
    need(Path(args.core).resolve()==core and core.is_relative_to(Path(root).resolve()) and core.is_file()
         and os.access(core,os.X_OK) and rawsha(core)==CORE_SHA,'E_ENGINE','exact installed closed Float candidate core required')
    base=core.parent;reader=base/'checked-generic-callable-float-precise'
    def verified_install():
        sm=base/'SOURCE.sha256'
        need(sm.is_file() and rawsha(sm)==SOURCE_SHA and reader.is_file() and rawsha(reader)==READER_SHA and os.access(reader,os.X_OK),'E_ENGINE','exact generic data source/proof reader')
        for line in sm.read_text().splitlines():
            digest,rel=line.split('  ',1);p=base/rel
            need(p.is_file() and p.resolve().is_relative_to(base) and rawsha(p)==digest,'E_ENGINE','exact generic data compiler source')
    verified_install()
    def same():
        need(rawsha(args.source)==digest and rawsha(core)==CORE_SHA,'E_STALE','canonical source or exact closed Float core changed')
    st=args.source.stat()
    need(stat.S_ISREG(st.st_mode) and st.st_size<=8*MAX,'E_RESOURCE','bounded canonical ordinary source required')
    digest=rawsha(args.source);s=read_json(args.source);same()
    import standard_entry
    need(standard_entry.source_implementation(s,need)==standard_entry.DIRECT_LARGE
         and s.get('types')=={} and s.get('role_scope')==[] and not s.get('constraints'),
         'E_SCOPE','exact role-free canonical direct Bind 0.1 source only')
    get_flat_project(standard_entry.DIRECT_LARGE)
    import standard_direct_large as direct
    from typed_bundle_profile import eligibility
    w,_,_=direct.wire_from_direct(s);orig,defs=direct.up.views(w);direct.up.locs(w,orig,defs)
    transport=direct.up.lower(w);entry,origins=eligibility(transport)
    tsha=sha(transport);need(len(canon(transport))<=MAX,'E_RESOURCE','bounded derived source transport')
    def call(op,data,argv=()):
        with tempfile.TemporaryDirectory(prefix='bind-standard-closed-float-') as tmp:
            p=Path(tmp)/'input.json';p.write_bytes(canon(data));is_ir=op in ('check-ir','run-ir')
            cmd=[str(core),op,str(p),'--expect-'+('ir'if is_ir else'source')+'-sha',sha(data),'--revision','1',*argv]
            try:z=subprocess.run(cmd,capture_output=True,timeout=120)
            except subprocess.TimeoutExpired:need(False,'E_RESOURCE','exact closed Float core deadline')
            need(len(z.stdout)<=8*MAX,'E_RESOURCE','bounded actual closed Float receipt')
            x=json.loads(z.stdout);same()
            need(type(x)is dict and type(x.get('ok'))is bool and x['ok']==(z.returncode==0) and x.get('revision')==1,
                 'E_ENGINE','actual closed Float receipt/status/revision')
            if not x['ok']:need(False,x.get('code','E_TYPE'),x.get('message','actual closed Float refused'))
            need(x.get('source_sha256'if not is_ir else'input_raw_sha256')==sha(data)
                 and x.get('independent_transport_verified')is True and x.get('checked_ir_serializable')is True,
                 'E_PIN','actual closed Float independent source/IR identity')
            return x
    ck=call('check',transport);tr=call('translate',transport);ir=tr['ir'];ih=sha(ir)
    need(set(ir)=={'schema','source_schema','functions','imports','constraints','atomic_regions','entry'} and ir['schema']==5 and ir['source_schema']==1
         and ir['imports']==ir['constraints']==ir['atomic_regions']==[] and len(canon(ir))<=MAX
         and 0<len(ir['functions'])<=64 and sum(len(f['code'])for f in ir['functions'])<=4096,
         'E_SCOPE','actual bounded independently checked closed Float schema5')
    need(ir['functions'][ir['entry']]['id']==entry==ck['entry']==tr['entry'] and ck['checked_ir_sha256']==tr['checked_ir_sha256']==ih
         and ck['effect_mask']==129 and ck['requires_atomic'] is False and ck['may_pause'] is True
         and all(f['id'] in origins and (not f['type_params'] or (f['index']!=ir['entry'] and f['effect_mask'] in (0,128))) and f['exits']==['value'] and not f['requires_atomic'] and not f['effect_mask']&~129 for f in ir['functions']),
         'E_SCOPE','only independently checked closed Float concrete rank1 generic callable helper, no host or fallback')
    ic=call('check-ir',ir)
    need(ic['entry']==entry and ic['effect_mask']==129 and ic['checked_ir_sha256']==ic['checked_ir_raw_sha256']==ih,
         'E_PIN','exact actual independent IR result')
    with tempfile.TemporaryDirectory(prefix='bind-generic-data-seed-proof-') as td:
        ip=Path(td)/'ir.json';ip.write_bytes(canon(ir))
        z=subprocess.run([str(reader),str(ip),ih],capture_output=True,timeout=120)
        need(z.returncode==0 and len(z.stdout)<=MAX,'E_GATE','independent generic data seed reader refused')
        proof=json.loads(z.stdout)
    need(proof.get('checked_ir_sha256')==proof.get('checked_ir_raw_sha256')==ih and proof.get('status')=='COMPLETE_STATIC_SEEDS'
         and proof.get('generic_call_sites',0)>0 and proof.get('complete_positive_sites')==proof.get('generic_call_sites')
         and proof.get('unknown_sites')==0 and proof.get('approval_granted') is False and proof.get('activation_types_observed') is False,
         'E_GATE','exact independently checked concrete seed proof required')
    # Reader precisely reconstructs supported straight-line direct creation
    # provenance on the verified Program; unsupported caller flow refuses.
    rows=proof.get('proof_rows',[])
    need(proof.get('schema')=='bind.checked-closed-float-generic-callable-seed-proof-v1'
         and proof.get('precise_direct_creation_projection')=='supported_straight_line_only'
         and len(rows)==proof['complete_positive_sites']
         and any(type(r.get('precise_callable_instance')) is dict for r in rows),
         'E_GATE','precise higher-order creation projection required')
    for r in rows:
        instance=r.get('precise_callable_instance')
        if instance is not None:
            need(type(instance) is dict and instance.get('runtime_activation_observed') is False
                 and instance.get('resolved_callable_signature')==instance.get('actual_creation_remaining_signature')
                 and type(instance.get('creation_pc')) is int and instance['creation_pc']<r['pc'],
                 'E_GATE','exact static generic callable instance')
    out={'ok':True,'status':'standard_source_checked_not_business_accepted','standard':{'standard_id':STANDARD,'scope':SCOPE,'authority':'detached_canonical_source','authorization_granted':False,'automatic_migration':False},
         'program':file_pin(s),'transport_program':file_pin(transport),'transport_source_sha256':tsha,'engine':{'sha256':CORE_SHA},
         'core':ck,'actual_independent_ir':ic,'business_accepted':False,'workspace_created':False,'native_admitted':False,'checked_generic_callable_proof':proof}
    if args.command=='run':
        budget=args.budget if args.budget is not None else 15000000
        need(type(budget)is int and 0<budget<=15000000,'E_RESOURCE','bounded closed Float fuel')
        if args.args_file is not None:
            st=args.args_file.stat();need(stat.S_ISREG(st.st_mode)and st.st_size<=MAX,'E_RESOURCE','bounded args file')
            digest_args=rawsha(args.args_file);payload=read_json(args.args_file)
            need(rawsha(args.args_file)==digest_args,'E_STALE','argument file changed')
        else:
            raw=args.args if args.args is not None else '{}';need(len(raw.encode())<=MAX,'E_RESOURCE','bounded raw args')
            from library_lock import parse
            payload=parse(raw)
        raw=canon(payload);need(len(raw)<=MAX,'E_RESOURCE','bounded canonical args')
        with tempfile.TemporaryDirectory(prefix='bind-standard-closed-float-args-') as tmp:
            ap=Path(tmp)/'args.json';ap.write_bytes(raw)
            flags=('--args-file',str(ap),'--budget',str(budget))
            a=call('run',transport,flags);b=call('run-ir',ir,flags)
        for x in (a,b):
            need(x.get('status')=='returned' and x.get('mode')=='interpreted' and x.get('closed_float_plan')=='sealed_independent_concrete_local_v1'
                 and x.get('entry')==entry and x.get('checked_ir_sha256')==ih and x.get('effect_mask')==129 and x.get('native_regions')==0
                 and x.get('managed_gc',{}).get('limit')==65536 and x.get('host_admission',{}).get('profiles')==[]
                 and x.get('host_admission',{}).get('default_deny')is True,
                 'E_GATE','sealed interpreted result and fixed independent scope')
        need(all(a.get(k)==b.get(k)for k in ('value','steps','peak_frames','reason','managed_gc')),
             'E_GATE','actual source and independent IR execution disagree')
        out.update(status='standard_source_executed_not_business_accepted',core=a,actual_independent_ir=b,actual_independent_check=ic)
    same();verified_install()
    return out,0
