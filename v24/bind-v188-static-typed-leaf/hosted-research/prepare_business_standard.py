"""Prepare original formal standard candidate and independent synthetic rules, no approval."""
import pathlib,sys,json,hashlib,subprocess,os
P=pathlib.Path;SELF=P(__file__).resolve().parent;H=lambda b:hashlib.sha256(b).hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
kit,gdir=P(sys.argv[1]).resolve(),P(sys.argv[2]).resolve();mode=sys.argv[3]
need(mode in('tally','early'),'exact synthetic rule mode')
pr=json.loads((gdir/'proof.json').read_text());b=(gdir/'graph.json').read_bytes();g=json.loads(b)
expected={'tally':'123415ccbab9c906e14bafe2aac6c504dcd0a3dca5823240d3a85bf10d0d3417','early':'1fdfb5499893c99079529aaa3558f3e20f743aa7c9d8ed8ea9d386a418bfc4d8'}
need(H(b)==pr['new_graph_sha256']==expected[mode],'exact reconstructed research graph for this independent synthetic fixture')
cli=kit/'bind-public-cli-release-v186-next';need(H((cli/'bind').read_bytes())=='8c11a275dcf11eaaeb93aabf6e61d23d53a8b77d8c2f37dc2ba6d1220d4ad01f','exact formal cli')
need(H((cli/'direct_translation_candidate.py').read_bytes())=='1378c7c0149a4f1781533c9b468ab185611653cff2f4728b3a9b7745dd8dc769','exact direct constructor')
sys.path.insert(0,str(cli));import direct_translation_candidate as D
s,m=D.fresh(g,expected_source_sha256=H(b),source_origin_sha=H((gdir/'proof.json').read_bytes()),package='C.GeneratedReimport',version='1',module_map={k:'Core'for k in g['defs']},exports=[g['entry']],entry=g['entry'])
out=gdir/'standard.json';need(not out.exists()and not out.is_symlink(),'new standard output required')
with out.open('x')as f:json.dump(s,f,sort_keys=True,separators=(',',':'),ensure_ascii=False)
q=subprocess.run([str(cli/'bind'),'check','--standard','bind-0.1','--source',str(out)],capture_output=True,timeout=60,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
with (gdir/'standard-check.stdout').open('xb')as f:f.write(q.stdout)
with (gdir/'standard-check.stderr').open('xb')as f:f.write(q.stderr)
z=json.loads(q.stdout);need(q.returncode==0 and z.get('ok')and z['status']=='standard_source_checked_not_business_accepted'and z['business_accepted']is False and z['workspace_created']is False,'actual formal standard preflight')
policy=json.loads((SELF/('policy-'+mode+'.test.json')).read_text());policy['provenance']+=' Separate reconstructed generated-C Graph test project, same independent expected values, not prior approval.'
for c in policy['cases']:c['entry']='C.GeneratedReimport@1::value_root'
with (gdir/'policy.test.json').open('x')as f:json.dump(policy,f,sort_keys=True,separators=(',',':'));f.write('\n')
print(json.dumps({'standard_source_sha256':H(out.read_bytes()),'standard_checked_ir_sha256':z['core']['checked_ir_sha256'],'status':z['status'],'business_accepted':False,'workspace_created':False},sort_keys=True))
