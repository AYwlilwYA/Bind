"""Bounded exact independent nested fixed-int goals; current root may be opaque.

Only the unique actual selected typed activation is decoded. Original root
result is compared to its independent policy verbatim. No trace importer,
new program semantics, solver completeness, approval or publication.
"""
from pathlib import Path
import tempfile,hashlib,os,stat
from experiments.object_view import need,sha,canon
from standard_goal_workflow import raw,save,prior
import standard_ordinary_goal_scope as scope
import standard_multi_data_workflow_goal_alignment as goals
import fixed_int_trace_witness as fixed
SCHEMA='bind.nested-fixed-goal-review-v1'
PINS={'scope':'7bd3fd6a95f71eeef5f737cf5a98b46693ccbe29b32962a9e2d245c07f2bac97','goals':'bb3b496403cfb8e4228607bf1b88306046b251a1a4eb149429ffbff10e6b4732','fixed':'5f457ce4d2c114156ed5541924cfd3cec34776b199d0f2009038ac0657c0dd32'}
def captured_json(path,limit=1024*1024):
 p=Path(path).absolute()
 need(p.resolve()==p,'E_INPUT','exact regular review input path; no symlink')
 fd=os.open(p,os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK|os.O_NOFOLLOW)
 ident=lambda st:(st.st_dev,st.st_ino,st.st_mode,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
 try:
  x=os.fstat(fd);need(stat.S_ISREG(x.st_mode)and 0<x.st_size<=limit,'E_RESOURCE','bounded regular JSON input')
  with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(limit+1)
  y=os.fstat(fd);need(len(b)==x.st_size and len(b)<=limit and ident(x)==ident(y)==ident(p.lstat())and p.resolve()==p,'E_STALE','exact input changed during capture')
 finally:os.close(fd)
 def pairs(xs):
  d={}
  for k,v in xs:need(k not in d,'E_INPUT','duplicate JSON input field');d[k]=v
  return d
 import json
 doc=json.loads(b,object_pairs_hook=pairs,parse_constant=lambda _:need(False,'E_INPUT','nonfinite JSON input'))
 return p,b,ident(x),doc
def guard_inputs(rows):
 need(all(captured_json(q[0])[:3]==q[:3] for q in rows),'E_STALE','exact reviewed request, locator or Pin changed')
def register(subs):
 p=subs.add_parser('standard-nested-fixed-goal-review',help='bounded independent typed target inside opaque root; exact selected branches and actual whole-root result, no commit')
 for k in ('workspace','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--trace-limit',type=int,default=4096);p.add_argument('--case-budget',type=int,default=6)

def prepare(ws,s,path):
 eng=ws.impl.engine;rev=s['revision'];path.mkdir();b=eng.lower(s['source']);g=s['gate'];stored=g['checked'];transport=sha(b)
 need(transport==g['transport_source_sha256']==stored['source_sha256'] and stored['input_raw_sha256']==transport and stored['revision']==rev and stored['effect_mask']==0 and stored['independent_transport_verified'] is True and stored['requires_atomic'] is False and stored['may_pause'] is False,'E_PIN','exact original accepted source transport and stored Gate checker receipt')
 actual=eng.call(b,rev,'check');need(canon(actual)==canon(stored),'E_PIN','actual canonical check receipt differs from original tested Gate projection')
 tr=eng.call(b,rev,'translate');ir=tr['ir'];ih=sha(ir)
 # The original translate command returns before metadata(*program,fn)
 # (core_main.cpp:476-489). Its exact FULL canonical receipt is already
 # independently pinned in the original tested Gate projection. Never
 # require check-only effect/port metadata to appear in translate.
 fields=('entry','source_sha256','source_kind','source_schema','revision','resolved_graph_sha256','checked_ir_sha256','independent_transport_verified','checked_ir_serializable','input_raw_sha256','input_schema','identity_profile','admission_profile')
 projection=g['projection'];trsha=sha(tr)
 need(projection['source_sha256']==g['program_sha']==sha(s['source']) and projection['transport_source_sha256']==transport and projection['engine_sha256']==eng.core_sha and projection['resolved_graph_sha256']==stored['resolved_graph_sha256'] and projection['checked_ir_sha256']==stored['checked_ir_sha256'],'E_PIN','exact existing original Gate transport/projection identity')
 mismatch=[k for k in fields if k not in tr or k not in stored or canon(tr[k])!=canon(stored[k])]
 need(tr.get('status')=='translated' and tr.get('ok')is True and not mismatch and trsha==projection['actual_translate_receipt_sha256'],'E_PIN','actual complete translate receipt/projection mismatch: fields='+','.join(mismatch)+' actual_sha='+trsha+' expected_sha='+projection['actual_translate_receipt_sha256'])
 need(ih==tr['checked_ir_sha256']==s['gate']['checked']['checked_ir_sha256'] and not ir['imports'] and not ir.get('constraints') and not ir.get('atomic_regions'),'E_SCOPE','actual original checked pure graph')
 need(all(not f['effect_mask'] and not f['may_pause'] and not f['requires_atomic'] and not f['type_params'] and not any(i['op']in ('invoke','spawn','emit','wait','join','foreign_call') for i in f['code']) for f in ir['functions']),'E_SCOPE','closed monomorphic checked linked graph only')
 sp=save(path/'source.json',b);ip=save(path/'checked-ir.json',ir);root=ir['functions'][ir['entry']]['id'];need(root==stored['entry'],'E_PIN','actual translated entry exact original Gate')
 ck,rc=prior.command(None,'check-ir',[eng.core,'check-ir',ip,'--expect-ir-sha',ih,'--revision',rev]);need(rc==0 and ck and ck.get('ok')and ck['entry']==root and ck['revision']==rev and ck['checked_ir_sha256']==ck['checked_ir_raw_sha256']==ck['input_raw_sha256']==ih and ck['source_kind']=='checked_ir_only' and ck['independent_transport_verified']is True and ck['checked_ir_serializable']is True,'E_PIN','exact actual independent checked IR')
 metadata=('entry','revision','identity_profile','functions','ports','returns','exits','effect_mask','requires_atomic','may_pause','type_params')
 need(all(k in ck and k in stored and canon(ck[k])==canon(stored[k])for k in metadata),'E_PIN','independent IR root metadata differs from exact original checked Gate')
 return {'core':eng.core,'root':root,'rev':rev,'h':ih,'ih':ih,'s':sha(b),'sp':sp,'ip':ip,'ir':ir,'original_check_receipt_sha256':sha(stored),'actual_check_receipt_sha256':sha(actual),'translate_projection_sha256':sha({k:tr[k]for k in fields}),'actual_translate_receipt_sha256':trsha,'independent_check_receipt_sha256':sha(ck)}

def same_exact_signed_type(a,b):
 # Original semantic_int.hpp integer_type/ integer_json: only signed64's
 # canonical fixed descriptor and legacy i64 text encode the same IntType.
 # No other alias, sign/width conversion, Any or casting admitted.
 descriptor64={'kind':'int','bits':64,'signed':True}
 wa=fixed.signed_width(a);wb=fixed.signed_width(b)
 return wa in (32,64) and wa==wb and (canon(a)==canon(b) or (a=='i64' and canon(b)==canon(descriptor64)) or (b=='i64' and canon(a)==canon(descriptor64)))
def guard_binding(s,defs,f,rule,node,operator,k):
 reg=s['relation_report']['identity_registry']['live'];d=rule['definition_id'];fn=defs[d];w=fixed.signed_width(f['returns'])
 need(node in reg and reg[node]['definition_id']==d and reg[node]['kind']=='stmt','E_SCOPE','exact approved stable guard source statement')
 path=reg[node]['path'];stmt=fixed.at(fn,path);cond=stmt.get('cond');tport=rule['argument_ports'][rule['threshold_argument']]
 bits={'kind':'int','bits':w,'signed':True}
 need(stmt.get('op')=='activate' and stmt.get('mode')=='once' and cond=={'op':'int_compare','operator':operator,'args':[{'op':'ref','id':tport},{'op':'const_int','type':bits,'bits_hex':f'{k:0{w//4}x}'}]},'E_SCOPE','exact checked guard predicate shape; no inferred or substituted threshold')
 bp=prior.path_text(d,path);cp=prior.path_text(d,path+['cond']);j=[i['pc']for i in f['code']if i['op']=='jump_false' and i['path']==bp]
 p=fn['ports'][tport];ps=[p0 for p0 in f['ports']if p0['id']==p['abi_name'] and same_exact_signed_type(p0['type'],p['type']) and fixed.signed_width(p0['type'])==w]
 need(len(j)==len(ps)==1 and j[0]>=3,'E_EVIDENCE','exact guard checked PC and signed input port')
 j=j[0];load,lit,cmp=f['code'][j-3:j]
 need(load['op']=='load'and load['a']==ps[0]['slot']and load['path']==cp+'/args/0'and lit['op']=='const_int'and lit['literal']['bits_hex']==f'{k:0{w//4}x}'and lit['literal']['type']==bits and lit['path']==cp+'/args/1'and cmp['op']=='int_compare'and cmp['operator']==operator and cmp['path']==cp,'E_EVIDENCE','exact independently checked guard operand and branch')
 return {'node_id':node,'path':bp,'pc':j,'operator':operator,'constant':k,'stable_port_id':tport}

def bind_rule(s,t,defs,rule,view):
 keys={'definition_id','argument_ports','threshold_argument','one','lower_branch_node','upper_branch_node'}
 need(type(rule)is dict and set(rule)==keys and type(rule['argument_ports'])is dict and len(rule['argument_ports'])==3 and len(set(rule['argument_ports'].values()))==3 and rule['threshold_argument']in rule['argument_ports'] and type(rule['one'])is int and rule['one']>0,'E_INPUT','explicit bounded independent target/ports/threshold mapping')
 d=rule['definition_id'];need(d in defs and d!=t['root'],'E_SCOPE','exact nested target definition');fs=[f for f in t['ir']['functions']if f['id']==d];need(len(fs)==1,'E_SCOPE','unique checked nested target')
 f=fs[0];fn=defs[d];w=fixed.signed_width(f['returns']);need(w in (32,64)and f['exits']==['value']and same_exact_signed_type(fn['returns'],f['returns'])and rule['one']<(1<<(w-1))and set(fn['ports'])==set(rule['argument_ports'].values())and all(fixed.signed_width(x['type'])==w for x in fn['ports'].values()),'E_SCOPE','exact closed signed nested target only')
 checked_ports=[]
 for pid,p in fn['ports'].items():
  xs=[q for q in f['ports']if q['id']==p['abi_name']]
  need(len(xs)==1 and same_exact_signed_type(p['type'],xs[0]['type'])and fixed.signed_width(xs[0]['type'])==w,'E_SCOPE','exact declared/checked signed stable port representation differs: '+pid)
  checked_ports.append({'port_id':pid,'abi_name':p['abi_name'],'source_type':p['type'],'checked_type':xs[0]['type']})
 need(len(checked_ports)==len(f['ports']) and len({p['abi_name']for p in checked_ports})==len(checked_ports),'E_EVIDENCE','exact source/checked parameter bijection')
 guards=[guard_binding(s,defs,f,rule,rule['lower_branch_node'],'le',0),guard_binding(s,defs,f,rule,rule['upper_branch_node'],'ge',rule['one'])]
 doc=view['doc'];need(doc['root_def_id']==t['root'],'E_TARGET','independently approved exact dispatcher goal')
 # Only 3 typed input channels, typed target return and 2 exact branch
 # selectors. Do not impose unapproved lexical order or classify other calls.
 selectors={}
 for ch in doc['channels']:
  sel=goals.goal.selector(ch);need(sel is not None and ch['cardinality']=='sequence'and sel['def_id']==d and sel['value_path']==[],'E_SCOPE','exact nested target sequence channels only')
  kind=sel['kind'];key=(kind,sel.get('port_id')if kind=='activation_input'else sel.get('source_path')if kind=='branch_condition'else sel.get('exit'))
  need(key not in selectors,'E_TARGET','unique approved target selector');selectors[key]=ch['id']
 expected={('activation_input',p)for p in rule['argument_ports'].values()}|{('return_value','value')}|{('branch_condition',g['path'])for g in guards}
 need(set(selectors)==expected and all(not c['edges'] for c in doc['cases']),'E_SCOPE','exact explicit independent input/return/branch selectors; other goal relations unsupported')
 return {'width':w,'rule':rule,'guards':guards,'view':view,'selectors':selectors,'type_representation':{'source_return':fn['returns'],'checked_return':f['returns'],'checked_ports':checked_ports}}
def eligible_case(p,b):
 r=b['rule'];q=p['args'];w=b['width'];need(type(q)is dict,'E_INPUT','explicit original approved arguments')
 if not all(k in q and type(q[k])is int and -(1<<(w-1))<=q[k]<(1<<(w-1))for k in r['argument_ports']):return None
 m=[c for c in b['view']['doc']['cases']if c['input_sha256']==sha(q)]
 if len(m)!=1:return None
 v=m[0]['observations'];s=b['selectors'];a={p:q[k]for k,p in r['argument_ports'].items()};t=q[r['threshold_argument']];low=t<=0;high=t>=r['one'];label='LOWER_ENDPOINT'if low else'UPPER_ENDPOINT'if high else'INTERIOR'
 def vals(k):return [x['value']for x in v[s[k]]]
 need(all(vals(('activation_input',k))==[x] and type(vals(('activation_input',k))[0])is int for k,x in a.items()),'E_TARGET','independent target inputs differ from exact approved case mapping')
 ret=vals(('return_value','value'));need(len(ret)==1 and type(ret[0])is int and -(1<<(w-1))<=ret[0]<(1<<(w-1))and canon(ret[0])==canon(p['expected']),'E_TARGET','independent typed target return and original opaque root expected differ')
 want=[[low],[]if low else[high]]
 for g,expected in zip(b['guards'],want):
  actual=vals(('branch_condition',g['path']));need(all(type(x)is bool for x in actual)and actual==expected,'E_TARGET','independent branch observations do not match explicit reviewed finite predicate')
 operands=[x for k,x in q.items()if k in r['argument_ports']and k!=r['threshold_argument']]
 return {'case_id':p['id'],'target':r['definition_id'],'width':w,'class':label,'inputs':a,'expected_return':ret[0],'predicted_branches':want,'independent_goal_sha256':sha(b['view']['doc']),'metric':[int(len(set(operands))<2),sum(abs(x)for x in a.values()),p['id']]}
def observe(t,s,defs,p,b,c,path,limit):
 args=save(path/'args.json',p['args']);xs=[]
 for n,src,k,h in [('source',t['sp'],'--expect-source-sha',t['s']),('ir',t['ip'],'--expect-ir-sha',t['ih'])]:
  x,rc=prior.command(None,n,[t['core'],'run'if n=='source'else'run-ir',src,k,h,'--args-file',args,'--revision',t['rev'],'--budget',15000000,'--trace-limit',limit])
  if rc or not x or not x.get('ok')or x.get('status')!='returned':return {'case_id':c['case_id'],'status':'UNKNOWN','reason':'actual normal return unavailable'}
  need(x['input_raw_sha256']==raw(src),'E_PIN','actual captured transport bytes');xs.append(x)
 x,y=xs;need(x['entry']==y['entry']==t['root']and x['revision']==y['revision']==t['rev']and x['checked_ir_sha256']==y['checked_ir_sha256']==t['ih']and prior.outcome(x)==prior.outcome(y)and {k:v for k,v in x['trace'].items()if k!='program'}=={k:v for k,v in y['trace'].items()if k!='program'},'E_EVIDENCE','fresh actual source/IR pair')
 # Reuse existing trusted typed nested observer. No guessed root type.
 goal={'definition_id':c['target'],'call_node_id':None,'inputs':c['inputs'],'expected_return':c['expected_return'],'direct_children':None,'forbidden_instruction_operators':[]}
 ev=fixed.compare(t,x,y,defs,s['relation_report']['identity_registry'],goal,limit)
 r={'case_id':c['case_id'],'status':'UNKNOWN','typed_target':ev,'full_independent_result':'MATCH'if canon(x['value'])==canon(p['expected'])else'CONFLICT','trace_total':x['trace']['total_events'],'trace_retained':len(x['trace']['events']),'actual_pair':True}
 if ev['status']!='MATCH':r['status']='CONFLICT'if 'CONFLICT'in (ev['status'],r['full_independent_result'])else'UNKNOWN';return r
 check=next(q for q in ev['checks']if q['kind']=='target_input_and_return');cx=check['actual_context'];actual=[]
 for g in b['guards']:
  a=[e['condition']for e in y['trace']['events']if e['context']==cx and e['kind']=='branch'and e['pc']==g['pc']and e['path']==g['path']]
  need(all(type(v)is bool for v in a),'E_EVIDENCE','actual retained branch Bool');actual.append(a)
 r.update(actual_branches=actual,predicted_branches=c['predicted_branches'],guard_node_ids=[g['node_id']for g in b['guards']],branch_status='MATCH'if actual==c['predicted_branches']else'CONFLICT')
 # This route asserts *only* independently approved branch/input/return
 # channels. No child-call absence, unordered multiplication or data causation
 # inferred from final result; endpoint no-interpolation remains unverified.
 r['status']='MATCH'if r['branch_status']==r['full_independent_result']=='MATCH'else'CONFLICT';r['interpolation_process']='UNKNOWN_NOT_SELECTED_IN_THIS_PROFILE';return r
def invoke(a,Workspace,exact_config,read_json,cli):
 need(all(raw(m.__file__)==PINS[k]for k,m in [('scope',scope),('goals',goals),('fixed',fixed)])and raw(fixed.lifecycle.__file__)==fixed.LIFECYCLE,'E_ENGINE','exact existing independent goal/scope/fixed lifecycle helpers')
 rows=[captured_json(x)for x in (a.request,a.workspace,a.pin)];need(len({q[0]for q in rows})==len({q[2][:2]for q in rows})==3,'E_INPUT','distinct reviewed request, locator and Pin')
 req=rows[0][3];rh=hashlib.sha256(rows[0][1]).hexdigest();need(rh==a.request_sha256 and type(req)is dict and set(req)=={'schema','original_policy_sha256','goal_refs','targets'}and req['schema']==SCHEMA,'E_INPUT','exact reviewed independent goal request')
 need(type(req['targets'])is list and type(req['goal_refs'])is list and len(req['targets'])==len(req['goal_refs'])and 1<=len(req['targets'])<=2 and 1<=a.case_budget<=6 and 1<=a.trace_limit<=4096,'E_RESOURCE','finite nested target and witness budget')
 guard_inputs(rows);ws=Workspace(exact_config(rows[1][0]),write=False);guard_inputs(rows)
 try:
  pin=rows[2][3];s=ws.read(pin);guard_inputs(rows);scope.verify(ws,s);need(ws.c.get('edit_profile')==scope.GRAPH and s['approved_spec_sha']==req['original_policy_sha256'],'E_SCOPE','exact current original ordinary GraphMove and approved policy');pcs=ws.impl.policy.doc['cases'];need(1<=len(pcs)<=512 and len({x['id']for x in pcs})==len(pcs),'E_RESOURCE','bounded existing original case catalogue')
  views=goals.goal_views(req['goal_refs'],cli);need(a.output.absolute().parent.resolve()==a.output.absolute().parent and not os.path.lexists(a.output),'E_OUTPUT','new exact private evidence directory');a.output.mkdir();goals.pref.disk(a.output)
  from standard_direct_large import defs_raw
  defs=defs_raw(s['source'])
  with tempfile.TemporaryDirectory(dir=a.output)as td:
   p=Path(td);guard_inputs(rows);t=prepare(ws,s,p/'checked');guard_inputs(rows);need(all(z['entry']==t['root']for z in pcs),'E_SCOPE','exact approved dispatcher root cases')
   bound=[bind_rule(s,t,defs,r,v)for r,v in zip(req['targets'],views)];need(len({b['rule']['definition_id']for b in bound})==len(bound),'E_INPUT','distinct target definitions')
   candidates=[];by={}
   for z in pcs:
    xs=[(b,c)for b in bound if (c:=eligible_case(z,b))is not None];need(len(xs)<=1,'E_TARGET','ambiguous independently approved nested target')
    if xs: b,c=xs[0];candidates.append(c);by[c['case_id']]=(z,b)
   groups={}
   for c in candidates:groups.setdefault((c['target'],c['class']),[]).append(c)
   selected=[min(v,key=lambda x:x['metric'])for _,v in sorted(groups.items())][:a.case_budget]
   plan={'program':pin,'request_sha256':rh,'original_policy_sha256':req['original_policy_sha256'],'original_policy_count':len(pcs),'approved_goal_pins':[v['goal_pin']for v in views],'finite_predictions':candidates,'exact_nested_type_bindings':[{'target':b['rule']['definition_id'],**b['type_representation']}for b in bound],'selected':selected,'selected_before_execution':True,'accepted_check_receipt_sha256':t['original_check_receipt_sha256'],'actual_check_receipt_sha256':t['actual_check_receipt_sha256'],'actual_translate_projection_sha256':t['translate_projection_sha256'],'actual_translate_receipt_sha256':t['actual_translate_receipt_sha256'],'independent_check_receipt_sha256':t['independent_check_receipt_sha256'],'scope':'minimum one witness per distinct predicted target/class, deterministic metric; no global reachability, no independent interpolation claims'}
   ph=raw(save(a.output/'frozen-before-observation.json',plan));out=[]
   for c in selected:
    guard_inputs(rows);need(raw(a.output/'frozen-before-observation.json')==ph,'E_PIN','frozen witness plan changed');goals.pref.disk(a.output);z,b=by[c['case_id']];path=p/'case';path.mkdir(exist_ok=True);out.append(observe(t,s,defs,z,b,c,path,a.trace_limit))
  guard_inputs(rows);need(ws.read(pin)==s and raw(rows[0][0])==rh and goals.goal_views(req['goal_refs'],cli)==views and raw(a.output/'frozen-before-observation.json')==ph,'E_STALE','original authority or independent approved goals changed')
  result={'ok':True,'schema':SCHEMA,'program':pin,'original_policy_count':len(pcs),'predicted_count':len(candidates),'selected_count':len(selected),'measured':out,'unselected_or_unapproved_actual':'UNKNOWN','full_original_gate_reexecuted':False,'proposal':None,'committed':False,'approval_granted':False,'scope':'selected actual branch, input, typed nested return and opaque original root value; interpolation process and unexecuted cases unknown'}
  guard_inputs(rows);save(a.output/'review.json',result);return result,0
 finally:ws.close()
