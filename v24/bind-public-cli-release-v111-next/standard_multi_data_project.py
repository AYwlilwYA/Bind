"""Existing multi-exported Bind 0.1: exact concrete data root admission only."""
from pathlib import Path
import copy
import standard_multi_entry_exported as previous
from flat_profile import canon,sha,need,Error,file_sha,pin,approval
from standard_pure_transport import PureEngine
from typed_bundle_profile import eligibility
base=previous.base
PROFILE=previous.PROFILE
BASE_SHA='bf0034a08b561b0d14522809fc9302a9d9f13f9f9967081a6bf3ce74428f302e'

def scalar(t):
    return base.cr.scalar(t) or isinstance(t,dict)and set(t)=={'kind','bits','signed'}and t['kind']=='int'and t['bits']==32 and type(t['signed'])is bool

def concrete(t,depth=0,budget=None):
    if budget is None:budget=[4096]
    budget[0]-=1
    need(depth<=32 and budget[0]>=0,'E_RESOURCE','bounded concrete root type')
    if scalar(t):return
    if isinstance(t,dict)and len(t)==1:
        kind,v=next(iter(t.items()))
        if kind in ('list','map'):
            concrete(v,depth+1,budget);return
        if kind in ('record','sum'):
            need(isinstance(v,dict)and 0<len(v)<=128 and all(isinstance(k,str)and 0<len(k.encode('utf-8'))<=256 and '\0'not in k for k in v),'E_SCOPE','bounded explicit concrete fields or variants')
            for x in v.values():concrete(x,depth+1,budget)
            return
    raise Error('E_SCOPE','concrete ordinary data root only; Any, role, generic, callable, resource or unknown boundary not admitted')

def roots(s,policy):
    w,_,_=base.wire_from_direct(s);orig,defs=base.up.views(w);primary=w['entry']['package']+'@'+w['entry']['version']+'::'+w['entry']['def']
    rr=sorted({c['entry']for c in policy.doc['cases']});need(2<=len(rr)<=32 and primary in rr,'E_POLICY','two to 32 explicit independently approved root entries including canonical primary')
    pkgs={(p['id'],p['version']):p for p in w['packages']};result={};data=False
    for f in rr:
        need(f in defs,'E_REFERENCE','approved root is not exact original DefID')
        o=orig[f];pkg,ver=f.split('::',1)[0].rsplit('@',1);name=f.split('::',1)[1];p=pkgs[pkg,ver];owner=p if o['module']is None else p['modules'][o['module']]
        need(name in owner.get('defs',{})and name in p.get('exports',[]),'E_SCOPE','multi-entry only explicit original package export and exact module origin')
        fn=defs[f];need(not fn.get('type_params')and 'exits'not in fn,'E_SCOPE','closed single-return concrete root interface')
        ts=[*fn['params'].values(),fn['returns']];budget=[4096]
        for t in ts:concrete(t,budget=budget);data=data or not scalar(t)
        result[f]={'package':pkg,'version':ver,'def':name}
    need(data,'E_SCOPE','historical scalar-only multi-exported implementation remains exact')
    return w,primary,result

def selectable(source,policy):
    # Select only successfully checked concrete non-scalar interfaces. Existing
    # scalar (or unsupported dynamic) input keeps its original public route.
    try:roots(source,policy)
    except Error as e:
        if e.code in ('E_SCOPE','E_POLICY','E_REFERENCE','E_RESOURCE'):return False
        raise
    return True

def root_contract(s,policy):
    _,primary,rr=roots(s,policy);ds=base.defs_raw(s)
    return {'primary':primary,'roots':rr,'signatures':{f:{'ports':{i:{'abi_name':q['abi_name'],'type':q['type']}for i,q in ds[f]['ports'].items()},'returns':ds[f]['returns']}for f in rr}}

def transports(s,policy):
    w,primary,rr=roots(s,policy);ordinary=base.up.lower(w);eligibility(ordinary)
    common=sha({k:v for k,v in ordinary.items()if k!='entry'});out={}
    for f,coordinate in rr.items():
        b={**ordinary,'entry':coordinate};actual,_=eligibility(b)
        need(actual==f and sha({k:v for k,v in b.items()if k!='entry'})==common,'E_DIFF','only derived entry may vary')
        out[f]=b
    return w,primary,common,out

class Engine(previous.Engine):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);p=Path(__file__).resolve();need(file_sha(Path(previous.__file__).resolve())==BASE_SHA,'E_ENGINE','exact old multi-exported component')
        self.components['multi_data_root_editor']=p;self.pins['multi_data_root_editor']=file_sha(p);self.verify_pins()
    def prepare(self,s,rev):
        w,primary,common,tt=transports(s,self.policy);entries={}
        for f,b in tt.items():
            p=PureEngine.prepare(self,b,rev);tr=self.call(b,rev,'translate')
            need(sha(tr['ir'])==p['check']['checked_ir_sha256']==tr['checked_ir_sha256'],'E_PIN','exact per-entry independent IR')
            entries[f]={**p,'transport':b,'ir':tr['ir']}
        p=entries[primary];proj={**p['projection'],'source_sha256':sha(s),'compat_source_sha256':sha(w),'transport_source_sha256':sha(tt[primary]),'port_encoding':base.ENC,'entry_graph_sha256':common,'entry_receipt_sha256':sha({f:e['check']for f,e in entries.items()})}
        return {**p,'source_sha256':sha(s),'compat_source_sha256':sha(w),'transport_source_sha256':sha(tt[primary]),'projection':proj,'primary':primary,'entries':entries}
    def verify(self,s,p):
        w,primary,common,tt=transports(s,self.policy);self.verify_pins()
        need(p['source_sha256']==sha(s) and p['compat_source_sha256']==sha(w)and p['primary']==primary and set(p['entries'])==set(tt),'E_PIN','exact prepared multi-entry source')
        approval.require_approved(p['impact']);cases=[];checks={}
        for f,b in tt.items():
            e=p['entries'][f];ck=e['check'];need(e['source_sha256']==sha(b)==ck['source_sha256'] and e['transport']==b and sha(e['ir'])==ck['checked_ir_sha256'],'E_PIN','exact derived root transport/IR')
            checks[f]={'transport_source_sha256':sha(b),'checked':ck,'checked_ir_sha256':ck['checked_ir_sha256']}
        for c in self.policy.doc['cases']:
            f=c['entry'];e=p['entries'][f];x=self.call(tt[f],p['revision'],'run',args=c['args']);ck=e['check']
            need(x['checked_ir_sha256']==ck['checked_ir_sha256'] and x['resolved_graph_sha256']==ck['resolved_graph_sha256'],'E_PIN','actual root run/check mismatch')
            y=self.independent(e,p['revision'],c['args'])
            need(canon(x['value'])==canon(y['value'])and x['steps']==y['steps'],'E_GATE','actual independent source/IR value or step mismatch')
            if canon(x['value'])!=canon(c['expected']):
                err=Error('E_VALIDATOR','independent case value differs: '+c['id']);err.evidence={'case':c['id'],'expected':c['expected'],'actual':x['value'],'candidate_source_sha256':sha(s),'actual_core':x};raise err
            cases.append({'id':c['id'],'entry':f,'args_sha256':sha(c['args']),'expected_sha256':sha(c['expected']),'actual_sha256':sha(x['value']),'actual':x,'independent_ir':y})
        self.verify_pins()
        return {'mode':'actual_direct_static_multi_entry_project_vm_ir','status':'tested','program_sha':sha(s),'spec_sha':self.policy.hash,'pins':self.pins,'checked':checks[primary]['checked'],'projection':p['projection'],'approval_impact':p['impact'],'cases':cases,'observed_guards':[],'not_all_inputs_proved':True,'transport_source_sha256':sha(tt[primary]),'compat_source_sha256':sha(w),'multi_entry':{'primary':primary,'entry_graph_sha256':common,'entries':checks}}

class Profile(base.DirectProfile):
    def __init__(self,policy,core=base.bn.CORE,core_sha=base.bn.CORE_SHA):self.policy=policy;self.engine=Engine(policy,core,core_sha)
    def initialize(self,s):
        g,r=super().initialize(s);return g,{**r,'editor_profile':PROFILE}
    def verify_snapshot(self,s):
        need(s['relation_report']['editor_profile']==PROFILE,'E_STORE','exact multi-entry data project')
        super().verify_snapshot({**s,'relation_report':{**s['relation_report'],'editor_profile':base.PROFILE}})
        w,primary,common,tt=transports(s['source'],self.policy);g=s['gate'];m=g['multi_entry']
        need(m['primary']==primary and m['entry_graph_sha256']==common and set(m['entries'])==set(tt),'E_PIN','exact stored per-entry root scope')
        for f,b in tt.items():
            e=m['entries'][f];c=e['checked'];need(e['transport_source_sha256']==sha(b)==c['source_sha256'] and e['checked_ir_sha256']==c['checked_ir_sha256'] and c['entry']==f and c['revision']==s['revision'],'E_PIN','stored per-entry receipt differs')
        need(g['projection']['entry_receipt_sha256']==sha({f:e['checked']for f,e in m['entries'].items()}) and g['checked']==m['entries'][primary]['checked'],'E_PIN','stored per-entry index digest differs')
        need(len(g['cases'])==len(self.policy.doc['cases']),'E_GATE','not all independent approved cases in receipt')
        for r,c in zip(g['cases'],self.policy.doc['cases']):
            e=m['entries'][c['entry']];need(r['id']==c['id'] and r['entry']==c['entry'] and r['args_sha256']==sha(c['args']) and r['expected_sha256']==r['actual_sha256']==sha(c['expected']) and sha(r['actual']['value'])==sha(r['independent_ir']['value'])==r['actual_sha256'] and r['actual']['checked_ir_sha256']==r['independent_ir']['checked_ir_sha256']==e['checked_ir_sha256'],'E_GATE','stored exact per-entry case differs')
    def plan(self,s,req):
        need(req.get('op') in ('standard_replace_leaf_v1','standard_replace_node_v1','standard_port_display_rename_v1'),'E_EDIT','existing exported multi-entry leaf/display operations only')
        b,p,r=super().plan(s,req);need(canon(root_contract(b,self.policy))==canon(root_contract(s['source'],self.policy)),'E_SCOPE','original independently approved root interfaces unchanged')
        r.pop('preview_token');r['editor_profile']=PROFILE;r['entry_receipt_sha256']=p['projection']['entry_receipt_sha256'];r['preview_token']=sha(r);return b,p,r

query=previous.query
