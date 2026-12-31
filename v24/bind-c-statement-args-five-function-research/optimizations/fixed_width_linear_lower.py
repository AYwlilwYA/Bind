"""Pure original typed primitive wire draft from verified linear SSA only."""
import fixed_width_cfg_contract as V

def desc(t):
 w,s=V.TYPES[V.typ(t)];return {'kind':'int','bits':w,'signed':s}
def ref(x):return {'op':'ref','id':x}
def _lower_verified(raw,*,expected_raw_sha256,expected_origin,package_id):
 V.need(type(expected_origin)is dict and expected_origin.get('kind')=='synthetic','E_SCOPE','public extracted emitter has no authenticated compiler-origin admission route')
 r=V.verify(raw,expected_raw_sha256=expected_raw_sha256,expected_origin=expected_origin);x=r['cfg']
 V.need(type(package_id)is str and 0<len(package_id)<=96 and all(V.C_ID.fullmatch(s)for s in package_id.split('.')),'E_INPUT','bounded package identity')
 name='c'+x['symbol'].encode('ascii').hex();V.need(len(name)<=65,'E_RESOURCE','bounded injective C symbol name')
 names={p['ssa']:'p'+str(i)for i,p in enumerate(x['params'])}
 params={names[p['ssa']]:desc(p['type'])for p in x['params']}
 port_order=[{'source_name':p['source_name'],'ssa':p['ssa'],'port':names[p['ssa']],'type':desc(p['type'])}for p in x['params']]
 def expr(v,t):
  if 'ssa'in v:return ref(names[v['ssa']])
  w,_=V.TYPES[t];a=v['literal'];return {'op':'const_int','type':desc(t),'bits_hex':format(a%(1<<w),f'0{w//4}x')}
 proof_by={p['dst']:p for p in r['interval_proof']};body=[];events=[]
 for b in x['blocks']:
  for o in b['ops']:
   t=o['type'];op=o['op'];dst=o['dst'];mode=proof_by[dst]['derived_mode']
   if op=='copy':z=expr(o['src'],t)
   elif op=='cast':z={'op':'cast_int','to':desc(t),'mode':mode,'value':expr(o['src'],o['from'])}
   elif op=='binary':
    op2=o['operator'];z={'op':'int_binary'if op2 in ('add','sub','mul')else'bit_binary','operator':op2,'args':[expr(o['lhs'],t),expr(o['rhs'],t)]}
    if mode is not None:z['overflow']=mode
   elif op=='shift':z={'op':'shift','operator':o['operator'],'count_policy':'checked','args':[expr(o['src'],t),expr(o['count'],'u32')]}
   else:raise AssertionError('verified op absent')
   n='v'+str(len(body));names[dst]=n;events.append({'block':b['id'],'wire_index':len(body),'ssa':dst,'local':n,'proof':proof_by[dst]});body.append({'op':'bind','target':n,'value':z})
  if b['terminator']['op']=='return':body.append({'op':'end','value':expr(b['terminator']['value'],x['returns'])})
 definition={'params':params,'returns':desc(x['returns']),'body':body}
 package={'id':package_id,'version':'1','exports':[name],'modules':{'main':{'defs':{name:definition}}}}
 wire={'schema':'bind-bundle-v1','entry':{'package':package_id,'version':'1','def':name},'packages':[{'id':package_id,'version':'1','exports':[name],'defs':{name:definition}}]}
 out={'package':package,'wire':wire,'proof':{'symbol':x['symbol'],'bind_definition':name,'ports_in_c_order':port_order,'return_type':desc(x['returns']),'origin':x['origin'],'normalized_sha256':expected_raw_sha256,'events':events,'original_check_performed':False,'runtime':False,'business_accepted':False,'native':False}}
 V.need(len(V.canon(out))<=V.MAX_OUTPUT,'E_RESOURCE','bounded emitted source and proof')
 return out

def lower_synthetic(raw,*,expected_raw_sha256,expected_origin,package_id):
 V.need(expected_origin.get('kind')=='synthetic','E_SCOPE','compiler-origin graph requires capture and actual source/SSA proof')
 return _lower_verified(raw,expected_raw_sha256=expected_raw_sha256,expected_origin=expected_origin,package_id=package_id)
