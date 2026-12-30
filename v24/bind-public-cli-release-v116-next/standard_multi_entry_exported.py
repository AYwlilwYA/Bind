"""One canonical standard project, multiple explicitly reviewed executable roots.
Root selection only changes derived transport entry, never authoritative source.
Each entry has independent real compiler/IR evidence and original case receipts.
"""
from pathlib import Path
import copy,json,subprocess,tempfile
import standard_direct_large as base
from standard_pure_transport import PureEngine
from typed_bundle_profile import eligibility
from flat_profile import FlatProfile,canon,sha,need,Error,file_sha,pin,approval
PROFILE='standard-0.1-workbench-direct-multi-entry-exported'
import standard_multi_entry as legacy

def roots(s,policy):
    w,_,_=base.wire_from_direct(s)
    orig,defs=base.up.views(w)
    primary=w['entry']['package']+'@'+w['entry']['version']+'::'+w['entry']['def']
    r=sorted({c['entry']for c in policy.doc['cases']})
    need(2<=len(r)<=32 and primary in r,'E_POLICY','two to 32 explicit independently approved root entries including canonical primary')
    result={}
    pkgs={(p['id'],p['version']):p for p in w['packages']}
    for f in r:
        need(f in defs,'E_REFERENCE','approved root is not exact original DefID: '+f)
        o=orig[f]
        pkg,ver=f.split('::',1)[0].rsplit('@',1);name=f.split('::',1)[1];p=pkgs[pkg,ver]
        # Package exports define the externally visible qualified DefID; module
        # origin is checked separately, not inferred from the qualified text.
        owner=p if o['module'] is None else p['modules'][o['module']]
        own_defs=owner.get('defs',{})
        need(name in own_defs and name in p.get('exports',[]),'E_SCOPE','multi-entry only explicit original package export, exact actual module origin')
        def admitted(t):return base.cr.scalar(t) or isinstance(t,dict)and set(t)=={'kind','bits','signed'}and t['kind']=='int'and t['bits']==32 and type(t['signed'])is bool
        need(all(admitted(t)for t in defs[f]['params'].values())and admitted(defs[f]['returns']),'E_SCOPE','multi-entry explicitly supported scalar root only')
        result[f]={'package':pkg,'version':ver,'def':name}
    return w,primary,result

def transports(s,policy):
    w,primary,rr=roots(s,policy);ordinary=base.up.lower(w);eligibility(ordinary)
    common=sha({k:v for k,v in ordinary.items()if k!='entry'});out={}
    for f,coordinate in rr.items():
        b={**ordinary,'entry':coordinate};actual,_=eligibility(b)
        need(actual==f and sha({k:v for k,v in b.items()if k!='entry'})==common,'E_DIFF','only derived entry may vary')
        out[f]=b
    return w,primary,common,out

class Engine(legacy.Engine):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);p=Path(__file__).resolve();self.components['multi_entry_exported_project']=p;self.pins['multi_entry_exported_project']=file_sha(p);self.verify_pins()
    def prepare(self,s,rev):
        w,primary,common,tt=transports(s,self.policy);entries={}
        for f,b in tt.items():
            p=PureEngine.prepare(self,b,rev);tr=self.call(b,rev,'translate')
            need(sha(tr['ir'])==p['check']['checked_ir_sha256']==tr['checked_ir_sha256'],'E_PIN','exact per-entry independent IR')
            entries[f]={**p,'transport':b,'ir':tr['ir']}
        p=entries[primary];proj={**p['projection'],'source_sha256':sha(s),'compat_source_sha256':sha(w),'transport_source_sha256':sha(tt[primary]),'port_encoding':base.ENC,'entry_graph_sha256':common,'entry_receipt_sha256':sha({f:e['check']for f,e in entries.items()})}
        return {**p,'source_sha256':sha(s),'compat_source_sha256':sha(w),'transport_source_sha256':sha(tt[primary]),'projection':proj,'primary':primary,'entries':entries}
    def verify(self,s,p):
        w,primary,common,tt=transports(s,self.policy); self.verify_pins()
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
        return {'mode':'actual_direct_static_multi_entry_project_vm_ir','status':'tested','program_sha':sha(s),'spec_sha':self.policy.hash,'pins':self.pins,'checked':checks[primary]['checked'],'projection':p['projection'],'approval_impact':p['impact'],'cases':cases,'observed_guards':[],'not_all_inputs_proved':True,'transport_source_sha256':sha(tt[primary]),'compat_source_sha256':sha(w),'multi_entry':{'primary':primary,'entry_graph_sha256':common,'entries':checks}}
class Profile(base.DirectProfile):
    def __init__(self,policy,core=base.bn.CORE,core_sha=base.bn.CORE_SHA):self.policy=policy;self.engine=Engine(policy,core,core_sha)
    def initialize(self,s):
        g,r=super().initialize(s);return g,{**r,'editor_profile':PROFILE}
    def verify_snapshot(self,s):
        need(s['relation_report']['editor_profile']==PROFILE,'E_STORE','exact multi-entry project')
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
        need(req.get('op') in ('standard_replace_leaf_v1','standard_replace_node_v1','standard_port_display_rename_v1'),'E_EDIT','multi-entry first scope exact node replacement or display rename')
        b,p,r=super().plan(s,req);r.pop('preview_token');r['editor_profile']=PROFILE;r['entry_receipt_sha256']=p['projection']['entry_receipt_sha256'];r['preview_token']=sha(r);return b,p,r

query=legacy.query
