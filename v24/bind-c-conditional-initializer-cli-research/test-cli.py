#!/usr/bin/env python3
"""Fresh actual command integration proof (no existing project or Store edit).
Usage: python3 -I -S -B test-cli.py REPO INSTALL_ROOT NEW_OUTPUT
"""
import copy,hashlib,json,os,pathlib,shutil,subprocess,sys
P=pathlib.Path;repo,root,out=map(lambda p:P(p).absolute(),sys.argv[1:]);tool=P(__file__).resolve().parent/'c-translate.py'
assert not out.exists() and out.parent.resolve()==out.parent and all(not out.is_relative_to(p)for p in (repo,root,tool.parent))
assert shutil.disk_usage('/tmp').free>=1568*1024**2
out.mkdir(); tmp=out/'tmp';tmp.mkdir();raw=out/'raw';raw.mkdir()
ENV={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','TMPDIR':str(tmp)};os.environ.update(ENV);sys.dont_write_bytecode=True
C=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode();H=lambda b:hashlib.sha256(b).hexdigest();R=lambda p:json.loads(p.read_bytes())
def save(p,x):
 with p.open('xb')as f:f.write(C(x))
n=0
def cmd(name,argv,code=None,data=None,as_json=True):
 global n
 n+=1; p=raw/f'{n:03d}-{name}';argv=list(map(str,argv));save(p.with_suffix('.argv.json'),argv)
 q=subprocess.run(argv,cwd=out,env=ENV,capture_output=True,input=data,timeout=180)
 p.with_suffix('.stdout').write_bytes(q.stdout);p.with_suffix('.stderr').write_bytes(q.stderr);p.with_suffix('.rc').write_text(str(q.returncode))
 assert (q.returncode==0)==(code is None),(name,q.returncode,q.stdout[-500:],q.stderr[-500:])
 if not as_json:return q
 x=json.loads(q.stdout);assert x['ok']==(code is None),(name,x)
 if code:assert x['code']==code,(name,x)
 return x
example=repo/'v24/bind-c-conditional-initializer-research/examples';manifest=example/'project.json';auth=root/'bind-public-cli-release-v186-next';bind=auth/'bind';core=root/'bind-v37-flow-fix/bind-core-flow-fix'
base=['translate-language','--standard','bind-0.1','--profile','c-lp64-structured-switch-project-v1','--source-dialect','c11','--source-abi','lp64-signed-char']
new=[sys.executable,'-I','-S','-B',tool,*base,'--repo',repo,'--install-root',root,'--scratch',tmp]
labels=['--c-struct-namespace','Billing.ConditionInit','--entry','settlement','--target-package','Import.C.ConditionInit','--target-version','1']
def forward_args(m,p):return ['--from','c','--to','bind','--source',m,'--output',p,*labels]
old=cmd('actual-installed-refusal',[bind,*base,*forward_args(manifest,out/'old.json')],code='E_C_SCOPE')
assert not (out/'old.json').exists()
graph=out/'program.bind.json';origin=P(str(graph)+'.origin.json')
x=cmd('research-import',new+forward_args(manifest,graph))
assert x['published'] and not x['business_accepted'] and not x['workspace_created'] and not x['program']['store_id']
g=R(graph);o=R(origin);sha=x['identity_map_sha256'];assert H(C(o))==sha and g['port_encoding']=='direct-static-v1'
assert o['research_adapter_sha256']=='b733bcc0d808d2d4d17c2bb623067e78753ea7a375d20d8624f5a8519f50833e'
assert o['canonical_source_sha256']==H(C(g))
def reverse_args(current,dest,base_graph=graph,map_file=origin,map_sha=sha):
 return ['--from','bind','--to','c','--source',current,'--standard-base-source',base_graph,'--identity-map',map_file,'--expect-map-sha256',map_sha,'--output',dest]
edited=copy.deepcopy(g);entry=g['entry']['def'];body=edited['packages'][0]['defs'][entry]['body'];leaf=body[1]['else'][0]['body'][0]
assert leaf=={'op':'bind','target':'l0','value':{'op':'const','value':17}}
leaf['value']['value']=21;ep=out/'edited.bind.json';save(ep,edited)
for label,current,expected in [('r1',graph,g),('r2',ep,edited)]:
 dest=out/('reverse-'+label);v=cmd('research-reverse-'+label,new+reverse_args(current,dest))
 r=v['projection'];assert r['actual_separate_libclang_semantic_reimport_exact'] and r['actual_direct_authority_reimport_exact'] and not r['business_accepted'] and not r['workspace_created']
 re=out/('reimport-'+label+'.bind.json');z=cmd('research-reimport-'+label,new+forward_args(dest/'project.json',re));assert R(re)==expected and not z['program']['store_id']
 assert b'long rate = ' in (dest/'settle.c').read_bytes()
# Explicit command-level refusals and no publication. Prior valid files unchanged.
protected={p:H(p.read_bytes())for p in (graph,origin,ep)}
def fail(label,args,code):
 target=out/label;cmd(label,new+args(target),code=code);assert not target.exists() and not P(str(target)+'.origin.json').exists()
fail('wrong-map',lambda p:reverse_args(graph,p,map_sha='0'*64),'E_PIN')
fail('wrong-base',lambda p:reverse_args(graph,p,base_graph=ep),'E_PIN')
wrong=copy.deepcopy(o);wrong['research_adapter_sha256']='0'*64;wp=out/'wrong-origin.json';save(wp,wrong)
fail('wrong-origin',lambda p:reverse_args(graph,p,map_file=wp,map_sha=H(C(wrong))),'E_PIN')
bad=copy.deepcopy(g);bad['packages'][0]['defs'][entry]['body'][0]['value']['value']=1;badp=out/'bad-scaffold.bind.json';save(badp,bad)
fail('bad-scaffold',lambda p:reverse_args(badp,p),'E_C_SCOPE')
d=out/'self-fixture';d.mkdir();files={k:(example/k).read_bytes()for k in ('billing.h','rate.c','settle.c')}
files['settle.c']=b'#include "billing.h"\nlong settlement(long amount,long units,long mode){long rate=mode==0L ? rate : 17L;return rate;}\n'
for k,v in files.items():(d/k).write_bytes(v)
m=d/'project.json';save(m,{'schema':'bind-c-structured-switch-project-v1','header':'billing.h','files':{k:H(v)for k,v in files.items()}})
fail('self-init',lambda p:forward_args(m,p),'E_C_ID')
cmd('existing-output',new+forward_args(manifest,graph),code='E_OUTPUT')
assert all(H(p.read_bytes())==h for p,h in protected.items())
# Original checker/core with actual canonical direct-static identity, not raw research wire.
for p in (root/'bind-object-model-unify',root/'bind-object-model-v30-next',auth,root/'bind-flat-authority-next/src'):sys.path.insert(0,str(p))
import direct_translation_candidate as direct
assert P(direct.__file__).resolve()==auth/'direct_translation_candidate.py'
MIN=-(1<<63);MAX=(1<<63)-1
cases=[(5,0,0),(MIN,-1,0),(MIN,0,1),(-7,3,1),(12,4,1),(105,1,1),(17,-3,-1),(MAX,2,1),(0,0,1)]
bad_case=(MIN,-1,1)
def oracle(a,d,m,rev):
 if m==0:r=19
 elif d==0:r=17 if rev==1 else 21
 else:r=(abs(a)//abs(d))*(-1 if (a<0)!=(d<0)else 1)
 return max(0,min(100,r))
args=lambda x:dict(zip(['p0','p1','p2'],x))
save(out/'independent-cases.json',{'cases':[{'args':args(x),'r1':oracle(*x,1),'r2':oracle(*x,2)} for x in cases],'undefined_C_not_executed':args(bad_case)})
native={}
for label,rev,path,gp in [('r1',1,graph,g),('r2',2,ep,edited)]:
 ck=cmd('installed-check-'+label,[bind,'check','--standard','bind-0.1','--source',path]);assert ck['program']['source_sha256']==H(C(gp)) and ck['core']['independent_transport_verified'] and not ck['business_accepted'] and not ck['workspace_created']
 trans=out/(label+'-transport.json');save(trans,direct.checked_transport_for_target(gp));th=H(trans.read_bytes());assert th==ck['transport_source_sha256']
 t=cmd('translate-'+label,[core,'translate',trans,'--expect-source-sha',th,'--revision',rev]);ih=H(C(t['ir']));assert t['independent_transport_verified'] and ih==t['checked_ir_sha256']==ck['core']['checked_ir_sha256']
 ip=out/(label+'-ir.json');save(ip,t['ir']);cmd('check-ir-'+label,[core,'check-ir',ip,'--expect-ir-sha',ih,'--revision',rev])
 for i,row in enumerate(cases+[bad_case]):
  ap=out/(label+f'-args{i}.json');save(ap,args(row))
  for route,verb,p,key,h in [('source','run',trans,'--expect-source-sha',th),('ir','run-ir',ip,'--expect-ir-sha',ih)]:
   z=cmd(label+'-'+route+str(i),[core,verb,p,key,h,'--revision',rev,'--args-file',ap,'--budget','100000','--trace-limit','64'],code='E_OVERFLOW' if row==bad_case else None)
   if row==bad_case:continue
   assert z['value']==oracle(*row,rev) and z['checked_ir_sha256']==ih and z['trace']['event_stream_complete']
   fn=next(f['DefID'] for f in o['functions']if f['symbol']=='unit_rate')
   assert len([j for j in z['trace']['events']if j['kind']=='activation'and j['definition']=='Import.C.ConditionInit@1::'+fn])==int(row[2]!=0 and row[1]!=0)
 native[label]={'checked_ir_sha256':ih,'defined_pairs':len(cases)}
driver=out/'driver.c';driver.write_text('#include <stdio.h>\nextern long settlement(long,long,long);\nint main(void){long a,d,m;while(scanf("%ld %ld %ld",&a,&d,&m)==3)printf("%ld\\n",settlement(a,d,m));return 0;}\n')
data=''.join(f'{a} {d} {m}\n'for a,d,m in cases).encode()
for folder,rev in [(example,1),(out/'reverse-r1',1),(out/'reverse-r2',2)]:
 for mode,opts in [('gcc',[]),('ubsan',['-fsanitize=undefined','-fno-sanitize-recover=undefined'])]:
  exe=out/(folder.name+'-'+mode+'.elf');cmd('build-'+exe.stem,['gcc','-std=c11','-O1','-pedantic-errors',*opts,folder/'rate.c',folder/'settle.c',driver,'-o',exe],as_json=False)
  z=cmd('run-'+exe.stem,[exe],data=data,as_json=False);assert not z.stderr and list(map(int,z.stdout.splitlines()))==[oracle(*r,rev)for r in cases]
assert shutil.disk_usage('/tmp').free>=1568*1024**2
save(out/'SUMMARY-GO.json',{'ok':True,'scope':'new opt-in C conversion CLI using actual original direct-static constructor and installed standard preflight; no formal CLI modification, no Store/acceptance','commands':n,'native':native,'defined_cases':len(cases),'gcc_ubsan_paths':6,'old_installed_refused':True,'fresh_canonical_reimport_both_exact':True,'wrong_map_base_origin_refused':True,'additional_refusals':['scaffold','self-init','existing-output'],'canonical_direct_source':True,'no_store_created':True,'no_approval':True})
print('GO',H((out/'SUMMARY-GO.json').read_bytes()))
