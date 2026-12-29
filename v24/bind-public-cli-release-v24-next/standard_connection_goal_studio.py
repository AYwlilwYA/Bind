"""Host-selected V83 independent target/actual flow and finite repair.
No browser supplied source/goal paths or candidates; no approval or commit.
"""
import hashlib,json,re,secrets,subprocess,tempfile,sys
from pathlib import Path
PROFILE='standard-0.1-workbench-direct-control-clipboard'
GRAPH='standard-0.1-workbench-direct-graph-move'
GRAPH_WORKFLOW_SHA='80d90e132180055274a4d1d5848c30e7985d4602406fc55da6120a6f5785add8'
SCHEMA='bind.standard-connection-goal-repair-v1'
WORKFLOW_SHA='c613b5603fe00da07c49315a844069a0992b008d2593bbce8c1001310d68a88f'
class Workbench:
    def __init__(self,s,args,u):
        self.s,self.u=s,u;self.tasks={};self.images={};self.pin=None
        specs=getattr(args,'connection_goal_task',None)or []
        pp=getattr(args,'connection_goal_pin',None)
        u.need(bool(specs)==bool(pp),'必须同时固定任务和当前程序Pin','E_INPUT')
        if not specs:return
        graph=s.workspace_edit_profile==GRAPH
        u.need(s.workspace and s.workspace_kind=='flat' and s.workspace_edit_profile in (PROFILE,GRAPH) and s.historical_pin is None and not s.navigation_only and not s.allow_goal_edit and not args.allow_commit and not args.allow_run and (not graph or not getattr(args,'allow_graph_commit',False)),'仅明确原控制剪贴板或普通图当前纯权威，目标修复只读','E_SCOPE')
        self.graph=graph;self.workflow_sha=GRAPH_WORKFLOW_SHA if graph else WORKFLOW_SHA
        self.workflow_file=Path(__file__).resolve().parent/('standard_ordinary_connection_goal_repair.py'if graph else'standard_connection_goal_repair.py')
        self.command='standard-ordinary-connection-goal-repair'if graph else'standard-connection-goal-repair'
        u.need(1<=len(specs)<=4,'最多四项明确本机修复任务','E_RESOURCE');self.pin=u.read_json(Path(pp),4096);u.pin_exact(self.pin)
        for i,(label,path,h) in enumerate(specs):
            p=Path(path).resolve();u.need(isinstance(label,str)and 0<len(label)<=128 and re.fullmatch('[0-9a-f]{64}',h)and p.is_file()and p.stat().st_size<=262144 and u.rawsha(p)==h,'精确本机任务SHA','E_PIN')
            r=u.read_json(p,262144);u.need(isinstance(r,dict)and set(r)=={'schema','node_id','old_node_sha','allowed_binding_node_ids','allowed_input_port_ids','goals'}and r['schema']==SCHEMA,'明确原V83请求','E_INPUT')
            gs=r['goals'];u.need(isinstance(gs,list)and 1<=len(gs)<=8,'明确原目标目录','E_INPUT')
            stores={}
            for g in gs:
                u.need(isinstance(g,dict)and set(g)=={'id','store','revision','approved_sha256','args'} and isinstance(g['id'],str)and re.fullmatch('[a-zA-Z0-9_.-]{1,64}',g['id'])and g['id']not in ('.','..'),'明确原目标身份','E_INPUT')
                f=Path(g['store']);u.need(f.is_absolute()and f.is_file()and f.stat().st_size<=64*1024*1024,'原本机独立批准库','E_PIN');stores[str(f)]=u.rawsha(f)
            u.need(len({g['id'] for g in gs})==len(gs),'目标ID唯一','E_INPUT')
            self.tasks[str(i)]={'label':label,'path':p,'sha':h,'request':r,'stores':stores}
    def enabled(self):return bool(self.tasks)
    def meta(self,p):
        return [{'id':i,'label':t['label'],'node_id':t['request']['node_id'],'cases':len(t['request']['goals'])}for i,t in self.tasks.items()] if p==self.pin else []
    def verify(self,p,t):
        u=self.u;u.need(self.enabled() and p==self.pin,'任务仅固定当前原接受版本','E_STALE')
        u.need(u.rawsha(u.cli)==u.cli_sha and u.rawsha(self.workflow_file)==self.workflow_sha,'精确原公开CLI/目标工具版本','E_ENGINE')
        u.need(u.rawsha(t['path'])==t['sha'] and all(u.rawsha(Path(g))==h for g,h in t['stores'].items()),'本机任务或独立批准原库改变','E_STALE')
        v=self.s.cli('check',p);u.need(v['program']==p,'真实当前版本已变化','E_STALE');return v
    def run(self,p,t):
        u=self.u;self.images={};before=self.verify(p,t);req=t['request']
        with tempfile.TemporaryDirectory(prefix='bind-connection-goal-ui-')as tmp:
            root=Path(tmp);pin=root/'pin.json';pin.write_bytes(u.canonical(p));out=root/'actual'
            cmd=[str(u.cli),self.command,'--workspace',str(self.s.args.workspace),'--pin',str(pin),'--request',str(t['path']),'--request-sha256',t['sha'],'--output',str(out),'--trace-limit','4096']
            try:z=subprocess.run(cmd,capture_output=True,timeout=180)
            except subprocess.TimeoutExpired:raise u.error('E_TIMEOUT','实际目标对照超时，未知')
            u.need(len(z.stdout)<=16*1024*1024,'原真实报告超限','E_RESOURCE')
            x=u.parse_json(z.stdout)
            if not(z.returncode==0 and x.get('ok')):raise u.error(x.get('code','E_CLI'),'原目标工具拒绝；请对照本机已固定任务和独立批准')
            u.need(x['program']==p and x['schema']=='bind.standard-connection-goal-repair-report-v1' and x['connection_workflow_sha256']==self.workflow_sha and (not self.graph or x.get('authority_profile')==GRAPH and x.get('approval_granted')is False) and x['publication']=='NOT_PUBLISHED'and x['accepted_transport']['standard_source_sha256']==p['source_sha256'] and x['accepted_transport']['actual_checked_ir_sha256']==before['core']['checked_ir_sha256'],'真实目标报告不匹配当前程序','E_PIN')
            u.need(set(x['approved_goal_pins'])=={g['id']for g in req['goals']}and all(x['approved_goal_pins'][g['id']]['raw_goal_store_sha256']==t['stores'][g['store']]for g in req['goals']),'原独立目标身份不符','E_PIN')
            self.verify(p,t)
            proposal=x['proposal'];u.need((x['status']=='VERIFIED_STANDARD_UNIQUE_CONNECTION_REPAIR_DRAFT')==(proposal is not None),'明确唯一提案或UNKNOWN','E_EVIDENCE')
            def chart(src,status):
                cards=u.read_json(src/'comparison-cards.json',2*1024*1024);u.need(cards['status']==status,'原实际目标对照证据身份不符','E_EVIDENCE')
                dest=root/('svg-'+secrets.token_hex(8));dest.mkdir()
                code="from pathlib import Path;import sys,json;h=Path(sys.argv[1]);sys.path[:0]=[str(h),str(h.parent/'bind-object-model-v30-next'),str(h.parent/'bind-object-model-unify')];from typed_goal_diagram import render;print(json.dumps(render(Path(sys.argv[2]),json.loads(Path(sys.argv[3]).read_bytes()))))"
                try:rr=subprocess.run([sys.executable,'-c',code,str(Path(__file__).resolve().parent),str(dest),str(src/'comparison-cards.json')],capture_output=True,timeout=50)
                except subprocess.TimeoutExpired:raise u.error('E_RENDER','原实际SVG生成超时')
                u.need(rr.returncode==0 and len(rr.stdout)<=4096,'原实际SVG生成拒绝','E_RENDER');hashes=u.parse_json(rr.stdout);ret={'cards_sha256':hashes['cards_sha256']}
                for kind in ('target','comparison'):
                    data=(dest/(kind+'.svg')).read_bytes();h=hashlib.sha256(data).hexdigest()
                    u.need(len(data)<=262144 and h==hashes[kind+'_svg_sha256'],'真实图形回执不符','E_RENDER')
                    key=secrets.token_hex(24);self.images[key]=(p,t,data,h);ret[kind]={'url':'/connection-goal-svg/'+key,'sha256':h}
                return ret
            rows=[];pi=next((i for i,v in enumerate(x['candidates'])if v==proposal),None)
            for v in x['baseline']:
                g=v['goal_id'];u.need(v['actual_core_wire_agreement'] is True,'真实源IR不一致','E_EVIDENCE')
                r={'goal_id':g,'status':v['status'],'actual_steps':v['actual_steps'],'diagram':chart(out/'baseline'/g,v['status']),'matches':sum(z['goal_id']==g for z in x['baseline_exact_consumer_conflicts'])}
                if pi is not None:
                    a=next(a for a in proposal['actual_cases']if a['goal_id']==g);u.need(a['actual_core_wire_agreement']is True,'候选源IR不一致','E_EVIDENCE')
                    r['candidate']={'status':a['status'],'actual_steps':a['actual_steps'],'diagram':chart(out/f'candidate-{pi}'/g,a['status'])}
                rows.append(r)
            choices=[{'id':v['choice']['id'],'kind':v['choice']['kind'],'status':v['status'],'error_code':v.get('error_code'),'case_statuses':[a['status']for a in v['actual_cases']]}for v in x['candidates']]
            result={'ok':True,'program':p,'status':x['status'],'proposal':None if proposal is None else{'choice':proposal['choice'],'edit':proposal['edit'],'candidate_source_sha256':proposal['candidate_source_sha256'],'original_gate_cases':len(proposal['actual_gate']['cases']),'anchored_matches':len(proposal['anchors'])},'baseline_conflicts':len(x['baseline_exact_consumer_conflicts']),'goals':rows,'candidates':choices,'approved_goal_pins':x['approved_goal_pins'],'approved_policy_sha256':x['approved_policy_sha256'],'publication':'NOT_PUBLISHED','commit_available':False}
            u.need(len(u.canonical(result))<=65536,'原有界图形摘要超限','E_BUDGET');self.verify(p,t);return result
    def invoke(self,p,b):
        u=self.u;a=b['action'];u.need(self.enabled(),'本机未明确启用目标修复任务','E_READONLY')
        u.need(set(b)=={'pin','action','task_id'} and a in ('connection-goal-info','connection-goal-evaluate'),'明确固定任务，不接受任意路径或批准','E_INPUT')
        t=self.tasks.get(b['task_id']);u.need(t is not None,'仅本机固定任务','E_SCOPE')
        self.verify(p,t)
        if a=='connection-goal-evaluate':
            try:return self.run(p,t)
            except Exception:self.images={};raise
        r=t['request'];return {'ok':True,'program':p,'label':t['label'],'node_id':r['node_id'],'candidate_binding_ids':r['allowed_binding_node_ids'],'candidate_port_ids':r['allowed_input_port_ids'],'cases':[{'id':g['id'],'approved_sha256':g['approved_sha256'],'revision':g['revision']}for g in r['goals']],'scope':'仅现有原独立审批和许可候选集，不执行任何提交'}
    def svg(self,path):
        key=path.removeprefix('/connection-goal-svg/');r=self.images.get(key)
        self.u.need(r is not None,'没有当前预览图','E_SCOPE');p,t,data,h=r;self.verify(p,t);self.u.need(hashlib.sha256(data).hexdigest()==h,'图形身份变化','E_PIN');return data
