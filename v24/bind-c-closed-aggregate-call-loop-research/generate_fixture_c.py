import pathlib,sys,runpy,subprocess,json,hashlib,os
P=pathlib.Path; ADDON=P(__file__).resolve().parent
if len(sys.argv)!=3:raise ValueError('usage: generate_fixture_c.py KIT NEW-FIXTURE-DIRECTORY')
k=P(sys.argv[1]).resolve(strict=True); A=P(sys.argv[2]).resolve(strict=True)
if A.is_relative_to(k)or A.is_relative_to(ADDON.parent):raise ValueError('independent new fixture working directory')
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
need(h(A/'FROZEN-EXPECTED.json')=='c1bc2421518c3e80c6b020bfcb2e2c4cff0df1d7c1b9d80de408017fc5a2f06d','pre-frozen independent model')
need(h(A/'wire.json')=='f8132be88196fd737e843c32f67f1930ee6148aa9991468c4eaf7262005b44b2','pre-frozen own graph')
c=k/'bind-public-cli-release-v130-next'; b=c/'bind'; core=k/'bind-v37-flow-fix/bind-core-flow-fix'
need(h(k/'SCOPED-MANIFEST.json')=='652a0a9cb48105719390183a9e16bd5872f82321bf09b36f4e703f88c70ed5eb','core exact scope')
need(h(c/'PACK-MANIFEST.json')=='239b248965c64292cf624890ca628ee443d3dc32ab7379c795aeb877133a0921','core exact formal')
need(h(b)=='ac80df3452fe62408397502ee5885a3a1bc10fa05b6517178e8bc8e8ce737f94'and h(core)=='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8','core exact executable')
sys.path[:0]=[str(c),str(k/'bind-flat-authority-next/src')]
runpy.run_path(str(b),run_name='aggregate_shape')
import standard_direct_large as d
s=json.loads((A/'wire.json').read_bytes());_,defs=d.up.views(s);pr=d.tp.initial(d.bn.port_view(defs));g=d.direct_from_wire(s,pr);w,p,_=d.wire_from_direct(g)
need(d.canon(w)==d.canon(s)and d.canon(p)==d.canon(pr),'actual direct inverse')
out=A/'checked';out.mkdir();(out/'canonical.json').open('xb').write(d.canon(g));(out/'transport.json').open('xb').write(d.canon(d.up.lower(w)));(out/'registry.json').open('xb').write(d.canon(pr))
def run(name,cmd):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,timeout=120,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
 (out/(name+'.json')).open('xb').write(p.stdout);(out/(name+'.stderr')).open('xb').write(p.stderr)
 need(p.returncode==0 and not p.stderr, name+' actual refusal')
 return json.loads(p.stdout)
checked=run('check',[b,'check','--standard','bind-0.1','--source',out/'canonical.json'])
translated=run('translate',[core,'translate',out/'transport.json','--expect-source-sha',h(out/'transport.json')])
raw=json.dumps(translated['ir'],sort_keys=True,separators=(',',':'),ensure_ascii=False).encode();(out/'checked-ir.json').open('xb').write(raw)
ih=h(out/'checked-ir.json');need(ih==translated['checked_ir_sha256']==checked['core']['checked_ir_sha256'],'actual checked IR identity')
r=run('check-ir',[core,'check-ir',out/'checked-ir.json','--expect-ir-sha',ih]);need(checked['ok']and translated['ok']and r['ok'],'actual checked whole IR')
print('checked',ih,'source',h(out/'canonical.json'),flush=True)
S=ADDON.parent/'bind-v137-derived-c-value-target'
need(h(S/'typed_cfg.py')=='85da15347cee4ac30cc1eb1065bbd25ecaf4794eef5e7e91cde835c7d85e3f0f'and h(S/'emit_c_value.py')=='3a0bab58b1dcd5680c73d859592d91aa83e2d09693dafa009c3471311e061312','exact V137 emitter proof')
sys.path.insert(0,str(S));import typed_cfg as Q,emit_c_value as E
need(Q.can(Q.strict(raw))==raw,'canonical IR')
code,_=E.render(Q.strict(raw));old=code.encode()
# Only chosen actual helper call changes, not preexisting header or source graph.
needle=b'bindw_u8_add_checked(';replace=b'bindw_u8_sub_checked(';need(old.count(needle)==1,'unique actual generated add call')
new=old.replace(needle,replace);need(new.count(replace)==1 and new.replace(replace,needle)==old,'sole C edit inverse')
need(hashlib.sha256(old).hexdigest()=='f964fea0bf6d913668936b1e03b7b6c8e4eea10e00f5749cff4b527c749d41b3' and hashlib.sha256(new).hexdigest()=='a54a8d43dac628155c848fbba0913b6b1f680a603ce665d630de1c8dd949ad5f','exact own call-loop fixture C and edited C')
for name,data in [('original',old),('edited',new)]:
 p=A/name;p.mkdir();(p/'program.c').open('xb').write(data);header=(k/'bind-c-width-bidir-next/bind_checked_width.h').read_bytes();need(hashlib.sha256(header).hexdigest()==E.HEADER_SHA,'exact checked header');(p/'bind_checked_width.h').open('xb').write(header)
print('generated original and sole edited helper call',flush=True)
