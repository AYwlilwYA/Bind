"""Exactly checked entry-closure scalar/byte-memory projection. No unchecked drop of reachable authority."""
import pathlib,sys,json,tempfile,hashlib,importlib.util
# Use the exact preceding closed ordinary bundle resolver. No modification to its old C scalar target guard.
from memory_ssa import need,can,sha

def resolve_module(root):
 q=pathlib.Path(__file__).resolve().parent/'scalar-dependency/derive_c.py';b=q.read_bytes();need(sha(b)=='188aae338de2b7265bf484c49e1468472b2eda069882a9c1facfef8d931441ef','exact existing scalar flatten proof component required');sys.path.insert(0,str(q.parent));spec=importlib.util.spec_from_file_location('_bind_previous_flatten_proof',q);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def project(source,out,core,root):
 m=resolve_module(root);need(not out.exists()and not out.is_symlink()and out.parent.is_dir(),'new derived memory projection only');raw=source.read_bytes();g=json.loads(raw);need(raw==can(g),'canonical current source snapshot required');f=m.convert(g);a,ja=m.checked(core,source);reachable={x['id']for x in ja['ir']['functions']};need(f['entry']in reachable and reachable<=set(f['defs']),'actual checked entry closure missing');omitted=sorted(set(f['defs'])-reachable);f['defs']={k:v for k,v in f['defs'].items()if k in reachable};fb=can(f)
 with tempfile.TemporaryDirectory(prefix='bind-byte-memory-flat-',dir='/tmp')as td:
  p=pathlib.Path(td)/'projection.json';p.write_bytes(fb);b,jb=m.checked(core,p);need(a==b,'independently admitted full checked wire differs from current entry closure projection');need(source.read_bytes()==raw,'current source changed before projection publication')
 with out.open('xb')as f0:f0.write(fb)
 return {'exact_independently_checked_ir_equal':True,'original_source_sha256':sha(raw),'flat_source_sha256':sha(fb),'checked_ir_sha256':sha(a),'verified_entry_reachable_ids':sorted(reachable),'unreachable_not_in_checked_entry_not_emitted':omitted,'authority':'derived entry executable only; original bundle remains whole authority'}
if __name__=='__main__':
 print(json.dumps(project(*map(pathlib.Path,sys.argv[1:])),sort_keys=True))
