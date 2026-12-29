"""Exact host-opt-in two-stage human commit for one existing pure graph store.
Preview certificates never leave server memory. Existing CLI Gate/CAS owns acceptance.
"""
import copy,hashlib,secrets,re
PROFILE='standard-0.1-workbench-direct-graph-move'
DIRECT_COMPACT={'standard_replace_leaf_v1','standard_statement_insert_v1','standard_statement_delete_v1'}
OPS={'standard_paste_graph_v1','standard_statement_move_v1','standard_port_display_reorder_v1','standard_signature_add_v1','standard_signature_delete_v1','standard_statement_insert_v1','standard_statement_delete_v1','standard_replace_leaf_v1','standard_definition_add_v1','standard_definition_delete_v1','standard_definition_display_rename_v1'}
class Workbench:
    def __init__(self,s,args,u):
        self.s,self.u=s,u;self.optin=bool(getattr(args,'allow_graph_commit',False));self.pending=None;self.config_sha=None
        if self.optin:
            u.need(s.workspace and s.workspace_kind=='flat' and s.workspace_edit_profile==PROFILE and not s.navigation_only and s.historical_pin is None and not args.allow_run and not args.allow_commit and not s.allow_goal_edit and not s.allow_note_edit,'仅当前明确纯普通图工程允许小提交；不授权运行或审批','E_SCOPE')
            self.config_sha=u.rawsha(s.args.workspace);self.config()
    def config(self):
        u=self.u;s=self.s;c=u.read_json(s.args.workspace,16384)
        u.need(self.optin and c.get('kind')=='flat' and c.get('edit_profile')==PROFILE and c.get('writable')is True and not c.get('frozen_head_sha256'),'本机未明确开放当前图工程小提交','E_READONLY')
        u.need(self.config_sha==u.rawsha(s.args.workspace),'原本机工作区定位已变化，须重新明确授权','E_STALE')
        return c
    def enabled(self):return self.optin
    def clear(self):self.pending=None
    def hash(self,x):return hashlib.sha256(self.u.canonical(x)).hexdigest()
    def check_preview(self,p,req,v,compact=False):
        c=self.config();u=self.u
        u.need((req.get('op')in OPS or compact and req.get('op')=='standard_replace_node_v1') and v.get('program')==p and v.get('editor_profile')==PROFILE and u.canonical(v.get('request'))==u.canonical(req)and v.get('status')=='checked_candidate_execution_pending' and v.get('runtime_cases')=='not_run_in_preview' and v.get('candidate_revision')==p['revision']+1 and v.get('approved_spec_sha256')==c['approved_spec_sha256'] and v.get('approval_impact',{}).get('pending_approval')is False and isinstance(v.get('preview_token'),str)and re.fullmatch('[0-9a-f]{64}',v['preview_token'])and isinstance(v.get('candidate_source_sha256'),str)and re.fullmatch('[0-9a-f]{64}',v['candidate_source_sha256']),'真实候选或原批准不符，禁止提交','E_PIN')
    def direct_preview(self,p,req):
        # Only server-produced typed ordinary graph requests use this route.
        # No arbitrary browser caller, no role/host scope or external path.
        self.config();self.u.need(req.get('op')in DIRECT_COMPACT,'仅普通已定位叶与语句请求','E_SCOPE')
        v=self.s.cli('preview-graph-edit-compact',p,req,extra=['--max-bytes','65536'])
        self.u.need(v.get('program')==p and v.get('base_program')==p and v.get('current_program')==p and v.get('request')==req and v.get('committed')is False and v.get('authorization_granted')is False,'当前实际检查与原明确请求不符','E_PIN')
        x=copy.deepcopy(v['new_preview']);x['program']=p;x['request']=req
        self.check_preview(p,req,x,compact=True)
        return x
    def offer(self,p,req,v,result,compact_id=None,direct=False):
        if not self.optin:return result
        self.clear();self.check_preview(p,req,v,compact=compact_id is not None or direct)
        if direct:self.s.graph_reproposal.remember(p,req)
        t=secrets.token_hex(32)
        self.pending={'ticket':t,'review':None,'program':copy.deepcopy(p),'request':copy.deepcopy(req),'token':v['preview_token'],'candidate_source_sha256':v['candidate_source_sha256'],'request_sha256':self.hash(req),'approved_spec_sha256':v['approved_spec_sha256'],'candidate_revision':v['candidate_revision'],'compact_id':compact_id,'direct':direct}
        return {**result,'commit_available':True,'commit_ticket':t,'commit_request_sha256':self.pending['request_sha256']}
    def current(self,p,t,mode):
        u=self.u;self.config();x=self.pending
        u.need(isinstance(t,str)and len(t)==64 and x is not None and x['program']==p and secrets.compare_digest(t,x['ticket']if mode=='review'else x['review']or ''),'预览确认票据不存在、已用过或版本过期','E_STALE')
        return x
    def recheck(self,p,x):
        if x['direct']:
            v=self.direct_preview(p,x['request'])
        elif x['compact_id'] is None:
            v=self.s.cli('preview',p,x['request'],extra=['--standard','bind-0.1'])['preview']
        else:
            host,_,v=self.s.graph_reproposal.checked(p,x['compact_id'])
            self.u.need(host['request']==x['request'],'本机固定请求已变化','E_STALE')
        self.check_preview(p,x['request'],v,compact=x['compact_id'] is not None or x['direct']);self.u.need(v['preview_token']==x['token'] and v['candidate_source_sha256']==x['candidate_source_sha256'] and v['approved_spec_sha256']==x['approved_spec_sha256'] and self.hash(x['request'])==x['request_sha256'],'原精确请求/候选/批准已变化','E_STALE');return v
    def invoke(self,p,b):
        u=self.u;self.config();a=b['action']
        if a=='graph-review-commit':
            u.need(set(b)=={'pin','action','commit_ticket'},'只接受原精确预览票据','E_INPUT');x=self.current(p,b['commit_ticket'],'review');x['review']=None
            try:self.recheck(p,x)
            except Exception:self.clear();raise
            x['review']=secrets.token_hex(32)
            return {'ok':True,'program':p,'status':'exact_preview_reviewed_not_committed','review_ticket':x['review'],'operation':x['request']['op'],'request_sha256':x['request_sha256'],'candidate_source_sha256':x['candidate_source_sha256'],'candidate_revision':x['candidate_revision'],'approved_spec_sha256':x['approved_spec_sha256'],'original_gate_pending':True}
        u.need(a=='graph-confirm-commit' and set(b)=={'pin','action','review_ticket','decision'} and b['decision']=='commit_exact_preview','需要明确第二次确认，不接收新请求或权限','E_INPUT')
        x=self.current(p,b['review_ticket'],'commit');self.clear()  # even a refused business edit is one-shot
        v=self.recheck(p,x)
        out=self.s.cli('commit',p,x['request'],extra=['--standard','bind-0.1','--preview-token',v['preview_token']])
        n=out['program'];u.pin_exact(n);g=out['gate']
        u.need(out['previous_program']==p and n['store_id']==p['store_id'] and n['revision']==p['revision']+1 and n['source_sha256']==x['candidate_source_sha256']and g['status']=='tested'and g['spec_sha']==x['approved_spec_sha256']and g['program_sha']==n['source_sha256']and len(g['cases'])>0,'原小提交回执或独立Gate不符；请检查当前已接受版本','E_GATE')
        self.s.graph_reproposal.forget(x['request']);self.s.cli('check',n)
        return {'ok':True,'program':n,'previous_program':p,'status':'original_gate_tested_and_committed','gate_case_count':len(g['cases']),'request_sha256':x['request_sha256'],'approved_spec_sha256':g['spec_sha'],'publication':'ACCEPTED_LOCAL_WORKSPACE_ONLY','external_run_or_approval_granted':False}
