"""Exact host-opt-in two-stage human commit for one existing pure graph store.
Preview certificates never leave server memory. Existing CLI Gate/CAS owns acceptance.
"""
import copy,hashlib,secrets,re
PROFILE='standard-0.1-workbench-direct-graph-move'
CLONE_PROFILE='standard-0.1-workbench-direct-definition-migration'
CLONE_PIN='ba4530668518443552b5c6a1bd6bdf0a4100e43774dd45be8456d350b8aaf878'
LOCKED_CLONE_PROFILE='standard-0.1-workbench-direct-large-locked'
LOCKED_CLONE_PIN='17baf2471b94b8d99580b567d6e35ea14773ad22374bc24b7fb21e0f3d98da16'
LOCKED_MOVE_PIN='96d61e15ab4ffe75acc8453c3ebfe7280895e20d4ac6f90906980e187677cd29'
DIRECT_COMPACT={'standard_replace_leaf_v1','standard_statement_insert_v1','standard_statement_delete_v1'}
OPS={'standard_paste_graph_v1','standard_statement_move_v1','standard_port_display_reorder_v1','standard_signature_add_v1','standard_signature_add_recipe_v1','standard_signature_delete_v1','standard_statement_insert_v1','standard_statement_delete_v1','standard_replace_leaf_v1','standard_definition_add_v1','standard_definition_delete_v1','standard_definition_display_rename_v1'}
class Workbench:
    def __init__(self,s,args,u):
        self.s,self.u=s,u;ordinary=bool(getattr(args,'allow_graph_commit',False));self.move_optin=bool(getattr(args,'allow_definition_move_commit',False))
        self.library_call_optin=bool(getattr(args,'allow_locked_library_call_commit',False))
        u.need(sum((ordinary,self.move_optin,self.library_call_optin))<=1,'整函数移动、原图/复制或固定库调用须分开明确授权','E_SCOPE')
        self.optin=ordinary or self.move_optin or self.library_call_optin;self.pending=None;self.config_sha=None
        self.welcome_expected=None;self.welcome_sink=None;self.welcome_receipt=None;self.welcome_saved=False
        if self.optin:
            u.need(s.workspace and s.workspace_kind=='flat' and s.workspace_edit_profile in (PROFILE,CLONE_PROFILE,LOCKED_CLONE_PROFILE) and not s.navigation_only and s.historical_pin is None and not args.allow_run and not args.allow_commit and not s.allow_goal_edit and not s.allow_note_edit,'仅当前明确纯普通图工程允许小提交；不授权运行或审批','E_SCOPE')
            self.config_sha=u.rawsha(s.args.workspace);self.config()
            if self.move_optin:u.need(s.workspace_edit_profile==LOCKED_CLONE_PROFILE and self.config().get('definition_clone_editor_sha256')==LOCKED_MOVE_PIN,'仅当前原V118固定锁工程的原函数移动','E_SCOPE')
            if self.library_call_optin:u.need(s.workspace_edit_profile==LOCKED_CLONE_PROFILE and self.config().get('definition_clone_editor_sha256') is None,'仅原普通固定锁应用的库调用；不接受复制、移动或其他权限','E_SCOPE')

    def config(self):
        u=self.u;s=self.s;c=u.read_json(s.args.workspace,16384)
        if self.library_call_optin:
            u.need(self.optin and c.get('kind')=='flat' and c.get('edit_profile')==s.workspace_edit_profile==LOCKED_CLONE_PROFILE and c.get('definition_clone_editor_sha256') is None and c.get('writable')is True and not c.get('frozen_head_sha256'),'本机只明确授权普通固定锁库调用','E_READONLY')
            u.need(self.config_sha==u.rawsha(s.args.workspace),'原本机工作区定位已变化，须重新明确授权','E_STALE')
            return c
        u.need(self.optin and (not self.move_optin or s.workspace_edit_profile==LOCKED_CLONE_PROFILE and c.get('definition_clone_editor_sha256')==LOCKED_MOVE_PIN) and c.get('kind')=='flat' and c.get('edit_profile')==s.workspace_edit_profile and (s.workspace_edit_profile==PROFILE or s.workspace_edit_profile==CLONE_PROFILE and c.get('definition_clone_editor_sha256')==CLONE_PIN or s.workspace_edit_profile==LOCKED_CLONE_PROFILE and c.get('definition_clone_editor_sha256') in (LOCKED_CLONE_PIN,LOCKED_MOVE_PIN)) and c.get('writable')is True and not c.get('frozen_head_sha256'),'本机未明确开放当前图工程小提交','E_READONLY')
        u.need(self.config_sha==u.rawsha(s.args.workspace),'原本机工作区定位已变化，须重新明确授权','E_STALE')
        return c
    def bind_welcome_once(self,pin,sink):
        # Internal local IDE attachment, never a browser field or new standalone Studio flag.
        self.config();self.u.pin_exact(pin);self.u.need(self.s.workspace_edit_profile==PROFILE and not self.move_optin and self.welcome_expected is None and callable(sink),'仅普通Graph当前单次原提交接收','E_SCOPE')
        self.welcome_expected=copy.deepcopy(pin);self.welcome_sink=sink
    def enabled(self):return self.optin
    def clear(self):self.pending=None
    def hash(self,x):return hashlib.sha256(self.u.canonical(x)).hexdigest()
    def check_preview(self,p,req,v,compact=False,guided_call=False):
        c=self.config();u=self.u
        if self.welcome_expected is not None:u.need(p==self.welcome_expected and self.welcome_receipt is None,'首页选择的原精确版本已变化，不自动重提案','E_STALE')
        locked=self.s.workspace_edit_profile==LOCKED_CLONE_PROFILE
        expected_profile='standard-0.1-workbench-direct-large' if locked else self.s.workspace_edit_profile
        if self.library_call_optin:
            pins=v.get('engine_pins',{});m=self.s.query(p,{'relation':'standard-project','max_bytes':65536})
            u.need(guided_call and req.get('op')=='standard_replace_node_v1' and req.get('value',{}).get('op')=='call' and m.get('role_count')==0 and not m.get('role_scope') and v.get('library_lock_provenance')==m.get('library_lock_provenance') and v['library_lock_provenance'].get('grant_source')=='none_from_library_lock' and pins.get('locked_direct_project')=='bfb2f9a0907f3fa77e043e1e068c33dfefd40c3952e6e456a039df54d394c14d' and pins.get('locked_ordinary_import')=='c19bc2ba0e3bb6c943b57aece4a1692dc287c3545c491e390d4c88f6453cb213' and pins.get('locked_library_loader')=='79dcd6a149814b855eb46c9e5e814bd1f61d165296469449f70014a28274459b','原普通固定锁调用、依赖及权限不同','E_PIN')
        elif locked:
            pins=v.get('engine_pins',{})
            expected_move=LOCKED_MOVE_PIN if c.get('definition_clone_editor_sha256')==LOCKED_MOVE_PIN else None
            u.need(pins.get('locked_definition_clone_editor')==LOCKED_CLONE_PIN and pins.get('definition_clone_editor')==CLONE_PIN and pins.get('locked_definition_move_editor')==expected_move and isinstance(v.get('library_lock_provenance'),dict),'原锁库复制校验器和固定锁证明不符','E_PIN')
        u.need((req.get('op')=='standard_replace_node_v1' and guided_call if self.library_call_optin else req.get('op')==('standard_definition_move_v1' if self.move_optin else 'standard_definition_clone_v1') if self.s.workspace_edit_profile in (CLONE_PROFILE,LOCKED_CLONE_PROFILE) else req.get('op')in OPS or compact and req.get('op')=='standard_replace_node_v1' or guided_call and req.get('op')=='standard_replace_node_v1' and req.get('value',{}).get('op')=='call') and v.get('program')==p and v.get('editor_profile')==expected_profile and u.canonical(v.get('request'))==u.canonical(req)and v.get('status')=='checked_candidate_execution_pending' and v.get('runtime_cases')=='not_run_in_preview' and v.get('candidate_revision')==p['revision']+1 and v.get('approved_spec_sha256')==c['approved_spec_sha256'] and v.get('approval_impact',{}).get('pending_approval')is False and isinstance(v.get('preview_token'),str)and re.fullmatch('[0-9a-f]{64}',v['preview_token'])and isinstance(v.get('candidate_source_sha256'),str)and re.fullmatch('[0-9a-f]{64}',v['candidate_source_sha256']),'真实候选或原批准不符，禁止提交','E_PIN')
    def direct_preview(self,p,req):
        # Only server-produced typed ordinary graph requests use this route.
        # No arbitrary browser caller, no role/host scope or external path.
        self.config();self.u.need(self.s.workspace_edit_profile==PROFILE and req.get('op')in DIRECT_COMPACT,'仅普通已定位叶与语句请求','E_SCOPE')
        v=self.s.cli('preview-graph-edit-compact',p,req,extra=['--max-bytes','65536'])
        self.u.need(v.get('program')==p and v.get('base_program')==p and v.get('current_program')==p and v.get('request')==req and v.get('committed')is False and v.get('authorization_granted')is False,'当前实际检查与原明确请求不符','E_PIN')
        x=copy.deepcopy(v['new_preview']);x['program']=p;x['request']=req
        self.check_preview(p,req,x,compact=True)
        return x
    def offer(self,p,req,v,result,compact_id=None,direct=False,guided_call=False):
        if not self.optin:return result
        self.clear();self.check_preview(p,req,v,compact=compact_id is not None or direct,guided_call=guided_call)
        if direct:self.s.graph_reproposal.remember(p,req)
        t=secrets.token_hex(32)
        self.pending={'ticket':t,'review':None,'program':copy.deepcopy(p),'request':copy.deepcopy(req),'token':v['preview_token'],'candidate_source_sha256':v['candidate_source_sha256'],'request_sha256':self.hash(req),'approved_spec_sha256':v['approved_spec_sha256'],'candidate_revision':v['candidate_revision'],'compact_id':compact_id,'direct':direct,'guided_call':guided_call}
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
        self.check_preview(p,x['request'],v,compact=x['compact_id'] is not None or x['direct'],guided_call=x.get('guided_call',False));self.u.need(v['preview_token']==x['token'] and v['candidate_source_sha256']==x['candidate_source_sha256'] and v['approved_spec_sha256']==x['approved_spec_sha256'] and self.hash(x['request'])==x['request_sha256'],'原精确请求/候选/批准已变化','E_STALE');return v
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
        result={'ok':True,'program':n,'previous_program':p,'status':'original_gate_tested_and_committed','gate_case_count':len(g['cases']),'request_sha256':x['request_sha256'],'approved_spec_sha256':g['spec_sha'],'publication':'ACCEPTED_LOCAL_WORKSPACE_ONLY','external_run_or_approval_granted':False}
        if self.welcome_expected is not None:
            # Original Gate/CAS receipt already fully verified; capture it BEFORE
            # any later current-head check (another process may have advanced).
            self.welcome_receipt=copy.deepcopy(result);self.optin=False
            try:self.welcome_sink(copy.deepcopy(result));self.welcome_saved=True
            except Exception:self.welcome_saved=False
            result['welcome_exact_pin_saved']=self.welcome_saved
        self.s.graph_reproposal.forget(x['request']);self.s.cli('check',n)
        return result
