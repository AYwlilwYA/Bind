import pathlib,sys,runpy,subprocess,json,hashlib,os
P=pathlib.Path; ADDON=P(__file__).resolve().parent
if len(sys.argv)!=4:raise ValueError('usage: check_fixture_imports.py KIT REIMPORT-ROOT NEW-CHECK-OUTPUT')
k=P(sys.argv[1]).resolve(strict=True); S=P(sys.argv[2]).resolve(strict=True); A=P(sys.argv[3]).absolute()
if A.parent.resolve()!=A.parent or A.exists() or A.is_relative_to(k) or A.is_relative_to(ADDON.parent):raise ValueError('new independent output directory required')
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
c=k/'bind-public-cli-release-v130-next';b=c/'bind';core=k/'bind-v37-flow-fix/bind-core-flow-fix'
need(h(k/'SCOPED-MANIFEST.json')=='652a0a9cb48105719390183a9e16bd5872f82321bf09b36f4e703f88c70ed5eb' and h(c/'PACK-MANIFEST.json')=='239b248965c64292cf624890ca628ee443d3dc32ab7379c795aeb877133a0921' and h(b)=='ac80df3452fe62408397502ee5885a3a1bc10fa05b6517178e8bc8e8ce737f94'and h(core)=='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8','exact old actual core and ordinary CLI')
sys.path[:0]=[str(c),str(k/'bind-flat-authority-next/src')]
runpy.run_path(str(b),run_name='aggregate_candidate_check')
import standard_direct_large as d
A.mkdir(mode=0o700)
for name,wh in [('original','d454c3a1bfd63027a93615a0bcf3a0abcf83dc3f08d38cce33ce1d647eb766d7'),('edited','cc47fe619a2720a6d9617a13376a7bda117a11ac6a130393828cad10d57ff288')]:
 wire=S/(name+'-reimport')/'candidate-wire.json';need((wire.parent/'SUCCESS.json').is_file()and h(wire)==wh,'exact fresh imported candidate (success marker)')
 s=json.loads(wire.read_bytes());_,defs=d.up.views(s);pr=d.tp.initial(d.bn.port_view(defs));g=d.direct_from_wire(s,pr);w,p,_=d.wire_from_direct(g)
 need(d.canon(w)==d.canon(s) and d.canon(p)==d.canon(pr),'original exact inverse')
 out=A/name;out.mkdir();(out/'canonical.json').open('xb').write(d.canon(g));(out/'registry.json').open('xb').write(d.canon(pr));(out/'transport.json').open('xb').write(d.canon(d.up.lower(w)))
 def run(label,cmd):
  p=subprocess.run(list(map(str,cmd)),capture_output=True,timeout=120,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
  (out/(label+'.json')).open('xb').write(p.stdout);(out/(label+'.stderr')).open('xb').write(p.stderr)
  need(p.returncode==0 and not p.stderr,label+' actual refusal')
  return json.loads(p.stdout)
 checked=run('check',[b,'check','--standard','bind-0.1','--source',out/'canonical.json'])
 translated=run('translate',[core,'translate',out/'transport.json','--expect-source-sha',h(out/'transport.json')])
 raw=json.dumps(translated['ir'],sort_keys=True,separators=(',',':'),ensure_ascii=False).encode();(out/'checked-ir.json').open('xb').write(raw)
 ih=h(out/'checked-ir.json');need(ih==translated['checked_ir_sha256']==checked['core']['checked_ir_sha256'],'actual checked IR same')
 ir=run('check-ir',[core,'check-ir',out/'checked-ir.json','--expect-ir-sha',ih])
 need(checked['ok']and translated['ok']and ir['ok'],'actual full pure checked candidate')
 print(name,h(out/'canonical.json'),ih,flush=True)
