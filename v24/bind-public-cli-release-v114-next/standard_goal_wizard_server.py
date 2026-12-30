"""Explicit loopback host-pinned wizard. Browser has no arbitrary path,
approval/key or source mutation operation; actual CLI validates all drafts."""
from pathlib import Path
import base64,json,os,secrets,subprocess,tempfile
from http.server import BaseHTTPRequestHandler,HTTPServer
from experiments.object_view import need,canon
from standard_goal_wizard import raw,MAX_FORM
from standard_ordinary_goal_scope import GRAPH
def serve(a,Workspace,exact_config,read_json,cli):
 need(0<=a.port<=65535,'E_INPUT','bounded loopback port')
 p=a.pin.resolve();w=a.workspace.resolve();store=a.store.resolve();cli=Path(cli).resolve();clih=raw(cli);token=secrets.token_urlsafe(32)
 graph_origin=exact_config(w).get('edit_profile')==GRAPH
 html=Path(__file__).with_name('standard_goal_wizard.html').read_text().replace('@@TOKEN@@',token)
 def run(action,form=None,preview=None):
  need(raw(cli)==clih,'E_ENGINE','wizard CLI identity changed')
  with tempfile.TemporaryDirectory(prefix='bind-goal-wizard-')as td:
   d=Path(td);out=d/'evidence';cmd=[str(cli),'standard-goal-wizard',action,'--workspace',str(w),'--pin',str(p),'--store',str(store),'--profile',a.profile,'--output',str(out)]
   if form is not None:
    f=d/'form.json';f.write_bytes(canon(form));cmd+=['--request',str(f),'--request-sha256',raw(f)]
   if action=='draft':cmd+=['--allow-draft-save','--preview-sha256',preview]
   try:r=subprocess.run(cmd,capture_output=True,timeout=90,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
   except subprocess.TimeoutExpired:return {'ok':False,'code':'E_TIMEOUT','error':'actual GoalStore wizard command timed out'}
   need(len(r.stdout)<=4*1024*1024 and raw(cli)==clih,'E_ENGINE','bounded exact wizard response')
   x=json.loads(r.stdout)
   if r.returncode or not x.get('ok'):return x
   if action=='preview':
    svg=out/'target-draft.svg';need(svg.is_file()and raw(svg)==x['target_draft_svg_sha256'],'E_PIN','actual draft graph differs');x['target_svg_data']='data:image/svg+xml;base64,'+base64.b64encode(svg.read_bytes()).decode()
    if graph_origin:
     receipt=out/'preview.json';need(receipt.is_file()and receipt.stat().st_size<=MAX_FORM*4,'E_RESOURCE','bounded exact original preview receipt')
     v=json.loads(receipt.read_bytes());need(v['preview_sha256']==x['preview_sha256']and v['document_sha256']==x['document_sha256']and v['approval_granted'] is False,'E_PIN','exact draft preview receipt differs')
     x['origin_preview_raw_sha256']=raw(receipt);x['origin_preview_data']='data:application/json;base64,'+base64.b64encode(receipt.read_bytes()).decode()
   return x
 class H(BaseHTTPRequestHandler):
  def log_message(self,*args):pass
  def send(self,x,code=200):
   b=canon(x);self.send_response(code);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
  def valid(self):return self.headers.get('Host') in (f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}')
  def do_GET(self):
   if not self.valid():self.send({'ok':False,'code':'E_SCOPE','error':'only explicit loopback host'},403);return
   if self.path=='/':
    b=html.encode();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; connect-src 'self'; frame-ancestors 'none'");self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b);return
   if self.path!='/api/catalog'or self.headers.get('X-Bind-Wizard')!=token:self.send({'ok':False,'code':'E_SCOPE','error':'fixed local wizard route/token required'},403);return
   try:x=run('catalog');x['draft_save_enabled']=a.allow_draft_save;self.send(x)
   except Exception as ex:self.send({'ok':False,'code':getattr(ex,'code','E_ENGINE'),'error':str(ex)},400)
  def do_POST(self):
   if not self.valid()or self.headers.get('X-Bind-Wizard')!=token:self.send({'ok':False,'code':'E_SCOPE','error':'fixed host and local wizard token required'},403);return
   try:
    n=int(self.headers.get('Content-Length','0'));need(0<n<=MAX_FORM,'E_RESOURCE','bounded wizard request');x=json.loads(self.rfile.read(n))
    if self.path=='/api/preview':
     need(type(x)is dict and set(x)=={'form'},'E_INPUT','exact preview request');v=run('preview',x['form'])
    elif self.path=='/api/draft':
     need(a.allow_draft_save,'E_READONLY','local host did not grant draft save')
     need(type(x)is dict and set(x)=={'form','preview_sha256'}and type(x['preview_sha256'])is str,'E_INPUT','exact reviewed preview required')
     v=run('draft',x['form'],x['preview_sha256'])
    else:raise ValueError('unknown wizard route; no approval available')
    self.send(v,200 if v.get('ok')else 400)
   except Exception as ex:self.send({'ok':False,'code':getattr(ex,'code','E_INPUT'),'error':str(ex)},400)
 server=HTTPServer(('127.0.0.1',a.port),H)
 print(json.dumps({'ok':True,'url':f'http://127.0.0.1:{server.server_port}/','scope':'local fixed independent goal draft wizard; no approval'},ensure_ascii=False),flush=True)
 try:server.serve_forever()
 except KeyboardInterrupt:pass
 finally:server.server_close()
 return {'ok':True,'status':'wizard_stopped'},0
