"""Multiple explicitly approved roots with existing stable graph editing.
One canonical source, original per-root independent Gate, no root migration.
"""
from pathlib import Path
import copy
from flat_profile import need,pin,sha,canon,file_sha,Error
import standard_multi_entry_exported as previous
import standard_signature_lifecycle as sig
import standard_graph_move as graph
import standard_control_clipboard_project as clip
import standard_existing_definition_project as defs
import standard_definition_project as life
import standard_statement_project as st
base=previous.base
PROFILE='standard-0.1-workbench-direct-multi-entry-edit'
EXACT=base.bn.exact
ADD='standard_signature_add_v1';DELETE=sig.OP;ORDER=graph.ORDER;MOVE=graph.MOVE

def root_contract(s,policy):
    _,primary,roots=previous.roots(s,policy);ds=base.defs_raw(s)
    return {'primary':primary,'roots':roots,'signatures':{f:{'ports':{i:{'abi_name':z['abi_name'],'type':z['type']}for i,z in ds[f]['ports'].items()},**{k:ds[f][k]for k in ('returns','exits','type_params')if k in ds[f]}}for f in roots}}
def private(s,f):
    # Existing ordinary signature algorithm does not implement role/generic
    # lowering across nominal definitions. Preserve exact role-heavy source for
    # display/ordinary base edits only; never reinterpret role scope.
    life.allowed(s);v,_=base.compat(s);_,orig,fd,_,_=base.up.state(v)
    need(f in fd,'E_REFERENCE','exact definition');defs.private(s,f,orig[f])

def query(s,req):
    rel=req.get('relation')
    if rel=='standard-signature-delete-draft':
        f=req.get('design',{}).get('definition_id');private(s,f)
        return sig.query(s,req)
    if rel=='standard-signature-draft':
        f=req.get('design',{}).get('definition_id');private(s,f)
        return base.query(s,req)
    if rel=='standard-signature-retirement-history':return sig.query(s,req)
    if rel in ('standard-statement-move-draft','standard-graph-edit-history'):return graph.query(s,req)
    if rel=='standard-block':return st.query(s,req)
    return previous.query(s,req)

class Engine(previous.Engine):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        extra={'multi_entry_graph_editor':Path(__file__).resolve(),'static_signature_lifecycle':Path(sig.__file__).resolve(),'graph_relocation_editor':Path(graph.__file__).resolve(),'graph_control_clipboard_editor':Path(clip.__file__).resolve(),'original_definition_retirement_editor':Path(defs.__file__).resolve(),'definition_lifecycle_editor':Path(life.__file__).resolve(),'stable_statement_editor':Path(st.__file__).resolve()}
        self.components.update(extra);self.pins.update({k:file_sha(p)for k,p in extra.items()});self.verify_pins()
class Profile(previous.Profile):
    def __init__(self,policy,core=base.bn.CORE,core_sha=base.bn.CORE_SHA):
        self.policy=policy;self.engine=Engine(policy,core,core_sha)
    def initialize(self,s):
        g,r=super().initialize(s);return g,{**r,'editor_profile':PROFILE,'static_port_retirements':{'schema':sig.AUDIT,'items':{}},'graph_edits':{'schema':graph.HISTORY,'items':[]}}
    def verify_snapshot(self,s):
        need(s['relation_report']['editor_profile']==PROFILE,'E_STORE','exact multi-entry graph edit authority')
        sig.history(s);graph.history(s)
        return super().verify_snapshot({**s,'relation_report':{**s['relation_report'],'editor_profile':previous.PROFILE}})
    def plan(self,s,req):
        op=req.get('op');old=root_contract(s['source'],self.policy);sh=copy.deepcopy(sig.history(s));gh=copy.deepcopy(graph.history(s));owners=set()
        if op not in (ADD,DELETE,ORDER,MOVE):
            b,p,r=super().plan(s,req);need(canon(root_contract(b,self.policy))==canon(old),'E_SCOPE','approved public root ABI/identity changed')
            r={**r,'editor_profile':PROFILE,'static_port_retirements':sh,'graph_edits':gh};r.pop('preview_token');r['preview_token']=sha(r);return b,p,r
        if op==ADD:
            EXACT(req,('op','design','draft_sha256','bindings'));f=req['design']['definition_id'];private(s,f)
            d,_=base.signature_design(s,req['design']);need(sha(d)==req['draft_sha256'],'E_STALE','exact private static signature draft')
            b,r,a=base.direct_signature(s,req['design'],req);owners={f}|{z['owner']for z in d['sites']}
        elif op==DELETE:
            private(s,req['design']['definition_id']);b,r,z=sig.edit(s,req);a={'operation':'retire_static_port','audit':z};sh['items'][z['port_id']]=z;owners={z['definition_id']}|{v['owner']for v in z['sites']}
        elif op==ORDER:
            b,r,a=graph.order_edit(s,req)
        else:
            b,r,a=graph.move(s,req);owners={a['definition_id']}
        need(canon(root_contract(b,self.policy))==canon(old),'E_SCOPE','approved public root ABI/identity changed')
        p=self.engine.prepare(b,s['revision']+1);entries=p['entries'];prior=s['gate']['multi_entry']['entries'];need(set(entries)==set(prior),'E_PIN','all original independently approved roots retained')
        # Actual per-root independent IR, union of known linked definitions
        # may cover caller owners reached only from a different approved root.
        live=set()
        for f,e in entries.items():
            need(sha(e['ir'])==e['check']['checked_ir_sha256'],'E_PIN','actual independent root checked IR differs');live|={x['id']for x in e['ir']['functions']}
        need(owners<=live,'E_PENDING','all edited owner/call sites must actually link/check in approved root union')
        if op==ORDER:
            need(all(entries[f]['check']['checked_ir_sha256']==prior[f]['checked_ir_sha256']and sha(entries[f]['transport'])==prior[f]['transport_source_sha256']for f in entries)and p['projection']['entry_graph_sha256']==s['gate']['multi_entry']['entry_graph_sha256'],'E_DIFF','display permutation altered an actual per-root transport/IR')
            a['checked_ir_unchanged']=True;a['all_original_entry_ir_unchanged']=True
        if op in (ORDER,MOVE):
            need(len(gh['items'])<graph.MAX_HISTORY,'E_RESOURCE','bounded graph history')
            gh['items'].append({'revision':s['revision']+1,'predecessor':pin(s),'action':a})
        report={'schema':'bind-flat-preview-v1','editor_profile':PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':a,'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'entry_receipt_sha256':p['projection']['entry_receipt_sha256'],'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r,'static_port_retirements':sh,'graph_edits':gh}
        report['preview_token']=sha(report);return b,p,report
