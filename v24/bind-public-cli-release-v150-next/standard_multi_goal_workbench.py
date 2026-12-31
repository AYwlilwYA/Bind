"""Host-pinned multi-entry goal authoring and read-only actual observation.
Reuses unchanged standard-multi-goal-workflow and GoalStore; no program write,
approval, repair, arbitrary browser-selected path, or second authority.
"""
import base64,html,json,os,re,secrets,subprocess,tempfile
from pathlib import Path
from http.server import BaseHTTPRequestHandler,HTTPServer
from urllib.parse import urlsplit
from experiments.object_view import need,sha,canon,Error
from standard_goal_workflow import raw,read
PINS={'standard_multi_goal_workflow.py': 'd81f36f304e63ed72b427d9111d452c07004218cd946e3836d73c5d6e8535b14', 'standard_goal_wizard.html': 'a987391911ff69d3810524c4e16efa54be426db24cc035abca8c4c7d0dda1f2a', 'standard_goal_wizard.py': '6424dfce8726fb0c32fcb4357c0484ac8998c333e887ab38e8714cae0727d128', 'standard_multi_edit.py': '0fd1df51c9e329c959f3fdbb0d44be3ca4681a2f6cb53c46f37176c2937344d3'}
MAX=128*1024

def register(subs):
 p=subs.add_parser('standard-multi-goal-workbench',help='host-pinned visual per-root goal author and read-only actual observations')
 for k in ('workspace','pin','manifest','analysis-output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--manifest-sha256',required=True);p.add_argument('--allow-draft-save',action='store_true')
 p.add_argument('--allow-repair-preview',action='store_true');p.add_argument('--allow-repair-commit',action='store_true')
 p.add_argument('--port',type=int,default=0);p.add_argument('--loop-backedges',type=int,default=32);p.add_argument('--trace-limit',type=int,default=16384);p.add_argument('--max-witnesses',type=int,default=2)

def encode(p,mime):
 return 'data:'+mime+';base64,'+base64.b64encode(p.read_bytes()).decode()

def serve(a,Workspace,exact_config,read_json,cli):
 cli=Path(cli).resolve();clih=raw(cli);p=a.pin.resolve();w=a.workspace.resolve();man=a.manifest.resolve();mh=raw(man);ph=raw(p)
 cfg=exact_config(w);need(cfg['kind']=='flat'and cfg.get('edit_profile')=='standard-0.1-workbench-direct-multi-entry-edit','E_SCOPE','exact explicit multi-entry editor only')
 need(mh==a.manifest_sha256,'E_PIN','explicit host root/target manifest hash required')
 need(0<=a.port<=65535 and 1<=a.loop_backedges<=32 and 1<=a.trace_limit<=16384 and 0<=a.max_witnesses<=8,'E_RESOURCE','bounded local workbench')
 m=read(man);role_mode=m.get('schema')=='bind.role-multi-goal-workbench-v1';base={'schema','roots','analysis_request','analysis_request_sha256'}
 need(type(m)is dict and set(m)==(base|{'analysis_archive','analysis_archive_sha256','analysis_entry','analysis_target_store_id'}if role_mode else base)and m['schema']in ('bind.multi-goal-workbench-v1','bind.role-multi-goal-workbench-v1')and type(m['roots'])is list and 2<=len(m['roots'])<=(16 if role_mode else 8),'E_INPUT','explicit host ordinary/role root target manifest')
 need(not a.allow_repair_commit or a.allow_repair_preview,'E_SCOPE','explicit repair preview required before commit authorization')
 need(not role_mode or not (a.allow_repair_preview or a.allow_repair_commit),'E_SCOPE','role/archive workbench remains read-only repair')
 workflow='standard-role-goal-workflow'if role_mode else 'standard-multi-goal-workflow'
 ws=Workspace(cfg,write=False)
 try:
  snap=ws.read(read(p));policy=ws.impl.policy
  if role_mode:
   import standard_role_goal_workbench_adapter as role_adapter
   role_adapter.require_scope(ws,snap,cli)
  else:
   import standard_multi_goal_workflow as original
   original.scope(ws,snap,cli)
 finally:ws.close()
 need(all(raw(Path(__file__).with_name(k))==v for k,v in PINS.items()),'E_ENGINE','exact existing workflow and author form')
 token=secrets.token_urlsafe(32);analysis=None;root_catalogs={}
 def run(args,timeout=180):
  need(raw(cli)==clih and raw(man)==mh and raw(p)==ph,'E_STALE','host program/manifest/CLI changed')
  z=subprocess.run([str(cli),*map(str,args)],capture_output=True,timeout=timeout,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
  need(len(z.stdout)<=8*1024*1024,'E_RESOURCE','bounded actual CLI response')
  x=json.loads(z.stdout)
  if z.returncode or not x.get('ok'):raise Error(x.get('code','E_ENGINE'),x.get('error','actual CLI rejected'))
  return x
 def exact_roots():
  x=run(['query','--workspace',w,'--pin',p,'--request',canon({'relation':'standard-entry-points','max_bytes':262144}).decode()])
  need(x['program']==read(p),'E_PIN','exact selected all-root program differs')
  return x
 rinfo=exact_roots();roots=rinfo['multi_entry']['entries'];need(len(roots)==len(m['roots'])and set(roots)=={r['entry']for r in m['roots']},'E_SCOPE','manifest must list every original approved root exactly')
 seen=set();targets={}
 def head(t):
  x=run(['goal','view','--store',t['store'],'--head'])['value']
  need(x['store_id']==t['store_id']and x['target_id']==t['target_id'],'E_PIN','host selected independent goal store identity differs');return x
 for ri,r in enumerate(m['roots']):
  need(set(r)==({'entry','targets','label'}if role_mode else {'entry','targets'})and (not role_mode or type(r['label'])is str and 0<len(r['label'].encode())<=120)and type(r['targets'])is list and 1<=len(r['targets'])<=4,'E_INPUT','bounded explicit target choices per root')
  for ti,t in enumerate(r['targets']):
   need(set(t)=={'label','store','store_id','target_id','allow_draft'}and type(t['label'])is str and 0<len(t['label'].encode())<=120 and type(t['allow_draft'])is bool,'E_INPUT','explicit host target identity and draft scope')
   st=Path(t['store']).resolve();need(st.is_file()and st.stat().st_size<=64*1024*1024 and str(st)not in seen,'E_SCOPE','distinct explicit GoalStore per root/target');seen.add(str(st));t['store']=str(st);h=head(t)
   if h['approved_revision']:
    v=run(['goal','view','--store',st,'--approved','--revision',h['approved_revision']])['value'];need(v['pin']==h and v['payload']['root_def_id']==r['entry'],'E_SCOPE','approved target belongs to another exported root')
   targets[ri,ti]=t
 ar=Path(m['analysis_request']).resolve()if m['analysis_request'] is not None else None;ah=m['analysis_request_sha256']
 need((ar is None)==(ah is None),'E_INPUT','paired optional read-only analysis request SHA')
 contexts={};req=None
 if ar is not None:
  need(raw(ar)==ah and not a.analysis_output.exists(),'E_PIN','exact analysis request and unused evidence path')
  req=read(ar)
  if role_mode:
   # Original V89 request may retain its finite draft family; we NEVER execute
   # it in this mode, only validate archived original baseline receipts.
   need(req['schema']=='bind.standard-role-goal-workflow-v1'and m['analysis_entry']in roots,'E_SCOPE','explicit selected archived role root')
   root=m['analysis_entry'];rr=next(r for r in m['roots']if r['entry']==root);ts=[t for t in rr['targets']if t['store_id']==m['analysis_target_store_id']];need(len(ts)==1,'E_SCOPE','explicit selected role approved target must be declared')
   t=ts[0];contexts={root:{**req,'store':t['store']}}
   archive=Path(m['analysis_archive']).resolve();archive_sha=m['analysis_archive_sha256'];need(archive.is_file()and raw(archive)==archive_sha,'E_PIN','exact host archived actual role evidence required')
  else:
   need(req['schema']=='bind.standard-multi-goal-workflow-v1'and req['candidates']==[]and type(req['contexts'])is list,'E_SCOPE','workbench analysis cannot include repair candidates')
   contexts={c['entry']:c for c in req['contexts']};need(len(contexts)==len(req['contexts'])and set(contexts)==set(roots),'E_SCOPE','all original approved roots explicitly scoped')
  for r in m['roots']:
   if r['entry']not in contexts:continue
   c=contexts[r['entry']];ts=[t for t in r['targets']if t['store']==str(Path(c['store']).resolve())];need(len(ts)==1,'E_SCOPE','analysis GoalStore must be a declared root target')
   h=head(ts[0]);need(h['approved_revision']==c['revision']and h['approved_sha256']==c['approved_sha256']and raw(c['origin_preview'])==c['origin_preview_sha256'],'E_PIN','explicit original approved target/preview differs')
 elif role_mode:
  need(all(m[k]is None for k in ('analysis_archive','analysis_archive_sha256','analysis_entry','analysis_target_store_id')),'E_INPUT','no archived analysis without exact host goal request')
 def current_analysis():
  if analysis is None:return False
  exact_roots();need(raw(ar)==ah,'E_STALE','analysis request changed')
  for r in m['roots']:
   if r['entry']not in contexts:continue
   c=contexts[r['entry']];t=next(t for t in r['targets']if t['store']==str(Path(c['store']).resolve()));h=head(t)
   need(h['approved_sha256']==c['approved_sha256']and h['approved_revision']==c['revision'],'E_STALE','independent approved target changed since actual analysis')
  if role_mode:need(raw(archive)==archive_sha,'E_PIN','archived actual evidence changed')
  else:need(raw(a.analysis_output/'multi-goal-workflow.json')==analysis['report_sha']and raw(a.analysis_output/'baseline/report.json')==analysis['baseline_sha'],'E_PIN','actual analysis evidence changed')
  return True
 need(raw(Path(__file__).with_name('standard_goal_repair_workbench.py'))=='3064923ac7a7fbcc75958bfe7d1ab2b659c1c9553a86826c0c749ff8cf984dfd','E_ENGINE','exact goal repair UI component required')
 from standard_goal_repair_workbench import Repair
 need(not a.allow_repair_preview or ar is not None,'E_SCOPE','exact original all-root analysis request required for repair preview')
 repair=Repair(a,snap,contexts,w,p,run,current_analysis,list(roots))
 def rootcat(ri,ti):
  t=targets[ri,ti];f=m['roots'][ri]['entry'];h=head(t)
  with tempfile.TemporaryDirectory(prefix='bind-multi-goal-cat-')as tmp:
   out=Path(tmp)/'out';x=run([workflow,'catalog','--workspace',w,'--pin',p,'--entry',f,'--output',out]);need(x['catalog']['root_def_id']==f and x['catalog']['program']==read(p)and x['catalog']['checked_ir_sha256']==roots[f]['checked_ir_sha256'],'E_PIN','selected root checked catalog differs')
  root_catalogs[f]=x['catalog']
  return {**x,'goal_head':h,'draft_save_enabled':a.allow_draft_save and t['allow_draft'],'approval_granted':False}
 def author(ri,ti,action,body):
  t=targets[ri,ti];f=m['roots'][ri]['entry'];h=head(t)
  need(type(body)is dict and set(body)==({'form'}if action=='preview'else{'form','preview_sha256'}),'E_INPUT','exact selected root author form only')
  if action=='draft':need(a.allow_draft_save and t['allow_draft'],'E_READONLY','host did not grant draft-save on selected root target')
  with tempfile.TemporaryDirectory(prefix='bind-multi-goal-author-')as td:
   td=Path(td);fp=td/'form.json';fp.write_bytes(canon(body['form']));o=td/'out'
   args=[workflow,action,'--workspace',w,'--pin',p,'--entry',f,'--store',t['store'],'--request',fp,'--request-sha256',raw(fp),'--output',o]
   if action=='draft':args+=['--allow-draft-save','--preview-sha256',body['preview_sha256']]
   x=run(args);need(x['program']==read(p)and x['approval_granted']is False and head(t)==h,'E_PIN','actual author form changed approved head')
   if action=='preview':
    s=o/'target-draft.svg';pr=o/'preview.json';need(raw(s)==x['target_draft_svg_sha256']and read(pr)['preview_sha256']==x['preview_sha256'],'E_PIN','actual authored target SVG/receipt differs')
    x['target_svg_data']=encode(s,'image/svg+xml');x['origin_preview_data']=encode(pr,'application/json');x['origin_preview_raw_sha256']=raw(pr)
   if action=='draft':x['approval_pin_data']='data:application/json;base64,'+base64.b64encode(canon(x['draft_pin'])).decode();x['approval_scope']='independent owner terminal approval required; never browser approval';x['author_form_data']='data:application/json;base64,'+base64.b64encode(canon(body['form'])).decode()
   return x
 def dashboard():
  exact_roots();active=current_analysis()
  rr=[]
  for ri,r in enumerate(m['roots']):
   f=r['entry'];tr=[]
   for ti,t in enumerate(r['targets']):
    h=head(t);tr.append({'target_index':ti,'label':t['label'],'target_id':t['target_id'],'store_id':t['store_id'],'approved_revision':h['approved_revision'],'approved_sha256':h['approved_sha256'],'draft_save_enabled':a.allow_draft_save and t['allow_draft'],'analysis_target':f in contexts and t['store']==str(Path(contexts[f]['store']).resolve())})
   summary={'status':'UNKNOWN','reason':'no actual read-only root analysis yet'}
   if active:
    z=analysis['report']['root_results'][f];st=z['goal_statuses']
    summary={'status':'CONFLICT'if 'conflict'in st else'MATCH'if st and all(v=='observed_match'for v in st)else'UNKNOWN','gate_cases':z['gate_cases'],'gate_verified':z['gate_verified'],'goal_cases':z['goal_cases'],'goal_statuses':st,'coverage':{v:sum(q['status']==v for q in z['coverage'])for v in sorted(set(q['status']for q in z['coverage']))}}
   rr.append({'root_index':ri,'entry':f,**({'display_label':r['label']}if role_mode else{}),'primary':f==rinfo['multi_entry']['primary'],'checked_ir_sha256':roots[f]['checked_ir_sha256'],'targets':tr,'summary':summary})
  return {'ok':True,'program':read(p),'primary':rinfo['multi_entry']['primary'],'roots':rr,'analysis_enabled':ar is not None,'analysis_performed':active,'observation_mode':'ARCHIVED_NOT_RERUN'if role_mode else 'ACTUAL_RERUN','repair_preview_enabled':repair.enabled(),'scope':'root/target identity is fixed by host; no approval, repair, source publication'}
 def analyze():
  nonlocal analysis
  need(ar is not None and raw(ar)==ah,'E_READONLY','host did not authorize read-only actual analysis')
  if analysis is not None:need(current_analysis(),'E_STALE','actual analysis changed');return dashboard()
  need(not a.analysis_output.exists(),'E_OUTPUT','new evidence directory required')
  if role_mode:
   c=contexts[m['analysis_entry']];v=run(['goal','view','--store',c['store'],'--approved','--revision',c['revision']])['value']
   adapter=role_adapter.Archive(archive,archive_sha,snap,read(p),policy,req,v);proof=adapter.load()
   analysis={'report':{'root_results':adapter.summaries},'baseline':{f:{'rows':rows,'coverage':adapter.summaries[f]['coverage']}for f,rows in adapter.rows.items()},'report_sha':archive_sha,'archive_proof':proof}
   return dashboard()
  x=run(['standard-multi-goal-workflow','analyze','--workspace',w,'--pin',p,'--request',ar,'--request-sha256',ah,'--output',a.analysis_output,'--loop-backedges',a.loop_backedges,'--trace-limit',a.trace_limit,'--max-witnesses',a.max_witnesses],timeout=240)
  rp=a.analysis_output/'multi-goal-workflow.json';bp=a.analysis_output/'baseline/report.json';r=read(rp);b=read(bp)
  need(x['program']==r['program']==read(p)and set(r['all_approved_roots'])==set(roots)==set(b)and r['publication']=='NOT_PUBLISHED'and r['proposal'] is None and r['candidates']==[],'E_PIN','actual all-root read-only result differs')
  analysis={'report':r,'baseline':b,'report_sha':raw(rp),'baseline_sha':raw(bp)}
  return dashboard()
 def flow(ri,ci=None):
  need(current_analysis(),'E_SCOPE','no actual analysis available')
  f=m['roots'][ri]['entry'];z=analysis['baseline'][f]
  cat=root_catalogs.get(f)
  if cat is None:cat=rootcat(ri,0)['catalog']
  cmap={(q['definition'],q['pc'],q['source_path']):q.get('node_id')for q in cat['retained_sites']}if role_mode else {(q['selector']['def_id'],q.get('pc'),q['selector'].get('source_path')):q.get('node_id')for q in cat['choices']if q['kind']=='branch_condition'}
  rows=[]
  for i,c in enumerate(z['rows']):
   q=c['goal'];r=c['actual'];rows.append({'case_index':i,'gate_case':c['gate_case'],'goal_case':c['goal_case'],'args':c['args'],'actual_status':r['status'],'actual_value':r.get('actual_value')if role_mode else r.get('value'),'goal_status':q['status'],'witness':c.get('witness',False)})
  cov=z['coverage']if role_mode else [{**q,'node_id':cmap.get((q['definition'],q['pc'],q['path']))}for q in z['coverage']];need(all((q['definition'],q['pc'],q['source_path'])in cmap and cmap[(q['definition'],q['pc'],q['source_path'])]==q['node_id'] for q in cov)if role_mode else all(q['node_id'] is not None for q in cov),'E_PIN','actual coverage lacks exact current root identity')
  if ci is None:return {'ok':True,'entry':f,'cases':rows,'coverage':cov,'analysis_report_sha256':analysis['report_sha'],'scope':'archived actual retained root evidence revalidated, not rerun; unknown is not unreachable'if role_mode else'observed root only; unknown is not unreachable'}
  need(0<=ci<len(rows),'E_INPUT','selected actual root case')
  c=z['rows'][ci];r=c['actual'];g=c['goal'];result={'ok':True,'entry':f,'case':rows[ci],'goal':g,'analysis_report_sha256':analysis['report_sha'],'path':[],'flow_svg':None,'scope':'archived actual retained branch/match order, not rerun, not full dispatch or causal provenance'if role_mode else'actual observed chronological branch path, not causal inference or whole-program proof'}
  if r['status']!=('VERIFIED_RETAINED_DECISIONS'if role_mode else'VERIFIED_COMPLETE'):return result
  if role_mode:
   path=[x for x in r['events']if x['kind']in ('branch','match')];keep=path[:96];need(all((x['definition'],x['pc'],x['path'])in cmap for x in keep),'E_PIN','retained role decision lacks exact current checked locator');result['path']=[{'definition':x['definition'],'pc':x['pc'],'source_path':x['path'],'kind':x['kind'],'value':x['condition']if x['kind']=='branch'else x['case'],'node_id':cmap.get((x['definition'],x['pc'],x['path']))}for x in keep]
  else:
   path=r['branch_path'];keep=path[:96];result['path']=[{'definition':x[0],'pc':x[1],'source_path':x[2],'condition':x[3],'node_id':cmap.get((x[0],x[1],x[2]))}for x in keep];need(all(q['node_id'] is not None for q in result['path']),'E_PIN','actual branch occurrence lacks exact stable current identity')
  result['omitted_occurrences']=len(path)-len(keep)
  # Draw only already verified actual ordered occurrences. No invented edges.
  lines=['digraph observed {rankdir=TB; node [shape=box];']
  def label(n,s,color):lines.append(n+' [label='+json.dumps(s,ensure_ascii=False)+',color='+color+'];')
  label('entry',f,'blue');prev='entry'
  for i,q in enumerate(result['path']):
   n='n'+str(i);detail=(q['kind']+' '+str(q['value']))if role_mode else('True'if q['condition']else'False');label(n,f"{q['node_id'] or ('generated transport'if role_mode else'unmapped')} · PC {q['pc']} · {detail}",'blue');lines.append(prev+' -> '+n+';');prev=n
  if result['omitted_occurrences']:label('omitted',f"{result['omitted_occurrences']} occurrences omitted",'gray');lines.append(prev+' -> omitted;');prev='omitted'
  label('result','Observed result '+str(r['actual_value']if role_mode else r['value'])+' / goal '+g['status'],'red'if g['status']=='conflict'else'green'if g['status']=='observed_match'else'gray');lines.append(prev+' -> result; }')
  with tempfile.TemporaryDirectory(prefix='bind-multi-goal-svg-')as d:
   d=Path(d);dp=d/'path.dot';sp=d/'path.svg';dp.write_text('\n'.join(lines));q=subprocess.run(['dot','-Tsvg',str(dp),'-o',str(sp)],capture_output=True,timeout=20,env={**os.environ,'XDG_CACHE_HOME':str(d)});need(q.returncode==0 and sp.is_file(),'E_RENDER','actual path SVG unavailable');result['flow_svg']=encode(sp,'image/svg+xml')
  return result
 def page(ri,ti):
  t=targets[ri,ti];f=m['roots'][ri]['entry'];head(t);exact_roots()
  s=Path(__file__).with_name('standard_goal_wizard.html').read_text()
  s=s.replace('@@TOKEN@@',token)
  s=s.replace('model.draft_pin=x.draft_pin;','model.draft_pin=x.draft_pin;if(x.approval_pin_data){$(\'graph\').append(el(\'a\',{href:x.approval_pin_data,download:\'bind-goal-draft-pin.json\',textContent:\'下载精确草案批准材料（交独立负责人，不在浏览器输入私钥）\'}));$(\'graph\').append(el(\'a\',{href:x.author_form_data,download:\'bind-goal-author-form.json\',textContent:\'下载原输入与期望（用于后续独立目标对齐）\'}))};')
  for k in ('catalog','preview','draft'):s=s.replace("'/api/"+k+"'","'/api/root/"+str(ri)+"/"+str(ti)+"/"+k+"'")
  s=s.replace('<main>','<main><section class="card"><a href="/">返回多入口目标工作台</a> · '+html.escape((m['roots'][ri]['label']+' · ' if role_mode else '')+f)+' · '+html.escape(t['label'])+' · 仅独立未批准草案</section>',1)
  return s
 home=Path(__file__).with_name('standard_multi_goal_workbench.html').read_text().replace('@@TOKEN@@',token)
 class H(BaseHTTPRequestHandler):
  def log_message(self,*args):pass
  def valid(self):return self.headers.get('Host')in (f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}')
  def send(self,x,status=200):
   b=canon(x);need(len(b)<=4*1024*1024,'E_RESOURCE','bounded browser response');self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
  def web(self,s):
   b=s.encode();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; connect-src 'self'; frame-ancestors 'none'");self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
  def fail(self,e):self.send({'ok':False,'code':getattr(e,'code','E_INPUT'),'error':str(e)},400)
  def do_GET(self):
   if not self.valid():self.send({'ok':False,'code':'E_SCOPE','error':'fixed loopback host only'},403);return
   try:
    if self.path=='/':self.web(home);return
    q=re.fullmatch(r'/author/(\d+)/(\d+)',self.path)
    if q:
     ri,ti=map(int,q.groups());need((ri,ti)in targets,'E_SCOPE','declared root target only');self.web(page(ri,ti));return
    if self.headers.get('X-Bind-Wizard')!=token:self.send({'ok':False,'code':'E_SCOPE','error':'local workbench token required'},403);return
    if self.path=='/api/roots':self.send(dashboard());return
    if self.path=='/api/repair/sites':self.send({'ok':True,'sites':repair.sites(analysis)});return
    q=re.fullmatch(r'/api/root/(\d+)/(\d+)/catalog',self.path)
    if q:
     ri,ti=map(int,q.groups());need((ri,ti)in targets,'E_SCOPE','declared root target only');self.send(rootcat(ri,ti));return
    q=re.fullmatch(r'/api/root/(\d+)/flow(?:/(\d+))?',self.path)
    if q:
     ri=int(q[1]);need(0<=ri<len(m['roots']),'E_SCOPE','declared root only');self.send(flow(ri,int(q[2])if q[2]is not None else None));return
    raise Error('E_SCOPE','unknown local route')
   except Exception as e:self.fail(e)
  def do_POST(self):
   if not self.valid()or self.headers.get('X-Bind-Wizard')!=token:self.send({'ok':False,'code':'E_SCOPE','error':'fixed host and local token required'},403);return
   try:
    n=int(self.headers.get('Content-Length','0'));need(0<n<=MAX,'E_RESOURCE','bounded request body');body=json.loads(self.rfile.read(n))
    if self.path=='/api/repair/preview':self.send(repair.preview(body,analysis,req));return
    if self.path=='/api/repair/commit':self.send(repair.commit(body));return
    if self.path=='/api/analyze':
     need(body=={},'E_INPUT','host fixed actual read-only analysis only');self.send(analyze());return
    q=re.fullmatch(r'/api/root/(\d+)/(\d+)/(preview|draft)',self.path)
    if q:
     ri,ti=int(q[1]),int(q[2]);need((ri,ti)in targets,'E_SCOPE','declared root target only');self.send(author(ri,ti,q[3],body));return
    raise Error('E_SCOPE','unknown route; no approval, repair, or commit')
   except Exception as e:self.fail(e)
 server=HTTPServer(('127.0.0.1',a.port),H)
 print(json.dumps({'ok':True,'url':f'http://127.0.0.1:{server.server_port}/','scope':'host-pinned multi-root target authoring and read-only actual analysis'},ensure_ascii=False),flush=True)
 try:server.serve_forever()
 except KeyboardInterrupt:pass
 finally:server.server_close()
 return {'ok':True,'status':'workbench_stopped'},0
