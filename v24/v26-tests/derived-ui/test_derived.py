from pathlib import Path
import sys,json,threading,subprocess,urllib.request,urllib.error,sqlite3,hashlib,re
sys.path.insert(0,str(Path('studio').resolve()))
import studio
B=Path('studio/bind').resolve();CORE=Path('bind-unified-generics-next/build-combined/bind-core').resolve();CS=studio.rawsha(CORE)
F=Path('fixtures').resolve()
def cli(*args,fail=None):
 r=subprocess.run([str(B),*map(str,args)],capture_output=True,timeout=90);x=json.loads(r.stdout)
 assert (r.returncode!=0 and x['code']==fail)if fail else (r.returncode==0 and x['ok']),(args,x,r.stderr)
 return x
def init(dir,source):
 p=Path(dir);p.mkdir();db=p/'program.sqlite';cfg=p/'workspace.json'
 x=cli('init','--workspace',cfg,'--database',db,'--source',F/source,'--policy',F/'policy.json','--approved-spec-sha256',(F/'policy-sha.txt').read_text().strip(),'--core',CORE,'--core-sha256',CS,'--edit-profile','semantic-edit-v1')
 return cfg,db,x['program']
def read_rows(db):
 with sqlite3.connect(db)as c:return {k:c.execute('SELECT * FROM '+k+' ORDER BY 1').fetchall() for k in ('head','history','approved')}
def start(cfg,*options):
 s=studio.make_server(studio.parser().parse_args(['--workspace',str(cfg),*options]));threading.Thread(target=s.serve_forever,daemon=True).start();return s
def close(s):s.shutdown();s.server_close()
def req(s,path,body=None,token=None):
 h={}if body is None else {'Content-Type':'application/json','Origin':s.origin,'X-Editor-Token':token}
 try:r=urllib.request.urlopen(urllib.request.Request(s.origin+path,data=None if body is None else studio.canonical(body),headers=h))
 except urllib.error.HTTPError as e:r=e
 return r.status,json.loads(r.read())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
cfg,db,pin=init('actual','source.json')
base=read_rows(db)
s=start(cfg,'--allow-commit','--allow-run','--allow-note-edit')
try:
 ids={m[1]:m[0] for m in re.findall(r'<([a-z][a-z0-9]*)[^>]*?\bid="([^"]+)"',Path('studio/static/index.html').read_text())}
 r=subprocess.run(['node','dom_derived.js',s.origin,json.dumps(ids)],capture_output=True,text=True,timeout=240)
 Path('actual/node.stdout').write_text(r.stdout);Path('actual/node.stderr').write_text(r.stderr)
 print(r.stderr);assert r.returncode==0
 dom=json.loads(r.stdout);assert dom['revision']==2;status,session=req(s,'/api/session');assert status==200
 status,stale=req(s,'/api/signature-commit',dom['commit_packet'],session['token']);assert status==409 and stale['code']=='E_STALE'
 status,csrf=req(s,'/api/signature-commit',dom['commit_packet'],'wrong');assert status==403
finally:close(s)
after=read_rows(db);assert base['approved']==after['approved'] and len(after['history'])==1
old=json.loads(after['history'][0][-1]);now=json.loads(after['head'][0][-1]);assert old['source']==json.load(open(F/'source.json'))
assert now['gate']['status']=='tested' and len(now['gate']['cases'])==5 and now['gate']['observed_guards']==['Report.sum']
finalpin=session['program'];p=Path('actual/final-pin.json');p.write_bytes(studio.canonical(finalpin))
trap=cli('run','--workspace',cfg,'--pin',p,'--entry','order_probe','--args','{"xs":[],"index":0,"den":0}',fail='E_BOUNDS')
# HTTP negative: actual known dynamic reference remains an explicit blocker.
cfg2,db2,pin2=init('indirect','indirect-network.bind.json');old2=read_rows(db2)
s=start(cfg2,'--allow-commit')
try:
 _,session=req(s,'/api/session')
 d=s.studio.definition(pin2,'add')
 selection=next(x for x in d['display']['semantic_positions']['rows'] if x['relative_path']==['body',0,'value'])
 form={'pin':pin2,'request':{'definition_id':'add','expected_definition_sha':d['definition']['fingerprint'],'port_id':'a1','type_json':'"i64"','display_order':['a','a1','b'],'body_edit':{'relative_path':['body',0,'value'],'old_node_sha':selection['node_sha'],'value_json':'{"op":"ref","id":"a1"}'},'derivation_json':'{"op":"prim","name":"add","args":[{"op":"ref","id":"a"},{"op":"ref","id":"b"}]}'}}
 status,x=req(s,'/api/signature-draft',form,session['token']);assert status==200,x
 assert x['draft']['status']=='blocked_unknown_references' and x['draft']['blockers']
 packet={'pin':pin2,'draft_json':x['draft_json'],'draft_sha256':x['draft_sha256'],'bindings':[]}
 status,blocked=req(s,'/api/signature-preview',packet,session['token']);assert status==200 and blocked['preview']is None and blocked['candidate_source_sha256']is None
 form['request']['derivation_json']='{"op":"ref","id":"missing"}'
 status,unknown=req(s,'/api/signature-draft',form,session['token']);assert status!=200 and unknown['code']=='E_REFERENCE'
finally:close(s)
assert read_rows(db2)==old2
summary={'ok':True,'dom':dom,'actual_old_approved_preserved':True,'stale':stale,'csrf':csrf,'trap':trap,'indirect':blocked,'unknown_port':unknown,'indirect_unchanged':True}
Path('SUMMARY.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2));print('PASS derived HTTP DOM, actual business gate, new/old execution, note, negative controls')
