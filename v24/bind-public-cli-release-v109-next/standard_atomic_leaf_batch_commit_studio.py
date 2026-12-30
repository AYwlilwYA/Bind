"""Explicit V130 original batch draft review, one original Gate/CAS, receipt-only save."""
import copy,secrets
from standard_closed_scalar_commit_studio import CommitFlow as ReceiptFlow
from standard_atomic_leaf_batch_studio import CORE,EDITOR,PROFILE,PLANNER
ACTIONS=('batch-leaf-review-commit','batch-leaf-confirm-commit','batch-leaf-save-receipt')
class CommitFlow(ReceiptFlow):
    def __init__(self,w):
        self.w=w;self.parent=w.parent;self.s=w.s;self.u=w.u
        self.enabled=bool(getattr(self.s.args,'allow_atomic_leaf_batch_commit',False));self.pending=None;self.receipt=None;self.finished=False;self.uncertain=False;self.terminal_status=None;self.saved=False;self.output=None;self.output_parent=None;self.parent_identity=None
        if self.enabled:
            self.u.need(w.allowed and self.parent.batch_editor,'仅另行明确授权原V130批量预览的本机可写工程','E_SCOPE');self.config(self.parent.pin)
            self.output_parent=self.parent.path.parent;self.parent_identity=self.identity(self.output_parent)
            self.u.need(self.parent_identity is not None,'原Pin目录非本机普通目录','E_SCOPE')
    def config(self,p):
        self.parent.fixed(p);c=self.u.read_json(self.s.args.workspace,16384)
        self.u.need(self.enabled and self.w.allowed and self.parent.batch_editor and c.get('kind')=='flat' and c.get('core_sha256')==CORE and c.get('edit_profile')==PROFILE and c.get('atomic_leaf_batch_sha256')==EDITOR and c.get('writable')is True and not c.get('frozen_head_sha256'),'本机没有明确开放原精确可写批量小提交','E_READONLY')
        if self.output_parent is not None:self.u.need(self.identity(self.output_parent)==self.parent_identity,'原Pin目录改变，停止原会话','E_STALE')
        return c
    def offer(self,p,edits,d,lock,count,result):
        if not self.enabled:return result
        self.config(p);self.u.need(not self.finished and type(count)is int and 1<=count<=4096 and 2<=len(edits)<=8,'仅明确原有限Gate及2至8点同一批量修改','E_SCOPE');self.clear();t=secrets.token_hex(32)
        self.pending={'ticket':t,'review':None,'program':copy.deepcopy(p),'edits':copy.deepcopy(edits),'draft':copy.deepcopy(d),'request_sha256':self.w.hash(d['request']),'lock':copy.deepcopy(lock),'case_count':count,'selected_leaves':copy.deepcopy(result['selected_leaves'])}
        return {**result,'commit_available':True,'commit_ticket':t,'commit_request_sha256':self.pending['request_sha256']}
    def recheck(self,p,x):
        self.config(p);d=self.w.draft(p,x['edits']);a=d['authority']
        self.u.need(a['library_lock_provenance']==x['lock'] and a['finite_case_count']==x['case_count'],'原固定库锁或原独立案例变化','E_STALE')
        self.u.need(d==x['draft'] and self.w.hash(d['request'])==x['request_sha256'],'原批量草案、所选节点、原候选指纹或令牌变化','E_STALE');return d
    def review(self,p,q):
        self.w.exact(q,('ticket',));x=self.current(p,q['ticket'],'ticket');x['review']=None
        try:d=self.recheck(p,x)
        except Exception:self.clear();raise
        x['review']=secrets.token_hex(32);v=d['preview']
        return {'ok':True,'program':p,'status':'exact_preview_reviewed_not_committed','review_ticket':x['review'],'request_sha256':x['request_sha256'],'candidate_revision':v['candidate_revision'],'candidate_source_sha256':v['candidate_source_sha256'],'selected_leaves':x['selected_leaves'],'original_gate_pending':True,'original_gate_case_count':x['case_count'],'authorization_granted':False,'publication':'none'}
    def commit(self,p,q):
        self.w.exact(q,('review_ticket','confirmed'));self.u.need(q['confirmed']is True,'明确确认同一已审阅批量候选并执行一次原独立门禁','E_APPROVAL');x=self.current(p,q['review_ticket'],'review');self.clear()
        # A fresh original review already retained the exact server-only
        # request/capsule/token. The original commit freshly revalidates the
        # complete accepted authority and recomputes the entire candidate
        # plan/token before any independent Gate or CAS. Do not send a new
        # browser proof or treat this ticket as authority.
        d=x['draft'];v=d['preview'];self.config(p)
        self.u.need(d['program']==p and self.w.hash(d['request'])==x['request_sha256'] and d['authority']['library_lock_provenance']==x['lock'] and d['authority']['finite_case_count']==x['case_count'],'原已审阅服务端请求及证明不同','E_STALE')
        envelope={'schema':'bind-atomic-leaf-reviewed-commit-v1','request':d['request'],'authority':d['authority']}
        self.finished=True;self.uncertain=True;self.terminal_status=None
        try:out=self.s.cli('commit',p,envelope,extra=['--standard','bind-0.1','--reviewed-atomic-commit','--preview-token',v['preview_token']])
        except Exception as e:
            if getattr(e,'code',None)=='E_VALIDATOR':
                self.finished=False;self.uncertain=False
                raise self.u.error('E_VALIDATOR','原独立业务门禁拒绝，整批候选未接受；所有原节点和版本记录不更新。'+str(e))from e
            if getattr(e,'code',None)=='E_STALE':
                self.uncertain=False;self.terminal_status='original_stale_refused_reopen_required'
                raise self.u.error('E_STALE','原精确版本过期，整批候选未接受；不开自动合并，请明确重开。')from e
            raise self.u.error(getattr(e,'code','E_GATE'),'原批量提交结果未确认，停止会话并核查原权威，不要重复提交。')from e
        n=out['program'];self.u.pin_exact(n);g=out['gate'];cases=g['cases'];u=self.u;ck=g['checked']
        # Existing ordinary Gate verifies actual source runtime against separately
        # approved expected values. Do not invent a second independent IR run.
        u.need(out['ok']is True and out.get('status')=='committed'and out['previous_program']==p and n['store_id']==p['store_id']and n['revision']==p['revision']+1 and n['source_schema']==p['source_schema']and n['source_sha256']==v['candidate_source_sha256'] and g['status']=='tested'and g['spec_sha']==v['approved_spec_sha256']and g['program_sha']==n['source_sha256']and self.w.hash(g['pins'])==v['engine_pins_sha256'] and g['pins'].get('atomic_leaf_batch_editor')==EDITOR and g['pins'].get('atomic_leaf_batch_planner')==PLANNER and self.w.hash(g['approval_impact'])==v['approval_impact_sha256'] and self.w.hash(ck)==v['checked_receipt_sha256']and ck['independent_transport_verified']is True and ck['effect_mask']==0 and len(cases)==x['case_count'] and len({c['id']for c in cases})==len(cases)and all(c['actual_sha256']==c['expected_sha256']==self.w.hash(c['actual']['value'])and c['actual']['independent_transport_verified']is True for c in cases),'原批量小提交回执或独立Gate未核实；停止会话核查原权威，不要重复提交','E_GATE')
        self.receipt={'ok':True,'program':copy.deepcopy(n),'previous_program':copy.deepcopy(p),'status':'original_gate_tested_and_committed','gate_case_count':len(cases),'request_sha256':x['request_sha256'],'approved_spec_sha256':g['spec_sha'],'publication':'ACCEPTED_LOCAL_WORKSPACE_ONLY','authorization_granted':False,'accepted_selected_leaf_count':len(x['edits'])}
        self.uncertain=False;self.output=self.output_parent/('pin-batch-r'+str(n['revision'])+'-'+secrets.token_hex(12)+'.json');self.save();return self.result()
    def invoke(self,p,action,q):
        with self.w.lock:
            self.config(p)
            if action==ACTIONS[2]:
                self.w.exact(q,('confirmed',));self.u.need(q['confirmed']is True and self.finished and self.receipt is not None,'仅另存同一真实已接受回执，不重复提交','E_APPROVAL');self.save();return self.result()
            self.u.need(not self.finished,'原批量会话已停止，请明确重开原真实Pin','E_STALE')
            if action==ACTIONS[0]:return self.review(p,q)
            self.u.need(action==ACTIONS[1],'仅原2至8点批量小提交','E_READONLY');return self.commit(p,q)
