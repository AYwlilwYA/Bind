"""Pinned local graph structural text view and exact single scalar review."""
from pathlib import Path
import argparse,hashlib,shlex
SCHEMA='bind-local-source-text-edit-review-v1'
RENDER_SHA='80ae6460ad17483fbb7729dba1c8fb34959616cbd1f20b6c3c37da80655eec41'
EDIT_SHA='4aa641019b38220d510afd56aa79855cae4044028e5ebc0af551871f9a29fde3'
def register(s):
 p=s.add_parser('text',help='Local exact canonical graph text view and one scalar edit; original Gate/CAS')
 sub=p.add_subparsers(dest='local_text_action',required=True)
 for op in ('view','preview','commit'):
  a=sub.add_parser(op)
  a.add_argument('--locator',required=True,type=Path);a.add_argument('--local-pin',required=True,type=Path)
  if op in ('view','preview'):a.add_argument('--definition',required=True)
  if op=='view':a.add_argument('--output',type=Path,required=True);a.add_argument('--max-bytes',type=int,default=65536)
  if op=='preview':
   a.add_argument('--text-file',required=True,type=Path);a.add_argument('--review',required=True,type=Path);a.add_argument('--next-pin',required=True,type=Path)
  if op in ('preview','commit'):
   a.add_argument('--receipt',choices=('full','compact'),default='full',help='Explicit compact terminal receipt; original full result remains default')
   a.add_argument('--full-receipt',type=Path,help='With --receipt compact, optional NEW exact full original receipt file')
  if op=='commit':a.add_argument('--review',required=True,type=Path);a.add_argument('--review-sha256',required=True)
def load(cli,raw,need):
 for n,h in [('standard_structural_text.py',RENDER_SHA),('standard_text_leaf_edit.py',EDIT_SHA)]:
  p=cli.parent/n;need(p.is_file()and p.resolve()==p and raw(p)==h,'E_ENGINE','exact original text renderer/delta component required')
 import standard_structural_text as renderer,standard_text_leaf_edit as leaf
 return renderer,leaf
def view(renderer,snapshot,pin,definition,max_bytes,need):
 need(type(max_bytes)is int and 1024<=max_bytes<=1024*1024,'E_RESOURCE','bounded structural text response')
 a=argparse.Namespace(max_bytes=max_bytes,node_id=None,node_path=None,definition=definition,expected_node_sha=None,show_map=False,output=None)
 x,rc=renderer.execute(a,snapshot,pin,lambda _:need(False,'E_ENGINE','unexpected original renderer write'))
 need(rc==0 and x.get('ok')and type(x.get('text'))is str,'E_ENGINE','actual original local structural view required')
 return x
def derive(leaf,renderer,project,snapshot,pin,definition,edited,cli,loc,pf,text_path,rows,next_pin,next_pin_identity,canonical,digest,need):
 # Reuse exact original stable scalar span decoder, not a new text parser.
 request,candidate,delta=leaf.select_span(snapshot,pin,definition,edited,canonical,digest)
 prior=project.preview(pin['store_id'],pin['revision'],pin['snapshot_sha256'],request)
 need(prior.get('program')==pin and prior.get('request')==request and prior.get('candidate_source_sha256')==digest(candidate) and prior.get('status')=='checked_candidate_execution_pending'and type(prior.get('preview_token'))is str and prior.get('identity_registry')==snapshot['relation_report']['identity_registry'] and prior.get('approved_spec_sha256')==snapshot['approved_spec_sha']and prior.get('engine_pins')==snapshot['engine_pins'],'E_PIN','actual original local candidate preview/source/registry/policy differs')
 need(request.get('op')=='standard_replace_leaf_v1','E_SCOPE','exact one original stable scalar leaf only')
 import standard_locked_import as locked,standard_direct_large as direct
 proof=snapshot['relation_report']['library_lock_provenance']
 need(canonical(prior.get('library_lock_provenance'))==canonical(proof),'E_PIN','original complete-lock provenance differs in candidate preview')
 locked.validate(candidate,proof,direct)
 inputs=[{'path':str(p),'raw_sha256':hashlib.sha256(r[0]).hexdigest(),'identity':list(r[1])}for p,r in sorted(rows.items(),key=lambda q:str(q[0]))]
 review={'schema':SCHEMA,'program':pin,'locator':str(loc),'local_pin':str(pf),'definition':definition,'text_file':str(text_path),'captured_inputs':inputs,'text_delta':delta,'request':request,'candidate_source_sha256':digest(candidate),'original_preview_token':prior['preview_token'],'checked_receipt_sha256':prior['checked_receipt_sha256'],'identity_registry_sha256':digest(prior['identity_registry']),'engine_pins_sha256':digest(prior['engine_pins']),'approved_spec_sha256':prior['approved_spec_sha256'],'locked_provenance_sha256':digest(snapshot['relation_report']['library_lock_provenance']),'cli_sha256':hashlib.sha256(cli.read_bytes()).hexdigest(),'next_pin':str(next_pin),'next_pin_parent_identity':list(next_pin_identity),'approval_granted':False,'committed':False,'scope':'exact locally built ordinary app-owned scalar edit; original Gate/CAS required'}
 return review,request,prior,candidate
def verify_published(leaf,destination,payload,need):
 # Original bounded regular capture authenticates actual readback inode and
 # bytes. Then check exact output/parent identities against that capture.
 p,identity=destination
 q,_,captured=leaf.text_capture(p,4*1024*1024);st=q.stat();par=p.parent.stat()
 current=(st.st_dev,st.st_ino,st.st_mode,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
 need(q==p and q.resolve()==q and not q.is_symlink() and captured[0]==payload and captured[1]==current and p.parent.resolve()==p.parent and (par.st_dev,par.st_ino,par.st_mode)==identity,'E_OUTPUT','exclusive published text/review bytes, inode or destination changed')
def check_snapshot(s,review,digest,need):
 need(digest(s['source'])==review['candidate_source_sha256'] and s['approved_spec_sha']==review['approved_spec_sha256'] and digest(s['engine_pins'])==review['engine_pins_sha256'] and digest(s['gate']['checked'])==review['checked_receipt_sha256'] and digest(s['relation_report']['identity_registry'])==review['identity_registry_sha256'] and digest(s['relation_report']['library_lock_provenance'])==review['locked_provenance_sha256'] and s['relation_report']['request']==review['request'] and s['relation_report']['preview_token']==review['original_preview_token'],'E_PIN','exact prospective original local Gate/graph/lock differs from reviewed scalar edit')
def start_command(review,review_path,token,cli):
 a=[str(cli),'project','source-local','text','commit','--locator',review['locator'],'--local-pin',review['local_pin'],'--review',str(review_path),'--review-sha256',token]
 return ' '.join(shlex.quote(x)for x in a)
