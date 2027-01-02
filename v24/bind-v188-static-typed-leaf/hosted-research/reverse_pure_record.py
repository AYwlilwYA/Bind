"""Research-only reverse projection from actual checked pure-record authority candidate."""
import pathlib,sys,json,hashlib,types,subprocess,os,stat
P=pathlib.Path;HOST=P(__file__).resolve().parent
def need(v,m):
    if not v:raise ValueError(m)
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def h(b):return hashlib.sha256(b).hexdigest()
def pin(p,d):
    need(p.is_file()and not p.is_symlink()and h(p.read_bytes())==d,'exact original/source pin differs: '+p.name)
def run(k,base,origin,new,out):
    k=k.resolve();base,origin,new=(p.absolute()for p in (base,origin,new))
    need(all(p.is_file()and not p.is_symlink()for p in (base,origin,new)),'regular detached sources and genuine research origin')
    need(not out.exists()and not out.is_symlink()and '..'not in out.parts and out.parent.is_dir(),'new external output required');out=out.absolute()
    for q in out.parents:
        st=q.lstat();need(stat.S_ISDIR(st.st_mode)and st.st_uid in (0,os.geteuid())and (not st.st_mode&0o022 or st.st_mode&stat.S_ISVTX),'unsafe output ancestor')
    out=out.resolve();need(all(out!=q and q not in out.parents for q in (base.parent.resolve(),origin.parent.resolve(),new.parent.resolve(),k)),'output inside source or original kit forbidden')
    raw={p:p.read_bytes()for p in (base,origin,new)};b,o,c=(json.loads(raw[p])for p in (base,origin,new))
    need(h(raw[origin])=='78b2a623f5818ea1c6ea2d36eb8b6930106677d5139ab4ed9ded3df077bc8359'and h(can(b))=='10adb071ead2f2e908ea758a5267c20aaf90c89073e47a89a91778125c92f166','only exact validated pure-record fixture origin admitted')
    need(h(can(c))=='607894ae350b68a9b76893e8c6badd71f71f15e15c61cd23fd1194d688bf7e1a','only the exact validated detached one-expression edit admitted')
    need(o['research_candidate']=='pure-signed-long-record'and o['formal_standard_registered'] is False and o['business_accepted']is False and o['standard_preflight']['program']['source_sha256']==h(can(b)),'exact prior pure record research candidate authority only')
    fs=o['struct']['fields'];need(fs and all(f['extent']==0 for f in fs),'pure signed-long scalar record only')
    for idx,f in enumerate(fs):
        r=o['actual_clang']['fields'][f['name']];need(r['field_id']==f['id']and r['canonical']=='long' and r['actual_offset_bits']==64*idx and r['actual_record_size_bytes']==8*len(fs) and r['actual_record_alignment_bytes']==8,'exact prior actual LP64 field identity and layout')
    cli=k/'bind-public-cli-release-v186-next';core=k/'bind-v37-flow-fix/bind-core-flow-fix'
    pin(cli/'direct_translation_candidate.py','1378c7c0149a4f1781533c9b468ab185611653cff2f4728b3a9b7745dd8dc769')
    pin(cli/'bind','8c11a275dcf11eaaeb93aabf6e61d23d53a8b77d8c2f37dc2ba6d1220d4ad01f');pin(core,'72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8')
    sys.path.insert(0,str(cli));import direct_translation_candidate as D
    bw,br,bl=D.decode(b);w,r,l=D.decode(c)
    need(h(can(bw))==o['wire_sha256']and can(br)==can(r)and can(bl)==can(l)and b['retired_fields']==c['retired_fields'],'exact original stable registry, field and label scope')
    def checked(src):
        q=subprocess.run([str(cli/'bind'),'check','--standard','bind-0.1','--source',str(src)],capture_output=True,timeout=60,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'});j=json.loads(q.stdout)
        need(q.returncode==0 and not q.stderr and j['ok']and not j['business_accepted'],'actual original standard checker refused');return j
    checked_new=checked(new);transport=can(D.checked_transport_for_target(c))
    need(h(transport)==checked_new['transport_source_sha256'],'exact checked original transport')
    def corecall(mode,bb):
        fd=os.memfd_create('record-reverse-check',0)
        try:
            os.write(fd,bb);os.lseek(fd,0,0);q=subprocess.run([str(core),mode,'/proc/self/fd/'+str(fd)],pass_fds=(fd,),capture_output=True,timeout=60);z=json.loads(q.stdout);need(q.returncode==0 and not q.stderr and z['ok'],'actual independent core check');return z
        finally:os.close(fd)
    tr=corecall('translate',transport);ir=can(tr['ir']);need(tr['independent_transport_verified']and h(ir)==checked_new['core']['checked_ir_sha256']==tr['checked_ir_sha256'],'same actual independent checked IR')
    need(corecall('check-ir',ir)['checked_ir_sha256']==h(ir),'actual exactly checked IR')
    p=HOST/'c_pure_record.py';pin(p,'7237dd67a8f7c4b7286f7651439d9b29d9f1fc0d14823ec38db03d3b7c05919f');m=types.ModuleType('pure_record_exact');m.__file__=str(p);exec(compile(p.read_bytes(),str(p),'exec'),m.__dict__);E=m.load(k)
    files,manifest=E.Emit(w,o).emit()
    need(all(P(n).name==n and n.endswith(('.h','.c'))for n in files),'exact closed derived C names')
    out.mkdir(mode=0o700)
    for n,z in files.items():
        with (out/n).open('xb')as q:q.write(z)
    p=out/'project.json';p.write_bytes(can(manifest))
    # Genuine compiler and libclang reimport of generated C, never reads original C bodies.
    again,oo=E.ingest(p,o['prefix'],o['version'])
    need(can(again)==can(w)and E.identity(oo)==E.identity(o),'actual C reimport must preserve edited wire and original exact field/function identities')
    restored=D.restore_with_registry(again,r,l,c['retired_fields'],c)
    need(can(restored)==can(c),'actual reimport canonical detached standard must equal current graph')
    ar=can(D.checked_transport_for_target(restored));need(ar==transport and h(can(corecall('translate',ar)['ir']))==h(ir),'actual reimport independent checked IR differs')
    need(all(p.read_bytes()==rr for p,rr in raw.items()),'original input changed')
    result={'scope':'research detached pure record C projection; not official reverse or accepted business','business_accepted':False,'formal_standard_registered':False,'base_sha256':h(can(b)),'new_standard_sha256':h(can(c)),'checked_ir_sha256':h(ir),'actual_C_reimport_wire_exact':True,'actual_C_reimport_canonical_exact':True,'actual_field_function_identity_exact':True,'actual_C_members':{n:h(z)for n,z in files.items()},'actual_reimport_compiler':oo['compiler'],'actual_clang_fields':oo['actual_clang']['fields']}
    (out/'research-receipt.json').write_bytes(can(result));return result
if __name__=='__main__':
    try:
        need(len(sys.argv)==6,'usage: EXACT_KIT BASE_STANDARD RESEARCH_ORIGIN DETACHED_NEW_STANDARD NEW_EXTERNAL_C_DIR')
        print(json.dumps(run(*map(P,sys.argv[1:])),sort_keys=True))
    except Exception as e:
        print(json.dumps({'ok':False,'error':str(e),'published':False,'scope':'research pure-record reverse only; any failed local artifacts retained'},sort_keys=True));sys.exit(1)
