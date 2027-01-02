#!/usr/bin/env python3
"""Replay previously recorded actual Source/IR evidence, never execute Bind."""
import argparse,base64,copy,gzip,hashlib,json,pathlib
from structured_relation import load,observe
H=lambda x:hashlib.sha256(x).hexdigest()
def verify(base,target):
 p=base/'accepted';ev=base/'verification';doc=load(target.read_bytes());summary=json.loads((ev/'summary.json').read_bytes());start=json.loads((base/'start.stdout').read_bytes());pol=json.loads((p/'policy.json').read_bytes());pin=json.loads((p/'pin.json').read_bytes());loc=json.loads((p/'locator.json').read_bytes());assert pin==start['head_program']==loc['program'];assert summary['ok']and summary['gate_cases']==len(pol['cases'])==6 and summary['saved_source_runs']==summary['independent_ir_runs']==6
 archive=ev/'receipts.jsonl.gz';ledger=json.loads((ev/'ledger.json').read_bytes());assert H(archive.read_bytes())==ledger['archive_sha256'];rows={};seen=[]
 with gzip.open(archive,'rt')as f:
  for line in f:
   q=json.loads(line);v=base64.b64decode(q['raw'],validate=True);assert H(v)==q['raw_sha256'] and q['label'] not in rows;rows[q['label']]=v;seen.append({'label':q['label'],'raw_sha256':H(v),'raw_bytes':len(v)})
 assert seen==ledger['rows'] and len(rows)==28
 digest=summary['checked_ir_sha256'];tr=json.loads(rows['translate-stdout']);assert tr['checked_ir_sha256']==digest;ck=json.loads(rows['independent-check-stdout']);assert ck['effect_mask']==0 and ck['source_kind']=='checked_ir_only' and ck['checked_ir_sha256']==digest
 actual=[];mixed=None
 for c,g in zip(pol['cases'],start['gate']['cases']):
  n=c['id'];z=json.loads(rows['source-'+n+'-stdout']);x=z['core'];y=json.loads(rows['ir-'+n+'-stdout'])
  assert z['program']==pin and not z['host_granted'] and x['returns']==y['returns']==doc['result_type'] and x['ports']==y['ports']==[{'id':'ids','type':{'list':'i64'}}] and y['source_kind']=='checked_ir_only' and x['independent_transport_verified'] and y['independent_transport_verified'] and x['checked_ir_sha256']==y['checked_ir_sha256']==digest and x['effect_mask']==y['effect_mask']==0 and x['value']==y['value']==g['actual']['value']==c['expected'] and x['steps']==y['steps']
  a=observe(doc,c['args'],x['value']);b=observe(doc,c['args'],y['value']);assert a==b and a['status']=='MATCH';actual.append({'case':n,'source':a,'independent_ir':b,'evidence_only':True,'source_steps':x['steps']})
  if n=='mixed-duplicates':mixed=(c['args'],x['value'])
 assert mixed;inp,valid=mixed
 negatives=[]
 def probe(name,doc,inputs,result,status):
  o=observe(doc,inputs,result);assert o['status']==status,(name,o);negatives.append({'name':name,'status':status,'synthetic_not_actual_execution':True,'report':o})
 a=copy.deepcopy(valid);a['value']['inverse'][0]=1;probe('wrong inverse mapping',doc,inp,a,'CONFLICT')
 a=copy.deepcopy(valid);a['value']['counts']=[2,3,1];probe('wrong counts same total',doc,inp,a,'CONFLICT')
 a=copy.deepcopy(valid);a['value']['first_indices']=[2,1,3];probe('later position substituted for first',doc,inp,a,'CONFLICT')
 a=copy.deepcopy(valid);a['value']['counts'][0]=True;probe('boolean masquerading as i64',doc,inp,a,'UNKNOWN')
 a=copy.deepcopy(valid);a['value']['counts']=[2**63-1,2**63-1,1];probe('i64 sum overflow',doc,inp,a,'UNKNOWN')
 a=copy.deepcopy(valid);a['value']['inverse']=[];probe('projection index out of bounds',doc,inp,a,'UNKNOWN')
 probe('domain length outside declared bound',doc,{'ids':[1]*130},valid,'UNKNOWN')
 a=copy.deepcopy(doc);a['rules'][0]['must']=['eq',['field',['payload',['result'],'Ok'],'undeclared'],['literal',1]];probe('undeclared field even when rule inactive',a,{'ids':[19]*129},{'case':'Error','value':{'actual':129,'limit':128}},'UNKNOWN')
 a=copy.deepcopy(doc);a['rules'][0]['must']=['host_eval',['literal',1]];probe('unknown executable operation',a,inp,valid,'UNKNOWN')
 return {'status':'verified retained evidence only','actual_pairs':actual,'synthetic_negatives':negatives,'target_sha256':H(target.read_bytes()),'archive_sha256':H(archive.read_bytes()),'checked_ir_sha256':digest,'current_pin_equals_original_start':True,'new_bind_execution':False,'approval_granted':False,'gate':False,'not_all_inputs_proved':True}
if __name__=='__main__':
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('--evidence-dir',required=True,type=pathlib.Path);a.add_argument('--target',required=True,type=pathlib.Path);a=a.parse_args();print(json.dumps(verify(a.evidence_dir,a.target),sort_keys=True,separators=(',',':'),ensure_ascii=False))
