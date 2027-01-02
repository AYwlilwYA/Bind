"""Research-only mixed signed-long/signed-int record extension to exact current C embedded-array adapter."""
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
    q=comp/'embedded_c_bridge.py';s=q.read_text()
    s=edit(s,"def field_type(x):return 'i64' if x==0 else {'list':'i64'}", r"""I32={'kind':'int','bits':32,'signed':True}
def int32(n):
 return isinstance(n,A.TypeDecl)and not n.quals and isinstance(n.type,A.IdentifierType)and n.type.names in (['int'],['signed'],['signed','int'])
def literal32(n):
 q=n.expr if isinstance(n,A.UnaryOp)and n.op=='-'else n
 need(isinstance(q,A.Constant)and q.type=='int'and re.fullmatch(r'(?:0|[1-9]\d*)',q.value),'E_TYPE','explicit signed int decimal literal required')
 v=number(n);need(0<=int(q.value)<(1<<31)and -(1<<31)<=v<(1<<31),'E_TYPE','signed int literal token and value range required')
 return {'op':'const_int','type':I32,'bits_hex':format(v%(1<<32),'08x')}
def field_type(f):return I32 if f['scalar']=='int'else 'i64'""")
    s=edit(s,"field_type(f['extent'])","field_type(f)")
    s=edit(s,"else:need(long(d.type),'E_TYPE','long scalar or fixed long array only');ex=0","else:need(long(d.type)or int32(d.type),'E_TYPE','plain signed long or int field only');ex=0")
    s=edit(s,"'member':nm,'extent':ex}))[:24],'extent':ex}","'member':nm,'extent':ex,'scalar':'int'if int32(d.type)else'long'}))[:24],'extent':ex,'scalar':'int'if int32(d.type)else'long'}")
    s=edit(s,"need(any(f['extent']for f in fs),'E_SCOPE','actual embedded fixed array required')","need(all(f['extent']==0 for f in fs)and set(f['scalar']for f in fs)=={'long','int'},'E_SCOPE','mixed scalar long/int only, at least one of each')")
    s=edit(s,"q=n.expr if isinstance(n,A.UnaryOp)else n;need(q.type=='long int'and q.value[-1:]in ('l','L'),'E_TYPE','explicit signed-long scalar literal required; no C integer promotion guess');x,t=const(number(n)),'long'", """q=n.expr if isinstance(n,A.UnaryOp)else n
   if q.type=='int':x,t=literal32(n),'int'
   else:need(q.type=='long int'and q.value[-1:]in ('l','L'),'E_TYPE','explicit signed-long scalar literal required; no C integer promotion guess');x,t=const(number(n)),'long'""")
    s=edit(s,"if i is not None else x;t='long';self.fields.append","if i is not None else x;t=f['scalar'];self.fields.append")
    s=edit(s,"  elif isinstance(n,A.BinaryOp):", """  elif isinstance(n,A.Cast):
   need(isinstance(n.to_type,A.Typename)and long(n.to_type.type),'E_TYPE','only explicit int field widening to signed long')
   need(isinstance(n.expr,A.StructRef),'E_TYPE','only explicit signed int field read may widen')
   x,t={'op':'cast_int','to':'i64','mode':'checked','value':self.expr(n.expr,'int')},'long'
  elif isinstance(n,A.BinaryOp):""")
    s=edit(s,"self.write(n.lvalue,self.expr(n.rvalue))","self.write(n.lvalue,self.expr(n.rvalue,self.fld(n.lvalue)[2]['scalar']))")
    s=edit(s,"if j>=len(init):z=lst([const(0)for _ in range(fld['extent'])])if fld['extent']else const(0)","if j>=len(init):z={'op':'const_int','type':I32,'bits_hex':'00000000'} if fld['scalar']=='int'else const(0)")
    s=edit(s,"else:z=const(number(init[j]))","else:z=literal32(init[j])if fld['scalar']=='int'else const(number(init[j]))")
    mod('embedded_c_bridge',s)
    q=comp/'embedded_c_clang.py';s=q.read_text()
    a=" m,raw,files=source_set(path);header=m['header']['path'];"
    b=" field_offset=C.fn('clang_Cursor_getOffsetOfField',C.C.c_longlong,C.Cursor);alignment=C.fn('clang_Type_getAlignOf',C.C.c_longlong,C.Type)\n"+a
    s=edit(s,a,b)
    s=edit(s,"else:need(typ(ct)=='long'and size(ct)==8,'E_AST','official long scalar member')","else:need(typ(ct)==f['scalar']and size(ct)==(4 if f['scalar']=='int'else 8),'E_AST','official exact signed scalar field width')")
    a="      row={'usr':C.text(C.usr(cursor)),'field_id':f['id'],'name':nm,'extent':f['extent'],'canonical':typ(ct)}"
    b="""      rtype=C.canonical(C.ctype(C.semantic_parent(cursor)))
      actual_offset=field_offset(cursor);actual_size=size(rtype);actual_align=alignment(rtype)
      expected_offsets={};cursor_bytes=0;expected_align=0
      for name,ff in field_ids.items():
       width=4 if ff['scalar']=='int'else 8
       cursor_bytes=(cursor_bytes+width-1)//width*width;expected_offsets[name]=8*cursor_bytes;cursor_bytes+=width;expected_align=max(expected_align,width)
      expected_size=(cursor_bytes+expected_align-1)//expected_align*expected_align
      need(alignment(ct)==(4 if f['scalar']=='int'else 8) and actual_offset==expected_offsets[nm] and actual_size==expected_size and actual_align==expected_align,'E_ABI','actual mixed LP64 signed scalar record layout differs')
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
    origin.update({'research_candidate':'mixed-signed-long-int-record','formal_standard_registered':False,'standard_preflight':ck,'business_accepted':False,'workspace_created':False})
    (out/'origin.json').write_bytes(can(origin));return origin
if __name__=='__main__':
    try:
        need(len(sys.argv)==6,'usage: KIT MANIFEST TARGET_PACKAGE TARGET_VERSION NEW_OUT')
        k,p,o=P(sys.argv[1]),P(sys.argv[2]),P(sys.argv[5]);print(json.dumps(run(k,p,sys.argv[3],sys.argv[4],o),sort_keys=True))
    except Exception as e:
        print(json.dumps({'ok':False,'error':str(e),'published':False,'scope':'research mixed signed-long/signed-int record only (no reverse)'},sort_keys=True));sys.exit(1)
