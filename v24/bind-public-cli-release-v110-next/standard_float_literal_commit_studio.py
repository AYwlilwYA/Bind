"""Float-only original single-literal proposal review and independent Gate/CAS.
The existing integer flow's receipt-only save/current/review helpers are reused,
not its engine, request validation, permit, or closed-data Gate contract.
"""
import copy,secrets
from standard_closed_scalar_commit_studio import CommitFlow as ReceiptFlow
from standard_float_literal_studio import CORE,OLD,EDITOR,PROFILES
ACTIONS=('float-literal-review-commit','float-literal-confirm-commit','float-literal-save-receipt')
FIELDS=('preview_token','candidate_source_sha256','candidate_revision','checked_receipt_sha256','approved_spec_sha256','engine_pins','approval_impact','change','identity_registry')
class CommitFlow(ReceiptFlow):
    def __init__(self,w):
        self.w=w;self.parent=w.parent;self.s=w.s;self.u=w.u
        self.enabled=bool(getattr(self.s.args,'allow_float_literal_commit',False));self.pending=None;self.receipt=None;self.finished=False;self.uncertain=False;self.terminal_status=None;self.saved=False;self.output=None;self.output_parent=None;self.parent_identity=None
        if self.enabled:
            self.u.need(w.allowed and self.parent.float_editor,'仅明确本机原新Float编辑器常量预览权限可另行开启小提交','E_SCOPE')
            self.config(self.parent.pin);self.output_parent=self.parent.path.parent;self.parent_identity=self.identity(self.output_parent)
            self.u.need(self.parent_identity is not None,'原Pin目录不是本机普通目录','E_SCOPE')
    def config(self,p):
        self.parent.fixed(p);c=self.u.read_json(self.s.args.workspace,16384)
        self.u.need(self.enabled and self.w.allowed and self.parent.float_editor and c.get('kind')=='flat' and c.get('core_sha256')==CORE and c.get('float_editor_sha256')==EDITOR and c.get('edit_profile')in PROFILES and c.get('writable')is True and not c.get('frozen_head_sha256'),'本机未开启精确可写Float常量小提交','E_READONLY')
        if self.output_parent is not None:self.u.need(self.identity(self.output_parent)==self.parent_identity,'原Pin目录改变，停止原会话','E_STALE')
        return c
    def offer(self,p,req,z,lock,old,count,result):
        if not self.enabled:return result
        self.config(p);self.u.need(not self.finished and type(count)is int and 1<=count<=4096 and req['op']=='standard_replace_leaf_v1','仅原有限Gate及同一Float常量','E_SCOPE');self.clear()
        t=secrets.token_hex(32);self.pending={'ticket':t,'review':None,'program':copy.deepcopy(p),'request':copy.deepcopy(req),'old':copy.deepcopy(old),'lock':copy.deepcopy(lock),'original':{k:copy.deepcopy(z[k])for k in FIELDS},'request_sha256':self.w.hash(req),'case_count':count,'candidate_label':result['new_decimal_label']+' · 精确位模式 '+result['new_bits_hex']}
        return {**result,'commit_available':True,'commit_ticket':t,'commit_request_sha256':self.pending['request_sha256']}
    def recheck(self,p,x):
        self.config(p);f,lock,ck,c=self.w.info(p)
        self.u.need(lock==x['lock'] and c['finite_case_count']==x['case_count'] and self.w.hash(x['request'])==x['request_sha256'],'原固定锁、独立案例或请求改变','E_STALE')
        rows=self.w.leaves(p,f);self.u.need(rows.get(x['old']['node_id'])==x['old'],'原稳定Float节点改变','E_STALE')
        v=self.w.checked_preview(p,x['request'],lock,x['old'],ck,f)
        self.u.need(all(v[k]==z for k,z in x['original'].items()),'原已审阅Float候选、单位置检查、批准或令牌变化','E_STALE');return v
    def commit(self,p,q):
        self.w.exact(q,('review_ticket','confirmed'));self.u.need(q['confirmed']is True,'明确确认已审阅的同一Float候选，才执行原独立门禁','E_APPROVAL')
        x=self.current(p,q['review_ticket'],'review');self.clear();v=self.recheck(p,x);self.config(p)
        self.finished=True;self.uncertain=True;self.terminal_status=None
        try:out=self.s.cli('commit',p,x['request'],extra=['--standard','bind-0.1','--preview-token',v['preview_token']])
        except Exception as e:
            if getattr(e,'code',None)=='E_VALIDATOR':
                self.finished=False;self.uncertain=False
                raise self.u.error('E_VALIDATOR','原独立业务门禁拒绝，本次候选未接受；原版本记录未更新。'+str(e))from e
            if getattr(e,'code',None)=='E_STALE':
                self.uncertain=False;self.terminal_status='original_stale_refused_reopen_required'
                raise self.u.error('E_STALE','原精确版本已过期，未接受此候选；关闭并明确重新打开原版本。')from e
            raise self.u.error(getattr(e,'code','E_GATE'),'原Float提交结果未确认，已停止会话；请检查原权威记录，不要再次提交。')from e
        u=self.u;n=out['program'];u.pin_exact(n);g=out['gate'];cases=g['cases'];delta=v['change']['exact_checked_literal_delta'];ck=g['checked'];ir=g['independent_check']
        u.need(out['ok']is True and out.get('status')=='committed' and out['previous_program']==p and n['store_id']==p['store_id'] and n['revision']==p['revision']+1 and n['source_schema']==p['source_schema'] and n['source_sha256']==v['candidate_source_sha256'] and g['status']=='tested' and g['spec_sha']==v['approved_spec_sha256'] and g['program_sha']==n['source_sha256'] and g['pins']==v['engine_pins'] and g['pins'].get('float_project')==OLD and g['pins'].get('float_literal_editor')==EDITOR and g['approval_impact']==v['approval_impact'] and self.w.hash(ck)==v['checked_receipt_sha256'] and ck['checked_ir_sha256']==ir['checked_ir_sha256']==ir['checked_ir_raw_sha256']==delta['after_ir_sha256'] and ck['effect_mask']==ir['effect_mask']==0 and ck['independent_transport_verified']is True and ir['independent_transport_verified']is True and len(cases)==x['case_count'] and len({c['id']for c in cases})==len(cases) and all(c['actual_sha256']==c['expected_sha256'] and c['actual']['checked_ir_sha256']==c['actual_independent_ir']['checked_ir_sha256']==delta['after_ir_sha256'] and c['actual']['value']==c['actual_independent_ir']['value'] and c['actual']['steps']==c['actual_independent_ir']['steps'] for c in cases),'实际Float小提交原回执或独立Gate未核实；已停止会话，检查原权威，不要再次提交','E_GATE')
        # The accepted original receipt, not a fresh head query, is the only
        # new identity. Existing exclusive save and retry preserve this.
        self.receipt={'ok':True,'program':copy.deepcopy(n),'previous_program':copy.deepcopy(p),'status':'original_gate_tested_and_committed','gate_case_count':len(cases),'request_sha256':x['request_sha256'],'approved_spec_sha256':g['spec_sha'],'publication':'ACCEPTED_LOCAL_WORKSPACE_ONLY','authorization_granted':False}
        self.uncertain=False;self.output=self.output_parent/('pin-float-r'+str(n['revision'])+'-'+secrets.token_hex(12)+'.json');self.save();return self.result()
    def invoke(self,p,action,q):
        with self.w.lock:
            self.config(p)
            if action==ACTIONS[2]:
                self.w.exact(q,('confirmed',));self.u.need(q['confirmed']is True and self.finished and self.receipt is not None,'仅另存同一真实已接受回执，不再次提交','E_APPROVAL');self.save();return self.result()
            self.u.need(not self.finished,'原Float会话已结束，不会重复提交；明确重新打开真实Pin','E_STALE')
            if action==ACTIONS[0]:return self.review(p,q)
            self.u.need(action==ACTIONS[1],'仅原Float常量的小提交','E_READONLY');return self.commit(p,q)
