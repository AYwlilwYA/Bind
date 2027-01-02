"""Candidate explicit pair-provider authority using unchanged original Project/CAS.
Not a new public language standard or implicit grant. Actual original FlatPolicy
and direct PortID source formation, separate per-role bounded case bytes/digests.
"""
import copy,json,subprocess,tempfile,hashlib,sys
from pathlib import Path
from flat_profile import FlatPolicy,FlatEngine,FlatProfile,Error,need,sha,canon,file_sha,pin,at
import standard_pair_source as fs
import standard_locked_import as locks,library_lock
D=Path(__file__).resolve().parent.parent
PROFILE='standard-0.1-workbench-direct-file-pair-locked'
SCOPE='bind-standard-file-pair-scope-v1'
CORE_SHA='3613a6cd6b88ce791d1b04a6b6975bd069ddc428feba208f9e73e70abedb8de9'
LIMIT=65536
def h(b):return hashlib.sha256(b).hexdigest()
def exact(x,keys):need(type(x)is dict and set(x)==set(keys),'E_POLICY','exact pair scope fields')
def bytes_field(v):
 need(type(v)is str and len(v)<=LIMIT*2 and len(v)%2==0 and all(c in '0123456789abcdef'for c in v),'E_POLICY','bounded canonical lowercase hex input')
 return bytes.fromhex(v)
class Policy(FlatPolicy):
 def __init__(self,doc,expected_sha):
  need(sha(doc)==expected_sha,'E_POLICY','explicit host selected policy SHA required');d=copy.deepcopy(doc);ex=d.pop('execution',None);super().__init__(d,sha(d))
  exact(ex,('schema','grant','effect_ceiling','cases'));need(ex['schema']==SCOPE and ex['grant']=='stdlib-pair-stream' and ex['effect_ceiling']==64 and d['ordinary_rule_pins'] is None,'E_POLICY','exact pair file scope only')
  need(type(ex['cases'])is dict and set(ex['cases'])=={c['id']for c in d['cases']},'E_POLICY','each case has exact two approved endpoint identities')
  for c in d['cases']:
   row=ex['cases'][c['id']];exact(row,('first_hex','second_hex','first_sha256','second_sha256','output_hex','budget'))
   need(h(bytes_field(row['first_hex']))==row['first_sha256'] and h(bytes_field(row['second_hex']))==row['second_sha256'],'E_POLICY','per-role input digest differs')
   if row['output_hex'] is not None:bytes_field(row['output_hex'])
   need(type(c['expected'])is dict and set(c['expected'])=={'case','value'}and c['expected']['case']in ('Ok','Error')and (row['output_hex'] is not None)==(c['expected']['case']=='Ok'),'E_POLICY','exact typed Error no publication / Ok expected output bytes')
   need(type(row['budget'])is int and 0<row['budget']<=50_000_000,'E_POLICY','bounded finite pair case budget')
  self.doc=copy.deepcopy(doc);self.hash=expected_sha;self.execution=copy.deepcopy(ex);self.verify()
 def verify(self):
  super().verify();need(self.execution==self.doc['execution'],'E_POLICY','pair scope changed')
def actual(cmd,ok=True):
 try:r=subprocess.run(list(map(str,cmd)),capture_output=True,timeout=180)
 except subprocess.TimeoutExpired as e:raise Error('E_TIMEOUT','actual pair case deadline')from e
 need(len(r.stdout)<=64*1024**2,'E_RESOURCE','bounded execution receipt');x=json.loads(r.stdout);need(type(x.get('ok'))is bool and (r.returncode==0)==x['ok'],'E_ENGINE','actual command status differs')
 if ok and not x['ok']:
  e=Error(x.get('code','E_ENGINE'),x.get('message',x.get('error','pair scope refused')));e.evidence=x;raise e
 return x
class Engine(FlatEngine):
 def __init__(self,policy,core,core_sha):
  need(core_sha==CORE_SHA,'E_ENGINE','exact new bounded pair implementation core');super().__init__(policy,core,core_sha)
  extra={'pair_project':Path(__file__),'pair_source':Path(fs.__file__),'direct_ports':Path(fs.direct.__file__),'node_allocator':Path(fs.bn.__file__),'semantic_nodes':Path(fs.bn.semantic_nodes.__code__.co_filename),'library_lock':Path(library_lock.__file__),'locked_import':Path(locks.__file__),'native_pair_kit_lock':D/'kit-lock.json','native_pair_compiler':D/'compile_pair.py','native_pair_emitter':D/'source/src/direct_host.py','native_pair_driver':D/'build/host_driver.o'}
  for n in ('vm','load_v5','emit_v5','stdlib_host'):extra['native_pair_'+n]=D/'build'/f'{n}.o'
  self.components.update(extra);self.pins.update({k:file_sha(v)for k,v in extra.items()});self.verify_pins()
 def lower(self,s):return fs.lower(s)
 def command(self,source,rev,command,*extras,ok=True):
  self.verify_pins()
  with tempfile.TemporaryDirectory(prefix='pair-source-')as td:
   p=Path(td)/'source.json';p.write_bytes(canon(source));x=actual([self.core,command,p,'--expect-source-sha',sha(source),'--revision',rev,*extras],ok)
  self.verify_pins();need(x.get('source_sha256')==sha(source)and x.get('revision')==rev,'E_PIN','actual pair source/revision differs');return x
 def prepare(self,s,rev):
  w=self.lower(s);root,orig=fs.origins(fs.wire_from_direct(s)[0]);ck=self.command(w,rev,'check');tr=self.command(w,rev,'translate');ir=tr['ir'];dig=sha(ir)
  need(ck['entry']==root and all(c['entry']==root for c in self.policy.doc['cases']),'E_POLICY','all cases selected exact root')
  need(ir['schema']==5 and dig==ck['checked_ir_sha256']==tr['checked_ir_sha256']and ck['resolved_graph_sha256']==tr['resolved_graph_sha256']and ck['independent_transport_verified']and tr['independent_transport_verified'],'E_PIN','exact independent pair transport')
  need(ir['constraints']==[]and ir['atomic_regions']==[]and set(x['id']for x in ir['imports'])==set(fs.KNOWN)=={f for f,o in orig.items()if o['section']=='imports'},'E_SCOPE','exact three pair/output imports')
  for im in ir['imports']:
   want=fs.KNOWN[im['id']];need({k:im[k]for k in ('abi','package','version','operation','returns')}=={k:want[k]for k in ('abi','package','version','operation','returns')}and {p['id']:p['type']for p in im['ports']}==want['params']and im['effect']=='external','E_PIN','actual pair ABI differs')
  need(ck['effect_mask']==64 and all(f['id']in orig and orig[f['id']]['section']=='defs'and f['effect_mask']in (0,64)and f['requires_atomic']is False and all(i['op']not in ('closure','invoke','spawn','emit','wait','join','atomic')for i in f['code'])for f in ir['functions']),'E_SCOPE','pair file effect ceiling')
  proj={'source_sha256':sha(s),'transport_source_sha256':sha(w),'engine_sha256':self.core_sha,'rows':{},'resolved_graph_sha256':ck['resolved_graph_sha256'],'checked_ir_sha256':dig,'actual_translate_receipt_sha256':sha(tr),'declared_definition_count':sum(o['section']=='defs'for o in orig.values()),'checked_function_count':len(ir['functions']),'file_execution_scope_sha256':sha(self.policy.execution)}
  return {'check':ck,'ir':ir,'projection':proj,'impact':self.policy.impact(proj),'revision':rev,'source_sha256':sha(s),'transport_source_sha256':sha(w)}
 def opts(self,row,paths,out,arg,rev):
  return ['--args-file',arg,'--budget',row['budget'],'--allow-host','stdlib-pair-stream','--revision',rev,'--stdlib-first',paths[0],'--stdlib-first-sha256',row['first_sha256'],'--stdlib-second',paths[1],'--stdlib-second-sha256',row['second_sha256'],'--stdlib-output',out]
 def verify(self,s,p,artifact=None):
  self.verify_pins();w=self.lower(s);need(p['source_sha256']==sha(s)and p['transport_source_sha256']==sha(w),'E_PIN','canonical/transport identity')
  from flat_profile import approval
  approval.require_approved(p['impact']);scope=self.policy.execution;dig=p['check']['checked_ir_sha256'];rev=p['revision'];cases=[]
  with tempfile.TemporaryDirectory(prefix='pair-file-gate-')as td:
   d=Path(td);source=d/'source.json';source.write_bytes(canon(w));wire=d/'checked.json';wire.write_bytes(canon(p['ir']));need(file_sha(wire)==dig,'E_PIN','exact checked wire')
   ck=actual([self.core,'check-ir',wire,'--expect-ir-sha',dig]);need(ck['independent_transport_verified'],'E_PIN','independent checked admission')
   exe=d/'app.elf';co=actual([sys.executable,'-I','-B',D/'compile_pair.py','--source',source,'--ir',wire,'--output',exe]);need(exe.read_bytes()[:4]==b'\x7fELF'and co['checked_ir_sha256']==dig and co['executable_sha256']==file_sha(exe)and co['runtime_abi']['interpreter_fallback'] is False and co['runtime_abi']['build_time_grants']==[],'E_ENGINE','actual exact native pair artifact')
   for c in self.policy.doc['cases']:
    row=scope['cases'][c['id']];inputs=[bytes_field(row['first_hex']),bytes_field(row['second_hex'])];out=None if row['output_hex']is None else bytes_field(row['output_hex']);q=d/f'case-{len(cases)}';q.mkdir();arg=q/'args.json';arg.write_bytes(canon(c['args']));rs=[]
    for i,cmd in enumerate(([self.core,'run',source,'--expect-source-sha',sha(w)],[self.core,'run-ir',wire,'--expect-ir-sha',dig],[exe])):
     paths=[q/f'in-{i}-{k}'for k in range(2)]
     for ip,b in zip(paths,inputs):ip.write_bytes(b)
     op=q/f'out-{i}';x=actual([*cmd,*self.opts(row,paths,op,arg,rev)])
     need(x['checked_ir_sha256']==dig and x['independent_transport_verified']and x['revision']==rev and canon(x['value'])==canon(c['expected']),'E_VALIDATOR','exact original independent pair case failed: '+c['id'])
     need(all(ip.read_bytes()==b for ip,b in zip(paths,inputs))and ((op.is_file()and op.read_bytes()==out)if out is not None else not op.exists()),'E_VALIDATOR','pair endpoint/atomic output proof differs')
     pr=x['pair_inputs'];need(pr['independent_cursors']==2 and pr['sealed_snapshots']is True and pr['graph_path']is False and [(r['slot'],r['sha256'],r['bytes'])for r in pr['endpoints']]==[(n,h(b),len(b))for n,b in zip(('first','second'),inputs)],'E_VALIDATOR','actual per-role capture receipt differs')
     rs.append(x)
    need(rs[2]['native_regions']>0 and all(x['steps']==rs[0]['steps']and x['atomic_output']==rs[0]['atomic_output']and x['pair_inputs']==rs[0]['pair_inputs']for x in rs),'E_VALIDATOR','pair source/IR/native actual semantics differ')
    cases.append({'id':c['id'],'entry':c['entry'],'args_sha256':sha(c['args']),'expected_sha256':sha(c['expected']),'actual_sha256':sha(rs[0]['value']),'input_sha256':{'first':h(inputs[0]),'second':h(inputs[1])},'output_sha256':None if out is None else h(out),'actual':rs[0],'independent_ir':rs[1],'native':rs[2]})
   evidence={'checked_ir':ck,'compile':co,'elf_sha256':file_sha(exe)}
   if artifact is not None:
    with Path(artifact).open('xb')as f:f.write(exe.read_bytes())
  self.verify_pins()
  return {'mode':'actual_direct_locked_pair_file_scope','status':'tested','program_sha':sha(s),'transport_source_sha256':sha(w),'spec_sha':self.policy.hash,'pins':self.pins,'checked':p['check'],'projection':p['projection'],'approval_impact':p['impact'],'cases':cases,'observed_guards':[],'not_all_inputs_proved':True,'file_execution_scope_sha256':sha(scope),'file_gate_evidence':evidence,'external_publication':'private synthetic fixtures only, no live grant derived'}
class Profile(FlatProfile):
 def __init__(self,policy,core,core_sha,proof=None):self.policy=policy;self.engine=Engine(policy,core,core_sha);self.initial_lock_provenance=proof
 def initialize(self,s):
  fs.validate(s,self.initial_lock_provenance,initial=True);g,rep=super().initialize(s);reg=fs.initial_nodes(s);return g,{**rep,'editor_profile':PROFILE,'identity_registry':reg,'library_lock_provenance':copy.deepcopy(self.initial_lock_provenance)}
 def verify_snapshot(self,s):
  need(set(s)=={'schema','store_id','revision','parent','status','source','approved_spec_sha','engine_pins','relation_report','gate'}and s['schema']=='bind-workspace-flat-revision-v1'and s['approved_spec_sha']==self.policy.hash and s['relation_report']['editor_profile']==PROFILE and s['status']=='unpublished_workspace'and s['engine_pins']==self.engine.pins,'E_STORE','exact pair authority')
  fs.validate(s['source'],s['relation_report']['library_lock_provenance'],initial=s['revision']==1);fs.verify_nodes(s['source'],s['relation_report']['identity_registry']);g=s['gate'];need(g['status']=='tested'and g['program_sha']==sha(s['source'])and g['transport_source_sha256']==sha(fs.lower(s['source']))==g['checked']['source_sha256']and g['checked']['revision']==s['revision']and g['spec_sha']==self.policy.hash and g['pins']==self.engine.pins and g['file_execution_scope_sha256']==sha(self.policy.execution),'E_PIN','pair authority/source scope identity')
  dig=g['checked']['checked_ir_sha256'];ev=g['file_gate_evidence'];pr=g['projection']
  need(pr['checked_ir_sha256']==dig and pr['source_sha256']==sha(s['source'])and pr['transport_source_sha256']==g['transport_source_sha256']and ev['checked_ir']['checked_ir_sha256']==dig and ev['checked_ir']['independent_transport_verified']and ev['compile']['checked_ir_sha256']==dig and ev['compile']['executable_sha256']==ev['elf_sha256']and len(g['cases'])==len(self.policy.doc['cases']),'E_PIN','stored actual checked/native pair proof')
  for c,z in zip(self.policy.doc['cases'],g['cases']):
   row=self.policy.execution['cases'][c['id']];need(z['id']==c['id']and z['entry']==c['entry']and z['args_sha256']==sha(c['args'])and z['expected_sha256']==z['actual_sha256']==sha(c['expected'])and z['input_sha256']=={'first':row['first_sha256'],'second':row['second_sha256']}and z['output_sha256']==(None if row['output_hex']is None else h(bytes_field(row['output_hex']))),'E_PIN','exact case role identities')
   rs=[z[k]for k in ('actual','independent_ir','native')];need(rs[2]['native_regions']>0 and all(x['checked_ir_sha256']==dig and x['revision']==s['revision']and x['value']==c['expected']and x['steps']==rs[0]['steps']and x['pair_inputs']==rs[0]['pair_inputs']and x['atomic_output']==rs[0]['atomic_output']and x['independent_transport_verified']for x in rs),'E_PIN','stored pair runtime evidence')
 def plan(self,s,req):raise Error('E_SCOPE','pair authority edit/migration not yet independently verified')
