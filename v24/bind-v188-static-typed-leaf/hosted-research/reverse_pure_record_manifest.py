"""Reusable bounded pure record reverse, verify source manifest fresh; no caller origin."""
import pathlib,sys,json,hashlib,types,subprocess,os,stat,copy
P=pathlib.Path;HOST=P(__file__).resolve().parent
def need(v,m):
    if not v:raise ValueError(m)
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def h(b):return hashlib.sha256(b).hexdigest()
def pin(p,d):need(p.is_file()and not p.is_symlink()and h(p.read_bytes())==d,'exact original/source pin differs: '+p.name)
def ref(n):return {'op':'ref','id':n}
def const(v):return {'op':'const','value':v}
def prim(n,*a):return {'op':'prim','name':n,'args':list(a)}
def isprim(x,n,a):return isinstance(x,dict)and set(x)=={'op','name','args'}and x['op']=='prim'and x['name']==n and isinstance(x['args'],list)and len(x['args'])==a
def isref(x):return isinstance(x,dict)and set(x)=={'op','id'}and x['op']=='ref'
def isconst(x):return isinstance(x,dict)and set(x)=={'op','value'}and x['op']=='const'
def scalar(x,field_ids):
    if isref(x):return True # Original checker and Emit resolve exact typed scalar identity.
    if isconst(x):return type(x['value'])is int and -(1<<63)<x['value']<(1<<63)
    if any(isprim(x,n,2)for n in ('add','sub','mul')):return all(scalar(a,field_ids)for a in x['args'])
    if isprim(x,'get',2):
        a,k=x['args']
        return isconst(k)and isinstance(k['value'],str)and k['value']in field_ids and isprim(a,'get',2)and a['args'][0]==ref('_memory')and (isref(a['args'][1])or isconst(a['args'][1]))
    return False
def get(obj,path):
    for k in path:obj=obj[k]
    return obj
def select_delta(old,new,field_ids):
    def slots(body,path):
        for i,x in enumerate(body):
            p=path+[i]
            if x.get('op')=='activate'and x.get('mode')=='once':
                yield from slots(x['body'],p+['body']);yield from slots(x['else'],p+['else'])
            if x.get('op')!='bind'or x.get('target')!='_memory':continue
            v=x.get('value')
            if not isprim(v,'put',3)or v['args'][0]!=ref('_memory'):continue
            _,region,r=v['args']
            if not isinstance(r,dict)or r.get('op')!='record'or set(r.get('fields',{}))!=field_ids:continue
            unchanged=prim('get',ref('_memory'),region)
            changed=[k for k,val in r['fields'].items()if val!=prim('get',unchanged,const(k))]
            if len(changed)==1:yield p+['value','args',2,'fields',changed[0]]
    matches=[]
    for i,p in enumerate(old['packages']):
        for n,f in p['defs'].items():
            for path in slots(f['body'],['packages',i,'defs',n,'body']):
                try:new_expr=get(new,path)
                except (KeyError,IndexError,TypeError):continue
                if new_expr==get(old,path)or not scalar(new_expr,field_ids):continue
                candidate=copy.deepcopy(old);get(candidate,path[:-1])[path[-1]]=new_expr
                if can(candidate)==can(new):matches.append({'definition':p['id']+'@'+p['version']+'::'+n,'field_id':path[-1],'path':path,'old':get(old,path),'new':new_expr})
    need(len(matches)==1,'only one existing scalar named-field assignment expression may change; all other graph bytes must match')
    return matches[0]
def run(k,manifest,prefix,version,base,new,out,root=HOST):
    k=k.resolve();manifest,base,new=(p.absolute()for p in (manifest,base,new))
    need(all(p.is_file()and not p.is_symlink()for p in (manifest,base,new)),'regular explicit C manifest and detached standards required')
    need(not out.exists()and not out.is_symlink()and '..'not in out.parts and out.parent.is_dir(),'new external result required');out=out.absolute()
    for q in out.parents:
        st=q.lstat();need(stat.S_ISDIR(st.st_mode)and st.st_uid in (0,os.geteuid())and (not st.st_mode&0o022 or st.st_mode&stat.S_ISVTX),'unsafe output ancestor')
    out=out.resolve();need(all(out!=q and q not in out.parents for q in (manifest.parent.resolve(),base.parent.resolve(),new.parent.resolve(),k)),'result inside source or original kit forbidden')
    raw={p:p.read_bytes()for p in (manifest,base,new)};b,c=(json.loads(raw[p])for p in (base,new))
    p=root/'c_pure_record.py';pin(p,'7237dd67a8f7c4b7286f7651439d9b29d9f1fc0d14823ec38db03d3b7c05919f');m=types.ModuleType('exact_pure_record');m.__file__=str(p);exec(compile(p.read_bytes(),str(p),'exec'),m.__dict__);E=m.load(k)
    before=E.source_set(manifest);fresh,o=E.ingest(manifest,prefix,version);need(E.source_set(manifest)==before,'actual original source-set changed')
    fields=o['struct']['fields'];need(fields and all(f['extent']==0 for f in fields),'only pure signed-long fields')
    cli=k/'bind-public-cli-release-v186-next';core=k/'bind-v37-flow-fix/bind-core-flow-fix'
    pin(cli/'direct_translation_candidate.py','1378c7c0149a4f1781533c9b468ab185611653cff2f4728b3a9b7745dd8dc769')
    pin(cli/'bind','8c11a275dcf11eaaeb93aabf6e61d23d53a8b77d8c2f37dc2ba6d1220d4ad01f');pin(core,'72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8')
    sys.path.insert(0,str(cli));import direct_translation_candidate as D
    actual,registry,w2,aliases=D.initial(fresh);need(can(actual)==can(b)and can(w2)==can(fresh)and not aliases,'actual freshly compiled source manifest does not reproduce supplied base graph')
    bw,br,bl=D.decode(b);w,r,l=D.decode(c)
    need(can(br)==can(registry)==can(r)and can(bl)==can(l)and b['retired_fields']==c['retired_fields'],'stable registry/field/label scope changed')
    delta=select_delta(bw,w,{f['id']for f in fields})
    def check(src):
        q=subprocess.run([str(cli/'bind'),'check','--standard','bind-0.1','--source',str(src)],capture_output=True,timeout=60,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'});j=json.loads(q.stdout)
        need(q.returncode==0 and not q.stderr and j['ok']and not j['business_accepted'],'actual original standard checker refused');return j
    def corecall(mode,bb):
        fd=os.memfd_create('record-manifest-reverse',0)
        try:
            os.write(fd,bb);os.lseek(fd,0,0);q=subprocess.run([str(core),mode,'/proc/self/fd/'+str(fd)],pass_fds=(fd,),capture_output=True,timeout=60);z=json.loads(q.stdout);need(q.returncode==0 and not q.stderr and z['ok'],'actual independent core check');return z
        finally:os.close(fd)
    def check_transport(s,ck):
        t=can(D.checked_transport_for_target(s));need(h(t)==ck['transport_source_sha256'],'exact original checked transport')
        tr=corecall('translate',t);ir=can(tr['ir']);need(tr['independent_transport_verified']and h(ir)==ck['core']['checked_ir_sha256']==tr['checked_ir_sha256'],'actual independent IR differs')
        need(corecall('check-ir',ir)['checked_ir_sha256']==h(ir),'actual exactly checked IR');return t,ir
    bck=check(base);nck=check(new);_,old_ir=check_transport(b,bck);transport,ir=check_transport(c,nck)
    files,generated_manifest=E.Emit(w,o).emit() # use fresh checked source metadata, never original body
    need(all(P(n).name==n and n.endswith(('.h','.c'))for n in files),'exact closed derived C names')
    out.mkdir(mode=0o700)
    for n,z in files.items():
        with (out/n).open('xb')as q:q.write(z)
    p=out/'project.json';p.write_bytes(can(generated_manifest))
    again,oo=E.ingest(p,prefix,version)
    need(can(again)==can(w)and E.identity(oo)==E.identity(o),'actual generated C wire or field/function identity differs')
    restored=D.restore_with_registry(again,r,l,c['retired_fields'],c)
    need(can(restored)==can(c)and can(D.checked_transport_for_target(restored))==transport,'actual generated C canonical reimport differs')
    need(h(can(corecall('translate',transport)['ir']))==h(ir),'actual checked reimport IR differs')
    need(E.source_set(manifest)==before and all(p.read_bytes()==x for p,x in raw.items()),'original inputs changed')
    result={'scope':'research pure signed-long record explicit manifest revalidation and one existing scalar field expression edit','formal_standard_registered':False,'business_accepted':False,'original_manifest_sha256':h(raw[manifest]),'actual_original_compiler':o['compiler'],'actual_original_fields':o['actual_clang']['fields'],'base_sha256':h(can(b)),'base_ir_sha256':h(old_ir),'new_standard_sha256':h(can(c)),'new_ir_sha256':h(ir),'exact_single_field_expression_delta':delta,'actual_C_members':{n:h(z)for n,z in files.items()},'actual_C_reimport_wire_exact':True,'actual_C_reimport_canonical_exact':True,'actual_field_function_identity_exact':True,'actual_reimport_compiler':oo['compiler']}
    (out/'research-receipt.json').write_bytes(can(result));return result
if __name__=='__main__':
    try:
        need(len(sys.argv)==8,'usage: KIT MANIFEST PREFIX VERSION CHECKED_BASE DETACHED_NEW NEW_EXTERNAL_C_DIR')
        print(json.dumps(run(P(sys.argv[1]),P(sys.argv[2]),sys.argv[3],sys.argv[4],P(sys.argv[5]),P(sys.argv[6]),P(sys.argv[7])),sort_keys=True))
    except Exception as e:
        print(json.dumps({'ok':False,'error':str(e),'published':False,'scope':'research explicit manifest reverse only; any failed local artifacts retained'},sort_keys=True));sys.exit(1)
