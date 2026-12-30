"""Research-only existing ordinary canonicalization + exact original checker.
Requires already verified actual V130 official installed core, no build,
Store, policy, runtime or native execution. New packaging wrapper untested.
"""
import argparse,pathlib,sys,runpy,subprocess,json,hashlib,os
P=pathlib.Path
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 a=argparse.ArgumentParser();a.add_argument('--kit',type=P,required=True);a.add_argument('--wire',type=P,required=True);a.add_argument('--output',type=P,required=True);x=a.parse_args()
 k=x.kit.resolve();wire=x.wire.resolve();out=x.output.absolute()
 assert out.parent.resolve()==out.parent and not out.exists()and not out.is_relative_to(k)
 assert h(k/'SCOPED-MANIFEST.json')=='652a0a9cb48105719390183a9e16bd5872f82321bf09b36f4e703f88c70ed5eb'
 c=k/'bind-public-cli-release-v130-next';b=c/'bind';core=k/'bind-v37-flow-fix/bind-core-flow-fix'
 assert h(c/'PACK-MANIFEST.json')=='239b248965c64292cf624890ca628ee443d3dc32ab7379c795aeb877133a0921'
 assert h(b)=='ac80df3452fe62408397502ee5885a3a1bc10fa05b6517178e8bc8e8ce737f94'and h(core)=='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
 assert h(wire)=='80b9f1b2f3579ae4f8a429e631e1e933c538804651e9607f915662f60818b28c'
 sys.path[:0]=[str(c),str(k/'bind-flat-authority-next/src')]
 runpy.run_path(str(b),run_name='structured_check')
 import standard_direct_large as d
 s=json.loads(wire.read_bytes());_,defs=d.up.views(s);pr=d.tp.initial(d.bn.port_view(defs));g=d.direct_from_wire(s,pr);w,p,_=d.wire_from_direct(g)
 assert d.canon(w)==d.canon(s) and d.canon(p)==d.canon(pr)
 out.mkdir(mode=0o700);(out/'canonical.json').open('xb').write(d.canon(g));(out/'transport.json').open('xb').write(d.canon(d.up.lower(w)))
 assert h(out/'canonical.json')=='fb2f2301f28c31f7fdf588aa20b1d78234cf967c80c59fb25c299bd3103007f1'
 def run(name,cmd):
  p=subprocess.run(list(map(str,cmd)),capture_output=True,timeout=120,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
  (out/(name+'.json')).open('xb').write(p.stdout)
  assert p.returncode==0 and not p.stderr
  return json.loads(p.stdout)
 checked=run('check',[b,'check','--standard','bind-0.1','--source',out/'canonical.json'])
 translated=run('translate',[core,'translate',out/'transport.json','--expect-source-sha',h(out/'transport.json')])
 raw=json.dumps(translated['ir'],sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
 (out/'checked-ir.json').open('xb').write(raw)
 ih=h(out/'checked-ir.json');assert ih=='fd4b4a613281f034fb26fdd12d7f969c73aa7f67fffce0ea4aac0718fb51a8b8'==translated['checked_ir_sha256']==checked['core']['checked_ir_sha256']
 ir=run('check-ir',[core,'check-ir',out/'checked-ir.json','--expect-ir-sha',ih])
 assert checked['ok'] and translated['ok'] and ir['ok']
 print(json.dumps({'ok':True,'business_accepted':False,'authority_created':False,'native':False,'checked_ir_sha256':ih}))
if __name__=='__main__':main()
