"""Host-pinned affected-root review in the ordinary Studio.
No evaluator, new edit authority, approval or path supplied by a browser.
"""
import json, subprocess, tempfile, os, copy
from pathlib import Path

PROFILE='standard-0.1-workbench-direct-multi-entry-edit'
class Workbench:
    def __init__(self,s,args,u):
        self.s=s;self.u=u;self.tasks={};self.manifest=None;self.cache=None;self.family=None
        path=getattr(args,'affected_goal_manifest',None);h=getattr(args,'affected_goal_manifest_sha256',None)
        u.need(bool(path)==bool(h),'本机目标目录须精确SHA','E_PIN')
        if path is None:return
        u.need(s.workspace and s.workspace_kind=='flat' and s.workspace_edit_profile==PROFILE and s.historical_pin is None and not s.navigation_only and not any((args.allow_run,args.allow_commit,getattr(args,'allow_graph_commit',False),s.allow_goal_edit,s.goal_store,getattr(args,'graph_goal_manifest',None),getattr(args,'allow_standard_goal_workflow',False))),'仅明确普通多入口当前工程只读目标复测；不混用旧授权','E_SCOPE')
        self.manifest=Path(path).resolve();self.msha=h
        u.need(self.manifest.is_file() and self.manifest.stat().st_size<=131072 and u.rawsha(self.manifest)==h,'本机目标目录SHA不匹配','E_PIN')
        m=u.read_json(self.manifest,131072)
        u.need(set(m)=={'schema','base_pin','base_pin_sha256','current_pin','current_pin_sha256','index_cache','targets','repair_family'} and m['schema']=='bind.affected-goal-studio-v1' and type(m['targets'])is list and 1<=len(m['targets'])<=16,'明确有界受影响根目标目录','E_INPUT')
        self.cfg=Path(args.workspace).resolve();self.cfgsha=u.rawsha(self.cfg);cfg=u.read_json(self.cfg,16384)
        self.db=Path(cfg['database']).resolve();self.dbid=(self.db.stat().st_dev,self.db.stat().st_ino)
        self.policy=Path(cfg['policy']).resolve();self.policysha=u.rawsha(self.policy)
        self.pins={}
        for k in ('base_pin','current_pin'):
            p=Path(m[k]).resolve();u.need(p.is_file()and p.stat().st_size<=4096 and u.rawsha(p)==m[k+'_sha256'],'精确原已接受Pin文件','E_PIN')
            value=u.read_json(p,4096);u.pin_exact(value);self.pins[k]=(p,m[k+'_sha256'],value)
        self.base=self.pins['base_pin'][2];self.current=self.pins['current_pin'][2]
        u.need(self.base['store_id']==self.current['store_id']==cfg['store_id'] and self.base['revision']+1==self.current['revision'],'精确相邻同一权威版本','E_STALE')
        self.cache=Path(m['index_cache']).absolute();u.need(self.cache.is_dir()and not self.cache.is_symlink(),'本机既有准确认证缓存','E_PIN')
        used=set()
        for i,t in enumerate(m['targets']):
            u.need(set(t)=={'root','label','store','revision','approved_sha256'} and type(t['root'])is str and 0<len(t['root'])<=512 and type(t['label'])is str and 0<len(t['label'])<=120 and type(t['revision'])is int and t['revision']>0,'明确已有独立批准目标','E_INPUT')
            st=Path(t['store']).resolve();u.need(st.is_file() and st.stat().st_size<=64*1024*1024 and str(st)not in used,'独立目标库必须唯一且有界','E_SCOPE');used.add(str(st))
            t=copy.deepcopy(t);t['store']=str(st);t['raw_sha']=u.rawsha(st);t['id']=str(i);t['goal_pin']=self.goal(t);self.tasks[t['id']]=t
        if m['repair_family']is not None:
            f=m['repair_family'];u.need(type(f)is dict and set(f)=={'node_id','values'} and type(f['node_id'])is str and len(f['node_id'])<=64 and type(f['values'])is list and 1<=len(f['values'])<=4 and all(type(v)is str and len(v.encode())<=256 for v in f['values'])and len(set(f['values']))==len(f['values']),'本机明确的有限文本常量候选','E_INPUT')
            self.family=f
        self.meta(self.current)
    def enabled(self):return self.manifest is not None
    def cli(self,args,timeout=240):
        u=self.u;u.need(u.rawsha(u.cli)==u.cli_sha,'准确冻结CLI不匹配','E_ENGINE')
        try:z=subprocess.run([str(u.cli),*map(str,args)],capture_output=True,timeout=timeout,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
        except subprocess.TimeoutExpired as e:raise u.error('E_TIMEOUT','实际目标复测超时，未知')from e
        u.need(len(z.stdout)<=2*1024*1024 and u.rawsha(u.cli)==u.cli_sha,'实际CLI响应/身份不符','E_ENGINE')
        x=u.parse_json(z.stdout)
        if z.returncode or not x.get('ok'):raise u.error(x.get('code','E_CLI'),x.get('error','实际CLI拒绝'))
        return x
    def goal(self,t):
        u=self.u;head=self.cli(['goal','view','--store',t['store'],'--head'])['value']
        v=self.cli(['goal','view','--store',t['store'],'--approved','--revision',t['revision']])['value']
        u.need(head==v['pin']and head['approved_sha256']==t['approved_sha256']==u.digest(v['object'])and v['payload']['root_def_id']==t['root'] and u.rawsha(Path(t['store']))==t['raw_sha'],'原独立批准目标/root不匹配','E_PIN')
        return head
    def verify(self,p):
        u=self.u;u.need(self.enabled(),'本机未授权受影响目标目录','E_READONLY')
        u.need(p==self.current and u.rawsha(self.manifest)==self.msha and u.rawsha(self.cfg)==self.cfgsha and u.rawsha(self.policy)==self.policysha and self.dbid==(self.db.stat().st_dev,self.db.stat().st_ino) and all(u.rawsha(q)==h for q,h,_ in self.pins.values()),'原目录/ProgramPin/Authority变化；重新明确选择','E_STALE')
        u.need(all(u.rawsha(Path(t['store']))==t['raw_sha']and self.goal(t)==t['goal_pin']for t in self.tasks.values()),'原独立批准变化','E_STALE')
        x=self.s.query(p,{'relation':'standard-entry-points','max_bytes':262144});u.need(x['program']==p,'原已接受当前Pin变化','E_STALE')
        entries=x['multi_entry']['entries'];u.need(2<=len(entries)<=8 and all(t['root']in entries for t in self.tasks.values()),'批准目标必须属于确切原入口','E_SCOPE')
        return entries
    def meta(self,p):
        if not self.enabled():return {'enabled':False}
        roots=self.verify(p)
        return {'enabled':True,'base_revision':self.base['revision'],'current_revision':p['revision'],'roots':[{'root':f,'targets':[{'id':t['id'],'label':t['label'],'approved_revision':t['revision']}for t in self.tasks.values()if t['root']==f]}for f in sorted(roots)],'repair_family':self.family,'scope':'本机固定原独立目标，只复测，不提交/批准'}
    def impact(self,p):
        self.verify(p)
        x=self.cli(['project','compare-impact','--index-cache',self.cache,'--base-pin',self.pins['base_pin'][0],'--pin',self.pins['current_pin'][0],'--all-root-dependency-impact'])
        self.u.need(x['schema']=='bind-authenticated-all-root-impact-v1'and x['base_program']==self.base and x['current_program']==p and x['authorization_granted']is False and x['committed']is False and x['metrics']['source_bytes_read']==x['metrics']['semantic_full_scans']==0,'精确认证关联回执','E_PIN')
        self.verify(p)
        return {'ok':True,'program':p,'base_program':self.base,'roots':x['roots'],'changed_definition_ids':x['changed_definition_ids'],'metrics':x['metrics'],'scope':'静态路径只用于选取复测范围，不代表目标通过'}
    def review(self,p,ids,repair):
        u=self.u;self.verify(p)
        u.need(type(ids)is list and 1<=len(ids)<=8 and all(type(i)is str and i in self.tasks for i in ids)and len(set(ids))==len(ids)and len({self.tasks[i]['root']for i in ids})==len(ids) and type(repair)is bool and(not repair or self.family is not None),'明确选择已授权独立目标；每根一个，禁止新路径/批准/修复范围','E_READONLY')
        with tempfile.TemporaryDirectory(prefix='studio-affected-goal-')as d:
            out=Path(d)/'review';args=['standard-affected-goal-review','--workspace',self.cfg,'--base-pin',self.pins['base_pin'][0],'--pin',self.pins['current_pin'][0],'--index-cache',self.cache,'--output',out]
            for i in ids:
                t=self.tasks[i];args+=['--goal',t['root'],t['store'],t['revision'],t['approved_sha256']]
            if repair:
                args+=['--repair-node',self.family['node_id']]
                for v in self.family['values']:args+=['--candidate-text='+v]
            x=self.cli(args,timeout=300)
            u.need(x['schema']=='bind-standard-affected-goal-review-v1' and x['program']==p and x['base_program']==self.base and x['publication']=='NOT_PUBLISHED'and x['approval_granted']is False and x['goal_approval_transferred']is False and u.read_json(out/'review.json',2*1024*1024)==x,'原真实目标复测回执不符','E_PIN')
            self.verify(p)
            # No raw GoalStore path, owner credentials, preview token, or
            # execution grants are returned to the browser.
            candidates=[{'literal':c['edit']['value']['value'],'status':c['status'],'all_original_gate_cases':c.get('all_original_gate_cases'),'goal_statuses':{f:r['status']for f,r in c.get('goal_results',{}).items()},'candidate_source_sha256':c.get('candidate_source_sha256')}for c in x['candidate_family']]
            return {'ok':True,'program':p,'selected_roots':x['selected_roots'],'actual_reobserved_roots':x['actual_reobserved_roots'],'roots':x['roots'],'original_gate_cases':x['stored_original_gate_cases'],'repair_status':x['repair_status'],'candidates':candidates,'proposal_literal':x['proposal']['edit']['value']['value']if x['proposal']else None,'publication':'NOT_PUBLISHED','approval_granted':False,'goal_approval_transferred':False}
    def invoke(self,p,body):
        u=self.u;action=body.get('action')
        if action=='affected-goal-impact':
            u.need(set(body)=={'pin','action'},'仅固定本机范围','E_READONLY');return self.impact(p)
        u.need(action=='affected-goal-review'and set(body)=={'pin','action','selected_targets','repair'},'仅明确选择目标/隔离候选，无审批或发布','E_READONLY')
        return self.review(p,body['selected_targets'],body['repair'])
