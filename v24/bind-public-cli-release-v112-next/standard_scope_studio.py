"""Read-only browser projection for exact closed/atomic/file authorities.

Only the installed, frozen CLI may read the host-selected workspace. Browser
cannot supply a workspace path, environment, execution grant or write command.
"""
import subprocess,tempfile
from pathlib import Path
RETURN_SCOPES=('standard-0.1-workbench-direct-callable-result-lifecycle','standard-0.1-workbench-direct-callable-result-port-lifecycle')
LOCK_LINEAGE='standard-0.1-workbench-direct-large-lock-revision'
PROFILES=('standard-0.1-workbench-direct-callable-closed','standard-0.1-workbench-direct-atomic','standard-0.1-workbench-direct-file-locked',*RETURN_SCOPES,LOCK_LINEAGE)

class Workbench:
    def __init__(self,s,u):
        self.s=s;self.u=u
        self.lock_design=getattr(s.args,'standard_lock_design',None)
        self.lock_design_sha=getattr(s.args,'standard_lock_design_sha256',None)
        u.need(bool(self.lock_design)==bool(self.lock_design_sha),'固定锁设计与精确文件SHA必须同时提供','E_PIN')
        if self.lock_design is not None:
            import re
            u.need(s.workspace_edit_profile==LOCK_LINEAGE and s.historical_pin is None and not s.navigation_only,
                   '仅现有当前锁修订权威可提供明确本机设计','E_READONLY')
            self.lock_design=Path(self.lock_design).resolve()
            u.need(isinstance(self.lock_design_sha,str)and re.fullmatch('[0-9a-f]{64}',self.lock_design_sha)
                   and self.lock_design.is_file() and self.lock_design.stat().st_size<=2*1024*1024
                   and u.rawsha(self.lock_design)==self.lock_design_sha,'准确固定设计文件SHA不符','E_PIN')
    def enabled(self):
        return self.s.workspace and self.s.workspace_kind=='flat' and self.s.workspace_edit_profile in PROFILES
    def read(self,p,req):
        u=self.u;s=self.s
        u.need(self.enabled(),'准确标准scope只读入口','E_SCOPE')
        u.need(u.rawsha(u.cli)==u.cli_sha,'固定CLI身份不同','E_ENGINE')
        hp=s.historical_pin
        if hp is not None:
            u.need(p is None or u.canonical(p)==u.canonical(hp),'历史版本固定','E_PIN');p=hp
        u.need(isinstance(req,dict)and req.get('relation')in ('overview','navigation','definition','nodes','node','constraint','possible-target','return-interface','signature-impact','signature-draft','lock-package','lock-revision','lock-port-history','lock-compare'),'只读scope查看，不支持运行/修改','E_READONLY')
        with tempfile.TemporaryDirectory(prefix='studio-read-scope-')as t:
            d=Path(t);f=d/'request.json';f.write_bytes(u.canonical(req))
            cmd=[str(u.cli),'project','scope-view','--workspace',str(s.args.workspace.resolve()),'--request-file',str(f)]
            if p is not None:
                u.pin_exact(p);pf=d/'pin.json';pf.write_bytes(u.canonical(p));cmd+=['--pin',str(pf)]
            if hp is not None:cmd+=['--historical']
            try:r=subprocess.run(cmd,capture_output=True,timeout=180)
            except subprocess.TimeoutExpired as e:raise u.error('E_TIMEOUT','实际只读scope查看超时')from e
            u.need(u.rawsha(u.cli)==u.cli_sha and len(r.stdout)<=65536,'实际只读CLI输出/身份不符','E_ENGINE')
            x=u.parse_json(r.stdout)
            if r.returncode or not x.get('ok'):raise u.error(x.get('code','E_ENGINE'),x.get('error','实际scope查看拒绝'),x)
            u.pin_exact(x['program'])
            u.need(p is None or u.canonical(p)==u.canonical(x['program']),'只读返回的固定程序不同','E_PIN')
            u.need(x['authority_profile']==s.workspace_edit_profile and x['view_only']is True
                   and x['permissions']=={'read':True,'run':False,'compile':False,'preview':False,'commit':False,'host_grant':False},'scope权限必须完全只读','E_READONLY')
            return x
    def session(self):
        x=self.read(None,{'relation':'overview','max_bytes':65536})
        if self.s.workspace_edit_profile==LOCK_LINEAGE:
            x['lock_design_attached']=self.lock_design is not None
            x['lock_design_sha256']=self.lock_design_sha
        return {'ok':True,'program':x['program'],'scope_mode':True,'standard_mode':False,'scope_view':x,
                'allow_run':False,'allow_commit':False,'allow_goal_edit':False,'navigation_only':True,'historical':self.s.historical_pin is not None,
                'workspace':True,'workspace_kind':'flat','workspace_edit_profile':self.s.workspace_edit_profile}
    def signature_preview(self,p,req):
        # A deliberately narrow read-only candidate check. No generic edit
        # packet, execution, commit, output destination or grant is accepted.
        u=self.u;s=self.s
        u.need(s.workspace_edit_profile in RETURN_SCOPES and s.historical_pin is None and not s.navigation_only,'仅明确当前返回接口生命周期可检查新增参数草案','E_READONLY')
        cfg=u.read_json(s.args.workspace,16384)
        u.need(cfg.get('writable')is True and not cfg.get('frozen_head_sha256'),'只读或冻结工作区不可检查变更草案','E_READONLY')
        u.need(isinstance(req,dict)and set(req)=={'design','draft_sha256','values'}and isinstance(req['values'],list),'明确精确草案及逐点人工值','E_INPUT')
        # Re-read original authoritative draft for exact current pin; the UI
        # cannot skip call sites, borrow old fingerprints or submit an arbitrary op.
        x=self.read(p,{'relation':'signature-draft','design':req['design'],'max_bytes':65536})
        u.need(x['draft_sha256']==req['draft_sha256'],'草案版本已变化，请重新生成','E_STALE')
        d=x['draft'];sites={r['node_id']:r for r in d['invocations']+d['static_calls']};got={}
        import re
        for a in req['values']:
            u.need(isinstance(a,dict)and set(a)=={'node_id','old_node_sha','value_text'},'每调用点必须明确填写原节点与参数值','E_INPUT')
            i=a['node_id'];v=a['value_text']
            u.need(i in sites and i not in got and a['old_node_sha']==sites[i]['old_node_sha'],'参数绑定的旧节点身份不符','E_STALE')
            u.need(isinstance(v,str)and re.fullmatch(r'-?(0|[1-9][0-9]{0,18})',v) is not None,'仅明确有符号64位整数字面量，不能猜值','E_INPUT')
            n=int(v);u.need(-(1<<63)<=n<(1<<63),'有符号64位整数超界','E_TYPE')
            got[i]={'node_id':i,'old_node_sha':a['old_node_sha'],'value':{'op':'const','value':n}}
        u.need(set(got)==set(sites),'所有真实调用处都需要明确新值，未填不能检查','E_PENDING')
        request={'op':'standard_callable_signature_add_v1','design':req['design'],'draft_sha256':x['draft_sha256'],'bindings':[got[i]for i in sorted(got)]}
        result=s.cli('preview',p,request,extra=['--standard','bind-0.1'])
        pv=result['preview']
        u.need(pv['program']==p and pv['status']=='checked_candidate_execution_pending'and pv['runtime_cases']=='not_run_in_preview','实际静态检查回执不符','E_PIN')
        # Never return the internal preview token; this GUI does not commit.
        return {'ok':True,'program':p,'status':pv['status'],'candidate_source_sha256':pv['candidate_source_sha256'],
                'candidate_revision':pv['candidate_revision'],'runtime_cases':pv['runtime_cases'],'original_business_gate':'not_run_in_preview',
                'publication':'NOT_PUBLISHED','explicit_binding_count':len(got),'commit_available':False}
    def read_lock_design(self,p,preview_sha=None):
        # The host explicitly supplied a complete already prepared lock design
        # and exact raw SHA. Browser never provides package contents, a file
        # path, version selection, resolver/network operation or publish token.
        import hashlib
        u=self.u;s=self.s
        u.need(s.workspace_edit_profile==LOCK_LINEAGE and self.lock_design is not None
               and s.historical_pin is None and not s.navigation_only,'此查看仅支持明确本机固定锁设计，不自动选择版本','E_READONLY')
        cfg=u.read_json(s.args.workspace,16384)
        u.need(cfg.get('writable')is True and not cfg.get('frozen_head_sha256'),'固定只读历史不能检查变更草案','E_READONLY')
        u.need(self.lock_design.is_file() and self.lock_design.stat().st_size<=2*1024*1024
               and u.rawsha(self.lock_design)==self.lock_design_sha,'固定锁设计已变化','E_STALE')
        design=u.read_json(self.lock_design,2*1024*1024)
        u.need(u.rawsha(self.lock_design)==self.lock_design_sha,'固定锁设计读取期间变化','E_STALE')
        x=s.cli('query',p,{'relation':'standard-lock-upgrade-draft','design':design,'max_bytes':65536},extra=['--standard','bind-0.1'])
        draft=x['draft'];dh=x['draft_sha256']
        u.need(hashlib.sha256(u.canonical(draft)).hexdigest()==dh and draft['base_program']==p
               and draft['grant_source']=='none_from_library_lock','原完整固定设计草案身份不同','E_PIN')
        if preview_sha is not None:
            u.need(preview_sha==dh and u.rawsha(self.lock_design)==self.lock_design_sha,'原固定草案/设计已变化','E_STALE')
            res=s.cli('preview',p,{'op':'standard_lock_upgrade_v1','design':design,'draft_sha256':dh},extra=['--standard','bind-0.1'])
            pv=res['preview']
            u.need(pv['program']==p and pv['status']=='checked_candidate_execution_pending'
                   and pv['runtime_cases']=='not_run_in_preview' and pv['candidate_source_sha256']==draft['candidate_source_sha256']
                   and u.rawsha(self.lock_design)==self.lock_design_sha,'真实静态检查回执不符','E_PIN')
            return {'ok':True,'program':p,'draft_sha256':dh,'status':pv['status'],'runtime_cases':pv['runtime_cases'],
                    'candidate_revision':pv['candidate_revision'],'candidate_source_sha256':pv['candidate_source_sha256'],
                    'publication':'NOT_PUBLISHED','commit_available':False,'grant_source':'none_from_library_lock'}
        # Complete authoritative draft already validated, no package bodies
        # returned. Lists use original exact proof, not re-derived mappings.
        out={'ok':True,'program':p,'draft_sha256':dh,'design_sha256':self.lock_design_sha,
                'old_lock_sha256':draft['old_lock_sha256'],'new_lock_sha256':draft['new_lock_sha256'],
                'candidate_source_sha256':draft['candidate_source_sha256'],
                'changed_packages':draft['changed_packages'],'retained_port_mapping':draft['retained_port_mapping'],
                'app_call_retargets':draft['app_call_retargets'],'definition_mapping':draft['definition_mapping'],
                'retired_node_count':len(draft['retired_node_ids']),'allocated_node_count':len(draft['allocated_node_ids']),
                'grant_source':'none_from_library_lock','status':'draft_only','commit_available':False}
        u.need(len(u.canonical(out))+1<=65536,'固定锁设计草案查看超过精确字节预算','E_BUDGET');return out
    def invoke(self,p,body):
        self.u.need(isinstance(body,dict)and set(body)=={'pin','action','request'},'明确scope界面字段','E_READONLY')
        self.u.pin_exact(p)
        if body['action']=='callable-add-preview':return self.signature_preview(p,body['request'])
        if body['action']=='lock-design-inspect':
            self.u.need(body['request']=={},'浏览器不得提供版本、设计或依赖路径','E_READONLY')
            return self.read_lock_design(p)
        if body['action']=='lock-design-preview':
            self.u.need(isinstance(body['request'],dict)and set(body['request'])=={'draft_sha256'},'仅精确已有本机设计草案SHA','E_READONLY')
            self.u.need(isinstance(body['request']['draft_sha256'],str),'明确原草案SHA','E_INPUT')
            return self.read_lock_design(p,body['request']['draft_sha256'])
        self.u.need(body['action']=='scope-read','只读scope界面拒绝运行、修改或授予权限','E_READONLY')
        return self.read(p,body['request'])
