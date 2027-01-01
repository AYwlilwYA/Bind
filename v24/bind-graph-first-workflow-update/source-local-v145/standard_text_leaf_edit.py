"""Exact pinned text delta -> existing stable-node Project operation.
No new language parser, engine, editor profile, policy or authority.
"""
import argparse,copy,hashlib,json,os,stat,sqlite3
from pathlib import Path
from text_projection import TextRefusal,need
PINS={'node_edit_profile':'61c4cbc8ab7c8c026d1d1e234d48b56cfdcc2765c23a307a6ce89530a4a3aa17','text_projection':'56715ea957217f40624fdba927c42cdca2b9e19fad4e0e6a2fe97a699cc84bd7','standard_structural_text':'80ae6460ad17483fbb7729dba1c8fb34959616cbd1f20b6c3c37da80655eec41','standard_direct_large':'2cd8e8ccbeb450fc5507bad493c531cadbbaacde67ecbd85c42b8db574bb0d08','standard_locked_project':'bfb2f9a0907f3fa77e043e1e068c33dfefd40c3952e6e456a039df54d394c14d','standard_graph_move':'78dee46c59695f84357e0f16b302e08522b10c11cd0fd780e2adc92da300c433'}
MAX_TEXT=1024*1024
MAX_LEAVES=4096
def module(m):
 p=Path(m.__file__).resolve();need(p==Path(__file__).resolve().parent/(m.__name__+'.py') and hashlib.sha256(p.read_bytes()).hexdigest()==PINS[m.__name__],'E_ENGINE','exact original text/editor component differs')
def text_capture(path,limit=4*1024*1024):
 path=Path(path).absolute();need(path.resolve()==path,'E_INPUT','exact regular local draft path (no symlink) required')
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 def identity(s):return(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
 try:
  before=os.fstat(fd);need(stat.S_ISREG(before.st_mode)and before.st_size<=limit,'E_RESOURCE','bounded regular text file required')
  with os.fdopen(fd,'rb',closefd=False)as f:data=f.read(limit+1)
  after=os.fstat(fd);need(len(data)<=limit and identity(before)==identity(after)==identity(path.stat())and path.resolve()==path,'E_STALE','text draft changed during capture')
  try:text=data.decode('utf8')
  except UnicodeError:raise TextRefusal('E_TEXT','valid UTF-8 text draft required')
  return path,text,(data,identity(before))
 finally:os.close(fd)
def text_guard(path,captured,limit=4*1024*1024):
 _,_,raw=text_capture(path,limit);need(raw==captured,'E_STALE','exact text draft bytes or identity changed')
def accepted_text_candidate(ws,basepin,new,request,candidate,prior,canon,sha):
 # An actual verified accepted snapshot is the only recovery evidence.
 # Existing ordinary immutable policy still admits historic snapshot checks.
 need(type(new)is dict and new.get('store_id')==basepin['store_id'] and type(new.get('revision'))is int and new['revision']==basepin['revision']+1 and new.get('source_sha256')==sha(candidate),'E_GATE','candidate accepted Pin differs from exact intended edit')
 s=ws.read(new,historical=True);gate=s['gate'];report=s['relation_report']
 need(canon(ws.flat_pin(s))==canon(new) and s['parent']==basepin['snapshot_sha256'] and canon(s['source'])==canon(candidate) and s['approved_spec_sha']==prior['approved_spec_sha256'] and s['engine_pins']==prior['engine_pins'] and canon(report.get('request'))==canon(request) and report.get('preview_token')==prior['preview_token'] and canon(report['identity_registry'])==canon(prior['identity_registry']) and gate['status']=='tested' and gate['program_sha']==sha(candidate) and gate['spec_sha']==prior['approved_spec_sha256'] and sha(gate['checked'])==prior['checked_receipt_sha256'],'E_GATE','actual accepted snapshot, original request/registry/checked Gate differs')
 return gate
def post_edit_outcome(ws,basepin,new,request,candidate,prior,error,canon,sha,result):
 actual=None;gate=None
 try:
  actual=new if new is not None else ws.head_pin()
  gate=accepted_text_candidate(ws,basepin,actual,request,candidate,prior,canon,sha)
 except Exception:actual=None
 if actual is not None:
  return {**result,'ok':False,'code':'E_POSTCOMMIT','error':str(error)[:500],'status':'committed_recovery_required','committed':True,'new_program':actual,'gate':gate,'publication':'verified_actual_accepted_snapshot','retry_same_proposal':False,'next':'Use the verified accepted new ProgramPin; do not repeat the old proposal.'},1
 return {**result,'ok':False,'code':'E_COMMIT_UNCONFIRMED','error':str(error)[:500],'status':'commit_state_unconfirmed','committed':None,'publication':'indeterminate_actual_authority','retry_same_proposal':False,'next':'Inspect the actual current authority and history before creating another proposal; do not repeat the old request.'},1
def pin_destination(path,installed_root):
 dest=Path(path).absolute();parent=dest.parent
 need(parent.is_dir()and parent.resolve()==parent and not os.path.lexists(dest)and dest.resolve()==dest and not dest.is_relative_to(Path(installed_root).resolve()),'E_OUTPUT','new absent Pin path outside installed kit; no original commit requested')
 s=parent.stat();need(stat.S_ISDIR(s.st_mode),'E_OUTPUT','exact existing Pin destination directory required')
 return dest,(s.st_dev,s.st_ino,s.st_mode)
def pin_destination_guard(output):
 if output is None:return
 dest,identity=output;parent=dest.parent;s=parent.stat()
 need(parent.resolve()==parent and (s.st_dev,s.st_ino,s.st_mode)==identity and not os.path.lexists(dest)and dest.resolve()==dest,'E_OUTPUT','Pin output path occupied or changed; no original commit requested')
def save_accepted_pin(x,rc,output,publish_files,canon):
 if output is None:return x,rc
 # Original commit helper has already verified exact actual accepted snapshot.
 # Never use the later head or old base program field as the new Pin.
 if x.get('committed') is not True:return x,rc
 dest,identity=output;new=x.get('new_program')
 if not(type(new)is dict and set(new)=={'store_id','revision','snapshot_sha256','source_sha256','source_schema'} and type(new['revision'])is int):return {**x,'ok':False,'code':'E_COMMIT_UNCONFIRMED','error':'Exact accepted new ProgramPin not verified; no Pin written; inspect actual authority, do not retry commit','committed':None,'pin_file_written':False,'requested_pin_file':str(dest),'retry_same_proposal':False},1
 try:
  pin_destination_guard(output);raw=canon(new)+b'\n';publish_files([(dest,raw)])
  _,_,captured=text_capture(dest,8192);s=dest.parent.stat()
  need(captured[0]==raw and dest.parent.resolve()==dest.parent and (s.st_dev,s.st_ino,s.st_mode)==identity,'E_OUTPUT','actual exclusive Pin publication bytes or directory differs')
 except Exception as e:
  # DB and file cannot be one atomic transaction. Preserve exact accepted
  # result; don't overwrite a competitor or suggest retrying the CAS.
  return {**x,'ok':False,'code':'E_PIN_PUBLISH_AFTER_COMMIT','error':'Original commit accepted; requested Pin file could not be confirmed; retain exact new_program, do not retry commit','pin_publish_error':str(e)[:500],'committed':True,'pin_file_written':False,'requested_pin_file':str(dest),'retry_same_proposal':False},1
 return {**x,'committed':True,'pin_file_written':True,'next_pin_file':str(dest),'pin_scope':'Exact result of this accepted commit; later head may differ; no old Pin overwritten'},rc

def commit_checked(args,ws,pin,request,candidate,prior,result,path,captured,canon,sha,limit=4*1024*1024,next_pin=None):
 text_guard(path,captured,limit);pin_destination_guard(next_pin)
 try:new,returned_gate=ws.commit(pin,request,args.preview_token,False)
 except Exception as e:
  # A regular original Gate/typing/stale failure remains the actual refusal.
  # For uncertain publication errors, first check the old exact current Pin;
  # only an actually accepted candidate can be marked committed.
  code=getattr(e,'code',None)
  if code in ('E_VALIDATOR','E_STALE','E_TYPE','E_EDIT','E_SCOPE','E_READONLY','E_RECONFIRM','E_PENDING','E_REFERENCE','E_BIND','E_BOUNDS','E_POLICY','E_ENGINE'):raise
  try:old=ws.head_pin()
  except Exception:old=None
  if old is not None and canon(old)==canon(pin):raise
  return post_edit_outcome(ws,pin,None,request,candidate,prior,e,canon,sha,result)
 try:
  gate=accepted_text_candidate(ws,pin,new,request,candidate,prior,canon,sha)
  need(canon(gate)==canon(returned_gate),'E_GATE','original committed Gate receipt differs from verified snapshot')
  text_guard(path,captured,limit)
 except Exception as e:return post_edit_outcome(ws,pin,new,request,candidate,prior,e,canon,sha,result)
 return {**result,'new_program':new,'gate':gate,'committed':True,'publication':'published_by_original_Project_Gate_CAS'},0

def legacy_request(ws,snapshot,request,candidate,canon,sha):
 import node_edit_profile as node
 import text_projection
 module(node);module(text_projection)
 need(type(ws.impl.profile)is node.NodeEditProfile and snapshot['engine_pins']==ws.impl.engine.pins and ws.impl.engine.pins.get('stable_node_profile')==PINS[node.__name__],'E_SCOPE','exact existing original node-edit-v1 authority required')
 need(type(request)is dict and request.get('op')=='replace_expr' and set(request)=={'op','definition_id','relative_path','old_node_sha','value'},'E_EDIT','node-edit text projection supports one exact semantic expression; use existing multi-edit scope for other operations')
 source=snapshot['source'];r=node.verify(source,snapshot['relation_report']['identity_registry'])
 rows=[i for i,z in r['live'].items()if z['definition_id']==request['definition_id']and z['path']==request['relative_path']and z['kind']=='expr']
 need(len(rows)==1,'E_SCOPE','one exact original semantic NodeID at selected text expression')
 i=rows[0];need(sha(node.node(source,node.resolve(r,i)))==request['old_node_sha'],'E_STALE','original stable expression fingerprint differs')
 out={'op':'replace_node','node_id':i,'old_node_sha':request['old_node_sha'],'value':copy.deepcopy(request['value'])}
 # Existing original pure planner verifies exact old mapping and allocator.
 # It is not a second graph authority or approval.
 proposed,registry,change=node.apply(source,out,r);need(canon(proposed)==canon(candidate),'E_DIFF','existing node planner differs from exact original text projection delta')
 return out,{'node_id':i,'new_registry_sha256':sha(registry),'scope':'exact original single expression through existing stable NodeID edit; actual Gate/CAS still required'}
def supported_scalar(x):
 return type(x)is dict and set(x)=={'op','value'}and x['op']=='const'and (type(x['value'])is bool or type(x['value'])is int and -(1<<63)<=x['value']<(1<<63) or type(x['value'])is str and len(x['value'].encode('utf8'))<=4096)
def select_span(snapshot,pin,definition,edited,canon,sha):
 import standard_structural_text as renderer
 import standard_direct_large as base
 module(renderer);module(base)
 need(type(edited)is str and len(edited.encode('utf8'))<=MAX_TEXT,'E_RESOURCE','bounded text draft required')
 p=renderer.Presentation(snapshot,pin);need(definition in p.defs and definition.split('::',1)[0]not in p.locked,'E_SCOPE','exact app-owned selected definition only; locked library edits disallowed')
 opts=argparse.Namespace(max_bytes=MAX_TEXT,node_id=None,node_path=None,definition=definition,expected_node_sha=None,show_map=False,output=None)
 original,rc=renderer.execute(opts,snapshot,pin,lambda _:need(False,'E_ENGINE','unexpected renderer write'));need(rc==0 and original['ok'],'E_ENGINE','exact original selected structural view required')
 text=original['text'];plain_lines,_,_=p.selected(definition);body='\n'.join(plain_lines);need(text.count(body)==1,'E_TEXT','selected original body must identify one exact view')
 # Temporary control markers never stored or exposed. Original renderer
 # escapes these control codepoints in all names/literals. Compare exact
 # ordinary output after stripping; any ambiguity refuses.
 prefix='\x1e'+sha(pin)+':';suffix='\x1f';need(prefix not in text,'E_TEXT','marker collision')
 marks=[]
 class Marked(renderer.Presentation):
  def expr(self,z,path):
   value=super().expr(z,path)
   if not supported_scalar(z):return value
   need(len(marks)<MAX_LEAVES,'E_RESOURCE','bounded scalar edit spans per definition')
   j=len(marks);nid=self.identity(path,'expr');marks.append({'node_id':nid,'path':list(path),'old':copy.deepcopy(z),'rendered':value})
   return prefix+str(j)+'B'+suffix+value+prefix+str(j)+'E'+suffix
 marked=Marked(snapshot,pin);lines,_,_=marked.selected(definition);marked_body='\n'.join(lines)
 tagged=text.replace(body,marked_body,1);position=0;out=[];spans=[];length=0
 while position<len(tagged):
  start=tagged.find(prefix,position)
  if start<0:tail=tagged[position:];out.append(tail);length+=len(tail);break
  fragment=tagged[position:start];out.append(fragment);length+=len(fragment)
  end=tagged.find(suffix,start+len(prefix));need(end>=0,'E_ENGINE','missing original temporary marker')
  mark=tagged[start+len(prefix):end];need(mark.endswith('B')and mark[:-1].isdigit(),'E_ENGINE','unexpected original temporary marker')
  j=int(mark[:-1]);need(0<=j<len(marks),'E_ENGINE','marker index')
  close=prefix+str(j)+'E'+suffix;stop=tagged.find(close,end+1);need(stop>=0,'E_ENGINE','missing closing marker')
  rendered=tagged[end+1:stop];need(rendered==marks[j]['rendered'] and prefix not in rendered,'E_ENGINE','scalar marker differs from actual original renderer')
  spans.append((length,length+len(rendered),marks[j]));out.append(rendered);length+=len(rendered);position=stop+len(close)
 need(''.join(out)==text and len(spans)==len(marks) and len({z[2]['node_id']for z in spans})==len(spans),'E_ENGINE','temporary marked renderer must reconstruct original projection exactly')
 # An editor may add/remove only terminal LF characters. The original
 # captured raw draft remains pinned; normalize only the comparison text.
 # All internal whitespace, CR, anchors, and rendered literals stay exact.
 edited_raw=edited
 terminal_lf=len(text)-len(text.rstrip('\n'))
 edited=edited.rstrip('\n')+'\n'*terminal_lf
 normalized=edited!=edited_raw
 need(edited!=text,'E_EDIT','no semantic text change (terminal LF differences ignored); no preview or commit requested')
 lo=0
 while lo<min(len(text),len(edited))and text[lo]==edited[lo]:lo+=1
 hi=0
 while hi<min(len(text),len(edited))-lo and text[-hi-1]==edited[-hi-1]:hi+=1
 hits=[]
 for start,end,z in spans:
  if start>lo or end<len(text)-hi:continue
  newend=len(edited)-(len(text)-end)
  if newend<start or edited[:start]!=text[:start]or edited[newend:]!=text[end:]:continue
  segment=edited[start:newend]
  try:
   def bad(_):raise ValueError('nonfinite')
   v=json.loads(segment,parse_constant=bad)
   replacement={'op':'const','value':v}
   if not supported_scalar(replacement)or type(v)is not type(z['old']['value'])or segment!=renderer.quote(v)or canon(replacement)==canon(z['old']):continue
  except (ValueError,UnicodeError,RecursionError):continue
  hits.append((z,replacement))
 if len(hits)!=1:
  line=text.count('\n',0,lo)+1
  column=lo-text.rfind('\n',0,lo)
  raise TextRefusal('E_EDIT','one same-type scalar literal only; first difference at line '+str(line)+', column '+str(column)+' (canonical projection); expected fragment '+repr(text[lo:lo+24])+', actual fragment '+repr(edited[lo:lo+24])+'. Query the graph and use a supported semantic request for operators, statements, or signatures.')
 z,val=hits[0];request={'op':'standard_replace_leaf_v1','node_id':z['node_id'],'old_node_sha':sha(z['old']),'value':val}
 candidate=copy.deepcopy(snapshot['source']);defs=base.defs_raw(candidate);path=z['path'];need(sha(renderer.at(defs[definition],path))==request['old_node_sha'],'E_STALE','exact original leaf differs');renderer.at(defs[definition],path[:-1])[path[-1]]=val
 delta={'node_id':z['node_id'],'original_view_sha256':original['view_sha256'],'edited_draft_sha256':hashlib.sha256(edited_raw.encode('utf8')).hexdigest(),'exact_other_text_unchanged':True,'scope':'one exact original typed scalar literal; all remaining canonical graph and text unchanged'}
 if normalized:delta['terminal_lf_normalization']={'raw_draft_sha256':delta['edited_draft_sha256'],'normalized_comparison_sha256':hashlib.sha256(edited.encode('utf8')).hexdigest(),'all_nonterminal_text_unchanged_except_selected_scalar':True}
 return request,candidate,delta
def standard_edit(args,ws,snapshot,pin,read_text,canon,sha,need,next_pin=None):
 import standard_direct_large as base
 import standard_locked_project as locked
 import standard_graph_move as graph
 module(base);module(locked);module(graph)
 # Limit to exact actual default direct/locked ordinary implementation.
 profile=ws.impl.profile;eng=ws.impl.engine;eng.verify_pins()
 admitted=(type(profile)is base.DirectProfile and type(eng)is base.Engine)or(type(profile)is locked.LockedDirectProfile and type(eng)is locked.Engine)or(type(profile)is graph.Profile and type(eng)is graph.Engine and eng.pins.get('graph_relocation_editor')==PINS[graph.__name__])
 need(admitted and eng.pins==snapshot['engine_pins'] and eng.pins.get('direct_port_project')==PINS[base.__name__] and (type(profile)is not locked.LockedDirectProfile or eng.pins.get('locked_direct_project')==PINS[locked.__name__]),'E_SCOPE','exact original ordinary direct/locked/graph-move editor only; other existing guided edits preserved')
 path,text,captured=text_capture(args.text_file,MAX_TEXT);request,candidate,delta=select_span(snapshot,pin,args.definition,text,canon,sha);text_guard(path,captured,MAX_TEXT)
 prior=ws.preview(pin,request);text_guard(path,captured,MAX_TEXT)
 need(canon(prior.get('program'))==canon(pin) and canon(prior.get('request'))==canon(request),'E_PIN','exact original preview program/request differs')
 need(prior.get('program')==pin and prior.get('request')==request and prior.get('candidate_source_sha256')==sha(candidate) and prior.get('status')=='checked_candidate_execution_pending' and isinstance(prior.get('preview_token'),str) and prior.get('identity_registry')==snapshot['relation_report']['identity_registry'],'E_PIN','original exact candidate preview, stable registry or source differs')
 result={'ok':True,'program':pin,'definition_id':args.definition,'node_id':request['node_id'],'request':request,'candidate_source_sha256':sha(candidate),'preview_token':prior['preview_token'],'preview':prior,'text_delta':delta,'publication':'not_published','scope':'existing ordinary graph Project preview; not executable text or second authority; full independent Gate/CAS required'}
 if args.text_command=='preview':return result,0
 need(prior['preview_token']==args.preview_token,'E_STALE','exact original candidate preview token differs')
 return commit_checked(args,ws,pin,request,candidate,prior,result,path,captured,canon,sha,MAX_TEXT,next_pin)
