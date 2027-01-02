"""Strict read-only source-local flow panel. User supplies independent intent
and explicit role-to-current-anchor mapping. Original CLI owns all evidence."""
import hashlib,json,re,secrets,stat,os,struct
from pathlib import Path

def need(ok,msg):
 if not ok:raise ValueError(msg)
def exact(x,keys):need(type(x)is dict and set(x)==set(keys),'invalid flow input fields')
def canonical(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def parse(text):
 def pairs(xs):
  d={}
  for k,v in xs:need(k not in d,'duplicate independent intent field');d[k]=v
  return d
 return json.loads(text,object_pairs_hook=pairs,parse_constant=lambda _: (_ for _ in ()).throw(ValueError('invalid number')))
def identity(v):need(type(v)is str and 0<len(v)<=256,'exact bounded flow identity');return v
# The only additional receipt field supported is tightly bound to the
# original verified public CLI's independently validated read-only WAL.
# Hashing bounded main/WAL bytes is physical integrity only: no SQL,
# checkpoint, graph read/modify, authority reconstruction or writer.
CAP=64*1024*1024
WAL_CLI_SHA='a680df673e565d88096972354b107337245e82ea9e074cb38e16d0b4f7d814d2'
WAL_GUARD_SHA='12959be25c110c8f3f07d564a37215b5d0b874756f6c2f9a1b2e5cb3787d9e83'
WAL_FIELD='current_readonly_wal_observation'
def stable_capture(p,cap):
 need(p.resolve()==p,'exact nonsymlink readonly physical evidence path')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  a=os.fstat(fd);key=lambda z:(z.st_dev,z.st_ino,z.st_mode,z.st_size,z.st_mtime_ns,z.st_ctime_ns,z.st_nlink)
  need(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and 0<a.st_size<=cap,'bounded regular single-link readonly evidence')
  with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(cap+1)
  need(len(b)==a.st_size and key(a)==key(os.fstat(fd))==key(p.lstat())and p.resolve()==p,'physical evidence changed during capture')
  return b,key(a)
 finally:os.close(fd)
def wal_family_before(s):
 db=s.loc.parent/'program.sqlite';wal=Path(str(db)+'-wal')
 if not os.path.lexists(wal):return None
 z=wal.lstat()
 need(wal.resolve()==wal and stat.S_ISREG(z.st_mode)and z.st_nlink==1,'exact WAL physical path')
 if z.st_size==0:return None
 need(s.flow_only and not s.allow and s.cli_sha==WAL_CLI_SHA,'this WAL UI supports only exact reviewed readonly combined CLI')
 gp=s.cli.parent/'source_local_wal_read_guard.py'
 need(sha(stable_capture(s.cli,8*1024*1024)[0])==s.cli_sha and sha(stable_capture(gp,1024*1024)[0])==WAL_GUARD_SHA,'exact current CLI and original WAL guard')
 lb,lk=stable_capture(s.loc,65536);pb,pk=stable_capture(s.pin_file,65536);loc=parse(lb.decode());pin=parse(pb.decode())
 need(loc.get('schema')=='bind-local-source-development-locator-v1'and loc.get('store_id')==pin.get('store_id')and pin==s.pin,'exact actual current locator and Pin')
 need(not os.path.lexists(str(db)+'-journal'),'no journal/recovery permitted')
 main,mk=stable_capture(db,CAP);w,wk=stable_capture(wal,CAP-len(main));shm=Path(str(db)+'-shm');ss=shm.lstat();sk=(ss.st_dev,ss.st_ino,ss.st_mode,ss.st_size)
 need(shm.resolve()==shm and stat.S_ISREG(ss.st_mode)and ss.st_nlink==1 and 0<ss.st_size<=64*1024 and ss.st_blocks*512<=64*1024 and len(main)+len(w)+ss.st_size<=CAP,'exact bounded WAL/SHM family')
 need(len({mk[:2],wk[:2],sk[:2],lk[:2],pk[:2]})==5,'distinct physical authority evidence')
 frames=complete_frames(main,w)
 return {'summary':{**frames,'main_sha256':sha(main),'wal_sha256':sha(w)},'stamps':(mk,wk,sk,lk,pk),'locator_sha256':sha(lb),'pin_sha256':sha(pb),'program':pin}
def exact_flow_report(s,report,x,before):
 # Original no-WAL path is still exact comparison. No extra field permitted.
 if WAL_FIELD not in x:
  need(before is None and report==x,'exact session-local original flow report required')
  return
 fields={'actual_cases','all_inputs_proved','approval_granted','catalog','database_write','execution_performed','host_granted','independent_reference_authority','independent_reference_sha256','local_build_attestation_sha256','local_core_sha256','native_admitted','official_equivalence_claimed','ok','program','publication','schema','source_local_read_only','status'}
 need(type(report)is dict and set(report)==fields and type(x[WAL_FIELD])is dict and set(x)==fields|{WAL_FIELD}and {k:v for k,v in x.items()if k!=WAL_FIELD}==report,'exact original flow report plus only exact WAL observation required')
 w=x[WAL_FIELD];fields={'frames','terminal_commit_frame','database_pages','page_size','main_sha256','wal_sha256'}
 need(set(w)==fields and all(type(w[k])is int and w[k]>0 for k in ('frames','terminal_commit_frame','database_pages','page_size')) and all(type(w[k])is str and re.fullmatch(r'[0-9a-f]{64}',w[k]) for k in ('main_sha256','wal_sha256')),'exact bounded WAL observation field types')
 need(before is not None and x['program']==before['program']==s.pin and x[WAL_FIELD]==before['summary'],'actual current bounded WAL receipt differs')
 need(wal_family_before(s)==before,'actual current WAL or Pin changed')

def complete_frames(main, wal):
    need(main[:16] == b'SQLite format 3\x00' and len(wal) >= 32 and (len(main) + len(wal) <= CAP), 'bounded normal SQLite WAL family required')
    magic, version, ps, seq, salt1, salt2, c0, c1 = struct.unpack('>8I', wal[:32])
    need(magic in (931071618, 931071619) and version == 3007000 and (ps == 4096) and (ps == int.from_bytes(main[16:18], 'big')), 'exact supported normal SQLite 4096-page WAL format')
    order = '<' if magic == 931071618 else '>'
    mask = (1 << 32) - 1

    def checksum(b, state=(0, 0)):
        a, c = state
        for x, y in struct.iter_unpack(order + 'II', b):
            a = a + x + c & mask
            c = c + y + a & mask
        return (a, c)
    need(checksum(wal[:24]) == (c0, c1), 'WAL header checksum differs')
    step = 24 + ps
    need((len(wal) - 32) % step == 0, 'incomplete WAL frame')
    state = (c0, c1)
    nframe = 0
    last = 0
    pages = 0
    for i in range(32, len(wal), step):
        fr = wal[i:i + 24]
        data = wal[i + 24:i + step]
        pg, n, s1, s2, f0, f1 = struct.unpack('>6I', fr)
        need((s1, s2) == (salt1, salt2) and 0 < pg <= CAP // ps, 'WAL frame salt/page differs')
        state = checksum(fr[:8] + data, state)
        need(state == (f0, f1), 'WAL frame checksum differs')
        nframe += 1
        if n:
            need(n <= CAP // ps, 'bounded committed WAL pages')
            last = nframe
            pages = n
    need(nframe > 0 and last == nframe, 'WAL tail lacks complete terminal commit')
    return {'frames': nframe, 'terminal_commit_frame': last, 'database_pages': pages, 'page_size': ps}

class FlowPanel:
 def __init__(self,session):
  self.s=session;self.snapshot=None;self.intent=None
  x=session.call('check');c=x['core']
  self.context={'entry':identity(c['entry']),'checked_ir_sha256':identity(c['checked_ir_sha256']),'scope':'original checked current local graph; flow catalog confirms supported exact locked scope'}
 def run(self,req,limit):
  s=self.s;s.seq+=1;dest=s.work/('flow-evidence-'+str(s.seq))
  before=wal_family_before(s)
  x=s.call('flow',req,('--trace-limit',str(limit),'--budget','4000000','--output',str(dest)))
  need(x.get('schema')=='bind.source-local-call-flow-reference-report-v1'and x.get('source_local_read_only')is True and x.get('database_write')is False and x.get('approval_granted')is False and x.get('publication')=='NOT_PUBLISHED'and x.get('host_granted')is False and x.get('native_admitted')is False and x.get('official_equivalence_claimed')is False and x.get('all_inputs_proved')is False,'original flow readonly authority not confirmed')
  need(x['program']==s.pin and x['catalog']['program']==s.pin and x['catalog']['checked_ir_sha256']==self.context['checked_ir_sha256'],'exact original current flow identity differs')
  z=s.work.stat();report=dest/'call-flow-reference.json'
  need((z.st_dev,z.st_ino)==s.work_identity and dest.parent.resolve(strict=True)==s.work.resolve(strict=True) and re.fullmatch(r'flow-evidence-[1-9][0-9]*',dest.name)and stat.S_ISDIR(dest.lstat().st_mode)and stat.S_ISREG(report.lstat().st_mode),'exact session-local original flow report required')
  original=parse(stable_capture(report,4*1024*1024)[0].decode('utf-8'));exact_flow_report(s,original,x,before)
  return x,dest.name
 def catalog(self,b):
  exact(b,());self.snapshot=self.intent=None
  x,folder=self.run(None,16384);need(x['status']=='STATIC_CATALOG_ONLY'and x['execution_performed']is False and x['actual_cases']==[]and x['independent_reference_authority']=='NOT_SUPPLIED','static catalog must not execute or infer')
  cat=x['catalog'];rows=cat['anchors']
  need(type(rows)is list and 1<=len(rows)<=512 and len({r['node_id']for r in rows})==len(rows),'bounded unique original call catalog; larger reports use original CLI')
  token=secrets.token_urlsafe(24);self.snapshot={'id':token,'program':self.s.pin.copy(),'catalog':cat}
  result={'ok':True,'program':self.s.pin,'catalog_token':token,'catalog':cat,'execution_performed':False,'evidence_directory':folder}
  need(len(canonical(result))<=512*1024,'bounded UI static catalog; use original full CLI report for larger projects')
  return result
 def current(self,token):
  z=self.snapshot;need(z and z['id']==token and z['program']==self.s.pin,'obtain actual current flow catalog first');return z
 def load_intent(self,b):
  exact(b,('catalog_token','intent_text'));z=self.current(b['catalog_token']);self.intent=None
  text=b['intent_text'];need(type(text)is str and 0<len(text.encode())<=65536,'bounded independently authored UTF-8 intent text')
  x=parse(text);need(type(x)is dict and 1<=len(x)<=8,'one to eight original case IDs in independent intent')
  roles=set()
  for cid,c in x.items():
   identity(cid);exact(c,('counts','relations'));ct=c['counts'];rr=c['relations']
   need(type(ct)is dict and 1<=len(ct)<=32 and type(rr)is list and len(rr)<=32,'bounded independent occurrence/order goals')
   for k,v in ct.items():
    identity(k);need(type(v)is int and 0<=v<=1024,'explicit count 0..1024');roles.add(k)
   seen=set()
   for v in rr:
    need(type(v)is list and len(v)==2,'explicit ordered pair of roles');a,b=v
    need(type(a)is str and type(b)is str and a!=b and a in ct and b in ct and ct[a]==ct[b]==1 and (a,b)not in seen,'each ordered role requires independent single occurrence')
    seen.add((a,b))
  need(1<=len(roles)<=128,'bounded independent role inventory')
  ident=secrets.token_urlsafe(24);h=sha(text.encode());self.intent={'id':ident,'catalog_id':z['id'],'program':self.s.pin.copy(),'sha':h,'cases':x,'roles':sorted(roles)}
  return {'ok':True,'program':self.s.pin,'intent_token':ident,'intent_text_sha256':h,'cases':x,'roles':sorted(roles),'scope':'independent user-supplied intent only; no execution, no inferred target or approval'}
 def compare(self,b):
  exact(b,('catalog_token','intent_token','mapping','trace_limit','confirm_readonly_compare'))
  z=self.current(b['catalog_token']);d=self.intent
  need(d and d['id']==b['intent_token']and d['catalog_id']==z['id']and d['program']==self.s.pin,'stale independent intent; reload current catalog and intent')
  need(b['confirm_readonly_compare']is True,'explicit independent flow comparison permission required')
  limit=b['trace_limit'];need(type(limit)is int and 1<=limit<=16384,'explicit trace limit 1..16384')
  raw=b['mapping'];need(type(raw)is list and len(raw)==len(d['roles']),'each independent role requires one explicit anchor')
  rows={r['node_id']:r for r in z['catalog']['anchors']};selected={};used=set()
  for v in raw:
   exact(v,('role','node_id','node_sha256'));role=identity(v['role']);nid=identity(v['node_id'])
   need(role in d['roles']and role not in selected and nid not in used and nid in rows,'unique explicit current role and anchor required')
   r=rows[nid];need(v['node_sha256']==r['node_sha256'],'stale exact selected call anchor; re-read catalog')
   selected[role]=r;used.add(nid)
  need(set(selected)==set(d['roles']),'incomplete independent role mapping')
  cases=[]
  for cid,c in d['cases'].items():
   cases.append({'case_id':cid,'occurrences':[{'node_id':selected[k]['node_id'],'node_sha256':selected[k]['node_sha256'],'count':v}for k,v in c['counts'].items()],'relations':[{'from':selected[a]['node_id'],'to':selected[b]['node_id'],'kind':'same_direct_parent_return_before_activation'}for a,b in c['relations']]})
  req={'schema':'bind.standard-locked-call-flow-reference-v1','cases':cases}
  x,folder=self.run(req,limit)
  need(x['catalog']==z['catalog']and x['execution_performed']is True and x['independent_reference_authority']=='SEPARATE_EXPLICIT_NOT_APPROVED'and x['independent_reference_sha256']==sha(canonical(req)+b'\n'),'exact original reference execution identity differs')
  by={r['case_id']:r for r in x['actual_cases']};need(len(by)==len(x['actual_cases'])and set(by)==set(d['cases']),'original case inventory differs')
  actual=[]
  for cid,r in by.items():
   c={k:r[k]for k in ('case_id','status','actual_result_sha256','actual_source_ir_agreement','actual_steps','complete_validated_lifecycle','occurrence_reference','relation_reference','original_gate_case_result_verified','retained_events','total_events','reason')if k in r}
   h=r.get('hierarchy',[]);need(type(h)is list,'original hierarchy absent')
   c['hierarchy_complete_in_view']=len(h)<=128;c['hierarchy_total']=len(h)
   c['hierarchy']=[{**{k:v[k]for k in ('kind','context','parent_context','definition','module','activation_seq','return_seq')if k in v},**({'site':{k:v['site'][k]for k in ('node_id','callee','caller','boundary')}}if 'site'in v else{})}for v in h[:128]]
   actual.append(c)
  result={'ok':True,'program':self.s.pin,'status':x['status'],'intent_text_sha256':d['sha'],'request_sha256':x['independent_reference_sha256'],'mapping':{k:{'node_id':r['node_id'],'node_sha256':r['node_sha256'],'caller':r['caller'],'callee':r['callee'],'boundary':r['boundary']}for k,r in selected.items()},'expected_cases':d['cases'],'actual_cases':actual,'catalog_token':z['id'],'trace_limit':limit,'evidence_directory':folder,'database_write':False,'approval_granted':False,'scope':'original current exact finite occurrence/order reference; no all-input or repair claim'}
  need(len(canonical(result))<=512*1024,'bounded UI result; original full report preserved')
  return result
