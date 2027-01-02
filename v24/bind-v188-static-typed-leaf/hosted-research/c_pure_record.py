"""Research-only scalar-field record extension to exact current C embedded-array adapter."""
import pathlib,sys,hashlib,types,json,subprocess,os,stat
P=pathlib.Path
PINS={'embedded_c_adapter.py':'1b7ee54c99faf4159aed3924c7eaff484ac5684dcd660a188455f0d29323e541','embedded_c_bridge.py':'bf0a2569e30b47e9b7d9942dbc70530dacef622782cd173397c729d43475d654','embedded_c_clang.py':'9d7c688611fc102a7a92c830d440dff31a5234b163be7280f8c51139bc9bcd82','embedded_c_compiler.py':'43fcdd74c772a4603eff903c37f26d2cb50a69441aeef78e8cf2c3987cae0368','embedded_c_deps.py':'3b5fd10267b440dce62b99c18bc92e0081a5394e91c4efbe655b042abedec7c3','embedded_c_reverse.py':'01f890da6745814eba8128e976fee6c976614543485bc311a8fdf9be20b37669'}
def need(x,m):
    if not x:raise ValueError(m)
def pin(p,h):
    need(p.is_file()and not p.is_symlink()and hashlib.sha256(p.read_bytes()).hexdigest()==h,'exact original source pin differs: '+p.name)
def edit(s,a,b):
    need(s.count(a)==1,'exact original anchor differs');return s.replace(a,b)
def load(k):
    comp=k/'bind-c-embedded-array-v167'
    for n,h in PINS.items():pin(comp/n,h)
    need(not any(n[:-3]in sys.modules for n in PINS),'fresh isolated exact adapter')
    sys.path.insert(0,str(comp))
    def mod(name,source):
        p=comp/(name+'.py');m=types.ModuleType(name);m.__file__=str(p);sys.modules[name]=m;exec(compile(source,str(p),'exec'),m.__dict__)
    q=comp/'embedded_c_bridge.py';s=edit(q.read_text(),"need(any(f['extent']for f in fs),'E_SCOPE','actual embedded fixed array required')","need(all(f['extent']==0 for f in fs),'E_SCOPE','this candidate requires all scalar signed-long members')")
    mod('embedded_c_bridge',s)
    q=comp/'embedded_c_clang.py';s=q.read_text()
    a=" m,raw,files=source_set(path);header=m['header']['path'];"
    b=" field_offset=C.fn('clang_Cursor_getOffsetOfField',C.C.c_longlong,C.Cursor);alignment=C.fn('clang_Type_getAlignOf',C.C.c_longlong,C.Type)\n"+a
    s=edit(s,a,b)
    a="      row={'usr':C.text(C.usr(cursor)),'field_id':f['id'],'name':nm,'extent':f['extent'],'canonical':typ(ct)}"
    b="""      rtype=C.canonical(C.ctype(C.semantic_parent(cursor)))
      actual_offset=field_offset(cursor);actual_size=size(rtype);actual_align=alignment(rtype)
      need(actual_offset==64*list(field_ids).index(nm) and actual_size==8*len(field_ids) and actual_align==8,'E_ABI','actual LP64 plain long record layout differs')
      row={'usr':C.text(C.usr(cursor)),'field_id':f['id'],'name':nm,'extent':f['extent'],'canonical':typ(ct),'actual_offset_bits':actual_offset,'actual_record_size_bytes':actual_size,'actual_record_alignment_bytes':actual_align}"""
    s=edit(s,a,b);mod('embedded_c_clang',s)
    import embedded_c_adapter as E
    need(all(P(sys.modules[n[:-3]].__file__).resolve()==comp/n for n in PINS),'exact loaded adapter module identity')
    return E
def output(src,k,out):
    need(src.is_file()and not src.is_symlink()and not out.exists()and not out.is_symlink()and '..'not in out.parts and out.parent.is_dir(),'ordinary manifest and new external result required')
    out=out.absolute()
    for q in out.parents:
        st=q.lstat();need(stat.S_ISDIR(st.st_mode)and st.st_uid in(0,os.geteuid())and (not st.st_mode&0o022 or st.st_mode&stat.S_ISVTX),'unsafe output parent')
    out=out.resolve();need(all(out!=q and q not in out.parents for q in (src.parent.resolve(),k.resolve())),'result inside source or original kit forbidden')
    return out
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def run(k,src,prefix,version,out):
    k=k.resolve();out=output(src,k,out);E=load(k)
    before=E.source_set(src);wire,origin=E.ingest(src,prefix,version);need(E.source_set(src)==before,'original source set changed')
    cli=k/'bind-public-cli-release-v186-next'
    pin(cli/'direct_translation_candidate.py','1378c7c0149a4f1781533c9b468ab185611653cff2f4728b3a9b7745dd8dc769')
    pin(cli/'bind','8c11a275dcf11eaaeb93aabf6e61d23d53a8b77d8c2f37dc2ba6d1220d4ad01f')
    sys.path.insert(0,str(cli));import direct_translation_candidate as D
    s,r,w2,aliases=D.initial(wire);need(can(w2)==can(wire)and not aliases,'exact original direct constructor inverse')
    out.mkdir(mode=0o700);p=out/'standard.json';p.write_bytes(can(s))
    q=subprocess.run([str(cli/'bind'),'check','--standard','bind-0.1','--source',str(p)],capture_output=True,timeout=60,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
    (out/'check.stdout').write_bytes(q.stdout);(out/'check.stderr').write_bytes(q.stderr);need(q.returncode==0 and not q.stderr,'actual original standard checker refused; local partial retained')
    ck=json.loads(q.stdout);need(ck['ok']and ck['business_accepted']is False and ck['workspace_created']is False,'actual standard preflight only')
    origin.update({'research_candidate':'pure-signed-long-record','formal_standard_registered':False,'standard_preflight':ck,'business_accepted':False,'workspace_created':False})
    (out/'origin.json').write_bytes(can(origin));return origin
if __name__=='__main__':
    try:
        need(len(sys.argv)==6,'usage: KIT MANIFEST TARGET_PACKAGE TARGET_VERSION NEW_OUT')
        k,p,o=P(sys.argv[1]),P(sys.argv[2]),P(sys.argv[5]);print(json.dumps(run(k,p,sys.argv[3],sys.argv[4],o),sort_keys=True))
    except Exception as e:
        print(json.dumps({'ok':False,'error':str(e),'published':False,'scope':'research pure signed-long named record only'},sort_keys=True));sys.exit(1)
