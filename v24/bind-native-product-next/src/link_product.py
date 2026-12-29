"""Same bounded private native launcher, with verified product value layout.
Reuses actual recursive launcher assembly and same logical resource rule."""
from pathlib import Path
import os,sys,re,subprocess,tempfile,struct
H=Path(__file__).resolve().parents[1];R=H.parent
sys.path.insert(0,str(R/'bind-native-recursive-next/src'))
from link_recursive import shim_source,validate_executable,type_name,STATUSES,DEFAULT_FUEL,rawsha,filesha,need,LinkError,sym
from recursive_plan import arena
from i386 import Reject
from product_plan import parse_plan
def checked_entry(raw,obj,m,max_frames):
 try:p,states,peaks,plan=parse_plan(raw)
 except (Reject,ValueError,KeyError,TypeError,IndexError) as e:raise LinkError(str(e)) from e
 fs=p['functions'];schema=p['schema']
 need(m['schema']==schema and m['target']=='x86_64-direct-fixed-product' and m['abi']=='bind-amd64-private-fixed-product-v1','private product ABI identity mismatch')
 need(m['ir_raw_sha256']==rawsha(raw)and m['object_sha256']==rawsha(obj)and m['activation_layout']==plan,'product IR/object/actual activation layout mismatch')
 need(len(obj)>64 and obj[:7]==b'\x7fELF\x02\x01\x01' and struct.unpack_from('<HH',obj,16)==(1,62),'actual ELF64 ET_REL required')
 need(isinstance(m['symbols'],dict)and len(m['symbols'])==len(fs),'native symbol table mismatch')
 for f in fs:
    v=m['symbols'].get(f['id']);ps=f['ports']
    need(isinstance(v,dict)and v['symbol']==sym(f['id'])and v['ports']==[x['id']for x in ps]and v['types']==[x['type']for x in ps]and v['returns']==f['returns'],'exact stable symbol/ports mismatch')
 f=fs[p['entry']];need(m['entry']==f['id'],'entry mismatch')
 entry={'id':f['id'],'symbol':sym(f['id']),'schema':schema,'abi':m['abi'],'ports':[{'id':x['id'],'type':type_name(x['type'],schema)}for x in f['ports']],'returns':type_name(f['returns'],schema)}
 try:return entry,arena(plan,len(f['ports']),max_frames)
 except (Reject,ValueError) as e:raise LinkError(str(e)) from e
def link_product(raw,obj,manifest,*,fuel=DEFAULT_FUEL,max_frames,resource_report=False,work=None):
 helper_paths=[R/'bind-native-mixed-next/src/link_executable.py',R/'bind-native-recursive-next/src/link_recursive.py',R/'bind-native-recursive-next/src/recursive_plan.py',H/'src/product_plan.py',R/'bind-machine-core-probe/src/layout.py']
 helpers={str(q.relative_to(R)):filesha(q)for q in helper_paths}
 entry,resource=checked_entry(raw,obj,manifest,max_frames);asm=shim_source(entry,fuel,resource,resource_report).encode('ascii')
 as_=Path('/usr/bin/as').resolve();ld=Path('/usr/bin/ld').resolve();need(as_.is_file()and ld.is_file(),'trusted GNU as/ld required')
 before={str(p):filesha(p) for p in (as_,ld)};env={'PATH':'/usr/bin:/bin','LC_ALL':'C','LANG':'C'}
 def run(*args):
    try:r=subprocess.run([str(x)for x in args],env=env,capture_output=True,timeout=30)
    except (OSError,subprocess.TimeoutExpired)as e:raise LinkError('native linker failure '+str(e))from e
    need(r.returncode==0,'native linker rejected: '+r.stderr.decode(errors='replace')[:1000]);return r.stdout
 with tempfile.TemporaryDirectory(prefix='bind-product-elf-',dir=work) as td:
    d=Path(td);start=d/'start.s';shim=d/'start.o';business=d/'program.o';exe=d/'program'
    start.write_bytes(asm);business.write_bytes(obj)
    run(as_,'--64','-o',shim,start);run(ld,'-m','elf_x86_64','-static','-nostdlib','-z','noexecstack','--build-id=none','-e','_start','-o',exe,shim,business)
    linked=exe.read_bytes();shim_hash=filesha(shim)
    need(filesha(business)==manifest['object_sha256'],'object changed during linking')
 need(all(filesha(p)==h for p,h in before.items()),'native linker changed')
 need(all(filesha(R/k)==v for k,v in helpers.items()),'launcher helper changed')
 info=validate_executable(linked)
 return linked,{'schema':'bind-amd64-product-executable-link-v1','target':'linux-x86_64','artifact_kind':'ELF_ET_EXEC',
   'input_object_sha256':manifest['object_sha256'],'checked_ir_raw_sha256':manifest['ir_raw_sha256'],'executable_sha256':rawsha(linked),
   'native_entry':entry,'argv_order':[p['id']for p in entry['ports']],'fuel_limit_u32':fuel,'resource':resource,
   'resource_report':resource_report,'resource_report_protocol':'stderr BIND_RESOURCE steps=N peak=N after entered execution' if resource_report else None,
   'exit_status':{str(k):v for k,v in STATUSES.items()}|{'0':'OK'},'adapter_assembly_sha256':rawsha(asm),'adapter_object_sha256':shim_hash,
   'linker_component_sha256':filesha(__file__),'launcher_helper_sha256':helpers,'toolchain_sha256':before,'elf':info,'standalone_executable':True,'native_only':True}
