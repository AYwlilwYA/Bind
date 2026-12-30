"""Bounded original V130 atomic i64-leaf batch form. One real authority only."""
import hashlib,re,threading
from pathlib import Path
READER_SHA='0b38c2b88e7dbc682f288c2a77922342729fce2c3e07a014444e886f5332edfd'
CORE='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
EDITOR='aaf2b81fec50d918aa4ed1c6617642d1ff4ecb4ad1aa386bf7f79abf333bb781'
PLANNER='afc6eca381dfbec08112c355009926f83d9c78458b3382029f9f47bfb1ad33fe'
PROFILE='standard-0.1-workbench-direct-large-locked'
GATE='requires_explicit_request_and_original_gate';ABSENT='not_admitted_for_selected_engine_scope'
CAP={'status':GATE,'operation':'standard_replace_leaves_v1','maximum_edits':8,'requires_explicit_original_pin_and_old_node_sha':True,'original_gate_and_cas_required':True,'automatic_merge':False}
ACTS=('batch-leaf-directory','batch-leaf-list','batch-leaf-preview')
def sha_ok(x):return type(x)is str and re.fullmatch('[0-9a-f]{64}',x)is not None
def i64(u,s):
    u.need(type(s)is str and re.fullmatch(r'-?(0|[1-9][0-9]{0,18})',s)is not None,'明确填写有符号64位整数字面量，不猜值','E_TYPE');v=int(s);u.need(-(1<<63)<=v<(1<<63),'整数超出i64范围','E_TYPE');return v
def literal(x):return type(x)is dict and set(x)=={'op','value'} and x['op']=='const'and type(x['value'])is int and -(1<<63)<=x['value']<(1<<63)
class Workbench:
    def __init__(self,parent):
        self.parent=parent;self.s=parent.s;self.u=parent.u;self.lock=threading.RLock();self.allowed=bool(getattr(self.s.args,'allow_atomic_leaf_batch_preview',False))
        self.u.need(not self.allowed or parent.batch_editor,'仅本机明确原V130批量编辑工程可查看并预览，不授提交权限','E_SCOPE')
        from standard_atomic_leaf_batch_commit_studio import CommitFlow
        self.commit_flow=CommitFlow(self);self._navigation=None;self._navigation_stopped=False
    def exact(self,x,k):self.u.need(type(x)is dict and set(x)==set(k),'仅明确本表单请求字段','E_INPUT')
    def hash(self,x):return hashlib.sha256(self.u.canonical(x)).hexdigest()
    def query(self,p,relation,**fields):return self.s.cli('query',p,{'relation':relation,'max_bytes':65536,**fields},extra=['--standard','bind-0.1'])
    def info(self,p):
        u=self.u;self.parent.fixed(p);u.need(self.allowed and self.parent.batch_editor,'本机未明确开放原批量叶预览','E_READONLY')
        c,fs=self.parent.descriptor(p);q=self.query(p,'standard-project');lock=q['library_lock_provenance'];app=lock['app'];prefix=app['id']+'@'+app['version']+'::';root=lock['selected_root'];u.need(c['atomic_leaf_batch']==CAP and root['package']==app['id'] and root['version']==app['version'] and all(sha_ok(q[k])for k in ('identity_registry_sha256','port_registry_sha256')),'原实际批量能力/固定锁不同','E_PIN')
        self.parent.fixed(p);return c,lock,prefix,q
    def directory(self,p,prefix,q):
        u=self.u;out=[];off=0;total=None
        for _ in range(8):
            z=self.query(p,'standard-workbench-navigation',offset=off,limit=128)
            u.need(type(z['total'])is int and z['total']==q['definition_count'] and 0<=z['total']<=1024 and z['offset']==off and (total is None or total==z['total'])and type(z['rows'])is list,'有界原定义目录不同','E_PIN');total=z['total']
            for r in z['rows']:
                if r['id'].startswith(prefix):
                    u.need(r['kind']=='definition'and r['locked_dependency']is False and r['role_scoped']is False,'仅原普通应用自有定义','E_SCOPE');out.append(r['id'])
            n=z['next_offset'];u.need(n is None or type(n)is int and n==off+len(z['rows'])and off<n<=total,'原定义目录延续不同','E_PIN')
            if n is None:
                u.need(off+len(z['rows'])==total,'原定义目录最后页不同','E_PIN');break
            off=n
        else:raise u.error('E_BUDGET','此项目定义目录超出本表单界限')
        u.need(0<len(out)<=128 and len(set(out))==len(out),'有界原应用定义目录','E_BUDGET');return out
    def at(self,x,path):
        u=self.u;u.need(type(path)is list and 0<len(path)<=128 and path[0]=='body','只看原定义体中稳定节点','E_PIN')
        for k in path:
            u.need((type(x)is dict and type(k)is str and k in x)or(type(x)is list and type(k)is int and 0<=k<len(x)),'原稳定节点路径不同','E_PIN');x=x[k]
        return x
    def leaves(self,p,f,prefix):
        u=self.u;u.need(type(f)is str and f.startswith(prefix)and len(f)<=512,'仅原自有应用函数','E_SCOPE')
        d=self.query(p,'standard-definition',definition_id=f);src=d['source_object'];u.need(d['definition_id']==f and d['definition_sha256']==self.hash(src),'原真实函数体不同','E_PIN')
        out={};i=0;total=None
        for _ in range(8):
            page=self.query(p,'node-list',definition_id=f,cursor=i);rows=page['nodes'];n=page['next_cursor']
            u.need(type(rows)is list and type(page['total'])is int and page['total']<=2048 and (total is None or total==page['total']),'有界原稳定节点目录','E_BUDGET');total=page['total']
            for row in rows:
                u.need(row['definition_id']==f,'原稳定节点所有者不同','E_PIN')
                if row['kind']!='expr':continue
                u.need(type(row['node_id'])is str and re.fullmatch(r'N[1-9][0-9]{0,18}',row['node_id'])is not None,'真实NodeID不同','E_PIN')
                x=self.at(src,row['path']);u.need(self.hash(x)==row['node_sha'],'真实原节点指纹不同','E_PIN')
                if literal(x):out[row['node_id']]={'node_id':row['node_id'],'definition':f,'path':row['path'],'old_integer':str(x['value']),'type':'i64'}
            u.need(n is None or type(n)is int and n==i+len(rows)and i<n<=total,'原稳定节点目录延续不同','E_PIN')
            if n is None:
                u.need(i+len(rows)==total,'原节点目录最后页不同','E_PIN');break
            i=n
        else:raise u.error('E_BUDGET','此定义的节点超出本表单界限')
        u.need(len(out)<=512,'此定义整数叶超出本表单界限','E_BUDGET')
        self.parent.fixed(p);return list(out.values())
    def draft(self,p,edits):
        u=self.u;self.parent.fixed(p);u.need(self.allowed and self.parent.batch_editor,'本机未明确开放原批量叶预览','E_READONLY')
        # Original draft checks each selected NodeID/current exact value,
        # resolves all old hashes and executes Workspace.preview exactly once.
        d=self.query(p,'standard-atomic-leaf-batch-draft',edits=edits,include_authority=True,max_bytes=65536)
        a=d['authority'];self.exact(a,('schema','program','core_sha256','editor_sha256','planner_sha256','engineering_scope','verified_engine_class','approved_policy_sha256','stored_gate_sha256','finite_case_count','approved_case_evidence_sha256','engine_pins_sha256','identity_registry_sha256','port_registry_sha256','library_lock_provenance','fresh_execution','authorization_granted','automatic_migration'))
        u.need(a['schema']=='bind-atomic-leaf-batch-authority-v1' and a['program']==p and a['core_sha256']==CORE and a['editor_sha256']==EDITOR and a['planner_sha256']==PLANNER and a['engineering_scope']==PROFILE and a['verified_engine_class']=='standard_atomic_leaf_batch_project.Profile' and a['fresh_execution']is False and a['authorization_granted']is False and a['automatic_migration']is False and type(a['finite_case_count'])is int and 1<=a['finite_case_count']<=4096 and all(sha_ok(a[k]) for k in ('approved_policy_sha256','stored_gate_sha256','approved_case_evidence_sha256','engine_pins_sha256','identity_registry_sha256','port_registry_sha256')),'原实际草案同次现行权威证明不同','E_PIN')
        lock=a['library_lock_provenance'];app=lock['app'];prefix=app['id']+'@'+app['version']+'::';root=lock['selected_root']
        u.need(root['package']==app['id'] and root['version']==app['version'],'原固定锁自有应用根不同','E_PIN')
        v=d['preview'];rows=d['selected_leaves'];req=d['request'];u.need(d['schema']=='bind-atomic-leaf-batch-draft-v1' and d['program']==p and d['committed']is False and d['authorization_granted']is False and type(rows)is list and len(rows)==len(edits) and req=={'op':'standard_replace_leaves_v1','program':p,'edits':[{'node_id':r['node_id'],'old_node_sha':r['old_node_sha'],'value':{'op':'const','value':r['new_value']}}for r in rows]},'实际原批量草案形状/请求不同','E_PIN')
        for r,x in zip(rows,edits):
            u.need(r['node_id']==x['node_id'] and r['new_value']==x['value'] and type(r['old_value'])is int and r['old_value']!=r['new_value'] and r['type']=='i64' and r['owner'].startswith(prefix) and sha_ok(r['old_node_sha']) and type(r['path'])is list,'原草案逐点身份/值不符','E_PIN')
        u.need(v['candidate_revision']==p['revision']+1 and v['status']=='checked_candidate_execution_pending'and v['runtime_cases']=='not_run_in_preview' and v['approved_spec_sha256']==a['approved_policy_sha256'] and v['engine_pins_sha256']==a['engine_pins_sha256'] and v['identity_registry_sha256']==a['identity_registry_sha256'] and v['library_lock_provenance_sha256']==self.hash(lock) and v['change']['all_node_ids_preserved']is True and v['change']['inverse_source_exact']is True and all(sha_ok(v[k])for k in ('candidate_source_sha256','checked_receipt_sha256','preview_token','approval_impact_sha256')),'原实际批量静态候选证明不同','E_PIN')
        u.need(v['change']['selected_leaves']==[{'node_id':r['node_id'],'owner':r['owner'],'path':r['path'],'old':{'op':'const','value':r['old_value']},'new':{'op':'const','value':r['new_value']}}for r in rows],'原实际选定批量节点变化不同','E_PIN')
        self.parent.fixed(p);return d
    def certified_navigation(self,p,action,req):
        # The already-authorized host's exact current Pin only. This session
        # serves immutable navigation; original draft/preview/run/commit remain
        # routed to their full authoritative methods below, never to this reader.
        u=self.u
        u.need(not self._navigation_stopped,'原浏览会话已失效，必须明确重新打开当前真实Pin','E_STALE')
        try:
            self.parent.fixed(p)
            if self._navigation is None:
                path=Path(__file__).resolve().parent/'standard_atomic_leaf_batch_session.py'
                u.need(u.rawsha(path)==READER_SHA,'原认证浏览组件变化，请重新安装精确工具','E_ENGINE')
                import standard_atomic_leaf_batch_session as reader
                u.need(Path(reader.__file__).resolve()==path and u.rawsha(path)==READER_SHA,'原认证浏览组件身份不同','E_ENGINE')
                self._navigation=reader.Session(u.cli,u.cli_sha,self.s.args.workspace,self.parent.path,p)
            if action==ACTS[0]:
                return {'ok':True,'program':p,'definitions':self._navigation.directory(p),'scope':'实际原固定锁应用定义目录，只看可选整数叶；不修改依赖。'}
            return {'ok':True,'program':p,'definition':req['definition'],'leaves':self._navigation.leaves(p,req['definition'])}
        except Exception as e:
            code=getattr(e,'code','E_STALE')
            if self._navigation is None or code in ('E_STALE','E_PIN','E_ENGINE','E_POLICY'):
                self._navigation_stopped=True
                if self._navigation is not None:self._navigation.close()
                raise u.error(code,'原认证浏览会话已停止；必须明确重新打开当前真实Pin。'+str(e))from e
            raise u.error(code,str(e))from e
    def close_navigation(self):
        with self.lock:
            self._navigation_stopped=True
            if self._navigation is not None:self._navigation.close()
    def invoke(self,p,action,q):
        with self.lock:return self._invoke_locked(p,action,q)
    def _invoke_locked(self,p,action,req):
        u=self.u;u.need(not self.commit_flow.finished,'原批量会话已停止，请明确重开真实Pin','E_STALE');self.commit_flow.clear();u.need(self.allowed and action in ACTS,'本机未明确开启原批量静态预览','E_READONLY')
        self.exact(req,()if action==ACTS[0]else('definition',)if action==ACTS[1]else('edits','confirmed'))
        if action in ACTS[:2]:return self.certified_navigation(p,action,req)
        self.parent.fixed(p)
        u.need(req['confirmed']is True,'明确确认仅预览这一次批量修改','E_APPROVAL');xs=req['edits'];u.need(type(xs)is list and 2<=len(xs)<=8,'明确选择2至8处不同原整数叶','E_BUDGET');edits=[];ids=set()
        for row in xs:
            self.exact(row,('node_id','integer'));i=row['node_id'];u.need(type(i)is str and re.fullmatch(r'N[1-9][0-9]{0,18}',i)is not None,'明确原稳定整数NodeID','E_TYPE');u.need(i not in ids,'不可重复选择同一稳定NodeID','E_CONFLICT');ids.add(i);edits.append({'node_id':i,'value':i64(u,row['integer'])})
        d=self.draft(p,edits);a=d['authority'];v=d['preview'];result={'ok':True,'program':p,'selected_leaves':[{'node_id':r['node_id'],'definition':r['owner'],'path':r['path'],'old_integer':str(r['old_value']),'new_integer':str(r['new_value']),'type':'i64'}for r in d['selected_leaves']],'candidate_revision':v['candidate_revision'],'candidate_source_sha256':v['candidate_source_sha256'],'original_preview_token':v['preview_token'],'checked_receipt_sha256':v['checked_receipt_sha256'],'all_node_ids_preserved':True,'inverse_source_exact':True,'status':v['status'],'runtime_cases':v['runtime_cases'],'publication':'none','authorization_granted':False,'scope':'真实原批量静态预览；原独立业务案例尚未运行，未接受或编译。'}
        return self.commit_flow.offer(p,edits,d,a['library_lock_provenance'],a['finite_case_count'],result)
