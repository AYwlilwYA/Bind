"""Thin current locked-application UI over original V115 text view/preview.

The existing standard Workbench.submit is the only publisher. No clipboard
memento is accepted from the browser; no library mutation, path or host grant.
"""
import hashlib,secrets,tempfile,re
from pathlib import Path

PROFILE='standard-0.1-workbench-direct-large-locked'
SCHEMA='bind-locked-expression-clipboard-v1'
MAX_TEMPLATE=131072
SCALARS=('i64','bool','text')

class LockedClipboard:
    def __init__(self,w):
        self.w=w;self.s=w.s;self.u=w.u;self.copy=None;self.pending=None
    def digest(self,x):return hashlib.sha256(self.u.canonical(x)).hexdigest()
    def enabled(self):
        s=self.s
        if s.workspace_edit_profile!=PROFILE or not s.workspace or s.navigation_only or s.historical_pin is not None:return False
        cfg=self.u.read_json(s.args.workspace,16384)
        return cfg.get('edit_profile')==PROFILE and cfg.get('writable') is True and not cfg.get('frozen_head_sha256')
    def clear_pending(self):self.pending=None
    def reset(self):self.copy=None;self.pending=None
    def meta(self,p):
        if self.copy and self.copy['program']!=p:self.reset()
        return {'locked_clipboard_view':self.enabled(),'locked_clipboard_commit':self.enabled() and self.s.allow_commit}
    def active(self,p):
        self.u.need(self.enabled(),'仅当前可写的普通固定锁应用图可以预览；历史或冻结只读','E_READONLY')
        if self.copy and self.copy['program']!=p:self.reset()
    def node(self,p,i,leaf=False):
        w,u=self.w,self.u
        u.need(type(i)is str and re.fullmatch(r'N[1-9][0-9]{0,19}',i)is not None,'明确选中原稳定表达式NodeID','E_INPUT')
        x=w.q(p,'node',node_id=i);n=x['node'];u.need(x['program']==p and n['node_id']==i and n['kind']=='expr' and type(n.get('value'))is dict and not n.get('value_omitted') and self.digest(n['value'])==n['node_sha'],'当前精确表达式不存在或超出有界读取','E_SCOPE')
        d=w.q(p,'standard-workbench-definition',definition_id=n['definition_id'])
        u.need(d['program']==p and d['definition_id']==n['definition_id'],'原定义身份不同','E_PIN')
        u.need(d.get('locked_dependency')is False and d.get('role_scoped')is False,'固定库定义只读；只在同一应用自己的普通函数选源或目标','E_READONLY')
        if leaf:u.need(n['value'].get('op')in ('const','ref'),'原V115目标只能是实际标量/引用叶','E_SCOPE')
        return n,d
    def exact_copy(self,p,token):
        x=self.copy;self.u.need(x is not None and x['program']==p and type(token)is str and secrets.compare_digest(token,x['token']),'剪贴板不属于此原确切版本或已失效，请重新复制','E_STALE');return x
    def port_rows(self,d):
        rows=[{'port_id':v['port_identity'],'name':v['name'],'abi_name':v['abi_name'],'type':v['type']}for v in d['ports']]
        self.u.need(len(rows)<=128 and len({x['port_id']for x in rows})==len(rows),'正式端口超出此有界表单','E_BUDGET')
        return rows
    def copy_source(self,p,b):
        w,u,s=self.w,self.u,self.s;w.exact(b,('node_id',));self.reset()
        n,_=self.node(p,b['node_id'])
        with tempfile.TemporaryDirectory(prefix='studio-locked-copy-')as td:
            out=Path(td)/'template.json'
            x=s.cli('locked-copy-view',p,extra=['--node-id',n['node_id'],'--expected-node-sha',n['node_sha'],'--copy-template-output',out])
            u.need(out.is_file() and not out.is_symlink() and out.stat().st_size<=MAX_TEMPLATE,'原V115模板大小/路径不符','E_RESOURCE')
            raw=out.read_bytes();doc=u.parse_json(raw)
        u.need(type(doc)is dict and set(doc)=={'schema','template','template_sha256'} and doc['schema']==SCHEMA and self.digest(doc['template'])==doc['template_sha256']==x['template_sha256'],'原V115模板身份不同','E_PIN')
        t=doc['template']
        u.need(t['source_program']==p and t['source_definition_id']==n['definition_id']==x['definition_id'] and t['selection']=={'kind':'expression','node_id':n['node_id']} and x['node_id']==n['node_id'] and self.digest(t['graph'])==n['node_sha'] and x['external_values']==t['external_values']and x['static_targets']==t['static_targets']and x['node_count']==len(t['nodes']) and x['publication']=='none','原实际选择/剪贴板不同','E_PIN')
        u.need(len(t['external_values'])<=128,'真实外部端口超出此有界表单','E_BUDGET')
        token=secrets.token_hex(32);self.copy={'program':p,'token':token,'raw':raw,'template_sha256':x['template_sha256'],'source_node_id':n['node_id'],'source_definition_id':n['definition_id'],'external_values':x['external_values'],'static_targets':x['static_targets']}
        result={'ok':True,'program':p,'clipboard_ticket':token,'template_sha256':x['template_sha256'],'source_definition_id':n['definition_id'],'source_node_id':n['node_id'],'node_count':x['node_count'],'external_values':x['external_values'],'static_targets':x['static_targets'],'scope':'原V115同一当前应用表达式派生模板；没有复制批准或执行权限'}
        u.need(len(u.canonical(result))<=65536,'有界剪贴板元数据超限','E_BUDGET');return result
    def target(self,p,b):
        w,u=self.w,self.u;w.exact(b,('clipboard_ticket','node_id'));x=self.exact_copy(p,b['clipboard_ticket']);self.clear_pending()
        n,d=self.node(p,b['node_id'],True);ports=self.port_rows(d)
        result={'ok':True,'program':p,'node_id':n['node_id'],'node_sha':n['node_sha'],'definition_id':n['definition_id'],'old_value_json':u.canonical(n['value']).decode(),'destination_ports':ports,'external_values':x['external_values'],'template_sha256':x['template_sha256'],'scope':'正式输入类型精确匹配；局部变量未知不猜'}
        u.need(len(u.canonical(result))<=65536,'有界目标元数据超限','E_BUDGET');return result
    def preview(self,p,b):
        w,u,s=self.w,self.u,self.s;w.exact(b,('clipboard_ticket','node_id','old_node_sha','bindings'));x=self.exact_copy(p,b['clipboard_ticket']);self.clear_pending()
        n,d=self.node(p,b['node_id'],True);u.need(n['node_sha']==b['old_node_sha'],'原目标叶已变化','E_STALE')
        ports={v['port_id']:v['type']for v in self.port_rows(d)};ext={v['source_port_id']:v['type']for v in x['external_values']}
        bs=b['bindings'];u.need(type(bs)is list and len(bs)<=128,'明确逐一绑定实际的外部PortID','E_INPUT')
        seen=set();extra=[]
        for a in bs:
            u.need(type(a)is dict and set(a)=={'source_port_id','kind','value'} and all(type(z)is str for z in a.values()),'仅明确原正式端口或标量连接','E_INPUT')
            i,k,v=a['source_port_id'],a['kind'],a['value'];u.need(i in ext and i not in seen,'每个原外部PortID必须唯一绑定','E_BIND');seen.add(i)
            if k=='port':
                u.need(v in ports,'只允许真实目标函数正式输入PortID','E_BIND')
                u.need(ports[v]==ext[i],'原外部值与目标输入类型不同','E_TYPE')
            else:
                u.need(k in SCALARS and ext[i]==k,'只接受明确类型的整数、布尔或文字；结构值须连接原同型正式端口','E_TYPE')
                u.need(len(v.encode('utf8'))<=4096 and '\x00'not in v,'明确有界标量值','E_RESOURCE')
            extra+=['--bind',i,k,v]
        u.need(seen==set(ext),'每个真实外部PortID都须明确连接，不默认填值','E_PENDING')
        with tempfile.TemporaryDirectory(prefix='studio-locked-paste-')as td:
            t=Path(td)/'template.json';t.write_bytes(x['raw']);rq=Path(td)/'request.json'
            z=s.cli('locked-paste-preview',p,extra=['--node-id',n['node_id'],'--expected-node-sha',n['node_sha'],'--paste-template',t,'--request-output',rq,*extra])
            req=z['request'];u.need(rq.is_file() and not rq.is_symlink() and rq.stat().st_size<=16384 and u.read_json(rq,16384)==req,'原V115原始检查请求不同','E_PIN')
        plan=z['paste_plan']
        u.need(z['program']==p and z['node_id']==n['node_id'] and z['definition_id']==n['definition_id'] and z['old_node_sha256']==n['node_sha']and z['status']=='checked_candidate_execution_pending'and z['runtime_cases']=='not_run_in_preview'and z['publication']=='not_published'and req.get('op')=='standard_replace_node_v1'and req.get('node_id')==n['node_id']and req.get('old_node_sha')==n['node_sha']and req.get('value')==z['new_value']and plan['template_sha256']==x['template_sha256']and plan['template_source_program']==p==plan['verified_source_program']and plan['source_definition_id']==x['source_definition_id']and plan['static_targets']==x['static_targets'],'原V115实际候选身份不同','E_PIN')
        full=w.submit(p,'preview',req)
        u.need(full['program']==p and full['candidate_source_sha256']==z['candidate_source_sha256']and full['preview_token']==z['preview_token'],'原V115与原完整预览不一致','E_PIN')
        mappings=plan['node_mapping']
        u.need(len(mappings)>0 and len([m for m in mappings if m['retained_destination_root']])==1 and any(m['retained_destination_root']and m['target_node_id']==n['node_id'] for m in mappings),'原目标根稳定身份回执不同','E_PIN')
        result={'ok':True,'program':p,'candidate_revision':p['revision']+1,'candidate_source_sha256':full['candidate_source_sha256'],'status':'checked_candidate_execution_pending','runtime_cases':'not_run_in_preview','publication':'NOT_PUBLISHED','commit_available':False,'source_definition_id':x['source_definition_id'],'source_node_id':x['source_node_id'],'definition_id':n['definition_id'],'node_id':n['node_id'],'template_sha256':x['template_sha256'],'old_value_json':u.canonical(z['old_value']).decode(),'new_value_json':u.canonical(z['new_value']).decode(),'node_mapping':mappings,'static_targets':plan['static_targets'],'explicit_bindings':[{'source_port_id':v['source_port_id'],'value_json':u.canonical(v['value']).decode()}for v in plan['explicit_bindings']]}
        if s.allow_commit:
            t=secrets.token_hex(32);self.pending={'ticket':t,'program':p,'template_sha256':x['template_sha256'],'req':req,'token':full['preview_token'],'candidate':full['candidate_source_sha256']}
            result.update(commit_available=True,commit_ticket=t)
        u.need(len(u.canonical(result))<=65536,'有界原候选元数据超限','E_BUDGET');return result
    def commit(self,p,b):
        w,u,s=self.w,self.u,self.s;w.exact(b,('clipboard_ticket','commit_ticket','decision'));x=self.exact_copy(p,b['clipboard_ticket'])
        u.need(s.allow_commit,'本机默认只读预览，未授权当前应用小提交','E_READONLY')
        v=self.pending
        u.need(v is not None and v['program']==p and v['template_sha256']==x['template_sha256'] and type(b['commit_ticket'])is str and secrets.compare_digest(b['commit_ticket'],v['ticket']),'原确切候选已变化、未预览或票据已使用','E_STALE')
        u.need(b['decision']=='commit_exact_locked_paste','须明确确认同一候选','E_INPUT')
        self.clear_pending()
        out=w.submit(p,'commit',v['req'],v['token'])
        u.need(out['previous_program']==p and out['program']['source_sha256']==v['candidate'] and out['status']=='original_gate_tested_and_committed','原Gate/CAS新权威身份不同','E_PIN')
        self.reset();return {**out,'publication':'ACCEPTED_LOCAL_WORKSPACE_ONLY','external_run_or_approval_granted':False}
    def invoke(self,p,b):
        self.active(p);a=b['action']
        if a=='locked-clipboard-copy':return self.copy_source(p,b)
        if a=='locked-clipboard-target':return self.target(p,b)
        if a=='locked-clipboard-preview':return self.preview(p,b)
        self.u.need(a=='locked-clipboard-commit','明确锁库剪贴板操作');return self.commit(p,b)
