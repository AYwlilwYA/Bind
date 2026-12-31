"""Self-authored synthetic shapes only. No C, compiler, protected source/model or Bind runtime."""
import sys
from pathlib import Path
root=Path(__file__).resolve().parent;sys.path.insert(0,str(root))
import typed_cfg_contract as a
import copy,json
assert Path(a.__file__).absolute()==root/'typed_cfg_contract.py'
def b(k,p,s,ops,t,phi=None):return {'id':k,'predecessors':p,'successors':s,'phi':[]if phi is None else phi,'memory_phi':[],'ops':ops,'terminator':t}
def c(dst,x,t='i64'):return {'op':'const','dst':dst,'type':t,'value':x}
def cp(dst,src,t='i64'):return {'op':'copy','dst':dst,'type':t,'src':src}
def go(k):return {'op':'goto','target':k}
def br(cond,y,n):return {'op':'branch','cond':cond,'true':y,'false':n}
def ret(v):return {'op':'return','value':v}
def diamond():
 return {'schema':a.SCHEMA,'origin':{'kind':'synthetic','fixture_sha256':a.digest(b'own synthetic typed diamond v1')},'entry':1,'params':[{'name':'x','type':'i64'}],'returns':'i64','blocks':[
 b(1,[],[2,3],[c('zero',0),{'op':'eq_i64','dst':'cond','type':'bool','lhs':'x','rhs':'zero'}],br('cond',2,3)),b(2,[1],[4],[cp('left','x')],go(4)),b(3,[1],[4],[c('right',3)],go(4)),b(4,[2,3],[],[],ret('x'))]}
def complete_phi():
 x=diamond();x['blocks'][3]['phi']=[{'dst':'joined','type':'i64','incoming':[{'pred':2,'src':{'ssa':'left'}},{'pred':3,'src':{'ssa':'right'}}]}];x['blocks'][3]['terminator']=ret('joined');return x
def call(x,op=a.verify,origin='synthetic'):
 raw=a.canon(x);return op(raw,expected_raw_sha256=a.digest(raw),expected_origin=origin)
results={}
def passed(n):results[n]={'ok':True}
def refuse(n,code,fn):
 try:fn()
 except a.Refusal as ex:assert ex.code==code,(n,ex.code,ex);results[n]={'ok':True,'refused':True,'code':ex.code};return
 raise AssertionError('unexpected acceptance '+n)
def neg(n,code,fn,base=diamond,op=a.verify):
 x=base();fn(x);refuse(n,code,lambda:call(x,op))
x=diamond();v=call(x);assert v['phi_count']==0 and v['ssa_count']==5 and v['origin_authentication']=='not_performed_here' and v['scope']=='closed_scalar_structural_only';passed('typed_structural_diamond')
r=call(x,a.optimize);assert r==call(x,a.optimize) and r['complete_program']is False and r['execution_performed']is False and r['business_accepted']is False and r['proof']['roots']==[1,4] and r['proof']['inside']==[(1,2),(1,3)] and r['proof']['boundary']==[(2,4),(3,4)]
assert r['fragments'][1][-1]['cond']=={'op':'ref','id':'v_cond'} and r['fragments'][1][-1]['body'][0]['target']=='v_left' and r['fragments'][1][-1]['else'][0]['target']=='v_right';assert r['fragments'][4]==[{'op':'end','value':{'op':'ref','id':'v_x'}}];passed('detached_order_preserving_forest')
v=call(complete_phi());assert v['phi_count']==1 and v['phi'][4]['joined']=={2:'left',3:'right'};passed('complete_phi_edge_typed_structural_only')
l=complete_phi();l['blocks'][3]['phi'][0]['incoming'][0]['src']={'literal':7};assert call(l)['phi'][4]['joined']=={2:None,3:'right'};passed('phi_exact_literal_structure')
refuse('executable_phi_not_implemented','E_SCOPE',lambda:call(complete_phi(),a.optimize))
neg('missing_phi_inventory','E_INPUT', lambda x:x['blocks'][2].pop('phi'))
neg('missing_memory_phi_inventory','E_INPUT',lambda x:x['blocks'][2].pop('memory_phi'))
neg('nonempty_memory_phi','E_SCOPE',lambda x:x['blocks'][2]['memory_phi'].append({'unknown':'actual not within subset'}))
neg('incomplete_phi_predecessor','E_REF',lambda x:x['blocks'][3]['phi'][0]['incoming'].pop(),complete_phi)
neg('duplicate_phi_predecessor','E_REF',lambda x:x['blocks'][3]['phi'][0]['incoming'].append({'pred':2,'src':{'ssa':'left'}}),complete_phi)
neg('phi_wrong_edge_dominance','E_REF',lambda x:x['blocks'][3]['phi'][0]['incoming'][0]['src'].__setitem__('ssa','right'),complete_phi)
neg('phi_wrong_type','E_TYPE',lambda x:x['blocks'][3]['phi'][0]['incoming'][0]['src'].__setitem__('ssa','cond'),complete_phi)
neg('bad_literal_type_bool_not_i64','E_TYPE',lambda x:x['blocks'][0]['ops'][0].__setitem__('value',True))
neg('literal_outside_i64','E_TYPE',lambda x:x['blocks'][0]['ops'][0].__setitem__('value',2**63))
neg('unsupported_arithmetic','E_SCOPE',lambda x:x['blocks'][0]['ops'][0].__setitem__('op','checked_add'))
neg('unsupported_c_raw','E_INPUT',lambda x:x.__setitem__('c_source','not permitted'))
neg('unsupported_type','E_SCOPE',lambda x:x['params'][0].__setitem__('type','u32'))
neg('duplicate_ssa','E_REF',lambda x:x['blocks'][1]['ops'][0].__setitem__('dst','zero'))
neg('unknown_ssa','E_REF',lambda x:x['blocks'][1]['ops'][0].__setitem__('src','missing'))
neg('nondominating_sibling','E_REF',lambda x:x['blocks'][1]['ops'][0].__setitem__('src','right'))
neg('branch_wrong_type','E_TYPE',lambda x:x['blocks'][0]['terminator'].__setitem__('cond','x'))
neg('branch_duplicate_target','E_REF',lambda x:x['blocks'][0]['terminator'].__setitem__('false',2))
neg('dynamic_indirect_target','E_SCOPE',lambda x:x['blocks'][1]['terminator'].__setitem__('op','indirect'))
neg('raw_noninteger_target','E_INPUT',lambda x:x['blocks'][1]['terminator'].__setitem__('target',{'ssa':'x'}))
neg('incomplete_edge_inventory','E_REF',lambda x:x['blocks'][1]['predecessors'].clear())
neg('unreachable_block','E_REF',lambda x:x['blocks'].append(b(5,[],[],[],ret('x'))))
neg('unbounded_values','E_RESOURCE',lambda x:x['params'].extend({'name':'p'+str(i),'type':'i64'}for i in range(a.MAX_VALUES)))
raw=a.canon(diamond());refuse('wrong_selected_sha','E_STALE',lambda:a.verify(raw,expected_raw_sha256='0'*64,expected_origin='synthetic'))
refuse('raw_noncanonical','E_INPUT',lambda:a.verify(raw+b'\n',expected_raw_sha256=a.digest(raw+b'\n'),expected_origin='synthetic'))
wrong=b'{"schema":"a","schema":"b"}';refuse('duplicate_json_key','E_INPUT',lambda:a.verify(wrong,expected_raw_sha256=a.digest(wrong),expected_origin='synthetic'))
refuse('synthetic_not_compiler_capture','E_INPUT',lambda:call(diamond(),origin='compiler_capture'))
# Explicit CFG chain bound: syntactically valid graph, no phi, but forest
# nesting above the admitted per-path depth must refuse before rendering.
def long_chain():
 n=a.MAX_INLINE_DEPTH+2;x=diamond();x['blocks']=[b(k,[]if k==1 else [k-1],[]if k==n else [k+1],[],ret('x')if k==n else go(k+1))for k in range(1,n+1)];return x
refuse('forest_nesting_bound','E_RESOURCE',lambda:call(long_chain(),a.optimize))
print(json.dumps({'scope':'synthetic structural typed CFG only; no runtime, compiler or external capture','results':results,'passed':len(results)},sort_keys=True,separators=(',',':')))
