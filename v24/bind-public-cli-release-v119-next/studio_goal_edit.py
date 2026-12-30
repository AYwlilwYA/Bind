"""Visual intent-to-exact GoalStore draft delta adapter.
No storage, proof/evaluator, source mutation, approval, or guessed target.
Actual GoalStore validation + CAS is still the only writer.
"""
import copy,re

SECTIONS=('channels','nodes','edges','cases')
EDGES=('then','requires','on_true','on_false','observes','state_after','indexed_correspondence','same_completion','observed_order')
CASES=('indexed_correspondence','same_completion','observed_order')
NODE_KINDS=('role','obligation','input','output','state','event')
def profile(doc):
    frame=any('frame_condition'in c for c in doc.get('channels',[]))
    leaf=any('runtime_leaf'in c for c in doc.get('channels',[]))or any(e['kind']=='causal_before'for e in doc.get('edges',[]))or any(e['kind']=='causal_before'for c in doc.get('cases',[])for e in c['edges'])
    if frame and leaf:return 'unsupported_mixed'
    return 'frame'if frame else'runtime-leaf'if leaf else'ordinary'

class Editor:
    def __init__(self,studio,util,host_profile):
        self.s=studio;self.u=util;self.host_profile=host_profile
    def need(self,x,msg,code='E_INPUT'):self.u.need(x,msg,code)
    def chosen(self,doc):
        current=profile(doc);selected=current if self.host_profile=='existing' else self.host_profile
        self.need(current!='unsupported_mixed' and (current=='ordinary' or selected==current),'独立目标profile不能静默转换或混合','E_SCOPE')
        # Frame-only cannot reinterpret an existing ordinary case/role goal.
        self.need(not(selected=='frame' and current!='frame'),'frame-only为独立已选目标profile，不能自动转换普通目标','E_SCOPE')
        return selected
    def flags(self,doc):
        p=self.chosen(doc)
        return ['--leaf-profile']if p=='runtime-leaf'else['--frame-profile']if p=='frame'else[]
    def name(self,x):
        self.need(type(x)is str and 0<len(x.encode('utf8'))<=512 and '\0'not in x,'需要显式非空稳定ID/语义标签','E_ID');return x
    def exact_fields(self,req,keys):self.need(isinstance(req,dict) and set(req)==set(keys),'未知或多余的目标编辑字段')
    def path(self,path,pattern=False):
        self.need(type(path)is list and len(path)<=16,'请选择有界路径段','E_INPUT')
        for x in path:
            self.need((type(x)is str and 0<len(x.encode())<=512 and '\0'not in x)or(type(x)is int and 0<=x<1<<31)or(pattern and x=={'each':'list'}),'路径段必须是字段、明确索引或允许域[*]','E_INPUT')
        return copy.deepcopy(path)
    def compare(self,draft):
        dp=draft['pin'];doc=draft['payload'];base=None
        rev=dp['base_approved_revision']
        if rev:
            base=self.s.goal_call('view',['--approved','--revision',rev])['value']
            self.need(base['pin']['approved_sha256']==dp['base_approved_sha256'] and base['pin']['store_id']==dp['store_id'],'草案与独立批准基线不一致','E_PIN')
        prior=base['payload']if base else {s:[]for s in SECTIONS};changes=[];total=0;counts={}
        for sec in SECTIONS:
            a={v['id']:v for v in prior[sec]};b={v['id']:v for v in doc[sec]};counts[sec]={'added':0,'removed':0,'changed':0}
            for k in sorted(set(a)|set(b)):
                x,y=a.get(k),b.get(k)
                if self.u.canonical(x)==self.u.canonical(y):continue
                st='added'if x is None else'removed'if y is None else'changed';total+=1;counts[sec][st]+=1
                if len(changes)>=48:continue
                row={'section':sec,'id':k,'status':st,'before_sha256':self.u.digest(x)if x is not None else None,'after_sha256':self.u.digest(y)if y is not None else None}
                for n,val in [('before',x),('after',y)]:
                    if val is not None and len(self.u.canonical(val))<=8192:row[n+'_json']=self.u.safe_text(val)
                    elif val is not None:row[n+'_omitted']=True
                changes.append(row)
        head=self.s.goal_call('view',['--head'])['value']
        return {'schema':'bind.studio-goal-draft-diff-v1','draft_pin':dp,'base_approved_pin':base['pin']if base else None,'current_approved_pin':head,'base_is_current_approval':head['approved_revision']==rev and head['approved_sha256']==dp['base_approved_sha256'],'profile':self.chosen(doc),'counts':counts,'changes':changes,'omitted':max(0,total-len(changes)),'scope':'actual separate GoalStore draft vs immutable approved payload; not program or implementation verification'}
    def view_draft(self,draft_id):
        x=self.s.goal_call('view',['--draft',self.name(draft_id)])
        if x['value']['status']=='draft':
            x['value']['comparison']=self.compare(x['value'])
            # Exact display strings from independently authored expectation,
            # not JS Number and not an actual program result.
            cases={}
            for c in x['value']['payload']['cases'][:32]:
                rows=[]
                for channel,obs in c['observations'].items():
                    for o in obs:
                        if len(rows)>=64:break
                        v=o['value'];rows.append({'id':o['id'],'channel':channel,'role_id':o['role_id'],'value_json':self.u.safe_text(v)if len(self.u.canonical(v))<=512 else '[完整期望值SHA '+o['value_sha256']+']'})
                cases[c['id']]=rows
            x['value']['visual_expected_cases']=cases
        return x
    def new_draft(self):
        head=self.s.goal_head();a=head['approved'];self.need(a is not None,'需要现有独立批准目标作为本次草案基线','E_SCOPE')
        pin=self.s.goal_call('draft',self.flags(a['payload']))['value'];return self.view_draft(pin['draft_id'])
    def current(self,dp):
        self.need(isinstance(dp,dict) and 'draft_id'in dp,'需要完整真实草案Pin','E_PIN')
        v=self.s.goal_call('view',['--draft',self.name(dp['draft_id'])])['value']
        self.need(v['pin']==dp and v['status']=='draft','目标草案已变化或不可编辑','E_STALE');return v
    def bind_delta(self,dp,doc,delta):
        # Existing GoalStore.bind changes only the unapproved draft.
        p=self.s.goal_call('bind',self.flags(doc),payloads=[('--pin',dp),('--delta',delta)])['value']
        return self.view_draft(p['draft_id'])
    def edit(self,body):
        self.need(self.s.allow_goal_edit,'本机会话未授权编辑独立目标草案','E_READONLY')
        self.exact_fields(body,('draft_pin','edit'));dp=body['draft_pin'];req=body['edit'];v=self.current(dp);doc=v['payload'];p=self.chosen(doc)
        self.need(isinstance(req,dict)and isinstance(req.get('op'),str),'明确目标编辑动作')
        op=req['op'];tables={sec:{x['id']:x for x in doc[sec]}for sec in SECTIONS}
        def add(sec,obj):
            i=self.name(obj['id']);self.need(i not in tables[sec],'稳定目标ID已经存在','E_ID');return {'section':sec,'id':i,'value':obj}
        def replace(sec,obj):return {'section':sec,'id':obj['id'],'value':obj}
        def delete(sec,id):
            self.need(self.name(id)in tables[sec],'目标对象不存在','E_REF')
            return {'section':sec,'id':id,'value':None}
        def get(sec,id):self.need(self.name(id)in tables[sec],'目标对象不存在','E_REF');return copy.deepcopy(tables[sec][id])
        def profile_not_frame():self.need(p!='frame','frame-only 目标不混入普通节点/因果关系','E_SCOPE')
        if op=='add_node':
            profile_not_frame();self.exact_fields(req,('op','id','kind','role','channel','obligation'))
            k=req['kind'];self.need(k in NODE_KINDS,'未知目标节点类型');n={'id':self.name(req['id']),'kind':k,'role':self.name(req['role'])}
            if k in ('input','output','state','event'):
                ch=get('channels',req['channel']);self.need(ch['role_paths']==[],'有角色签名的通道需明确签名，此表单不猜测','E_SCOPE');n.update(channel=ch['id'],role_signature=[])
            else:self.need(req['channel']is None,'逻辑节点不能自称实际观测')
            if k=='obligation':n['obligation']=copy.deepcopy(req['obligation'])
            else:self.need(req['obligation']is None,'普通角色不能冒充义务')
            delta=[add('nodes',n)]
        elif op in ('remove_node','remove_edge','remove_channel'):
            profile_not_frame();self.exact_fields(req,('op','id'));sec={'remove_node':'nodes','remove_edge':'edges','remove_channel':'channels'}[op];delta=[delete(sec,req['id'])]
        elif op=='add_edge':
            profile_not_frame();self.exact_fields(req,('op','id','from','to','kind'));k=req['kind'];self.need(k in EDGES or(k=='causal_before'and p=='runtime-leaf'),'此profile未许可该关系','E_SCOPE')
            a=get('nodes',req['from']);b=get('nodes',req['to']);self.need(not any(e['from']==a['id']and e['to']==b['id']and e['kind']==k for e in doc['edges']),'相同目标关系已经存在','E_EDIT')
            delta=[add('edges',{'id':self.name(req['id']),'from':a['id'],'to':b['id'],'kind':k})]
        elif op in ('add_case_edge','remove_case_edge'):
            profile_not_frame();self.exact_fields(req,('op','case_id','from','to','kind'));case=get('cases',req['case_id']);k=req['kind'];self.need(k in CASES or(k=='causal_before'and p=='runtime-leaf'),'此profile未许可该案例关系','E_SCOPE')
            ids={x['id']for rows in case['observations'].values()for x in rows};self.need(req['from']in ids and req['to']in ids,'请选择原有独立期望事件，不从实际日志猜测','E_REF')
            edge={k0:req[k0]for k0 in ('from','to','kind')}
            if op=='add_case_edge':self.need(edge not in case['edges'],'相同案例关系已存在','E_EDIT');case['edges'].append(edge)
            else:self.need(case['edges'].count(edge)==1,'请选择唯一原有案例关系','E_REF');case['edges'].remove(edge)
            delta=[replace('cases',case)]
        elif op=='add_leaf':
            self.need(p=='runtime-leaf','本机需明确runtime-leaf目标profile','E_SCOPE')
            self.exact_fields(req,('op','channel_id','node_id','role','node_kind','def_id','selector_kind','selector_value','value_path','cardinality'))
            i=self.name(req['channel_id']);fid=self.name(req['def_id']);k=req['selector_kind'];val=self.name(req['selector_value']);path=self.path(req['value_path']);ep=None
            sel={'schema':'bind.runtime-leaf-selector-v1','kind':k,'def_id':fid,'value_path':path}
            if k=='activation_input':sel['port_id']=val;ep={'def_id':fid,'kind':'input_port','port_id':val}
            elif k=='return_value':sel['exit']=val;ep={'def_id':fid,'kind':'return','exit':val}
            elif k=='branch_condition':sel['source_path']=val
            else:raise self.u.error('E_INPUT','未知观测选择方式')
            self.need(req['node_kind']in ('input','output','state','event'),'需要观测角色类型')
            role=self.name(req['role']);ch={'id':i,'role':role,'path':['runtime',i],'cardinality':req['cardinality'],'role_paths':[],'endpoint':ep,'runtime_leaf':sel}
            node={'id':self.name(req['node_id']),'kind':req['node_kind'],'role':role,'channel':i,'role_signature':[]}
            # If pre-existing concrete cases need expectations for this new
            # leaf, the real profile validator rejects; never synthesize values.
            delta=[add('channels',ch),add('nodes',node)]
        elif op in ('frame_add_allow','frame_remove_allow'):
            self.need(p=='frame','仅独立frame目标允许域编辑','E_SCOPE');self.exact_fields(req,('op','channel_id','path'))
            ch=get('channels',req['channel_id']);c=ch['frame_condition'];path=self.path(req['path'],True)
            if op=='frame_add_allow':self.need(path not in c['allow'],'允许路径已存在','E_EDIT');c['allow'].append(path)
            else:self.need(c['allow'].count(path)==1,'请选择原有明确路径','E_REF');c['allow'].remove(path)
            delta=[replace('channels',ch)]
        elif op=='frame_add':
            self.need(p=='frame','仅独立frame目标允许此规则','E_SCOPE')
            self.exact_fields(req,('op','channel_id','node_id','role','before_port','before_path','after_path'))
            i=self.name(req['channel_id']);role=self.name(req['role']);c={'schema':'bind.frame-condition-v1','before':{'port_id':self.name(req['before_port']),'path':self.path(req['before_path'])},'after':{'exit':'value','path':self.path(req['after_path'])},'allow':[]}
            ch={'id':i,'role':role,'path':['frame',i],'cardinality':'one','role_paths':[],'endpoint':{'def_id':doc['root_def_id'],'kind':'return','exit':'value'},'frame_condition':c}
            n={'id':self.name(req['node_id']),'kind':'state','role':role,'channel':i,'role_signature':[]};delta=[add('channels',ch),add('nodes',n)]
        elif op=='frame_remove':
            self.need(p=='frame','仅frame profile','E_SCOPE');self.exact_fields(req,('op','channel_id'))
            c=get('channels',req['channel_id']);ns=[n for n in doc['nodes']if n.get('channel')==c['id']]
            self.need(len(ns)==1,'frame角色身份不唯一','E_REF');delta=[delete('channels',c['id']),delete('nodes',ns[0]['id'])]
        else:raise self.u.error('E_INPUT','未知独立目标编辑动作')
        return self.bind_delta(dp,doc,delta)
