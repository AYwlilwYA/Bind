"""Small independent console-profile native link driver.

Only compiler-emitted units are accepted. Existing fixed native-only kernel
objects and all host-owned provider objects byte-identities are recorded;
no source/IR code generation or runtime wrapper is implemented here.
"""
from pathlib import Path
import argparse,hashlib,json,os,re,shutil,subprocess,tempfile
ROOT=Path(__file__).resolve().parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return Path(p).read_bytes()
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('descriptor',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
 build=ROOT/'.codegen-tmp/console';reference=ROOT.parent/'bind-stdlib-aot-staging'
 d=json.loads(read(a.descriptor));d=d['value'] if d.get('ok') and 'value' in d else d
 if set(d)!={'ok','kind','runtime','source','units'} or d['ok']!=True or d['kind']!='cpp' or d['runtime']!='bind-selfhost-async-console-cpp-v1':raise ValueError('explicit native console descriptor required')
 raw={}
 for u in d['units']:
    if set(u)!={'name','source'} or not isinstance(u['source'],str) or not re.fullmatch(r'(?:entry|fn_(?:0|[1-9][0-9]*))\.cpp',u['name']) or u['name'] in raw:
        raise ValueError('invalid or duplicate translation unit')
    raw[u['name']]=u['source'].encode()
 if set(raw)!={'entry.cpp',*(f'fn_{i}.cpp' for i in range(len(raw)-1))} or not 1<=len(raw)<=256 or sum(map(len,raw.values()))>16*1024*1024:
    raise ValueError('invalid explicit unit bound')
 if a.output.exists() or a.output.is_symlink():raise FileExistsError(a.output)
 lock=json.loads(read(ROOT/'.codegen-tmp/stdlib-units/provider-lock.json'))
 refreceipt=reference/'evidence/compile-receipt.json'; rr=json.loads(read(refreceipt))
 assert lock['reference']=={'cli_sha256':sha(read(reference/'build/bind')),'aot_object_sha256':sha(read(reference/'build/aot.o')),'receipt_sha256':sha(read(refreceipt))}
 records={'c_provider.o':('BIND_C_PROVIDER_SHA256','trusted_c_provider_sha256'),
          'event_provider.o':('BIND_EVENT_PROVIDER_SHA256','trusted_event_provider_sha256'),
          'stdlib_host.o':('BIND_STDLIB_HOST_PROVIDER_SHA256','trusted_stdlib_host_provider_sha256'),
          'stdlib_cpp_provider.o':('BIND_STDLIB_CPP_PROVIDER_SHA256','trusted_stdlib_cpp_provider_sha256')}
 assert set(lock['providers'])==set(records)
 objects={};defines=[]
 embedded=set(subprocess.check_output(['strings',reference/'build/aot.o'],text=True).splitlines())
 for name,(macro,field) in records.items():
    obj=reference/'build'/name
    assert obj.is_file() and not obj.is_symlink()
    data=read(obj);digest=sha(data);assert len(data)<16*1024*1024 and digest==rr[field]==lock['providers'][name]['sha256'] and digest in embedded
    objects[name]=data;defines.append(f'-D{macro}="{digest}"')
 console=json.loads(read(build/'console-lock.json'));cp=build/'console_provider.o'
 assert console['schema']=='bind-console-provider-lock-v1' and console['package']=='Bind.Console' and console['version']=='1' and console['abi']=='bind-c-v1' and console['operations']==['println_utf8']
 obj=read(cp);digest=sha(obj)
 assert digest==console['provider_object_sha256'] and sha(read(build/'provider-smoke'))==console['provider_reference_sha256']
 assert sha(read(ROOT/'src/console_provider.c'))==console['provider_source_sha256'] and sha(read(ROOT/'include/bind_c_abi.h'))==console['abi_header_sha256']
 objects['console_provider.o']=obj;defines.append(f'-DBIND_CONSOLE_PROVIDER_SHA256="{digest}"')
 # The common VM kernel is compiled with -DBIND_NATIVE_ONLY, not interpreter VM.
 fixed=[ROOT/'.codegen-tmp/wave2-async/native-only-vm.o',*[ROOT/'build'/f'{n}.o' for n in ('json','heap','value_ops','scheduler','ffi','event_bridge','digest')]]
 fixed_digests={}
 for f in fixed:
    assert f.is_file() and not f.is_symlink()
    data=read(f);assert data[:4]==b'\x7fELF' and f.name not in objects
    objects[f.name]=data;fixed_digests[f.name]=sha(data)
 out=a.output.absolute()
 with tempfile.TemporaryDirectory(prefix='console-native-',dir=out.parent) as t:
    tmp=Path(t);env={**os.environ,'TMPDIR':str(tmp)};paths=[]
    for name,data in objects.items():
        q=tmp/name;q.write_bytes(data);paths.append(q)
    for name,data in raw.items():
        q=tmp/name;q.write_bytes(data);of=q.with_suffix('.o')
        subprocess.run(['g++','-std=c++20','-O0','-I',str(ROOT/'include'),*defines,'-c',str(q),'-o',str(of)],env=env,check=True)
        paths.append(of)
    exe=tmp/'program.elf'
    subprocess.run(['g++','-pthread',*map(str,paths),'-o',str(exe)],env=env,check=True)
    symbols=subprocess.check_output(['nm','-C',exe],text=True)
    assert 'bind_selfhost_resume_' in symbols and 'bind_console_println_adapter' in symbols
    assert all(sym not in symbols for sym in ('bind::lower(','VM::Impl::step(','VM::step('))
    assert read(exe)[:4]==b'\x7fELF';os.link(exe,out)
 result={'ok':True,'artifact_sha256':sha(read(out)),'artifact_bytes':out.stat().st_size,
         'generated_source_sha256':sha(d['source'].encode()),'unit_sha256':{k:sha(v)for k,v in raw.items()},
         'provider_object_sha256':{k:sha(v)for k,v in objects.items() if k not in fixed_digests},
         'console_provider_lock':console,'fixed_runtime_objects':fixed_digests,'no_old_lower_or_VM_step':True}
 print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
