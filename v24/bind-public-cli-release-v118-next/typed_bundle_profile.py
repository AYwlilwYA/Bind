"""Opt-in ordinary pure typed bundle authority, original shared Project.
The full original bundle (module/DefID/exports/refs) is the only source.
No flattening, loader migration, declared constraints, host, dynamic state.
"""
from __future__ import annotations
import copy,json,subprocess,tempfile
from pathlib import Path
from flat_profile import FlatEngine,FlatProfile,pin,sha,canon,at,need,Error,file_sha
from experiments.object_view import locate
import experiments.object_view as locator
import query_object_view as semantic
PROFILE='typed-bundle-edit-v1'
CORE_SHA='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
ROOT=Path(__file__).resolve().parent.parent
CORE=ROOT/'bind-v37-flow-fix/bind-core-flow-fix'
MAX_SOURCE=8*1024*1024
MAX_IR=64*1024*1024

def eligibility(source):
    need(isinstance(source,dict)and set(source)=={'schema','entry','packages'}and source['schema']=='bind-bundle-v1'and isinstance(source['packages'],list)and bool(source['packages'])and len(canon(source))<=MAX_SOURCE,'E_SCOPE','exact bounded ordinary bundle source required')
    entry=source['entry'];need(isinstance(entry,dict)and set(entry)=={'package','version','def'}and all(isinstance(v,str)and v for v in entry.values()),'E_SCHEMA','exact bundle root coordinate')
    ids=set()
    for p in source['packages']:
        need(isinstance(p,dict)and set(p)<={'id','version','exports','defs','modules','imports'} and all(isinstance(p.get(k),str)and p[k]for k in ('id','version')) and not p.get('imports'),'E_SCOPE','ordinary package without host imports or declared guards required')
        k=(p['id'],p['version']);need(k not in ids,'E_SCHEMA','duplicate exact package coordinate');ids.add(k)
        ms=p.get('modules',{});need(isinstance(ms,dict),'E_SCHEMA','module map required')
        for m in ms.values():
            need(isinstance(m,dict)and set(m)<={'defs','imports','exports'}and not m.get('imports'),'E_SCOPE','ordinary modules without imports/guard authority required')
    origins=locate(source);root=entry['package']+'@'+entry['version']+'::'+entry['def'];need(root in origins and origins[root]['section']=='defs','E_REFERENCE','exact source entry missing')
    return root,origins

class BundleEngine(FlatEngine):
    def __init__(self,policy,core,core_sha):
        need(core_sha==CORE_SHA,'E_ENGINE','explicit exact V37 compatible typed core required')
        need(policy.doc['ordinary_rule_pins'] is None,'E_SCOPE','large pure typed bundle has no declared runtime guard admission; independent case policy only')
        super().__init__(policy,core,core_sha)
        extra={'typed_bundle_profile':Path(__file__).resolve(),'typed_bundle_locator':Path(locator.__file__).resolve(),'typed_bundle_semantic_view':Path(semantic.__file__).resolve()}
        self.components.update(extra);self.pins.update({k:file_sha(v)for k,v in extra.items()});self.verify_pins()
    def call(self,source,revision,command,*,entry=None,args=None,require_ok=True):
        self.verify_pins();root,origins=eligibility(source)
        need(command in ('check','translate','run'),'E_SCOPE','ordinary bundle actual check/translate/run only')
        if entry is not None:need(isinstance(entry,str)and entry in origins and origins[entry]['section']=='defs','E_REFERENCE','exact declared root DefID required')
        with tempfile.TemporaryDirectory(prefix='typed-bundle-check-')as td:
            p=Path(td)/'source.json';p.write_bytes(canon(source));cmd=[str(self.core),command,str(p),'--expect-source-sha',sha(source),'--revision',str(revision)]
            if entry is not None:cmd+=['--entry',entry]
            if command=='run':
                a=Path(td)/'args.json';a.write_bytes(canon(args));cmd+=['--args-file',str(a),'--mode','interpreted','--budget','15000000']
            try:z=subprocess.run(cmd,capture_output=True,timeout=120)
            except subprocess.TimeoutExpired as e:raise Error('E_TIMEOUT','actual typed bundle core deadline')from e
        self.verify_pins();need(len(z.stdout)<=MAX_IR,'E_RESOURCE','actual checked response exceeds bounded size')
        x=json.loads(z.stdout);need(isinstance(x,dict)and type(x.get('ok'))is bool and (z.returncode==0)==x['ok'],'E_ENGINE','actual typed bundle core status differs')
        need(x.get('source_sha256')==sha(source)and x.get('revision')==revision,'E_PIN','actual bundle check/run source or revision differs')
        if require_ok and not x['ok']:
            e=Error(x.get('code','E_ADMISSION'),x.get('message','actual bundle admission refused'));e.evidence=x;raise e
        if x['ok']:
            need(x.get('entry')==(entry or root) and x.get('source_kind')=='bundle_source'and x.get('source_schema')=='bind-bundle-v1'and x.get('checked_ir_serializable')is True and x.get('independent_transport_verified')is True,'E_PIN','actual bundle entry/source/independent IR differs')
            if command!='translate':need(x.get('effect_mask')==0 and x.get('requires_atomic')is False and x.get('may_pause')is False,'E_SCOPE','pure ordinary bundle root only')
        return x
    def prepare(self,source,revision):
        root,origins=eligibility(source);ck=self.call(source,revision,'check');tr=self.call(source,revision,'translate');ir=tr['ir'];ih=ck['checked_ir_sha256']
        need(sha(ir)==ih==tr['checked_ir_sha256'] and tr['resolved_graph_sha256']==ck['resolved_graph_sha256'] and isinstance(ir.get('functions'),list)and ir.get('imports')==[]and ir.get('constraints')==[]and ir.get('atomic_regions')==[],'E_PIN','actual independent pure checked IR transport differs')
        need(all(f['id']in origins and f['effect_mask']==0 and f['requires_atomic']is False and f['may_pause']is False for f in ir['functions']),'E_SCOPE','reachable checked functions must be pure ordinary bundle definitions')
        proj={'source_sha256':sha(source),'engine_sha256':self.core_sha,'rows':{},'resolved_graph_sha256':ck['resolved_graph_sha256'],'checked_ir_sha256':ih,'actual_translate_receipt_sha256':sha(tr),'declared_definition_count':sum(v['section']=='defs'for v in origins.values()),'checked_function_count':len(ir['functions'])}
        return {'check':ck,'projection':proj,'impact':self.policy.impact(proj),'revision':revision,'source_sha256':sha(source)}
    def verify(self,source,p):
        self.verify_pins();root,_=eligibility(source);need(p['source_sha256']==sha(source),'E_PIN','actual candidate preparation differs')
        from flat_profile import approval as appr
        appr.require_approved(p['impact']);ck=p['check'];rev=p['revision'];cases=[]
        need(root in {c['entry']for c in self.policy.doc['cases']},'E_POLICY','independent old policy must execute bundle root')
        for c in self.policy.doc['cases']:
            x=self.call(source,rev,'run',entry=c['entry'],args=c['args']);need(x['checked_ir_sha256']==ck['checked_ir_sha256'] and x['resolved_graph_sha256']==ck['resolved_graph_sha256'],'E_PIN','actual independent case resolved graph/IR differs')
            if canon(x['value'])!=canon(c['expected']):
                e=Error('E_VALIDATOR','independent case value differs: '+c['id']);e.evidence={'case':c['id'],'expected':c['expected'],'actual':x['value'],'candidate_source_sha256':sha(source),'actual_core':x};raise e
            cases.append({'id':c['id'],'entry':c['entry'],'args_sha256':sha(c['args']),'expected_sha256':sha(c['expected']),'actual_sha256':sha(x['value']),'actual':x})
        self.verify_pins()
        return {'mode':'actual_typed_bundle_source_vm','status':'tested','program_sha':sha(source),'spec_sha':self.policy.hash,'pins':self.pins,'checked':ck,'projection':p['projection'],'approval_impact':p['impact'],'cases':cases,'observed_guards':[],'not_all_inputs_proved':True}

class BundleProfile(FlatProfile):
    def __init__(self,policy,core=CORE,core_sha=CORE_SHA):
        self.policy=policy;self.engine=BundleEngine(policy,core,core_sha)
    def initialize(self,b):
        g,r=super().initialize(b);return g,{**r,'editor_profile':PROFILE}
    def verify_snapshot(self,s):
        need(set(s)=={'schema','store_id','revision','parent','status','source','approved_spec_sha','engine_pins','relation_report','gate'} and s['schema']=='bind-workspace-flat-revision-v1'and s['status']=='unpublished_workspace'and s['relation_report'].get('editor_profile')==PROFILE,'E_STORE','not explicit typed bundle workspace')
        root,_=eligibility(s['source']);g=s['gate'];x=g['checked']
        need(g['status']=='tested' and g['program_sha']==sha(s['source']) and g['spec_sha']==self.policy.hash and g['pins']==self.engine.pins and x['revision']==s['revision']and x['source_sha256']==sha(s['source'])and x['entry']==root and x['checked_ir_sha256']==g['projection']['checked_ir_sha256']and x['resolved_graph_sha256']==g['projection']['resolved_graph_sha256']and g['observed_guards']==[],'E_PIN','stored typed bundle checked/policy/revision evidence differs')
    def plan(self,old,req):
        need(isinstance(req,dict)and req.get('op')in ('replace_bundle_i64_const_v1','wrap_bundle_i64_const_add_zero_v1'),'E_EDIT','explicit literal edit or neutral add-zero wrap only')
        replace=req['op']=='replace_bundle_i64_const_v1';need(set(req)==({'op','definition_id','relative_path','old_node_sha','new_value'} if replace else {'op','definition_id','relative_path','old_node_sha'}),'E_EDIT','exact typed bundle edit request fields')
        source=old['source'];_,origins=eligibility(source);fid=req['definition_id'];need(isinstance(fid,str)and fid in origins and origins[fid]['section']=='defs','E_REFERENCE','exact source DefID required')
        path=req['relative_path'];need(isinstance(path,list)and 1<=len(path)<=192 and all(type(k)in(int,str)and(type(k)is str or k>=0)for k in path),'E_EDIT','exact semantic expression location requested')
        route=origins[fid]['path'];obj=at(source,route)
        matches=[n for p,k,n in semantic.semantic_nodes(obj)if k=='expr'and list(p)==path];need(len(matches)==1,'E_REFERENCE','actual semantic expression location missing')
        x=matches[0];need(x.get('op')=='const'and type(x.get('value'))is int and -(1<<63)<=x['value']<(1<<63)and sha(x)==req['old_node_sha'],'E_STALE','actual exact i64 literal differs')
        if replace:
            v=req['new_value'];need(type(v)is int and -(1<<63)<=v<(1<<63),'E_TYPE','explicit i64 replacement literal required');new={'op':'const','value':v}
        else:new={'op':'prim','name':'add','args':[copy.deepcopy(x),{'op':'const','value':0}]}
        b=copy.deepcopy(source);at(b,route+path[:-1])[path[-1]]=new
        prepared=self.engine.prepare(b,old['revision']+1)
        report={'schema':'bind-flat-preview-v1','editor_profile':PROFILE,'program':pin(old),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':old['revision']+1,'change':{'definition_id':fid,'origin':origins[fid],'relative_path':path,'old_node_sha':sha(x),'new_node_sha':sha(new),'operation':req['op']},'approval_impact':prepared['impact'],'checked_receipt_sha256':sha(prepared['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview'}
        report['preview_token']=sha(report);return b,prepared,report
