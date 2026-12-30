"""Pure bounded inspection of supplied file-lifecycle JSON: never executes,
authenticates a program, grants authority, exposes paths, or certifies a run."""
import argparse,hashlib,json,pathlib,sys
OPS={1:'open',2:'dup',3:'read',4:'write',5:'close',6:'publish',7:'vm_return'}
ROLES={0:'vm',1:'input_owner',2:'output_directory',3:'anonymous_stage',4:'provider_input',5:'provider_output'}
class EvidenceError(ValueError):pass
def need(x,why):
 if not x:raise EvidenceError(why)
def uint(x,maxv):return type(x)is int and 0<=x<=maxv
def summarize(receipt):
 need(type(receipt)is dict,'receipt object required')
 l=receipt.get('file_lifecycle')
 need(type(l)is dict and set(l)=={'schema','scope','event_stream_complete','events'} and l['schema']=='bind.file-lifecycle-v1'and l['scope']=='owned_single_stream_descriptor_events'and type(l['event_stream_complete'])is bool,'exact lifecycle receipt required')
 events=l['events'];need(type(events)is list and len(events)<=2048,'bounded event array')
 present={};closed={};read_bytes=write_bytes=read_calls=0;pub=ret=0;out=[]
 for i,e in enumerate(events,1):
  need(type(e)is dict and set(e)=={'seq','resource_id','parent_id','event','role','success','bytes'} and type(e['seq'])is int and e['seq']==i and uint(e['resource_id'],2048)and uint(e['parent_id'],2048)and type(e['event'])is int and e['event']in OPS and type(e['role'])is int and e['role']in ROLES and type(e['success'])is bool and uint(e['bytes'],2**63-1),'invalid event fields')
  k,role,rid,parent,ok,n=e['event'],e['role'],e['resource_id'],e['parent_id'],e['success'],e['bytes']
  need(n==0 or ok and k in (3,4),'bytes on invalid event')
  if k in (1,2):
   need((k==1 and role in (1,2,3))or(k==2 and role in (4,5)),'acquisition role')
   expected_parent={1:0,2:0,3:2,4:1,5:3}[role]
   need((not expected_parent and parent==0)or(expected_parent and parent in present and parent not in closed and present[parent]['role']==expected_parent),'missing or invalid acquisition parent')
   need((ok and rid>0 and rid not in present)or(not ok and rid==0),'invalid acquired instance')
   if ok:present[rid]=e
  elif k==7:
   need(role==rid==parent==n==0 and ok and ret==0,'invalid VM return event');ret=i
  else:
   need(parent==0 and rid in present and rid not in closed and present[rid]['role']==role,'unknown/closed resource or wrong role')
   if k==5:closed[rid]=e # false is UNKNOWN, never release.
   elif k==3:need(role==4,'read role');read_calls+=int(ok);read_bytes+=n
   elif k==4:need(role==5,'write role');write_bytes+=n
   elif k==6:need(role==3 and ok and ret and pub==0,'invalid publication');pub=i
  out.append({'seq':i,'event':OPS[k],'resource_id':rid or None,'parent_id':parent or None,'role':ROLES[role],'reported_success':ok,'reported_bytes':n})
 complete=l['event_stream_complete'];aggregate=receipt.get('atomic_output')
 # This is structural cross-check only. A user can fabricate both objects.
 if complete:
  need(type(aggregate)is dict and all(uint(aggregate.get(k),2**63-1)for k in ('read_calls','read_bytes','staged_bytes'))and type(aggregate.get('published'))is bool,'missing aggregate')
  need((read_calls,read_bytes,write_bytes,bool(pub))==(aggregate['read_calls'],aggregate['read_bytes'],aggregate['staged_bytes'],aggregate['published']),'event/aggregate mismatch')
 resources=[]
 for rid,a in sorted(present.items()):
  z=closed.get(rid);resources.append({'resource_id':rid,'parent_id':a['parent_id']or None,'role':ROLES[a['role']],'acquire_seq':a['seq'],'close_seq':z['seq']if z else None,'reported_release_status':'successful_close_reported'if z and z['success']else'UNKNOWN'})
 dig=receipt.get('checked_ir_sha256');need(type(dig)is str and len(dig)==64 and all(c in '0123456789abcdef'for c in dig),'missing checked IR digest')
 return {'schema':'bind.file-lifecycle-inspection-v1','provenance':'UNVERIFIED_SUPPLIED_RECEIPT','integrity_only_not_authority':True,'checked_ir_sha256':dig,'reported_event_stream_complete':complete,'reported_resources':resources,'reported_successful_close_count':sum(z['success']for z in closed.values()),'reported_unresolved_release_count':sum(r['reported_release_status']=='UNKNOWN'for r in resources),'reported_publication':bool(pub)if complete else'UNKNOWN','reported_events':out,'scope':'structure of supplied event claims only; no execution, authentication, graph ownership, or general leak decision'}
def to_dot(x):
 lines=['digraph file_lifecycle {','rankdir=TB; node [shape=box,style=rounded];','label="UNVERIFIED SUPPLIED RECEIPT | reported events only";']
 for e in x['reported_events']:
  label=f"{e['seq']}: {e['event']} {e['role']}"
  if e['resource_id']:label+=f" R{e['resource_id']}"
  if e['parent_id']:label+=f" parent R{e['parent_id']}"
  if e['event'] in ('read','write'):label+=f" {e['reported_bytes']} bytes"
  label+=" reported success" if e['reported_success'] else " UNKNOWN"
  lines.append(f"n{e['seq']} [label={json.dumps(label)}];")
  if e['seq']>1:lines.append(f"n{e['seq']-1} -> n{e['seq']};")
 for r in x['reported_resources']:
  if r['reported_release_status']=='UNKNOWN':
   lines.append(f"unknown{r['resource_id']} [label=\"R{r['resource_id']} release UNKNOWN\",color=red];")
   lines.append(f"n{r['acquire_seq']} -> unknown{r['resource_id']} [style=dashed];")
 if not x['reported_event_stream_complete']:lines.append('incomplete [label="INCOMPLETE: additional observations UNKNOWN",color=red];')
 return '\n'.join(lines+['}'])+'\n'
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('receipt',type=pathlib.Path);p.add_argument('--expected-sha256',help='optional file integrity only, never runtime authentication');p.add_argument('--format',choices=('json','dot'),default='json');a=p.parse_args()
 try:
  with a.receipt.open('rb')as f:raw=f.read(1024*1024+1)
  need(len(raw)<=1024*1024,'bounded receipt bytes')
  if a.expected_sha256 is not None:need(hashlib.sha256(raw).hexdigest()==a.expected_sha256,'supplied file SHA differs')
  # Reject duplicate JSON keys rather than silently normalizing ambiguity.
  def obj(pairs):
   d={}
   for k,v in pairs:need(k not in d,'duplicate key');d[k]=v
   return d
  x=summarize(json.loads(raw,object_pairs_hook=obj));print(to_dot(x)if a.format=='dot'else json.dumps(x,sort_keys=True,ensure_ascii=False))
 except (OSError,ValueError,TypeError,RecursionError)as e:
  print(json.dumps({'ok':False,'code':'E_EVIDENCE','message':str(e)if isinstance(e,EvidenceError)else 'invalid bounded supplied receipt'}));return 2
 return 0
if __name__=='__main__':sys.exit(main())
