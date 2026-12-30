"""Narrow original V126/V127 i64 preview; distinct explicit one-shot original Gate/CAS."""
import hashlib,re
EPIN='538dce828506d65d040d5f5f193f4150d91f30556da888f76ef441d00ded8aa1'
SPIN='346292b3d90a10238ea70562dcdaad0eab908eaa05101269034d349147f07b94'
RPIN='08425122e9b92a3846c59129105647089ed5943ca4a0000e068526a275023505'
GATE='requires_explicit_request_and_original_gate'
ABSENT='not_admitted_for_selected_engine_scope'
ACTS=('closed-scalar-directory','closed-scalar-leaves','closed-scalar-preview')

class Workbench:
    def __init__(self,parent):
        self.parent=parent;self.s=parent.s;self.u=parent.u
        self.allowed=bool(getattr(self.s.args,'allow_closed_scalar_preview',False))
        self.u.need(not self.allowed or parent.closed_editor,'仅本机明确的原新封闭编辑器可打开局部整数静态预览；不授提交权限','E_SCOPE')
        from standard_closed_scalar_commit_studio import CommitFlow
        self.commit_flow=CommitFlow(self)
    def exact(self,x,keys):self.u.need(type(x)is dict and set(x)==set(keys),'明确且仅此表单所需参数','E_INPUT')
    def hash(self,x):return hashlib.sha256(self.u.canonical(x)).hexdigest()
    def query(self,p,relation,**fields):
        return self.s.cli('query',p,{'relation':relation,'max_bytes':65536,**fields},extra=['--standard','bind-0.1'])
    def info(self,p):
        u=self.u;self.parent.fixed(p);u.need(self.parent.closed_editor and self.allowed,'本机未明确开启局部整数静态预览','E_READONLY')
        c,fs=self.parent.descriptor(p);row=fs.get('leaf_edit',{})
        u.need(c.get('compatibility_route')==('exact_ordinary_local_closed_capture_retirement_no_migration'if self.parent.closed_retirement_editor else'exact_ordinary_local_closed_capture_signature_no_migration'if self.parent.closed_signature_editor else'exact_ordinary_local_closed_data_editor_no_migration') and row.get('status')==GATE and row.get('original_route')=='standard_replace_leaf_v1 / standard_replace_node_v1' and row.get('required_explicit_inputs')==['exact NodeID','old node sha','explicit scalar replacement','original preview token'] and fs['graphical_preview']['status']==ABSENT,'仅真实原明确局部编辑能力；非通用图编辑','E_SCOPE')
        r=self.s.cli('check',p,extra=['--standard','bind-0.1']);proof=r['local_closed_data_proof'];ck=r['core'];ir=r['actual_independent_ir']
        u.need(proof['source_sha256']==p['source_sha256'] and proof['root']==ck['entry'] and proof['checked_ir_sha256']==ck['checked_ir_sha256']==ir['checked_ir_sha256'] and ck['independent_transport_verified']is True,'真实原闭集检查不同','E_PIN')
        q=self.query(p,'standard-project');lock=q['library_lock_provenance'];app=lock['app'];root=lock['selected_root'];prefix=app['id']+'@'+app['version']+'::'
        defs=proof['reachable_defs'];u.need(type(defs)is list and len(defs)<=4096 and all(type(x)is str and 0<len(x)<=512 for x in defs),'有界真实已达定义目录','E_BUDGET')
        own=sorted(set(x for x in defs if x.startswith(prefix)));u.need(0<len(own)<=128 and root['package']==app['id'] and root['version']==app['version'] and prefix+root['def']==proof['root'] and proof['root'] in own,'实际原固定锁自有已达定义不同','E_SCOPE')
        self.parent.fixed(p);return own,lock,self.hash(proof),c
    def at(self,x,path):
        u=self.u;u.need(type(path)is list and 0<len(path)<=128 and path[0]=='body','原定义明确体内路径','E_PIN')
        for k in path:
            u.need((type(x)is dict and type(k)is str and k in x)or(type(x)is list and type(k)is int and 0<=k<len(x)),'实际稳定节点路径不同','E_PIN');x=x[k]
        return x
    def label(self,x,ports):
        if type(x)is not dict:return None
        if set(x)=={'op','value'} and x.get('op')=='const' and type(x['value'])is int and -(1<<63)<=x['value']<(1<<63):return str(x['value'])
        if set(x)=={'op','id'} and x.get('op')=='ref' and type(x['id'])is str and x['id']in ports and ports[x['id']].get('type')=='i64':return ports[x['id']]['name']+'（整数参数）'
        return None
    def leaves(self,p,definition,own):
        u=self.u;u.need(type(definition)is str and definition in own,'仅原锁自有已达函数','E_SCOPE')
        d=self.query(p,'standard-definition',definition_id=definition);src=d['source_object'];u.need(d['definition_id']==definition and d['definition_sha256']==self.hash(src) and type(src.get('ports'))is dict,'真实原函数体/端口不同','E_PIN')
        n=self.query(p,'node-list',definition_id=definition);rows=n['nodes'];u.need(type(rows)is list and n['next_cursor']is None and n['total']==len(rows)<=256,'此函数超出局部表单范围，请用原CLI','E_BUDGET')
        out={}
        for row in rows:
            u.need(row['definition_id']==definition,'原真实节点所属定义不同','E_PIN')
            if row['kind']!='expr':continue
            u.need(type(row['node_id'])is str and re.fullmatch(r'N[1-9][0-9]{0,18}',row['node_id'])is not None,'原真实稳定表达式身份不同','E_PIN')
            v=self.at(src,row['path']);u.need(self.hash(v)==row['node_sha'],'实际原节点哈希不同','E_PIN');label=self.label(v,src['ports'])
            if label is not None:out[row['node_id']]={'node_id':row['node_id'],'node_sha':row['node_sha'],'path':row['path'],'label':label,'type':'i64','value':v}
        self.parent.fixed(p);return out
    def clean_leaf(self,x):return {k:x[k]for k in ('node_id','node_sha','path','label','type')}
    def invoke(self,p,action,q):
        u=self.u;self.parent.fixed(p);u.need(not self.commit_flow.finished,'原会话已停止；重新明确选择实际Pin','E_STALE');self.commit_flow.clear();u.need(action in ACTS and self.allowed,'仅本机明确原局部静态预览；不授提交、宿主或通用图权限','E_READONLY')
        self.exact(q,()if action==ACTS[0]else('definition',)if action==ACTS[1]else('definition','node_id','old_node_sha','operation','integer','confirmed'))
        if action==ACTS[2]:u.need(q['confirmed']is True,'明确确认只预览此次局部整数候选','E_APPROVAL')
        own,lock,_,c=self.info(p)
        if action==ACTS[0]:return {'ok':True,'program':p,'definitions':own,'scope':'原固定锁自有且已检查可达的函数；没有库编辑或提交权限'}
        rows=self.leaves(p,q['definition'],own)
        if action==ACTS[1]:return {'ok':True,'program':p,'definition':q['definition'],'leaves':[self.clean_leaf(v)for v in rows.values()]}
        u.need(type(q['node_id'])is str and q['node_id'] in rows,'原当前函数实际可选整数叶','E_SCOPE');old=rows[q['node_id']];u.need(q['old_node_sha']==old['node_sha'],'原稳定节点已经变化','E_STALE')
        op=q['operation'];v=q['integer'];u.need(op in ('literal','add','sub')and type(v)is str and re.fullmatch(r'-?(0|[1-9][0-9]{0,18})',v)is not None,'明确选择整数替换/加/减及整数','E_TYPE');i=int(v);u.need(-(1<<63)<=i<(1<<63),'整数超出原i64范围','E_TYPE')
        lit={'op':'const','value':i};expr=lit if op=='literal'else{'op':'prim','name':op,'args':[old['value'],lit]};req={'op':'standard_replace_leaf_v1'if op=='literal'else'standard_replace_node_v1','node_id':old['node_id'],'old_node_sha':old['node_sha'],'value':expr}
        z=self.checked_preview(p,req,lock,old);ch=z['change']
        self.parent.fixed(p);name=old['label'];new=str(i)if op=='literal'else'('+name+(' + 'if op=='add'else' - ')+str(i)+')'
        result={'ok':True,'program':p,'definition':q['definition'],'old':self.clean_leaf(old),'candidate_label':new,'original_preview_token':z['preview_token'],'candidate_source_sha256':z['candidate_source_sha256'],'candidate_revision':z['candidate_revision'],'checked_receipt_sha256':z['checked_receipt_sha256'],'closed_proof_sha256':z['local_closed_data_candidate_proof_sha256'],'preserved_node_identity':True,'allocated_node_ids':ch['allocated_node_ids'],'status':z['status'],'runtime_cases':z['runtime_cases'],'publication':'none','authorization_granted':False,'scope':'真实原静态检查候选；未运行独立业务Gate、未提交、未编译或授权'}
        return self.commit_flow.offer(p,req,z,lock,old,c['finite_case_count'],result)
    def checked_preview(self,p,req,lock,old):
        u=self.u;self.parent.fixed(p)
        z=self.s.cli('preview',p,req,extra=['--standard','bind-0.1'])['preview'];ch=z['change'];ident=z['identity_registry'];pins=z['engine_pins'];hexsha=lambda x:type(x)is str and re.fullmatch(r'[0-9a-f]{64}',x)is not None
        u.need(z.get('approval_impact',{}).get('pending_approval')is False and z['program']==p and z['request']==req and z['candidate_revision']==p['revision']+1 and z['status']=='checked_candidate_execution_pending'and z['runtime_cases']=='not_run_in_preview'and z['library_lock_provenance']==lock and pins.get('local_closed_data_editor')==EPIN and ((pins.get('closed_capture_signature_editor')==SPIN)if self.parent.closed_signature_editor else'closed_capture_signature_editor' not in pins)and ((pins.get('closed_capture_retirement_editor')==RPIN)if self.parent.closed_retirement_editor else'closed_capture_retirement_editor'not in pins)and z['approved_spec_sha256']==self.parent.u.read_json(self.s.args.workspace,16384)['approved_spec_sha256'],'原真实静态预览范围改变','E_PIN')
        u.need(ch['node_id']==old['node_id'] and ch['preserved_node_identity']is True and old['node_id']in ident['live'] and all(hexsha(z[k])for k in ('preview_token','candidate_source_sha256','checked_receipt_sha256','local_closed_data_candidate_proof_sha256')),'原实际候选身份/证明不同','E_PIN')
        self.parent.fixed(p);return z
