"""Mechanically derive isolated compiler-source experiment from frozen master.
No application/source validation, translation or evaluation in Python; Bind graphs
are the executable experiment. Types come from a small source-authoring table;
reported signatures are projected from actual generated definitions, not docs.
"""
import json,copy,hashlib,pathlib
HERE=pathlib.Path(__file__).resolve().parent
BASE=HERE.parent/'master.json'
base=json.loads(BASE.read_text()); g=copy.deepcopy(base); d=g['defs']
L=lambda x:{'list':x}; R=lambda **xs:{'record':xs}
# Current graph cannot declare a reusable named structural type. Intern once in
# this mechanical writer; the JSON below still repeats expanded type syntax.
ERROR=R(ok='bool',code='text',path='text',error='text')
STATE=R(code=L('any'),error='any',locals=L('text'),slots='any')
PORT=R(id='text',slot='i64',type='any')
FUNCTION=R(code=L('any'),effect_mask='i64',exits=L('text'),id='text',index='i64',locals=L('text'),may_pause='bool',ports=L(PORT),requires_atomic='bool',returns='any',type_params=L('text'))
SHAPE=R(ok='bool',need='i64',next=L('i64'),pop='i64',push='i64',text='text')
# Do not change raw JSON admission/error-return boundaries; tighten actual internal
# interfaces where existing bodies already construct the invariant.
def sig(fnid,ret=None,**params):
 k=fnid
 assert set(params)<=set(d[k]['params']),k
 d[k]['params'].update(params)
 if ret is not None:d[k]['returns']=ret
sig('check.field_path','text',k='text',p='text')
sig('check.segment','text',x='text')
sig('check.kind',None,k='text')
sig('check.fields',None,optional=L('text'),required=L('text'),p='text')
for k in ('check.block','check.call_expr','check.env_bind','check.expr','check.header','check.literal','check.prim','check.type'):
 sig(k,None,p='text')
sig('check.env_bind',None,k='text')
# These two helpers actually return typed values; preserve heterogeneous membership
# testing (e.g. malformed type descriptor vs list of names) as intentionally dynamic.
sig('check.identity','T',x='T');d['check.identity']['type_params']=['T']
sig('check.contains',None,xs=L('any'))
sig('lower.error',ERROR,code='text',message='text',path='text')
sig('error',ERROR,code='text',msg='text',path='text')
sig('lower.fail',STATE,code='text',message='text',path='text',state=STATE)
sig('lower.emit',STATE,a='i64',b='i64',op='text',path='text',state=STATE)
sig('lower.emit_call',STATE,edges=L('i64'),path='text',state=STATE,target='i64')
sig('lower.emit_literal',STATE,a='i64',op='text',path='text',state=STATE)
sig('lower.emit_prim',STATE,arity='i64',name='text',number='i64',path='text',state=STATE)
sig('lower.slot',STATE,name='text',state=STATE)
sig('lower.patch',STATE,at='i64',state=STATE,target='i64')
for k in ('lower.block','lower.expr','lower.stmt'):
 sig(k,STATE,path='text',state=STATE)
sig('lower.block',None,nodes=L('any'))
sig('lower.fields','bool',optional=L('text'),required=L('text'))
sig('lower.index','i64',items=L('T'),value='T');d['lower.index']['type_params']=['T']
sig('lower.member','bool',items=L('any'))
sig('lower.segment','text',text='text')
sig('lower.short_path','text',text='text')
sig('shape',SHAPE,need='i64',next=L('i64'),pop='i64',push='i64',text='text')
sig('edge_cpp','text',edges=L('i64'))
# The top-level IR and raw validators must return structured errors, not bind
# runtime traps. Keep raw heterogeneous inputs and error/success unions dynamic.
sig('function',None,index='i64')
# Effect/code/ports in validated decoded definitions can use product records;
# raw IR validation deliberately remains dynamic. Demonstrate a real consumer of
# the existing IR metadata shape; no duplicate handwritten data values.
def c(x): return {'op':'const','value':x}
def ref(k):return {'op':'ref','id':k}
def p(n,*a):return {'op':'prim','name':n,'args':list(a)}
def call(n,**a):return {'op':'call','target':n,'args':[{'port':k,'value':v} for k,v in a.items()]}
def end(v):return {'op':'end','value':v}
# No change to canonical compiler entry. This variant exposes introspection of a
# real generated function metadata row and returns its typed Port vector.
d['probe.function_ports']={'params':{'fn':FUNCTION},'returns':L(PORT),'body':[end(p('get',ref('fn'),c('ports')))]}
# This consumes a concrete success receipt defined from actual wave2 checker return
# envelope's effect entry; the dynamic DefID map stays open because no dict<K,V>.
EFFECT=R(effect_mask='i64',requires_atomic='bool')
d['probe.can_enter']={'params':{'effect':EFFECT},'returns':'bool','body':[end(p('not',p('get',ref('effect'),c('requires_atomic'))))]}
# Direct source call nodes have a typed stable target and ordered edge vector.
# No literal/op refinement or recursive Expr sum: payload stays any on purpose.
EDGE=R(port='text',value='any')
CALL_NODE=R(op='text',target='text',args=L(EDGE))
d['probe.call_ports']={'params':{'node':CALL_NODE},'returns':L('text'),'body':[
 {'op':'bind','target':'edges','value':p('get',ref('node'),c('args'))},
 {'op':'bind','target':'out','value':c([])}, {'op':'bind','target':'i','value':c(0)},
 {'op':'activate','mode':'keep','cond':p('lt',ref('i'),p('len',ref('edges'))),'body':[
   {'op':'bind','target':'out','value':p('append',ref('out'),p('get',p('get',ref('edges'),ref('i')),c('port')))},
   {'op':'bind','target':'i','value':p('add',ref('i'),c(1))}]},end(ref('out'))]}
# Existing structural types can distinguish wrappers by fields but not same-layout
# nominal roles. Keep explicit experiments for both outcomes.
d['probe.resolve']={'params':{'definition':'text','port':'text'},'returns':L('text'),'body':[end({'op':'list','items':[ref('definition'),ref('port')]})]}
d['probe.resolve_wrapped']={'params':{'definition':R(def_id='text'),'port':R(port_id='text')},'returns':L('text'),'body':[end({'op':'list','items':[p('get',ref('definition'),c('def_id')),p('get',ref('port'),c('port_id'))]})]}
# Derive the machine-readable signature projection from the executable source.
def count(t):
 if t=='any':return (1,1)
 if isinstance(t,str):return (0,1)
 children=list(t['record'].values()) if 'record'in t else [t['list']]
 counts=[count(x) for x in children];return (sum(a for a,_ in counts),sum(b for _,b in counts))
def metrics(defs,keys):
 ports=[t for k in keys for t in list(defs[k]['params'].values())+[defs[k]['returns']]]
 return {'ports_and_returns':len(ports),'root_any':sum(t=='any' for t in ports),'nested_any_leaves':sum(count(t)[0] for t in ports),'type_leaves':sum(count(t)[1] for t in ports)}
def dump(name,obj):(HERE/name).write_text(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
dump('master_typed.json',g)
sha=hashlib.sha256((HERE/'master_typed.json').read_bytes()).hexdigest()
projection={'schema':1,'source_sha256':sha,'frozen_source_sha256':hashlib.sha256(BASE.read_bytes()).hexdigest(),'metrics_before':metrics(base['defs'],base['defs']),'metrics_after_same_defs':metrics(d,base['defs']),'signatures':{k:{'ports':v['params'],'returns':v['returns'],'type_params':v.get('type_params',[])} for k,v in d.items()}}
dump('signature-map.json',projection)
print(projection['metrics_before'],projection['metrics_after_same_defs'])
