#!/usr/bin/env python3
"""Bind desktop learning workbench (native Tk, no browser/server authority).
All execution, source identity, independent policy and acceptance are original
local Bind CLI operations. No persisted project model or guessed scope.
"""
from __future__ import annotations
import argparse,hashlib,json,os,re,stat,subprocess,sys,tempfile,uuid,threading,queue,copy
from pathlib import Path

STANDARD='bind-0.1'
GRAPH='standard-0.1-workbench-direct-graph-move'
PURE_READ={GRAPH,'standard-0.1-workbench-direct-large','standard-0.1-workbench-direct','standard-0.1-workbench-direct-callable'}
TEMPLATES={'hello':'第一个程序：Hello Bind','add':'加法：两个输入','graph':'图形函数与小提交'}
APPROVAL={'hello':'hello-exact-v1','add':'add-three-cases-v1','graph':'graph-four-cases-v1'}
MAX_OUTPUT=8*1024*1024
class IDEError(ValueError):
    def __init__(self,code,message,receipt=None):super().__init__(message);self.code=code;self.receipt=receipt

def need(ok,code,message):
    if not ok:raise IDEError(code,message)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(x):return hashlib.sha256(canonical(x)).hexdigest()
def shahex(x):return isinstance(x,str) and re.fullmatch(r'[0-9a-f]{64}',x)is not None
def safe_pin(x):
    need(isinstance(x,dict) and set(x)=={'store_id','revision','snapshot_sha256','source_schema','source_sha256'}and isinstance(x['store_id'],str)and type(x['revision'])is int and x['revision']>=1 and x['source_schema']=='bind-standard-bundle-v0.1'and shahex(x['snapshot_sha256'])and shahex(x['source_sha256']),'E_PIN','原 ProgramPin 不完整')
    return x

def read_json(path,limit=65536):
    def pairs(xs):
        out={}
        for k,v in xs:
            need(k not in out,'E_INPUT','重复 JSON key');out[k]=v
        return out
    def constant(x):raise IDEError('E_INPUT','不支持非有限 JSON 数字')
    fd=os.open(Path(path),os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK)
    with os.fdopen(fd,'rb')as f:
        st=os.fstat(f.fileno());need(stat.S_ISREG(st.st_mode)and st.st_size<=limit,'E_INPUT','需要有界普通本地文件');raw=f.read(limit+1)
    need(len(raw)<=limit,'E_INPUT','文件太大');return json.loads(raw,object_pairs_hook=pairs,parse_constant=constant)
def scalar_kind(value):
    if type(value)is bool:return 'bool'
    if type(value)is int:return 'i64'
    if type(value)is str:return 'text'
    return None

def typed_value(kind,text):
    """Human text field -> exact supported scalar; no expression evaluation."""
    if kind=='bool':
        need(text in ('true','false'),'E_TYPE','布尔值请选择 true 或 false');return text=='true'
    if kind=='i64':
        need(isinstance(text,str)and re.fullmatch(r'-?(0|[1-9][0-9]{0,18})',text)is not None,'E_TYPE','输入整数，不支持表达式或小数')
        v=int(text);need(-(1<<63)<=v<(1<<63),'E_TYPE','整数超出 i64 范围');return v
    if kind=='text':
        need(isinstance(text,str)and len(text.encode('utf8'))<=4096,'E_TYPE','文本须为不超过4096字节的 UTF-8');return text
    raise IDEError('E_SCOPE','此桌面学习入口只编辑整数、布尔值和文本')

def display_scalar(x):
    if type(x)is bool:return 'true' if x else 'false'
    return str(x) if type(x) in (str,int) else json.dumps(x,ensure_ascii=False)

def node_label(value,kind):
    if kind=='block':return '操作组'
    if not isinstance(value,dict):return kind
    op=value.get('op','未知操作')
    if op=='const':return '常量：'+display_scalar(value.get('value'))[:80]
    if op=='ref':return '引用：'+str(value.get('id',''))
    if op=='call':return '调用：'+str(value.get('target',''))
    if op=='prim':return '运算：'+str(value.get('name',''))
    if op=='bind':return '绑定：'+str(value.get('target',''))
    if op=='end':return '返回'
    if op=='activate':return '条件执行：'+str(value.get('mode',''))
    if op=='match':return '类型分支'
    return str(op)

class DesktopController:
    """Headless testable UI controller; all authority calls remain original CLI."""
    def __init__(self,bind:Path):
        self.bind=Path(bind).resolve(strict=True);need(self.bind.is_file()and os.access(self.bind,os.X_OK),'E_INSTALL','需要已安装的本机 Bind CLI')
        self.root=self.bind.parent.parent;self.directory=None;self.pin_path=None;self.pin=None;self.cap=None;self.nav=None;self.current_definition=None;self.view=None;self.pending=None;self.edit_enabled=False;self.stale=False;self.clipboard=None
        self.info=self._call(None,'project','doctor',allow_stale=False)
        need(Path(self.info.get('current_cli','')).resolve()==self.bind,'E_INSTALL','不是当前精确安装 CLI')
    def _call(self,cwd,*args,allow_stale=True):
        try:
            z=subprocess.run([str(self.bind),*map(str,args)],cwd=cwd,capture_output=True,timeout=120,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
            need(len(z.stdout)<=MAX_OUTPUT,'E_RESOURCE','原 CLI 输出超出桌面学习器范围')
            x=json.loads(z.stdout);need(isinstance(x,dict),'E_ENGINE','原 CLI 回执无效')
        except subprocess.TimeoutExpired as e:raise IDEError('E_RESOURCE','原 CLI 操作超时，未确认结果；检查明确原版本后再继续')from e
        except (OSError,json.JSONDecodeError)as e:raise IDEError('E_ENGINE','原 CLI 不可用或没有有效回执')from e
        if z.returncode or x.get('ok')is not True:
            code=str(x.get('code','E_ENGINE'))
            if allow_stale and code in ('E_STALE','E_PIN_PUBLISH_AFTER_COMMIT'):
                self.stale=True;self.pending=None;self.edit_enabled=False;self.clipboard=None
            raise IDEError(code,str(x.get('error',x.get('message','原 CLI 拒绝'))),x)
        return x
    def _outside(self,path):
        p=Path(path).resolve();need(not p.is_relative_to(self.root),'E_SCOPE','使用工具链安装目录之外的项目目录');return p
    def describe_demo(self,template):
        need(template in TEMPLATES,'E_INPUT','请选择已实现的练习')
        x=self._call(None,'project','new','--standard',STANDARD,'--template',template,'--describe',allow_stale=False)
        need(x.get('template')==template and x.get('practice_policy')==APPROVAL[template]and x.get('approval_granted')is False and x.get('files_created')is False and x.get('not_production_approval')is True,'E_PIN','原独立练习规则回执不符')
        return x
    def create_demo(self,template,directory,descriptor,confirmed):
        need(confirmed is True,'E_APPROVAL','先阅读并明确同意这份合成练习规则')
        need(not os.path.lexists(directory),'E_OUTPUT','请选择新的项目目录，不可覆盖，包括符号链接');dest=self._outside(directory);need(dest.parent.is_dir()and not os.path.lexists(dest),'E_OUTPUT','请选择新的项目目录，不可覆盖')
        current=self.describe_demo(template);need(current==descriptor,'E_STALE','练习规则变化，重新确认')
        x=self._call(None,'project','new','--standard',STANDARD,'--template',template,'--directory',dest,'--demo-policy',current['practice_policy'],allow_stale=False)
        need(x.get('approval_granted')is True and x.get('not_production_approval')is True and safe_pin(x['program']),'E_GATE','原练习接受回执不符')
        try:self.open_project(dest,Path(x['pin_file']))
        except IDEError as e:raise IDEError('E_VIEW_AFTER_CREATE','原练习已经接受；当前桌面不能打开，请不要重复创建。'+str(e),x)from e
        return x
    def plan_folder(self,directory):
        d=self._outside(directory);need(d.is_dir(),'E_INPUT','请选择已有规范源和独立规则的目录')
        rules=self._call(d,'project','rules',allow_stale=False);plan=self._call(d,'project','plan',allow_stale=False)
        need(rules.get('approval_granted')is False and plan.get('approval_granted')is False and plan.get('business_accepted')is False and plan.get('workspace_created')is False and plan.get('policy_sha256')==rules.get('policy_sha256')and shahex(plan.get('source_sha256')),'E_PIN','原计划/规则回执不同')
        return {'rules':rules,'plan':plan}
    def start_folder(self,directory,offered,confirmed):
        need(confirmed is True,'E_APPROVAL','明确同意实际独立业务规则后才能创建')
        d=self._outside(directory);latest=self.plan_folder(d);need(latest==offered,'E_STALE','规范源或独立规则变化，重新读取并确认')
        need(latest['plan']['selection']=='ordinary','E_SCOPE','此桌面初版仅创建可显示的普通范围；该已支持角色执行范围仍可使用原 bind project start。未创建工程。')
        x=self._call(d,'project','start','--approved-spec-sha256',latest['plan']['policy_sha256'],allow_stale=False)
        p=safe_pin(x['program']);need(p['source_sha256']==latest['plan']['source_sha256']and x['gate']['status']=='tested'and x['gate']['spec_sha']==latest['plan']['policy_sha256'],'E_GATE','原实际接受回执与确认计划不符')
        try:self.open_project(d,Path(x['local_pin_file']))
        except IDEError as e:raise IDEError('E_VIEW_AFTER_CREATE','原工程已经接受；当前桌面不能打开，请不要重复创建。'+str(e),x)from e
        return x
    def _query_at(self,d,pp,pin,req,allow_stale=True):
        x=self._call(d,'query','--standard',STANDARD,'--workspace',d/'workspace.json','--pin',pp,'--request',canonical(req).decode(),allow_stale=allow_stale)
        need(x.get('program')==pin,'E_PIN','原查询未绑定同一精确 ProgramPin');return x
    def open_project(self,directory,pin=None):
        d=self._outside(directory);pp=Path(pin or d/'pin.json').resolve();need(d.is_dir()and (d/'workspace.json').is_file()and pp.is_file()and pp.is_relative_to(d),'E_INPUT','选择已接受工程目录及其明确 Pin 文件')
        p=safe_pin(read_json(pp));cap=self._call(d,'project','doctor','--workspace',d/'workspace.json','--pin',pp,allow_stale=False)
        need(cap.get('program')==p and cap['capabilities']['capability_query_read_only']is True and cap['capabilities']['authorization_granted']is False,'E_PIN','原已接受能力与精确版本不符')
        nav=self._query_at(d,pp,p,{'relation':'standard-workbench-navigation','offset':0,'limit':48,'max_bytes':65536},allow_stale=False)
        self.directory=d;self.pin_path=pp;self.pin=p;self.cap=cap['capabilities'];self.nav=nav;self.pending=None;self.edit_enabled=False;self.stale=False;self.current_definition=None;self.view=None;self.clipboard=None
        return nav
    def current_pin(self,confirmed):
        need(self.directory is not None and confirmed is True,'E_APPROVAL','明确读取实际当前版本并保存到新的 Pin 文件')
        pp=self.directory/('pin-current-'+uuid.uuid4().hex+'.json');x=self._call(self.directory,'project','current-pin','--output',pp,allow_stale=False)
        need(pp.is_file(),'E_PIN','原当前 Pin 未写出');return self.open_project(self.directory,pp)
    def _active(self):
        need(self.directory is not None and self.pin is not None,'E_SCOPE','先打开或创建工程')
        need(not self.stale,'E_STALE','已打开版本失效；明确读取当前版本，不自动切换')
    def query(self,req):self._active();return self._query_at(self.directory,self.pin_path,self.pin,req)
    def features(self,name):return self.cap and any(f.get('id')==name and f.get('status')=='requires_explicit_request_and_original_gate'for f in self.cap['features'])
    def is_pure_learning(self):return self.cap and self.cap.get('engineering_scope')in PURE_READ and self.cap.get('execution_scope_schema')is None
    def next_navigation(self):
        self._active();off=self.nav.get('next_offset');need(off is not None,'E_QUERY','没有下一页');self.nav=self.query({'relation':'standard-workbench-navigation','offset':off,'limit':48,'max_bytes':65536});return self.nav
    def definition(self,fid,cursor=None):
        self._active();need(isinstance(fid,str),'E_REFERENCE','选择实际函数');meta=self.query({'relation':'standard-workbench-definition','definition_id':fid,'max_bytes':65536});body=self.query({'relation':'standard-definition','definition_id':fid,'max_bytes':65536});req={'relation':'node-list','definition_id':fid,'max_bytes':65536}
        if cursor is not None:req['cursor']=cursor
        page=self.query(req);src=body['source_object'];need(meta['definition_sha256']==body['definition_sha256']==sha(src),'E_PIN','实际函数源与身份不符');rows=[]
        for n in page['nodes']:
            need(n['definition_id']==fid and shahex(n['node_sha']),'E_PIN','实际节点身份不符');v=src
            for seg in n['path']:v=v[seg]
            need(sha(v)==n['node_sha'],'E_PIN','原节点路径与源字节不同')
            rows.append({**n,'value':v,'label':node_label(v,n['kind'])})
        # Edges are *source nesting*, never inferred control or data flow.
        for n in rows:
            parents=[p for p in rows if len(p['path'])<len(n['path']) and n['path'][:len(p['path'])]==p['path']]
            n['parent_id']=max(parents,key=lambda p:len(p['path']))['node_id']if parents else None
        refs=self.query({'relation':'standard-refs','definition_id':fid,'max_bytes':65536})
        self.current_definition=fid;self.view={'meta':meta,'nodes':rows,'next_cursor':page.get('next_cursor'),'total':page.get('total'),'references':refs};self.pending=None
        return self.view
    def run_fields(self):
        self._active();need(self.is_pure_learning()and self.features('interpreted_execution'),'E_SCOPE','此桌面学习器仅执行已核验的普通纯值入口，其他范围不自动授权')
        e=self.nav['entry'];m=self.query({'relation':'standard-workbench-definition','definition_id':e,'max_bytes':65536});fields=m['ports'];need(all(p['type']in ('i64','bool','text')for p in fields),'E_SCOPE','本桌面入口目前只提供整数、布尔和文本的表单')
        return fields
    def run(self,fields,confirmed):
        need(confirmed is True,'E_APPROVAL','每次明确执行当前入口');types={p['abi_name']:p['type']for p in self.run_fields()};need(set(fields)==set(types),'E_INPUT','输入项与实际入口参数不符');args={k:typed_value(types[k],v)for k,v in fields.items()};x=self._call(self.directory,'project','run','--pin',self.pin_path,'--args',canonical(args).decode());need(x.get('program')==self.pin,'E_PIN','原运行回执不属于此版本');return x
    def compile(self,output,confirmed):
        self._active();need(confirmed is True and self.is_pure_learning()and self.features('native_compile'),'E_SCOPE','仅明确请求编译当前普通纯值工程')
        need(not os.path.lexists(output),'E_OUTPUT','请选择新的输出文件，不覆盖已有文件或符号链接');out=self._outside(output);need(out.parent.is_dir()and not os.path.lexists(out),'E_OUTPUT','请选择新的输出文件，不覆盖已有文件');x=self._call(self.directory,'project','compile','--pin',self.pin_path,'--output',out);need(x.get('program')==self.pin,'E_PIN','原编译回执不属于此版本');return x
    def enable_edit(self,confirmed):
        self._active();need(confirmed is True and self.is_pure_learning()and self.cap['engineering_scope']==GRAPH and self.features('leaf_edit'),'E_SCOPE','仅明确开启当前普通图工程小提交');self.edit_enabled=True;self.pending=None
    def _edit(self):self._active();need(self.edit_enabled and self.cap['engineering_scope']==GRAPH and self.features('leaf_edit'),'E_READONLY','默认只读；需明确开启此普通图工程编辑')
    def _preview(self,req):
        with tempfile.TemporaryDirectory(prefix='bind-desktop-request-')as td:
            p=Path(td)/'request.json';p.write_bytes(canonical(req));x=self._call(self.directory,'project','preview','--pin',self.pin_path,'--request-file',p);v=x['preview']
        need(v.get('program')==self.pin and v.get('editor_profile')==GRAPH and v.get('request')==req and v.get('status')=='checked_candidate_execution_pending'and v.get('runtime_cases')=='not_run_in_preview'and v.get('candidate_revision')==self.pin['revision']+1 and v.get('approved_spec_sha256')==self.cap['approved_policy_sha256']and v.get('approval_impact',{}).get('pending_approval')is False and shahex(v.get('preview_token'))and shahex(v.get('candidate_source_sha256')),'E_PIN','真实预览或原批准不同，拒绝')
        return v
    def preview_leaf(self,node_id,text):
        self._edit();self.pending=None;need(self.view is not None,'E_SCOPE','先选择函数和常量节点');rows=[r for r in self.view['nodes']if r['node_id']==node_id];need(len(rows)==1,'E_REFERENCE','选择当前实际节点');r=rows[0];n=self.query({'relation':'node','node_id':node_id});actual=n['node'];need(actual['node_sha']==r['node_sha']and canonical(actual['value'])==canonical(r['value'])and actual['definition_id']==self.current_definition,'E_PIN','原节点已变化');v=actual['value'];need(isinstance(v,dict)and set(v)=={'op','value'}and v['op']=='const','E_SCOPE','本桌面只改已有常量叶，不推断业务');kind=scalar_kind(v['value']);need(kind is not None,'E_TYPE','仅整数、布尔、文本常量');value=typed_value(kind,text);need(type(value)is type(v['value'])and value!=v['value'],'E_INPUT','请输入不同的同类型值');req={'op':'standard_replace_leaf_v1','node_id':node_id,'old_node_sha':actual['node_sha'],'value':{'op':'const','value':value}};preview=self._preview(req);self.pending={'request':req,'preview':preview,'old':v['value'],'new':value,'node_id':node_id};return {'node_id':node_id,'old':v['value'],'new':value,'candidate_revision':preview['candidate_revision'],'approval_unchanged':True,'original_gate_pending':True}
    def _selected_leaf(self,node_id):
        self._active();need(self.view is not None,'E_SCOPE','先选择实际函数和叶节点')
        rows=[r for r in self.view['nodes'] if r['node_id']==node_id]
        need(len(rows)==1,'E_REFERENCE','选择当前页实际节点')
        r=rows[0];actual=self.query({'relation':'node','node_id':node_id})['node']
        need(actual['node_sha']==r['node_sha'] and canonical(actual['value'])==canonical(r['value']) and actual['definition_id']==self.current_definition,'E_STALE','实际节点变化，重新选择')
        need(actual['kind']=='expr' and actual['value'].get('op') in ('const','ref'),'E_SCOPE','选择已有标量字面值或引用叶')
        return actual
    def draft_function(self,node_id,member,name,parameter,kind):
        """One explicit private identity function connected to one actual selected leaf."""
        self._edit();self.pending=None
        need(self.features('private_definition_lifecycle'),'E_SCOPE','当前原工程不支持私有函数生命周期')
        leaf=self._selected_leaf(node_id);meta=self.view['meta']
        need(meta.get('locked_dependency')is False and meta.get('role_scoped')is False,'E_SCOPE','仅现有普通自有函数')
        need(kind in ('i64','bool','text'),'E_TYPE','请选择真实标量类型')
        for n in (member,parameter):need(type(n)is str and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,127}',n) is not None,'E_INPUT','函数身份/参数名须为有效明确标识符')
        need(type(name)is str and bool(name.strip()) and len(name.encode())<=256,'E_INPUT','明确函数显示名')
        design={**meta['placement'],'member_id':member,'display_name':name,'returns':kind,'parameters':[{'name':parameter,'type':kind}]}
        x=self.query({'relation':'standard-definition-add-draft','design':design});d=x['draft']
        need(shahex(x['draft_sha256']) and d['design']==design and len(d['ports'])==1 and len(d['port_display_order'])==1,'E_PIN','原函数草案身份异常')
        pid=d['port_display_order'][0];need(d['ports'][pid]['type']==kind and d['ports'][pid]['name']==parameter,'E_PIN','原新端口不符')
        choices=[{'id':v['port_identity'],'name':v['name'],'type':v['type']} for v in meta['ports'] if v['type']==kind]
        return {'program':self.pin.copy(),'node_id':node_id,'old_node_sha':leaf['node_sha'],'design':design,'draft_sha256':x['draft_sha256'],'definition_id':d['definition_id'],'new_port_id':pid,'kind':kind,'caller_ports':choices}
    def preview_function(self,offered,binding_kind,binding_text):
        self._edit();self.pending=None
        need(isinstance(offered,dict) and offered.get('program')==self.pin,'E_STALE','旧函数草案，重新选择')
        d=offered['design'];param=d['parameters'][0]
        current=self.draft_function(offered['node_id'],d['member_id'],d['display_name'],param['name'],offered['kind'])
        need(current==offered,'E_STALE','原叶或函数草案已变化')
        if binding_kind=='port':
            need(any(v['id']==binding_text for v in current['caller_ports']),'E_SCOPE','仅明确选择同函数同类型正式PortID')
            value={'op':'ref','id':binding_text}
        elif binding_kind=='literal':value={'op':'const','value':typed_value(current['kind'],binding_text)}
        else:raise IDEError('E_PENDING','明确选择正式端口或填写字面值')
        pid=current['new_port_id'];req={'op':'standard_definition_add_v1','design':d,'draft_sha256':current['draft_sha256'],'body':[{'op':'end','value':{'op':'ref','id':pid}}],'connections':[{'node_id':current['node_id'],'old_node_sha':current['old_node_sha'],'bindings':[{'port_id':pid,'value':value}]}]}
        v=self._preview(req);c=v['change']
        need(c['definition_id']==current['definition_id'] and len(c['connected_calls'])==1 and c['connected_calls'][0]['node_id']==current['node_id'],'E_PIN','原函数连接回执不符')
        self.pending={'request':req,'preview':v}
        return {'definition_id':current['definition_id'],'node_id':current['node_id'],'port_id':pid,'binding':value,'candidate_revision':v['candidate_revision'],'candidate_source_sha256':v['candidate_source_sha256'],'approval_unchanged':True,'original_gate_pending':True,'change':c}
    def expand_call(self,node_id):
        self._active();need(self.view is not None,'E_SCOPE','先选择真实调用')
        rows=[r for r in self.view['nodes'] if r['node_id']==node_id];need(len(rows)==1,'E_REFERENCE','选择当前实际节点')
        r=rows[0];a=self.query({'relation':'node','node_id':node_id})['node']
        need(a['definition_id']==self.current_definition and a['node_sha']==r['node_sha'] and canonical(a['value'])==canonical(r['value']),'E_STALE','原调用身份已变化')
        v=a['value'];need(isinstance(v,dict) and v.get('op')=='call' and type(v.get('target'))is str,'E_SCOPE','只展开明确静态DefID调用')
        return self.definition(v['target'])
    def copy_expression(self,node_id):
        """Original same-Store, same ProgramPin typed expression graph template."""
        self._edit();self.pending=None;self.clipboard=None
        need(self.features('local_graph_clipboard'),'E_SCOPE','当前原图工程无同工程剪贴板能力')
        need(self.view is not None,'E_REFERENCE','先选当前实际表达式')
        rows=[r for r in self.view['nodes'] if r['node_id']==node_id]
        need(len(rows)==1 and rows[0]['kind']=='expr','E_SCOPE','只复制实际表达式子树')
        r=rows[0];a=self.query({'relation':'node','node_id':node_id})['node']
        need(a['kind']=='expr' and a['definition_id']==self.current_definition and a['node_sha']==r['node_sha'] and canonical(a['value'])==canonical(r['value']),'E_STALE','原表达式变化，请重读')
        sel={'kind':'expression','node_id':node_id};x=self.query({'relation':'standard-copy-graph','selection':sel});t=x['template']
        need(t['schema']=='bind-graph-control-clipboard-template-v2' and t['source_program']==self.pin and t['selection']==sel and t['source_definition_id']==self.current_definition and t['kind']=='expression' and sha(t)==x['template_sha256'],'E_PIN','原剪贴板来源/指纹不符')
        need(len(t['nodes'])>0 and len(t['nodes'])<=256,'E_BUDGET','桌面子树超出原有界范围')
        self.clipboard={'template':copy.deepcopy(t),'template_sha256':x['template_sha256']}
        return copy.deepcopy(self.clipboard)
    def paste_destination(self,block_id):
        self._edit();self.pending=None
        need(self.clipboard is not None,'E_PENDING','先 Ctrl+C 复制实际表达式')
        t=self.clipboard['template'];need(t['source_program']==self.pin and t['schema']=='bind-graph-control-clipboard-template-v2' and sha(t)==self.clipboard['template_sha256'],'E_STALE','剪贴板不是当前精确模板，重新复制')
        need(not t['unknown_external'],'E_PENDING','外部局部引用类型/身份未知，不猜值')
        need(self.view is not None,'E_SCOPE','选择实际目标函数和块')
        rows=[r for r in self.view['nodes'] if r['node_id']==block_id]
        need(len(rows)==1 and rows[0]['kind']=='block','E_SCOPE','选择实际目标操作组 BlockID')
        b=self.query({'relation':'standard-block','block_id':block_id})
        need(b['definition_id']==self.current_definition and b['block_sha256']==rows[0]['node_sha'] and b['path']==rows[0]['path'],'E_STALE','原目标块变化')
        ids=[z['statement_id'] for z in b['statements']]
        gaps=[{'index':i,'previous_statement_id':ids[i-1]if i else None,'next_statement_id':ids[i]if i<len(ids)else None}for i in range(len(ids)+1)]
        meta=self.view['meta'];need(meta['locked_dependency']is False and meta['role_scoped']is False,'E_SCOPE','只粘贴到现自有普通定义')
        need(all(v['type'] in ('i64','bool','text') for v in t['external_values']),'E_SCOPE','桌面剪贴板外部值只支持明确标量')
        ports=[{'id':v['port_identity'],'name':v['name'],'type':v['type']}for v in meta['ports']]
        return {'program':self.pin.copy(),'template_sha256':self.clipboard['template_sha256'],'block_id':block_id,'definition_id':b['definition_id'],'block_sha256':b['block_sha256'],'gaps':gaps,'external_values':copy.deepcopy(t['external_values']),'destination_ports':ports,'static_targets':copy.deepcopy(t['static_targets'])}
    def preview_paste(self,offered,gap,bindings):
        self._edit();self.pending=None
        need(isinstance(offered,dict) and offered.get('program')==self.pin,'E_STALE','旧目标草案，重新读取')
        cur=self.paste_destination(offered['block_id']);need(cur==offered,'E_STALE','剪贴板或原目标邻接变化')
        need(type(gap)is int and 0<=gap<len(cur['gaps']),'E_INPUT','明确选择真实目标间隙')
        fields={v['source_port_id']:v for v in cur['external_values']};need(type(bindings)is dict and set(bindings)==set(fields),'E_PENDING','每个原外部正式端口都须明确补线')
        external=[]
        for sid,v in fields.items():
            z=bindings[sid];need(type(z)is dict and set(z)=={'mode','value'},'E_PENDING','明确端口或字面值')
            if z['mode']=='port':
                need(any(x['id']==z['value'] and x['type']==v['type'] for x in cur['destination_ports']),'E_SCOPE','目标端口未确认或类型不一致')
                expr={'op':'ref','id':z['value']}
            elif z['mode']=='literal':expr={'op':'const','value':typed_value(v['type'],z['value'])}
            else:raise IDEError('E_PENDING','明确端口或字面值')
            external.append({'source_port_id':sid,'value':expr})
        dest={'block_id':cur['block_id'],'old_block_sha':cur['block_sha256'],**{k:v for k,v in cur['gaps'][gap].items()if k!='index'}}
        t=self.clipboard['template'];design={'template':copy.deepcopy(t),'template_sha256':cur['template_sha256'],'destination':dest,'external_bindings':external}
        x=self.query({'relation':'standard-paste-graph-draft','design':design});d=x['draft']
        need(d['schema']=='bind-graph-control-clipboard-paste-draft-v2' and d['program']==self.pin and d['design']==design and sha(d)==x['draft_sha256'],'E_PIN','原粘贴草案身份不符')
        req={'op':'standard_paste_graph_v1','design':design,'draft_sha256':x['draft_sha256']}
        v=self._preview(req);c=v['change'];a=c['audit']
        need(c['operation']=='paste_graph' and a['approval_copied']is False and a['template_sha256']==cur['template_sha256'] and a['source_program']==self.pin and a['destination']==dest,'E_PIN','原粘贴候选/来源不符')
        source_ids={z['source_node_id'] for z in t['nodes']};old={z['source_node_id'] for z in a['node_mapping']};new=[z['new_node_id'] for z in a['node_mapping']]
        need(old==source_ids and len(new)==len(old)==len(set(new)) and not (set(new)&source_ids) and set(new)<=set(a['allocated_node_ids']) and a['expression_result_binding'] is not None,'E_PIN','原新节点身份/表达式绑定异常')
        self.pending={'request':req,'preview':v}
        return {'candidate_revision':v['candidate_revision'],'candidate_source_sha256':v['candidate_source_sha256'],'audit':copy.deepcopy(a),'original_gate_pending':True,'approval_unchanged':True}
    def commit(self,confirmed):
        self._edit();need(confirmed is True and self.pending is not None,'E_APPROVAL','请先复核此精确预览并单独确认提交');p=self.pending;self.pending=None;v=self._preview(p['request']);old=p['preview']
        if not all(v[k]==old[k]for k in ('preview_token','candidate_source_sha256','approved_spec_sha256','candidate_revision')):
            self.stale=True;self.edit_enabled=False;raise IDEError('E_STALE','候选或原批准变化，不能提交')
        oldpin=self.pin;newpath=self.directory/('pin-r'+str(oldpin['revision']+1)+'-'+uuid.uuid4().hex+'.json')
        with tempfile.TemporaryDirectory(prefix='bind-desktop-request-')as td:
            q=Path(td)/'request.json';q.write_bytes(canonical(p['request']));x=self._call(self.directory,'project','commit','--pin',self.pin_path,'--request-file',q,'--preview-token',v['preview_token'],'--next-pin',newpath)
        # A successful original commit might already have published even if
        # the receipt is unexpected. Block retry on old Pin until exact open.
        self.stale=True;self.edit_enabled=False
        new=safe_pin(x['program']);g=x['gate'];need(x.get('previous_program')==oldpin and new['store_id']==oldpin['store_id']and new['revision']==oldpin['revision']+1 and new['source_sha256']==v['candidate_source_sha256']and g['status']=='tested'and g['spec_sha']==v['approved_spec_sha256']and g['program_sha']==new['source_sha256']and len(g['cases'])>0 and newpath.is_file()and read_json(newpath)==new,'E_GATE','原提交回执或新 Pin 与确认不符；请明确核查当前版本');self.open_project(self.directory,newpath);return x

def raise_error(e):raise e

class DesktopWorker:
    """Single controller operation on a worker; result consumption only by UI owner.
    No Tk object is ever passed to the worker. No cancellation or second job.
    """
    def __init__(self):
        self.owner=threading.get_ident();self.thread=None;self.results=queue.Queue(maxsize=1)
    @property
    def busy(self):return self.thread is not None
    def _owner(self):need(threading.get_ident()==self.owner,'E_SCOPE','仅界面主线程调度')
    def submit(self,operation):
        self._owner();need(not self.busy,'E_BUSY','原操作尚未返回；不要重复执行')
        def work():
            try:r=(True,operation())
            except Exception as e:r=(False,e)
            self.results.put(r)
        self.thread=threading.Thread(target=work,name='bind-desktop-operation',daemon=False)
        try:self.thread.start()
        except Exception:self.thread=None;raise
    def poll(self):
        self._owner()
        if not self.busy or self.thread.is_alive():return None
        self.thread.join();self.thread=None
        try:return self.results.get_nowait()
        except queue.Empty:return (False,IDEError('E_ENGINE','原操作返回不可确认，请明确核查版本'))

class DesktopWindow:
    """Native Tk widgets. This class never starts Studio or a web browser."""
    def __init__(self,root,controller):
        import tkinter as tk
        from tkinter import ttk,filedialog,messagebox,simpledialog
        self.tk,self.ttk,self.files,self.msg,self.ask=tk,ttk,filedialog,messagebox,simpledialog
        self.root,self.c=root,controller;self.selected=None
        self.worker=DesktopWorker();root.protocol("WM_DELETE_WINDOW",self.close_window)
        root.title('Bind 0.1 · 桌面学习工作台');root.geometry('1100x740');root.minsize(800,520)
        bar=ttk.Frame(root,padding=8);bar.pack(fill='x');self.template=tk.StringVar(value='graph');ttk.Combobox(bar,textvariable=self.template,values=tuple(TEMPLATES),state='readonly',width=9).pack(side='left')
        for name,fn in [('新建练习',self.new_demo),('检查/创建新工程',self.new_project),('打开已接受工程',self.open_folder),('读取当前版本',self.latest),('运行入口',self.run_program),('编译',self.compile_program),('开启图编辑',self.enable)]:ttk.Button(bar,text=name,command=lambda fn=fn:self.perform(fn)).pack(side='left',padx=2)
        self.status=tk.StringVar(value='默认只读 · 选择练习或打开已接受工程');ttk.Label(root,textvariable=self.status,wraplength=1000,padding=8).pack(fill='x')
        pane=ttk.Panedwindow(root,orient='horizontal');pane.pack(fill='both',expand=True,padx=8,pady=4)
        left=ttk.Frame(pane);pane.add(left,weight=1);ttk.Label(left,text='实际函数目录（分页）').pack(anchor='w');self.functions=tk.Listbox(left,exportselection=False,width=38);self.functions.pack(fill='both',expand=True);self.functions.bind('<<ListboxSelect>>',lambda e:self.perform(self.choose_function));ttk.Button(left,text='更多函数',command=lambda:self.perform(self.next_functions)).pack(fill='x');self.fids=[]
        mid=ttk.Frame(pane);pane.add(mid,weight=3);self.title=tk.StringVar(value='选一个函数');ttk.Label(mid,textvariable=self.title,wraplength=640).pack(fill='x');ttk.Label(mid,text='图中连线仅表示规范源结构包含，不是推测的数据流。').pack(anchor='w');cf=ttk.Frame(mid);cf.pack(fill='both',expand=True);self.canvas=tk.Canvas(cf,background='#f5f8fb',highlightthickness=0,width=580);sb=ttk.Scrollbar(cf,orient='vertical',command=self.canvas.yview);self.canvas.configure(yscrollcommand=sb.set,takefocus=True);self.canvas.bind('<Control-c>',lambda e:self.clip_key(self.copy_graph));self.canvas.bind('<Control-v>',lambda e:self.clip_key(self.paste_graph));self.canvas.pack(side='left',fill='both',expand=True);sb.pack(side='right',fill='y');ttk.Button(mid,text='更多操作节点',command=lambda:self.perform(self.next_nodes)).pack(fill='x')
        detail=ttk.Frame(pane);pane.add(detail,weight=2);ttk.Label(detail,text='实际节点 / 参数 / 结果').pack(anchor='w');self.details=tk.Text(detail,height=19,width=37,wrap='word',state='disabled');self.details.pack(fill='both',expand=True);ttk.Button(detail,text='预览同类型常量修改',command=lambda:self.perform(self.preview)).pack(fill='x');ttk.Button(detail,text='新建函数并连接选中叶',command=lambda:self.perform(self.new_function)).pack(fill='x');ttk.Button(detail,text='展开真实调用函数',command=lambda:self.perform(self.expand)).pack(fill='x');ttk.Button(detail,text='复制表达式 Ctrl+C',command=lambda:self.perform(self.copy_graph)).pack(fill='x');ttk.Button(detail,text='粘贴到操作组 Ctrl+V',command=lambda:self.perform(self.paste_graph)).pack(fill='x');ttk.Button(detail,text='确认原门禁提交',command=lambda:self.perform(self.commit)).pack(fill='x')
    def close_window(self):
        if self.worker.busy:
            self.msg.showinfo('请等待原操作','正在执行原 Bind 操作，不能关闭并假定提交已取消。等待实际回执后再关闭。',parent=self.root);return
        self.root.destroy()
    def submit_operation(self,label,operation,finish):
        self.worker.submit(operation);self.status.set(label+' · 原操作进行中（不可取消/重复提交）')
        def poll():
            r=self.worker.poll()
            if r is None:self.root.after(40,poll);return
            ok,value=r
            if ok:self.perform(lambda:finish(value))
            else:self.perform(lambda:raise_error(value))
        self.root.after(40,poll)
    def perform(self,fn):
        if self.worker.busy:
            self.status.set('原操作尚未返回 · 请等待，不要重复操作');return
        try:self.status.set('正在读取或执行原 Bind CLI…');self.root.update_idletasks();fn()
        except (IDEError,OSError,ValueError,KeyError,TypeError)as e:
            code=getattr(e,'code','E_INPUT');self.status.set(code+' · '+str(e));self.msg.showerror('操作未完成',code+'\n'+str(e),parent=self.root)
        finally:
            if not self.worker.busy and self.c.stale:self.selected=None;self.status.set('E_STALE · 旧版本失效，明确读取当前版本后再操作')
    def output(self,text):
        self.details.configure(state='normal');self.details.delete('1.0','end');self.details.insert('end',text);self.details.configure(state='disabled')
    def notice(self,text):self.status.set(text)
    def project_status(self):
        p=self.c.pin;return f"{self.c.directory.name} · 版本 {p['revision']} · {len(self.c.nav['rows'])}/{self.c.nav['total']} 函数 · {'已明确开启图编辑'if self.c.edit_enabled else '默认只读'}"
    def show_nav(self):
        self.functions.delete(0,'end');self.fids=[]; self.canvas.delete('all');self.selected=None
        for r in self.c.nav['rows']:
            self.fids.append(r['id']);self.functions.insert('end',r.get('display_name',r['id']))
        self.title.set('选择实际函数');self.output('入口：'+self.c.nav['entry']+'\n当前精确版本：'+str(self.c.pin['revision'])+'\nPin：'+self.c.pin_path.name);self.notice(self.project_status())
    def review_dialog(self,title,text):
        win=self.tk.Toplevel(self.root);win.title(title);win.geometry('640x520');win.transient(self.root);frame=self.ttk.Frame(win,padding=8);frame.pack(fill='both',expand=True);box=self.tk.Text(frame,wrap='word');scroll=self.ttk.Scrollbar(frame,command=box.yview);box.configure(yscrollcommand=scroll.set);box.pack(side='left',fill='both',expand=True);scroll.pack(side='right',fill='y');box.insert('end',text);box.configure(state='disabled');result={'yes':False}
        def accept():result['yes']=True;win.destroy()
        row=self.ttk.Frame(win,padding=8);row.pack(fill='x');self.ttk.Button(row,text='明确同意这些规则',command=accept).pack(side='right');self.ttk.Button(row,text='取消',command=win.destroy).pack(side='right',padx=8);win.grab_set();self.root.wait_window(win);return result['yes']
    def rule_text(self,cases):
        return '\n'.join('案例 '+str(c['id'])+'：\n  输入：'+('，'.join(str(k)+'='+display_scalar(v)for k,v in c['args'].items())or '无')+'\n  应得到：'+display_scalar(c['expected']) for c in cases)
    def new_demo(self):
        t=self.template.get();d=self.c.describe_demo(t);parent=self.files.askdirectory(parent=self.root,title='选择新项目的父目录');
        if not parent:return
        name=self.ask.askstring('新目录','项目名称（新目录）',parent=self.root,initialvalue='bind-'+t)
        if not name:return
        need(Path(name).name==name and name not in ('.','..'),'E_INPUT','只输入一个新目录名称')
        if not self.review_dialog(TEMPLATES[t],'这是独立合成练习，不是你的生产业务批准。\n\n'+self.rule_text(d['independent_demo_cases'])):self.notice('取消，未创建工程');return
        self.c.create_demo(t,Path(parent)/name,d,True);self.show_nav()
    def new_project(self):
        d=self.files.askdirectory(parent=self.root,title='已有 app.bind.json 和独立 policy.json 的未创建项目目录')
        if not d:return
        x=self.c.plan_folder(d);p=x['plan'];need(p['selection']=='ordinary','E_SCOPE','已通过原角色源检查；当前桌面初版尚不能打开该工程，使用原 bind project start 创建。未创建工程。');r=x['rules']['policy'];text='原独立规则摘要：'+p['policy_sha256']+'\n实际 checked IR：'+p['checked_ir_sha256']+'\n仅原严格源检查通过，尚未业务批准。\n\n'+self.rule_text(r['cases'])+'\n\n完整原独立规则（高级核查）：\n'+json.dumps(r,ensure_ascii=False,indent=2)
        if not self.review_dialog('创建新工程前复核独立规则',text):self.notice('仅核验，未创建工程');return
        self.c.start_folder(d,x,True);self.show_nav()
    def open_folder(self):
        d=self.files.askdirectory(parent=self.root,title='选择已接受的本地工程目录')
        if not d:return
        pp=self.files.askopenfilename(parent=self.root,title='明确选择工程 Pin（首次通常为 pin.json）',initialdir=d,initialfile='pin.json',filetypes=[('ProgramPin','*.json')])
        if not pp:return
        self.c.open_project(d,pp);self.show_nav()
    def latest(self):
        if self.msg.askyesno('读取实际当前版本','原 CLI 将明确读取当前接受版本，并保存到新的 Pin 文件；不会移动或修改旧版本。继续？',parent=self.root):self.c.current_pin(True);self.show_nav()
    def next_functions(self):self.c.next_navigation();self.show_nav()
    def choose_function(self):
        sel=self.functions.curselection();
        if sel:self.render(self.c.definition(self.fids[sel[0]]))
    def next_nodes(self):
        need(self.c.view is not None and self.c.view['next_cursor'] is not None,'E_QUERY','没有下一页');self.render(self.c.definition(self.c.current_definition,self.c.view['next_cursor']))
    def render(self,view):
        self.canvas.delete('all');self.selected=None;m=view['meta'];self.title.set(m.get('display_name',m['definition_id'])+' · '+m['definition_id']);self.output('实际参数：\n'+'\n'.join(p['name']+' : '+display_scalar(p['type'])+' ['+p['port_identity']+']'for p in m['ports'])+'\n返回：'+display_scalar(m['returns'])+'\n操作：'+str(len(view['nodes']))+'/'+str(view['total'])+'\n原调用引用见实际操作标签。')
        # Bounded explicit structure, parent prefix already verified by controller.
        positions={};byid={n['node_id']:n for n in view['nodes']};ordered=sorted(view['nodes'],key=lambda n:(len(n['path']),str(n['path']),n['node_id']))
        for i,n in enumerate(ordered):
            depth=0;parent=n['parent_id'];seen=set()
            while parent is not None and parent not in seen:
                seen.add(parent);depth+=1;parent=byid[parent]['parent_id']
            x=20+min(depth,5)*35;y=18+i*54;positions[n['node_id']]=(x,y)
        for n in ordered:
            par=n['parent_id']
            if par in positions:
                a,b=positions[par];x,y=positions[n['node_id']];self.canvas.create_line(a+8,b+40,a+8,y+20,x,y+20,fill='#8799ad',width=1)
        for n in ordered:
            x,y=positions[n['node_id']];tag='node_'+n['node_id'];color='#d7ebff'if n['kind']=='expr'else '#e4eaf1';
            self.canvas.create_rectangle(x,y,x+360,y+40,fill=color,outline='#7691ac',tags=(tag,));self.canvas.create_text(x+8,y+20,anchor='w',text=n['node_id']+'  '+n['label'],width=345,tags=(tag,));self.canvas.tag_bind(tag,'<Button-1>',lambda e,n=n:self.perform(lambda:self.select_node(n)))
        self.canvas.configure(scrollregion=(0,0,620,max(300,len(ordered)*54+40)));self.notice(self.project_status())
    def select_node(self,n):
        self.c.pending=None;self.canvas.focus_set();self.selected=n;v=n['value'];text=n['node_id']+' · '+n['label']+'\n实际位置：'+' / '.join(map(str,n['path']))+'\n节点身份：'+n['node_sha'];
        if isinstance(v,dict)and v.get('op')=='call':text+='\n实际调用目标：'+str(v.get('target'))+'\n有序实参 PortID：'+', '.join(str(q.get('port_id'))for q in v.get('args',[]))
        self.output(text);self.notice(self.project_status())
    def run_program(self):
        fields=self.c.run_fields();args={}
        for p in fields:
            name=p['name'];kind=p['type']
            if kind=='bool':
                v=self.msg.askyesnocancel('入口输入',name+'：是（true）/ 否（false）',parent=self.root)
                if v is None:return
                args[p['abi_name']]='true'if v else 'false'
            else:
                v=self.ask.askstring('入口输入',name+'（'+kind+'）',parent=self.root)
                if v is None:return
                args[p['abi_name']]=v
        if self.msg.askyesno('运行当前版本','实际执行原入口，不授予宿主能力或批准新规则。继续？',parent=self.root):
            c=self.c;values=dict(args)
            def finish(x):
                self.output('实际返回：'+display_scalar(x['core']['value'])+'\n步骤：'+str(x['core']['steps'])+'\n原版本：'+str(c.pin['revision']));self.notice(self.project_status())
            self.submit_operation('运行',lambda:c.run(values,True),finish)
    def compile_program(self):
        p=self.files.asksaveasfilename(parent=self.root,title='新建原生可执行文件（不可覆盖）',initialfile='app.elf')
        if p and self.msg.askyesno('原生编译','重新执行原独立 Gate 并生成新的原生文件。继续？',parent=self.root):
            c=self.c
            def finish(x):
                self.output('原生文件：'+str(x['artifact'])+'\n原门禁：'+str(x['native_case_count']));self.notice(self.project_status())
            self.submit_operation('原生编译',lambda:c.compile(p,True),finish)
    def enable(self):
        if self.msg.askyesno('开启当前工程图编辑','仅此普通图工程，逐个预览并另确认原门禁小提交；不授予宿主能力或改规则。继续？',parent=self.root):self.c.enable_edit(True);self.notice(self.project_status())
    def preview(self):
        self.c.pending=None
        need(self.selected is not None,'E_REFERENCE','选择当前实际常量节点');v=self.selected['value'];need(isinstance(v,dict)and v.get('op')=='const','E_SCOPE','只修改已有常量叶');kind=scalar_kind(v.get('value'));need(kind is not None,'E_SCOPE','目前仅整数、布尔、文本');
        if kind=='bool':
            b=self.msg.askyesnocancel('常量','新布尔值：是 true / 否 false',parent=self.root)
            if b is None:return
            s='true'if b else 'false'
        else:s=self.ask.askstring('修改常量','输入新的同类型常量',initialvalue=display_scalar(v['value']),parent=self.root)
        if s is None:return
        x=self.c.preview_leaf(self.selected['node_id'],s);self.output('待确认实际预览\n节点：'+x['node_id']+'\n原值：'+display_scalar(x['old'])+'\n新值：'+display_scalar(x['new'])+'\n候选版本：'+str(x['candidate_revision'])+'\n原批准不改，完整独立 Gate 尚未运行。');self.notice('只读预览通过，未提交')
    def new_function(self):
        self.c.pending=None
        need(self.selected is not None,'E_REFERENCE','选择现有字面值或引用叶')
        node=self.selected['node_id'];member=self.ask.askstring('新私有函数','明确稳定函数名（英文字母/数字/下划线）',parent=self.root)
        if member is None:return
        label=self.ask.askstring('函数显示名','明确显示名称',parent=self.root)
        if label is None:return
        param=self.ask.askstring('正式参数','明确参数名（英文字母/数字/下划线）',parent=self.root)
        if param is None:return
        kind=self.ask.askstring('参数与返回类型','明确选择 i64 / bool / text（返回此输入）',parent=self.root)
        if kind is None:return
        d=self.c.draft_function(node,member,label,param,kind)
        opts={str(i+1):v for i,v in enumerate(d['caller_ports'])}
        text='新函数 '+d['definition_id']+'，新端口 '+d['new_port_id']+'，返回该端口。\n选择旧叶 '+node+' 的输入来源：\n0：明确字面值\n'+'\n'.join(i+'：'+v['name']+' ['+v['id']+']'for i,v in opts.items())
        choice=self.ask.askstring('连接新函数',text,parent=self.root)
        if choice is None:return
        need(choice=='0' or choice in opts,'E_PENDING','明确选择一个实际来源')
        if choice=='0':
            value=self.ask.askstring('输入字面值','明确填写 '+kind+' 值（bool: true/false）',parent=self.root)
            if value is None:return
            mode='literal'
        else:mode='port';value=opts[choice]['id']
        x=self.c.preview_function(d,mode,value)
        self.output('待确认实际预览\n新函数：'+x['definition_id']+'\n连接旧节点：'+x['node_id']+'（保留身份）\n新端口：'+x['port_id']+'\n输入：'+('正式端口 '+x['binding']['id'] if x['binding']['op']=='ref' else display_scalar(x['binding']['value']))+'\n原批准不改，完整 Gate 尚未运行。')
        self.notice('只读函数连接预览，未提交')
    def expand(self):
        need(self.selected is not None,'E_REFERENCE','选择实际调用节点')
        self.render(self.c.expand_call(self.selected['node_id']))
    def clip_key(self,operation):
        # Only focus on graph canvas consumes Ctrl+C/V. Text widgets retain
        # native text clipboard; no global system clipboard or cross-project transfer.
        if self.root.focus_get()==self.canvas:
            self.perform(operation);return 'break'
    def copy_graph(self):
        need(self.selected is not None,'E_REFERENCE','选择实际表达式子树')
        q=self.c.copy_expression(self.selected['node_id']);t=q['template']
        self.output('已复制原表达式 · 当前精确版本 '+str(t['source_program']['revision'])+'\n来源 '+t['source_definition_id']+'\n真实节点 '+str(len(t['nodes']))+'\n需明确补线：'+', '.join(v['name']+' ['+v['source_port_id']+']'for v in t['external_values'])+'\n原图未改；选择目标操作组，再 Ctrl+V。')
        self.notice('本会话图形剪贴板，无新授权')
    def paste_graph(self):
        self.c.pending=None
        need(self.selected is not None and self.selected['kind']=='block','E_REFERENCE','选择实际目标操作组（BlockID）')
        d=self.c.paste_destination(self.selected['node_id'])
        lines=['明确选择粘贴间隙；表达式将新建局部绑定（不是替换旧值）：']
        lines += [str(v['index'])+'：'+str(v['previous_statement_id']or'块开始')+' → '+str(v['next_statement_id']or'块末尾')for v in d['gaps']]
        idx=self.ask.askinteger('粘贴到真实间隙','\n'.join(lines),minvalue=0,maxvalue=len(d['gaps'])-1,parent=self.root)
        if idx is None:return
        values={}
        for v in d['external_values']:
            opts={str(i+1):x for i,x in enumerate([x for x in d['destination_ports']if x['type']==v['type']])}
            question=v['name']+' ['+v['source_port_id']+']：明确补线（'+v['type']+'）\n0：字面值\n'+'\n'.join(k+'：'+x['name']+' ['+x['id']+']'for k,x in opts.items())
            choice=self.ask.askstring('外部连接',question,parent=self.root)
            if choice is None:return
            need(choice=='0' or choice in opts,'E_PENDING','明确选择来源')
            if choice=='0':
                val=self.ask.askstring('字面值','明确填写 '+v['type']+' 值',parent=self.root)
                if val is None:return
                values[v['source_port_id']]={'mode':'literal','value':val}
            else:values[v['source_port_id']]={'mode':'port','value':opts[choice]['id']}
        z=self.c.preview_paste(d,idx,values);a=z['audit'];r=a['expression_result_binding']
        self.output('待确认实际粘贴草案\n新局部绑定：'+r['new_name']+' ['+r['new_binding_node_id']+']\n原 → 新节点：\n'+'\n'.join(v['source_node_id']+' → '+v['new_node_id'] for v in a['node_mapping'])+'\n原正式端口全部明确补线；共享函数身份不复制。\n原批准不复制，完整 Gate 尚未运行。')
        self.notice('仅静态粘贴预览，未提交')
    def commit(self):
        if self.msg.askyesno('确认原门禁提交','仅提交刚才精确预览；原独立规则全部通过才更新，否则原版本不动。确认？',parent=self.root):
            c=self.c
            def operation():
                try:return c.commit(True)
                except BaseException as e:
                    # Timeout/transport/unknown receipt cannot establish whether
                    # original CAS accepted. Block retry until explicit re-open.
                    if not isinstance(e,IDEError) or e.code in ('E_RESOURCE','E_ENGINE','E_GATE','E_PIN','E_VIEW_AFTER_CREATE'):
                        c.stale=True;c.edit_enabled=False;c.pending=None;c.clipboard=None
                    raise
            def finish(x):
                self.show_nav();self.notice('原门禁通过，新版本已接受；保存到新 Pin。旧 Pin 保留。')
            self.submit_operation('原门禁提交',operation,finish)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--bind',type=Path,default=Path(__file__).resolve().with_name('bind'),help='精确已安装当前 Bind CLI（默认同目录）');p.add_argument('--source-local',action='store_true',help='明确打开本机源码接受工程的原文本工作台；不要求官方安装，不授权任何编辑');a=p.parse_args(argv)
    try:
        import tkinter as tk
        root=tk.Tk()
    except (ImportError,RuntimeError)as e:
        print('E_DISPLAY: 本机 Tk 图形环境不可用；请在有桌面和 Tk 的环境运行。不会改用网页或安装软件。',file=sys.stderr);return 1
    except Exception as e:
        if e.__class__.__name__=='TclError':print('E_DISPLAY: 本机无可用 Tk 显示；请在真实桌面环境运行。',file=sys.stderr);return 1
        raise
    try:
        if a.source_local:
            from desktop_source_local import LocalSourceController,LocalSourceWindow
            api=sys.modules[__name__];c=LocalSourceController(a.bind,api);LocalSourceWindow(root,c,api)
        else:c=DesktopController(a.bind);DesktopWindow(root,c)
    except (IDEError,OSError,ValueError)as e:root.destroy();print(getattr(e,'code','E_INPUT')+': '+str(e),file=sys.stderr);return 1
    root.mainloop();return 0
if __name__=='__main__':raise SystemExit(main())
