"""Exact Float literal preview on the original current Pin. No commit authority."""
import hashlib,re,struct,threading
from decimal import Decimal
CORE='6e49b825ad19fb01936cfb785c0a3c72bed2f60ffd950f208de1e9d9090d45ad'
EDITOR='e0a089e1f5eb179d330ded4cfcd06149919980d2efaba2a6457f83514fecb97a'
OLD='f0ca24b11225c4e5632b19e04d9a80bcf916ad11a39d02c858416a7bea1416d1'
PROFILES=('standard-0.1-workbench-direct-large','standard-0.1-workbench-direct-large-locked')
GATE='requires_explicit_request_and_original_gate';READ='available_read_only';ABSENT='not_admitted_for_selected_engine_scope'
ACTS=('float-literal-directory','float-literal-leaves','float-literal-preview')
def width(t):return t.get('bits') if type(t)is dict and set(t)=={'kind','bits'} and t['kind']=='float' and type(t['bits'])is int and t['bits']in (32,64) else None
def format_bits(n,h):
    q=int(h,16);p=23 if n==32 else 52;e=8 if n==32 else 11;sg=q>>(n-1);exp=(q>>p)&((1<<e)-1);frac=q&((1<<p)-1)
    if exp==(1<<e)-1:
        if frac:return ('负'if sg else '')+('静默NaN' if frac>>(p-1) else '信号NaN')+'（精确位模式，载荷不变）'
        return ('负'if sg else '正')+'无穷大'
    if exp==0 and not frac:return '-0（负零）' if sg else '+0（正零）'
    return format(struct.unpack('>f'if n==32 else'>d',bytes.fromhex(h))[0],'.9g'if n==32 else'.17g')+'（十进制近似；位模式精确）'
def rounded_ratio(a,b):
    q,r=divmod(a,b);d=r*2-b
    return q+(d>0 or (d==0 and q&1))
def decimal_bits(n,text):
    # No host binary64 intermediate for f32: finite bounded exact decimal
    # ratio -> IEEE binary round-to-nearest ties-even at the selected width.
    if type(text)is not str or len(text)>96 or re.fullmatch(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,3})?',text) is None:raise ValueError('填写有界有限十进制值；特殊值请选择精确位模式')
    d=Decimal(text)
    if d.is_zero():
        if d.is_signed():raise ValueError('负零请选择明确精确位模式')
        return '0'*(n//4)
    a,b=d.copy_abs().as_integer_ratio();p=24 if n==32 else 53;emin=-126 if n==32 else -1022;emax=127 if n==32 else 1023
    e=a.bit_length()-b.bit_length()
    if (a < (b<<e)) if e>=0 else ((a<<(-e))<b):e-=1
    k=p-1-max(e,emin);q=rounded_ratio(a<<k,b) if k>=0 else rounded_ratio(a,b<<(-k))
    if not q:raise ValueError('该非零数舍入为零；若确实需要零请选择精确位模式')
    if q>=1<<p:q>>=1;e+=1
    if e>emax:raise ValueError('十进制超出该宽度有限浮点范围；无穷大须明确位模式')
    if e<emin:
        raw=q # allows rounding to smallest normal
    else:raw=((e+emax)<<(p-1)) | (q-(1<<(p-1)))
    raw|=int(d.is_signed())<<(n-1)
    return format(raw,'0'+str(n//4)+'x')
def encode_float(u,t,x):
    n=width(t);u.need(n is not None and type(x)is dict and set(x)=={'representation','value'} and type(x['value'])is str,'明确同一原Float宽度与表示','E_TYPE')
    v=x['value'];rep=x['representation']
    if rep=='bits':u.need(re.fullmatch('[0-9a-f]{'+str(n//4)+'}',v)is not None,'精确小写十六进制位模式，位数必须等于原宽度，不加0x','E_TYPE');h=v
    else:
        u.need(rep=='decimal','选择有限十进制或精确位模式','E_TYPE')
        try:h=decimal_bits(n,v)
        except ValueError as e:raise u.error('E_TYPE',str(e))from e
    return {'type':t,'bits_hex':h}
def float_form(t):return width(t)is not None or (type(t)is dict and set(t)=={'list'} and width(t['list'])is not None)
def decode_float(u,t,x):
    if width(t):return encode_float(u,t,x)
    u.need(float_form(t) and type(x)is list and len(x)<=32,'原Float列表最多32项，每项明确表示','E_TYPE')
    return [encode_float(u,t['list'],y)for y in x]

class Workbench:
    def __init__(self,parent):
        self.parent=parent;self.s=parent.s;self.u=parent.u
        self.allowed=bool(getattr(self.s.args,'allow_float_literal_preview',False))
        self.u.need(not self.allowed or parent.float_editor,'仅本机明确原Float新编辑器允许常量静态预览；无提交权限','E_SCOPE')
        from standard_float_literal_commit_studio import CommitFlow
        self.lock=threading.RLock();self.commit_flow=CommitFlow(self)
    def exact(self,x,keys):self.u.need(type(x)is dict and set(x)==set(keys),'明确且仅此表单的请求参数','E_INPUT')
    def hash(self,x):return hashlib.sha256(self.u.canonical(x)).hexdigest()
    def query(self,p,relation,**fields):return self.s.cli('query',p,{'relation':relation,'max_bytes':65536,**fields},extra=['--standard','bind-0.1'])
    def info(self,p):
        u=self.u;self.parent.fixed(p);u.need(self.allowed and self.parent.float_editor,'本机未明确开启原Float常量静态预览','E_READONLY')
        c,fs,checks,roots=self.parent.catalog(p)
        u.need(c['compatibility_route']=='exact_ordinary_pure_float_literal_editor_no_migration' and fs['leaf_edit']['status']==GATE and fs['stable_identity_navigation']['status']==READ and fs['graphical_preview']['status']==ABSENT and len(roots)==1,'原Float新编辑器实际能力不同','E_SCOPE')
        f=roots[0]['entry'];q=self.query(p,'standard-project');lock=q.get('library_lock_provenance')
        if self.parent.float_profile==PROFILES[1]:
            u.need(type(lock)is dict and f==lock['selected_root']['package']+'@'+lock['selected_root']['version']+'::'+lock['selected_root']['def'] and f.startswith(lock['app']['id']+'@'+lock['app']['version']+'::'),'原已检查根并非应用自有','E_SCOPE')
        else:u.need(lock is None,'原无锁Float范围异常','E_PIN')
        self.parent.fixed(p);return f,lock,checks[f],c
    def at(self,x,path):
        u=self.u;u.need(type(path)is list and 0<len(path)<=64 and path[0]=='body','只读取原函数体中的稳定节点','E_PIN')
        for k in path:
            u.need((type(x)is dict and type(k)is str and k in x)or(type(x)is list and type(k)is int and 0<=k<len(x)),'真实原节点路径不同','E_PIN');x=x[k]
        return x
    def leaves(self,p,f):
        u=self.u;d=self.query(p,'standard-definition',definition_id=f);src=d['source_object'];u.need(d['definition_id']==f and d['definition_sha256']==self.hash(src),'原真实函数体不同','E_PIN')
        n=self.query(p,'node-list',definition_id=f);rows=n['nodes'];u.need(type(rows)is list and n['next_cursor']is None and n['total']==len(rows)<=256,'原函数节点超过表单界限','E_BUDGET')
        result={}
        for row in rows:
            u.need(row['definition_id']==f,'原稳定节点所有者不同','E_PIN')
            if row['kind']!='expr':continue
            u.need(type(row['node_id'])is str and re.fullmatch(r'N[1-9][0-9]{0,18}',row['node_id'])is not None,'原稳定节点身份不同','E_PIN')
            x=self.at(src,row['path']);u.need(self.hash(x)==row['node_sha'],'原稳定节点哈希不同','E_PIN')
            if type(x)is dict and set(x)=={'op','type','bits_hex'}and x['op']=='const_float' and width(x['type']):
                b=width(x['type']);h=x['bits_hex'];u.need(type(h)is str and re.fullmatch('[0-9a-f]{'+str(b//4)+'}',h)is not None,'原实际Float位模式不同','E_PIN')
                result[row['node_id']]={'node_id':row['node_id'],'node_sha':row['node_sha'],'path':row['path'],'width':b,'bits_hex':h,'decimal_label':format_bits(b,h),'value':x}
        self.parent.fixed(p);return result
    def clean(self,x):return {k:x[k]for k in ('node_id','node_sha','path','width','bits_hex','decimal_label')}
    def invoke(self,p,action,q):
        with self.lock:return self._invoke_locked(p,action,q)
    def _invoke_locked(self,p,action,q):
        u=self.u;u.need(not self.commit_flow.finished,'原Float会话已停止，明确重开真实Pin','E_STALE');self.commit_flow.clear();u.need(self.allowed and action in ACTS,'本机未明确开启原Float局部静态预览','E_READONLY')
        self.exact(q,() if action==ACTS[0] else ('definition',) if action==ACTS[1] else ('definition','node_id','old_node_sha','width','representation','value','confirmed'))
        if action==ACTS[2]:u.need(q['confirmed']is True,'明确确认仅静态预览此次Float候选','E_APPROVAL')
        f,lock,ck,c=self.info(p)
        if action==ACTS[0]:return {'ok':True,'program':p,'definitions':[f],'scope':'当前原已检查应用入口中的Float常量；尚不显示其他函数的常量。仅静态预览，无提交权限。'}
        u.need(q['definition']==f,'仅当前原已检查应用入口；不编辑库或其他函数','E_SCOPE')
        rows=self.leaves(p,f)
        if action==ACTS[1]:return {'ok':True,'program':p,'definition':f,'leaves':[self.clean(v)for v in rows.values()]}
        u.need(type(q['node_id'])is str and q['node_id'] in rows,'原当前应用入口的实际Float常量','E_SCOPE');old=rows[q['node_id']]
        u.need(q['old_node_sha']==old['node_sha'],'原稳定节点已经变化','E_STALE')
        u.need(type(q['width'])is int and q['width']==old['width'],'只能保留原常量Float宽度，不改变类型','E_TYPE')
        v=encode_float(u,old['value']['type'],{'representation':q['representation'],'value':q['value']});req={'op':'standard_replace_leaf_v1','node_id':old['node_id'],'old_node_sha':old['node_sha'],'value':{'op':'const_float',**v}}
        z=self.checked_preview(p,req,lock,old,ck,f);delta=z['change']['exact_checked_literal_delta']
        result={'ok':True,'program':p,'definition':f,'old':self.clean(old),'new_bits_hex':v['bits_hex'],'new_decimal_label':format_bits(old['width'],v['bits_hex']),'candidate_revision':z['candidate_revision'],'original_preview_token':z['preview_token'],'candidate_source_sha256':z['candidate_source_sha256'],'checked_receipt_sha256':z['checked_receipt_sha256'],'checked_literal_delta':delta,'preserved_node_identity':True,'allocated_node_ids':[],'all_original_port_and_call_edges_unchanged':True,'status':z['status'],'runtime_cases':z['runtime_cases'],'publication':'none','authorization_granted':False,'scope':'真实原静态检查；独立业务Gate尚未运行，未提交、编译或授权。'}
        return self.commit_flow.offer(p,req,z,lock,old,c['finite_case_count'],result)
    def checked_preview(self,p,req,lock,old,ck,f):
        u=self.u;self.parent.fixed(p);v=req['value']
        z=self.s.cli('preview',p,req,extra=['--standard','bind-0.1'])['preview'];ch=z['change'];pins=z['engine_pins'];delta=ch['exact_checked_literal_delta'];hexsha=lambda x:type(x)is str and re.fullmatch('[0-9a-f]{64}',x)is not None
        u.need(z['program']==p and z['request']==req and z['candidate_revision']==p['revision']+1 and z['status']=='checked_candidate_execution_pending' and z['runtime_cases']=='not_run_in_preview' and z.get('library_lock_provenance')==lock and z['approved_spec_sha256']==u.read_json(self.s.args.workspace,16384)['approved_spec_sha256'] and z['approval_impact']['pending_approval']is False and pins.get('float_project')==OLD and pins.get('float_literal_editor')==EDITOR and pins.get('core_sha256')==CORE,'原实际Float候选身份/范围不同','E_PIN')
        u.need(ch['operation']=='replace_same_width_float_literal' and ch['node_id']==old['node_id'] and ch['definition_id']==f and ch['path']==old['path'] and ch['type']==v['type'] and ch['old_bits_hex']==old['bits_hex'] and ch['new_bits_hex']==v['bits_hex'] and ch['preserved_node_identity']is True and ch['allocated_node_ids']==[] and ch['all_original_port_and_call_edges_unchanged']is True and ch['inverse_source_exact']is True and delta['owner']==f and delta['before_ir_sha256']==ck['checked_ir_sha256'] and old['node_id'] in z['identity_registry']['live'] and all(hexsha(x)for x in (z['preview_token'],z['candidate_source_sha256'],z['checked_receipt_sha256'],delta['after_ir_sha256'])),'原真实单位置Float修改证明不同','E_PIN')
        self.parent.fixed(p)
        return z
