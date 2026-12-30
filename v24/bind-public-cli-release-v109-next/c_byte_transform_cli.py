"""Public compatibility command; actual current kit/CLI only, no caller override."""
from pathlib import Path
import hashlib,sys,importlib.util
PINS={'translate.py':'a47b4c2a37bfe3bd6db83164eaae5f4a6cd976db180453587435f88be151e6b7','byte_transform.py':'b5ed3dadc82707e0a967733bfca2e2d36630ebe467bbb70cf7463b305a373544'}
def register(subs):
    p=subs.add_parser('c-byte-transform',help='bounded C11 byte-output transform to/from ordinary Bind 0.1',allow_abbrev=False)
    s=p.add_subparsers(dest='direction',required=True)
    for direction in ('import','export'):
        q=s.add_parser(direction,allow_abbrev=False)
        q.add_argument('--source',type=Path,required=True)
        q.add_argument('--output',type=Path,required=True)
        if direction=='import':
            q.add_argument('--contract',type=Path,required=True)
            q.add_argument('--package',required=True)
            q.add_argument('--version',required=True)
            q.set_defaults(origin=None,base=None,expect_origin_sha=None)
        else:
            q.add_argument('--base',type=Path,required=True)
            q.add_argument('--origin',type=Path,required=True)
            q.add_argument('--expect-origin-sha',required=True)
            q.set_defaults(contract=None,package=None,version=None)
def invoke(a,root,cli,need):
    component=root/'bind-v124-c-byte-transform'
    for name,h in PINS.items():
        path=component/name
        need(path.is_file() and not path.is_symlink() and hashlib.sha256(path.read_bytes()).hexdigest()==h,
             'E_ENGINE','exact C byte transform compatibility component differs: '+name)
    need('byte_transform' not in sys.modules and 'structured_switch' not in sys.modules and 'clang_meta' not in sys.modules,
         'E_ENGINE','fresh isolated external semantic frontend')
    # Never accept user-supplied root or CLI. Use active pinned public command.
    a.kit=root;a.cli=cli
    spec=importlib.util.spec_from_file_location('_bind_c_byte_transform_command',component/'translate.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    try:return m.run(a),0
    except (ValueError,OSError,KeyError,TypeError) as e:
        return {'ok':False,'code':getattr(e,'code','E_C_SCOPE'),'error':str(e),'published':False},1
