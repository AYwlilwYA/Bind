from pathlib import Path
import hashlib,json,subprocess,sqlite3,os,sys,copy
D=Path(__file__).resolve().parent
B=Path(sys.argv[1]).resolve(); CLI=Path(sys.argv[2]).resolve();E=Path(sys.argv[3]).resolve();E.mkdir()
F=D/'fixtures';CORE=B/'bind-unified-generics-next/build-combined/bind-core';CS=hashlib.sha256(CORE.read_bytes()).hexdigest();assert CS=='41cdf8fdfedb1267eda7953d8047ab46cb9082b59be3429c83dba10ee7903864'
os.environ['PYTHONDONTWRITEBYTECODE']='1'
canon=lambda x:json.dumps(x,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode()
def save(p,x):p.write_bytes(canon(x));return p
def run(e,name,*argv,fail=None):
 r=subprocess.run([str(CLI),*map(str,argv)],capture_output=True,timeout=120)
 (e/(name+'.json')).write_bytes(r.stdout);(e/(name+'.stderr')).write_bytes(r.stderr)
 x=json.loads(r.stdout)
 assert (r.returncode!=0 and x['code']==fail)if fail else(r.returncode==0 and x['ok']),(name,x,r.stderr)
 return x
def rows(db):
 with sqlite3.connect(db)as c:return {t:c.execute('SELECT * FROM '+t+' ORDER BY 1').fetchall()for t in ('head','history','approved')}
def row_hash(r):
 return {k:hashlib.sha256(canon([[{'bytes_sha256':hashlib.sha256(v).hexdigest()}if isinstance(v,bytes)else v for v in row]for row in vals])).hexdigest()for k,vals in r.items()}
def init(e,source):
 e.mkdir();p=save(e/'base-source.json',source);ws=e/'workspace.json';db=e/'program.sqlite'
 x=run(e,'init','init','--workspace',ws,'--database',db,'--source',p,'--policy',F/'policy.json','--approved-spec-sha256',(F/'policy-sha.txt').read_text().strip(),'--core',CORE,'--core-sha256',CS,'--edit-profile','semantic-edit-v1')
 return db,ws,save(e/'pin.json',x['program'])
def draft(e,ws,pf,name,q,fail=None):
 req=save(e/(name+'-request.json'),q)
 return run(e,name,'signature','draft','--workspace',ws,'--pin',pf,'--request-file',req,fail=fail)
def preview(e,ws,pf,name,x,bindings=None,fail=None):
 if bindings is None:bindings=[]
 b=save(e/(name+'-bindings.json'),{'schema':'bind.signature-bindings-v1','draft_sha256':x['draft_sha256'],'bindings':bindings})
 return run(e,name+'-preview','signature','preview','--workspace',ws,'--pin',pf,'--draft',e/(name+'.json'),'--expect-draft-sha256',x['draft_sha256'],'--bindings',b,fail=fail)
def commit(e,ws,pf,name,x,v,fail=None):
 return run(e,name+'-commit','signature','commit','--workspace',ws,'--pin',pf,'--draft',e/(name+'.json'),'--expect-draft-sha256',x['draft_sha256'],'--bindings',e/(name+'-bindings.json'),'--preview-token',v['preview']['preview_token'],'--candidate-sha256',v['candidate_source_sha256'],fail=fail)
source=json.loads((F/'source.json').read_text());q=json.loads((F/'request.json').read_text())
summary={}
for variant in ('nested-network','nonterminal-cleanup'):
 e=E/variant;s=copy.deepcopy(source)
 if variant=='nonterminal-cleanup':
  n=s['defs']['left']['body'][0];s['defs']['left']['body']=[{'op':'bind','target':'value','value':n['value']},{'op':'end','value':{'op':'ref','id':'value'}}]
 db,ws,pf=init(e,s);before=rows(db);beforehash=row_hash(before)
 p=draft(e,ws,pf,'derived',q);assert len(p['draft']['sites'])==5 and p['draft']['status']=='derived_ready_unchecked'
 assert all(x['new_slot']['status']=='derived_unchecked'for x in p['draft']['sites'])
 w=draft(e,ws,pf,'wrong',json.loads((F/'wrong-request.json').read_text()))
 v=preview(e,ws,pf,'wrong',w);assert v['preview']['status']=='checked_candidate_execution_pending'
 commit(e,ws,pf,'wrong',w,v,fail='E_CONSTRAINT')
 assert rows(db)==before
 badref=draft(e,ws,pf,'badref',json.loads((F/'unknown-port.json').read_text()),fail='E_REFERENCE')
 fake={'site_id':p['draft']['sites'][0]['site_id']};preview(e,ws,pf,'derived',p,[fake],fail='E_EDIT')
 # Original explicit draft remains incomplete without per-site values.
 explicit={k:v for k,v in q.items()if k!='derivation'}
 ex=draft(e,ws,pf,'explicit',explicit);pv=preview(e,ws,pf,'explicit',ex);assert pv['preview']is None and pv['binding_state']['status']=='draft_unbound'
 # Actual valid gate, not merely static preview.
 v=preview(e,ws,pf,'derived',p)
 result=commit(e,ws,pf,'derived',p,v);assert result['program']['revision']==2 and result['gate']['status']=='tested'and len(result['gate']['cases'])==5 and result['gate']['observed_guards']==['Report.sum']
 finalpf=save(e/'final-pin.json',result['program'])
 after=rows(db);assert after['approved']==before['approved'] and len(after['history'])==1
 oldsnap=json.loads(after['history'][0][-1]);snap=json.loads(after['head'][0][-1]);assert oldsnap['source']==s
 save(e/'old-snapshot.json',oldsnap);save(e/'committed-snapshot.json',snap)
 changes=result['signature_change']['direct_call_migrations'];assert len(changes)==5
 order=snap['source']['defs']['order_probe']['body'];get=[i for i,x in enumerate(order)if isinstance(x['value'],dict)and x['value'].get('name')=='get'];div=[i for i,x in enumerate(order)if isinstance(x['value'],dict)and x['value'].get('name')=='div']
 assert len(get)==len(div)==1 and get[0]<div[0]
 call=next(x['value']for x in order if isinstance(x['value'],dict)and x['value'].get('op')=='call')
 assert [a['port']for a in call['args']]==['b','a','a1']
 assert call['args'][2]['value']['args']==[call['args'][1]['value'],call['args'][0]['value']]
 if variant=='nonterminal-cleanup':
  body=snap['source']['defs']['left']['body'];assert any(x['op']=='bind' and x['value']is None for x in body)
 new=run(e,'new-run','run','--workspace',ws,'--pin',finalpf,'--args','{"x":4,"y":5,"z":6}')
 old=run(e,'old-run','run','--workspace',ws,'--pin',pf,'--historical','--args','{"x":4,"y":5,"z":6}')
 assert new['core']['value']==old['core']['value']==33
 for n,pin,flags in [('new',finalpf,[]),('old',pf,['--historical'])]:
  run(e,n+'-trap','run','--workspace',ws,'--pin',pin,*flags,'--entry','order_probe','--args','{"xs":[],"index":0,"den":0}',fail='E_BOUNDS')
 # Stale old writer cannot commit after new head.
 run(e,'stale','signature','commit','--workspace',ws,'--pin',pf,'--draft',e/'derived.json','--expect-draft-sha256',p['draft_sha256'],'--bindings',e/'derived-bindings.json','--preview-token',v['preview']['preview_token'],'--candidate-sha256',v['candidate_source_sha256'],fail='E_STALE')
 assert rows(db)==after
 save(e/'row-proofs.json',{'before':beforehash,'after':row_hash(after),'wrong_commit_unchanged':True,'approved_unchanged':True})
 summary[variant]={'calls':len(changes),'cases':5,'old_new':33,'both_traps':'E_BOUNDS','old_ops_once_in_order':True,'old_approved_unchanged':True,'wrong_commit':'E_CONSTRAINT','stale':'E_STALE','dynamic_port':'E_REFERENCE','explicit_mode':'draft_unbound','revision':2}
# Approved old fixture extended by unused lazy direct call. It is legal in old
# core; derived planner refuses to pull it out of lazy branch, no candidate.
s=copy.deepcopy(source);s['defs']['lazy']={'params':{'take':'bool','x':'i64','y':'i64'},'returns':'bool','body':[{'op':'end','value':{'op':'prim','name':'and','args':[{'op':'ref','id':'take'},{'op':'prim','name':'eq','args':[{'op':'call','target':'add','args':[{'port':'a','value':{'op':'ref','id':'x'}},{'port':'b','value':{'op':'ref','id':'y'}}]},{'op':'const','value':0}]}]}}]}
e=E/'lazy-refusal';db,ws,pf=init(e,s);old=rows(db)
draft(e,ws,pf,'lazy',q,fail='E_SCOPE');assert rows(db)==old
summary['lazy-refusal']={'draft':'E_SCOPE','program_unchanged':True}
# Actual prior admitted closure/invoke negative fixture: retain old conservative
# no-candidate rule, not an attempt to adapt checked closure/SDK.
s=json.loads((F/'indirect-network.bind.json').read_text());e=E/'indirect-refusal';db,ws,pf=init(e,s);old=rows(db)
x=draft(e,ws,pf,'indirect',q);assert x['draft']['status']=='blocked_unknown_references'
assert {y['reason']for y in x['draft']['blockers']}=={'noncall_reference_requires_separate_migration','dynamic_invocation_unknown'}
v=preview(e,ws,pf,'indirect',x);assert v['preview']is None and v['candidate_source_sha256']is None
assert rows(db)==old
summary['indirect-refusal']={'draft':'blocked_unknown_references','candidate':None,'program_unchanged':True}

save(E/'SUMMARY.json',summary);print(json.dumps(summary))
