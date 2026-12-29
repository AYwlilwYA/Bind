#!/usr/bin/env python3
import json,os,pathlib,subprocess,sys
d=pathlib.Path(__file__).resolve().parent; b=pathlib.Path(sys.argv[1]).resolve(); w=pathlib.Path(sys.argv[2]).absolute();w.mkdir()
fixture=d/'fixtures'
base=[sys.executable,str(d/'component/module_semantics.py'),'--release-root',str(b),'--goal-view',str(fixture/'inventory-goal-approved-view.json'),'--goal-domain',str(fixture/'inventory-interval-domain.json')]
def pair(n):return ['--source',str(fixture/('program-'+n+'.json')),'--lock',str(fixture/('lock-'+n+'.json'))]
def run(cmd,rc):
 p=subprocess.run(cmd,capture_output=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'});x=json.loads(p.stdout);assert p.returncode==rc,(p.returncode,x);return x
def get(i):return json.loads((w/'builds'/f'build-{i:02d}.json').read_text())
r=run(base+sum((pair(n)for n in ('full','full','changed-tag','changed-stock','interface-bad','interface-synced')),[])+['--output',str(w/'builds')],1)
assert r['evidence_completed'] and not r['ok']; (w/'batch.json').write_text(json.dumps(r))
for i,hit,count in [(0,0,39),(1,9,0),(2,8,1),(3,5,5),(4,5,5),(5,6,3)]:
 z=get(i);assert (z['package_hits'],z['actual_projected_root_admissions'])==(hit,count)
 assert z['whole_authority_retained'] and not z['may_publish_program']
 if i!=4:
  assert z['program_static_ok'] and len(z['comparison']['matched'])==63 and not any(z['comparison'][k]for k in ('mismatch','missing','projected_only','projected_conflicting_descriptors'))
  assert [x['status']for x in z['independent_goal_observation']['cases']]==(['match','conflict','match']if i==3 else ['match']*3)
 else:
  assert not z['program_static_ok'] and z['whole']['rejection']['code']=='E_PORT' and z['whole_public_check']['code']=='E_PORT'
  assert {x['package']for x in z['package_checks']if any(not c['ok']for c in x['checks'])}=={'ReleaseConfigImport@1','orders@1','workflow@1'}
  assert all(c['ok']for x in z['package_checks']if x['package']=='stock@1'for c in x['checks'])
assert {x['package']for x in get(2)['package_checks']if not x['cache_hit']}=={'ReleaseConfigImport@1'}
assert {x['package']for x in get(3)['package_checks']if not x['cache_hit']}=={'ReleaseConfigImport@1','stock@1','orders@1','workflow@1'}
for option,name,expected in [('--goal-view','inventory-goal-approved-view.json','exact earlier independent synthetic goal required'),('--goal-domain','inventory-interval-domain.json','exact historical target input domain required')]:
 p=w/('forged-'+name);p.write_bytes((fixture/name).read_bytes()+b' ');cmd=base.copy();cmd[cmd.index(option)+1]=str(p);out=w/('rejected-'+name);x=run(cmd+pair('full')+['--output',str(out)],1);assert x['error']==expected and not out.exists()
cmd=base+pair('full');cmd[cmd.index('--lock')+1]=str(fixture/'lock-changed-tag.json');out=w/'stale-lock';x=run(cmd+['--output',str(out)],1);assert x['error']=='explicit package content/version lock differs' and not list(out.glob('build-*.json'))
x=run(base+pair('full')+['--output',str(w/'builds')],1);assert x['error']=='new output directory required'
print('PASS six actual checker revisions, exact 63-function descriptor comparison, finite prior goal observations, four controls')
