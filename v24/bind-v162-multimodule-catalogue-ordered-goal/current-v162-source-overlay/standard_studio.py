"""Standard workspace Studio adapter. No second graph, evaluator or approval.
All reads/edits run exact original public CLI; UI is a bounded projection.
"""
import re
from pathlib import Path
from standard_entry import STANDARD,NORMATIVE_SHA256,INTERNAL,standard_meta
DIRECT='standard-0.1-workbench-direct'
DIRECT_LARGE='standard-0.1-workbench-direct-large'
VIRTUAL='standard-0.1-workbench-direct-virtual'
LOCKED='standard-0.1-workbench-direct-large-locked'
CALLABLE='standard-0.1-workbench-direct-callable'
STATEMENT='standard-0.1-workbench-direct-statement'
DEFINITION='standard-0.1-workbench-direct-definition'
CLIPBOARD='standard-0.1-workbench-direct-clipboard'
CONTROL_CLIPBOARD='standard-0.1-workbench-direct-control-clipboard'
PROJECT_CLIPBOARD='standard-0.1-workbench-direct-project-clipboard'
SIGNATURE_LIFECYCLE='standard-0.1-workbench-direct-signature-lifecycle'
GRAPH_MOVE='standard-0.1-workbench-direct-graph-move'
MULTI_EDIT='standard-0.1-workbench-direct-multi-entry-edit'
CLONE='standard-0.1-workbench-direct-definition-migration'
CLONE_PIN='ba4530668518443552b5c6a1bd6bdf0a4100e43774dd45be8456d350b8aaf878'
LOCKED_CLONE_PIN='17baf2471b94b8d99580b567d6e35ea14773ad22374bc24b7fb21e0f3d98da16'
LOCKED_MOVE_PIN='96d61e15ab4ffe75acc8453c3ebfe7280895e20d4ac6f90906980e187677cd29'
DIRECTS=(CLONE,MULTI_EDIT,DIRECT,DIRECT_LARGE,VIRTUAL,LOCKED,CALLABLE,STATEMENT,DEFINITION,CLIPBOARD,CONTROL_CLIPBOARD,PROJECT_CLIPBOARD,SIGNATURE_LIFECYCLE,GRAPH_MOVE)

class Workbench:
    def __init__(self,s,u):
        self.s=s;self.u=u
        self.signature_reader=None;self.signature_reader_stopped=False
        self.signature_pin_path=getattr(s.args,'locked_signature_pin',None)
        if self.signature_pin_path is not None:
            u.need(s.workspace and s.workspace_kind=='flat' and s.workspace_edit_profile==LOCKED and s.navigation_only and s.historical_pin is None,'签名浏览仅明确原普通固定锁当前只读工程','E_SCOPE')
            cfg=u.read_json(s.args.workspace,16384)
            u.need(set(cfg)=={'approved_spec_sha256','core','core_sha256','database','edit_profile','kind','policy','schema','store_id','writable'} and cfg.get('writable')is False,'仅无扩展的原普通固定锁只读配置','E_SCOPE')
            self.signature_pin=u.read_json(self.signature_pin_path,4096);u.pin_exact(self.signature_pin)
        if s.workspace_edit_profile==LOCKED:
            from standard_locked_clipboard_studio import LockedClipboard
            self.locked_clipboard=LockedClipboard(self)
    def close_locked_signature_navigation(self):
        self.signature_reader_stopped=True
        if self.signature_reader is not None:self.signature_reader.close()
    def locked_signature_navigation(self,p,action,body):
        u=self.u
        u.need(not self.signature_reader_stopped,'原签名浏览会话已失效，请明确重开当前Pin','E_STALE')
        try:
            u.need(p==self.signature_pin,'精确固定当前原Pin，不自动切换','E_STALE')
            if self.signature_reader is None:
                path=Path(__file__).resolve().parent/'standard_locked_signature_session.py'
                u.need(u.rawsha(path)=='a7480ee4578564039472a31d064653a06ba2f1eb7fbde122a29d9eacd3e6584c','原签名认证浏览组件改变','E_ENGINE')
                import standard_locked_signature_session as reader
                u.need(Path(reader.__file__).resolve()==path and u.rawsha(path)=='a7480ee4578564039472a31d064653a06ba2f1eb7fbde122a29d9eacd3e6584c','原签名认证组件路径改变','E_ENGINE')
                self.signature_reader=reader.Session(u.cli,u.cli_sha,self.s.args.workspace,self.signature_pin_path,p)
            s=self.signature_reader
            # Internal first GET and final response guard only. Browser
            # action allowlist below still admits only directory/signature.
            if action=='initial-info':return s.initial_info(p)
            if action=='verify-final':return s.certificate(p)
            if action=='locked-reference-page':return s.reference_page(p,body['request'])
            if action=='nodes':return s.node_page(p,body['definition_id'],body['cursor'])
            if action=='node':return s.node_detail(p,body['node_id'])
            if action=='definition':return s.definition(p,body['definition_id'])
            if action=='locked-export-navigation':return s.navigation(p,body['offset'],48,locked_exports=True,search=body['search'])
            return s.navigation(p,body['offset'],48)
        except Exception as e:
            c=getattr(e,'code','E_STALE')
            if self.signature_reader is None or c in ('E_STALE','E_PIN','E_ENGINE','E_POLICY'):
                self.close_locked_signature_navigation()
                raise u.error(c,'原签名浏览会话已停止，请明确重新打开当前真实Pin。'+str(e))from e
            if action=='node' and getattr(e,'original_cli_detail',None) is not None:raise u.error(c,str(e),e.original_cli_detail)from e
            raise u.error(c,str(e))from e
    def clone_enabled(self):
        return self.s.workspace and self.s.workspace_kind=='flat' and self.s.workspace_edit_profile in (CLONE,LOCKED) and self.u.read_json(self.s.args.workspace,16384).get('definition_clone_editor_sha256') in ((CLONE_PIN,) if self.s.workspace_edit_profile==CLONE else (LOCKED_CLONE_PIN,LOCKED_MOVE_PIN))
    def locked_library_view(self):
        from standard_guided_call_studio import locked_mode
        return locked_mode(self)
    def move_enabled(self):return self.s.workspace_edit_profile==LOCKED and self.clone_enabled() and self.u.read_json(self.s.args.workspace,16384).get('definition_clone_editor_sha256')==LOCKED_MOVE_PIN
    def clone_commit_only(self):return self.s.workspace_edit_profile==LOCKED and self.clone_enabled() and self.s.graph_commit.enabled()
    def enabled(self):return self.s.workspace and self.s.workspace_kind=='flat' and self.s.workspace_edit_profile in (INTERNAL,*DIRECTS) and (self.s.workspace_edit_profile!=CLONE or self.clone_enabled())
    def exact(self,body,keys):
        self.u.need(isinstance(body,dict)and set(body)==set(keys)|{'pin','action'},'明确标准工作台字段')
    def can_edit(self):
        self.u.need(self.s.workspace_edit_profile not in (STATEMENT,DEFINITION,CLONE,CLIPBOARD,CONTROL_CLIPBOARD,PROJECT_CLIPBOARD,SIGNATURE_LIFECYCLE,GRAPH_MOVE,MULTI_EDIT),'语句/定义工作台仅明确原静态预览；提交请使用原CLI','E_READONLY')
        self.u.need(self.enabled() and not self.s.navigation_only and self.s.historical_pin is None,'标准历史/只读视图不能修改','E_READONLY')
    def q(self,pin,rel,**kw):
        def original():
            req={'relation':rel,'max_bytes':65536,**kw}
            if rel=='standard-signature-recipe':
                # This ordinary current graph relation requires the explicit
                # frozen standard; do not widen the CLI or cached authority.
                return self.s.cli('query',pin,req,extra=['--standard','bind-0.1'])
            return self.s.query(pin,req)
        local=getattr(self.s,'ordinary_cache',None)
        if local is not None and local.enabled:
            from standard_ordinary_cached_graph_studio import LOCAL
            local.initialize(pin)
            if rel in LOCAL:return local.local_query(pin,rel,kw)
            # Unsupported relation remains the existing full authoritative read;
            # a configured stale/bad local session never silently falls back.
            local.check(pin);local.note_original_full_query();x=original();local.check(pin);return x
        return original()
    def editable_definition(self,pin,f):
        if self.s.workspace_edit_profile==LOCKED:
            d=self.q(pin,'standard-workbench-definition',definition_id=f)
            self.u.need(d.get('locked_dependency')is False,'固定依赖只读，不能在应用工作区改写库；升级需明确独立事务','E_READONLY')
    def session(self):
        if self.signature_pin_path is not None:
            self.u.need(not self.signature_reader_stopped,'原签名浏览会话已失效，请明确重开当前Pin','E_STALE')
        selected=self.signature_pin if self.signature_pin_path is not None else self.s.historical_pin;cache_session=None
        if self.signature_pin_path is not None:
            pin=self.signature_pin;checked=self.locked_signature_navigation(pin,'initial-info',{})
            q=checked['project'];nav=checked['navigation'];g=checked['gate_evidence']
        elif getattr(self.s,'ordinary_cache',None) is not None and self.s.ordinary_cache.enabled:
            pin=self.s.ordinary_cache.current;checked=self.s.ordinary_cache.session()
            q=checked['project'];nav=checked['navigation'];g=checked['gate_evidence'];cache_session=checked['cache_session']
        elif self.s.workspace_edit_profile==MULTI_EDIT and self.s.affected_goal_ui.enabled():
            pin=self.s.affected_goal_ui.current;self.u.pin_exact(pin)
            checked=self.s.affected_goal_ui.warm.session(pin)
            q=checked['project'];nav=checked['navigation'];g=checked['gate_evidence'];cache_session=checked['cache_session']
        else:
            if self.s.workspace_edit_profile==MULTI_EDIT:self.u.need(selected is not None,'多入口只读导航需要明确本机当前目标目录Pin或历史Pin','E_PIN')
            x=self.s.cli('check',selected);pin=x['program'];self.u.pin_exact(pin)
            q=self.q(pin,'standard-project');nav=self.q(pin,'standard-workbench-navigation',offset=0,limit=48)
            g=self.q(pin,'standard-workbench-evidence')
            self.u.need(q['transport_source_sha256']==x['core']['source_sha256']==g['transport_source_sha256']and g['checked_ir_sha256']==x['core']['checked_ir_sha256'],'标准源、实际checker与存储Gate不一致','E_PIN')
        statement_cfg=self.u.read_json(self.s.args.workspace,16384)if self.s.workspace_edit_profile in (STATEMENT,DEFINITION,CLONE,CLIPBOARD,CONTROL_CLIPBOARD,PROJECT_CLIPBOARD,SIGNATURE_LIFECYCLE,GRAPH_MOVE,MULTI_EDIT) or self.clone_enabled() else {}
        editable=statement_cfg.get('writable')is True and not statement_cfg.get('frozen_head_sha256')and not self.s.navigation_only and self.s.historical_pin is None
        out={'ok':True,'program':pin,'standard_mode':True,'standard':standard_meta(self.s.workspace_edit_profile) if self.s.workspace_edit_profile in DIRECTS else standard_meta(),'project':q,'standard_navigation':nav,'gate_evidence':g,'cache_session':cache_session,
                'affected_goal_targets':self.s.affected_goal_ui.meta(pin),'graph_goal_targets':self.s.graph_goal_ui.meta(pin),'clone_view':bool(self.clone_enabled()),'clone_preview':bool(self.clone_enabled() and editable and not self.s.graph_commit.move_optin),'definition_move_preview':bool(self.move_enabled() and editable and (not self.s.graph_commit.enabled() or self.s.graph_commit.move_optin)),'graph_commit_enabled':self.s.graph_commit.enabled(),'locked_library_call_view':self.locked_library_view(),'locked_library_call_commit':self.s.graph_commit.library_call_optin,'graph_reproposal':self.s.graph_reproposal.meta(pin),'graph_move_view':self.s.workspace_edit_profile==GRAPH_MOVE,'graph_move_preview':self.s.workspace_edit_profile==GRAPH_MOVE and editable,'connection_goal_tasks':self.s.connection_goal_ui.meta(pin),'signature_lifecycle':self.s.workspace_edit_profile in (SIGNATURE_LIFECYCLE,GRAPH_MOVE),'signature_lifecycle_preview':self.s.workspace_edit_profile in (SIGNATURE_LIFECYCLE,GRAPH_MOVE) and editable,'statement_view':self.s.workspace_edit_profile in (STATEMENT,CLIPBOARD,CONTROL_CLIPBOARD,PROJECT_CLIPBOARD,SIGNATURE_LIFECYCLE,GRAPH_MOVE),'clipboard_view':self.s.workspace_edit_profile in (CLIPBOARD,CONTROL_CLIPBOARD,PROJECT_CLIPBOARD,SIGNATURE_LIFECYCLE,GRAPH_MOVE),'control_clipboard':self.s.workspace_edit_profile in (CONTROL_CLIPBOARD,PROJECT_CLIPBOARD,SIGNATURE_LIFECYCLE,GRAPH_MOVE),'project_clipboard_view':self.s.workspace_edit_profile==PROJECT_CLIPBOARD,'project_clipboard_origins':self.s.project_clipboard.meta(pin),'clipboard_preview':self.s.workspace_edit_profile in (CLIPBOARD,CONTROL_CLIPBOARD,PROJECT_CLIPBOARD,SIGNATURE_LIFECYCLE,GRAPH_MOVE) and editable,'statement_preview':self.s.workspace_edit_profile in (STATEMENT,GRAPH_MOVE) and editable,'graph_variable_preview':self.s.workspace_edit_profile==GRAPH_MOVE and editable,'definition_view':self.s.workspace_edit_profile in (DEFINITION,GRAPH_MOVE),'definition_preview':self.s.workspace_edit_profile in (DEFINITION,GRAPH_MOVE) and editable,'history_view':self.s.standard_history.meta(pin),'entry':nav['entry'],'workspace':True,'workspace_kind':'flat','workspace_edit_profile':self.s.workspace_edit_profile,
                'allow_commit':self.s.workspace_edit_profile not in (STATEMENT,DEFINITION,CLONE,CLIPBOARD,CONTROL_CLIPBOARD,PROJECT_CLIPBOARD,SIGNATURE_LIFECYCLE,GRAPH_MOVE,MULTI_EDIT) and self.s.allow_commit and not self.s.navigation_only and self.s.historical_pin is None,'historical':self.s.historical_pin is not None,
                'navigation_only':self.s.navigation_only or self.clone_commit_only() or self.s.workspace_edit_profile in (STATEMENT,DEFINITION,CLONE,CLIPBOARD,CONTROL_CLIPBOARD,PROJECT_CLIPBOARD,SIGNATURE_LIFECYCLE,GRAPH_MOVE,MULTI_EDIT),'allow_run':self.s.workspace_edit_profile not in (STATEMENT,DEFINITION,CLONE,CLIPBOARD,CONTROL_CLIPBOARD,PROJECT_CLIPBOARD,SIGNATURE_LIFECYCLE,GRAPH_MOVE,MULTI_EDIT) and self.s.allow_run and not self.s.navigation_only and self.s.workspace_edit_profile!=VIRTUAL,
                **(self.locked_clipboard.meta(pin) if self.s.workspace_edit_profile==LOCKED and not self.clone_commit_only() and not self.s.graph_commit.library_call_optin else {}),'flow_report':self.report(pin,g,q),'scope':'bounded actual standard source views; full source validation, no sparse read claim'}
        out['ordinary_structure_view']=self.s.workspace_edit_profile==GRAPH_MOVE and self.s.historical_pin is None and not getattr(getattr(self.s,'ordinary_cache',None),'enabled',False)
        out['ordinary_context_view']=out['ordinary_structure_view'] and getattr(self.s.graph_goal_ui,'context_binding',None) is not None
        if self.signature_pin_path is not None:
            self.locked_signature_navigation(pin,'verify-final',{})
            out['locked_reference_navigation']=True
        return out
    def report(self,pin,g,q):
        f=getattr(self.s.args,'standard_flow_report',None);h=getattr(self.s.args,'standard_flow_sha256',None)
        if f is None:return {'status':'not_requested','message':'没有本机固定的运行因果报告；静态积木不冒充实际路径。'}
        self.u.need(self.s.workspace_edit_profile not in DIRECTS,'直接PortID实际目标报告观察器尚未统一验证，不套旧报告','E_SCOPE')
        self.u.need(isinstance(h,str)and re.fullmatch('[0-9a-f]{64}',h) and Path(f).stat().st_size<=2*1024*1024 and self.u.rawsha(f)==h,'实际报告SHA不匹配','E_PIN')
        x=self.u.read_json(f,2*1024*1024)
        self.u.need(x.get('ok')is True and x.get('schema')=='bind.standard-goal-workflow-v1'and x.get('standard_spec_sha256')==NORMATIVE_SHA256 and x.get('standard_adapter_sha256')==self.u.rawsha(Path(__file__).resolve().parent/'unified_project_profile.py') and x.get('publication')=='NOT_PUBLISHED','明确实际标准目标报告','E_PIN')
        if x.get('program')!=pin:return {'status':'stale_report','report_sha256':h,'message':'报告属于另一个精确版本；不把旧路径归给当前程序。'}
        t=x['accepted_transport'];self.u.need(t['standard_source_sha256']==pin['source_sha256']and t['actual_program_revision']==pin['revision']
                and t['derived_transport_sha256']==g['transport_source_sha256']and x['approved_policy_sha256']==g['approved_policy_sha256']
                and x['identity_registry_sha256']==q['identity_registry_sha256']and x['port_registry_sha256']==q['port_registry_sha256'],
                '实际标准目标报告与此权威、独立批准或身份不符','E_PIN')
        a=[]
        for row in x.get('accepted_revision_actuals',[])[:32]:
            v=row['actual'];al=v['alignment']
            self.u.need(row['accepted_revision_path_verified']is True and v['actual_core_wire_agreement']is True and v['actual_revision']==pin['revision'],'实际路径版本不符','E_PIN')
            obs=[{k:r.get(k)for k in ('role','status','channel','actual_seq','observation_id')if k in r}for r in al.get('observations',[])[:64]]
            a.append({'case_id':row['case_id'],'status':v['status'],'steps':v['actual_steps'],'journal_sha256':al.get('journal_sha256'),
                      'checked_ir_sha256':al.get('checked_ir_sha256'),'observations':obs,'observation_count':len(al.get('observations',[]))})
        return {'status':'pinned_actual_report_not_rerun','actual_status':x['status'],'report_sha256':h,'observer_core_sha256':t['observer_core_sha256'],
                'case_count':len(x.get('accepted_revision_actuals',[])),'actual_cases':a,'approved_goal_pins':x['approved_goal_pins'],
                'message':'原独立目标报告的实际观察；不是重新运行，不自动批准或修复。未知保留。'}
    def scalar(self,raw):
        self.u.need(isinstance(raw,str)and len(raw.encode())<=4096,'明确有限字面值或引用','E_PENDING')
        if self.s.workspace_edit_profile in DIRECTS and raw.startswith('$'):
            self.u.need(bool(re.fullmatch(r'\$port:[1-9][0-9]*',raw)),'直接端口引用必须明确 $port:ID；当前表单不按显示名称猜本地变量/端口','E_SCOPE')
            return {'op':'ref','id':raw[1:]}
        if re.fullmatch(r'\$[A-Za-z_][A-Za-z_0-9]{0,63}',raw):return {'op':'ref','id':raw[1:]}
        try:v=self.u.parse_json(raw)
        except Exception:raise self.u.error('E_TYPE','明确JSON标量：整数、字符串、true/false/null，或$变量')
        self.u.need(type(v)in (int,str,bool,type(None))and (type(v)is not int or -(1<<63)<=v<(1<<63)),'仅明确i64/文本/布尔/unit标量','E_TYPE')
        return {'op':'const','value':v}
    def submit(self,pin,op,req,token=None):
        self.can_edit()
        if op=='commit':self.u.need(self.s.allow_commit,'本机未授权小提交','E_READONLY')
        p=self.s.cli('preview',pin,req)['preview']
        if op=='preview':
            return {'ok':True,'program':pin,'preview_token':p['preview_token'],'change':p['change'],'candidate_source_sha256':p['candidate_source_sha256'],'status':'checked_not_business_executed'}
        self.u.need(isinstance(token,str)and token==p['preview_token'],'预览已失效','E_STALE')
        x=self.s.cli('commit',pin,req,extra=['--preview-token',token]);new=x['program'];self.u.pin_exact(new)
        self.u.need(x['previous_program']==pin and new['store_id']==pin['store_id']and new['revision']==pin['revision']+1 and new['source_sha256']==p['candidate_source_sha256']and x['gate']['status']=='tested','原Gate小提交身份不符','E_GATE')
        return {'ok':True,'program':new,'previous_program':pin,'change':p['change'],'gate_case_count':len(x['gate']['cases']),'status':'original_gate_tested_and_committed'}
    def invoke(self,pin,body):
        self.u.need(self.enabled(),'仅标准工作区','E_SCOPE');self.u.pin_exact(pin)
        a=body.get('action')
        if self.s.graph_commit.library_call_optin:
            self.u.need(a in ('navigation','definition','nodes','refs','node','roles','evidence','guided-call-targets','guided-call-bindings','guided-call-preview','graph-review-commit','graph-confirm-commit'),'当前独立授权只含固定库调用及导航','E_READONLY')
        if self.s.workspace_edit_profile==CLONE or self.clone_commit_only():
            allowed=('definition-move-source','definition-move-draft','definition-move-preview') if self.s.graph_commit.move_optin else ('clone-source','clone-draft','clone-preview')
            self.u.need(a in ('navigation','definition','nodes','refs','node','roles','evidence','graph-review-commit','graph-confirm-commit',*allowed),'当前明确授权仅此单一原操作及导航','E_READONLY')
        if a in ('ordinary-structure','ordinary-context-catalog','ordinary-context-analyze'):
            path=Path(__file__).with_name('standard_structure_goal_studio.py');self.u.need(path.resolve()==path and self.u.rawsha(path)=='93e21bb82b8ae9cb077489652c447c900c60e9f9a336692b952005f88d31b072','精确普通结构组件','E_ENGINE')
            import standard_structure_goal_studio as view
            self.u.need(Path(view.__file__).resolve()==path and self.u.rawsha(path)=='93e21bb82b8ae9cb077489652c447c900c60e9f9a336692b952005f88d31b072','精确普通结构组件来源','E_ENGINE')
            try:return view.invoke(self,pin,body)
            except Exception as e:
                if isinstance(e,self.u.error):raise
                raise self.u.error(getattr(e,'code','E_INPUT'),str(e))from e
        if a in ('definition-move-source','definition-move-draft','definition-move-preview'):
            self.u.need(self.move_enabled(),'仅当前明确原V118固定锁私有函数移动','E_READONLY')
            from standard_definition_move_studio import invoke
            return invoke(self,pin,body)
        if a in ('clone-source','clone-draft','clone-preview'):
            self.u.need(self.clone_enabled(),'仅当前明确原 V116/V117 复制权威；旧锁库及其他scope不扩大','E_READONLY')
            from standard_definition_clone_studio import invoke
            return invoke(self,pin,body)

        if getattr(self.s,'ordinary_cache',None) is not None and self.s.ordinary_cache.enabled:
            from standard_ordinary_cached_graph_studio import ACTIONS
            self.s.ordinary_cache.initialize(pin)
            if a in ACTIONS:return self.s.ordinary_cache.dispatch(self,pin,body)
        if a in ('affected-goal-impact','affected-goal-review'):
            return self.s.affected_goal_ui.invoke(pin,body)
        if self.s.workspace_edit_profile==MULTI_EDIT:
            self.u.need(a in ('navigation','definition','nodes','refs','node','roles','evidence'),'多入口目标审查只读，不授予运行/发布/批准','E_READONLY')
            if self.s.affected_goal_ui.enabled():return self.s.affected_goal_ui.warm.dispatch(pin,body)
        if a in ('graph-goal-info','graph-goal-align','graph-goal-coverage','graph-goal-repair-preview'):
            return self.s.graph_goal_ui.invoke(pin,body)
        if a in ('locked-clipboard-copy','locked-clipboard-target','locked-clipboard-preview','locked-clipboard-commit'):
            self.u.need(self.s.workspace_edit_profile==LOCKED,'仅原普通固定锁应用工作区的表达式剪贴板','E_SCOPE')
            return self.locked_clipboard.invoke(pin,body)
        if self.s.workspace_edit_profile==LOCKED and a in ('node-preview','node-commit','signature-preview','signature-commit','port-rename-preview','port-rename-commit','role-preview','role-commit'):
            self.locked_clipboard.clear_pending()
        if a=='graph-reproposal-preview':return self.s.graph_reproposal.invoke(pin,body)
        if a in ('graph-review-commit','graph-confirm-commit'):
            return self.s.graph_commit.invoke(pin,body)
        if a in ('guided-call-targets','guided-call-bindings','guided-call-preview','graph-move-draft','graph-move-preview','display-order-preview','clipboard-copy','clipboard-paste-draft','clipboard-paste-preview','signature-draft','signature-preview','signature-recipe-preview','signature-delete-draft','signature-delete-preview','statement-insert-preview','statement-delete-preview','graph-leaf-choices','graph-leaf-preview','definition-add-draft','definition-add-preview','definition-delete-draft','definition-delete-preview','definition-rename-preview'):
            self.s.graph_commit.clear()

        if a in ('connection-goal-info','connection-goal-evaluate'):
            return self.s.connection_goal_ui.invoke(pin,body)
        if a in ('graph-edit-history','graph-move-draft','graph-move-preview','display-order-preview'):
            self.u.need(self.s.workspace_edit_profile==GRAPH_MOVE,'仅明确原图移动/显示排列权威','E_SCOPE')
            from standard_graph_move_studio import invoke
            return invoke(self,pin,body)
        if a=='signature-recipe-preview':
            self.u.need(self.s.workspace_edit_profile==GRAPH_MOVE,'仅当前普通Graph统一签名连接','E_SCOPE')
            from standard_signature_studio import invoke
            return invoke(self,pin,body)
        if a in ('signature-delete-draft','signature-delete-preview','signature-retirement-history') or (a in ('signature-draft','signature-preview') and self.s.workspace_edit_profile in (SIGNATURE_LIFECYCLE,GRAPH_MOVE)):
            self.u.need(self.s.workspace_edit_profile in (SIGNATURE_LIFECYCLE,GRAPH_MOVE),'仅明确签名生命周期标准权威','E_SCOPE')
            from standard_signature_studio import invoke
            return invoke(self,pin,body)
        if a in ('definition-identity','definition-add-draft','definition-add-preview','definition-delete-draft','definition-delete-preview','definition-rename-preview'):
            self.u.need(self.s.workspace_edit_profile in (DEFINITION,GRAPH_MOVE),'仅明确新定义生命周期标准权威','E_SCOPE')
            from standard_definition_studio import invoke
            return invoke(self,pin,body)
        if a in ('cross-source-navigation','cross-source-nodes','cross-source-block','cross-copy','cross-paste-draft','cross-paste-preview','cross-target-definition'):
            self.u.need(self.s.workspace_edit_profile==PROJECT_CLIPBOARD,'仅明确跨项目剪贴板权威','E_SCOPE')
            return self.s.project_clipboard.invoke(self,pin,body)
        if a in ('clipboard-copy','clipboard-paste-draft','clipboard-paste-preview'):
            self.u.need(self.s.workspace_edit_profile in (CLIPBOARD,CONTROL_CLIPBOARD,PROJECT_CLIPBOARD,SIGNATURE_LIFECYCLE,GRAPH_MOVE),'仅精确图形剪贴板权威','E_SCOPE')
            from standard_clipboard_studio import invoke
            return invoke(self,pin,body)
        if a=='statement-block' and self.s.workspace_edit_profile in (CLIPBOARD,CONTROL_CLIPBOARD,PROJECT_CLIPBOARD,SIGNATURE_LIFECYCLE,GRAPH_MOVE):
            self.exact(body,('block_id',));return self.q(pin,'standard-block',block_id=body['block_id'])
        if a in ('guided-call-targets','guided-call-bindings','guided-call-preview'):
            from standard_guided_call_studio import locked_mode
            self.u.need(self.s.workspace_edit_profile==GRAPH_MOVE or locked_mode(self),'仅普通图工程或原普通固定锁库新手共享函数入口','E_SCOPE')
            from standard_guided_call_studio import invoke
            return invoke(self,pin,body)
        if a in ('graph-leaf-choices','graph-leaf-preview'):
            self.u.need(self.s.workspace_edit_profile==GRAPH_MOVE,'仅普通图工程表单','E_SCOPE')
            from standard_graph_variable_studio import invoke
            return invoke(self,pin,body)
        if a in ('statement-block','statement-insert-preview','statement-delete-preview'):
            self.u.need(self.s.workspace_edit_profile in (STATEMENT,GRAPH_MOVE),'仅已验证语句标准权威','E_SCOPE')
            from standard_statement_studio import invoke
            return invoke(self,pin,body)
        if a=='definition-history-compare':
            self.exact(body,('definition_id',));return self.s.standard_history.definition_compare(pin,body['definition_id'])
        if a=='definition-history-page':
            self.exact(body,('revision','relation','selection','offset','context_sha256'));return self.s.standard_history.definition_page(pin,body['revision'],body['relation'],body['selection'],body['offset'],body['context_sha256'])
        if a=='history-compare':
            self.exact(body,('node_id',));return self.s.standard_history.compare(pin,body['node_id'])
        if self.signature_pin_path is not None and a=='nodes':
            self.exact(body,('definition_id','cursor'));return self.locked_signature_navigation(pin,a,body)
        if self.signature_pin_path is not None and a=='node':
            self.exact(body,('node_id',));x=self.locked_signature_navigation(pin,a,body);x['node']['value_json']=self.u.canonical(x['node']['value']).decode();return x
        if self.signature_pin_path is not None and a=='locked-reference-page':
            self.exact(body,('request',));return self.locked_signature_navigation(pin,a,body)
        if self.signature_pin_path is not None and a in ('navigation','definition','locked-export-navigation'):
            self.exact(body,('definition_id',)if a=='definition'else('offset','search')if a=='locked-export-navigation'else('offset',))
            return self.locked_signature_navigation(pin,a,body)
        if a=='navigation':
            self.exact(body,('offset',));return self.q(pin,'standard-workbench-navigation',offset=body['offset'],limit=48)
        if a in ('definition','nodes','refs'):
            keys=('definition_id','cursor')if a=='nodes'else('definition_id',);self.exact(body,keys)
            f=body['definition_id'];self.u.need(isinstance(f,str)and 0<len(f)<=512,'精确DefID')
            if a=='nodes':
                x=self.q(pin,'node-list',definition_id=f,cursor=body['cursor'])
                if self.s.workspace_edit_profile==GRAPH_MOVE or (self.s.workspace_edit_profile==LOCKED and self.locked_clipboard.enabled()):
                    from standard_structure_labels import labels
                    return labels(self,pin,f,x)
                return x
            return self.q(pin,'standard-workbench-definition'if a=='definition'else'standard-refs',definition_id=f)
        if a=='node':
            self.exact(body,('node_id',));x=self.q(pin,'node',node_id=body['node_id']);x['node']['value_json']=self.u.canonical(x['node']['value']).decode();return x
        if a=='roles':
            self.exact(body,());return self.q(pin,'standard-workbench-roles')
        if a=='role':
            self.exact(body,('role_id',));return self.q(pin,'role-record',role_id=body['role_id'])
        if a=='callable-interface':
            self.u.need(self.s.workspace_edit_profile==CALLABLE,'仅明确declared callable authority','E_SCOPE')
            self.exact(body,('owner_port_id',));return self.q(pin,'standard-callable-interface',owner_port_id=body['owner_port_id'])
        if a in ('callable-rename-preview','callable-rename-commit'):
            self.u.need(self.s.workspace_edit_profile==CALLABLE,'仅明确declared callable authority','E_SCOPE')
            op=a.rsplit('-',1)[-1];tail=('preview_token',)if op=='commit'else()
            keys=('definition_id','expected_definition_sha','owner_port_id','port_id','name')
            self.exact(body,keys+tail)
            req={'op':'standard_callable_port_display_rename_v1',**{k:body[k]for k in keys}}
            return self.submit(pin,op,req,body.get('preview_token'))
        if a=='evidence':
            self.exact(body,());g=self.q(pin,'standard-workbench-evidence');q=self.q(pin,'standard-project');return {**g,'flow_report':self.report(pin,g,q)}
        if a in ('signature-draft','role-draft'):
            self.can_edit();self.exact(body,('design',))
            if a=='role-draft':self.u.need(self.s.workspace_edit_profile!=LOCKED,'当前锁定项目角色编辑未验证','E_TARGET_UNSUPPORTED')
            else:self.editable_definition(pin,body['design']['definition_id'])
            return self.q(pin,'standard-signature-draft'if a=='signature-draft'else'standard-role-field-draft',design=body['design'])
        if a in ('port-rename-preview','port-rename-commit'):
            self.u.need(self.s.workspace_edit_profile in DIRECTS,'仅直接PortID权威支持纯显示改名','E_SCOPE')
            op=a.rsplit('-',1)[-1];tail=('preview_token',)if op=='commit'else()
            self.exact(body,('definition_id','expected_definition_sha','port_id','name')+tail)
            self.editable_definition(pin,body['definition_id'])
            req={'op':'standard_port_display_rename_v1',**{k:body[k]for k in ('definition_id','expected_definition_sha','port_id','name')}}
            return self.submit(pin,op,req,body.get('preview_token'))
        self.u.need(a in ('node-preview','node-commit','signature-preview','signature-commit','role-preview','role-commit'),'明确标准操作')
        kind,op=a.split('-');tail=('preview_token',)if op=='commit'else()
        if kind=='node':
            self.exact(body,('node_id','old_node_sha','value_text')+tail)
            if self.s.workspace_edit_profile==LOCKED:self.editable_definition(pin,self.q(pin,'node',node_id=body['node_id'])['node']['definition_id'])
            req={'op':'standard_replace_leaf_v1','node_id':body['node_id'],'old_node_sha':body['old_node_sha'],'value':self.scalar(body['value_text'])}
        elif kind=='signature':
            self.exact(body,('design','draft_sha256','bindings')+tail)
            self.editable_definition(pin,body['design']['definition_id'])
            self.u.need(isinstance(body['bindings'],list)and len(body['bindings'])<=256,'明确每一真实调用')
            bs=[]
            for v in body['bindings']:
                self.u.need(isinstance(v,dict)and set(v)=={'call_node_id','old_node_sha','value_text'},'明确每个调用绑定')
                bs.append({'call_node_id':v['call_node_id'],'old_node_sha':v['old_node_sha'],'value':self.scalar(v['value_text'])})
            req={'op':'standard_signature_add_v1','design':body['design'],'draft_sha256':body['draft_sha256'],'bindings':bs}
        else:
            self.exact(body,('design','draft_sha256','constructors','accesses')+tail)
            self.u.need(self.s.workspace_edit_profile!=LOCKED,'当前锁定项目角色编辑未验证','E_TARGET_UNSUPPORTED')
            self.u.need(body['design'].get('action')in ('rename','wrap')and isinstance(body['constructors'],list)and isinstance(body['accesses'],list),'本表单仅明确角色显示改名/字段包裹；其他操作用真实标准CLI','E_SCOPE')
            req={'op':'standard_role_field_v1','design':body['design'],'draft_sha256':body['draft_sha256'],'constructors':body['constructors'],'accesses':body['accesses']}
        return self.submit(pin,op,req,body.get('preview_token'))
