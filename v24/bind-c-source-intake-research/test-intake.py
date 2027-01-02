#!/usr/bin/env python3
"""Independent synthetic parser/control fixture (NOT actual compiler replay).
Usage: python3 -I -S -B test-intake.py NEW_EXTERNAL_OUTPUT
The actual V95 observed-M demonstration is separate; see README.
"""
import copy,hashlib,json,os,pathlib,subprocess,sys
P=pathlib.Path
out=P(sys.argv[1]).absolute();assert not out.exists() and out.parent.resolve()==out.parent
out.mkdir(); root=out/'project'; evidence=out/'evidence'; result=out/'results'
for p in (root/'src',root/'include',root/'include-more',evidence,result):p.mkdir(parents=True)
tool=P(__file__).resolve().parent/'c-source-intake.py'
C=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
H=lambda b:hashlib.sha256(b).hexdigest()
files={'src/a.c':b'#include "a.h"\nlong a(long v){return b(v)+1L;}\n',
       'src/b.c':b'#include "b.h"\nlong b(long v){return v+2L;}\n',
       'include/a.h':b'long b(long v);\n',
       'include-more/b.h':b'long b(long v);\n'}
for n,b in files.items():(root/n).write_bytes(b)
units=['src/a.c','src/b.c']
rows=[{'directory':str(out),'file':str(root/u),'output':str(evidence/(P(u).stem+'.o')),
       'arguments':['/usr/bin/gcc-14','-std=c11','-m64','-fsigned-char','-I'+str(root/'include'),'-I'+str(root/'include-more'),'-O1','-c',str(root/u),'-o',str(evidence/(P(u).stem+'.o'))]}
      for u in units]
db=evidence/'commands.json';db.write_bytes(C(rows))
dep_a=evidence/'a.d';dep_b=evidence/'b.d'
a_base=f'a.o: {root}/src/a.c \\\n {root}/include/a.h\n'.encode()
b_base=f'b.o: {root}/src/b.c \\\n {root}/include-more/b.h\n'.encode()
dep_a.write_bytes(a_base);dep_b.write_bytes(b_base)
mac=evidence/'macros.txt';mac_base=b'#define __SIZEOF_POINTER__ 8\n#define __SIZEOF_LONG__ 8\n#define __SIZEOF_INT__ 4\n#define __LP64__ 1\n#define __STDC_VERSION__ 201112L\n';mac.write_bytes(mac_base)
common=['--project-root',str(root),'--compile-cwd',str(out),'--evidence-root',str(evidence),
 '--compile-db','commands.json','--predefines','macros.txt','--source-root','src','--include-root','include','--include-root','include-more',
 '--unit','src/a.c','--unit','src/b.c','--dep','src/a.c=a.d','--dep','src/b.c=b.d','--system-root','/usr/include']
env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','TMPDIR':str(out)}
n=0; controls={}
def run(name,argv,code=None):
 global n;n+=1
 p=result/f'{n:02d}-{name}';cmd=[sys.executable,'-I','-S','-B',str(tool),*argv]
 p.with_suffix('.argv.json').write_bytes(C(cmd))
 z=subprocess.run(cmd,env=env,capture_output=True,timeout=20)
 p.with_suffix('.stdout').write_bytes(z.stdout);p.with_suffix('.stderr').write_bytes(z.stderr);p.with_suffix('.rc').write_text(str(z.returncode))
 q=json.loads(z.stdout);assert (z.returncode==0)==(code is None) and q['ok']==(code is None),(name,z.returncode,q)
 if code:assert q['code']==code,(name,q);controls[name]=code
 assert q['translated'] is False and q['business_accepted'] is False and q['workspace_created'] is False
 return q
record=result/'record.json'
r=run('synthetic-record',['record',*common,'--output',str(record)])
assert r['unique_file_count']==4 and r['closure_replayed'] is False
sha=H(record.read_bytes());assert r['record_sha256']==sha
run('synthetic-verify',['verify',*common,'--record',str(record),'--expect-record-sha256',sha])
def bad(name,code,args=common):
 target=result/(name+'.json');run(name,['record',*args,'--output',str(target)],code)
 assert not target.exists()
def changed(name,file,new,code):
 old=file.read_bytes();file.write_bytes(new)
 try:bad(name,code)
 finally:file.write_bytes(old)
def db_mut(name,fun,code='E_FLAGS'):
 r=copy.deepcopy(rows);fun(r);changed(name,db,C(r),code)
db_mut('plugin',lambda r:r[0]['arguments'].insert(5,'-fplugin=/private/injected.so'))
db_mut('response',lambda r:r[0]['arguments'].insert(5,'@/private/args'))
db_mut('include-injection',lambda r:r[0]['arguments'].insert(5,'-include'))
db_mut('wrong-width',lambda r:r[0]['arguments'].__setitem__(2,'-m32'))
db_mut('wrong-compiler',lambda r:r[0]['arguments'].__setitem__(0,'/usr/bin/clang'),'E_ENGINE')
db_mut('duplicate-row',lambda r:r.__setitem__(1,copy.deepcopy(r[0])),'E_INPUT')
db_mut('shell-command',lambda r:r[0].update(command='touch forbidden-marker'),'E_INPUT')
db_mut('unselected-include',lambda r:r[0]['arguments'].__setitem__(4,'-I/private/unselected'),'E_FLAGS')
changed('external-private',dep_a,a_base.rstrip()+b' /private/never-open.h\n','E_PATH')
changed('traversal',dep_a,a_base.rstrip()+b' ../never-read.h\n','E_PATH')
changed('duplicate-header',dep_a,a_base.rstrip()+f' {root}/include/a.h\n'.encode(),'E_DEP')
changed('wrong-dep-target',dep_a,a_base.replace(b'a.o:',b'b.o:',1),'E_DEP')
changed('extra-c-unit',dep_a,a_base.rstrip()+f' {root}/src/b.c\n'.encode(),'E_PATH')
changed('unauthorized-system-child',dep_a,a_base.rstrip()+b' /usr/lib/never-read.h\n','E_PATH')
changed('unsupported-abi-evidence',mac,mac_base.replace(b'__SIZEOF_POINTER__ 8',b'__SIZEOF_POINTER__ 4'),'E_ABI')
bad('wrong-system-root','E_PATH',common[:-1]+['/usr/lib'])
bad('duplicate-system-root','E_PATH',common+['--system-root','/usr/include'])
symlink=root/'include'/'linked.h';symlink.symlink_to(root/'include/a.h')
changed('symbolic-header',dep_a,a_base.rstrip()+f' {symlink}\n'.encode(),'E_INPUT')
symlink.unlink()
hard=root/'include'/'hard.h';os.link(root/'include/a.h',hard)
try:bad('hardlinked-header','E_RESOURCE')
finally:hard.unlink()
# Re-verification detects actual content/record tampering, even if paths are still valid.
x=root/'include/a.h';old=x.read_bytes();x.write_bytes(old+b'/* changed */\n')
try:run('changed-source-verify',['verify',*common,'--record',str(record),'--expect-record-sha256',sha],'E_STALE')
finally:x.write_bytes(old)
run('wrong-record-hash',['verify',*common,'--record',str(record),'--expect-record-sha256','0'*64],'E_STALE')
wrong=result/'changed-record.json';wrong.write_bytes(record.read_bytes()+b' ')
run('tampered-record',['verify',*common,'--record',str(wrong),'--expect-record-sha256',sha],'E_STALE')
run('existing-output',['record',*common,'--output',str(record)],'E_OUTPUT')
assert H(record.read_bytes())==sha and not (out/'forbidden-marker').exists()
run('verify-again',['verify',*common,'--record',str(record),'--expect-record-sha256',sha])
# Deterministic parent substitution against the real publication function.
# Entirely our new synthetic folders, never an input/project/system directory.
# A test Reader hook only swaps the path at actual pre/post-link watch points.
import importlib.util
spec=importlib.util.spec_from_file_location('intake_for_publication_control',tool)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
publication_controls={}
for swap_at,label in [(1,'parent-swap-before-link'),(2,'parent-swap-after-link')]:
    base=result/label;base.mkdir()
    target=base/'target';target.mkdir();moved=base/'actual-parent'
    replacement=base/'replacement';replacement.mkdir()
    sentinel=replacement/'sentinel.txt';sentinel.write_bytes(b'untouched')
    class SwapReader(module.Reader):
        calls=0
        def watch(self):
            self.calls+=1
            if self.calls==swap_at:
                target.rename(moved)
                target.symlink_to(replacement,target_is_directory=True)
            return super().watch()
    rd=SwapReader()
    try:module.publish_record(target/'record.json',b'private synthetic record',rd)
    except module.Refusal as e:
        assert e.code=='E_OUTPUT_UNCONFIRMED',(label,e.code,str(e))
        assert sentinel.read_bytes()==b'untouched' and sorted(p.name for p in replacement.iterdir())==['sentinel.txt']
        actual=moved/'record.json'
        assert actual.exists()==(swap_at==2)
        if swap_at==2:assert actual.read_bytes()==b'private synthetic record'
        assert not list(moved.glob('.source-intake-*'))
        publication_controls[label]={'code':e.code,'replacement_untouched':True,'anchored_record_exists':actual.exists(),'owned_staging_removed':True}
    else:raise AssertionError((label,'unexpected success'))
    # Retain proof in the actual moved/replacement directories; remove only
    # the synthetic symlink created by this test, not either real directory.
    target.unlink()
(result/'publication-controls.json').write_bytes(C(publication_controls))
summary={'ok':True,'synthetic_parser_fixture_only':True,'commands':n,'positive':3,'refusals':controls,'compiler_replayed':False,'translated':False,'record_sha256':sha,'publication_controls':publication_controls,'original_fixture_restored':all((root/k).read_bytes()==v for k,v in files.items())}
(result/'SUMMARY-GO.json').write_bytes(C(summary));print(json.dumps(summary))
