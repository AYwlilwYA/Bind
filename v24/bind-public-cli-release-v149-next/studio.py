"""Loopback Bind Studio adapter over the frozen public CLI. No new authority.
Security/response helpers ported from native-language-v05/native/web_editor.py.
"""
from __future__ import annotations
import argparse,hashlib,ipaddress,json,secrets,subprocess,sys,tempfile,threading,copy,importlib.util
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit
from projection import body_projection,name,typ
from studio_node_signature import expression_label,edge_view
H=Path(__file__).resolve().parent;R=H.parent;B=H/'bind'
MAX_BODY=128*1024;MAX_QUERY=8192;ASSETS=H/'static'
STATIC_FILES={'/standard-goal-workbench.js':('standard-goal-workbench.js','text/javascript; charset=utf-8'),'/standard-scope-view.js':('standard-scope-view.js','text/javascript; charset=utf-8'),'/standard-workbench.js':('standard-workbench.js','text/javascript; charset=utf-8'),'/repair-workbench.js':('repair-workbench.js','text/javascript; charset=utf-8'),'/shared-role-view.js':('shared-role-view.js','text/javascript; charset=utf-8'),'/':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','text/javascript; charset=utf-8'),'/text-view.js':('text-view.js','text/javascript; charset=utf-8'),'/node-view.js':('node-view.js','text/javascript; charset=utf-8'),'/typed-control-view.js':('typed-control-view.js','text/javascript; charset=utf-8'),'/typed-symbolic-view.js':('typed-symbolic-view.js','text/javascript; charset=utf-8'),'/approved-catalog-view.js':('approved-catalog-view.js','text/javascript; charset=utf-8'),'/approved-input-view.js':('approved-input-view.js','text/javascript; charset=utf-8'),'/typed-pattern-view.js':('typed-pattern-view.js','text/javascript; charset=utf-8'),'/record-field-view.js':('record-field-view.js','text/javascript; charset=utf-8'),'/port-order-view.js':('port-order-view.js','text/javascript; charset=utf-8'),'/typed-signature-delete-view.js':('typed-signature-delete-view.js','text/javascript; charset=utf-8'),'/typed-signature-view.js':('typed-signature-view.js','text/javascript; charset=utf-8'),'/typed-node-view.js':('typed-node-view.js','text/javascript; charset=utf-8'),'/node-signature-view.js':('node-signature-view.js','text/javascript; charset=utf-8'),'/node-builder.js':('node-builder.js','text/javascript; charset=utf-8'),'/branch-witness-view.js':('branch-witness-view.js','text/javascript; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8')}
CORE_CLI_SHA='4681771969ffe01fdf7a9291140d83f1864d337b14b89cb4bb66a9e7dd2cbbda'
PIN_KEYS={'store_id','revision','snapshot_sha256','source_sha256','source_schema'}
class LanguageError(ValueError):
    def __init__(self,code,message,data=None):super().__init__(message);self.code=code;self.data=data

def _require(ok,msg,code='E_INPUT'):
    if not ok:raise LanguageError(code,msg)
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def rawsha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def parse_json(raw):
    def unique(pairs):
        d={}
        for k,v in pairs:_require(k not in d,'重复 JSON 字段');d[k]=v
        return d
    def invalid(v):raise LanguageError('E_INPUT','不接受非有限数值')
    return json.loads(raw,object_pairs_hook=unique,parse_constant=invalid)
def read_json(p,maxbytes=4*1024*1024):
    _require(p.is_file() and p.stat().st_size<=maxbytes,'需要有界本地 JSON 文件','E_RESOURCE')
    return parse_json(p.read_bytes())
def pin_exact(pin):_require(isinstance(pin,dict) and set(pin)==PIN_KEYS,'需要完整 ProgramPin','E_PIN')
def safe_text(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)
EDIT_PRIMITIVES={'add','sub','mul','div','mod','eq','ne','lt','le','gt','ge','and','or'}
def semantic_nodes(obj):
    # Same exact semantic-position walker used by the real replace_expr
    # authority. No arbitrary JSON traversal into constants or a second AST.
    name='_bind_studio_semantic_positions';p=R/'bind-bundle-authority-probe/bundle_store.py'
    _require(rawsha(p)=='33dc621075072ce95f303c625e7dc28be4ba76b3ccfc31bda3e1f94a97736f6e','语义定位组件已变化','E_ENGINE')
    if name not in sys.modules:
        sp=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(sp);sys.modules[name]=m;sp.loader.exec_module(m)
    yield from sys.modules[name].semantic_nodes(obj)
def editable_expressions(obj):
    out=[]
    for path,kind,n in semantic_nodes(obj):
        if kind=='expr' and n.get('op')=='prim' and n.get('name')in EDIT_PRIMITIVES and len(n.get('args',[]))==2:
            out.append({'relative_path':list(path),'old_node_sha':digest(n),'primitive':n['name'],'operand_json':[safe_text(x)for x in n['args']]})
    return {'rows':out[:96],'omitted':max(0,len(out)-96),'scope':'revision-relative actual semantic expressions; explicit edit preview required'}

class Studio:
    def __init__(self,args):
        self.args=args;self.allow_run=bool(getattr(args,'allow_run',False));self.lock=threading.BoundedSemaphore(1);self.workspace=args.workspace is not None
        self.loc=['--workspace',str(args.workspace.resolve())] if self.workspace else ['--source',str(args.source.resolve())]
        cfg=read_json(args.workspace)if self.workspace else {}
        self.text_source_profile=cfg.get('source_profile')
        self.workspace_kind=cfg.get('kind');self.workspace_edit_profile='composed-semantic-edit-v1' if cfg.get('source_profile')=='composed-v1' else cfg.get('edit_profile')
        self.allow_note_edit=bool(getattr(args,'allow_note_edit',False))
        self.notes_enabled=bool(getattr(args,'notes',False)or self.allow_note_edit)
        _require(not self.notes_enabled or self.workspace,'便签需要真实工作区；普通文件没有持久便签权威','E_READONLY')
        _require(not self.allow_note_edit or cfg.get('writable') is True and not cfg.get('frozen_head_sha256'),'便签编辑需要明确可写工作区','E_READONLY')
        # Immutable historical selection is a trusted local CLI option, not
        # an unchecked browser-selected revision or separate database.
        hp=getattr(args,'historical_pin',None);self.historical_pin=read_json(hp,4096)if hp else None
        self.navigation_only=bool(getattr(args,'navigation_only',False))
        self.symbolic_bundle_mode=bool(getattr(args,'symbolic_bundle_view',False));self.symbolic_entry=None
        self.approved_catalog_mode=bool(getattr(args,'approved_catalog_view',False));self.approved_catalog_path=None;self.approved_catalog_sha256=None
        _require(not(getattr(args,'approved_input_catalog',None) and not self.approved_catalog_mode),'独立输入目录仅用于明确批准目录模式','E_SCOPE')
        if self.approved_catalog_mode:
            _require(not self.symbolic_bundle_mode and not self.workspace and not self.navigation_only and not hp and not args.allow_commit and not args.allow_goal_edit and not self.allow_note_edit and args.goal_store and args.approved_input_catalog,'独立批准目录仅允许明确只读bundle、当前目标库和本机已知输入目录，不接历史或发布授权','E_SCOPE')
            _require(not any(getattr(args,k,None)for k in ('frame_observation','guided_domain','guided_pin','guided_use_approved_goal','exploration_observation','repair_evidence','frame_repair_preview')),'独立目录模式不混入其他执行/编辑授权','E_SCOPE')
            src=read_json(args.source);e=src.get('entry',{});_require(src.get('schema')=='bind-bundle-v1' and isinstance(e,dict)and set(e)=={'package','version','def'}and all(isinstance(v,str)for v in e.values()),'明确bundle源入口','E_SCOPE')
            self.symbolic_entry=e['package']+'@'+e['version']+'::'+e['def'];self.approved_catalog_path=args.approved_input_catalog.resolve();self.approved_catalog_sha256=rawsha(self.approved_catalog_path)
            self.navigation_only=True

        if self.symbolic_bundle_mode:
            _require(not self.workspace and not self.navigation_only and not hp and not args.allow_commit and not args.allow_goal_edit and not args.goal_store and not self.allow_note_edit,'符号bundle模式只允许独立只读源文件，不接旧批准、历史或发布授权','E_SCOPE')
            src=read_json(args.source);e=src.get('entry',{});_require(src.get('schema')=='bind-bundle-v1' and isinstance(e,dict)and set(e)=={'package','version','def'}and all(isinstance(v,str)for v in e.values()),'明确bundle源入口','E_SCOPE')
            self.symbolic_entry=e['package']+'@'+e['version']+'::'+e['def']
            # Ordinary UI navigation remains source-only: its legacy core does
            # not admit this typed bundle. Separate explicit solver route
            # checks/executes with exact independent V39 core, no old run.
            self.navigation_only=True

        cp=getattr(args,'compare_pins',None);self.compare_pins=read_json(cp,16384)if cp else []
        if cp:
            _require(self.workspace and isinstance(self.compare_pins,list) and 1<=len(self.compare_pins)<=7,'版本比较需要同一工作区的本机精确历史Pin列表','E_PIN')
            for p in self.compare_pins:pin_exact(p)
        if hp:
            _require(self.workspace and not args.allow_commit and not args.allow_goal_edit and not self.allow_note_edit,'历史视图必须是只读工作区','E_READONLY');pin_exact(self.historical_pin)
        if self.navigation_only:
            _require(not args.allow_commit,'纯源导航模式不发布程序','E_READONLY')
            _require(not any((args.checked_evidence,args.branch_evidence,args.trace_evidence,args.target_report,args.allow_goal_edit)),'纯源导航模式不读取检查流/执行/批准证据','E_INPUT')
        self.goal_store=args.goal_store.resolve() if args.goal_store else None
        self.allow_goal_edit=args.allow_goal_edit
        from types import SimpleNamespace
        from studio_goal_edit import Editor
        self.goal_editor=Editor(self,SimpleNamespace(need=_require,error=LanguageError,canonical=canonical,digest=digest,safe_text=safe_text),getattr(args,'goal_edit_profile','existing'))
        # Exact host-selected evidence directories, manifest SHA and expected
        # immutable ProgramPin. Browser cannot select evidence paths or keys.
        self.frame_specs=[];self.frame_last=None
        observations=getattr(args,'frame_observation',None)or []
        _require(len(observations)<=4,'最多四份有界帧观测')
        if observations:_require(self.goal_store is not None,'帧观测必须关联同一独立目标库','E_PIN')
        for directory,h,pinpath in observations:
            _require(isinstance(h,str)and len(h)==64 and all(c in '0123456789abcdef'for c in h),'帧证据须有精确manifest SHA','E_PIN')
            pp=read_json(Path(pinpath),4096);pin_exact(pp)
            d=Path(directory).resolve();_require(d.is_dir(),'帧观测需本机可用目录','E_INPUT')
            self.frame_specs.append((d,h,pp))
        _require(not self.allow_goal_edit or self.goal_store is not None,'目标草案编辑需要明确本机目标库','E_INPUT')
        if self.workspace_edit_profile in ('standard-0.1-workbench-direct-statement','standard-0.1-workbench-direct-definition','standard-0.1-workbench-direct-definition-migration','standard-0.1-workbench-direct-clipboard','standard-0.1-workbench-direct-control-clipboard','standard-0.1-workbench-direct-project-clipboard','standard-0.1-workbench-direct-signature-lifecycle','standard-0.1-workbench-direct-graph-move','standard-0.1-workbench-direct-multi-entry-edit'):
            _require(not any((args.allow_run,args.allow_commit,self.allow_goal_edit,self.allow_note_edit)),'语句/定义工作台只读导航和明确静态预览，不开放执行/提交','E_READONLY')
        from standard_graph_commit_studio import Workbench as GraphCommitWorkbench
        self.graph_commit=GraphCommitWorkbench(self,args,SimpleNamespace(need=_require,error=LanguageError,pin_exact=pin_exact,canonical=canonical,read_json=read_json,rawsha=rawsha))
        from standard_graph_reproposal_studio import Workbench as GraphReproposalWorkbench
        self.graph_reproposal=GraphReproposalWorkbench(self,args,SimpleNamespace(need=_require,error=LanguageError,pin_exact=pin_exact,canonical=canonical,read_json=read_json,rawsha=rawsha))
        from standard_ordinary_cached_graph_studio import Workbench as OrdinaryCachedWorkbench
        try:self.ordinary_cache=OrdinaryCachedWorkbench(self,args,SimpleNamespace(need=_require,error=LanguageError,pin_exact=pin_exact,canonical=canonical,read_json=read_json,rawsha=rawsha,cli=B,cli_sha=CORE_CLI_SHA))
        except Exception as e:
            if isinstance(e,LanguageError):raise
            raise LanguageError(getattr(e,'code','E_CACHE'),'本机明确普通图认证索引/Pin初始化失败')from e
        if getattr(args,'locked_signature_pin',None) is not None:
            _require(self.workspace and self.navigation_only and self.historical_pin is None and not any(getattr(args,n,None)for n in ('allow_run','allow_commit','allow_goal_edit','allow_note_edit','allow_graph_commit','allow_definition_move_commit','allow_locked_library_call_commit','allow_atomic_leaf_batch_preview','allow_atomic_leaf_batch_commit','allow_accepted_data_run','allow_closed_scalar_preview','allow_closed_scalar_commit','allow_float_literal_preview','allow_float_literal_commit','accepted_data_pin','graph_local_index','graph_local_pin','goal_store','standard_flow_report','graph_reproposal_request','graph_reproposal_cache','connection_goal_task','affected_goal_manifest','graph_goal_manifest','standard_goal_ui_catalog','standard_goal_ui_repair_catalog','allow_standard_goal_workflow','notes','historical_pin','compare_pins','clipboard_source')),'固定锁签名浏览仅明确独立当前只读会话，不混入运行、编辑、历史或批准','E_SCOPE')
        from standard_studio import Workbench as StandardWorkbench
        self.standard_workbench=StandardWorkbench(self,SimpleNamespace(need=_require,error=LanguageError,pin_exact=pin_exact,canonical=canonical,parse_json=parse_json,rawsha=rawsha,read_json=read_json,cli=B,cli_sha=CORE_CLI_SHA))
        from standard_project_clipboard_studio import ProjectClipboardView
        self.project_clipboard=ProjectClipboardView(self,SimpleNamespace(need=_require,error=LanguageError,pin_exact=pin_exact,canonical=canonical,parse_json=parse_json,rawsha=rawsha,read_json=read_json,cli=B,cli_sha=CORE_CLI_SHA))
        from standard_history_studio import HistoryView
        self.standard_history=HistoryView(self,SimpleNamespace(need=_require,error=LanguageError,pin_exact=pin_exact,canonical=canonical,parse_json=parse_json,rawsha=rawsha,read_json=read_json,cli=B,cli_sha=CORE_CLI_SHA))
        from standard_scope_studio import Workbench as ScopeWorkbench,PROFILES as READONLY_SCOPES
        data_pin=getattr(args,'accepted_data_pin',None);data_run=bool(getattr(args,'allow_accepted_data_run',False))
        _require(not data_run or data_pin is not None,'新具体数据运行必须固定本机明确原Pin','E_SCOPE')
        _require(not getattr(args,'allow_closed_scalar_preview',False) or data_pin is not None,'局部整数预览必须固定本机明确原Pin','E_SCOPE')
        _require(not getattr(args,'allow_float_literal_preview',False) or data_pin is not None,'Float局部预览须固定本机明确原Pin','E_SCOPE')
        _require(not getattr(args,'allow_atomic_leaf_batch_preview',False) or data_pin is not None,'批量叶预览须明确原Pin','E_SCOPE')
        _require(not getattr(args,'allow_atomic_leaf_batch_commit',False) or (data_pin is not None and getattr(args,'allow_atomic_leaf_batch_preview',False)),'批量小提交须独立明确原Pin及批量预览权限','E_SCOPE')
        _require(not getattr(args,'allow_float_literal_commit',False) or (data_pin is not None and getattr(args,'allow_float_literal_preview',False)),'Float小提交另需明确原Pin及原Float预览权限','E_SCOPE')
        _require(not getattr(args,'allow_closed_scalar_commit',False) or (data_pin is not None and getattr(args,'allow_closed_scalar_preview',False)),'整数小提交另需明确原Pin及局部预览权限','E_SCOPE')
        if data_pin is not None:
            _require(self.workspace and self.workspace_kind=='flat' and not any((self.historical_pin,self.navigation_only,args.allow_run,args.allow_commit,self.allow_goal_edit,self.notes_enabled,self.goal_store,self.compare_pins,self.frame_specs,args.checked_evidence,args.target_report,args.branch_evidence,args.trace_evidence,args.guided_domain,args.repair_evidence,getattr(args,'repair_workbench',False),getattr(args,'allow_graph_commit',False),getattr(args,'allow_definition_move_commit',False),getattr(args,'allow_locked_library_call_commit',False),getattr(args,'standard_flow_report',None),getattr(args,'standard_lock_design',None))),'独立具体数据查看/运行不得混入旧权限、历史选择或批准','E_SCOPE')
        self.standard_scope_mode=self.workspace_edit_profile in READONLY_SCOPES or data_pin is not None
        _require(not any((getattr(args,'standard_lock_design',None),getattr(args,'standard_lock_design_sha256',None)))
                 or self.workspace_edit_profile=='standard-0.1-workbench-direct-large-lock-revision',
                 '仅当前锁修订项目接受本机固定设计，不授予版本或运行权限','E_READONLY')
        if self.standard_scope_mode:
            _require(not any((args.allow_run,args.allow_commit,self.allow_goal_edit,self.allow_note_edit,getattr(args,'standard_flow_report',None))),'此scope只查看原已验收证据；运行、修改或外部权限请使用明确独立CLI入口','E_READONLY')
            if data_pin is not None:
                from standard_accepted_data_studio import Workbench as DataWorkbench
                self.standard_workbench=DataWorkbench(self,SimpleNamespace(need=_require,error=LanguageError,pin_exact=pin_exact,canonical=canonical,parse_json=parse_json,rawsha=rawsha,read_json=read_json,cli=B,cli_sha=CORE_CLI_SHA))
            else:self.standard_workbench=ScopeWorkbench(self,SimpleNamespace(need=_require,error=LanguageError,pin_exact=pin_exact,canonical=canonical,parse_json=parse_json,rawsha=rawsha,read_json=read_json,cli=B,cli_sha=CORE_CLI_SHA))
        from standard_affected_goal_studio import Workbench as AffectedGoalWorkbench
        self.affected_goal_ui=AffectedGoalWorkbench(self,args,SimpleNamespace(need=_require,error=LanguageError,pin_exact=pin_exact,canonical=canonical,digest=digest,parse_json=parse_json,rawsha=rawsha,read_json=read_json,cli=B,cli_sha=CORE_CLI_SHA))
        from standard_graph_goal_studio import Workbench as GraphGoalWorkbench
        self.graph_goal_ui=GraphGoalWorkbench(self,args,SimpleNamespace(need=_require,error=LanguageError,pin_exact=pin_exact,canonical=canonical,digest=digest,parse_json=parse_json,rawsha=rawsha,read_json=read_json,cli=B,cli_sha=CORE_CLI_SHA))
        from standard_goal_studio import Workbench as StandardGoalWorkbench
        self.standard_goal_ui=StandardGoalWorkbench(self,args,SimpleNamespace(need=_require,error=LanguageError,pin_exact=pin_exact,canonical=canonical,digest=digest,parse_json=parse_json,rawsha=rawsha,read_json=read_json,cli=B,cli_sha=CORE_CLI_SHA))
        from standard_connection_goal_studio import Workbench as ConnectionGoalWorkbench
        self.connection_goal_ui=ConnectionGoalWorkbench(self,args,SimpleNamespace(need=_require,error=LanguageError,pin_exact=pin_exact,canonical=canonical,parse_json=parse_json,rawsha=rawsha,read_json=read_json,cli=B,cli_sha=CORE_CLI_SHA))
        _require(bool(getattr(args,'standard_flow_report',None))==bool(getattr(args,'standard_flow_sha256',None)),'标准目标报告需本机文件和精确SHA','E_PIN')
        _require(not getattr(args,'standard_flow_report',None) or self.standard_workbench.enabled(),'标准目标报告仅标准工作区','E_SCOPE')
        if self.standard_workbench.enabled():
            _require(not any((self.goal_store,self.allow_goal_edit,self.notes_enabled,self.compare_pins,self.frame_specs,args.checked_evidence,args.target_report,args.branch_evidence,args.trace_evidence,args.guided_domain,args.repair_evidence,getattr(args,'repair_workbench',False))),'标准工作台仅精确原项目和可选标准实际目标报告；旧profile工具不能偷偷启用','E_SCOPE')
        self.allow_commit=False
        if args.allow_commit:
            _require(self.workspace,'普通文件只读；工作区才能发布','E_READONLY')
            cfg=read_json(args.workspace);_require(cfg.get('writable') is True and not cfg.get('frozen_head_sha256'),'配置不是可写权威','E_READONLY')
            _require(args.checked_evidence is None,'可写工作区须读取新验收证据，不使用固定旧IR','E_PIN')
            self.allow_commit=True
        _require(B.is_file() and rawsha(B)==CORE_CLI_SHA,'冻结公开 CLI 不匹配','E_ENGINE')
        self.overlays=[]
        for label,path,sha in [('branch',args.branch_evidence,args.branch_sha256),('trace',args.trace_evidence,args.trace_sha256)]:
            _require(bool(path)==bool(sha),'证据需提供相应 SHA','E_PIN')
            if path:
                _require(rawsha(path)==sha,'证据 SHA 不匹配','E_PIN');self.overlays += [f'--{label}-evidence',str(path.resolve()),f'--{label}-evidence-sha256',sha]
        _require(bool(args.target_report)==bool(args.target_sha256),'目标报告需精确 SHA','E_PIN')
        if args.target_report:_require(rawsha(args.target_report)==args.target_sha256,'目标报告 SHA 不匹配','E_PIN')
        # Independent evidence workbench is opt-in; existing session shape
        # remains unchanged when no host-selected guided/evidence scope exists.
        self.evidence_workbench=None
        if any(getattr(args,k,None) for k in ('guided_domain','guided_domain_sha256','guided_pin','guided_use_approved_goal','exploration_observation','repair_evidence','frame_repair_preview')):
            from types import SimpleNamespace
            from studio_evidence import Workbench
            util=SimpleNamespace(need=_require,error=LanguageError,canonical=canonical,digest=digest,rawsha=rawsha,parse_json=parse_json,read_json=read_json,pin_exact=pin_exact,safe_text=safe_text,semantic_nodes=semantic_nodes,cli=B,cli_sha=CORE_CLI_SHA,home=H)
            self.evidence_workbench=Workbench(self,args,util)
        self.repair_workbench=None
        _require(not(getattr(args,'repair_goals',None) and not getattr(args,'repair_workbench',False)),'目标目录仅用于修复工作台','E_SCOPE')
        if getattr(args,'repair_workbench',False):
            from types import SimpleNamespace
            from repair_workbench import Workbench
            util=SimpleNamespace(need=_require,error=LanguageError,canonical=canonical,digest=digest,rawsha=rawsha,parse_json=parse_json,read_json=read_json,cli=B,cli_sha=CORE_CLI_SHA)
            self.repair_workbench=Workbench(self,args,util)
    def cli(self,command,pin=None,request=None,extra=(),fail=True):
        # Browser never provides file paths or executable/host grants. Only
        # these fixed host-selected paths, exact JSON pins, typed requests.
        _require(rawsha(B)==CORE_CLI_SHA,'冻结公开 CLI 已变化','E_ENGINE')
        from os import fspath
        with tempfile.TemporaryDirectory(prefix='studio-request-',dir=H) as d:
            work=Path(d);cmd=[str(B),*({'guided-call-preview':['text','preview'],'locked-copy-view':['text','view'],'locked-paste-preview':['text','preview']}.get(command,[command])),*self.loc]
            if self.historical_pin is not None:
                _require(command in ('query','read','check','run'),'历史修订不可编辑','E_READONLY')
                _require(pin is None or canonical(pin)==canonical(self.historical_pin),'历史视图必须使用本机固定ProgramPin','E_PIN')
                pin=self.historical_pin;cmd+=['--historical']
            if pin is not None:
                pin_exact(pin);p=work/'pin.json';p.write_bytes(canonical(pin));cmd+=['--pin',str(p)]
            if request is not None:
                p=work/'request.json';p.write_bytes(canonical(request));cmd+=['--request-file',str(p)]
            cmd+=list(map(str,extra))
            try:r=subprocess.run(cmd,capture_output=True,timeout=180)
            except subprocess.TimeoutExpired as e:raise LanguageError('E_TIMEOUT','实际 CLI 操作超时')from e
            _require(rawsha(B)==CORE_CLI_SHA and len(r.stdout)<=2*1024*1024,'实际 CLI 输出或身份不符','E_ENGINE')
            x=parse_json(r.stdout);_require(isinstance(x,dict) and type(x.get('ok')) is bool,'CLI 回应不符','E_ENGINE')
            if r.returncode!=0 or not x['ok']:
                if fail:raise LanguageError(x.get('code','E_CLI'),x.get('error',x.get('message','实际 CLI 拒绝操作')),x)
                return x
            if pin is not None and command!='commit':_require(canonical(x.get('program'))==canonical(pin),'CLI ProgramPin 不一致','E_PIN')
            return x
    def run_current(self,pin,body):
        # Execution is opt-in, bounded, local and denied all host grants.
        # Input remains original JSON text until Python validates it; the
        # browser's Number representation never rounds integer arguments.
        _require(self.allow_run and not self.navigation_only,'本机未授权运行程序','E_READONLY')
        _require(set(body)=={'pin','args_json','budget'},'运行请求仅允许参数和预算')
        raw=body['args_json'];budget=body['budget']
        _require(isinstance(raw,str) and len(raw.encode())<=32768,'需要有界原始参数JSON','E_RESOURCE')
        data=parse_json(raw)
        _require(isinstance(data,dict),'参数必须是按端口名称提供的JSON对象')
        fixed=self.workspace and self.workspace_kind=='flat'
        _require(budget is None if fixed else type(budget)is int and 1<=budget<=200000,'此入口需使用固定预算或1至200000范围','E_RESOURCE')
        # No entry or path selection, no host grants, no native invocation
        # or persistent external resource. Always run the authoritative entry.
        # A stale request must fail even before actual run.
        _require(self.workspace_edit_profile!='standard-0.1-workbench-direct-virtual','虚拟运行必须选择独立批准的精确环境；此普通运行表单不授予调度权限','E_SCOPE')
        actual=(self.cli('check',pin)['program'] if self.standard_workbench.enabled() else self.navigation(pin)['program'])
        _require(canonical(actual)==canonical(pin),'程序版本已变化','E_STALE')
        with tempfile.TemporaryDirectory(prefix='studio-run-',dir=H) as d:
            ap=Path(d)/'args.json';ap.write_bytes(canonical(data))
            extra=('--args-file',ap) if fixed else ('--args-file',ap,'--budget',budget,'--max-frames',256)
            if not self.workspace:extra+=('--heap-objects',4096)
            response=self.cli('run',pin,extra=extra,fail=False)
        # Preserve lossless transport as text. Errors are actual CLI results
        # and never reported as an independent business approval.
        if response.get('program') is not None:
            _require(canonical(response['program'])==canonical(pin),'执行ProgramPin不一致','E_PIN')
        elif not response.get('ok'):
            # Generic CLI refusals can omit a pin; no result is attributed.
            return {'ok':False,'program':pin,'result_json':safe_text(response),'scope':'cli_refusal_no_execution_pin'}
        else:raise LanguageError('E_PIN','执行没有ProgramPin')
        core=response.get('core',{})
        return {'ok':response.get('ok') is True,'program':pin,'result_json':safe_text(response),
                'value_json':safe_text(core['value']) if 'value'in core and core.get('ok') else None,
                'steps':core.get('steps'),'runtime_status':core.get('status'),'args_values':{k:canonical(v).decode()for k,v in data.items()}if response.get('ok')and all(type(v)in (int,bool)for v in data.values())else None,'scope':'entry_run_default_deny_host_no_commit'}
    def branch_witness_enabled(self):
        return self.allow_run and not self.navigation_only and self.historical_pin is None and (not self.workspace or self.workspace_kind=='flat')
    def branch_witness_view(self,pin,body):
        _require(self.branch_witness_enabled(),'本机未授权当前普通程序运行/分支见证','E_READONLY')
        _require(set(body)=={'pin','request_json','max_states','solver_ms','trace_limit','loop_backedges'},'分支见证请求字段不正确')
        raw=body['request_json'];_require(isinstance(raw,str)and 0<len(raw.encode())<=32768,'需要有界明确输入域JSON')
        req=parse_json(raw);_require(isinstance(req,dict)and set(req)=={'domain','baseline'},'明确输入域与起始输入缺一不可')
        for k,lo,hi in [('max_states',1,4000),('solver_ms',1,1000),('trace_limit',1,8192),('loop_backedges',0,8)]:
            _require(type(body[k])is int and lo<=body[k]<=hi,'见证资源上限无效','E_RESOURCE')
        _require(rawsha(B)==CORE_CLI_SHA,'冻结公开 CLI 已变化','E_ENGINE')
        with tempfile.TemporaryDirectory(prefix='studio-branch-witness-',dir=H)as td:
            w=Path(td);pf=w/'pin.json';pf.write_bytes(canonical(pin));rf=w/'request.json';rf.write_bytes(canonical(req))
            cmd=[str(B),'branch-witness-view',*self.loc,'--pin',str(pf),'--request',str(rf),'--output',str(w/'evidence')]
            for k in ('max_states','solver_ms','trace_limit','loop_backedges'):cmd+=['--'+k.replace('_','-'),str(body[k])]
            try:proc=subprocess.run(cmd,capture_output=True,timeout=180)
            except subprocess.TimeoutExpired as e:raise LanguageError('E_TIMEOUT','真实有界见证操作超时；不能把未知称不可达')from e
            _require(rawsha(B)==CORE_CLI_SHA and len(proc.stdout)<=2*1024*1024,'实际分支见证回执不符','E_ENGINE')
            x=parse_json(proc.stdout)
            if proc.returncode!=0 or not x.get('ok'):raise LanguageError(x.get('code','E_CLI'),x.get('error','真实见证操作拒绝'),x)
            _require(x['program']==pin and x['business_approval']=='not inferred; source/target not edited','实际见证身份不符','E_PIN')
            return x
    def approved_catalog_enabled(self):
        return self.approved_catalog_mode and self.allow_run and not self.workspace and self.historical_pin is None
    def approved_catalog_view(self,pin,body,action):
        _require(self.approved_catalog_enabled(),'本机未授权真实独立批准目录工作台','E_READONLY')
        _require(action in ('info','run'),'无效批准目录操作')
        _require(set(body)==({'pin'}if action=='info'else{'pin','request_json','approved_goal_pin','catalog_sha256','max_static_states','max_solver_queries','solver_ms','max_actual_inputs','loop_backedges','trace_limit'}),'批准目录工作台请求字段不正确')
        _require(rawsha(B)==CORE_CLI_SHA,'冻结公开CLI已变化','E_ENGINE')
        _require(rawsha(self.approved_catalog_path)==self.approved_catalog_sha256,'本机已知输入目录已变化','E_STALE')
        with tempfile.TemporaryDirectory(prefix='studio-approved-catalog-')as td:
            w=Path(td)
            def file(n,v):p=w/n;p.write_bytes(canonical(v));return str(p)
            cmd=[str(B),'approved-catalog-view',action,*self.loc,'--pin',file('pin.json',pin),'--store',str(self.goal_store),'--catalog',str(self.approved_catalog_path),'--catalog-sha256',self.approved_catalog_sha256]
            if action=='run':
                raw=body['request_json'];_require(isinstance(raw,str)and 0<len(raw.encode())<=65536,'明确有限目录搜索请求JSON')
                req=parse_json(raw);_require(isinstance(req,dict)and set(req)=={'schema','baseline','axes','objectives','selected_case_ids'}and req['schema']=='bind.approved-catalog-view-v1','浏览器不得指定目标库、输入目录、批准哈希或替换批准案例参数')
                _require(body['catalog_sha256']==self.approved_catalog_sha256,'已知输入目录pin变化','E_STALE')
                _require(isinstance(body['approved_goal_pin'],dict),'当前独立批准pin必须明确')
                cmd+=['--request',file('request.json',req),'--output',str(w/'evidence'),'--approved-goal-pin',file('goal-pin.json',body['approved_goal_pin'])]
                for k,lo,hi in [('max_static_states',1,50000),('max_solver_queries',1,32),('solver_ms',1,1000),('max_actual_inputs',1,8),('loop_backedges',0,16),('trace_limit',1,16384)]:
                    _require(type(body[k])is int and lo<=body[k]<=hi,'批准目录预算无效','E_RESOURCE');cmd+=['--'+k.replace('_','-'),str(body[k])]
            try:p=subprocess.run(cmd,capture_output=True,timeout=180)
            except subprocess.TimeoutExpired as e:raise LanguageError('E_TIMEOUT','批准目录工作台超时，未知')from e
            _require(rawsha(B)==CORE_CLI_SHA and len(p.stdout)<=2*1024*1024,'真实批准目录回执不符','E_ENGINE')
            x=parse_json(p.stdout)
            if p.returncode or not x.get('ok'):raise LanguageError(x.get('code','E_CLI'),x.get('error','真实批准目录拒绝'),x)
            _require(x['program']==pin and x['catalog_sha256']==self.approved_catalog_sha256,'真实目录身份不符','E_PIN')
            return x
    def symbolic_bundle_enabled(self):
        return self.symbolic_bundle_mode and self.allow_run and not self.workspace and self.historical_pin is None
    def symbolic_bundle_view(self,pin,body,action):
        _require(self.symbolic_bundle_enabled(),'本机未授权只读bundle符号搜索','E_READONLY')
        _require(action in ('info','run'),'无效符号工作台操作')
        _require(set(body)==({'pin'}if action=='info'else{'pin','request_json','max_states','max_solver_queries','solver_ms','loop_backedges','trace_limit'}),'符号工作台请求字段不正确')
        _require(rawsha(B)==CORE_CLI_SHA,'冻结公开CLI已变化','E_ENGINE')
        with tempfile.TemporaryDirectory(prefix='studio-symbolic-bundle-')as td:
            w=Path(td)
            def file(n,v):p=w/n;p.write_bytes(canonical(v));return str(p)
            cmd=[str(B),'typed-symbolic-view',action,*self.loc,'--pin',file('pin.json',pin)]
            if action=='run':
                raw=body['request_json'];_require(isinstance(raw,str)and 0<len(raw.encode())<=65536,'明确有界符号域JSON')
                q=parse_json(raw);_require(isinstance(q,dict)and set(q)=={'schema','baseline','axes','target','result_constraints'}and q['schema']=='bind.typed-symbolic-witness-v1','浏览器不得提供目标库、源路径或新批准')
                cmd+=['--request',file('request.json',q),'--output',str(w/'evidence')]
                for k,lo,hi in [('max_states',1,50000),('max_solver_queries',1,128),('solver_ms',1,1000),('loop_backedges',0,16),('trace_limit',1,16384)]:
                    _require(type(body[k])is int and lo<=body[k]<=hi,'符号搜索预算无效','E_RESOURCE');cmd+=['--'+k.replace('_','-'),str(body[k])]
            try:p=subprocess.run(cmd,capture_output=True,timeout=180)
            except subprocess.TimeoutExpired as e:raise LanguageError('E_TIMEOUT','真实符号搜索操作超时，不能称不可达')from e
            _require(rawsha(B)==CORE_CLI_SHA and len(p.stdout)<=2*1024*1024,'真实符号回执不符','E_ENGINE')
            x=parse_json(p.stdout)
            if p.returncode or not x.get('ok'):raise LanguageError(x.get('code','E_CLI'),x.get('error','真实符号工作台拒绝'),x)
            _require(x['program']==pin and x['business_approval']=='not_requested','真实符号身份不符','E_PIN')
            return x
    def typed_control_view(self,pin,body,action):
        _require(self.typed_pattern_enabled(),'本机未授权当前mixed控制工作台','E_READONLY')
        _require(action in ('info','run'),'无效mixed工作台操作')
        _require(set(body)==({'pin'}if action=='info'else{'pin','request_json','visits','approved_goal_pin','goal_case_id','max_inputs','max_static_steps','trace_limit','verify_all_for_unreachable'}),'mixed工作台请求字段不正确')
        _require(rawsha(B)==CORE_CLI_SHA,'冻结公开CLI已变化','E_ENGINE')
        with tempfile.TemporaryDirectory(prefix='studio-typed-control-')as td:
            w=Path(td)
            def file(n,v):p=w/n;p.write_bytes(canonical(v));return str(p)
            cmd=[str(B),'typed-control-view',action,*self.loc,'--pin',file('pin.json',pin)]
            if self.goal_store:cmd+=['--goal-store',str(self.goal_store)]
            if action=='run':
                raw=body['request_json'];_require(isinstance(raw,str)and 0<len(raw.encode())<=65536,'明确有界输入域JSON')
                req=parse_json(raw);_require(isinstance(req,dict)and set(req)=={'schema','baseline','axes','target','goal'}and req['schema']=='bind.typed-pattern-workbench-v1'and req['goal']is None,'浏览器不得指定目标库路径或批准')
                v=body['visits'];_require(isinstance(v,list)and 1<=len(v)<=64,'明确1至64次受选控制访问')
                cid=body['goal_case_id'];_require(cid is None or isinstance(cid,str)and 0<len(cid.encode())<=512,'独立批准案例ID不正确')
                q={'schema':'bind.typed-control-view-v1','baseline':req['baseline'],'axes':req['axes'],'target':v,'goal_case_id':cid}
                cmd+=['--request',file('request.json',q),'--output',str(w/'evidence')]
                for k,lo,hi in [('max_inputs',1,128),('max_static_steps',1,50000),('trace_limit',1,16384)]:
                    _require(type(body[k])is int and lo<=body[k]<=hi,'工作台预算无效','E_RESOURCE');cmd+=['--'+k.replace('_','-'),str(body[k])]
                _require(type(body['verify_all_for_unreachable'])is bool,'明确有限实际全域证明选择')
                if body['verify_all_for_unreachable']:cmd+=['--verify-all-for-unreachable']
                if body['approved_goal_pin'] is not None:
                    _require(self.goal_store and isinstance(body['approved_goal_pin'],dict),'本机未授权独立目标','E_SCOPE');cmd+=['--approved-goal-pin',file('goal-pin.json',body['approved_goal_pin'])]
                else:_require(cid is None,'未选择批准目标不得选批准案例')
            try:p=subprocess.run(cmd,capture_output=True,timeout=180)
            except subprocess.TimeoutExpired as e:raise LanguageError('E_TIMEOUT','真实mixed工作台操作超时')from e
            _require(rawsha(B)==CORE_CLI_SHA and len(p.stdout)<=2*1024*1024,'真实mixed回执不符','E_ENGINE')
            x=parse_json(p.stdout)
            if p.returncode or not x.get('ok'):raise LanguageError(x.get('code','E_CLI'),x.get('error','真实mixed工作台拒绝'),x)
            _require(x['program']==pin,'真实mixed身份不符','E_PIN')
            return x
    def approved_input_view(self,pin,body,action):
        _require(self.typed_pattern_enabled() and self.goal_store is not None,'本机未授权当前独立批准输入工作台','E_READONLY')
        _require(action in ('info','run'),'无效批准输入工作台操作')
        _require(set(body)==({'pin'}if action=='info'else{'pin','request_json','approved_goal_pin','approved_case_id','max_inputs','max_static_steps','trace_limit'}),'批准输入工作台请求字段不正确')
        _require(rawsha(B)==CORE_CLI_SHA,'冻结公开CLI已变化','E_ENGINE')
        with tempfile.TemporaryDirectory(prefix='studio-approved-input-')as td:
            w=Path(td)
            def file(n,v):p=w/n;p.write_bytes(canonical(v));return str(p)
            cmd=[str(B),'approved-input-view',action,*self.loc,'--pin',file('pin.json',pin),'--goal-store',str(self.goal_store)]
            if action=='run':
                raw=body['request_json'];_require(isinstance(raw,str)and 0<len(raw.encode())<=65536,'明确有界输入域JSON')
                req=parse_json(raw);_require(isinstance(req,dict)and set(req)=={'schema','baseline','axes','target','goal'}and req['schema']=='bind.typed-pattern-workbench-v1'and req['goal']is None,'浏览器不得指定目标库路径或批准')
                t=req['target'];_require(isinstance(t,dict)and set(t)=={'def_id','source_path','case_sequence'},'真实checked match位置要求明确')
                cid=body['approved_case_id'];_require(cid is None or isinstance(cid,str)and 0<len(cid.encode())<=512,'批准案例ID不正确')
                q={'schema':'bind.approved-input-witness-v1','baseline':req['baseline'],'axes':req['axes'],'case_id':cid,'match':{'def_id':t['def_id'],'source_path':t['source_path']}}
                _require(isinstance(body['approved_goal_pin'],dict),'明确当前独立批准pin')
                cmd+=['--request',file('request.json',q),'--output',str(w/'evidence'),'--approved-goal-pin',file('goal-pin.json',body['approved_goal_pin'])]
                for k,lo,hi in [('max_inputs',1,128),('max_static_steps',1,50000),('trace_limit',1,16384)]:
                    _require(type(body[k])is int and lo<=body[k]<=hi,'工作台预算无效','E_RESOURCE');cmd+=['--'+k.replace('_','-'),str(body[k])]
            try:p=subprocess.run(cmd,capture_output=True,timeout=180)
            except subprocess.TimeoutExpired as e:raise LanguageError('E_TIMEOUT','真实批准输入工作台操作超时')from e
            _require(rawsha(B)==CORE_CLI_SHA and len(p.stdout)<=2*1024*1024,'真实批准输入回执不符','E_ENGINE')
            x=parse_json(p.stdout)
            if p.returncode or not x.get('ok'):raise LanguageError(x.get('code','E_CLI'),x.get('error','真实批准输入工作台拒绝'),x)
            _require(x['program']==pin and x['approved_cross_case_order']=='UNKNOWN','真实批准输入身份不符','E_PIN')
            return x
    def typed_pattern_enabled(self):
        return self.allow_run and not self.navigation_only and self.historical_pin is None and (not self.workspace or self.workspace_edit_profile=='typed-node-edit-v1')
    def typed_pattern_view(self,pin,body,action):
        _require(self.typed_pattern_enabled(),'本机未授权当前typed工作台运行','E_READONLY')
        _require(action in ('info','run'),'无效typed工作台操作')
        _require(set(body)==({'pin'}if action=='info'else{'pin','request_json','approved_goal_pin','max_inputs','max_static_steps','trace_limit'}),'typed工作台请求字段不正确')
        _require(rawsha(B)==CORE_CLI_SHA,'冻结公开CLI已变化','E_ENGINE')
        with tempfile.TemporaryDirectory(prefix='studio-typed-pattern-')as td:
            w=Path(td)
            def file(n,v):p=w/n;p.write_bytes(canonical(v));return str(p)
            cmd=[str(B),'typed-pattern-view',action,*self.loc,'--pin',file('pin.json',pin)]
            if self.goal_store:cmd+=['--goal-store',str(self.goal_store)]
            if action=='run':
                raw=body['request_json'];_require(isinstance(raw,str)and 0<len(raw.encode())<=65536,'明确有界输入域JSON')
                req=parse_json(raw);_require(isinstance(req,dict)and req.get('goal')is None,'浏览器不得指定目标库路径')
                cmd+=['--request',file('request.json',req),'--output',str(w/'evidence')]
                for k,lo,hi in [('max_inputs',1,128),('max_static_steps',1,50000),('trace_limit',1,16384)]:
                    _require(type(body[k])is int and lo<=body[k]<=hi,'工作台预算无效','E_RESOURCE');cmd+=['--'+k.replace('_','-'),str(body[k])]
                if body['approved_goal_pin'] is not None:
                    _require(self.goal_store is not None and isinstance(body['approved_goal_pin'],dict),'本机未授权目标库','E_SCOPE')
                    cmd+=['--approved-goal-pin',file('goal-pin.json',body['approved_goal_pin'])]
            try:p=subprocess.run(cmd,capture_output=True,timeout=180)
            except subprocess.TimeoutExpired as e:raise LanguageError('E_TIMEOUT','真实typed工作台有界操作超时')from e
            _require(rawsha(B)==CORE_CLI_SHA and len(p.stdout)<=2*1024*1024,'实际typed回执不符','E_ENGINE')
            x=parse_json(p.stdout)
            if p.returncode or not x.get('ok'):raise LanguageError(x.get('code','E_CLI'),x.get('error','真实typed工作台拒绝'),x)
            _require(x['program']==pin,'typed工作台程序版本不符','E_PIN')
            return x
    def query(self,pin,req,fail=True):return self.cli('query',pin,req,fail=fail)
    def notes(self,pin,action,body):
        _require(self.notes_enabled and self.workspace,'本机会话未启用持久便签','E_READONLY')
        pin_exact(pin)
        _require(action in ('list','history','mutate'),'无效便签操作')
        if self.historical_pin is not None:
            _require(canonical(pin)==canonical(self.historical_pin),'历史便签视图须使用本机固定ProgramPin','E_PIN')
            _require(action!='mutate','历史便签视图不能写入','E_READONLY')
        if action=='mutate':
            _require(self.allow_note_edit,'本机会话未授权便签编辑','E_READONLY')
            _require(set(body)=={'pin','notes_pin','request'},'便签编辑字段无效')
        elif action=='list':
            _require(set(body)=={'pin','definition','offset','notes_pin','include_deleted'} and type(body['offset'])is int and body['offset']>=0 and type(body['include_deleted'])is bool and (body['definition']is None or isinstance(body['definition'],str)and 0<len(body['definition'])<=512),'便签读取字段无效')
        else:
            _require(set(body)=={'pin','note_id','offset','notes_pin'}and isinstance(body['note_id'],str)and len(body['note_id'])==32 and type(body['offset'])is int and body['offset']>=0,'便签历史字段无效')
        _require(rawsha(B)==CORE_CLI_SHA,'冻结公开 CLI 已变化','E_ENGINE')
        with tempfile.TemporaryDirectory(prefix='studio-note-',dir=H)as d:
            work=Path(d);p=work/'program-pin.json';p.write_bytes(canonical(pin))
            cmd=[str(B),'notes',action,*self.loc,'--pin',str(p)]
            if self.historical_pin is not None:cmd+=['--historical']
            if body['notes_pin']is not None:
                q=work/'note-pin.json';q.write_bytes(canonical(body['notes_pin']));cmd+=['--notes-pin',str(q)]
            if action=='mutate':
                q=work/'request.json';q.write_bytes(canonical(body['request']));cmd+=['--request-file',str(q)]
            else:
                cmd+=['--offset',str(body['offset'])]
                if action=='list':
                    if body['definition']is not None:cmd+=['--definition',body['definition']]
                    if body['include_deleted']:cmd+=['--include-deleted']
                else:cmd+=['--note-id',body['note_id']]
            try:r=subprocess.run(cmd,capture_output=True,timeout=180)
            except subprocess.TimeoutExpired as e:raise LanguageError('E_TIMEOUT','实际便签操作超时')from e
            _require(rawsha(B)==CORE_CLI_SHA and len(r.stdout)<=2*1024*1024,'实际便签 CLI 回执不符','E_ENGINE')
            x=parse_json(r.stdout)
            if r.returncode!=0 or not x.get('ok'):raise LanguageError(x.get('code','E_CLI'),x.get('error','实际便签操作拒绝'),x)
            _require(canonical(x['program'])==canonical(pin) and x.get('not_business_approval') is True,'便签回执不能改变程序身份或批准','E_PIN');return x
    def node_view_enabled(self):
        return self.workspace and self.workspace_kind=='flat' and self.workspace_edit_profile in ('node-edit-v1','typed-node-edit-v1','typed-port-edit-v1')
    def typed_node_enabled(self):
        return self.node_view_enabled() and self.workspace_edit_profile in ('typed-node-edit-v1','typed-port-edit-v1')
    def typed_node_cards(self,pin,body):
        _require(self.typed_node_enabled(),'仅显式typed稳定节点支持','E_READONLY')
        _require(set(body)=={'pin','definition_id'} and isinstance(body['definition_id'],str),'需要明确函数定义ID')
        from studio_typed_nodes import cards
        return cards(self,pin,body['definition_id'],_require,digest)
    def node_view(self,pin,action,body):
        # Identity, neighbors, subtree, and publication come from the exact
        # pinned public node profile; never infer a permanent ID from path.
        _require(self.node_view_enabled(),'仅显式稳定节点工作区支持此操作','E_READONLY')
        if action in ('list','inspect','find'):
            if action=='list':
                _require(set(body)=={'pin','definition_id','cursor'} and type(body['cursor']) is int and body['cursor']>=0,'无效节点分页字段')
                return self.query(pin,{'relation':'node-list','definition_id':body['definition_id'],'cursor':body['cursor'],'max_bytes':4096})
            if action=='find':
                _require(set(body)=={'pin','definition_id','path'} and isinstance(body['path'],list) and len(body['path'])<=192 and all(type(a) in (int,str) and (type(a)is str or a>=0)for a in body['path']),'无效当前图位置')
                cursor=0
                for _ in range(8):
                    q=self.query(pin,{'relation':'node-list','definition_id':body['definition_id'],'cursor':cursor,'max_bytes':8192})
                    rows=[r for r in q['nodes'] if r['path']==body['path'] and r['kind']=='stmt']
                    if rows:
                        _require(len(rows)==1,'节点位置不唯一','E_NODE')
                        node_id=rows[0]['node_id'];break
                    cursor=q['next_cursor']
                    if cursor is None:raise LanguageError('E_NOT_FOUND','该位置没有已注册语句')
                else:raise LanguageError('E_BUDGET','此图位置超出有界局部查询；请按稳定节点ID分页检查')
            else:
                _require(set(body)=={'pin','node_id'} and isinstance(body['node_id'],str) and len(body['node_id'])<=64,'无效节点ID')
                node_id=body['node_id']
            _require(isinstance(node_id,str),'无效节点ID')
            # For an oversized subtree, still permit honest metadata inspection;
            # do not turn a truncated rendering into an editable source.
            x=self.query(pin,{'relation':'node','node_id':node_id,'max_bytes':16384},False)
            if not x['ok'] and x.get('code')=='E_BUDGET':
                x=self.query(pin,{'relation':'node','node_id':node_id,'max_bytes':4096,'expand':False})
            elif not x['ok']:raise LanguageError(x.get('code','E_CLI'),x.get('error','节点读取拒绝'),x)
            _require(x['node']['node_id']==node_id,'节点身份不符','E_PIN')
            n=x['node'];x['value_json']=safe_text(n.pop('value')) if 'value'in n else None
            return x
        _require(action in ('preview','commit') and not self.navigation_only and self.historical_pin is None,'当前会话不可编辑','E_READONLY')
        if action=='commit':_require(self.allow_commit,'本地会话未授权小提交','E_READONLY')
        fields={'pin','request_json'}|({'preview_token','candidate_sha256'} if action=='commit' else set())
        _require(set(body)==fields and isinstance(body['request_json'],str) and 0<len(body['request_json'].encode())<=65536,'无效有界节点修改')
        req=parse_json(body['request_json'])
        _require(isinstance(req,dict) and req.get('op') in (('insert_before','insert_after','replace_node','delete_node','add_case','remove_case','add_exit','remove_exit') if self.typed_node_enabled() else ('insert_before','insert_after','replace_node','delete_node')),'仅实际节点修改操作')
        if req['op']=='add_exit':
            v=self.cli('read',pin,extra=['--id',req.get('definition_id'),'--max-bytes','65536'])['query']['rows'][0]['source_object']
            _require(digest(v)==req.get('expected_definition_sha'),'定义已变化','E_STALE')
        else:
            q=self.query(pin,{'relation':'node','node_id':req.get('node_id'),'max_bytes':4096,'expand':False})
            n=q['node'];_require(n['node_sha']==req.get('old_node_sha'),'节点已变化','E_STALE')
        if action=='commit':
            for k in ('preview_token','candidate_sha256'):
                t=body[k];_require(isinstance(t,str) and len(t)==64 and all(c in '0123456789abcdef'for c in t),'需要真实预览身份','E_PIN')
            # Reuse actual CLI planner to verify preview token/candidate prior
            # to any commit; original CAS still checks the very same bytes.
            p=self.cli('preview',pin,req)['preview']
            _require(p['candidate_source_sha256']==body['candidate_sha256'] and p['preview_token']==body['preview_token'],'候选或预览身份变化','E_STALE')
            x=self.cli('commit',pin,req,extra=['--preview-token',body['preview_token']])
            new=x['program'];pin_exact(new)
            _require(x['previous_program']==pin and new['store_id']==pin['store_id'] and new['revision']==pin['revision']+1 and new['source_sha256']==body['candidate_sha256'] and x['gate']['status']=='tested','实际发布身份不符；请重新读取权威','E_GATE')
            return {'ok':True,'program':new,'previous_program':pin,'status':x['status'],'gate_status':x['gate']['status'],'gate_case_count':len(x['gate']['cases'])}
        x=self.cli('preview',pin,req);p=x['preview']
        # CLI currently returns whole registry internally. UI only needs these
        # exact local consequences, never a second authoritative registry.
        return {'ok':True,'program':pin,'preview':{k:p[k] for k in ('preview_token','candidate_source_sha256','change','affected_constraints','approval_impact') if k in p}}
    def text_view_enabled(self,pin):
        return self.historical_pin is None and pin['source_schema']==1 and (not self.workspace or (self.workspace_kind=='flat' and not self.text_source_profile))
    def text_projection(self,pin,action,body):
        # The compact text is a local projection, never a second program store.
        _require(self.text_view_enabled(pin),'此会话未启用普通文本投影','E_READONLY')
        _require(action in ('view','preview','commit'),'无效文本操作')
        if action!='view':_require(self.signature_enabled(),'仅普通语义编辑工作区允许文本修改','E_READONLY')
        if action=='commit':_require(self.allow_commit,'本地会话未授权小提交','E_READONLY')
        fields={'pin','definition_id'}|({'text'} if action!='view' else set())|({'preview_token'} if action=='commit' else set())
        _require(set(body)==fields,'无效文本投影字段')
        fid=body['definition_id'];_require(isinstance(fid,str) and 0<len(fid.encode())<=512,'无效共享定义ID')
        if action!='view':_require(isinstance(body['text'],str) and 0<len(body['text'].encode())<=65536,'文本超过本地编辑限额','E_RESOURCE')
        if action=='commit':
            t=body['preview_token'];_require(isinstance(t,str) and len(t)==64 and all(c in '0123456789abcdef' for c in t),'需要真实预览令牌','E_PIN')
        _require(rawsha(B)==CORE_CLI_SHA,'冻结公开 CLI 已变化','E_ENGINE')
        with tempfile.TemporaryDirectory(prefix='studio-text-',dir=H) as tmp:
            w=Path(tmp);pinfile=w/'pin.json';pinfile.write_bytes(canonical(pin))
            cmd=[str(B),'text',action,*self.loc,'--pin',str(pinfile),'--definition='+fid]
            if action!='view':
                f=w/'selected.bindtxt';f.write_bytes(body['text'].encode());cmd+=['--text-file',str(f)]
            if action=='commit':cmd+=['--preview-token',t]
            try:proc=subprocess.run(cmd,capture_output=True,timeout=180)
            except subprocess.TimeoutExpired as e:raise LanguageError('E_TIMEOUT','真实文本操作超时；请重新读取当前权威') from e
            _require(rawsha(B)==CORE_CLI_SHA and len(proc.stdout)<=2*1024*1024,'真实文本 CLI 输出或身份不符','E_ENGINE')
            x=parse_json(proc.stdout)
            if proc.returncode!=0 or not x.get('ok'):raise LanguageError(x.get('code','E_CLI'),x.get('error','真实文本操作拒绝'),x)
            _require(x['program']==pin and x['definition_id']==fid,'真实文本投影身份不符','E_PIN')
            if action=='commit':
                new=x['new_program'];pin_exact(new)
                _require(new['store_id']==pin['store_id'] and new['revision']==pin['revision']+1 and new['source_sha256']==x['candidate_source_sha256'] and x['gate']['status']=='tested' and x['publication']=='published_by_original_Project_Gate_CAS','实际发布回执身份不符；请重新读取权威','E_GATE')
            return x
    def signature_enabled(self):
        return self.workspace and self.workspace_kind=='flat' and self.workspace_edit_profile=='semantic-edit-v1' and not self.navigation_only and self.historical_pin is None
    def node_definition(self,pin,action,body):
        _require(self.node_signature_enabled(),'仅当前普通稳定节点工作区支持函数积木','E_READONLY')
        _require(action in ('impact','preview','commit'),'无效函数积木操作')
        if action=='commit':_require(self.allow_commit,'本地会话未授权小提交','E_READONLY')
        pin_exact(pin)
        if action=='impact':
            _require(set(body)=={'pin','definition_id'} and isinstance(body['definition_id'],str),'明确函数影响查询字段')
            req={'definition_id':body['definition_id']}
        else:
            fields={'pin','request_json'}|({'preview_token','candidate_sha256'}if action=='commit'else set())
            _require(set(body)==fields and isinstance(body['request_json'],str)and 0<len(body['request_json'].encode())<=65536,'明确有界函数积木请求')
            req=parse_json(body['request_json']);_require(isinstance(req,dict)and req.get('op')in ('add_definition','remove_definition'),'仅实际新增/移除共享函数')
        _require(rawsha(B)==CORE_CLI_SHA,'冻结公开 CLI 已变化','E_ENGINE')
        with tempfile.TemporaryDirectory(prefix='studio-definition-',dir=H)as td:
            w=Path(td)
            def file(name,x):
                p=w/name;p.write_bytes(canonical(x));return str(p)
            cmd=[str(B),'node-definition',action,*self.loc,'--pin',file('pin.json',pin),'--request-file',file('request.json',req)]
            if action=='commit':
                for k in ('preview_token','candidate_sha256'):
                    v=body[k];_require(isinstance(v,str)and len(v)==64 and all(c in '0123456789abcdef'for c in v),'需要完整候选身份','E_PIN')
                cmd+=['--preview-token',body['preview_token'],'--candidate-sha256',body['candidate_sha256']]
            try:proc=subprocess.run(cmd,capture_output=True,timeout=180)
            except subprocess.TimeoutExpired as e:raise LanguageError('E_TIMEOUT','实际函数积木操作超时')from e
            _require(rawsha(B)==CORE_CLI_SHA and len(proc.stdout)<=2*1024*1024,'实际函数积木回执不符','E_ENGINE')
            x=parse_json(proc.stdout)
            if proc.returncode!=0 or not x.get('ok'):raise LanguageError(x.get('code','E_CLI'),x.get('error','实际函数操作拒绝'),x)
            if action=='commit':
                new=x['program'];pin_exact(new);_require(x['previous_program']==pin and new['store_id']==pin['store_id'] and new['revision']==pin['revision']+1 and new['source_sha256']==body['candidate_sha256'] and x['gate']['status']=='tested','实际函数发布身份不符','E_GATE')
            else:_require(x['program']==pin,'实际函数读取/预览身份不符','E_PIN')
            return x
    def node_signature_enabled(self):
        return self.node_view_enabled() and not self.typed_node_enabled() and not self.navigation_only and self.historical_pin is None
    def node_signature_overview(self,pin,body):
        _require(self.node_signature_enabled(),'仅当前普通稳定节点工作区支持签名积木','E_READONLY')
        _require(set(body)=={'pin','definition_id','offset'} and isinstance(body['definition_id'],str) and type(body['offset'])is int and body['offset']>=0,'无效签名调用者查询')
        fid=body['definition_id'];out=self.references(pin,{'pin':pin,'select':fid,'relation':'incoming','offset':body['offset']})['references'];rows=[]
        for r in out['rows']:
            row={'owner':r['owner'],'relation':r['relation'],'port_order':r['port_order'],'target_status':r['target_status'],'arguments':None}
            if r['relation']=='call' and r['target']==fid and r['target_status']=='present_source':
                x=self.query(pin,{'relation':'self','select':r['owner'],'anchor':{'locator':r['locator'],'node_fingerprint':r['node_fingerprint']},'expand':True,'expected_source_sha256':pin['source_sha256'],'max_bytes':65536},False)
                if x['ok']:
                    v=x['query']['rows'][0];n=v.get('source_object')
                    _require(v['locator']==r['locator'] and v['node_fingerprint']==r['node_fingerprint'] and isinstance(n,dict)and n.get('op')=='call' and n.get('target')==fid,'调用者实际源锚不符','E_PIN')
                    _require([a['port']for a in n['args']]==r['port_order'],'调用实参求值顺序不符','E_PIN')
                    row['arguments']=[{'port_id':a['port'],'label':expression_label(a['value'])}for a in n['args']]
                elif x.get('code') not in ('E_RESOURCE','E_BUDGET'):raise LanguageError(x.get('code','E_CLI'),x.get('error','调用者读取拒绝'),x)
            rows.append(row)
        return {'ok':True,'program':pin,'definition_id':fid,'rows':rows,'total':out['total'],'offset':out['offset'],'next_offset':out['next_offset'],'coverage':out['coverage']}
    def record_field_enabled(self):
        return self.workspace and self.workspace_kind=='flat' and self.workspace_edit_profile=='typed-bundle-record-lifecycle-v1'
    def record_field(self,pin,action,body):
        _require(self.record_field_enabled(),'仅明确跨包字段工作区','E_READONLY')
        if action=='list':
            _require(set(body)=={'pin'},'仅当前版本')
            return self.query(pin,{'relation':'bundle-field-producers','max_bytes':65536})
        if action=='view':
            _require(set(body)=={'pin','definition_id'}and isinstance(body['definition_id'],str),'明确生产者')
            f=body['definition_id'];x=self.query(pin,{'relation':'bundle-fields','definition_id':f,'max_bytes':65536});r=self.query(pin,{'relation':'bundle-refs','definition_id':f,'max_bytes':65536})
            return {**x,'calls':r['calls'],'dynamic_sites':r['dynamic'],'closures':r['closures'],'type_refs':r['type_refs']}
        _require(not self.navigation_only and self.historical_pin is None,'历史只读','E_READONLY')
        if action=='draft':
            _require(set(body)=={'pin','design'}and isinstance(body['design'],dict),'明确字段操作')
            return self.query(pin,{'relation':'bundle-field-draft','design':body['design'],'max_bytes':65536})
        _require(action in ('preview','commit'),'明确字段操作')
        if action=='commit':_require(self.allow_commit,'本地会话未授权小提交','E_READONLY')
        fields={'pin','design','draft_sha256','confirmations','constructor_text'}|({'preview_token'}if action=='commit'else set())
        _require(set(body)==fields and isinstance(body['design'],dict)and isinstance(body['confirmations'],list),'明确字段确认')
        design=body['design'];v=None;raw=body['constructor_text']
        if design.get('action')in ('add','type'):
            _require(isinstance(raw,str)and len(raw.encode())<=4096,'明确新字段值','E_PENDING')
            t=design.get('new_type')
            if t=='i64':
                import re
                _require(bool(re.fullmatch(r'-?(0|[1-9][0-9]{0,18})',raw)),'输入精确十进制整数','E_TYPE');z=int(raw);_require(-(1<<63)<=z<(1<<63),'超出i64范围','E_TYPE')
            elif t=='bool':_require(raw in ('true','false'),'输入true或false','E_TYPE');z=raw=='true'
            elif t=='text':z=raw
            elif t=='unit':_require(raw=='unit','明确输入unit','E_TYPE');z=None
            else:raise LanguageError('E_TYPE','普通标量字段类型')
            v={'op':'const','value':z}
        else:_require(raw is None,'删除/重命名不改字段值')
        req={'op':'bundle_field_change_v1','design':design,'draft_sha256':body['draft_sha256'],'confirmations':body['confirmations'],'constructor_value':v}
        p=self.cli('preview',pin,req)['preview']
        if action=='preview':return {'ok':True,'program':pin,'preview_token':p['preview_token'],'change':p['change'],'candidate_source_sha256':p['candidate_source_sha256']}
        _require(p['preview_token']==body['preview_token']and p['preview_token']is not None,'实际预览已失效','E_STALE')
        x=self.cli('commit',pin,req,extra=['--preview-token',body['preview_token']]);new=x['program'];pin_exact(new)
        _require(x['previous_program']==pin and new['store_id']==pin['store_id'] and new['revision']==pin['revision']+1 and new['source_sha256']==p['candidate_source_sha256']and x['gate']['status']=='tested','真实发布身份不同','E_GATE')
        return {'ok':True,'program':new,'previous_program':pin,'gate_case_count':len(x['gate']['cases']),'change':p['change']}
    def port_order_enabled(self):
        return self.workspace and self.workspace_kind=='flat' and self.workspace_edit_profile=='typed-port-edit-v1'
    def port_order(self,pin,action,body):
        _require(self.port_order_enabled(),'仅显式稳定PortID工作区','E_READONLY')
        if action=='view':
            _require(set(body)=={'pin','definition_id'} and isinstance(body['definition_id'],str),'需要明确函数')
            return self.query(pin,{'relation':'port-list','definition_id':body['definition_id'],'include_retired':True,'max_bytes':65536})
        _require(action in ('preview','commit') and not self.navigation_only and self.historical_pin is None,'历史只读','E_READONLY')
        if action=='commit':_require(self.allow_commit,'本地会话未授权小提交','E_READONLY')
        fields={'pin','definition_id','expected_port_registry_sha','order'}|({'preview_token'} if action=='commit' else set())
        _require(set(body)==fields and isinstance(body['definition_id'],str) and isinstance(body['order'],list) and len(body['order'])<=16384,'明确有界显示顺序')
        req={'op':'port_display_reorder_v1','definition_id':body['definition_id'],'expected_port_registry_sha':body['expected_port_registry_sha'],'order':body['order']}
        p=self.cli('preview',pin,req)['preview']
        _require(p['candidate_source_sha256']==pin['source_sha256'] and p['change']['checked_ir_unchanged'] is True,'显示排序不应改变程序或checked IR','E_PIN')
        if action=='preview':
            return {'ok':True,'program':pin,'preview_token':p['preview_token'],'change':p['change']}
        _require(p['preview_token']==body['preview_token'] and p['preview_token'] is not None,'实际预览身份不同','E_STALE')
        x=self.cli('commit',pin,req,extra=['--preview-token',body['preview_token']]);new=x['program'];pin_exact(new)
        _require(x['previous_program']==pin and new['store_id']==pin['store_id'] and new['revision']==pin['revision']+1 and new['source_sha256']==pin['source_sha256'] and new['snapshot_sha256']!=pin['snapshot_sha256'] and x['gate']['status']=='tested','实际显示顺序发布身份不符','E_GATE')
        return {'ok':True,'program':new,'previous_program':pin,'gate_case_count':len(x['gate']['cases']),'change':p['change']}
    def typed_signature_enabled(self):
        return self.workspace and self.workspace_kind=='flat' and self.workspace_edit_profile=='typed-node-edit-v1' and not self.navigation_only and self.historical_pin is None
    def typed_signature_delete(self,pin,action,body):
        _require(self.typed_signature_enabled(),'仅显式typed稳定节点工作区','E_READONLY')
        _require(action in ('draft','preview','commit'),'无效typed签名删除操作')
        if action=='commit':_require(self.allow_commit,'本地会话未授权小提交','E_READONLY')
        fields={'pin','request_json'}|({'preview_token','candidate_sha256'} if action=='commit'else set())
        _require(set(body)==fields and isinstance(body['request_json'],str) and 0<len(body['request_json'].encode())<=65536,'明确有界typed删除请求')
        req=parse_json(body['request_json']);_require(rawsha(B)==CORE_CLI_SHA,'冻结公开CLI已变化','E_ENGINE')
        with tempfile.TemporaryDirectory(prefix='studio-typed-delete-',dir=H)as tmp:
            w=Path(tmp)
            def file(n,v):
                p=w/n;p.write_bytes(canonical(v));return str(p)
            cmd=[str(B),'typed-signature-delete',action,*self.loc,'--pin',file('pin.json',pin),'--request-file',file('request.json',req)]
            if action=='commit':
                for k in ('preview_token','candidate_sha256'):
                    v=body[k];_require(isinstance(v,str)and len(v)==64 and all(c in '0123456789abcdef'for c in v),'需要完整已检查候选身份','E_PIN')
                cmd+=['--preview-token',body['preview_token'],'--candidate-sha256',body['candidate_sha256']]
            try:r=subprocess.run(cmd,capture_output=True,timeout=180)
            except subprocess.TimeoutExpired as e:raise LanguageError('E_TIMEOUT','真实typed签名删除CLI超时')from e
            _require(rawsha(B)==CORE_CLI_SHA and len(r.stdout)<=2*1024*1024,'真实CLI回执不符','E_ENGINE')
            x=parse_json(r.stdout)
            if r.returncode!=0 or not x.get('ok'):raise LanguageError(x.get('code','E_CLI'),x.get('error','真实typed签名删除拒绝'),x)
            if action=='commit':
                new=x['program'];pin_exact(new)
                _require(x['previous_program']==pin and new['store_id']==pin['store_id'] and new['revision']==pin['revision']+1 and new['source_sha256']==body['candidate_sha256'] and x['gate']['status']=='tested','实际发布身份不符','E_GATE')
                return {'ok':True,'program':new,'previous_program':pin,'change':x['signature_change'],'gate_case_count':len(x['gate']['cases'])}
            _require(x['program']==pin,'实际ProgramPin不符','E_PIN')
            if action=='draft':
                _require(digest(x['draft'])==x['draft_sha256'],'真实草案身份不符','E_PIN')
                d=x['draft'];sites=[]
                for a in d['sites']:
                    q={k:v for k,v in a.items()if k!='removed_argument_value'};q['removed_argument_label']=safe_text(a['removed_argument_value']);sites.append(q)
                return {'ok':True,'program':pin,'draft_sha256':x['draft_sha256'],'sites':sites,'body_references':d['body_references'],'removed_type':d['removed_type']}
            p=x['preview'];return {'ok':True,'program':pin,'preview':{k:p[k]for k in ('preview_token','candidate_source_sha256','change','approval_impact','status')}}
    def typed_signature(self,pin,action,body):
        _require(self.typed_signature_enabled(),'仅显式typed稳定节点工作区','E_READONLY')
        if action=='view':
            from studio_typed_signature import view
            return view(self,pin,body,_require,digest,safe_text)
        _require(action in ('draft','preview','commit'),'无效typed签名操作')
        if action=='commit':_require(self.allow_commit,'本地会话未授权小提交','E_READONLY')
        fields={'pin','request_json'}|({'preview_token','candidate_sha256'} if action=='commit' else set())
        _require(set(body)==fields and isinstance(body['request_json'],str) and 0<len(body['request_json'].encode())<=65536,'明确有界typed签名请求')
        req=parse_json(body['request_json'])
        _require(rawsha(B)==CORE_CLI_SHA,'冻结公开CLI已变化','E_ENGINE')
        with tempfile.TemporaryDirectory(prefix='studio-typed-signature-',dir=H)as tmp:
            w=Path(tmp)
            def file(n,v):
                p=w/n;p.write_bytes(canonical(v));return str(p)
            cmd=[str(B),'typed-signature',action,*self.loc,'--pin',file('pin.json',pin),'--request-file',file('request.json',req)]
            if action=='commit':
                for k in ('preview_token','candidate_sha256'):
                    v=body[k];_require(isinstance(v,str)and len(v)==64 and all(c in '0123456789abcdef'for c in v),'需要完整已检查候选身份','E_PIN')
                cmd+=['--preview-token',body['preview_token'],'--candidate-sha256',body['candidate_sha256']]
            try:r=subprocess.run(cmd,capture_output=True,timeout=180)
            except subprocess.TimeoutExpired as e:raise LanguageError('E_TIMEOUT','真实typed签名CLI超时')from e
            _require(rawsha(B)==CORE_CLI_SHA and len(r.stdout)<=2*1024*1024,'真实CLI回执不符','E_ENGINE')
            x=parse_json(r.stdout)
            if r.returncode!=0 or not x.get('ok'):raise LanguageError(x.get('code','E_CLI'),x.get('error','真实typed签名拒绝'),x)
            if action=='commit':
                new=x['program'];pin_exact(new)
                _require(x['previous_program']==pin and new['store_id']==pin['store_id'] and new['revision']==pin['revision']+1 and new['source_sha256']==body['candidate_sha256'] and x['gate']['status']=='tested','实际发布身份不符','E_GATE')
                return {'ok':True,'program':new,'previous_program':pin,'change':x['signature_change'],'gate_case_count':len(x['gate']['cases'])}
            _require(x['program']==pin,'实际ProgramPin不符','E_PIN')
            if action=='draft':
                _require(digest(x['draft'])==x['draft_sha256'],'草案身份不符','E_PIN')
                # Old argument expressions remain server source, not UI data.
                d=x['draft'];sites=[{k:v for k,v in q.items()if k!='argument_nodes'}|{'leaf_ports':[p for p,a in q['argument_nodes'].items()if a['value']['op']in ('ref','const')]}for q in d['sites']]
                return {'ok':True,'program':pin,'draft_sha256':x['draft_sha256'],'sites':sites}
            p=x['preview'];return {'ok':True,'program':pin,'preview':{k:p[k]for k in ('preview_token','candidate_source_sha256','change','approval_impact','status')}}
    def signature(self,pin,action,body):
        # Same pinned V29 command; no server-held candidate or alternate planner.
        node_mode=self.node_signature_enabled()
        _require(self.signature_enabled() or node_mode,'此会话未启用普通语义或稳定节点工作区签名草案','E_READONLY')
        _require(action in ('draft','preview','commit'),'无效签名操作')
        if action=='commit':_require(self.allow_commit,'本地会话未授权小提交','E_READONLY')
        pin_exact(pin)
        def decode(raw,limit=65536):
            _require(isinstance(raw,str) and 0<len(raw.encode())<=limit,'需要明确有界原始JSON','E_RESOURCE')
            return parse_json(raw)
        if action=='draft':
            _require(set(body)=={'pin','request'} and isinstance(body['request'],dict),'无效签名草案请求')
            r=copy.deepcopy(body['request'])
            fields={'definition_id','expected_definition_sha','port_id','type_json','display_order','body_edit'}
            _require(set(r) in (fields,fields|{'derivation_json'}),'签名草案字段无效')
            if 'derivation_json'in r:r['derivation']=decode(r.pop('derivation_json'),16384)
            r['type']=decode(r.pop('type_json'),4096)
            if r['body_edit'] is not None:
                e=r['body_edit'];_require(isinstance(e,dict) and set(e)==({ 'node_id'if node_mode else'relative_path','old_node_sha','value_json'}),'精确本体表达式字段无效');e['value']=decode(e.pop('value_json'))
        else:
            fields={'pin','draft_json','draft_sha256','bindings'}|({'preview_token','candidate_sha256'} if action=='commit' else set())
            _require(set(body)==fields and isinstance(body['bindings'],list) and len(body['bindings'])<=256,'无效签名绑定请求')
            d=decode(body['draft_json'],MAX_BODY)
            _require(isinstance(d,dict) and d.get('program')==pin and digest(d)==body['draft_sha256'],'签名草案身份不符','E_PIN')
            rows=[]
            for row in body['bindings']:
                _require(isinstance(row,dict) and set(row)==({'site_id','call_node_id','old_node_sha','value_json'} if node_mode else {'site_id','owner','relative_path','old_node_sha','value_json'}),'精确调用绑定字段无效')
                q=dict(row);q['value']=decode(q.pop('value_json'));rows.append(q)
            bindings={'schema':'bind.node-signature-bindings-v1'if node_mode else'bind.signature-bindings-v1','draft_sha256':body['draft_sha256'],'bindings':rows}
        _require(rawsha(B)==CORE_CLI_SHA,'冻结公开 CLI 已变化','E_ENGINE')
        with tempfile.TemporaryDirectory(prefix='studio-signature-',dir=H) as tmp:
            w=Path(tmp)
            def file(name,x):
                p=w/name;p.write_bytes(canonical(x));return str(p)
            cmd=[str(B),'signature',action,*self.loc,'--pin',file('pin.json',pin)]
            if action=='draft':cmd+=['--request-file',file('request.json',r)]
            else:
                cmd+=['--draft',file('draft.json',d),'--expect-draft-sha256',body['draft_sha256'],'--bindings',file('bindings.json',bindings)]
                if action=='commit':
                    for k in ('preview_token','candidate_sha256'):
                        v=body[k];_require(isinstance(v,str)and len(v)==64 and all(c in '0123456789abcdef'for c in v),'需要完整已检查候选身份','E_PIN')
                    cmd+=['--preview-token',body['preview_token'],'--candidate-sha256',body['candidate_sha256']]
            try:proc=subprocess.run(cmd,capture_output=True,timeout=180)
            except subprocess.TimeoutExpired as e:raise LanguageError('E_TIMEOUT','真实签名 CLI 操作超时；请重新读取当前权威')from e
            _require(rawsha(B)==CORE_CLI_SHA and len(proc.stdout)<=2*1024*1024,'实际签名 CLI 输出或身份不符','E_ENGINE')
            x=parse_json(proc.stdout)
            if proc.returncode!=0 or not x.get('ok'):raise LanguageError(x.get('code','E_CLI'),x.get('error','实际签名操作拒绝'),x)
            if action=='commit':
                new=x['program'];pin_exact(new)
                _require(x['previous_program']==pin and new['store_id']==pin['store_id'] and new['revision']==pin['revision']+1 and new['source_sha256']==body['candidate_sha256'] and x['gate']['status']=='tested','实际发布回执身份不符；请重新读取权威','E_GATE')
            else:_require(x['program']==pin,'实际签名 ProgramPin 不符','E_PIN')
            if action=='draft':
                _require(digest(x['draft'])==x['draft_sha256'],'实际草案身份不符','E_PIN')
                # Opaque exact JSON avoids loss of i64 precision in browser.
                x['draft_json']=canonical(x['draft']).decode()
                if node_mode:
                    p=x['draft']['planner_draft'];sites={v['site_id']:v for v in x['draft']['sites']}
                    _require(set(sites)=={v['site_id']for v in p['sites']},'实际节点草案/调用身份不符','E_PIN')
                    x['site_cards']=[{**{k:v[k]for k in ('site_id','owner','old_node_sha','old_evaluation_order','new_slot')},'call_node_id':sites[v['site_id']]['call_node_id'],'arguments':[edge_view(e)for e in v['old_edges']]}for v in p['sites']]
                else:x['site_edge_json']={v['site_id']:safe_text(v['old_edges']) for v in x['draft']['sites']}
            elif action=='commit':x['publication_json']=safe_text({'program':x['program'],'signature_change':x['signature_change'],'gate':x['gate']})
            elif action=='preview':
                _require(x['draft_sha256']==body['draft_sha256'],'实际草案身份不符','E_PIN')
                x['preview_json']=safe_text(x['preview']) if x.get('preview') is not None else None
            return x
    def definition_notes(self,pin,fid):
        return self.notes(pin,'list',{'pin':pin,'definition':fid,'offset':0,'notes_pin':None,'include_deleted':False}) if self.notes_enabled else None
    def flow(self,pin,select=None):
        if self.navigation_only:
            # Explicitly do not materialize/link/compile the checked program.
            # Source-only navigation is not a verified execution-flow view.
            return {'ok':False,'program':pin,'code':'E_PENDING','flow_status':'source_navigation_only','message':'仅源关系导航：未请求生成检查流或轨迹；原源查询所需的校验照常。'}
        req={'relation':'flow','max_bytes':65536}
        if select is not None:req['select']=select
        ext=[]
        if self.args.checked_evidence:ext+=['--checked-evidence',str(self.args.checked_evidence.resolve())]
        x=self.cli('query',pin,req,[*ext,*self.overlays],False)
        if not x['ok'] and self.overlays:
            # Preserve independent evidence mismatch explicitly. Never attach
            # an old trace to live head; source and checked flow can still be read.
            why={'code':x.get('code'),'error':x.get('error')};x=self.cli('query',pin,req,ext,False);x['overlay_warning']=why
        return x
    def target(self,pin,flow):
        if not self.args.target_report:return {'status':'not_supplied','message':'未选择独立目标报告；实现图不替代业务目标。'}
        p=self.args.target_report;_require(rawsha(p)==self.args.target_sha256,'目标报告字节变化','E_PIN');x=read_json(p)
        _require(rawsha(p)==self.args.target_sha256,'目标报告字节变化','E_PIN')
        _require(x.get('schema')=='bind.target-flow-report-v1','独立目标报告格式不支持','E_SCHEMA')
        if self.goal_store:
            gh=self.goal_head()['head']
            if x.get('target',{}).get('sha256')!=gh.get('approved_sha256'):
                return {'status':'different_or_unknown_goal','message':'对齐报告属于不同独立目标修订；当前目标对应未知。','report_sha256':self.args.target_sha256}
        if not flow.get('ok') or x.get('program')!=pin or x.get('checked_ir_sha256')!=flow['query']['checked']['checked_ir_sha256']:
            return {'status':'different_or_unknown_program','message':'目标报告对应另一程序/未知 checked IR；不作为当前版本验证。','report_sha256':self.args.target_sha256}
        return {'status':'pinned_external_target_report_not_rerun','target':x['target'],'overall_alignment_status':x['overall_alignment_status'],'observation_counts':x['observation_counts'],'structure_status':x['structure_status'],
            'roles':x['roles'][:64],'edges':x['target_role_edges'][:128],'roles_omitted':max(0,len(x['roles'])-64),'edges_omitted':max(0,len(x['target_role_edges'])-128),'trace_mapping':x['actual_trace_mapping'],'report_sha256':self.args.target_sha256,'scope':x['scope'],'observation_scope':x.get('observation_scope')}
    def navigation(self,pin=None,offset=0):
        req={'relation':'contains','max_bytes':65536,'limit':100,'offset':offset}
        if offset: _require(pin is not None,'分页必须固定版本','E_PIN');req['expected_source_sha256']=pin['source_sha256']
        x=self.query(pin,req);return {'ok':True,'program':x['program'],'rows':x['query']['rows'],'next_offset':x['query']['next_offset'],'total':x['query']['total']}
    def shared_role_enabled(self):
        return self.workspace and self.workspace_kind=='flat' and self.workspace_edit_profile=='shared-role-lifecycle-v1'
    def shared_role_session(self):
        # This explicit source profile has its own authoritative type query.
        # Do not pass nominal role objects through the older structural graph
        # navigation or fabricate checked flow. Existing session controls same.
        x=self.cli('check',self.historical_pin);p=x['program'];pin_exact(p)
        return {'ok':True,'program':p,'navigation':{'ok':True,'program':p,'rows':[],'next_offset':None,'total':0},'flow':{'ok':False,'message':'共享角色类型视图，不生成旧结构流程图'},'entry':None,'target':{'status':'not_requested','message':'此视图仅共享角色字段；旧独立批准用例在小提交时实际执行'},'workspace':True,'workspace_kind':'flat','workspace_edit_profile':self.workspace_edit_profile,'allow_commit':self.allow_commit,'goal':None,'allow_goal_edit':False,'navigation_only':self.navigation_only,'historical':self.historical_pin is not None,'compare_pins':[],'frame_condition_view':None,'notes_enabled':False,'allow_note_edit':False,'signature_draft_enabled':False,'node_signature_draft_enabled':False,'node_builder_enabled':False,'node_view_enabled':False,'typed_signature_enabled':False,'port_order_enabled':False,'typed_node_enabled':False,'node_edit_enabled':False,'text_view_enabled':False,'text_edit_enabled':False,'allow_run':False,'branch_witness_enabled':False,'typed_pattern_enabled':False,'run_fixed_budget':True,'shared_role_enabled':True}
    def shared_role(self,pin,action,body):
        _require(self.shared_role_enabled(),'仅唯一共享角色字段工作区','E_READONLY')
        if action=='list':
            _require(set(body)=={'pin'},'明确当前版本');return self.query(pin,{'relation':'shared-role-list'})
        if action=='view':
            _require(set(body)=={'pin','role_id'}and isinstance(body['role_id'],str),'明确角色ID')
            return self.query(pin,{'relation':'role-record','role_id':body['role_id'],'max_bytes':65536})
        _require(not self.navigation_only and self.historical_pin is None,'历史只读','E_READONLY')
        if action=='draft':
            _require(set(body)=={'pin','design'}and isinstance(body['design'],dict),'明确字段操作');return self.query(pin,{'relation':'shared-role-draft','design':body['design'],'max_bytes':65536})
        _require(action in ('preview','commit'),'明确操作')
        if action=='commit':_require(self.allow_commit,'本地未授权小提交','E_READONLY')
        fields={'pin','design','draft_sha256','constructors','accesses'}|({'preview_token'}if action=='commit'else set())
        _require(set(body)==fields and isinstance(body['design'],dict)and isinstance(body['constructors'],list)and isinstance(body['accesses'],list),'明确全部迁移选择')
        design=body['design'];cs=[]
        for row in body['constructors']:
            a=design.get('action');keys={'definition_id','path','old_node_sha','handling'}|({'value_text'}if a in ('add','type')else set())
            _require(isinstance(row,dict)and set(row)==keys,'明确构造者输入')
            x={k:v for k,v in row.items()if k!='value_text'}
            if a in ('add','type'):
                raw=row['value_text'];_require(isinstance(raw,str)and len(raw.encode())<=4096,'明确每个构造者的新值','E_PENDING');t=design.get('type')
                if t=='i64':
                    import re
                    _require(bool(re.fullmatch(r'-?(0|[1-9][0-9]{0,18})',raw)),'需要精确整数','E_TYPE');z=int(raw);_require(-(1<<63)<=z<(1<<63),'超出i64','E_TYPE')
                elif t=='text':z=raw
                elif t=='bool':_require(raw in ('true','false'),'明确true/false','E_TYPE');z=raw=='true'
                elif t=='unit':_require(raw=='unit','明确unit','E_TYPE');z=None
                else:raise LanguageError('E_SCOPE','此最小表单只支持普通标量值；复杂值通过明确CLI绑定')
                x['value']={'op':'const','value':z}
            cs.append(x)
        req={'op':'shared_role_field_change_v1','design':design,'draft_sha256':body['draft_sha256'],'constructors':cs,'accesses':body['accesses']}
        p=self.cli('preview',pin,req)['preview']
        if action=='preview':return {'ok':True,'program':pin,'preview_token':p['preview_token'],'change':p['change'],'candidate_source_sha256':p['candidate_source_sha256']}
        _require(p['preview_token']==body['preview_token']and p['preview_token']is not None,'预览已失效','E_STALE')
        x=self.cli('commit',pin,req,extra=['--preview-token',body['preview_token']]);new=x['program'];pin_exact(new)
        _require(x['previous_program']==pin and new['store_id']==pin['store_id'] and new['revision']==pin['revision']+1 and new['source_sha256']==p['candidate_source_sha256'] and x['gate']['status']=='tested','真实小提交身份不符','E_GATE')
        return {'ok':True,'program':new,'previous_program':pin,'gate_case_count':len(x['gate']['cases']),'change':p['change']}
    def session(self):
        if self.standard_workbench.enabled():
            x=self.standard_workbench.session();x['standard_goal_ui']=self.standard_goal_ui.enabled();return x
        if self.shared_role_enabled():return self.shared_role_session()
        nav=self.navigation(self.historical_pin);pin=nav['program'];flow=self.flow(pin)
        entry=self.symbolic_entry if (self.symbolic_bundle_mode or self.approved_catalog_mode) else flow.get('query',{}).get('checked',{}).get('scope_root_def_id')
        if entry is None and not self.navigation_only and (not self.workspace or self.workspace_kind=='flat'):
            cr=self.cli('check',pin,fail=False)
            if cr.get('ok'):entry=cr['core'].get('entry')
        goal=self.goal_head()if self.goal_store else None
        self.frame_last=self.frame_state(pin,goal)
        result={'ok':True,'program':pin,'navigation':nav,'flow':flow,'entry':entry,'target':self.target(pin,flow),'workspace':self.workspace,'workspace_kind':self.workspace_kind,'workspace_edit_profile':self.workspace_edit_profile,'allow_commit':self.allow_commit,'goal':goal,'allow_goal_edit':self.allow_goal_edit,'navigation_only':self.navigation_only,'historical':self.historical_pin is not None,'compare_pins':self.compare_pins,'frame_condition_view':self.frame_last,'notes_enabled':self.notes_enabled,'allow_note_edit':self.allow_note_edit,'signature_draft_enabled':self.signature_enabled(),'node_signature_draft_enabled':self.node_signature_enabled(),'node_builder_enabled':self.node_signature_enabled(),'node_view_enabled':self.node_view_enabled(),'typed_signature_enabled':self.typed_signature_enabled(),'port_order_enabled':self.port_order_enabled(),'record_field_enabled':self.record_field_enabled(),'typed_node_enabled':self.typed_node_enabled(),'node_edit_enabled':self.node_view_enabled() and not self.navigation_only and self.historical_pin is None,'text_view_enabled':self.text_view_enabled(pin),'text_edit_enabled':self.text_view_enabled(pin) and self.signature_enabled(),'allow_run':self.allow_run and not self.navigation_only,'branch_witness_enabled':self.branch_witness_enabled(),'typed_pattern_enabled':self.typed_pattern_enabled(),'symbolic_bundle_enabled':self.symbolic_bundle_enabled(),'symbolic_bundle_mode':self.symbolic_bundle_mode,'approved_catalog_mode':self.approved_catalog_mode,'approved_catalog_enabled':self.approved_catalog_enabled(),'run_fixed_budget':self.workspace and self.workspace_kind=='flat'}
        if self.repair_workbench is not None:
            result.update(repair_workbench_enabled=self.repair_workbench.enabled(),repair_workbench_mode='threshold' if self.workspace_edit_profile=='typed-bundle-node-edit-v1'else'structural',allow_run=False,allow_commit=False,allow_goal_edit=False,node_edit_enabled=False,signature_draft_enabled=False,node_signature_draft_enabled=False,node_builder_enabled=False,typed_signature_enabled=False,port_order_enabled=False,record_field_enabled=False,text_edit_enabled=False,branch_witness_enabled=False,typed_pattern_enabled=False)
        if self.evidence_workbench is not None and self.evidence_workbench.active():result['evidence_workbench']=self.evidence_workbench.session(pin,goal,self.frame_last)
        return result
    def definition(self,pin,fid):
        _require(isinstance(fid,str) and 0<len(fid)<=512,'稳定定义 ID 无效')
        x=self.cli('read',pin,extra=['--id',fid,'--max-bytes','65536'],fail=False)
        if not x['ok']:
            if x.get('code')!='E_RESOURCE':raise LanguageError(x.get('code','E_SCOPE'),x.get('error','实际定义读取拒绝'),x)
            # A large definition remains navigable by compact semantic nodes,
            # not by reconstituting the entire hidden body from a summary.
            x=self.query(pin,{'relation':'self','select':fid,'max_bytes':8192})
        rows=x['query']['rows'];_require(len(rows)==1 and rows[0]['id']==fid,'源定义无法展开','E_SCOPE');row=rows[0];flow=self.flow(pin,fid)
        outgoing=self.query(pin,{'relation':'outgoing','select':fid,'limit':100,'max_bytes':65536},False);references=outgoing.get('query',{}).get('rows',[])
        if row.get('kind')!='definition':
            return {'ok':True,'program':pin,'definition':{k:v for k,v in row.items() if k!='source_object'},'display':None,'flow':flow,'outgoing':outgoing,'message':'此对象是导入；不虚构执行体。','constraints':None,'notes':self.definition_notes(pin,fid)}
        if 'source_object'in row:
            display=body_projection(row,references,flow.get('query') if flow['ok'] else None)
            if self.workspace_kind=='flat' and self.workspace_edit_profile not in ('semantic-edit-v1','composed-semantic-edit-v1','node-edit-v1','typed-node-edit-v1','typed-port-edit-v1','typed-bundle-record-lifecycle-v1'):display['editable_expressions']=editable_expressions(row['source_object'])
        else:
            display={'blocks':[],'ports':[{'id':p['id'],'display':name(p['id']),'type':typ(p['type'])}for p in row.get('ports',[])],'returns':typ(row.get('returns')),'source_json':'完整定义显示超过上限，使用逐位置准确展开。','coverage':{'display_omitted':True,'unknown_display_operations':None,'display_only':True}}
        if self.port_order_enabled():
            # Human function declaration display follows authority PortRegistry,
            # call edge projections retain their evaluation order.
            order=self.query(pin,{'relation':'port-display','definition_id':fid,'max_bytes':65536})
            old={p['id']:p for p in display['ports']};_require(set(old)=={p['name']for p in order['ports']},'显示端口与实际定义不一致','E_PIN')
            display['ports']=[{**old[p['name']],'port_identity':p['port_identity'],'display_index':p['display_index']}for p in order['ports']]
        display['semantic_positions']=self.position_index(pin,fid,row['origin']['path'],0)
        if not self.navigation_only:
            incoming=self.query(pin,{'relation':'incoming','select':fid,'limit':100,'max_bytes':65536},False);display['incoming_calls']=incoming.get('query',{})
        else:display['incoming_calls']={'status':'lazy_paged_source_relation'}
        constraints=x['query'].get('constraint_relations')
        return {'ok':True,'program':pin,'definition':{k:v for k,v in row.items() if k!='source_object'},'display':display,'flow':flow,'outgoing':{'next_offset':outgoing.get('query',{}).get('next_offset'),'total':outgoing.get('query',{}).get('total'),'ok':outgoing.get('ok')},'constraints':constraints,'constraint_grade':'flat_checked_approval_scope' if self.workspace_kind=='flat' else 'source_relations_from_checked_read' if constraints is not None else 'workspace_policy_separate' if self.workspace else 'no_declared_constraints_or_unsupported','notes':self.definition_notes(pin,fid)}
    def changes(self,pin,body):
        _require(bool(self.compare_pins),'本机会话尚未选择历史比较范围','E_READONLY')
        _require(set(body)=={'pin','section','offset','select'},'版本比较字段无效')
        req={'relation':'changes','base':self.compare_pins[0],'via':self.compare_pins[1:],'section':body['section'],'offset':body['offset'],'limit':12,'max_bytes':65536,'expected_source_sha256':pin['source_sha256']}
        if body['select'] is not None:req['select']=body['select']
        x=self.query(pin,req);q=x['query']
        _require(q['relation']=='changes' and canonical(q['base'])==canonical(self.compare_pins[0]) and canonical(q['via'])==canonical(self.compare_pins[1:]) and canonical(q['target'])==canonical(pin),'版本比较回执身份不符','E_PIN')
        return x
    def references(self,pin,body):
        _require(set(body)=={'pin','select','relation','offset'},'引用分页字段无效')
        fid=body['select'];relation=body['relation'];offset=body['offset']
        _require(isinstance(fid,str) and 0<len(fid)<=512 and relation in ('incoming','outgoing') and type(offset)is int and offset>=0,'引用分页无效')
        # No traversal here: the existing single-source public relation
        # query gives precise ownership, ordered ports, digests and coverage.
        x=self.query(pin,{'relation':relation,'select':fid,'offset':offset,'limit':12,'max_bytes':32768,'expected_source_sha256':pin['source_sha256']})
        q=x['query']
        _require(q['select']==fid and q['relation']==relation and q['source_sha256']==pin['source_sha256'] and q['offset']==offset,'引用回执不匹配','E_PIN')
        return {'ok':True,'program':pin,'references':{k:q[k]for k in ('select','relation','coverage','rows','offset','total','next_offset')}}
    def delta(self,pin,b,commit=False):
        _require(not self.navigation_only and self.historical_pin is None,'当前会话仅源导航或历史只读','E_READONLY')
        if 'semantic_delta_json'in b:return self.general_delta(pin,b,commit)
        if self.workspace_kind=='flat':return self.expression_delta(pin,b,commit)
        _require(self.workspace,'普通文件只读；仅已有批准工作区支持受控预览','E_READONLY')
        fields={'pin','definition_id','fingerprint','port_id','type_from','default_json'}|({'preview_token'}if commit else set())
        _require(set(b)==fields,'修改请求字段不正确')
        if commit:_require(self.allow_commit,'本地会话未授权提交','E_READONLY')
        fid=b['definition_id'];_require(all(isinstance(b[k],str) and 0<len(b[k])<=512 for k in ['definition_id','fingerprint','port_id','type_from']),'端口/定义身份无效')
        _require(isinstance(b['default_json'],str) and 0<len(b['default_json'].encode())<=32768,'需要明确有界的缺省 JSON 值')
        # Re-read current exact authoritative object. Use exact supplied
        # fingerprint, not the rendered body or Chinese text.
        x=self.cli('read',pin,extra=['--id',fid,'--max-bytes','65536']);row=x['query']['rows'][0]
        _require(row['fingerprint']==b['fingerprint'],'共享定义已变化，重新读取','E_STALE')
        _require(b['type_from'] in [p['id']for p in row['ports']],'类型来源端口不存在','E_NOT_FOUND')
        req={'schema':'bind-compact-delta-v1','base':{k:pin[k]for k in ('store_id','revision','snapshot_sha256','source_sha256')},'target_fingerprint':b['fingerprint'],'scope':'all_direct_calls','edit':{'operation':'add','definition_id':fid,'port_id':b['port_id'],'type_from':b['type_from'],'default_literal':parse_json(b['default_json'])}}
        result=self.cli('commit' if commit else 'preview',pin,req,extra=['--preview-token',b['preview_token']] if commit else [])
        # Browser Number cannot preserve every i64. Retain the exact JSON
        # lexemes for the human preview; the delta uses original raw input.
        if 'preview' in result:result['preview_json']=safe_text(result['preview'])
        return result

    def position_index(self,pin,fid,prefix,offset):
        # Existing exact public query API serves both AI and Studio. Only
        # compact identities here; exact selected node is separately expanded.
        x=self.query(pin,{'relation':'contains','select':fid,'offset':offset,'limit':48,'max_bytes':65536,'expected_source_sha256':pin['source_sha256']},False)
        if not x.get('ok'):return {'rows':[],'offset':offset,'total':None,'next_offset':None,'status':'unsupported_semantic_positions','reason':x.get('error'),'scope':'actual public query rejected; no guessed traversal'}
        q=x['query'];rows=[]
        for r in q['rows']:
            loc=r['locator'];_require(loc[:len(prefix)]==prefix and r['owner']==fid,'实际语义位置/定义身份不符','E_PIN')
            rows.append({'relative_path':loc[len(prefix):],'locator':loc,'kind':r['kind'],'op':r.get('op')or r['kind'],'port':r.get('port'),'node_sha':r['node_fingerprint'],'target':r.get('target'),'scope':'exact_source_compact_query'})
        return {'rows':rows,'offset':offset,'total':q['total'],'next_offset':q['next_offset'],'status':'exact_revision_semantic_positions','scope':'existing relation contains; DefID+revision path+node digest, not persistent OpID'}
    def positions(self,pin,fid,offset):
        _require(isinstance(fid,str)and type(offset)is int and offset>=0,'语义节点分页无效')
        x=self.query(pin,{'relation':'self','select':fid,'max_bytes':8192});row=x['query']['rows'][0]
        _require(row.get('kind')=='definition','无法展开定义','E_SCOPE')
        return {'ok':True,'program':pin,'definition_id':fid,'definition_fingerprint':row['fingerprint'],'positions':self.position_index(pin,fid,row['origin']['path'],offset)}
    def position(self,pin,body):
        _require(set(body)=={'pin','definition_id','locator','node_sha'},'精确语义位置请求字段不正确')
        fid=body['definition_id'];loc=body['locator'];fp=body['node_sha'];_require(isinstance(fid,str)and isinstance(loc,list)and isinstance(fp,str),'语义位置身份无效')
        own=self.query(pin,{'relation':'self','select':fid,'max_bytes':8192})['query']['rows'][0];prefix=own['origin']['path']
        req={'relation':'self','select':fid,'anchor':{'locator':loc,'node_fingerprint':fp},'expand':True,'expected_source_sha256':pin['source_sha256'],'max_bytes':65536}
        x=self.query(pin,req,False);omitted=False
        if not x['ok'] and x.get('code')=='E_RESOURCE':req['expand']=False;x=self.query(pin,req);omitted=True
        elif not x['ok']:raise LanguageError(x.get('code','E_SCOPE'),x.get('error','精确语义位置拒绝'),x)
        r=x['query']['rows'][0];_require(r['locator']==loc and r['node_fingerprint']==fp and loc[:len(prefix)]==prefix,'实际定位回执不符','E_PIN')
        n=r.get('source_object');out={'relative_path':loc[len(prefix):],'locator':loc,'kind':r['kind'],'node_sha':fp,'op':n.get('op')if isinstance(n,dict)else None,'node_json':safe_text(n)if 'source_object'in r else None,'node_json_omitted':omitted}
        if isinstance(n,dict)and n.get('op')=='bind' and isinstance(n.get('target'),str) and n.get('value') is not None:out['local_reference']=n['target']
        if isinstance(n,dict)and n.get('op')=='call':
            target=n['target']
            if self.workspace_edit_profile=='bundle-semantic-v1':
                # Own source origin is verified by the existing exact query;
                # route by stable package coordinate, never by short name.
                o=own['origin'];target=(o['package']+'@'+o['version']+'::'+target)if isinstance(target,str)else target['package']+'@'+target['version']+'::'+target['def']
            if self.workspace_edit_profile=='bundle-semantic-v1':out['raw_target']=n['target']
            out.update(target=target,call_ports=[{'id':a['port'],'value_json':safe_text(a['value'])}for a in n['args']])
        return {'ok':True,'program':pin,'definition_id':fid,'position':out}
    def general_delta(self,pin,b,commit=False):
        fields={'pin','semantic_delta_json'}|({'preview_token'}if commit else set())
        _require(set(b)==fields,'普通语义编辑字段不正确')
        _require(self.workspace,'普通文件只读；仅已有工作区可预览','E_READONLY')
        if commit:_require(self.allow_commit,'本地会话未授权提交','E_READONLY')
        raw=b['semantic_delta_json'];_require(isinstance(raw,str)and 0<len(raw.encode('utf8'))<=MAX_BODY//2,'语义编辑请求超出本机会话上限')
        req=parse_json(raw);_require(isinstance(req,dict),'普通语义编辑需要对象')
        if self.workspace_edit_profile in ('semantic-edit-v1','composed-semantic-edit-v1','bundle-semantic-v1'):
            allowed={'replace_expr','add_definition','remove_definition','add_port','remove_port','retype_port','bind_call_port','redirect_call','semantic_batch'}
        elif self.workspace_kind=='relationship':
            allowed={'add_port','remove_port','retype_port','remove_definition','replace_primitive','extract_comparison'}
            if self.workspace_edit_profile=='bundle-expr-v1':allowed.add('replace_expr')
        else:allowed=set()
        _require(req.get('op')in allowed,'当前权威没有此编辑语义；不猜测或绕过gate','E_PENDING')
        # Whole request user supplied through ordinary public preview/commit,
        # exact revision pin and old node/definition guards checked by Project.
        result=self.cli('commit'if commit else'preview',pin,req,extra=['--preview-token',b['preview_token']]if commit else[])
        if 'preview'in result:result['preview_json']=safe_text(result['preview'])
        return result
    def expression_delta(self,pin,b,commit=False):
        fields={'pin','definition_id','relative_path','old_node_sha','edit'}|({'preview_token'}if commit else set())
        _require(set(b)==fields,'表达式编辑字段不正确')
        if commit:_require(self.allow_commit,'本地会话未授权提交','E_READONLY')
        fid=b['definition_id'];path=b['relative_path'];_require(isinstance(fid,str) and isinstance(path,list) and len(path)<=64,'定义/表达式定位无效')
        x=self.cli('read',pin,extra=['--id',fid,'--max-bytes','65536']);row=x['query']['rows'][0]
        actual=next((n for p,k,n in semantic_nodes(row['source_object'])if k=='expr' and list(p)==path),None)
        _require(actual is not None and digest(actual)==b['old_node_sha'],'当前表达式已变化或不属于可编辑源','E_STALE')
        _require(actual.get('op')=='prim' and actual.get('name') in EDIT_PRIMITIVES and len(actual.get('args',[]))==2,'不支持此图形表达式编辑','E_PENDING')
        edit=b['edit'];_require(isinstance(edit,dict),'编辑动作需要对象');v=copy.deepcopy(actual)
        if edit=={'action':'swap_operands'}:v['args'].reverse()
        else:
            _require(set(edit)=={'action','name'}and edit['action']=='set_primitive'and edit['name']in EDIT_PRIMITIVES,'未知图形编辑动作')
            v['name']=edit['name']
        _require(digest(v)!=digest(actual),'未修改表达式','E_EDIT')
        req={'op':'replace_expr','definition_id':fid,'relative_path':path,'old_node_sha':digest(actual),'value':v}
        result=self.cli('commit'if commit else'preview',pin,req,extra=['--preview-token',b['preview_token']]if commit else[])
        if 'preview'in result:result['preview_json']=safe_text(result['preview'])
        return result
    def goal_call(self,op,extra=(),payloads=(),fail=True):
        _require(self.goal_store is not None,'本机未选择独立目标库','E_PENDING')
        _require(op in ('view','frame-check','draft','bind'),'Studio只允许目标阅读、存档观测核验和草案编辑，不能批准','E_READONLY')
        if op not in ('view','frame-check'):_require(self.allow_goal_edit,'此本机会话未授权编辑目标草案','E_READONLY')
        _require(rawsha(B)==CORE_CLI_SHA,'冻结公开 CLI 已变化','E_ENGINE')
        # Host-selected store only; key paths, approval receipts and approve
        # operations are never accepted from the browser.
        with tempfile.TemporaryDirectory(prefix='goal-studio-',dir=H)as td:
            cmd=[str(B),'goal',op,'--store',str(self.goal_store),*map(str,extra)]
            for flag,v in payloads:
                f=Path(td)/(flag.lstrip('-')+'.json');f.write_bytes(canonical(v));cmd += [flag,str(f)]
            try:r=subprocess.run(cmd,capture_output=True,timeout=30)
            except subprocess.TimeoutExpired as e:raise LanguageError('E_TIMEOUT','实际独立目标权威操作超时')from e
        _require(rawsha(B)==CORE_CLI_SHA and len(r.stdout)<=4*1024*1024,'目标CLI身份或响应大小不符','E_ENGINE')
        x=parse_json(r.stdout)
        if r.returncode or not x.get('ok'):
            if fail:raise LanguageError(x.get('code','E_GOAL'),x.get('error','实际目标权威拒绝'),x)
        return x
    def goal_head(self):
        head=self.goal_call('view',['--head'])['value'];approved=None
        if head['approved_revision']>0:approved=self.goal_call('view',['--approved','--revision',head['approved_revision']])['value']
        return {'head':head,'approved':approved,'approval_is_independent':True,'studio_can_approve':False}
    def frame_state(self,pin,goal):
        if not goal or not goal.get('approved'):
            return {'status':'unknown_no_approved_goal','program':pin,'message':'尚无独立批准目标；不推断允许修改范围。'} if self.frame_specs else None
        a=goal['approved'];gp=a['pin'];obj=a['object'];root=obj.get('root_def_id')
        channels={c['id']:c for c in a['payload'].get('channels',[])if isinstance(c,dict)and 'frame_condition'in c};rules={k:c['frame_condition']for k,c in channels.items()}
        if not rules:return {'status':'unknown_no_frame_condition','program':pin,'goal_pin':gp,'message':'目标没有已批准的帧条件；不从代码猜测。'} if self.frame_specs else None
        answer={'schema':'bind.studio-frame-observation-view-v1','status':'independent_rule_and_recorded_observations','program':pin,
            'goal_pin':gp,'root_def_id':root,'authority':obj.get('authority'),'rules':[{'id':k,'role':channels[k].get('role'),'definition':v}for k,v in sorted(rules.items())],
            'observations':[],'scope':'read_only_existing_goal_frame_check; no program replay or new Project gate'}
        for path,h,pp in self.frame_specs:
            # Real frame checker checks exact observed manifest, goal and program
            # pins and computes relation. Conflict/unknown may intentionally be
            # a nonzero CLI exit with a validated observation value.
            try:
                x=self.goal_call('frame-check',['--approved','--revision',gp['approved_revision'],'--observed-evidence',str(path),'--observed-manifest-sha256',h],payloads=[('--program-pin',pp)],fail=False)
                r=x.get('value') if isinstance(x,dict)else None
                if not isinstance(r,dict):raise LanguageError(x.get('code','E_EVIDENCE')if isinstance(x,dict)else'E_EVIDENCE',str(x.get('error')or '真实目标核验未产生观测回执')if isinstance(x,dict)else'真实目标核验未产生观测回执')
                _require(x.get('goal_operation')=='frame-check'and r.get('schema')=='bind.frame-observation-v1' and r.get('status')in ('observed_match','conflict','unknown'),'目标观测未产生可核验结果 '+str(x.get('code','')if isinstance(x,dict)else''),'E_EVIDENCE')
                _require((r['status']=='observed_match'and x.get('ok')is True)or(r['status']=='conflict'and x.get('ok')is False and x.get('code')=='E_FLOW_CONFLICT')or(r['status']=='unknown'and x.get('ok')is False and x.get('code')=='E_FRAME_UNKNOWN'),'目标观测退出状态与回执不符','E_EVIDENCE')
                _require(canonical(r.get('program'))==canonical(pp)and canonical(r.get('approved_goal_pin'))==canonical(gp)and r.get('approved_target_sha256')==gp.get('approved_sha256')and r.get('entry')==root and r.get('source_manifest_sha256')==h,'观测ProgramPin/批准目标Pin/证据manifest/边界不一致','E_PIN')
                _require(len(canonical(r))<=256*1024,'帧观测过大，无法有界展示','E_RESOURCE')
                rows=r.get('conditions',[]);_require(isinstance(rows,list)and all(isinstance(c,dict)for c in rows)and len({c.get('id')for c in rows})==len(rows)and all(c.get('id')in rules and canonical(c.get('definition'))==canonical(rules[c['id']])for c in rows),'观测帧条件与批准规则不同','E_PIN')
                if r['status']!='unknown':_require({c['id']for c in rows}==set(rules),'观测缺少批准条件','E_PIN')
                answer['observations'].append({'program_scope':'current_exact_pin'if canonical(pp)==canonical(pin)else 'other_exact_revision_or_authority',
                    'manifest_sha256':h,'receipt':r,'receipt_sha256':digest(r)})
            except LanguageError as e:
                # Never attach a failed/foreign observation as matching status.
                answer['observations'].append({'program_scope':'unavailable','expected_program':pp,'manifest_sha256':h,'status':'unknown','code':e.code,'message':str(e)})
        return answer
    def frame_preview(self,pin,preview):
        prior=self.frame_last
        if not prior:return None
        if not isinstance(prior,dict)or prior.get('schema')!='bind.studio-frame-observation-view-v1':
            return {'status':'unknown','message':'当前无可核验的独立帧规则。候选未执行。'}
        gp=prior['goal_pin'];head=self.goal_call('view',['--head'],fail=False)
        h=head.get('value',{})
        if not head.get('ok')or not isinstance(h,dict)or h.get('approved_revision')!=gp.get('approved_revision')or h.get('approved_sha256')!=gp.get('approved_sha256')or canonical(prior['program'])!=canonical(pin):
            return {'status':'unknown','message':'程序或独立批准目标已变化；需重新读取规则，不能复用旧观测。'}
        impact=preview.get('impact')or preview.get('change')or preview
        closure=impact.get('reverse_dependency_closure');changed=impact.get('changed_definitions',[])
        root=prior['root_def_id'];candidate=preview.get('candidate_source_sha256')or impact.get('candidate_bundle_sha')
        found=isinstance(closure,list)and root in closure or isinstance(changed,list)and root in changed
        related=[]
        for o in prior['observations']:
            r=o.get('receipt')
            if isinstance(r,dict)and candidate and r['program']['source_sha256']==candidate:
                violations=[{'condition_id':c['id'],'path':v['path'],'kind':v['kind']}for c in r.get('conditions',[])for v in c.get('violations',[])]
                related.append({'recorded_program':r['program'],'recorded_status':r['status'],'receipt_sha256':o['receipt_sha256'],'prior_observed_violations':violations[:12],'omitted_prior_violations':max(0,len(violations)-12)+sum(c.get('omitted_violations',0)for c in r.get('conditions',[])),
                    'scope':'same_source_content_observation_not_candidate_run_or_approval'})
        return {'schema':'bind.studio-frame-preview-v1','status':'candidate_unknown_not_executed','program':pin,'candidate_source_sha256':candidate,
            'goal_pin':gp,'root_def_id':root,'rule_ids':[r['id']for r in prior['rules']],'rules':prior['rules'],
            'impact_status':'root_in_actual_reported_explicit_impact'if found else 'unknown_from_reported_impact_not_proof_of_no_effect',
            'known_changed_definitions':changed if isinstance(changed,list) else [],
            'source_matched_recorded_observations':related,'scope':'informational_preview_not_new_Project_gate_no_automatic_approval'}
    def goal_view(self,request):
        if set(request)=={'revision'}:
            n=request['revision'];_require(type(n)is int and n>0,'已批准目标修订必须是正整数')
            return self.goal_call('view',['--approved','--revision',n])
        if set(request)=={'draft_id'}:
            _require(isinstance(request['draft_id'],str),'草案ID无效');return self.goal_editor.view_draft(request['draft_id'])
        raise LanguageError('E_INPUT','请选择目标历史或草案')
    def goal_new_draft(self,b):
        _require(b=={},'草案从目标权威当前已批准内容创建')
        return self.goal_editor.new_draft()
    def goal_edit_role(self,b):
        _require(set(b)=={'draft_pin','node_id','role','obligation'},'目标草案编辑字段不正确')
        dp=b['draft_pin'];nid=b['node_id'];_require(isinstance(dp,dict) and isinstance(nid,str)and isinstance(b['role'],str),'无效目标草案身份')
        current=self.goal_editor.current(dp)
        node=next((n for n in current['payload']['nodes']if n['id']==nid),None);_require(node is not None,'目标角色已不存在','E_REF')
        value={**node,'role':b['role']}
        if node['kind']=='obligation':
            _require(isinstance(b['obligation'],dict),'普通约束引用需明确');value['obligation']=b['obligation']
        else:_require(b['obligation']is None,'只有义务角色能连接普通约束')
        return self.goal_editor.bind_delta(dp,current['payload'],[{'section':'nodes','id':nid,'value':value}])

class _EditorServer(ThreadingHTTPServer):
    daemon_threads=True
    def server_close(self):
        try:
            super().server_close()
        finally:
            with self.studio.lock:
                warm=getattr(getattr(self.studio,'affected_goal_ui',None),'warm',None)
                if warm is not None:warm.close()
                batch=getattr(getattr(self.studio,'standard_workbench',None),'batch_preview',None)
                if batch is not None:batch.close_navigation()
                close=getattr(self.studio.standard_workbench,'close_locked_signature_navigation',None)
                if close is not None:close()
    def __init__(self,studio,port):
        self.studio=studio;self.token=secrets.token_urlsafe(32)
        super().__init__(('127.0.0.1',port),_Handler)
        self.origin=f'http://127.0.0.1:{self.server_port}';self.host=f'127.0.0.1:{self.server_port}'

def make_server(args):
    _require(type(args.port) is int and 0<=args.port<=65535,'无效端口')
    return _EditorServer(Studio(args),args.port)

class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    server_version = "BindStudio"
    sys_version = ""

    def setup(self):
        super().setup()
        self.connection.settimeout(15)

    def log_message(self, format, *args):
        # Avoid logging request paths, tokens or program data.
        pass

    def _reply(self, status, data, mime="application/json; charset=utf-8"):
        content = canonical(data) if not isinstance(data, bytes) else data
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; script-src 'self'; style-src 'self'; "
                         "connect-src 'self'; img-src 'self'; frame-ancestors 'none'; "
                         "base-uri 'none'; form-action 'none'")
        self.end_headers()
        try:
            self.wfile.write(content)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _error(self, status, code, message):
        self._reply(status, {"ok": False, "code": code, "message": message})

    def _authorized(self, write=False):
        # The listener is bound solely to IPv4 loopback. Host protects against DNS rebinding.
        hosts = self.headers.get_all("Host", [])
        origins = self.headers.get_all("Origin", [])
        sites = self.headers.get_all("Sec-Fetch-Site", [])
        if (not ipaddress.ip_address(self.client_address[0]).is_loopback
                or hosts != [self.server.host]
                or (origins and origins != [self.server.origin])
                or (sites and (len(sites) != 1 or sites[0] not in ("same-origin", "none")))):
            self._error(403, "E_ORIGIN", "local same-origin requests only")
            return False
        if write:
            tokens = self.headers.get_all("X-Editor-Token", [])
            if (origins != [self.server.origin] or len(tokens) != 1 or not tokens[0].isascii()
                    or not secrets.compare_digest(tokens[0], self.server.token)):
                self._error(403, "E_ORIGIN", "mutations require same-origin and the editor session token")
                return False
        return True

    def _target(self):
        _require(len(self.path) <= MAX_QUERY, "request target too long")
        try:
            url = urlsplit(self.path)
        except ValueError as exc:
            raise LanguageError("E_INPUT", "invalid request target") from exc
        _require(not url.scheme and not url.netloc and not url.fragment and url.path.startswith("/"),
                 "absolute request target not allowed")
        return url

    def _language_error(self,e):
        status=409 if e.code in ('E_STALE','E_PIN','E_CONFLICT')else 403 if e.code=='E_READONLY'else 422
        self._reply(status,{'ok':False,'code':e.code,'message':str(e),'detail':e.data})
    def do_GET(self):
        if not self._authorized():return
        try:
            url=self._target();_require(not url.query,'不接受动态路径')
            if url.path in STATIC_FILES:
                p,m=STATIC_FILES[url.path];self._reply(200,(ASSETS/p).read_bytes(),m);return
            if url.path.startswith('/connection-goal-svg/'):
                with self.server.studio.lock:x=self.server.studio.connection_goal_ui.svg(url.path)
                self._reply(200,x,'image/svg+xml');return
            if url.path=='/api/session':
                with self.server.studio.lock:x=self.server.studio.session()
                self._reply(200,{**x,'token':self.server.token});return
            self._error(404,'E_ROUTE','unknown route')
        except LanguageError as e:self._language_error(e)
        except (ValueError,OSError,KeyError,RecursionError) as e:self._error(400,'E_INPUT','无效本地数据')
    def do_POST(self):
        if not self._authorized(write=True):return
        try:
            url=self._target();_require(not url.query,'不接受动态路径')
            _require(not (self.server.studio.standard_scope_mode or (hasattr(self.server.studio.standard_workbench,'clone_commit_only') and self.server.studio.standard_workbench.clone_commit_only()) or self.server.studio.workspace_edit_profile in ('standard-0.1-workbench-direct-statement','standard-0.1-workbench-direct-definition','standard-0.1-workbench-direct-definition-migration','standard-0.1-workbench-direct-clipboard','standard-0.1-workbench-direct-control-clipboard','standard-0.1-workbench-direct-project-clipboard','standard-0.1-workbench-direct-signature-lifecycle','standard-0.1-workbench-direct-graph-move','standard-0.1-workbench-direct-multi-entry-edit')) or url.path=='/api/standard-workbench','此scope只读查看；其他操作不开放','E_READONLY')
            if url.path not in ('/api/standard-goal-workbench','/api/standard-workbench','/api/run','/api/branch-witness-view','/api/navigation','/api/definition','/api/positions','/api/position','/api/references','/api/changes','/api/preview','/api/commit','/api/goal-view','/api/goal-draft','/api/goal-role','/api/goal-edit','/api/explore-guided','/api/evidence-locate','/api/repair-diagnose','/api/notes-list','/api/notes-history','/api/notes-mutate','/api/signature-draft','/api/signature-preview','/api/signature-commit','/api/node-signature-view','/api/node-definition-impact','/api/node-definition-preview','/api/node-definition-commit','/api/text-view','/api/text-preview','/api/text-commit','/api/node-list','/api/node-inspect','/api/node-find','/api/node-preview','/api/node-commit','/api/typed-node-cards','/api/typed-signature-view','/api/typed-signature-draft','/api/typed-signature-preview','/api/typed-signature-commit','/api/typed-signature-delete-draft','/api/typed-signature-delete-preview','/api/typed-signature-delete-commit','/api/port-order-view','/api/port-order-preview','/api/port-order-commit','/api/record-field-list','/api/record-field-view','/api/record-field-draft','/api/record-field-preview','/api/record-field-commit','/api/shared-role-list','/api/shared-role-view','/api/shared-role-draft','/api/shared-role-preview','/api/shared-role-commit','/api/typed-pattern-info','/api/typed-pattern-run','/api/approved-input-info','/api/approved-input-run','/api/typed-control-info','/api/typed-control-run','/api/typed-symbolic-info','/api/typed-symbolic-run','/api/approved-catalog-info','/api/approved-catalog-run','/api/repair-workbench-info','/api/repair-workbench-run'):
                self._error(404,'E_ROUTE','unknown route');return
            types=self.headers.get_all('Content-Type',[]);lengths=self.headers.get_all('Content-Length',[])
            _require(types==['application/json'] and not self.headers.get_all('Transfer-Encoding',[]) and not self.headers.get_all('Content-Encoding',[]),'仅application/json，无编码传输')
            _require(len(lengths)==1 and lengths[0].isascii() and lengths[0].isdigit() and len(lengths[0])<=10,'无效内容长度')
            n=int(lengths[0]);_require(0<n<=MAX_BODY,'请求体超出上限','E_RESOURCE')
            raw=self.rfile.read(n);_require(len(raw)==n,'不完整请求体');body=parse_json(raw)
            _require(isinstance(body,dict),'请求体必须对象');s=self.server.studio
            if s.repair_workbench is not None:_require(url.path in ('/api/navigation','/api/definition','/api/positions','/api/position','/api/references','/api/node-list','/api/node-inspect','/api/node-find','/api/typed-node-cards','/api/repair-workbench-info','/api/repair-workbench-run'),'修复台只读，不允许普通执行/发布/批准','E_READONLY')
            if url.path.startswith('/api/goal-'):
                with s.lock:
                    x=s.goal_view(body)if url.path=='/api/goal-view'else s.goal_new_draft(body)if url.path=='/api/goal-draft'else s.goal_editor.edit(body)if url.path=='/api/goal-edit'else s.goal_edit_role(body)
                self._reply(200,x);return
            pin=body.get('pin');pin_exact(pin)
            with s.lock:
                if url.path in ('/api/repair-workbench-info','/api/repair-workbench-run'):
                    _require(s.repair_workbench is not None,'本机未启用修复工作台','E_READONLY')
                    x=s.repair_workbench.invoke(pin,body,url.path.rsplit('-',1)[-1])
                elif url.path=='/api/standard-goal-workbench':x=s.standard_goal_ui.invoke(pin,body)
                elif url.path=='/api/standard-workbench':x=s.standard_workbench.invoke(pin,body)
                elif url.path=='/api/run':x=s.run_current(pin,body)
                elif url.path=='/api/branch-witness-view':x=s.branch_witness_view(pin,body)
                elif url.path in ('/api/approved-catalog-info','/api/approved-catalog-run'):x=s.approved_catalog_view(pin,body,url.path.rsplit('-',1)[-1])
                elif url.path in ('/api/typed-symbolic-info','/api/typed-symbolic-run'):x=s.symbolic_bundle_view(pin,body,url.path.rsplit('-',1)[-1])
                elif url.path in ('/api/typed-control-info','/api/typed-control-run'):x=s.typed_control_view(pin,body,url.path.rsplit('-',1)[-1])
                elif url.path in ('/api/approved-input-info','/api/approved-input-run'):x=s.approved_input_view(pin,body,url.path.rsplit('-',1)[-1])
                elif url.path in ('/api/typed-pattern-info','/api/typed-pattern-run'):x=s.typed_pattern_view(pin,body,url.path.rsplit('-',1)[-1])
                elif url.path=='/api/navigation':
                    _require(set(body)=={'pin','offset'} and type(body['offset'])is int and body['offset']>=0,'无效分页')
                    x=s.navigation(pin,body['offset'])
                elif url.path=='/api/definition':
                    _require(set(body)=={'pin','select'},'无效定义选择');x=s.definition(pin,body['select'])
                elif url.path=='/api/positions':
                    _require(set(body)=={'pin','definition_id','offset'},'无效语义节点分页');x=s.positions(pin,body['definition_id'],body['offset'])
                elif url.path=='/api/position':x=s.position(pin,body)
                elif url.path in ('/api/notes-list','/api/notes-history','/api/notes-mutate'):
                    x=s.notes(pin,url.path.split('-')[-1],body)
                elif url.path=='/api/node-signature-view':x=s.node_signature_overview(pin,body)
                elif url.path in ('/api/node-definition-impact','/api/node-definition-preview','/api/node-definition-commit'):
                    x=s.node_definition(pin,url.path.split('-')[-1],body)
                elif url.path.startswith('/api/record-field-'):x=s.record_field(pin,url.path.split('-')[-1],body)
                elif url.path.startswith('/api/shared-role-'):x=s.shared_role(pin,url.path.split('-')[-1],body)
                elif url.path.startswith('/api/port-order-'):x=s.port_order(pin,url.path.split('-')[-1],body)
                elif url.path.startswith('/api/typed-signature-delete-'):x=s.typed_signature_delete(pin,url.path.split('-')[-1],body)
                elif url.path.startswith('/api/typed-signature-'):x=s.typed_signature(pin,url.path.split('-')[-1],body)
                elif url.path in ('/api/signature-draft','/api/signature-preview','/api/signature-commit'):
                    x=s.signature(pin,url.path.split('-')[-1],body)
                elif url.path in ('/api/text-view','/api/text-preview','/api/text-commit'):
                    x=s.text_projection(pin,url.path.split('-')[-1],body)
                elif url.path=='/api/typed-node-cards':x=s.typed_node_cards(pin,body)
                elif url.path in ('/api/node-list','/api/node-inspect','/api/node-find','/api/node-preview','/api/node-commit'):
                    x=s.node_view(pin,url.path.split('-')[-1],body)
                elif url.path=='/api/references':x=s.references(pin,body)
                elif url.path=='/api/changes':x=s.changes(pin,body)
                elif url.path=='/api/explore-guided':
                    _require(s.evidence_workbench is not None,'本机未授权证据工作台','E_READONLY');x=s.evidence_workbench.explore(pin,body)
                elif url.path=='/api/evidence-locate':
                    _require(s.evidence_workbench is not None,'本机未授权证据工作台','E_READONLY');x=s.evidence_workbench.locate(pin,body)
                elif url.path=='/api/repair-diagnose':
                    _require(s.evidence_workbench is not None,'本机未授权证据工作台','E_READONLY');x=s.evidence_workbench.diagnose(pin,body)
                else:
                    x=s.delta(pin,body,url.path=='/api/commit')
                    if url.path=='/api/preview' and isinstance(x.get('preview'),dict):
                        frame=s.frame_preview(pin,x['preview'])
                        if frame is not None:x['frame_preview']=frame
            self._reply(200,x)
        except LanguageError as e:self._language_error(e)
        except (ValueError,OSError,KeyError,RecursionError)as e:self._error(400,'E_INPUT','无效请求或本地数据')
    def do_OPTIONS(self):self._error(403,'E_ORIGIN','cross-origin API unavailable')

def parser():
    p=argparse.ArgumentParser(description=__doc__);m=p.add_mutually_exclusive_group(required=True);m.add_argument('--source',type=Path);m.add_argument('--workspace',type=Path)
    p.add_argument('--repair-workbench',action='store_true',help='explicit current stable NodeID workspace read-only repairs; separate --allow-run, never publish')
    p.add_argument('--repair-goals',type=Path,help='local finite independently approved structural target/input list only')
    p.add_argument('--approved-catalog-view',action='store_true',help='explicit immutable bundle source, local approved target and known concrete input catalog; separate --allow-run')
    p.add_argument('--approved-input-catalog',type=Path,help='local exact known case_id/args catalog; no hash inversion')
    p.add_argument('--symbolic-bundle-view',action='store_true',help='explicit immutable bundle source symbolic workbench; separate --allow-run, no legacy run/goal/commit')
    p.add_argument('--standard-flow-report',type=Path,help='local exact actual standard-goal-workflow read-only report');p.add_argument('--standard-flow-sha256',help='trusted raw SHA256 of standard flow report')
    p.add_argument('--connection-goal-pin',type=Path,help='固定原目标任务当前ProgramPin')
    p.add_argument('--connection-goal-task',nargs=3,action='append',metavar=('LABEL','REQUEST','SHA'),help='本机明确固定目标修复任务，最多四项')
    p.add_argument('--locked-signature-pin',type=Path,help='明确普通固定锁当前Pin，只读签名目录；必须 --navigation-only 与只读配置，不授运行/编辑/批准')
    p.add_argument('--graph-local-index',type=Path,help='本机固定普通GraphMove私有认证索引；无指定保原完整安全查询')
    p.add_argument('--graph-local-pin',type=Path,help='本机固定当前精确ProgramPin；任何变化拒绝，重新打开')
    p.add_argument('--graph-reproposal-request',nargs=2,action='append',metavar=('PIN','REQUEST'),help='本机固定旧Pin与明确已有图请求；浏览器不可选路径')
    p.add_argument('--graph-reproposal-cache',type=Path,help='本机固定私有接受历史索引；不授权写入')
    p.add_argument('--allow-graph-commit',action='store_true',help='仅当前明确graph-move工程或精确V116/V117/V118整函数复制允许二次确认小提交；默认关闭，不授予运行或批准权限')
    p.add_argument('--allow-definition-move-commit',action='store_true',help='仅当前精确V118固定锁工程私有函数移动允许二次确认；不授权复制或运行、审批')
    p.add_argument('--allow-locked-library-call-commit',action='store_true',help='仅原普通固定锁应用调用已有导出库标量函数；独立二次确认，禁止其他修改、运行或审批')
    p.add_argument('--accepted-data-pin',type=Path,help='独立具体数据入口查看，仅本机明确当前原Pin，不自动切换')
    p.add_argument('--allow-accepted-data-run',action='store_true',help='仅独立具体数据模式每次明确运行，禁止编译、编辑和宿主权限')
    p.add_argument('--allow-closed-scalar-preview',action='store_true',help='仅新原封闭编辑器明确的自有整数叶静态预览；不授提交、运行、编译或宿主权限')
    p.add_argument('--allow-float-literal-preview',action='store_true',help='仅精确新Float编辑器原应用入口同宽度常量静态预览，不授提交、运行、编译或宿主权限')
    p.add_argument('--allow-atomic-leaf-batch-preview',action='store_true',help='仅原V130固定锁应用2至8点i64常量批量静态预览，不授运行/提交/宿主权限')
    p.add_argument('--allow-atomic-leaf-batch-commit',action='store_true',help='独立明确原V130批量小提交、原Gate/CAS，保存真实新Pin，不自动合并、不授其他权限')
    p.add_argument('--allow-float-literal-commit',action='store_true',help='独立明确原Float同宽常量一次审阅确认及原Gate/CAS；另存真实新Pin，停止旧会话，不授其他编辑、运行、编译或宿主权限')
    p.add_argument('--allow-closed-scalar-commit',action='store_true',help='另行授权原可写封闭整数叶一次明确原Gate/CAS；实际接受后只在原Pin目录另存新精确Pin，不覆盖，不授其他编辑、运行或宿主权限')
    p.add_argument('--clipboard-source',nargs=3,action='append',metavar=('LABEL','WORKSPACE','PIN'),help='明确本机允许的只读来源工作区及精确历史Pin，可重复')
    p.add_argument('--standard-history-cache',type=Path,help='本机已有认证缓存；只读，不自动创建')
    p.add_argument('--standard-history-pin',type=Path,action='append',help='两个以上原已接受ProgramPin文件，可重复指定')
    p.add_argument('--standard-lock-design',type=Path,help='显式本机完整锁设计，仅静态查看/检查');p.add_argument('--standard-lock-design-sha256',help='精确原设计文件SHA256')
    p.add_argument('--allow-standard-goal-workflow',action='store_true',help='Explicit local actual independently approved finite goal workflow; no commit')
    p.add_argument('--affected-goal-manifest',type=Path,help='明确本机受影响入口与已有独立目标目录');p.add_argument('--affected-goal-manifest-sha256')
    p.add_argument('--graph-goal-manifest',type=Path);p.add_argument('--graph-goal-manifest-sha256');p.add_argument('--allow-graph-goal-repair-preview',action='store_true')
    p.add_argument('--standard-goal-ui-catalog',type=Path);p.add_argument('--standard-goal-ui-catalog-sha256')
    p.add_argument('--standard-goal-ui-repair-catalog',type=Path);p.add_argument('--standard-goal-ui-repair-sha256')
    p.add_argument('--standard-goal-ui-evidence',type=Path)
    p.add_argument('--allow-run',action='store_true',help='allow bounded authoritative entry execution; no host grants or commit');p.add_argument('--compare-pins',type=Path,help='local JSON list of exact earlier ProgramPins to compare with selected snapshot');p.add_argument('--navigation-only',action='store_true',help='read only source hierarchy and reference relations, no flow materialization');p.add_argument('--historical-pin',type=Path,help='local exact read-only ProgramPin file');p.add_argument('--port',type=int,default=0);p.add_argument('--checked-evidence',type=Path);p.add_argument('--allow-commit',action='store_true')
    p.add_argument('--branch-evidence',type=Path);p.add_argument('--branch-sha256');p.add_argument('--trace-evidence',type=Path);p.add_argument('--trace-sha256');p.add_argument('--target-report',type=Path);p.add_argument('--target-sha256');p.add_argument('--goal-store',type=Path);p.add_argument('--frame-observation',nargs=3,action='append',metavar=('DIR','MANIFEST_SHA','PROGRAM_PIN_FILE'),help='local pinned recorded frame evidence (up to four)');p.add_argument('--allow-goal-edit',action='store_true');p.add_argument('--goal-edit-profile',choices=('existing','ordinary','runtime-leaf','frame'),default='existing',help='explicit local goal draft profile; existing selects exact current document, no approval')
    p.add_argument('--notes',action='store_true',help='read actual workspace metadata annotations; no program mutation');p.add_argument('--allow-note-edit',action='store_true',help='explicit local permission for independent annotation changes, not program commit or approval')
    p.add_argument('--guided-domain',type=Path);p.add_argument('--guided-domain-sha256');p.add_argument('--guided-pin',type=Path)
    p.add_argument('--guided-max-executions',type=int,default=3);p.add_argument('--guided-max-total-budget',type=int,default=150000);p.add_argument('--guided-max-runs',type=int,default=1)
    p.add_argument('--guided-use-approved-goal',action='store_true')
    p.add_argument('--exploration-observation',nargs=2,action='append',metavar=('DIR','MANIFEST_SHA'))
    p.add_argument('--repair-evidence',nargs=2,metavar=('FILE','SHA'));p.add_argument('--frame-repair-preview',action='store_true')
    return p

def main():
    a=parser().parse_args()
    try:
        with make_server(a)as s:
            print(s.origin,flush=True);s.serve_forever()
    except KeyboardInterrupt:return 0
    except LanguageError as e:print(canonical({'ok':False,'code':e.code,'error':str(e)}).decode(),file=sys.stderr);return 1
if __name__=='__main__':raise SystemExit(main())
