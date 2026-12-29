"""Materialize only actual pinned ordinary checked Bind constant-expression results."""
from __future__ import annotations
import copy,re
MAX_UNIQUE=512
MAX_USES=8192
MAX_GRAPH_BYTES=8*1024*1024
MAX_BATCH=64
MAX_BATCH_BYTES=1024*1024
class Evaluator:
 def __init__(self,w,abi_name,core_sha,runner):
  self.w=w;self.abi_name=abi_name;self.core_sha=core_sha;self.runner=runner;self.values={};self.uses=[];self.batches=[];self.graph_bytes=0
  w.need(isinstance(core_sha,str)and re.fullmatch(r'[0-9a-f]{64}',core_sha),'E_PIN','exact actual constant execution engine SHA required')
 def evaluate(self,a,n,t,where):return self.evaluate_many(a,[(n,t,where)])[0]
 def evaluate_many(self,a,items):
  w=self.w;w.need(a==w.abi_for(self.abi_name),'E_ABI','constant execution ABI differs')
  w.need(len(self.uses)+len(items)<=MAX_USES,'E_RESOURCE','bounded constant expression uses')
  prepared=[];pending={}
  for n,t,where in items:
   g,ng=w.constant_expression(self.abi_name,n,t);b=w.canon(g);sha=w.digest(g)
   if sha not in self.values and sha not in pending:
    w.need(len(self.values)+len(pending)<MAX_UNIQUE and self.graph_bytes+len(b)<=MAX_GRAPH_BYTES,'E_RESOURCE','bounded unique constant graphs')
    self.graph_bytes+=len(b);pending[sha]=(g,ng,t,where,len(b))
   prepared.append((sha,t,where))
  # Batch actual evaluations into one closed ordinary root returning typed
  # records, with each original expression function ID in real trap paths.
  # No arithmetic or guard is evaluated by Python.
  batch=[];size=0
  for sha,row in pending.items():
   if batch and (len(batch)>=MAX_BATCH or size+row[-1]>MAX_BATCH_BYTES):
    self.run_batch(batch);batch=[];size=0
   batch.append((sha,row));size+=row[-1]
  if batch:self.run_batch(batch)
  out=[]
  for sha,t,where in prepared:
   row=self.values[sha];w.need(row['destination_c_type']==t.name or row['value'].get('type')==t.descriptor(),'E_PIN','constant cache destination type differs',where)
   self.uses.append({'source_sha256':sha,'destination_c_type':t.name,'where':where});out.append(copy.deepcopy(row['value']))
  return out
 def run_batch(self,batch):
  w=self.w;defs={};fields={};types={};places={}
  # The full expression digest avoids any accidental short-hash identity.
  for sha,(g,ng,t,where,_) in batch:
   i='expr-'+sha;f=g['defs'][g['entry']];defs[i]=f;fields[i]={'op':'call','target':i,'args':[]};types[i]=f['returns'];places[i]=where
  defs['constant-batch']={'params':{},'returns':{'record':types},'body':[{'op':'end','value':{'op':'record','fields':fields}}]}
  g={'schema':1,'entry':'constant-batch','defs':defs};batch_sha=w.digest(g);checked,check_rc,run,run_rc=self.runner(g,batch_sha)
  def failed(r,rc,kind):
   if rc==0 and r.get('ok'):return
   path=str(r.get('path',''));where=next((pos for i,pos in places.items()if i in path),batch[0][1][3])
   w.need(False,r.get('code','E_CONST'),'actual constant batch '+kind+' rejected: '+str(r.get('message',''))+'; core path '+path,where)
  failed(checked,check_rc,'check')
  w.need(checked.get('source_sha256')==batch_sha and checked.get('effect_mask')==0 and checked.get('may_pause') is False and checked.get('requires_atomic') is False,'E_PIN','actual pure closed constant check identity differs')
  failed(run,run_rc,'execution')
  w.need(run.get('source_sha256')==batch_sha and run.get('effect_mask')==0,'E_PIN','actual constant run identity/effect differs')
  results=run.get('value');w.need(isinstance(results,dict)and set(results)==set(fields),'E_PIN','actual constant batch result shape differs')
  for sha,(_,ng,t,where,_) in batch:
   i='expr-'+sha;result=results[i]
   w.need(isinstance(result,dict)and set(result)=={'value',*('guard'+str(j)for j in range(ng))}and all(type(result['guard'+str(j)])is bool for j in range(ng)),'E_PIN','actual constant result/guard shape differs',where)
   w.need(all(result['guard'+str(j)]is True for j in range(ng)),'E_C_DOMAIN','actual C signed shift domain guard failed',where)
   value=result['value']
   if t.is_bool:
    w.need(type(value)is bool,'E_TYPE','actual bool constant result differs',where);literal={'op':'const','value':value}
   else:
    w.need(isinstance(value,dict)and set(value)=={'type','bits_hex'}and value['type']==t.descriptor()and isinstance(value['bits_hex'],str)and re.fullmatch(r'[0-9a-f]{'+str(t.bits//4)+r'}',value['bits_hex']),'E_TYPE','actual typed integer constant result differs',where)
    literal={'op':'const_int',**value}
   self.values[sha]={'source_sha256':sha,'batch_source_sha256':batch_sha,'function_id':i,'destination_c_type':t.name,'value':literal,'guard_count':ng,'guard_results':[result['guard'+str(j)]for j in range(ng)]}
  self.batches.append({'source_sha256':batch_sha,'derived_checked_source':g,'expression_source_sha256s':[sha for sha,_ in batch],'checked':checked,'actual_run':run})
 def projection(self):
  return {'profile':'bind-c-typed-constant-v1','actual_core_sha256':self.core_sha,'unique_values':[r for _,r in sorted(self.values.items())],'uses':copy.deepcopy(self.uses)}
 def receipt(self):
  return {'projection':self.projection(),'actual_batches':self.batches,'scope':'bounded strict C integer expression lowered by existing body_engine then actual ordinary core check+run; batched typed results; no Python C arithmetic evaluator'}
