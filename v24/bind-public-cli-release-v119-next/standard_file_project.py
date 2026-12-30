"""Independent explicit finite file environment policy, same Project/CAS.
Cases run only approved bytes in private temporary files, not user endpoints.
Existing V44 core and native provider own runtime semantics and publication.
"""
import copy,json,subprocess,tempfile,hashlib
from pathlib import Path
from flat_profile import FlatPolicy,FlatEngine,FlatProfile,Error,need,sha,canon,file_sha,pin,at
import standard_file_source as fs
import standard_locked_import as locks,library_lock
PROFILE='standard-0.1-workbench-direct-file-locked'
SCOPE='bind-standard-file-io-scope-v1'
CORE_REL='bind-v44-atomic-output/bind-core-output';CORE_SHA='304d74ecca336586a07d9cdb972bcc51a7ce66afee69b04ccd3b3fff0ec01c66'
LIMIT=256*1024
def h(b):return hashlib.sha256(b).hexdigest()
def exact(x,keys):need(type(x)is dict and set(x)==set(keys),'E_POLICY','exact explicit file scope fields')
def bytes_field(v):
    if v is None:return None
    need(type(v)is str and len(v)<=LIMIT*2 and len(v)%2==0 and all(c in '0123456789abcdef'for c in v),'E_POLICY','bounded canonical lowercase hex file bytes')
    return bytes.fromhex(v)
class Policy(FlatPolicy):
    def __init__(self,doc,expected_sha):
        need(sha(doc)==expected_sha,'E_POLICY','explicit host selected policy SHA required');d=copy.deepcopy(doc);ex=d.pop('execution',None);super().__init__(d,sha(d))
        exact(ex,('schema','grant','effect_ceiling','cases'));need(ex['schema']==SCOPE and ex['grant']in fs.MODES and ex['effect_ceiling']==64 and d['ordinary_rule_pins'] is None,'E_POLICY','exact existing file-only effect scope')
        need(type(ex['cases'])is dict and set(ex['cases'])=={x['id']for x in d['cases']},'E_POLICY','every independent case requires complete file environment')
        for c in d['cases']:
            row=ex['cases'][c['id']];exact(row,('input_hex','output_hex','budget'))
            i,o=bytes_field(row['input_hex']),bytes_field(row['output_hex'])
            need((i is not None)==(fs.INPUT in fs.MODES[ex['grant']]),'E_POLICY','exact input fixture iff authorized profile reads')
            output=fs.OUTPUT in fs.MODES[ex['grant']]
            need(output or o is None,'E_POLICY','read-only scope cannot publish file')
            if output:
                need(type(c['expected'])is dict and set(c['expected'])=={'case','value'}and c['expected']['case']in ('Ok','Error')and (o is not None)==(c['expected']['case']=='Ok'),'E_POLICY','exact typed Error no publication / Ok expected output bytes')
            need(type(row['budget'])is int and 0<row['budget']<=50_000_000,'E_POLICY','bounded finite file case budget')
        self.doc=copy.deepcopy(doc);self.hash=expected_sha;self.execution=copy.deepcopy(ex);self.verify()
    def verify(self):
        super().verify();need(self.execution==self.doc['execution'],'E_POLICY','file scope changed')
def actual(cmd,ok=True):
    try:r=subprocess.run(list(map(str,cmd)),capture_output=True,timeout=180)
    except subprocess.TimeoutExpired as e:raise Error('E_TIMEOUT','actual file case deadline')from e
    need(len(r.stdout)<=64*1024**2,'E_RESOURCE','bounded execution receipt')
    x=json.loads(r.stdout);need(type(x.get('ok'))is bool and (r.returncode==0)==x['ok'],'E_ENGINE','actual file command status differs')
    if ok and not x['ok']:
        e=Error(x.get('code','E_ENGINE'),x.get('message',x.get('error','actual file command denied')));e.evidence=x;raise e
    return x
class Engine(FlatEngine):
    def __init__(self,policy,core,core_sha,cli):
        need(core_sha==CORE_SHA,'E_ENGINE','exact existing V44 core required');super().__init__(policy,core,core_sha);self.cli=Path(cli).resolve()
        extra={'standard_file_project':Path(__file__).resolve(),'standard_file_source':Path(fs.__file__).resolve(),'standard_direct_port':Path(fs.direct.__file__).resolve(),'standard_node_allocator':Path(fs.bn.__file__).resolve(),'standard_semantic_nodes':Path(fs.bn.semantic_nodes.__code__.co_filename).resolve(),'library_lock':Path(library_lock.__file__).resolve(),'standard_locked_import':Path(locks.__file__).resolve(),'native_file_compile_helper':self.cli.parent.parent/'bind-native-v44-atomic-output-next/shared_native_compile.py','native_file_kit_rebind':self.cli.parent.parent/'bind-native-v44-atomic-output-runtime-kit/rebind.json'}
        self.components.update(extra);self.pins.update({k:file_sha(v)for k,v in extra.items()});self.verify_pins()
    def lower(self,s):return fs.lower(s)
    def command(self,source,rev,command,*extras,ok=True):
        self.verify_pins()
        with tempfile.TemporaryDirectory(prefix='standard-file-source-')as td:
            p=Path(td)/'source.json';p.write_bytes(canon(source));x=actual([self.core,command,p,'--expect-source-sha',sha(source),'--revision',rev,*extras],ok)
        self.verify_pins();need(x.get('source_sha256')==sha(source)and x.get('revision')==rev,'E_PIN','actual source/revision receipt differs')
        return x
    def prepare(self,s,rev):
        w=self.lower(s);root,orig=fs.origins(fs.wire_from_direct(s)[0]);ck=self.command(w,rev,'check');tr=self.command(w,rev,'translate');ir=tr['ir'];dig=sha(ir)
        need(ck['entry']==root and all(c['entry']==root for c in self.policy.doc['cases']),'E_POLICY','all cases execute selected exact root')
        need(ir['schema']==5 and dig==ck['checked_ir_sha256']==tr['checked_ir_sha256'] and ck['resolved_graph_sha256']==tr['resolved_graph_sha256'] and ck['independent_transport_verified'] and tr['independent_transport_verified'],'E_PIN','exact checked schema5 transport')
        need(ir['constraints']==[]and ir['atomic_regions']==[] and set(x['id']for x in ir['imports'])==fs.MODES[self.policy.execution['grant']] and set(x['id']for x in ir['imports'])=={f for f,o in orig.items()if o['section']=='imports'},'E_SCOPE','exact actual imported file operations only')
        for im in ir['imports']:
            want=fs.KNOWN[im['id']];need({k:im[k]for k in ('abi','package','version','operation','returns')}=={k:want[k]for k in ('abi','package','version','operation','returns')} and {p['id']:p['type']for p in im['ports']}==want['params'] and im['effect']=='external','E_PIN','actual checked external signature differs')
        need(ck['effect_mask']==64 and all(f['id']in orig and orig[f['id']]['section']=='defs' and f['effect_mask']in (0,64)and f['requires_atomic']is False and all(i['op']not in ('closure','invoke','spawn','emit','wait','join','atomic')for i in f['code']) for f in ir['functions']),'E_SCOPE','file-only checked graph effect ceiling')
        # Existing native driver only accepts actual precise supported graph;
        # never substitute a native interpreter fallback.
        proj={'source_sha256':sha(s),'transport_source_sha256':sha(w),'engine_sha256':self.core_sha,'rows':{},'resolved_graph_sha256':ck['resolved_graph_sha256'],'checked_ir_sha256':dig,'actual_translate_receipt_sha256':sha(tr),'declared_definition_count':sum(o['section']=='defs'for o in orig.values()),'checked_function_count':len(ir['functions']),'file_execution_scope_sha256':sha(self.policy.execution)}
        return {'check':ck,'ir':ir,'projection':proj,'impact':self.policy.impact(proj),'revision':rev,'source_sha256':sha(s),'transport_source_sha256':sha(w)}
    def verify(self,s,p,artifact=None):
        self.verify_pins();w=self.lower(s);need(p['source_sha256']==sha(s)and p['transport_source_sha256']==sha(w),'E_PIN','canonical/derived checked source mismatch')
        from flat_profile import approval
        approval.require_approved(p['impact']);scope=self.policy.execution;dig=p['check']['checked_ir_sha256'];rev=p['revision'];cases=[]
        with tempfile.TemporaryDirectory(prefix='standard-file-gate-')as td:
            d=Path(td);source=d/'source.json';source.write_bytes(canon(w));wire=d/'checked.json';wire.write_bytes(canon(p['ir']));need(file_sha(wire)==dig,'E_PIN','actual portable wire')
            ck=actual([self.core,'check-ir',wire,'--expect-ir-sha',dig]);need(ck['independent_transport_verified'],'E_PIN','detached checked admission')
            exe=d/'app.elf';co=actual([self.cli,'compile','--source',source,'--core',self.core,'--core-sha256',self.core_sha,'--target','x86_64','--emit','shared-native-executable','--output',exe]);need(exe.read_bytes()[:4]==b'\x7fELF' and co['checked_ir_sha256']==dig and co['executable_sha256']==file_sha(exe) and co['runtime_abi']['interpreter_fallback'] is False and co['runtime_abi']['build_time_grants']==[],'E_ENGINE','actual exact native ELF no build-time grant required')
            for c in self.policy.doc['cases']:
                row=scope['cases'][c['id']];inp=bytes_field(row['input_hex']);out=bytes_field(row['output_hex']);q=d/('case-'+str(len(cases)));q.mkdir();arg=q/'args.json';arg.write_bytes(canon(c['args']));rs=[]
                for i,cmd in enumerate(([self.core,'run',source,'--expect-source-sha',sha(w)],[self.core,'run-ir',wire,'--expect-ir-sha',dig],[exe])):
                    opt=['--args-file',arg,'--budget',row['budget'],'--allow-host',scope['grant'],'--revision',rev]
                    if inp is not None:
                        ip=q/f'in-{i}';ip.write_bytes(inp);opt+=['--stdlib-input',ip]
                    op=q/f'out-{i}'
                    if fs.OUTPUT in fs.MODES[scope['grant']]:opt+=['--stdlib-output',op]
                    x=actual([*cmd,*opt]);need(x['checked_ir_sha256']==dig and x['independent_transport_verified']and x['revision']==rev,'E_PIN','exact source/IR/native revision evidence')
                    need(canon(x['value'])==canon(c['expected']),'E_VALIDATOR','independent case returned wrong value: '+c['id'])
                    if inp is not None:need(ip.read_bytes()==inp,'E_VALIDATOR','read-only case input changed')
                    need((op.is_file()and op.read_bytes()==out)if out is not None else not op.exists(),'E_VALIDATOR','independent case output bytes/publish mismatch: '+c['id'])
                    rs.append(x)
                need(rs[2]['native_regions']>0 and all(x['steps']==rs[0]['steps']for x in rs),'E_VALIDATOR','source/IR/direct native actual semantics differ')
                counter=rs[0].get('atomic_output',rs[0].get('readonly_input'))
                need(isinstance(counter,dict)and counter.get('graph_path')is False and all(x.get('atomic_output',x.get('readonly_input'))==counter for x in rs),'E_VALIDATOR','actual host receipts differ')
                cases.append({'id':c['id'],'entry':c['entry'],'args_sha256':sha(c['args']),'expected_sha256':sha(c['expected']),'actual_sha256':sha(rs[0]['value']),'input_sha256':None if inp is None else h(inp),'output_sha256':None if out is None else h(out),'actual':rs[0],'independent_ir':rs[1],'native':rs[2]})
            evidence={'checked_ir':ck,'compile':{k:v for k,v in co.items()if k not in ('executable','manifest','manifest_sha256')},'elf_sha256':file_sha(exe)}
            if artifact is not None:
                path=Path(artifact);need(not path.exists(),'E_OUTPUT','new private artifact staging required');path.write_bytes(exe.read_bytes())
        self.verify_pins()
        return {'mode':'actual_direct_locked_file_scope','status':'tested','program_sha':sha(s),'transport_source_sha256':sha(w),'spec_sha':self.policy.hash,'pins':self.pins,'checked':p['check'],'projection':p['projection'],'approval_impact':p['impact'],'cases':cases,'observed_guards':[],'not_all_inputs_proved':True,'file_execution_scope_sha256':sha(scope),'file_gate_evidence':evidence,'external_publication':'private synthetic case directories only; no live grant derived'}
class Profile(FlatProfile):
    def __init__(self,policy,core,core_sha,cli=None,proof=None):self.policy=policy;self.engine=Engine(policy,core,core_sha,cli or Path(__file__).resolve().parent/'bind');self.initial_lock_provenance=proof
    def initialize(self,s):
        fs.validate(s,self.initial_lock_provenance,initial=True);g,rep=super().initialize(s);reg=fs.initial_nodes(s);return g,{**rep,'editor_profile':PROFILE,'identity_registry':reg,'library_lock_provenance':copy.deepcopy(self.initial_lock_provenance)}
    def verify_snapshot(self,s):
        need(set(s)=={'schema','store_id','revision','parent','status','source','approved_spec_sha','engine_pins','relation_report','gate'}and s['schema']=='bind-workspace-flat-revision-v1'and s['approved_spec_sha']==self.policy.hash and s['relation_report']['editor_profile']==PROFILE and s['status']=='unpublished_workspace' and s['engine_pins']==self.engine.pins,'E_STORE','exact file standard authority')
        fs.validate(s['source'],s['relation_report']['library_lock_provenance'],initial=s['revision']==1);fs.verify_nodes(s['source'],s['relation_report']['identity_registry']);g=s['gate'];need(g['status']=='tested'and g['program_sha']==sha(s['source'])and g['transport_source_sha256']==sha(fs.lower(s['source']))==g['checked']['source_sha256']and g['checked']['revision']==s['revision']and g['spec_sha']==self.policy.hash and g['pins']==self.engine.pins and g['file_execution_scope_sha256']==sha(self.policy.execution),'E_PIN','exact authority/file scope/gate identity')
        dig=g['checked']['checked_ir_sha256'];projection=g['projection'];evidence=g['file_gate_evidence']
        need(projection['checked_ir_sha256']==dig and projection['source_sha256']==sha(s['source'])and projection['transport_source_sha256']==g['transport_source_sha256']and evidence['checked_ir']['checked_ir_sha256']==dig and evidence['checked_ir']['independent_transport_verified'] is True and evidence['compile']['checked_ir_sha256']==dig and evidence['compile']['executable_sha256']==evidence['elf_sha256'] and len(g['cases'])==len(self.policy.doc['cases']),'E_PIN','stored exact native/independent evidence')
        for c,z in zip(self.policy.doc['cases'],g['cases']):
            row=self.policy.execution['cases'][c['id']];inp=bytes_field(row['input_hex']);out=bytes_field(row['output_hex'])
            need(z['id']==c['id']and z['entry']==c['entry']and z['args_sha256']==sha(c['args'])and z['expected_sha256']==z['actual_sha256']==sha(c['expected'])and z['input_sha256']==(None if inp is None else h(inp))and z['output_sha256']==(None if out is None else h(out)),'E_PIN','stored independent file case identity')
            rows=[z[k]for k in ('actual','independent_ir','native')];need(rows[2]['native_regions']>0 and all(x['checked_ir_sha256']==dig and x['revision']==s['revision']and x['value']==c['expected'] and x['steps']==rows[0]['steps'] and x['independent_transport_verified'] for x in rows),'E_PIN','stored actual file case receipts differ')
    def plan(self,s,req):
        # Existing stable node identities; initially only exact scalar leaf
        # replacement in project-owned function, with unchanged import locks.
        need(set(req)=={'op','node_id','old_node_sha','value'}and req['op']=='standard_replace_leaf_v1','E_EDIT','initial explicit ordinary leaf edit only')
        proof=s['relation_report']['library_lock_provenance'];reg=s['relation_report']['identity_registry'];loc=fs.direct.tn.resolve(reg,req['node_id']);fid,path=fs.direct.tn.loc(loc)
        need(fid.split('::')[0]==proof['app']['id']+'@'+proof['app']['version'],'E_LIBRARY_LOCK','dependency is immutable')
        b=copy.deepcopy(s['source']);fn=fs.all_raw(b)[fid];old=at(fn,path);need(loc['kind']=='expr'and sha(old)==req['old_node_sha']and fs.direct.up.leaf(old)and fs.direct.up.leaf(req['value']),'E_STALE','exact scalar leaf identity')
        at(fn,path[:-1])[path[-1]]=copy.deepcopy(req['value']);fs.validate(b,proof);fs.verify_nodes(b,reg);p=self.engine.prepare(b,s['revision']+1)
        report={'schema':'bind-flat-preview-v1','program':pin(s),'editor_profile':PROFILE,'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':{'node_id':req['node_id'],'definition_id':fid,'preserved_node_identity':True},'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':copy.deepcopy(reg),'library_lock_provenance':copy.deepcopy(proof)}
        report['preview_token']=sha(report);return b,p,report
