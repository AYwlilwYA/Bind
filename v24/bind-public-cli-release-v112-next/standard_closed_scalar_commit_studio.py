"""One explicitly reviewed exact scalar proposal; original independent Gate/CAS only."""
import copy,os,secrets,stat
from pathlib import Path

ACTIONS=('closed-scalar-review-commit','closed-scalar-confirm-commit','closed-scalar-save-receipt')
class CommitFlow:
    def __init__(self,scalar):
        self.w=scalar;self.parent=scalar.parent;self.s=scalar.s;self.u=scalar.u
        self.enabled=bool(getattr(self.s.args,'allow_closed_scalar_commit',False));self.pending=None;self.receipt=None;self.finished=False;self.uncertain=False;self.terminal_status=None;self.saved=False;self.output=None;self.output_parent=None;self.parent_identity=None
        if self.enabled:
            self.u.need(scalar.allowed and self.parent.closed_editor,'仅另行明确授权原封闭整数预览的本机可写工程；不授通用图提交','E_SCOPE')
            self.config(self.parent.pin)
            self.output_parent=self.parent.path.parent;self.parent_identity=self.identity(self.output_parent)
            self.u.need(self.parent_identity is not None,'原Pin所在目录不是精确本机普通目录','E_SCOPE')
    def identity(self,p):
        st=p.stat(follow_symlinks=False)
        return (st.st_dev,st.st_ino)if stat.S_ISDIR(st.st_mode)else None
    def config(self,p):
        self.parent.fixed(p);c=self.u.read_json(self.s.args.workspace,16384)
        self.u.need(self.enabled and self.w.allowed and self.parent.closed_editor and c.get('kind')=='flat'and c.get('writable')is True and not c.get('frozen_head_sha256'),'本机没有明确开放当前可写原整数小提交','E_READONLY')
        if self.output_parent is not None:self.u.need(self.identity(self.output_parent)==self.parent_identity,'原Pin所在目录已变化；停止此会话','E_STALE')
        return c
    def clear(self):self.pending=None
    def offer(self,p,req,z,lock,old,count,result):
        if not self.enabled:return result
        self.config(p);self.u.need(not self.finished,'本次会话已结束；重新明确选择有效原Pin','E_STALE');self.clear()
        self.u.need(type(count)is int and count>0 and req.get('op') in ('standard_replace_leaf_v1','standard_replace_node_v1'),'实际原标量小提交及有限原独立Gate不同','E_SCOPE')
        token=secrets.token_hex(32)
        self.pending={'ticket':token,'review':None,'program':copy.deepcopy(p),'request':copy.deepcopy(req),'old':copy.deepcopy(old),'lock':copy.deepcopy(lock),'original':{k:copy.deepcopy(z[k])for k in ('preview_token','candidate_source_sha256','candidate_revision','checked_receipt_sha256','local_closed_data_candidate_proof_sha256','approved_spec_sha256','engine_pins','approval_impact')},'request_sha256':self.w.hash(req),'case_count':count,'candidate_label':result['candidate_label']}
        return {**result,'commit_available':True,'commit_ticket':token,'commit_request_sha256':self.pending['request_sha256']}
    def current(self,p,t,field):
        self.config(p);x=self.pending
        self.u.need(not self.finished and type(t)is str and len(t)==64 and x is not None and x['program']==p and isinstance(x[field],str)and secrets.compare_digest(t,x[field]),'原预览票据已过期、未审阅或已使用','E_STALE');return x
    def recheck(self,p,x):
        self.config(p);own,lock,_,c=self.w.info(p)
        self.u.need(lock==x['lock'] and x['request_sha256']==self.w.hash(x['request'])and c['finite_case_count']==x['case_count'],'原固定锁/请求/案例不同','E_STALE')
        # Only server-retained original typed request; native original preview owns validation.
        v=self.w.checked_preview(p,x['request'],lock,x['old'])
        self.u.need(all(v[k]==a for k,a in x['original'].items()),'原请求候选、闭集证明、独立批准或令牌变化','E_STALE');return v
    def review(self,p,q):
        self.w.exact(q,('ticket',));x=self.current(p,q['ticket'],'ticket');x['review']=None
        try:self.recheck(p,x)
        except Exception:self.clear();raise
        x['review']=secrets.token_hex(32)
        return {'ok':True,'program':p,'status':'exact_preview_reviewed_not_committed','review_ticket':x['review'],'request_sha256':x['request_sha256'],'candidate_revision':x['original']['candidate_revision'],'candidate_source_sha256':x['original']['candidate_source_sha256'],'candidate_label':x['candidate_label'],'node_id':x['old']['node_id'],'original_gate_pending':True,'original_gate_case_count':x['case_count'],'authorization_granted':False,'publication':'none'}
    def save(self):
        # Save exactly the already verified accepted receipt, adjacent to the fixed original Pin.
        # No path selected by the browser, no overwrite, no second commit, no latest-head read.
        if self.saved:return
        try:
            if self.output is None or self.identity(self.output_parent)!=self.parent_identity:return
            from project_quickstart import save_exact_pin
            p=self.output;n=self.receipt['program']
            if not os.path.lexists(p):save_exact_pin(p,n)
            self.saved=(p.is_file()and not p.is_symlink()and p.stat().st_size<=4096 and self.u.read_json(p,4096)==n and self.identity(self.output_parent)==self.parent_identity)
        except (OSError,ValueError,KeyError):self.saved=False
    def result(self):
        if self.receipt is None:return {'ok':True,'program':self.parent.pin,'status':self.terminal_status or'commit_outcome_unknown_reopen_required','publication':'unknown'if self.uncertain else'none','requires_explicit_new_session':True,'authorization_granted':False}
        return {**copy.deepcopy(self.receipt),'accepted_pin_saved':self.saved,'accepted_pin_filename':self.output.name if self.saved else None,'requires_explicit_new_session':True,'save_retry_available':not self.saved}
    def commit(self,p,q):
        self.w.exact(q,('review_ticket','confirmed'));self.u.need(q['confirmed']is True,'明确确认此已审阅候选并执行原独立业务门禁','E_APPROVAL');x=self.current(p,q['review_ticket'],'review');self.clear()
        v=self.recheck(p,x);self.config(p)
        # After dispatch, do not assume the original Store remains unchanged on unknown failures.
        self.finished=True;self.uncertain=True;self.terminal_status=None
        try:out=self.s.cli('commit',p,x['request'],extra=['--standard','bind-0.1','--preview-token',v['preview_token']])
        except Exception as e:
            if getattr(e,'code',None)=='E_VALIDATOR':
                self.finished=False;self.uncertain=False;self.terminal_status=None
                raise self.u.error('E_VALIDATOR','原独立业务门禁拒绝，本次候选未接受；原版本记录未更新。'+str(e))from e
            if getattr(e,'code',None)=='E_STALE':
                self.uncertain=False;self.terminal_status='original_stale_refused_reopen_required'
                raise self.u.error('E_STALE','原精确版本已过期，未接受此候选；关闭并明确重新打开原版本。')from e
            raise self.u.error(getattr(e,'code','E_GATE'),'原提交结果未确认，已停止此会话；请检查原权威记录，不要再次提交。')from e
        n=out['program'];self.u.pin_exact(n);g=out['gate'];cases=g['cases'];u=self.u
        u.need(out.get('status')=='committed'and out['previous_program']==p and n['store_id']==p['store_id']and n['revision']==p['revision']+1 and n['source_schema']==p['source_schema']and n['source_sha256']==v['candidate_source_sha256'] and g['status']=='tested'and g['spec_sha']==v['approved_spec_sha256']and g['program_sha']==n['source_sha256']and g['pins']==v['engine_pins']and g['approval_impact']==v['approval_impact']and self.w.hash(g['checked'])==v['checked_receipt_sha256']and self.w.hash(g['local_closed_data_proof'])==v['local_closed_data_candidate_proof_sha256']and len(cases)==x['case_count'] and all(a['actual_sha256']==a['expected_sha256']and a['actual']['value']==a['actual_independent_ir']['value']and a['actual']['steps']==a['actual_independent_ir']['steps']for a in cases),'原小提交回执或独立Gate未能核实；已停止此会话，检查原权威，不要再次提交','E_GATE')
        # Capture actual accepted identity before later reads: another process can advance the head.
        self.receipt={'ok':True,'program':copy.deepcopy(n),'previous_program':copy.deepcopy(p),'status':'original_gate_tested_and_committed','gate_case_count':len(cases),'request_sha256':x['request_sha256'],'approved_spec_sha256':g['spec_sha'],'publication':'ACCEPTED_LOCAL_WORKSPACE_ONLY','authorization_granted':False}
        self.uncertain=False;self.output=self.output_parent/('pin-closed-r'+str(n['revision'])+'-'+secrets.token_hex(12)+'.json');self.save();return self.result()
    def invoke(self,p,action,q):
        self.config(p)
        if action==ACTIONS[2]:
            self.w.exact(q,('confirmed',));self.u.need(q['confirmed']is True and self.finished and self.receipt is not None,'仅可另存同一真实已接受回执，不重新提交','E_APPROVAL');self.save();return self.result()
        self.u.need(not self.finished,'此会话已结束，不会再次提交；重新明确选择原Pin','E_STALE')
        if action==ACTIONS[0]:return self.review(p,q)
        self.u.need(action==ACTIONS[1],'仅允许原整数小提交操作','E_READONLY');return self.commit(p,q)
