"""Public C declaration inspection, not FFI admission or execution."""
import hashlib,json,os,stat,subprocess,sys,tempfile
from pathlib import Path
import language_translation
H=Path(__file__).resolve().parent
COMPONENT=H.parent/'bind-c-data-pointer-types-v129/declare.py'
COMPONENT_SHA='753cbacb1e3166f0ba269f26031f28fdecc9861ff06c7295954aa387a66159c1'
MAX_SOURCE=512*1024
MAX_DESCRIPTOR=16*1024*1024
def register(subs):
    q=subs.add_parser('inspect-c-declaration',help='inspect preprocessed C function/function-pointer and bounded data-pointer declarations using pinned C AST; never calls C or grants FFI')
    q.add_argument('--source',type=Path,required=True)
    q.add_argument('--namespace',required=True,help='stable external library namespace, declaration identity only')
    q.add_argument('--abi',choices=('lp64-signed-char','lp64-unsigned-char'),required=True)
    q.add_argument('--expect-input-sha256',help='optional exact raw declaration input SHA256')
    q.add_argument('--output','-o',type=Path,help='new descriptor JSON (optional; stdout always returns descriptor)')
def sha(b):return hashlib.sha256(b).hexdigest()
def bounded(p,cap,need):
    fd=os.open(p,os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC|os.O_NOFOLLOW)
    try:
        st=os.fstat(fd);need(stat.S_ISREG(st.st_mode) and st.st_size<=cap,'E_RESOURCE','bounded regular declaration file required')
        with os.fdopen(fd,'rb',closefd=False) as f:b=f.read(cap+1)
        need(len(b)<=cap,'E_RESOURCE','declared byte limit exceeded')
        return b
    finally:os.close(fd)
# Execute the exact existing declarator semantic map in an isolated Python child.
# The checked in vendor is its only pycparser. Input and output are local copies,
# and the child is resource-bounded even for pathological repeated typedefs.
CHILD=r"""
import pathlib,resource,runpy,sys
resource.setrlimit(resource.RLIMIT_AS,(256*1024*1024,256*1024*1024))
resource.setrlimit(resource.RLIMIT_CPU,(15,16))
resource.setrlimit(resource.RLIMIT_FSIZE,(16*1024*1024,16*1024*1024))
vendor=pathlib.Path(sys.argv[1]).resolve()
path=pathlib.Path(sys.argv[2]).resolve()
sys.path.insert(0,str(vendor))
import pycparser
if not pathlib.Path(pycparser.__file__).resolve().is_relative_to(vendor):
    raise RuntimeError("pinned bundled C AST parser path differs")
sys.argv=[str(path),*sys.argv[3:]]
runpy.run_path(str(path),run_name="__main__")
"""
def invoke(args,*,parse,canon,publish_files,need):
    need(COMPONENT.is_file() and sha(COMPONENT.read_bytes())==COMPONENT_SHA,'E_ENGINE','exact C declaration semantic component differs')
    language_translation.load_c_vendor(parse)
    raw=bounded(args.source,MAX_SOURCE,need);digest=sha(raw)
    need(args.expect_input_sha256 is None or args.expect_input_sha256==digest,'E_PIN','C declaration input hash differs')
    out=args.output.absolute() if args.output else None
    if out:need(not os.path.lexists(out) and out.parent.is_dir(),'E_OUTPUT','new output file required')
    with tempfile.TemporaryDirectory(prefix='bind-c-declaration-') as td:
        src=Path(td)/'source.c';src.write_bytes(raw);desc=Path(td)/'descriptor.json'
        command=[sys.executable,'-I','-B','-c',CHILD,str(H/'vendor'),str(COMPONENT),
                 '--source',str(src),'--namespace',args.namespace,'--abi',args.abi,'--output',str(desc)]
        try:r=subprocess.run(command,capture_output=True,text=True,timeout=20)
        except subprocess.TimeoutExpired:return {'ok':False,'code':'E_RESOURCE','error':'C declaration mapping exceeded time bound','published':False},1
        try:receipt=parse(r.stdout)
        except (ValueError,TypeError,RuntimeError):
            return {'ok':False,'code':'E_RESOURCE' if r.returncode<0 or 'MemoryError' in r.stderr or 'File too large' in r.stderr else 'E_ENGINE','error':'bounded declaration mapper failed','published':False},1
        if r.returncode!=0 or not receipt.get('ok'):
            return {'ok':False,'code':receipt.get('code','E_ENGINE'),'error':receipt.get('error','C declaration mapping refused'),'published':False},1
        data=bounded(desc,MAX_DESCRIPTOR,need);d=parse(data)
        need(sha(data)==receipt.get('descriptor_sha256') and digest==receipt.get('source_sha256')==d.get('source_sha256'),'E_PIN','declaration descriptor identity differs')
        need(d.get('schema') in ('bind-c-foreign-type-descriptor-v1','bind-c-foreign-type-descriptor-v2') and d.get('runtime_scope')=='declaration_only_never_load_call_or_register_callback' and d.get('parser_version')=='3.00','E_ENGINE','unexpected descriptor authority/parser')
        if d['schema']=='bind-c-foreign-type-descriptor-v2':
            need(isinstance(d.get('opaque_tags'),dict) and isinstance(d.get('data_reference_policy'),str) and d['data_reference_policy'].startswith('declaration-only foreign data reference;'),'E_ENGINE','exact declaration-only data-reference descriptor scope required')
        need(d.get('namespace')==args.namespace and d.get('abi',{}).get('id')==args.abi,'E_PIN','declaration namespace or ABI differs')
        need(sha(COMPONENT.read_bytes())==COMPONENT_SHA and sha(bounded(args.source,MAX_SOURCE,need))==digest,'E_PIN','declaration/component changed before publication')
        language_translation.load_c_vendor(parse)
        need(canon(d)+b'\n'==data,'E_PIN','canonical declaration descriptor differs')
        if out:
            publish_files([(out,data)])
            need(sha(out.read_bytes())==sha(data),'E_OUTPUT','published descriptor identity differs')
        result={'ok':True,'status':'inspected','descriptor':d,'source_sha256':digest,
                'descriptor_sha256':sha(data),'component_sha256':COMPONENT_SHA,
                'parser_source':'pinned_bundled_pycparser_3.00','execution_authority':'none',
                'published':bool(out),'display':[x['bind_display'] for group in ('functions','function_pointer_objects') for x in d[group].values()]}
        if out:result['output']=str(out)
        return result,0
