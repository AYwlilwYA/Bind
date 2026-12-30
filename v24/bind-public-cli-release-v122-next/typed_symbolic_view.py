"""Explicit immutable bundle-source symbolic workbench view, no approval/grants."""
from pathlib import Path
import tempfile
from experiments.object_view import need,sha,canon
import typed_symbolic_witness as sw
import typed_control_witness as cw
import typed_match_evidence as ev
SW='cbd8504484c86051b20a6540a0172f66377fc75591ae3f307d8a6d6e524915f3'
def register(subs):
 p=subs.add_parser('typed-symbolic-view',help='exact immutable checked bundle symbolic range and linked-site workbench')
 sub=p.add_subparsers(dest='symbolic_view_action',required=True)
 for k in ('info','run'):
  q=sub.add_parser(k);q.add_argument('--source',type=Path,required=True);q.add_argument('--pin',type=Path,required=True)
  if k=='run':
   q.add_argument('--request',type=Path,required=True);q.add_argument('--output',type=Path,required=True)
   q.add_argument('--max-states',type=int,default=10000);q.add_argument('--max-solver-queries',type=int,default=128);q.add_argument('--solver-ms',type=int,default=500);q.add_argument('--loop-backedges',type=int,default=8);q.add_argument('--trace-limit',type=int,default=4096)
def templates(t,p=(),depth=0):
 need(depth<=8,'E_SCOPE','checked recursive type display depth exceeds 8')
 if isinstance(t,str):
  need(t in ('i64','bool','text','unit'),'E_SCOPE','unsupported root/return type for bounded symbolic form')
  return [list(p)]if t=='i64'else []
 need(type(t)is dict and len(t)==1,'E_SCOPE','unsupported checked type form')
 if 'record'in t:
  need(type(t['record'])is dict and len(t['record'])<=32,'E_SCOPE','record type form exceeds bounded fields')
  out=[]
  for k,v in t['record'].items():out+=templates(v,p+(k,),depth+1)
  return out
 if 'list'in t:return templates(t['list'],p+({'kind':'list_index'},),depth+1)
 if 'map'in t:return templates(t['map'],p+({'kind':'map_key'},),depth+1)
 need(False,'E_SCOPE','external Sum/dynamic/unsupported type not admitted')
def invoke(a,read_json,pin_validate,file_pin,ROOT,cli):
 need(sw.raw(sw.__file__)==SW and sw.raw(cw.__file__)==sw.CW,'E_ENGINE','exact V51/V49 symbolic engine differs')
 pin=read_json(a.pin);source=read_json(a.source);need(source.get('schema')=='bind-bundle-v1','E_SCOPE','explicit immutable bundle source required');pin_validate(pin,file_pin(source));sr=sw.raw(a.source)
 core=ROOT/'bind-v39-typed-match-flow/bind-core-typed-match-flow';need(sw.raw(core)==ev.CORE,'E_ENGINE','exact independent actual V39 core differs')
 with tempfile.TemporaryDirectory(prefix='symbolic-view-info-')as td:
  w=Path(td);x,rc=sw.command(w,'translate',[core,'translate',a.source,'--expect-source-sha',sha(source)])
  need(rc==0 and x and x.get('ok')and x['independent_transport_verified']and x['source_kind']=='bundle_source','E_TARGET_UNSUPPORTED','actual checked bundle admission failed')
  ir=x['ir'];ih=sha(ir);need(ih==x['checked_ir_sha256']and ir['schema']==5,'E_PIN','exact schema5 checked bundle required')
  ip=w/'checked-ir.json';sw.save(ip,ir);y,rc=sw.command(w,'check-ir',[core,'check-ir',ip,'--expect-ir-sha',ih,'--revision',1]);need(rc==0 and y and y['checked_ir_sha256']==y['checked_ir_raw_sha256']==ih,'E_PIN','independent checked IR differs')
  need(not ir['imports']and not ir['constraints']and not ir['atomic_regions']and all(not f['effect_mask']and not f['type_params']and not f['may_pause']and not f['requires_atomic']and ev.type_ok(f['returns'])and all(ev.type_ok(p['type'])for p in f['ports'])for f in ir['functions']),'E_SCOPE','unsupported symbolic effect/type/activation')
  root=next(f for f in ir['functions']if f['index']==ir['entry']);paths=templates(root['returns']);ports=root['ports'];need(len(ports)<=16,'E_SCOPE','bounded input port form')
  for p in ports:templates(p['type'])
  need(len(paths)<=128,'E_RESOURCE','bounded i64 output path templates')
  sites=cw.table(ir);control=[{'def_id':k[0],'pc':k[1],'source_path':k[2],'kind':'branch'if i['op']=='jump_false'else'match','values':[False,True]if i['op']=='jump_false'else[a['case']for a in i['arms']]}for k,i in sites.items()]
  need(0<len(control)<=128,'E_SCOPE','bounded checked control sites required')
  info={'ok':True,'program':pin,'entry':root['id'],'checked_ir_sha256':ih,'checked_definition_count':len(ir['functions']),'ports':[{'id':p['id'],'type':p['type']}for p in ports],'result_i64_paths':paths,'return_type':root['returns'],'control_sites':control,'business_approval':'not_requested','scope':'fixed shape finite i64 ranges; target/results are explicit search conditions, not independently approved goal'}
  if a.symbolic_view_action=='run':
   req=read_json(a.request);need(type(req)is dict and set(req)=={'schema','baseline','axes','target','result_constraints'}and req['schema']=='bind.typed-symbolic-witness-v1','E_INPUT','exact finite symbolic search request; no file paths or goal grants')
   v=sw.run(cli,a.source,a.request,a.output,a.max_states,a.max_solver_queries,a.solver_ms,a.loop_backedges,a.trace_limit)
   plan=sw.read(a.output/'prediction.json');need(sw.raw(a.output/'prediction.json')==v['prediction_raw_sha256']and plan['checked_ir_sha256']==ih and sw.read(a.output/'checked-ir.json')==ir,'E_PIN','frozen prediction and actual displayed checked IR differ')
   r={k:v for k,v in v.items()if k not in ('actual','selected_input')}
   r['selected_input_json']=canon(v['selected_input']).decode()if v['selected_input']is not None else None
   r['actual_value_json']=canon(v['actual']['value']).decode()if v.get('actual',{}).get('status')=='actual_complete'else None
   r['actual_steps']=v['actual']['steps']if 'actual'in v else None
   keys={cw.key(t)for t in req['target']}
   def cards(p):
    if not p:return []
    out=[]
    for e in cw.ordered(p,sites):
     if cw.key(e)not in keys:continue
     out.append({**{k:e[k]for k in ('def_id','pc','source_path','kind','value','dispatch_index','successor_pc')},'payload_json':canon(e['payload']).decode()if 'payload'in e else None})
    need(len(out)<=64,'E_RESOURCE','bounded actual projected event cards');return out
   r['predicted_cards']=cards(plan['concrete_prediction']);r['actual_cards']=cards(v.get('actual')if v['status']=='VERIFIED_SYMBOLIC_CONTROL_WITNESS'else None)
   info['witness']=r
  need(sw.raw(a.source)==sr,'E_STALE','immutable bundle changed during view');pin_validate(pin,file_pin(read_json(a.source)))
  need(len(canon(info))<=1024*1024,'E_RESOURCE','bounded actual symbolic view');return info,0
