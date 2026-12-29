"""Reuse exact native product Frame, now admitting fixed entry products.
The native internal ABI does not change. Only trusted process transport
supplies/consumes checked by-value record buffers."""
from pathlib import Path
import sys,argparse,subprocess,tempfile
H=Path(__file__).resolve().parents[1];R=H.parent
sys.path.insert(0,str(R/'bind-native-product-next/src'))
from direct_product import ProductFrame,Code,elf64,align,u32,rawsha,canon,sym,need,Reject,VERIFY
from product_io_plan import parse_plan
def build(raw,target):
 need(target=='x86_64','product native target AMD64 only')
 p,states,peaks,plans=parse_plan(raw)
 with tempfile.NamedTemporaryFile(dir=H/'evidence',suffix='.json')as f:
    f.write(raw);f.flush();r=subprocess.run([str(VERIFY),'check-ir',f.name],capture_output=True,timeout=30)
 need(r.returncode==0,'actual independent legacy checked IR rejected: '+r.stdout.decode(errors='replace')[:500])
 c=Code();entries=[];fs=p['functions']
 for f,st,peak,plan in zip(fs,states,peaks,plans):
    while len(c.b)%16:c.out('90')
    at=len(c.b);ProductFrame(c,f,fs,peak,plan).emit(st);entries.append((sym(f['id']),at,len(c.b)-at))
 text=c.finish();obj=elf64(text,entries,c.reloc)
 paths=[H/'src'/n for n in ('direct_product_io.py','product_io_plan.py')]+[R/'bind-native-product-next/src'/n for n in ('direct_product.py','product_plan.py')]+[R/'bind-native-recursive-next/src'/n for n in ('direct_recursive.py','recursive_plan.py','legacy_recursive_admission.py','mixed_recursive_admission.py')]+[R/'bind-native-mixed-next/src'/n for n in ('direct_mixed.py','mixed_admission.py','mixed_numeric.py')]+[R/'bind-native-scalar-next/src'/n for n in ('direct_typed.py','typed_admission.py','abi64.py')]+[R/'bind-machine-core-probe/src'/n for n in ('layout.py','typed32.py','x86_operands.py')]+[R/'bind-freestanding-i386-probe/src'/n for n in ('i386.py','x86_64.py')]+[VERIFY]
 return obj,{'schema':1,'target':'x86_64-direct-fixed-product-json','abi':'bind-amd64-private-fixed-product-v1',
    'ir_raw_sha256':rawsha(raw),'object_sha256':rawsha(obj),'producer_sources_sha256':{str(q.relative_to(R)):rawsha(q.read_bytes())for q in paths},
    'text_bytes':len(text),'relocations':len(c.reloc),'activation_layout':plans,
    'symbols':{f['id']:{'symbol':n,'ports':[p['id']for p in f['ports']],'types':[p['type']for p in f['ports']],'returns':f['returns'],'offset':at,'size':size}for f,(n,at,size)in zip(fs,entries)},'entry':fs[p['entry']]['id'],
    'scope':'private native product value ABI: internal by-value copies; external checked fixed JSON values via trusted launcher; R15 bounded activation context; no user-visible pointers'}
def main():
 a=argparse.ArgumentParser();a.add_argument('target');a.add_argument('ir',type=Path);a.add_argument('object',type=Path);a.add_argument('manifest',type=Path);q=a.parse_args()
 try:
    need(not q.object.exists()and not q.manifest.exists(),'refuse overwrite')
    obj,m=build(q.ir.read_bytes(),q.target)
    with q.object.open('xb')as f:f.write(obj)
    with q.manifest.open('x')as f:f.write(canon(m)+'\n')
    print(canon({'ok':True,**m}))
 except (Reject,ValueError,TypeError,KeyError,IndexError,subprocess.TimeoutExpired)as e:print(canon({'ok':False,'code':'E_TARGET_FIXED_PRODUCT','message':str(e)}));raise SystemExit(1)
if __name__=='__main__':main()
