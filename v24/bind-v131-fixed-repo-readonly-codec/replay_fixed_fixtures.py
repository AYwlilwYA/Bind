#!/usr/bin/env python3
"""Replay only the exact self-authored fixture sets against new fixed-codec graphs.
Genuine original C+UBSan reference, independent model, exact original Bind source/IR.
No database/provider calls, accepted authority or Bind native compilation.
"""
from pathlib import Path
import argparse,hashlib,json,os,stat,subprocess,sys,tempfile,types,runpy,collections
P=Path;HERE=P(__file__).resolve().parent
H=lambda b:hashlib.sha256(b).hexdigest()
C=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def need(v,m):
 if not v:raise ValueError(m)
FIXED='efc6c89d57c3d902d645e963d49cd6cbff6c2079d22ec7c3535b3e28e78de1ac'
FIXTURES={'expected-leaf.json':'9161ca037645962a5e865a847388f24314b2c7a1ed7a3c5c5f1414f9b377a4a9','expected-frame.json':'792a4848402f4513ba5f68c49fb039a8b2c9966eb47501d8bd48e78c4f139542'}
EXPECTED={'utf8':('030200acd72b408edc237caf34be0c9e1fa4d41a4b6691b3fb4a42380bfb0cf1','a82e5d270d618befbd0b1e304692bf3460013d0aceaddbaa0b631fe11ed8422c','ef16d2ae5fac2d10e62f07c8e5fd19dd536eb530dfe026e1e886e4dc95516ad6'),'le':('4404379f41cc6224dd1af43a2e0043046755aa812159111129dcdf46fdcefac1','3960cefb2d233af7dc3ebff796f0fa864b84c5188ba252539dc0c0367f77e0b1','becbd2c056756fddd1ee9cdee0ee4458d1ae4a7791d2ac6857403c7491082c1a'),'codec_frame':('b06fc6b964ba62ac008e91839bc9fd321a540ae7bd9a49f012c81d77373a297a','c40aa7ccce2f37707042377c97b487f73983ee631b92174689930e49557f35d3','248b43d6eb650357919424be3d458a41034fe6ae29dacdca51a09262868236b6')}
BATCH='5907caab71ad222debd12704d1874d90ca7ca71f622f457cacc0a0295ec7720f'
BATCH_VALIDATE='715e30399fd9fe2865300dfab7302d4f3d8cbda1ed5a6a8fea49963296e87a79'
U8={'kind':'int','bits':8,'signed':False}
DRIVER=br'''#include "src/wrapper.c"
int main(void){
 static unsigned char buf[4098];
 unsigned mode;size_t n;
 while(scanf("%u %zu",&mode,&n)==2){
  if(mode>2||n>(mode==0?4096:mode==1?8:4098))return 2;
  for(size_t i=0;i<n;++i){unsigned x;if(scanf("%u",&x)!=1||x>255)return 3;buf[i]=(unsigned char)x;}
  unsigned long long v=mode==0?(unsigned long long)utf8(buf,n):mode==1?(unsigned long long)le(buf,n):(unsigned long long)codec_frame(buf,n);
  printf("%llu\n",v);
 }
 return feof(stdin)?0:4;
}
'''
def utf8(b):
 try:b.decode('utf-8','strict');return 1
 except UnicodeDecodeError:return 0
def model(mode,b):
 if mode=='utf8':return utf8(b)
 if mode=='le':return int.from_bytes(b,'little')
 need(mode=='codec_frame','exact mode')
 return len(b)-1 if len(b)>=2 and int.from_bytes(b[:2],'little')==len(b)-2 and utf8(b[2:]) else 0
def typed(t,x):return {'type':t,'bits_hex':format(x,'0'+str(t['bits']//4)+'x')}
def main(a):
 need(sys.flags.isolated,'run replay using python3 -I')
 q=HERE/'fixed_codec.py';raw=q.read_bytes();need(H(raw)==FIXED and q.resolve()==q,'exact fixed wrapper source')
 f=types.ModuleType('fixed_codec_verified');f.__file__=str(q);exec(compile(raw,str(q),'exec'),f.__dict__)
 public=f.canonical_dir(a.public);kit=f.canonical_dir(a.kit);candidate=f.canonical_dir(a.candidate);out=P(a.output).absolute();parent=f.canonical_dir(out.parent)
 need(not os.path.lexists(out)and not any(out.is_relative_to(x)for x in (public,kit,candidate,HERE)),'fresh independent output only')
 watched={};aliases=[];parent_id=(parent.stat().st_dev,parent.stat().st_ino)
 def lock(q,h,lim=1024*1024):
  z=f.cap(q,lim);need(H(z[0])==h,'exact input identity: '+q.name);watched[q]=(z,lim);return z[0]
 def watch():
  need(all(f.cap(q,lim)==z for q,(z,lim)in watched.items()),'original input changed')
  need(all(q.resolve()==real and f.identity(q.lstat())==i for q,real,i in aliases),'system alias changed')
  need(parent.resolve()==parent and (parent.stat().st_dev,parent.stat().st_ino)==parent_id,'exact replay output parent changed')
 lock(f.GCC,f.GCC_SHA,16*1024*1024);lock(f.CC1,f.CC1_SHA,64*1024*1024)
 lock(HERE/'fixed_codec.py',FIXED)
 syslock=json.loads(lock(HERE/'SYSTEM-HEADER-LOCK.json',f.SYSTEM_LOCK))
 cases=[]
 for n,h in FIXTURES.items():cases.extend(json.loads(lock(HERE/n,h)))
 need(collections.Counter(x['mode']for x in cases)=={'utf8':546,'le':229,'codec_frame':734},'exact synthetic case counts')
 for c in cases:
  need(set(c)=={'id','mode','data_hex','expected'}and type(c['expected'])is int,'exact fixture row')
  b=bytes.fromhex(c['data_hex']);need(len(b)<= {'utf8':4096,'le':8,'codec_frame':4098}[c['mode']] and model(c['mode'],b)==c['expected'],'independently computed original expected')
 cli=kit/'bind-public-cli-release-v116-next/bind';driver=kit/'bind-v137-detached-pure-batch/bind-detached-pure-batch'
 lock(cli,f.CLI_SHA);lock(driver,BATCH,16*1024*1024);lock(cli.parent/'project_batch_gate.py',BATCH_VALIDATE)
 formal=json.loads(lock(cli.parent/'PACK-MANIFEST.json',f.FORMAL,64*1024*1024));scope=json.loads(lock(kit/'SCOPED-MANIFEST.json',f.SCOPE,4*1024*1024))
 need(scope['original_manifest_sha256']==f.FORMAL and len(scope['files'])==4121,'original physical scope')
 extras={'LICENSE','SCOPED-MANIFEST.json','SCOPED-RECEIPT.json','START-HERE.zh-CN.md','bind-public-cli-release-v116-next/PACK-MANIFEST.json','verify-scoped-kit.py'}
 def phys(before=None):
  need({str(x.relative_to(kit))for x in kit.rglob('*')if x.is_file()or x.is_symlink()}==set(scope['files'])|extras,'exact physical scope paths')
  d={}
  for rel,r in scope['files'].items():
   p=kit/f.safe_rel(rel);need(formal['files'][rel]==r,'physical original formal row')
   b,i=f.cap(p,max(1,r['bytes']));need(H(b)==r['sha256']and len(b)==r['bytes'] and stat.S_IMODE(i[2])==int(r['mode'],8),'physical scope member differs: '+rel);d[rel]=i
  if before is not None:need(d==before,'physical authority/tool identity changed')
  return d
 pb=phys()
 with tempfile.TemporaryDirectory(prefix='.codec-replay-',dir=parent)as td:
  t=P(td);sys.dont_write_bytecode=True
  snaps={}
  for dest,(n,h)in f.OWN.items():snaps[dest]=lock(public/n,h)
  for row in syslock['headers']:
   q=P(row['path']);real=P(row['resolved_path']);need(q.resolve()==real,'exact system alias')
   aliases.append((q,real,f.identity(q.lstat())))
   z=lock(real,row['sha256'],max(1024*1024,row['bytes']));need(len(z)==row['bytes']and stat.S_IMODE(real.stat().st_mode)==int(row['mode'],8),'system metadata')
   n='sys'+str(row['root_index'])+'/'+str(f.safe_rel(row['relative_path']));need(n not in snaps,'unique staged header');snaps[n]=z
  snaps['src/wrapper.c']=f.WRAPPER;snaps['reference.c']=DRIVER
  for rel,b in snaps.items():f.stage(t,rel,b)
  for i in range(len(syslock['include_roots'])):(t/('sys'+str(i))).mkdir(exist_ok=True)
  def stage_check():
   need(all((t/n).read_bytes()==b and stat.S_IMODE((t/n).stat().st_mode)==0o400 for n,b in snaps.items()),'private staged C changed')
  watch();stage_check()
  common=[f.GCC,'-B'+str(f.CC1.parent)+'/', '-std=gnu11','-O0','-fno-builtin','-ffreestanding','-nostdinc','-fno-canonical-system-headers','-Iinc0','-Iinc1',*[z for i in range(len(syslock['include_roots']))for z in ('-isystem','sys'+str(i))]]
  need(f.run([f.GCC,'-B'+str(f.CC1.parent)+'/','-print-prog-name=cc1'],t).decode().strip()==str(f.CC1) and H(f.run([f.GCC,'-dumpspecs'],t))==syslock['gcc_specs_sha256'],'exact actual compiler driver')
  f.run(common+['-fsanitize=undefined','-fno-sanitize-recover=undefined','-ffunction-sections','-fdata-sections','-Wl,--gc-sections','-MD','-MF','ref.d','-MT','fixed','reference.c','-o','ref'],t)
  need(f.dep_paths(t,'ref.d')==set(snaps),'exact actual C reference compilation closure')
  # Diagnostic external tools, not a Bind backend or a runtime authority.
  dy=f.run(['/usr/bin/readelf','-d','ref'],t);sy=f.run(['/usr/bin/nm','-u','ref'],t)
  need(b'sqlite'not in dy.lower()and b'sqlite'not in sy.lower(),'no SQLite dynamic library/undefined symbol')
  inputs=''.join(str({'utf8':0,'le':1,'codec_frame':2}[c['mode']])+' '+str(len(bytes.fromhex(c['data_hex'])))+' '+ ' '.join(str(x)for x in bytes.fromhex(c['data_hex']))+'\n' for c in cases).encode()
  p=subprocess.run([str(t/'ref')],input=inputs,cwd=t,env=f.env(t),capture_output=True,timeout=60)
  need(p.returncode==0 and not p.stderr,'actual C/UBSan reference refusal')
  vals=list(map(int,p.stdout.decode().splitlines()));need(vals==[c['expected']for c in cases],'actual original C equals independent model')
  watch();stage_check()
  sys.path[:0]=[str(cli.parent),str(kit/'bind-flat-authority-next/src')]
  runpy.run_path(str(cli),run_name='codec_actual')
  import project_batch_gate as batch
  need(P(batch.__file__).resolve()==cli.parent/'project_batch_gate.py','exact original batch validator module')
  totals={};ledger=[]
  for n,(gs,ts,ih)in EXPECTED.items():
   source=lock(candidate/(n+'-source.json'),gs);wire=lock(candidate/(n+'-transport.json'),ts);irb=lock(candidate/(n+'-checked-ir.json'),ih)
   ir=json.loads(irb);gp=t/(n+'-graph.json');gp.write_bytes(source);transport=t/(n+'-transport.json');transport.write_bytes(wire);irp=t/(n+'-ir.json');irp.write_bytes(irb)
   ck=json.loads(f.run([cli,'check','--standard','bind-0.1','--source',gp],t));core=ck['core'];need(ck['ok']and not ck['business_accepted']and ck['program']['source_sha256']==gs and core['checked_ir_sha256']==ih and ck['transport_source_sha256']==ts,'actual original check of candidate')
   entry,rg,ret,port=core['entry'],core['resolved_graph_sha256'],core['returns'],core['ports'][0]['id']
   rows=[{'id':x['id'],'entry':entry,'args':{port:[typed(U8,y)for y in bytes.fromhex(x['data_hex'])]},'expected':typed(ret,x['expected'])}for x in cases if x['mode']==n]
   def bm(cs):return C({'schema':'bind-pure-case-batch-v1','cases':[{k:r[k]for k in ('id','entry','args')}for r in cs]})
   groups=[];g=[]
   for r in rows:
    if g and (len(g+[r])>24 or len(bm(g+[r]))>1024*1024):groups.append(g);g=[]
    g.append(r);need(len(bm(g))<=1024*1024,'actual batch byte budget')
   if g:groups.append(g)
   count=steps=0
   for i,g in enumerate(groups):
    raw=bm(g);bh=H(raw);bf=t/'batch.json';bf.write_bytes(raw);outcomes={}
    for mode,inp in [('source',transport),('ir',irp)]:
     cmd=[driver,'run-batch'if mode=='source'else'run-ir-batch',inp]
     if mode=='source':cmd+=['--expect-source-sha',ts]
     cmd+=['--expect-ir-sha',ih,'--revision','1','--budget','15000000','--batch-file',bf,'--expect-batch-sha',bh]
     result=json.loads(f.run(cmd,t))
     outcomes[mode]=batch.validate_batch_envelope(result,name=mode,cases=g,ir=ir,rev=1,ss=ts,ih=ih,resolved=rg,bh=bh,admission='source_checked_then_independently_verified_v5')
    batch.compare_batches(outcomes['source'],outcomes['ir'])
    for r,s,z in zip(g,outcomes['source'],outcomes['ir']):
     q=s['result'];need(q['ok']and q['status']=='returned'and C(q['value'])==C(z['result']['value'])==C(r['expected']),'actual VM/IR/independent value mismatch')
     steps+=q['steps'];count+=1;ledger.append({'mode':n,'id':r['id'],'args_sha256':H(C(r['args'])),'expected_and_actual_value':q['value'],'actual_steps_both':q['steps']})
    bf.unlink()
   need(count==len(rows),'all fixed cases executed');totals[n]={'actual_C':count,'actual_independent_python':count,'actual_source_VM':count,'actual_independent_IR':count,'steps_both':steps,'groups':len(groups),'checked_ir_sha256':ih}
  watch();stage_check();phys(pb);watch()
  receipt={'ok':True,'scope':'fixed exact authored cases, original C/UBSan, independent Python, original source and independent IR; no SQLite use, no Bind native/Store/business approval','totals':totals,'actual_C_output_sha256':H(p.stdout),'actual_C_dynamic_metadata_sha256':H(dy),'actual_C_undefined_symbols_sha256':H(sy),'system_header_lock_sha256':f.SYSTEM_LOCK,'no_sqlite_dynamic_or_undefined_symbol':True,'physical_scope_unchanged':True}
  f.publish_bundle(parent,out,{'SUMMARY.json':C(receipt),'cases.jsonl':b''.join(C(x)+b'\n'for x in ledger)},watch,parent_id)
  print(C(receipt).decode())
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('public','kit','candidate','output'):p.add_argument('--'+n,type=P,required=True)
 try:main(p.parse_args())
 except Exception as e:
  state=getattr(e,'publication_state',None)
  print(C({'ok':False,'error':str(e),'publication_state':state,'do_not_retry':state=='PUBLISHED_DURABILITY_UNCONFIRMED'}).decode());raise SystemExit(1)
