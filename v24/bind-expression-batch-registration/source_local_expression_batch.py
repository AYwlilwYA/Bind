#!/usr/bin/env python3
"""Explicit local atomic expression planner on a newly engine-pinned source authority."""
import copy,hashlib,os
from collections import Counter
from pathlib import Path
import ordinary_graph_development as dev
from flat_profile import canon,sha,pin,need
D=dev.direct
OP='standard_replace_expressions_v1'
def prefix(a,b):return len(a)<=len(b)and tuple(a)==tuple(b[:len(a)])
def plan(profile,s,req):
    D.bn.exact(req,('op','program','edits'))
    need(req['op']==OP and req['program']==pin(s),'E_STALE','exact original accepted ProgramPin')
    edits=req['edits'];need(type(edits)is list and 2<=len(edits)<=8 and len(canon(req))<=65536,'E_BUDGET','bounded explicit 2..8 expression roots')
    profile.verify_snapshot(s);eng=profile.engine;eng.verify_pins()
    expected=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    need(eng.pins.get('local_expression_batch_editor')==expected and eng.pins.get('local_graph_development_editor')==hashlib.sha256(Path(dev.__file__).read_bytes()).hexdigest(),'E_PIN','atomic expression engine identity is not registered on this authority')
    need(type(eng)is dev.prior.graph.old.LocalEngine and s['engine_pins']==eng.pins,'E_ENGINE','same exact original attested source-local engine')
    owner,orig=dev.locked_scope(s);reg=s['relation_report']['identity_registry'];claims=[]
    def guard(v):
        a,o=dev.locked_scope(v);need(a==owner and canon(o)==canon(orig),'E_SCOPE','unchanged locked ownership and package lock')
    for q in edits:
        D.bn.exact(q,('op','node_id','old_node_sha','value'))
        need(q['op']==dev.OP,'E_EDIT','original standard expression request only')
        n=D.tn.resolve(reg,q['node_id']);f=n['definition_id'];p=tuple(n['path'])
        need(n['kind']=='expr'and dev.owned(owner,orig,f),'E_SCOPE','owned original expression only')
        old=D.canon_node(s,q['node_id']);need(sha(old)==q['old_node_sha'],'E_STALE','original expression fingerprint changed')
        need(all(c[1]!=f or not(prefix(c[2],p)or prefix(p,c[2]))for c in claims),'E_CONFLICT','duplicate/overlapping original root')
        claims.append((q,f,p,old))
    # All claims and root types are validated on the real original snapshot;
    # no independently generated token is used as an aggregate token.
    oldtr=eng.call(eng.lower(s['source']),s['revision'],'translate');oldir=oldtr['ir']
    need(oldtr['checked_ir_sha256']==sha(oldir)==s['gate']['checked']['checked_ir_sha256'],'E_PIN','exact original checked IR')
    admitted=[]
    for q,f,p,old in claims:
        b,prep,r=dev.LocalExpressionPlanner.plan(profile,s,q)
        need(r['program']==pin(s)and r['request']==q and r['status']=='checked_candidate_execution_pending'and r['preview_token']and r['candidate_source_sha256']==sha(b),'E_SCOPE','original expression candidate not ready')
        admitted.append(r['change'])
    # Only use the original pure transform with detached projections; these
    # internal views are never verified/opened as accepted ProgramPins.
    view=s;changes=[];allocated=set();retired=set()
    for (q,f,p,old),single in zip(claims,admitted):
        need(D.canon_node(view,q['node_id'])==old,'E_CONFLICT','prior expression changed another selected original root')
        b,r,c=dev.derive(view,q,guard=guard)
        need(c['old_node_sha']==single['old_node_sha']and c['new_node_sha']==single['new_node_sha']and c['retired_node_ids']==single['retired_node_ids']and len(c['allocated_node_ids'])==len(single['allocated_node_ids']),'E_DIFF','original actual transform differs')
        need(not(allocated&set(c['allocated_node_ids']))and not(retired&set(c['retired_node_ids'])),'E_DIFF','duplicate identity transition')
        allocated.update(c['allocated_node_ids']);retired.update(c['retired_node_ids']);changes.append(c)
        view={**s,'source':b,'relation_report':{**s['relation_report'],'identity_registry':r}}
    guard(view);candidate=view['source'];nr=view['relation_report']['identity_registry']
    need(set(nr['live'])==(set(reg['live'])-retired)|allocated and set(nr['retired'])==set(reg['retired'])|retired and not allocated&(set(reg['live'])|set(reg['retired'])),'E_DIFF','exact whole-batch identity partition')
    # Every unaffected definition/port and unselected stable node remains exact;
    # ancestor container fingerprints may change because their selected child did.
    olddefs=D.canonical_defs(s);newdefs=D.canonical_defs(view)
    need(set(olddefs)==set(newdefs) and all({k:v for k,v in f.items()if k!='body'}=={k:v for k,v in newdefs[n].items()if k!='body'}for n,f in olddefs.items()),'E_DIFF','original Def/Port interfaces retained')
    need(D.wire_from_direct(s['source'])[1:]==D.wire_from_direct(candidate)[1:],'E_DIFF','original stable ports/labels retained')
    for i,l in reg['live'].items():
        if i in retired:continue
        need(nr['live'][i]==l,'E_DIFF','unretired stable node identity/path changed')
        if not any(l['definition_id']==f and prefix(l['path'],p)for _,f,p,_ in claims):need(canon(D.canon_node(s,i))==canon(D.canon_node(view,i)),'E_DIFF','unselected stable node changed')
    # Reuse the same original pure transform in reverse to independently check
    # the whole canonical source. This does NOT revive retired NodeIDs.
    reverse=view
    for q,f,p,old in reversed(claims):
        back={**q,'old_node_sha':sha(q['value']),'value':old}
        b,r,_=dev.derive(reverse,back,guard=guard)
        reverse={**s,'source':b,'relation_report':{**s['relation_report'],'identity_registry':r}}
    need(canon(reverse['source'])==canon(s['source']),'E_DIFF','whole source inverse mismatch')
    rev=s['revision']+1;prepared=eng.prepare(candidate,rev);tr=eng.call(eng.lower(candidate),rev,'translate');ir=tr['ir']
    need(tr['checked_ir_sha256']==sha(ir)==prepared['check']['checked_ir_sha256'],'E_PIN','actual final whole-candidate checked IR')
    for (q,f,p,old),c in zip(claims,changes):
        need(dev.owned(owner,orig,f)and D.canon_node(view,q['node_id'])==q['value'],'E_DIFF','final selected owned source root differs')
        need(not(Counter(dev.foreign_calls(view,f,p,owner,orig,candidate=True))-Counter(dev.foreign_calls(s,f,p,owner,orig))),'E_SCOPE','new direct cross-package call')
        v0,w0=dev.checked_type(s,oldir,f,p,old);v1,w1=dev.checked_type(view,ir,f,p,q['value'])
        need(v0==v1==dev.root_type(s,f,old)==dev.root_type(view,f,q['value']),'E_TYPE','exact original/final checked closed root type')
        c.update(original_type_witness=w0,final_type_witness=w1,checked_root_result_type=v0)
    report={'schema':'bind-flat-preview-v1','editor_profile':s['relation_report']['editor_profile'],'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(candidate),'candidate_revision':rev,'change':{'operation':'atomic_replace_explicit_expressions','selected_expressions':changes,'whole_source_inverse_exact':True,'all_inputs_proved':False},'approval_impact':prepared['impact'],'checked_receipt_sha256':sha(prepared['check']),'engine_pins':eng.pins,'approved_spec_sha256':profile.policy.hash,'status':'needs_reapproval'if prepared['impact']['pending_approval']else'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':nr,'library_lock_provenance':copy.deepcopy(s['relation_report']['library_lock_provenance']),'atomic_expression_editor_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    report['preview_token']=None if prepared['impact']['pending_approval']else sha(report)
    return candidate,prepared,report
class Profile(dev.LocalExpressionPlanner):
    def plan(self,s,req):
        return plan(self,s,req) if req.get('op')==OP else super().plan(s,req)

def capabilities(s,out,budget):
    need(s['engine_pins'].get('local_expression_batch_editor')==hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'E_PIN','exact registered atomic expression editor identity')
    out['operations'].append({'task':'replace two to eight distinct owned expressions atomically','operation':OP,'query':'standard-development-options','scope':'same current ProgramPin and nonoverlapping stable root fingerprints; exact typed original/final candidates; original independent Gate and explicit token/CAS; use independent flow observation separately'})
    out['request_fields_besides_op'][OP]='program edits'
    out['limitations']+='; atomic expression batch does not prove all business rules or independent flow expectations; external flow review is separate'
    need(len(canon(out))+1<=budget,'E_BUDGET','bounded local atomic expression capabilities')
    return out
