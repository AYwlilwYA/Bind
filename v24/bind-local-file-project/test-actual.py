"""Actual original Project + local source-built file provider proof, synthetic only."""
import sys,os,hashlib,json,copy,sqlite3
from pathlib import Path
import local_file_project as L
os.environ['PYTHONDONTWRITEBYTECODE']='1'
repo,context,receipt,prior,root=map(Path,sys.argv[1:])
assert root.parent.is_dir() and not root.exists()
root.mkdir(mode=0o700);os.environ['TMPDIR']=str(root);import tempfile;tempfile.tempdir=str(root)
cli=L.original(repo,context)
P,Q,Project,pin,fs,lib=L.make_adapter(cli,receipt,L.raw(receipt.parent/'build/bind-core'),L.raw(receipt))
from flat_profile import sha,canon,at,Error
import project_text_bootstrap as T
# Exact public libraries from the previous graph formation, not an existing Store.
libraries=root/'library';libraries.mkdir()
sources={
 'Bind.Config.Input@1':('v24/bind-v58-stdlib-config/library/Bind.Config.Input@1.json','a335428e845a0245e48ef9b03c6e0c9c811ed123db25a788368940e153d1f536'),
 'Bind.IO.InputCursor@1':('v24/bind-v43-stdlib-input/library/Bind.IO.InputCursor@1.json','fc8afbddfb2b81736a2914d458ab961e9f354ec58efcb34c7c7d9b5b2105aaad'),
 'Bind.IO.OutputCursor@1':('v24/bind-v44-stdlib-output/library/Bind.IO.OutputCursor@1.json','3e7ed07be09dfd664d3c798c2ccbc9f87a5264e331c70534acc9287688efd13e'),
 'Bind.Std@9':('v24/v15-standard-library/stdlib/Bind.Std@9.json','0e2c2add94c217565bd6d29af1b2d7380b558c4f107f7fb78ae292b960a161d9')}
for n,(rel,h)in sources.items():
 raw=(repo/rel).read_bytes();assert sha(json.loads(raw))==h;(libraries/(n+'.json')).write_bytes(raw)
lock=lib.pin(libraries,sorted(sources));(root/'library.lock.json').write_bytes(canon(lock))
# Rules are formed before actual program execution, independent own synthetic input/output.
def policy(entry,cases):
 return {'schema':'bind-approved-flat-workspace-v1','revision':1,'ordinary_rule_pins':None,'provenance':'independent preauthored synthetic cases, not inferred from candidate execution','cases':[{'id':c['id'],'entry':entry,'args':{},'expected':c['expected']}for c in cases],
 'execution':{'schema':'bind-standard-file-io-scope-v1','grant':'stdlib-stream','effect_ceiling':64,'cases':{c['id']:{'input_hex':c['input_hex'],'output_hex':c['output_hex'],'budget':c['budget']}for c in cases}}}
norm=json.loads((prior/'example-rules.json').read_bytes())['cases']
raws=[('empty',b''),('two-lines',b'a\nb\n'),('unicode','仓库\n'.encode()),('long',b'a'*2100+b'\n'+b'x'*200+b'\n'),('bad-utf8',b'bad\xff')]
stats=[]
for name,data in raws:
 if name=='bad-utf8':out=None;expected={'case':'Error','value':'input'}
 else:
  model={'bytes':len(data),'newlines':data.count(b'\n')};out=canon(model);expected={'case':'Ok','value':{**model,'written':len(out)}}
 stats.append({'id':name,'input_hex':data.hex(),'output_hex':None if out is None else out.hex(),'expected':expected,'budget':5000000})
def draft_project(name,package,entry,source,cases):
 d=root/name;d.mkdir(mode=0o700);(d/'work').mkdir(mode=0o700)
 app,params,_=T.source_draft(source,package,'1',entry,lock,libraries,allow_operator_helpers=False)
 direct,proof=fs.formation(app,entry,lock,libraries)
 doc=policy(package+'@1::'+entry,cases);(d/'independent-policy.json').write_bytes(canon(doc));p=P(doc,sha(doc));profile=Q(p,proof)
 for c in cases:(d/'work'/(c['id']+'.input')).write_bytes(bytes.fromhex(c['input_hex']))
 db=d/'program.sqlite';fd=os.open(db,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);os.close(fd)
 pr=Project(db,p,profile)
 try:s=pr.init(direct)
 finally:pr.close()
 pp=pin(s);(d/'pin1.json').write_bytes(canon(pp))
 assert s['gate']['file_gate_evidence']['native_admitted'] is False and s['relation_report']['editor_profile']==L.PROFILE
 print('INIT',name,len(s['gate']['cases']),pp['revision'],flush=True)
 return d,p,pp
def reopen(d,p,ro=False):return Project(d/'program.sqlite',p,Q(p),readonly=ro,create=False)
def save(name,r): (root/(name+'.json')).write_bytes(canon(r));return r
def live(d,p,pp,case,out,grant='stdlib-stream'):
 pr=reopen(d,p,True)
 try:return L.run_live(pr,pp,case,grant,d/'work',case+'.input',out)
 finally:pr.close()
def refusal(fn,code):
 try:fn()
 except (Error,ValueError,OSError)as e:
  assert getattr(e,'code',None)==code,(code,e,getattr(e,'code',None));return code
 raise AssertionError('should refuse '+code)
# Same adapter accepts two separately authored real file graphs.
a,pa,pina=draft_project('normalize','Local.JsonFile','normalize',(prior/'normalize.bind').read_bytes(),norm)
b,pb,pin1=draft_project('text-stats','Local.TextStats','summarize',(Path(__file__).parent/'text-stats.bind').read_bytes(),stats)
save('normalization-live',live(a,pa,pina,'record','record.output')); assert (a/'work/record.output').read_bytes()==b'{"a":"warehouse","z":1}'
r1=save('stats-r1-live',live(b,pb,pin1,'long','long-r1.output'));expected=canon({'bytes':2302,'newlines':2});assert (b/'work/long-r1.output').read_bytes()==expected
with_read=reopen(b,pb,True)
try:
 s=with_read.head(pin1['store_id']);nodes=with_read.profile.nodes(s,'Local.TextStats@1::summarize')
finally:with_read.close()
n=[x for x in nodes if x['value']=={'op':'const','value':4096}];assert len(n)==1
v=n[0];request={'op':'standard_replace_leaf_v1','node_id':v['node_id'],'old_node_sha':v['old_node_sha'],'value':{'op':'const','value':1024}}
pr=reopen(b,pb)
try:
 preview=pr.preview(pin1['store_id'],pin1['revision'],pin1['snapshot_sha256'],request)
 assert preview['editor_profile']==L.PROFILE and preview['runtime_cases']=='not_run_in_preview'
 s2=pr.commit(pin1['store_id'],pin1['revision'],pin1['snapshot_sha256'],request,preview_token=preview['preview_token'])
 p2=pin(s2);assert p2['revision']==2 and s2['store_id']==s['store_id']and s2['relation_report']['identity_registry']==s['relation_report']['identity_registry']
 assert pr.historical(pin1['store_id'],1,pin1['snapshot_sha256'])==s
 assert refusal(lambda:pr.preview(pin1['store_id'],1,pin1['snapshot_sha256'],request),'E_STALE')=='E_STALE'
 nn=pr.profile.nodes(s2,'Local.TextStats@1::summarize');assert any(x['node_id']==v['node_id']and x['value']=={'op':'const','value':1024}for x in nn)
 bad=[x for x in nn if x['value']=={'op':'const','value':10}];assert len(bad)==1
 q=bad[0];breaking={'op':'standard_replace_leaf_v1','node_id':q['node_id'],'old_node_sha':q['old_node_sha'],'value':{'op':'const','value':11}}
 pbad=pr.preview(p2['store_id'],2,p2['snapshot_sha256'],breaking)
 assert refusal(lambda:pr.commit(p2['store_id'],2,p2['snapshot_sha256'],breaking,preview_token=pbad['preview_token']),'E_VALIDATOR')=='E_VALIDATOR'
 assert pin(pr.head(p2['store_id']))==p2
finally:pr.close()
(b/'pin2.json').write_bytes(canon(p2));save('preview',preview);save('pin-refusal',{'stale':'E_STALE','old_gate':'E_VALIDATOR','head_unchanged':True})
r2=save('stats-r2-live',live(b,pb,p2,'long','long-r2.output'));assert (b/'work/long-r2.output').read_bytes()==expected
assert r1['source']['atomic_output']['read_calls'] < r2['source']['atomic_output']['read_calls']
er=save('stats-error-live',live(b,pb,p2,'bad-utf8','bad.output'));assert er['status']=='VERIFIED_ERROR_NO_PUBLICATION' and not (b/'work/bad.output').exists()
assert refusal(lambda:live(b,pb,pin1,'long','old-pin.output'),'E_STALE')=='E_STALE'
assert refusal(lambda:live(b,pb,p2,'long','long-r2.output'),'E_OUTPUT')=='E_OUTPUT'
assert refusal(lambda:live(b,pb,p2,'long','no-grant.output',''),'E_SCOPE')=='E_SCOPE'
assert not (b/'work/old-pin.output').exists()and not(b/'work/no-grant.output').exists()
print(json.dumps({'ok':True,'local_file_profile':L.PROFILE,'programs':2,'revision2':p2['revision'],'stable_node_id':v['node_id'],'read_calls_r1':r1['source']['atomic_output']['read_calls'],'read_calls_r2':r2['source']['atomic_output']['read_calls'],'gate_cases_each':5,'refusals':5,'old_store_history_exact':True,'formal_installation':False,'native':False},ensure_ascii=False),flush=True)
