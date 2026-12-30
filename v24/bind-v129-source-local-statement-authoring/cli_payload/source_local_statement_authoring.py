"""Explicit current-Pin authoring capability, separate from the original engine.
No approval inferred, no Store migration, no direct publication.
"""
from pathlib import Path
import copy,re,hashlib
from flat_profile import need,pin,sha,canon
import source_local_locked as old
import standard_locked_import as locks
import standard_direct_large as direct
import standard_statement_project as statement
PINS={'source_local_locked.py':'874e319637bd6705273df9684c06b203b9d0adf434728cf45327c0ac4cd4c9f8','standard_locked_import.py':'c19bc2ba0e3bb6c943b57aece4a1692dc287c3545c491e390d4c88f6453cb213','standard_direct_large.py':'2cd8e8ccbeb450fc5507bad493c531cadbbaacde67ecbd85c42b8db574bb0d08','standard_statement_project.py':'91582ac7dba4257077942bce860122c33b7c15f4b56914a10ce7a1406d4778ba'}
SCHEMA='bind-local-source-statement-authoring-locator-v1'
REVIEW='bind-local-source-statement-text-review-v1'
OP='standard_statement_insert_v1'
SCOPE='one explicit app-owned top-level i64 equality guard returning explicitly chosen i64; original full Gate/CAS only'
def raw(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def exact_components():
 here=Path(__file__).resolve().parent
 for m in (old,locks,direct,statement):
  p=Path(m.__file__).resolve();need(p.parent==here and raw(p)==PINS[p.name],'E_ENGINE','exact original authoring component differs')
def cap_doc(loc,locraw,dbnode,s,planner_sha):
 return {'schema':SCHEMA,'original_locator':str(loc),'original_locator_raw_sha256':hashlib.sha256(locraw).hexdigest(),'database_identity':list(dbnode),'program':pin(s),'engine_pins_sha256':sha(s['engine_pins']),'approved_spec_sha256':s['approved_spec_sha'],'lock_provenance_sha256':sha(s['relation_report']['library_lock_provenance']),'authoring_component_sha256':planner_sha,'scope':SCOPE,'explicit_local_authoring_authorization':True,'business_approval_granted':False}
def cap_verify(cap,loc,locraw,dbnode,s,planner_sha):
 need(type(cap)is dict and canon(cap)==canon(cap_doc(loc,locraw,dbnode,s,planner_sha)),'E_STALE','exact explicitly adopted current authoring capability differs')
def i64(x):return type(x)is int and -(1<<63)<=x<(1<<63)
def guard_statement(x,fn):
 need(type(x)is dict and set(x)=={'op','mode','cond','body'}and x['op']=='activate'and x['mode']=='once'and type(x['body'])is list and len(x['body'])==1,'E_SCOPE','one explicit equality guard only')
 q=x['cond'];r=x['body'][0]
 need(type(q)is dict and set(q)=={'op','name','args'}and q['op']=='prim'and q['name']=='eq'and type(q['args'])is list and len(q['args'])==2 and type(r)is dict and set(r)=={'op','value'}and r['op']=='end','E_SCOPE','exact top-level equality guard returning i64')
 a,b=q['args'];v=r['value'];need(type(a)is dict and set(a)=={'op','id'}and a['op']=='ref'and type(a['id'])is str and a['id'] in fn['ports'] and fn['ports'][a['id']]['type']=='i64'and fn.get('returns')=='i64','E_SCOPE','exact selected own i64 formal and return type')
 need(all(type(z)is dict and set(z)=={'op','value'}and z['op']=='const'and i64(z['value'])for z in (b,v)),'E_TYPE','explicit i64 equality and return values')
class AuthorizedStatementProfile(old.LocalProfile):
 """Only constructed by explicit authenticated capability dispatcher.
 Frozen original LocalEngine and all inherited validation/publication hooks.
 """
 def __init__(self,policy,attestation,expected,cap,planner_sha):
  super().__init__(policy,attestation,expected);exact_components();self.cap=copy.deepcopy(cap);self.planner_sha=planner_sha
 def plan(self,s,req):
  exact_components();need(self.cap['program']==pin(s) and self.cap['authoring_component_sha256']==self.planner_sha and self.cap['engine_pins_sha256']==sha(s['engine_pins'])and self.cap['approved_spec_sha256']==s['approved_spec_sha']and self.cap['lock_provenance_sha256']==sha(s['relation_report']['library_lock_provenance']),'E_STALE','exact original current capability binding')
  need(type(req)is dict and req.get('op')==OP,'E_SCOPE','new authoring capability grants only explicit one-statement insertion; old leaf path unchanged')
  f,path,body,rows=statement.block(s,req.get('block_id'));proof=s['relation_report']['library_lock_provenance'];app=proof['app']
  need(path==('body',)and f.split('::',1)[0]==app['id']+'@'+app['version']and req.get('next_statement_id') is not None,'E_SCOPE','only before an existing immediate top-level app statement')
  fn=direct.canonical_defs(s)[f];guard_statement(req.get('statement'),fn)
  locks.validate(s['source'],proof,direct);b,r,c=statement.edit(s,req);locks.validate(b,proof,direct);old.require_scope(b)
  need(c['definition_id']==f and c['unaffected_identities_preserved'] is True and c['unrelated_statement_order_preserved'] is True and c['retired_node_ids']==[] and s['engine_pins']==self.engine.pins,'E_PIN','original insert identity proof')
  prepared=self.engine.prepare(b,s['revision']+1);tr=self.engine.call(self.engine.lower(b),s['revision']+1,'translate')
  need(tr['checked_ir_sha256']==prepared['check']['checked_ir_sha256']==sha(tr['ir'])and f in {x['id']for x in tr['ir']['functions']},'E_PENDING','original actual independently checked edited owner required')
  report={'schema':'bind-flat-preview-v1','editor_profile':direct.PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':c,'approval_impact':prepared['impact'],'checked_receipt_sha256':sha(prepared['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r,'library_lock_provenance':copy.deepcopy(proof),'explicit_statement_authoring':{'schema':SCHEMA,'capability_sha256':sha(self.cap),'authoring_component_sha256':self.planner_sha,'existing_engine_unchanged':True,'business_approval_granted':False}}
  report['preview_token']=sha(report);return b,prepared,report

def decode(renderer,snapshot,basepin,definition,edited):
 exact_components();p=renderer.Presentation(snapshot,basepin);fn=p.select(definition);proof=snapshot['relation_report']['library_lock_provenance'];app=proof['app'];need(definition.split('::',1)[0]==app['id']+'@'+app['version']and fn.get('returns')=='i64','E_SCOPE','app-owned i64-returning definition only')
 import argparse
 opts=argparse.Namespace(max_bytes=1024*1024,node_id=None,node_path=None,definition=definition,expected_node_sha=None,show_map=False,output=None)
 view,rc=renderer.execute(opts,snapshot,basepin,lambda _:need(False,'E_ENGINE','unexpected render output'));need(rc==0 and view['ok'],'E_ENGINE','exact original text view')
 original=view['text'];p=renderer.Presentation(snapshot,basepin);lines,_,_=p.selected(definition);basebody='\n'.join(lines)+'\n';need(original.count(basebody)==1,'E_EDIT','one exact rendered definition body required')
 bid=p.identity(['body'],'block');f,path,body,rows=statement.block(snapshot,bid);need(f==definition and path==('body',)and body and len(body)<=256,'E_SCOPE','existing nonempty top-level block only')
 # First header, then old block anchor. Every original statement segment is
 # rendered from its stable location, never guessed from the edited text.
 offsets=[len(lines[0])+1+len(lines[1])+1];rendered=[lines[0],lines[1]]
 for j,x in enumerate(body):
  z=p.stmt(x,['body',j],1);rendered+=z;offsets.append(offsets[-1]+sum(len(v)+1 for v in z))
 need(rendered==lines,'E_ENGINE','original immediate statement rendering differs')
 hits=[];start=original.index(basebody)
 for j,off in enumerate(offsets[:-1]):
  at=start+off;n=len(edited)-len(original)
  if n<=0 or edited[:at]!=original[:at] or edited[at+n:]!=original[at:]:continue
  added=edited[at:at+n]
  for pid,port in fn['ports'].items():
   if port['type']!='i64':continue
   prefix='  if ('+p.port(pid,definition)+' == '
   if not added.startswith(prefix):continue
   z=re.fullmatch(r'(-?(?:0|[1-9][0-9]*))\):\n    return (-?(?:0|[1-9][0-9]*))\n',added[len(prefix):])
   if not z:continue
   a,b=map(int,z.groups())
   if not(i64(a)and i64(b)and str(a)==z[1] and str(b)==z[2]):continue
   req={'op':OP,'block_id':bid,'old_block_sha':sha(body),'previous_statement_id':rows[j-1]['statement_id']if j else None,'next_statement_id':rows[j]['statement_id'],'statement':{'op':'activate','mode':'once','cond':{'op':'prim','name':'eq','args':[{'op':'ref','id':pid},{'op':'const','value':a}]},'body':[{'op':'end','value':{'op':'const','value':b}}]}}
   hits.append((req,added))
 need(len(hits)==1,'E_EDIT','exact one new unanchored two-line i64 equality guard before an existing top-level statement; every old byte unchanged')
 req,added=hits[0];candidate,registry,change=statement.edit(snapshot,req)
 cp={**basepin,'source_sha256':sha(candidate)};cs={**snapshot,'source':candidate,'relation_report':{**snapshot['relation_report'],'identity_registry':registry}};pv,rc=renderer.execute(opts,cs,cp,lambda _:need(False,'E_ENGINE','unexpected candidate output'));need(rc==0 and pv['ok'],'E_ENGINE','actual detached renderer')
 # Normalize only the derived header source hash and new statement/block
 # anchors. The candidate display Pin is never an accepted Pin or returned.
 text=pv['text'];oh='# Original ProgramPin revision '+str(basepin['revision'])+' / source '+basepin['source_sha256'];nh='# Original ProgramPin revision '+str(basepin['revision'])+' / source '+cp['source_sha256'];need(text.count(nh)==1,'E_ENGINE','exact prospective header');text=text.replace(nh,oh,1)
 for nid in change['allocated_node_ids']:
  row=registry['live'][nid]
  if row['kind']=='stmt':
   tag='  # '+nid+'\n';need(text.count(tag)==1,'E_ENGINE','exact fresh statement anchor');text=text.replace(tag,'\n',1)
  elif row['kind']=='block':
   tag='    # '+nid+'\n';need(text.count(tag)==1,'E_ENGINE','exact fresh body block anchor');text=text.replace(tag,'',1)
 need(text==edited,'E_DIFF','detached canonical candidate renderer differs outside new derived anchors')
 return req,candidate,registry,change,{'original_view_sha256':view['view_sha256'],'edited_draft_sha256':hashlib.sha256(edited.encode()).hexdigest(),'original_block_id':bid,'previous_statement_id':req['previous_statement_id'],'next_statement_id':req['next_statement_id'],'inserted_statement_id':change['inserted_statement_id'],'allocated_node_ids':change['allocated_node_ids'],'exact_other_text_unchanged':True,'scope':SCOPE}

def derive(renderer,project,snapshot,basepin,definition,edited,cli,cap_path,pf,text_path,rows,next_pin,next_pin_identity,cap):
 req,candidate,registry,change,delta=decode(renderer,snapshot,basepin,definition,edited)
 prior=project.preview(basepin['store_id'],basepin['revision'],basepin['snapshot_sha256'],req)
 proof=snapshot['relation_report']['library_lock_provenance']
 need(prior.get('program')==basepin and prior.get('request')==req and prior.get('candidate_source_sha256')==sha(candidate)and prior.get('status')=='checked_candidate_execution_pending'and type(prior.get('preview_token'))is str and prior.get('identity_registry')==registry and prior.get('change')==change and prior.get('approved_spec_sha256')==snapshot['approved_spec_sha']and prior.get('engine_pins')==snapshot['engine_pins']and prior.get('library_lock_provenance')==proof,'E_PIN','exact original authorized preview, stable allocation, policy and lock')
 need(prior.get('explicit_statement_authoring',{}).get('capability_sha256')==sha(cap),'E_PIN','exact authorized planner evidence')
 inputs=[{'path':str(q),'raw_sha256':hashlib.sha256(r[0]).hexdigest(),'identity':list(r[1])}for q,r in sorted(rows.items(),key=lambda z:str(z[0]))]
 review={'schema':REVIEW,'program':basepin,'locator':str(cap_path),'local_pin':str(pf),'definition':definition,'text_file':str(text_path),'captured_inputs':inputs,'text_delta':delta,'request':req,'candidate_source_sha256':sha(candidate),'original_preview_token':prior['preview_token'],'checked_receipt_sha256':prior['checked_receipt_sha256'],'identity_registry_sha256':sha(registry),'engine_pins_sha256':sha(prior['engine_pins']),'approved_spec_sha256':prior['approved_spec_sha256'],'locked_provenance_sha256':sha(proof),'cli_sha256':raw(cli),'next_pin':str(next_pin),'next_pin_parent_identity':list(next_pin_identity),'approval_granted':False,'committed':False,'scope':SCOPE,'explicit_statement_authoring':prior['explicit_statement_authoring']}
 return review,req,prior,candidate

def check_snapshot(s,review):
 # Original helper checks full source/reg/policy/lock/engine/request/token.
 # Add the distinct authoring evidence which is not an engine pin.
 need(s['relation_report'].get('explicit_statement_authoring')==review['explicit_statement_authoring'],'E_PIN','actual accepted authoring proof differs')
