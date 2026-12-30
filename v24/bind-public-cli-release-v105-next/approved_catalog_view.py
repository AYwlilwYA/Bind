"""Immutable bundle + explicit local approved input catalog Studio view."""
from pathlib import Path
from types import SimpleNamespace
import tempfile
from experiments.object_view import need,sha,canon
import typed_symbolic_view as sv
import approved_symbolic_coverage as ac
import typed_symbolic_witness as sw
SV='afe43c303f42c792f3c096297e3d115ac25edae6823e803b7f76244de1cd5dba'
AC='d0e3a16beeadbe1ea840cb30307bd428f049ee01a0f769a96356274c8b232a30'
def register(subs):
 p=subs.add_parser('approved-catalog-view',help='exact local bundle + independently approved concrete input catalog coverage view')
 sub=p.add_subparsers(dest='catalog_action',required=True)
 for k in ('info','run'):
  q=sub.add_parser(k)
  for f in ('source','pin','store','catalog'):q.add_argument('--'+f,type=Path,required=True)
  q.add_argument('--catalog-sha256',required=True)
  if k=='run':
   q.add_argument('--request',type=Path,required=True);q.add_argument('--approved-goal-pin',type=Path,required=True);q.add_argument('--output',type=Path,required=True)
   q.add_argument('--max-static-states',type=int,default=30000);q.add_argument('--max-solver-queries',type=int,default=16);q.add_argument('--solver-ms',type=int,default=500);q.add_argument('--max-actual-inputs',type=int,default=8);q.add_argument('--loop-backedges',type=int,default=8);q.add_argument('--trace-limit',type=int,default=4096)
def form_value(v,t,depth=0):
 need(depth<=8,'E_SCOPE','approved input form type too deep')
 if t=='i64':need(type(v)is int and sw.LO<=v<=sw.HI,'E_TYPE','approved input integer outside checked i64');return str(v)
 if t=='bool':need(type(v)is bool,'E_TYPE','approved input Bool differs');return v
 if t=='text':need(type(v)is str,'E_TYPE','approved input text differs');return v
 if t=='unit':need(v is None,'E_TYPE','approved input unit differs');return v
 if type(t)is dict and 'record'in t:
  need(type(v)is dict and set(v)==set(t['record']),'E_TYPE','approved input record differs');return {k:form_value(v[k],s,depth+1)for k,s in t['record'].items()}
 if type(t)is dict and 'map'in t:
  need(type(v)is dict and len(v)<=8 and all(type(k)is str for k in v),'E_SCOPE','approved input Map display exceeds fixed form scope');return {k:form_value(x,t['map'],depth+1)for k,x in v.items()}
 if type(t)is dict and 'list'in t:
  need(type(v)is list and len(v)<=8,'E_SCOPE','approved input list display exceeds fixed form scope');return [form_value(x,t['list'],depth+1)for x in v]
 need(False,'E_SCOPE','unsupported approved external input type')
def head(cli,store):
 p=sv.sw.tw
 with tempfile.TemporaryDirectory(prefix='catalog-head-')as td:
  w=Path(td);x,rc=p.command(w,'head',[cli,'goal','view','--store',store,'--head'])
  need(rc==0 and x and x.get('ok'),'E_SCOPE','current independent goal unavailable');h=x['value'];need(h['approved_revision']>0,'E_SCOPE','no independently approved target')
  v,rc=p.command(w,'approved',[cli,'goal','view','--store',store,'--approved','--revision',h['approved_revision']])
  need(rc==0 and v and v.get('ok')and v['value']['pin']['approved_sha256']==h['approved_sha256']==sha(v['value']['object']),'E_PIN','current independent approval differs')
  return h,v['value']['object']
def invoke(a,read_json,pin_validate,file_pin,ROOT,cli):
 need(sw.raw(sv.__file__)==SV and sw.raw(ac.__file__)==AC,'E_ENGINE','exact V52/V53 components required')
 need(sw.raw(a.catalog)==a.catalog_sha256,'E_STALE','local exact input catalog changed')
 base=SimpleNamespace(source=a.source,pin=a.pin,symbolic_view_action='info')
 info,_=sv.invoke(base,read_json,pin_validate,file_pin,ROOT,cli);pin=info['program'];h,target=head(cli,a.store)
 sr=sw.raw(a.source);gr=sw.raw(a.store);cr=sw.raw(a.catalog)
 from typed_goal_profile import validate_common
 validate_common(target);need(target['root_def_id']==info['entry'],'E_SCOPE','independent approved linked bundle root differs')
 c=read_json(a.catalog);need(type(c)is dict and set(c)=={'schema','inputs'}and c['schema']=='bind.approved-input-catalog-v1' and type(c['inputs'])is list and 1<=len(c['inputs'])<=16,'E_INPUT','local known input catalog required')
 byhash={}
 for x in target['cases']:byhash.setdefault(x['input_sha256'],[]).append(x['id'])
 catalog={};display=[];ports={p['id']:p['type']for p in info['ports']}
 for a0 in c['inputs']:
  need(type(a0)is dict and set(a0)=={'case_id','args'}and type(a0['case_id'])is str and type(a0['args'])is dict and a0['case_id']not in catalog,'E_INPUT','duplicate or malformed local case')
  cid=a0['case_id'];x=a0['args'];ih=sha(x);need(byhash.get(ih)==[cid],'E_APPROVAL','local catalog input does not uniquely match approved case '+cid)
  need(set(x)==set(ports),'E_TYPE','approved input ports differ')
  fv={k:form_value(x[k],t)for k,t in ports.items()};catalog[cid]=a0
  display.append({'case_id':cid,'input_sha256':ih,'hash_verified':True,'args_json':canon(x).decode(),'form_value':fv})
 info['business_approval']='exact independently approved concrete catalog only';info['approved_goal_pin']=h;info['catalog_sha256']=cr;info['catalog_entries']=display;info['approved_goal_case_count']=len(target['cases'])
 if a.catalog_action=='run':
  need(read_json(a.approved_goal_pin)==h,'E_STALE','current independently approved goal changed')
  req=read_json(a.request);need(type(req)is dict and set(req)=={'schema','baseline','axes','objectives','selected_case_ids'}and req['schema']=='bind.approved-catalog-view-v1','E_INPUT','exact catalog selection; no browser-provided approved input args')
  ids=req['selected_case_ids'];need(type(ids)is list and 1<=len(ids)<=16 and all(type(k)is str for k in ids)and len(set(ids))==len(ids),'E_INPUT','explicit distinct local case choices required')
  need(all(k in catalog for k in ids),'E_REF','unknown local approved catalog case')
  q={k:req[k]for k in ('baseline','axes','objectives')};q.update(schema='bind.approved-symbolic-coverage-v1',approved_inputs=[x for k,x in catalog.items()if k in ids])
  with tempfile.TemporaryDirectory(prefix='catalog-view-run-')as td:
   rp=Path(td)/'request.json';sw.save(rp,q)
   v=ac.run(cli,a.source,rp,a.store,h['approved_revision'],h['approved_sha256'],a.output,a.max_static_states,a.max_solver_queries,a.solver_ms,a.max_actual_inputs,a.loop_backedges,a.trace_limit)
  plan=sw.read(a.output/'prediction.json');need(sw.raw(a.output/'prediction.json')==v['prediction_raw_sha256']and plan['checked_ir_sha256']==info['checked_ir_sha256'],'E_PIN','frozen catalog matrix checked IR differs')
  info['coverage']=v
 need(sw.raw(a.source)==sr and sw.raw(a.store)==gr and sw.raw(a.catalog)==cr==a.catalog_sha256 and head(cli,a.store)[0]==h,'E_STALE','source/catalog/approved target changed during view')
 pin_validate(pin,file_pin(read_json(a.source)));need(len(canon(info))<=1024*1024,'E_RESOURCE','bounded approved catalog view');return info,0
