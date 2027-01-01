"""Source-only candidate: typed fixed integer projection from *trusted fresh* actual evidence.
Not a public trace importer, GoalStore, or execution authority. Caller must
first bind an independently approved goal and current source/checked IR.
"""
import re
from experiments.object_view import need,sha,canon
from standard_goal_workflow import raw,prior
import standard_local_closed_observed_flow as lifecycle
LIFECYCLE='c0b0947fa03d39b7f5bd4c906dffa8a6e2ffeae12960a5b7c5311e3f2a19a9bd'
class Unknown(Exception):pass
def signed_width(t):
 if t=='i64':return 64
 if type(t)is dict and set(t)=={'kind','bits','signed'}and t['kind']=='int' and t['signed']is True and type(t['bits'])is int and t['bits']in (32,64):return t['bits']
 return None
def decode(outline,declared_checked_type):
 """Complete exact signed32/64 only. No inferred type or coercion."""
 w=signed_width(declared_checked_type)
 if w is None or type(outline)is not dict or set(outline)!={'kind','value'}:return None
 if w==64 and outline['kind']=='i64'and type(outline['value'])is int and -(1<<63)<=outline['value']<(1<<63):return outline['value']
 v=outline['value']
 if outline['kind']!='fixed_int' or type(v)is not dict or set(v)!={'type','bits_hex'}or signed_width(v['type'])!=w or type(v['bits_hex'])is not str or re.fullmatch('[0-9a-f]{'+str(w//4)+'}',v['bits_hex']) is None:return None
 n=int(v['bits_hex'],16);return n-(1<<w)if n>=(1<<(w-1))else n
def at(x,p):
 for k in p:x=x[k]
 return x
def status(b):return 'MATCH'if b else'CONFLICT'
def compare(t,source_run,ir_run,defs,registry,goal,trace_limit):
 """Trusted actual runtime pair only; caller validates accepted policy/Pin and independently approved goal.
 t: immutable exact checker receipt bound root, rev, source SHA, IR SHA, IR
 goal: closed target activation/ordered direct child inputs and optional
 acyclic path forbidden typed operator list; authored independently.
 """
 need(raw(lifecycle.__file__)==LIFECYCLE,'E_ENGINE','exact existing independent lifecycle observer')
 need(1<=trace_limit<=4096 and type(goal)is dict and set(goal)=={'definition_id','call_node_id','inputs','expected_return','direct_children','forbidden_instruction_operators'},'E_INPUT','exact bounded goal selector; scope must be independently authorized externally')
 need(type(goal['definition_id'])is str and (goal['call_node_id']is None or type(goal['call_node_id'])is str)and type(goal['inputs'])is dict and len(goal['inputs'])<=8 and all(type(k)is str and type(v)is int for k,v in goal['inputs'].items()) and type(goal['expected_return'])is int,'E_INPUT','exact signed target scalar observations')
 need(goal['direct_children'] is None or type(goal['direct_children'])is list and len(goal['direct_children'])<=8,'E_INPUT','bounded closed direct child order or no constraint')
 need(type(goal['forbidden_instruction_operators'])is list and len(goal['forbidden_instruction_operators'])<=8,'E_INPUT','explicit bounded acyclic instruction prohibition')
 if goal['direct_children'] is not None:
  need(all(type(x)is dict and set(x)=={'definition_id','call_node_id','inputs','expected_return'}and type(x['definition_id'])is str and type(x['call_node_id'])is str and type(x['inputs'])is dict and len(x['inputs'])<=8 and all(type(k)is str and type(v)is int for k,v in x['inputs'].items()) and type(x['expected_return'])is int for x in goal['direct_children']),'E_INPUT','exact closed child stable node and typed value observations')
 need(all(type(x)is dict and set(x)=={'op','operator'} and x['op']=='int_binary' and x['operator']in ('add','sub','mul','div','mod')for x in goal['forbidden_instruction_operators']),'E_SCOPE','only explicit typed integer operator prohibition; no arbitrary effects inference')
 ir=t['ir'];need(sha(ir)==t['ih'],'E_PIN','exact caller independently checked IR digest')
 unknown=lambda reason:{'status':'UNKNOWN','reason':reason,'new_approval':False,'publication':'NOT_PUBLISHED'}
 x,y=source_run,ir_run
 for label,z,d in [('source',x,t['s']),('ir',y,t['ih'])]:
  need(z.get('ok')and z.get('status')=='returned'and z['entry']==t['root']and z['revision']==t['rev']and z['checked_ir_sha256']==t['ih'] and z['input_raw_sha256']==d and z['trace']['program'].get('source_sha256'if label=='source'else'checked_ir_sha256')==d,'E_PIN','exact fresh actual root/IR/source provenance')
 need(prior.outcome(x)==prior.outcome(y)and canon(x['value'])==canon(y['value'])and {k:v for k,v in x['trace'].items()if k!='program'}=={k:v for k,v in y['trace'].items()if k!='program'},'E_EVIDENCE','actual pair differs')
 fns={f['id']:f for f in ir['functions']};need(len(fns)==len(ir['functions']),'E_EVIDENCE','unique checked functions')
 if ir.get('imports')or ir.get('atomic_regions')or ir.get('constraints')or any(f['effect_mask'] or f['may_pause']or f['requires_atomic'] or any(i['op']in ('invoke','spawn','emit','wait','join','foreign_call')for i in f['code']) for f in fns.values()):return unknown('unsupported linked effect/dynamic invocation')
 try:
  l=lifecycle.lifecycle({'fns':fns},y,trace_limit,t['rev'],t['ih'],t['root'])
  if l is None:return unknown('incomplete actual lifecycle')
  acts,rets=l;reg=registry['live'];loc={(r['definition_id'],prior.path_text(r['definition_id'],r['path']),r['kind']):n for n,r in reg.items()};need(len(loc)==len(reg),'E_EVIDENCE','unique stable canonical source paths')
  def direct(e):
   cs=e.get('callsite')
   if cs is None:
    need(e['definition']==t['root']and e['parent_context']is None,'E_EVIDENCE','unique actual root activation');return None
   callee=e['definition'];f=fns[cs['definition']];i=f['code'][cs['pc']];node=loc.get((cs['definition'],cs['path'],'expr'))
   if node is None:raise Unknown('missing stable call anchor')
   v=at(defs[cs['definition']],reg[node]['path'])
   need(v['op']=='call'and v['target']==callee and i['op']=='call' and len(v['args'])==len(i['edges']) and all(defs[callee]['ports'][a['port_id']]['abi_name']==fns[callee]['ports'][idx]['id']for a,idx in zip(v['args'],i['edges'])),'E_EVIDENCE','exact checked ordered stable PortID edge')
   return node
  def values(e,want):
   d=e['definition'];f=fns[d];fn=defs[d];got={}
   for pid in want:
    p=fn['ports'].get(pid)
    if not p:raise Unknown('unknown approved stable input port')
    ps=[q for q in f['ports']if q['id']==p['abi_name']]
    if len(ps)!=1 or signed_width(ps[0]['type'])!=signed_width(p['type']):raise Unknown('exact checked input type unavailable')
    v=decode(e['inputs'].get(p['abi_name']),ps[0]['type'])
    if v is None:raise Unknown('requested complete fixed integer input unavailable')
    got[pid]=v
   require_return=fn['returns'];ret_type=f['returns']
   if signed_width(require_return)!=signed_width(ret_type):raise Unknown('exact checked target return type unavailable')
   rv=decode(rets[e['context']].get('value'),ret_type)
   if rv is None:raise Unknown('requested complete fixed integer return unavailable')
   return got,rv
  xs=[e for e in acts.values()if e['definition']==goal['definition_id']]
  if goal['call_node_id'] is not None:xs=[e for e in xs if direct(e)==goal['call_node_id']]
  if len(xs)!=1:raise Unknown('target exact activation absent or ambiguous')
  e=xs[0];cx=e['context'];f=fns[e['definition']];node=direct(e);inputs,ret=values(e,goal['inputs']);checks=[{'kind':'target_input_and_return','status':status(inputs==goal['inputs']and ret==goal['expected_return']),'actual_inputs':inputs,'actual_return':ret,'actual_call_node_id':node,'actual_context':cx}]
  children=sorted((z for z in acts.values()if z.get('parent_context')==cx),key=lambda z:z['seq'])
  if goal['direct_children'] is not None:
   wanted=goal['direct_children'];actual=[];ok=len(wanted)==len(children)
   # Closed exact sequence; [] means no direct child call. A count mismatch
   # is conflict from complete actual lifecycle even if values unavailable.
   if ok:
    for z,w in zip(children,wanted):
     n=direct(z)
     if z['definition']!=w['definition_id']or n!=w['call_node_id']:ok=False;actual.append({'definition_id':z['definition'],'call_node_id':n,'seq':z['seq']});continue
     v,rv=values(z,w['inputs']);actual.append({'definition_id':z['definition'],'call_node_id':n,'seq':z['seq'],'inputs':v,'return':rv});ok=ok and v==w['inputs']and rv==w['expected_return']
   else:actual=[{'definition_id':z['definition'],'call_node_id':direct(z),'seq':z['seq']}for z in children]
   checks.append({'kind':'closed_direct_child_sequence','status':status(ok),'actual':actual,'scope':'direct actual invocation order and complete port values, not payload causation'})
  if goal['forbidden_instruction_operators']:
   branches=[q for q in x['trace']['events']if q['context']==cx and q['kind']=='branch'];bp={q['pc']:q for q in branches};cp={q['callsite']['pc']:q for q in children}
   if len(bp)!=len(branches)or len(cp)!=len(children):raise Unknown('repeated control/call site unsupported in bounded acyclic path')
   pc=0;seen=set();walk=[];used_b=set();used_c=set();bad=[]
   allowed={'const','const_int','load','bind','unbind','dup','pop','int_compare','int_binary','bit_binary','bit_unary','shift','cast_int','jump_false','jump','call','end'}
   while True:
    if pc in seen or not 0<=pc<len(f['code'])or len(walk)>=256:raise Unknown('acyclic checked path budget or unknown loop')
    i=f['code'][pc];seen.add(pc);need(i['pc']==pc,'E_EVIDENCE','checked PC order');op=i['op']
    if op not in allowed and not (op=='prim'and i.get('primitive')=='not'and i.get('b')==1):raise Unknown('unsupported target checked instruction')
    walk.append(pc)
    if {'op':op,'operator':i.get('operator')}in goal['forbidden_instruction_operators']:bad.append({'pc':pc,'op':op,'operator':i['operator'],'path':i['path']})
    if op=='end':need(rets[cx]['pc']==pc and rets[cx]['path']==i['path'],'E_EVIDENCE','exact actual target return');break
    if op=='jump_false':
     if pc not in bp:raise Unknown('missing actual branch')
     used_b.add(pc);pc=bp[pc]['successor_pc'];continue
    if op=='jump':pc=i['a'];continue
    if op=='call':
     if pc not in cp:raise Unknown('missing actual child call')
     direct(cp[pc]);used_c.add(pc)
    pc+=1
   need(used_b==set(bp)and used_c==set(cp),'E_EVIDENCE','complete actual target branch/call traversal')
   checks.append({'kind':'forbidden_operators_in_target_checked_acyclic_path','status':status(not bad),'path_pcs':walk,'conflicts':bad,'scope':'reconstructed checked target path only, no operand provenance or recursive callee path absence'})
  return {'status':'CONFLICT'if any(q['status']=='CONFLICT'for q in checks)else'MATCH','checks':checks,'actual_trace_total':y['trace']['total_events'],'actual_source_ir_agreement':True,'new_approval':False,'publication':'NOT_PUBLISHED'}
 except Unknown as ex:return unknown(str(ex))
