"""Explicit current accepted data-run session, not a graph editor or grant."""
import re,subprocess,tempfile
from pathlib import Path
import copy
MULTI='standard-0.1-workbench-direct-multi-entry-exported'
CLOSED='standard-0.1-workbench-direct-large-locked'
MPIN='a2d4fcb8298351304d8ca9f6b4e02fdf9fba285368551c8c3b3f30163709a995'
CPIN='91cd230cd952ee3b99957985c90938ba1dad082a11ac872c744f077beabbe9f4'
EPIN='538dce828506d65d040d5f5f193f4150d91f30556da888f76ef441d00ded8aa1'
SPIN='346292b3d90a10238ea70562dcdaad0eab908eaa05101269034d349147f07b94'
RPIN='08425122e9b92a3846c59129105647089ed5943ca4a0000e068526a275023505'
SCALARS=('i64','bool','text')
PLAIN_KEYS={'approved_spec_sha256','core','core_sha256','database','edit_profile','kind','policy','schema','store_id','writable'}
BYTE_TYPE={'list':'i64'}
GATE='requires_explicit_request_and_original_gate'
ABSENT='not_admitted_for_selected_engine_scope'
def form_type(t):
    if t in SCALARS:return True
    if type(t)is not dict or set(t)!={'list'}:return False
    q=t['list']
    return type(q)is dict and set(q)=={'record'}and type(q['record'])is dict and 0<len(q['record'])<=16 and all(type(k)is str and 0<len(k)<=128 and v in SCALARS for k,v in q['record'].items())
def decode(u,t,x):
    if t in SCALARS:
        u.need(type(x)is str,'每个实际标量输入须明确填写','E_TYPE')
        if t=='i64':
            u.need(re.fullmatch(r'-?(0|[1-9][0-9]{0,18})',x)is not None,'请输入明确有符号64位整数','E_TYPE');v=int(x)
            u.need(-(1<<63)<=v<(1<<63),'整数超出i64范围','E_TYPE');return v
        if t=='bool':
            u.need(x in ('true','false'),'明确选择 true 或 false','E_TYPE');return x=='true'
        u.need(len(x.encode('utf-8'))<=4096 and '\x00'not in x,'文字长度或字符超界','E_TYPE');return x
    u.need(form_type(t)and type(x)is list and len(x)<=32,'只支持该实际记录列表，最多32行','E_TYPE')
    fields=t['list']['record'];out=[]
    for row in x:
        u.need(type(row)is dict and set(row)==set(fields),'每行须填写所有且仅原字段','E_TYPE')
        out.append({k:decode(u,v,row[k])for k,v in fields.items()})
    return out
def decode_byte_text(u,x):
    u.need(type(x)is dict and set(x)=={'encoding','text'}and x['encoding']in ('utf8-lf','utf8-crlf')and type(x['text'])is str,'明确填写UTF-8文字并选择LF或CRLF换行','E_TYPE')
    t=x['text'];u.need('\r' not in t and '\x00'not in t,'输入须为文字，换行由明确选择决定','E_TYPE')
    try:b=(t.replace('\n','\r\n')if x['encoding']=='utf8-crlf'else t).encode('utf-8',errors='strict')
    except UnicodeError as e:raise u.error('E_TYPE','UTF-8文字无效')from e
    u.need(len(b)<=4096,'明确文字最多4096个UTF-8字节','E_BUDGET');return list(b)
def value_lines(x,byte_report=False):
    lines=[]
    def walk(v,label,depth):
        prefix='  '*depth;tag=prefix+label
        if byte_report and depth==2 and label=='csv'and type(v)is list and all(type(z)is int and 0<=z<=255 for z in v):
            try:decoded=bytes(v).decode('utf-8',errors='strict')
            except UnicodeError:pass
            else:
                lines.append(tag+'（实际UTF-8报告；'+str(len(v))+'字节）');lines.append(decoded);return
        if type(v)is list:
            lines.append(tag+'（'+str(len(v))+'项）')
            for i,y in enumerate(v,1):walk(y,str(i),depth+1)
        elif type(v)is dict:
            from standard_float_literal_studio import width,format_bits
            n=width(v.get('type'))if set(v)=={'type','bits_hex'}else None;h=v.get('bits_hex')
            if n and type(h)is str and re.fullmatch('[0-9a-f]{'+str(n//4)+'}',h) is not None:
                lines.append(tag+'：'+format_bits(n,h)+' · f'+str(n)+' · 精确位模式 '+h);return
            if set(v)=={'case','value'} and type(v['case'])is str:
                lines.append(tag+' · 分支 '+v['case']);walk(v['value'],'值',depth+1)
            else:
                lines.append(tag)
                for k,y in v.items():walk(y,k,depth+1)
        else:lines.append(tag+'：'+('true'if v is True else 'false'if v is False else '无值'if v is None else str(v)))
    walk(x,'实际返回',0);return '\n'.join(lines)
class Workbench:
    def __init__(self,s,u):
        self.s=s;self.u=u;self.run_allowed=bool(getattr(s.args,'allow_accepted_data_run',False));a=s.args
        p=Path(a.accepted_data_pin);u.need(p.is_file() and not p.is_symlink()and p.stat().st_size<=4096,'本机明确的原精确Pin文件不完整','E_PIN')
        self.path=p.resolve();self.pin=u.read_json(self.path,4096);u.pin_exact(self.pin)
        self.pin_sha=u.rawsha(self.path);self.cfg_sha=u.rawsha(a.workspace);c=u.read_json(a.workspace,16384)
        multi=c.get('edit_profile')==MULTI and c.get('multi_data_root_sha256')==MPIN and c.get('local_closed_data_engine_sha256')is None
        closed=c.get('edit_profile')==CLOSED and c.get('local_closed_data_engine_sha256')in (CPIN,EPIN,SPIN,RPIN) and c.get('multi_data_root_sha256')is None
        self.closed_editor=closed and c.get('local_closed_data_engine_sha256')in (EPIN,SPIN,RPIN)
        self.closed_signature_editor=closed and c.get('local_closed_data_engine_sha256')in (SPIN,RPIN)
        self.closed_retirement_editor=closed and c.get('local_closed_data_engine_sha256')==RPIN
        import standard_float_literal_studio as fl
        floating=c.get('core_sha256')==fl.CORE and c.get('edit_profile')in fl.PROFILES and c.get('schema')=='bind-public-workspace-v1' and ((c.get('writable')is False and c.get('float_editor_sha256')is None)or(c.get('writable')is True and c.get('float_editor_sha256')==fl.EDITOR))
        self.float_editor=floating and c.get('float_editor_sha256')==fl.EDITOR
        self.float_profile=c.get('edit_profile')if floating else None
        import standard_atomic_leaf_batch_studio as batch
        self.batch_editor=c.get('edit_profile')==batch.PROFILE and c.get('core_sha256')==batch.CORE and c.get('atomic_leaf_batch_sha256')==batch.EDITOR and set(c)==PLAIN_KEYS|{'atomic_leaf_batch_sha256'} and c.get('schema')=='bind-public-workspace-v1'
        plain=c.get('edit_profile')==CLOSED and set(c)==PLAIN_KEYS and c.get('schema')=='bind-public-workspace-v1'
        u.need(c.get('kind')=='flat' and (multi or closed or plain or floating or self.batch_editor),'只支持已独立核验的具体数据多根、单根封闭或原普通固定锁工程','E_SCOPE')
        self.kind='batch' if self.batch_editor else 'float' if floating else 'multi' if multi else 'closed' if closed else 'plain-locked'
        from standard_closed_scalar_studio import Workbench as ScalarWorkbench
        self.scalar_preview=ScalarWorkbench(self);self.float_preview=fl.Workbench(self);self.batch_preview=batch.Workbench(self);self.last_session=None
    def enabled(self):return True
    def fixed(self,p):
        u=self.u
        u.pin_exact(p);u.need(p==self.pin and self.path.is_file() and not self.path.is_symlink() and u.rawsha(self.path)==self.pin_sha and u.rawsha(self.s.args.workspace)==self.cfg_sha and u.rawsha(u.cli)==u.cli_sha,'本机固定的原Pin/工作区/CLI变化，停止并重新明确打开','E_STALE')
    def descriptor(self,p):
        self.fixed(p);u=self.u
        with tempfile.TemporaryDirectory(prefix='studio-accepted-data-')as t:
            pf=Path(t)/'pin.json';pf.write_bytes(u.canonical(p))
            try:z=subprocess.run([str(u.cli),'project','standard','--capabilities-only','--workspace',str(self.s.args.workspace.resolve()),'--pin',str(pf)],capture_output=True,timeout=180)
            except subprocess.TimeoutExpired as e:raise u.error('E_TIMEOUT','真实原能力检查超时')from e
        u.need(len(z.stdout)<=65536,'有界原能力回执','E_BUDGET')
        r=u.parse_json(z.stdout)
        if z.returncode or not r.get('ok'):raise u.error(r.get('code','E_PIN'),'原精确已接受版本能力检查拒绝')
        c=r['capabilities'];u.need(r['program']==p and c['selected_program']==p and c['capability_query_read_only']is True and c['authorization_granted']is False and c['automatic_migration']is False,'实际原能力回执不同','E_PIN')
        fs={f['id']:f for f in c['features']};u.need(fs['interpreted_execution']['status']==GATE,'实际解释执行范围不符','E_SCOPE')
        if self.kind=='multi':
            q=fs['multi_root_execution'];u.need(c.get('verified_engine_class')=='standard_multi_data_project.Profile'and q.get('evidence',{}).get('module_sha256')==MPIN and q['status']=='requires_explicit_independent_inputs_or_cache','实际多根具体数据能力不符','E_PIN')
        elif self.kind=='closed':
            route='exact_ordinary_local_closed_capture_retirement_no_migration'if self.closed_retirement_editor else 'exact_ordinary_local_closed_capture_signature_no_migration'if self.closed_signature_editor else 'exact_ordinary_local_closed_data_editor_no_migration'if self.closed_editor else 'exact_ordinary_local_closed_data_no_migration'
            u.need(c.get('compatibility_route')==route and fs['multi_root_execution']['status']==ABSENT,'实际封闭数据原生/解释范围不符','E_PIN')
            if self.closed_editor:u.need(c.get('engineering_scope')==CLOSED and fs['graphical_preview']['status']==ABSENT and fs['leaf_edit']['status']==GATE,'新原封闭编辑器的精确只读使用边界不同','E_PIN')
            if self.closed_signature_editor:u.need(fs['signature_add']['status']==GATE,'实际新签名工程精确身份不同；本界面仍不授权签名修改','E_PIN')
            if self.closed_retirement_editor:u.need(fs['signature_delete']['status']==GATE,'原新退休编辑器精确身份不同；本界面仍不授权签名删除','E_PIN')
        elif self.kind=='float':
            import standard_float_literal_studio as fl
            impl=r['implementation'];u.need(impl.get('core_sha256')==fl.CORE and impl.get('internal_adapter')==self.float_profile and c.get('engineering_scope')==self.float_profile and c.get('compatibility_route')==('exact_ordinary_pure_float_literal_editor_no_migration'if self.float_editor else'exact_ordinary_pure_float_no_migration')and impl.get('float_editor_sha256')==(fl.EDITOR if self.float_editor else None)and fs['multi_root_execution']['status']==ABSENT and fs['graphical_preview']['status']==ABSENT and fs['leaf_edit']['status']==(GATE if self.float_editor else ABSENT),'原Float精确编辑器/只读描述不同','E_PIN')
        elif self.kind=='batch':
            import standard_atomic_leaf_batch_studio as b
            impl=r['implementation'];u.need(impl.get('core_sha256')==b.CORE and impl.get('atomic_leaf_batch_sha256')==b.EDITOR and impl.get('internal_adapter')==b.PROFILE and c.get('engineering_scope')==b.PROFILE and c.get('compatibility_route')=='exact_current_accepted_engine_no_migration' and c.get('verified_engine_class')=='standard_atomic_leaf_batch_project.Profile' and c.get('atomic_leaf_batch')==b.CAP and fs['native_compile']['status']==ABSENT and fs['direct_scalar_native']['status']==ABSENT and fs['multi_root_execution']['status']==ABSENT,'原V130批量实际精确能力不同','E_PIN')
        else:u.need(c.get('compatibility_route')=='exact_current_accepted_engine_no_migration'and c.get('verified_engine_class')=='standard_locked_project.LockedDirectProfile'and c.get('engineering_scope')==CLOSED and fs['multi_root_execution']['status']==ABSENT and fs['graphical_preview']['status']==ABSENT,'原普通固定锁单根范围证据不同','E_PIN')
        self.fixed(p);return c,fs
    def catalog(self,p):
        c,fs=self.descriptor(p);u=self.u;s=self.s
        if self.kind=='multi':
            r=s.cli('query',p,{'relation':'standard-entry-points','max_bytes':65536},extra=['--standard','bind-0.1']);rows=r['multi_entry']['entries']
            u.need(2<=len(rows)<=32,'实际已接受根目录超过界限','E_SCOPE')
            checks={k:v['checked']for k,v in rows.items()}
            u.need(all(checks[k]['checked_ir_sha256']==rows[k]['checked_ir_sha256']for k in checks),'原每根独立IR回执不同','E_PIN')
        else:
            r=s.cli('check',p,extra=['--standard','bind-0.1']);x=r['core']
            if self.kind=='closed':u.need(r.get('local_closed_data_proof',{}).get('root')==x['entry'] and r['local_closed_data_proof']['checked_ir_sha256']==x['checked_ir_sha256'] and r['actual_independent_ir']['checked_ir_sha256']==x['checked_ir_sha256'],'真实单根封闭检查不同','E_PIN')
            else:u.need(x.get('effect_mask')==0 and x.get('may_pause')is False and x.get('requires_atomic')is False and x.get('exits')==['value'] and x.get('independent_transport_verified')is True,'仅原普通无外部效果/暂停/原子请求单根','E_SCOPE')
            if self.kind=='float':
                import standard_float_literal_studio as fl
                ir=r['actual_independent_ir'];u.need(r['engine']['sha256']==fl.CORE and x['checked_ir_sha256']==ir['checked_ir_sha256']==ir['checked_ir_raw_sha256'] and r['source_projection']['authority_source_sha256']==p['source_sha256'] and x['entry']==ir['entry'] and x['effect_mask']==ir['effect_mask']==0,'原Float源/独立IR实际检查不同','E_PIN')

            checks={x['entry']:x}
        roots=[]
        for entry,x in sorted(checks.items()):
            ps=x['ports'];u.need(x['entry']==entry and x.get('independent_transport_verified')is True and x.get('mode')=='interpreted'and type(ps)is list and len(ps)<=32 and len({v['id']for v in ps})==len(ps),'原根检查/参数不同','E_PIN')
            byte_ports=[v['id']for v in ps if self.kind=='plain-locked'and v['id']=='bytes'and v['type']==BYTE_TYPE]
            from standard_float_literal_studio import float_form
            root={'entry':entry,'ports':[{'name':v['id'],'type':v['type']}for v in ps],'returns':x['returns'],'form_supported':all(form_type(v['type'])or v['id']in byte_ports or (self.kind=='float'and float_form(v['type']))for v in ps),'checked_ir_sha256':x['checked_ir_sha256']}
            if byte_ports:root['byte_text_ports']=byte_ports
            roots.append(root)
        self.fixed(p);return c,fs,checks,roots
    def native_presentation(self,row):
        status=row.get('status');route=row.get('original_route','')
        if status==ABSENT:return '当前原范围不支持原生；此界面不编译'
        if status=='not_available_required_installation_components':return '实际原生所需安装组件不齐；此界面不编译'
        if status not in (GATE,'requires_explicit_independent_inputs_or_cache'):return '当前原生能力未核验；此界面不编译'
        if self.kind=='multi':
            # Actual authoritative metadata must explicitly identify the single-image route.
            # No assumption that a profile label or one binary implies actual target support.
            hint=route+' '+row.get('note_zh','')+' '+str(row.get('required_explicit_inputs',[]))
            evidence=row.get('evidence',{})
            required=('actual_stored_all_schema5_check_receipts','exact_current_single_image_adapter','exact_multi_approved_root_driver','exact_pure_link_kit_manifest','exact_schema5_union_linker','exact_typed_link_kit_manifest','exact_typed_project_compiler')
            if '--single-image' not in hint or not isinstance(evidence,dict)or not all(evidence.get(k)is True for k in required):
                return '原生具体目标/安装证据未明确；解释运行仍可，此界面不编译'
            return '原明确CLI能力；仅显式 --single-image 并满足原安装与Gate，不支持默认/large替代；本界面未授权编译'
        return '原明确CLI能力；须原安装与Gate，且本界面未授权编译'
    def session(self):
        flow=self.scalar_preview.commit_flow;fflow=self.float_preview.commit_flow;bflow=self.batch_preview.commit_flow
        if flow.finished or fflow.finished or bflow.finished:
            result=copy.deepcopy(self.last_session)if self.last_session is not None else {'ok':True,'program':self.pin,'scope_mode':True,'standard_mode':False,'accepted_data_mode':True,'accepted_data':{'kind':self.kind,'finite_case_count':0,'native_presentation':'会话已停止','capabilities':[],'scope':'原会话已停止；必须明确重新打开真实版本'},'allow_run':False,'allow_commit':False,'allow_goal_edit':False,'navigation_only':True,'historical':False,'workspace':True,'workspace_kind':'flat','workspace_edit_profile':self.s.workspace_edit_profile};x=result['accepted_data'];x.update(roots=[],allow_explicit_run=False,allow_closed_scalar_preview=False,allow_closed_scalar_commit=False,allow_float_literal_preview=False,allow_float_literal_commit=False,allow_atomic_leaf_batch_preview=False,allow_atomic_leaf_batch_commit=False);x['closed_scalar_final'if flow.finished else'float_literal_final'if fflow.finished else'atomic_leaf_batch_final']=(flow if flow.finished else fflow if fflow.finished else bflow).result();return result
        c,fs,checks,roots=self.catalog(self.pin)
        result={'ok':True,'program':self.pin,'scope_mode':True,'standard_mode':False,'accepted_data_mode':True,'accepted_data':{'kind':self.kind,'roots':roots,'allow_explicit_run':self.run_allowed,'allow_closed_scalar_preview':self.scalar_preview.allowed,'allow_closed_scalar_commit':flow.enabled,'allow_float_literal_preview':self.float_preview.allowed,'allow_float_literal_commit':fflow.enabled,'allow_atomic_leaf_batch_preview':self.batch_preview.allowed,'allow_atomic_leaf_batch_commit':bflow.enabled,'finite_case_count':c['finite_case_count'],'native_presentation':self.native_presentation(fs['native_compile']),'capabilities':[{k:v[k]for k in ('id','label_zh','status','note_zh')}for v in (fs['interpreted_execution'],fs['native_compile'],fs['graphical_preview'],fs['multi_root_execution'])],'scope':'原已接受精确版本；只显示原批准的入口和有限案例。独立明确局部提交需单独授权及原Gate；不编译、不授外部权限。' if flow.enabled or fflow.enabled or bflow.enabled else '原已接受精确版本；只显示原批准的入口和有限案例。此界面不编译、不编辑、不授予外部权限。'},'allow_run':False,'allow_commit':False,'allow_goal_edit':False,'navigation_only':True,'historical':False,'workspace':True,'workspace_kind':'flat','workspace_edit_profile':self.s.workspace_edit_profile}
        self.last_session=copy.deepcopy(result);return result
    def invoke(self,p,body):
        u=self.u;self.fixed(p);flow=self.scalar_preview.commit_flow;fflow=self.float_preview.commit_flow;bflow=self.batch_preview.commit_flow
        if type(body)is dict and set(body)=={'pin','action','request'} and body.get('action')in ('closed-scalar-review-commit','closed-scalar-confirm-commit','closed-scalar-save-receipt'):
            return flow.invoke(p,body['action'],body['request'])
        from standard_float_literal_commit_studio import ACTIONS as FLOAT_COMMIT_ACTIONS
        if type(body)is dict and set(body)=={'pin','action','request'} and body.get('action')in FLOAT_COMMIT_ACTIONS:return fflow.invoke(p,body['action'],body['request'])
        from standard_atomic_leaf_batch_commit_studio import ACTIONS as BATCH_COMMIT_ACTIONS
        if type(body)is dict and set(body)=={'pin','action','request'} and body.get('action')in BATCH_COMMIT_ACTIONS:return bflow.invoke(p,body['action'],body['request'])
        u.need(not flow.finished and not fflow.finished and not bflow.finished,'此原会话已停止；请明确重新选择实际Pin，不会再次执行或提交','E_STALE')
        if type(body)is dict and set(body)=={'pin','action','request'} and body.get('action') in ('closed-scalar-directory','closed-scalar-leaves','closed-scalar-preview'):
            return self.scalar_preview.invoke(p,body['action'],body['request'])
        from standard_float_literal_studio import ACTS
        if type(body)is dict and set(body)=={'pin','action','request'} and body.get('action')in ACTS:return self.float_preview.invoke(p,body['action'],body['request'])
        from standard_atomic_leaf_batch_studio import ACTS as BATCH_ACTS
        if type(body)is dict and set(body)=={'pin','action','request'} and body.get('action')in BATCH_ACTS:return self.batch_preview.invoke(p,body['action'],body['request'])
        u.need(type(body)is dict and set(body)=={'pin','action','request'}and body.get('action')=='accepted-data-run','此独立模式只允许原固定数据运行，不允许编辑/编译/授予权限','E_READONLY')
        u.need(self.run_allowed,'本机未明确开启原数据运行','E_READONLY')
        q=body['request'];u.need(type(q)is dict and set(q)=={'entry','fields','confirmed'}and q['confirmed']is True,'明确选择入口、填写参数并确认本次运行','E_APPROVAL')
        c,fs,checks,roots=self.catalog(p);entry=q['entry']
        u.need(type(entry)is str and entry in checks,'仅明确选择原已批准的实际入口','E_SCOPE');check=checks[entry]
        root=next(z for z in roots if z['entry']==entry)
        u.need(root['form_supported'],'此真实参数形状尚无表单，不猜值','E_SCOPE')
        fields=q['fields'];ports={v['name']:v['type']for v in root['ports']}
        u.need(type(fields)is dict and set(fields)==set(ports),'填写所有且仅原实际入口参数','E_TYPE')
        from standard_float_literal_studio import float_form,decode_float
        args={k:decode_byte_text(u,fields[k])if k in root.get('byte_text_ports',[])else decode_float(u,t,fields[k])if self.kind=='float'and float_form(t)else decode(u,t,fields[k])for k,t in ports.items()}
        u.need(len(u.canonical(args))<=65536,'有界明确输入','E_BUDGET')
        try:r=self.s.cli('run',p,extra=['--standard','bind-0.1','--entry',entry,'--args',u.canonical(args).decode()])
        except Exception as e:
            if getattr(e,'code',None):raise u.error(e.code,'原实际数据运行拒绝；不修改版本或批准')from e
            raise
        x=r['core'];u.need(r['program']==p and x['entry']==entry and x['checked_ir_sha256']==check['checked_ir_sha256']and x['resolved_graph_sha256']==check['resolved_graph_sha256'] and x['ports']==check['ports']and x['returns']==check['returns']and x['independent_transport_verified']is True,'实际运行不是原明确入口/检查','E_PIN')
        if self.kind=='multi':u.need(r['entry']==entry and x['effect_mask']==0,'多根纯数据入口不同','E_PIN')
        elif self.kind in ('closed','float'):
            y=r['actual_independent_ir'];u.need(y['checked_ir_sha256']==x['checked_ir_sha256'] and u.canonical(y['value'])==u.canonical(x['value'])and y['steps']==x['steps'],'真实独立IR与实际源结果不同','E_PIN')
        else:u.need(x.get('effect_mask')==0 and x.get('may_pause')is False and x.get('requires_atomic')is False,'原普通实际运行范围不同','E_PIN')
        self.fixed(p);v=x['value'];report_type=x['returns'].get('sum',{}).get('Ok',{}).get('record',{}).get('csv')if isinstance(x['returns'],dict)else None
        text=value_lines(v,byte_report=self.kind=='plain-locked'and report_type==BYTE_TYPE and isinstance(v,dict)and v.get('case')=='Ok');raw=u.canonical(v).decode()
        u.need(len(text.encode())+len(raw.encode())<=65536,'实际返回超出本表单显示预算；请使用原CLI','E_BUDGET')
        return {'ok':True,'program':p,'entry':entry,'checked_ir_sha256':x['checked_ir_sha256'],'steps':x['steps'],'value_text':text,'exact_value_json':raw,'authorization_granted':False,'publication':'none','not_all_inputs_proved':True,'native_compiled':False}
