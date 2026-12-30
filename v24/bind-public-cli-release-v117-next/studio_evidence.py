"""Bounded UI bridge to existing actual explore/repair CLI.
No source authority, new evaluator, approval or repair publication path.
"""
from __future__ import annotations
import copy,json,hashlib,re,shutil,subprocess,tempfile,sys
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'bind-object-model-unify'))
import guided_search,guided_interactions,flow_evidence
from experiments.object_view import Error as ComponentError
from goal_alignment_view import pinned_file

MAX_COLLECTION=4*1024*1024
MAX_ROWS=48
HEX=re.compile(r'[0-9a-f]{64}\Z')
def exact_frame_case(detail,case,pin,checked,goal_pin):
    # Same source AND specific actual input/result journal, not a different
    # case under an equally approved target. Unknown for other detail shapes.
    if not isinstance(detail,dict) or detail.get('schema')!='bind.frame-observation-v1':
        return False
    if not(detail.get('approved_target_sha256')==goal_pin.get('approved_sha256') and detail.get('program')==pin and detail.get('checked_ir_sha256')==checked and detail.get('journal_sha256')==case.get('journal_sha256') and detail.get('args_sha256')==case.get('args_sha256')):
        return False
    issues=[v for c in detail.get('conditions',[]) for v in c.get('violations',[])]
    summary=case.get('target',{})
    return summary.get('status')==detail.get('status') and summary.get('first_issue')==(issues[0]if issues else None)


class Workbench:
    def __init__(self,studio,args,util):
        self.s=studio;self.u=util;self.views={};self.repair=None;self.goal=None;self.pin=None
        d=getattr(args,'guided_domain',None);h=getattr(args,'guided_domain_sha256',None);p=getattr(args,'guided_pin',None)
        self.domain=None;self.domain_hash=None;self.domain_pin=None;self.domain_paths=[];self.domain_axes=[];self.domain_profile=None;self.remaining=0
        self.observations=getattr(args,'exploration_observation',None)or []
        self.repair_spec=getattr(args,'repair_evidence',None);self.enable_repair=bool(self.repair_spec or getattr(args,'frame_repair_preview',False))
        self.use_goal=bool(getattr(args,'guided_use_approved_goal',False))
        self.need(bool(d)==bool(h)==bool(p),'guided domain requires host seed, exact raw SHA and ProgramPin','E_PIN')
        self.need(len(self.observations)<=2,'at most two recorded exploration collections','E_RESOURCE')
        if self.observations:
            self.observations=[(Path(a).resolve(),b)for a,b in self.observations]
        if self.repair_spec:
            self.repair_spec=(Path(self.repair_spec[0]).resolve(),self.repair_spec[1])
        if d:
            self.need(not studio.navigation_only,'pure source navigation cannot execute guided candidates','E_READONLY')
            self.domain_file=Path(d).resolve();self.domain_hash=h;self.domain_pin=util.read_json(Path(p),4096);util.pin_exact(self.domain_pin)
            doc=self.exact(self.domain_file,h,65536)
            self.need(doc.get('schema')in ('bind.predicate-search-v1','bind.interaction-search-v1') and 'vary'in doc,'host must explicitly list allowed guided input scopes','E_SCOPE')
            interaction=doc.get('schema')=='bind.interaction-search-v1'
            self.need(type(args.guided_max_executions)is int and (4<=args.guided_max_executions<=8 if interaction else 1<=args.guided_max_executions<=4) and type(args.guided_max_total_budget)is int and 1<=args.guided_max_total_budget<=500000 and type(args.guided_max_runs)is int and 1<=args.guided_max_runs<=2,'UI guided bounds exceeded','E_RESOURCE')
            alignment,report,_,causal,simulation,pins=flow_evidence.components()
            try:entry,cases,derived=(guided_interactions if interaction else guided_search).accept(doc,simulation)
            except ComponentError as e:raise self.u.error(e.code,str(e))
            seed=cases[0][1]
            self.need(seed['budget']<=args.guided_max_total_budget and seed['trace_limit']<=512,'bounded UI seed budget/trace cap','E_RESOURCE')
            self.domain=doc;self.domain_profile=derived.get('profile','single_leaf_predicate')
            self.domain_axes=derived['axes']if interaction else []
            self.domain_paths=[a['path']for a in self.domain_axes]if interaction else derived['leaf_paths']
            self.remaining=args.guided_max_runs
            self.max_executions=args.guided_max_executions;self.max_budget=args.guided_max_total_budget
        self.need(not self.use_goal or (self.domain and studio.goal_store),'guided goal requires explicit host seed and same independent GoalStore','E_PIN')
    def need(self,cond,msg,code='E_INPUT'):self.u.need(cond,msg,code)
    def exact(self,p,h,cap=MAX_COLLECTION):
        self.need(isinstance(h,str) and HEX.fullmatch(h) and p.is_file()and not p.is_symlink() and p.stat().st_size<=cap,'bounded exact local evidence required','E_PIN')
        try:return pinned_file(p,h,lambda path:self.u.read_json(path,cap),max_bytes=cap)
        except ComponentError as e:raise self.u.error(e.code,str(e))
    def active(self):return bool(self.domain or self.observations or self.enable_repair)
    def checked_pin(self,pin):
        self.u.pin_exact(pin);self.need(self.pin==pin,'session evidence belongs to another ProgramPin; refresh','E_STALE')
        # Existing real source query validates current/historical expected pin.
        self.s.query(pin,{'relation':'contains','limit':1,'max_bytes':8192})
    def load(self,directory,h,pin,*,grade,target_pin=None):
        m=self.exact(directory/'manifest.json',h)
        self.need(m.get('schema')=='bind.flow-evidence-collection-v1' and m.get('program')==pin and m.get('summary',{}).get('program')==pin,'different exact ProgramPin; no attached observation','E_STALE')
        rows=m['files'];self.need(isinstance(rows,list)and len(rows)<=64,'bounded collection members','E_RESOURCE')
        table={};total=0
        for row in rows:
            name=row['file'];self.need(set(row)=={'file','bytes','sha256'} and isinstance(name,str) and Path(name).name==name and name not in table and type(row['bytes'])is int and row['bytes']>=0,'invalid exact evidence member','E_PIN')
            total+=row['bytes'];self.need(total<=MAX_COLLECTION,'UI exploration evidence bound; use smaller exploration','E_RESOURCE');table[name]=row
        files={}
        for name,row in table.items():
            p=directory/name;self.need(p.is_file()and not p.is_symlink()and p.stat().st_size==row['bytes']and self.u.rawsha(p)==row['sha256'],'manifest member changed','E_PIN')
            # Only selected JSON projections are parsed, all members hashed.
            if name in ('exploration.json','predicate-search.json','interaction-search.json','flow.json','finite-domain.json'):files[name]=self.exact(p,row['sha256'])
        if 'interaction-search.json'in files:
            from studio_interaction_view import project
            try:view=project(self,directory,m,table,files,pin,grade,target_pin)
            except ComponentError as e:raise self.u.error(e.code,str(e))
            self.need(self.u.rawsha(directory/'manifest.json')==h and view['manifest_sha256']==h,'interaction manifest changed during read','E_PIN')
            self.views[h]=view;return view
        self.need({'exploration.json','predicate-search.json','flow.json'}<=set(files),'requires actual predicate-guided collection','E_SCOPE')
        summary=files['exploration.json'];search=files['predicate-search.json'];graph=files['flow.json'];checked=summary['checked_ir_sha256']
        self.need(summary==m['summary'] and search.get('schema')=='bind.predicate-guided-search-v1' and summary.get('schema')=='bind.actual-finite-exploration-v1' and summary['guided_search']['sha256']==self.u.digest(search) and graph['program']==search['program']==pin and graph['checked']['checked_ir_sha256']==search['checked_ir_sha256']==checked and search['global_completeness'] is False,'guided summary/checked source identity differs','E_PIN')
        edges={(e['guard']['def_id'],e['guard']['pc'],e['guard']['path'],e['guard']['condition']) for e in graph['edges']if e.get('kind')=='control'and e.get('role')in ('branch_true','branch_false')}
        def loc(v):return (v['definition'],v['pc'],v['path'],v['condition'])
        branches=summary['branches'];self.need(all(loc(r['locator'])in edges for r in branches),'observed branch locator differs from pinned checked flow','E_PIN')
        actual={r['case']:r for r in search['actual_observations']}
        for a in actual.values():self.need(all(loc(e)in edges for e in a.get('actual_new_edges',[])),'actual new edge differs from pinned flow','E_PIN')
        # A historical collection may contain observations under a differently
        # approved target. Do not attach them to the current approved Goal.
        target_known=target_pin is not None
        # Existing exploration summaries don't always record a target pin
        # globally. Read target per-case evidence only if its exact object
        # digest matches the host-approved target.
        target_cases={}
        if target_known:
            for c in summary['cases']:
                # Actual per-case target evidence files are emitted by explore.
                n=c.get('target_file')
                if n not in table:continue
                r=table[n];x=self.exact(directory/n,r['sha256'])
                if exact_frame_case(x,c,pin,checked,target_pin):target_cases[c['case']]=x
        # For a fresh run the exact approved target is host-selected and
        # passed to the actual CLI; frame per-case reports still retain hash.
        cases=[]
        for c in summary['cases'][:32]:
            a={k:c.get(k)for k in ('case','status','outcome','code','steps','coverage_complete','omitted_events','journal_sha256','args_sha256')}
            if c['case']in target_cases:a['target']=c.get('target',{'status':'unknown'});a['target_evidence_sha256']=self.u.digest(target_cases[c['case']])
            elif c.get('target',{}).get('status')=='not_requested':a['target']={'status':'not_requested'}
            else:a['target']={'status':'unknown','reason':'not attached to the same explicitly approved goal pin'}
            cases.append(a)
        selected=[]
        for r in search['candidates'][:MAX_ROWS]:
            sid=r.get('selected_id');a=actual.get(sid)or{}
            selected.append({'id':sid,'path':r['path'],'before_json':self.u.safe_text(r['from']),'after_json':self.u.safe_text(r['to']),
             'abstract_new_edges':r['abstract_new_edges'][:12],'abstract_omitted':max(0,len(r['abstract_new_edges'])-12),
             'actual_status':a.get('status','not_executed'),'actual_new_edges':a.get('actual_new_edges',[])[:12],
             'actual_omitted':max(0,len(a.get('actual_new_edges',[]))-12),'target':next((c['target']for c in cases if c['case']==sid),{'status':'unknown'})})
        # Exact checked locator, no persistent OpID invented. Keep observed
        # and unknown rows independently bounded.
        arranged=sorted(branches,key=lambda e:(0 if e['actual_count'] else 1,self.u.canonical(e['locator'])))
        brows=[{k:e.get(k)for k in ('locator','static','actual_count','finite_status','unknown_cases','observed_cases','known_zero_cases','witness')}for e in arranged[:MAX_ROWS]]
        view={'schema':'bind.studio-guided-view-v1','program':pin,'checked_ir_sha256':checked,'manifest_sha256':h,'source_grade':grade,'entry':summary['entry'],
              'status':summary['status'],'configured_cases':summary['configured_cases'],'executed_cases':summary['executed_cases'],'definite_complete_cases':summary['definite_complete_cases'],
              'unknown_or_unexecuted_cases':summary['unknown_or_unexecuted_cases'],'global_completeness':False,'scope':summary['scope'],
              'selected_count':search['selected_count'],'actual_new_branch_cases':search['actual_new_branch_cases'],'candidates':selected,'candidates_omitted':max(0,len(search['candidates'])-MAX_ROWS),
              'branches':brows,'branches_omitted':max(0,len(branches)-MAX_ROWS),'cases':cases,'approved_goal_pin':target_pin if target_cases else None,
              'target_status':'exact_matching_case_evidence'if target_cases else'not_attached_or_unknown',
              'independent_target_counterexamples':[{**x,'first_issue_json':self.u.safe_text(x.get('first_issue'))}for x in summary['independent_target_counterexamples'] if x.get('case')in target_cases][:16],
              'faults':summary['actual_fault_witnesses'][:16]}
        self.need(self.u.rawsha(directory/'manifest.json')==h,'manifest changed during read','E_PIN')
        self.views[h]=view;return view
    def branch_key(self,v):return self.u.canonical(v)
    def source_anchor(self,pin,fid,rel=None,node_sha=None,checked_path=None):
        # Public query is the only source identity authority. Match a checked
        # path to an actually existing semantic node, exactly once.
        row=self.s.query(pin,{'relation':'self','select':fid,'expand':True,'max_bytes':65536})['query']['rows'][0]
        body=row.get('source_object');self.need(isinstance(body,dict),'source definition not fully available','E_SCOPE')
        matches=[]
        for path,k,n in self.u.semantic_nodes(body):
            path=list(path)
            if k not in ('expr','stmt'):continue
            if rel is not None and path!=rel:continue
            if checked_path is not None and '$/defs/'+fid+'/'+ '/'.join(map(str,path))!=checked_path:continue
            if node_sha is not None and self.u.digest(n)!=node_sha:continue
            matches.append((path,k,n))
        self.need(len(matches)==1,'checked locator has no unique exact source semantic position','E_SCOPE')
        path,k,n=matches[0];anchor={'definition_id':fid,'relative_path':path,'kind':k,'locator':row['origin']['path']+path,'node_sha':self.u.digest(n)}
        result=self.s.position(pin,{'pin':pin,'definition_id':fid,'locator':anchor['locator'],'node_sha':anchor['node_sha']})
        self.need(result['position']['relative_path']==path and result['position']['kind']==k,'actual source anchor differs','E_PIN')
        return anchor
    def verified_repair(self,outer,pin,goal,frame,*,grade):
        d=outer.get('diagnosis');self.need(outer.get('ok') is True and outer.get('program')==pin and isinstance(d,dict) and d.get('schema')=='bind.frame-repair-suggestion-v1' and d.get('program')==pin and outer.get('publication')=='not_published','different or unsupported repair evidence','E_STALE')
        a=goal['approved']if goal else None;self.need(a and d.get('approved_goal_pin')==a['pin'] and d.get('approved_target_sha256')==a['pin']['approved_sha256'],'repair target approval differs','E_PIN')
        same=[x['receipt']for x in (frame or {}).get('observations',[])if x.get('program_scope')=='current_exact_pin' and x.get('receipt',{}).get('checked_ir_sha256')==d.get('checked_ir_sha256') and x.get('receipt',{}).get('journal_sha256')==d.get('journal_sha256') and x.get('receipt',{}).get('status')=='conflict']
        self.need(len(same)==1,'no matching exact frame counterexample and journal','E_PIN')
        result={'status':d['status'],'program':pin,'source_grade':grade,'goal_pin':d['approved_goal_pin'],'checked_ir_sha256':d['checked_ir_sha256'],'journal_sha256':d['journal_sha256'],'candidate_count':d['candidate_count'],'reason':d.get('reason'),'scope':d.get('scope'),'publication':'not_published','suggestion':None}
        if d.get('suggestion') is not None:
            s=d['suggestion'];delta=s['delta'];pre=d.get('actual_project_preview')
            self.need(delta.get('op')=='replace_expr'and isinstance(pre,dict)and pre.get('program')==pin and pre.get('request')==delta and pre.get('candidate_source_sha256')==d.get('candidate_source_sha256') and 'preview_token'not in pre,'repair preview absent, mismatched, or unexpectedly committable','E_PIN')
            anchor=self.source_anchor(pin,delta['definition_id'],rel=delta['relative_path'],node_sha=delta['old_node_sha'])
            result.update(suggestion={'anchor':anchor,'checked_anchor':s['checked_anchor'],'actual_local_loss':s['actual_local_loss'],'delta':delta,'proof_scope':s.get('proof_scope')},actual_preview=pre,delta_json=self.u.safe_text(delta),actual_preview_json=self.u.safe_text(pre),candidate_source_sha256=d['candidate_source_sha256'])
        self.repair=result;return result
    def session(self,pin,goal,frame):
        self.pin=copy.deepcopy(pin);self.goal=goal;self.frame=frame;self.views={};self.repair=None
        approved=goal.get('approved')if goal else None;gp=approved['pin']if approved else None
        out={'program':pin,'guided':None,'records':[],'repair':None,'repair_inputs':[]}
        if self.domain:
            if self.domain_pin!=pin:out['guided']={'status':'unknown_other_pin','message':'host seed belongs to a different exact ProgramPin'}
            else:
                leaves=[{'id':i,'path':p,'seed_json':self.u.safe_text(guided_search.route(self.domain['base'],p))}for i,p in enumerate(self.domain_paths)]
                if self.domain_axes:
                    for i,a in enumerate(self.domain_axes):
                        if 'min'in a:leaves[i]['allowed_i64_range']=[a['min'],a['max']]
                    profile={'profile':self.domain_profile,'minimum_selection':2}
                else:profile={}
                out['guided']={'status':'ready','entry':self.domain['entry'],'host_domain_sha256':self.domain_hash,'leaves':leaves,'max_executions':self.max_executions,'max_total_budget':self.max_budget,'remaining_runs':self.remaining,'use_approved_goal':self.use_goal,**profile}
        for path,h in self.observations:
            try:out['records'].append(self.load(path,h,pin,grade='host_pinned_recorded_not_rerun',target_pin=gp))
            except (self.u.error,ComponentError,ValueError,OSError,KeyError) as e:out['records'].append({'status':'unknown','manifest_sha256':h,'code':getattr(e,'code','E_EVIDENCE'),'message':str(e)})
        if self.repair_spec:
            try:out['repair']=self.verified_repair(self.exact(*self.repair_spec),pin,goal,frame,grade='host_pinned_existing_repair_not_rerun')
            except (self.u.error,ComponentError,ValueError,OSError,KeyError)as e:out['repair']={'status':'unknown','code':getattr(e,'code','E_EVIDENCE'),'message':str(e)}
        for i,(path,h,pp)in enumerate(self.s.frame_specs if self.enable_repair else []):
            if pp!=pin:continue
            match=[r for r in(frame or {}).get('observations',[])if r.get('manifest_sha256')==h and r.get('program_scope')=='current_exact_pin'and r.get('receipt',{}).get('status')=='conflict']
            if len(match)==1:out['repair_inputs'].append({'id':i,'manifest_sha256':h,'journal_sha256':match[0]['receipt']['journal_sha256'],'scope':'exact saved single-run frame conflict; no program rerun'})
        return out
    def run_cli(self,cmd,pin,*,conflict=False):
        self.need(self.u.rawsha(self.u.cli)==self.u.cli_sha,'actual CLI identity changed','E_ENGINE')
        try:r=subprocess.run([str(self.u.cli),*map(str,cmd)],capture_output=True,timeout=120)
        except subprocess.TimeoutExpired as e:raise self.u.error('E_TIMEOUT','guided/diagnosis actual CLI timed out')from e
        self.need(self.u.rawsha(self.u.cli)==self.u.cli_sha and len(r.stdout)<=2*1024*1024,'actual CLI output/identity bound','E_ENGINE')
        x=self.u.parse_json(r.stdout);self.need(isinstance(x,dict)and type(x.get('ok'))is bool,'actual CLI response format','E_ENGINE')
        if not x['ok'] and not(conflict and x.get('code')in ('E_FLOW_CONFLICT','E_EXPLORATION_PARTIAL')and x.get('manifest_sha256')):raise self.u.error(x.get('code','E_CLI'),x.get('error','actual CLI rejected'),x)
        self.need(x.get('program')==pin and (r.returncode==0)==x['ok'],'actual CLI evidence pin/result differs','E_PIN')
        return x
    def explore(self,pin,body):
        self.checked_pin(pin);self.need(set(body)=={'pin','leaf_ids'}and self.domain and self.domain_pin==pin and self.remaining>0,'guided seed not authorized or session run budget exhausted','E_SCOPE')
        ids=body['leaf_ids'];minimum=2 if self.domain_axes else 1
        self.need(isinstance(ids,list)and minimum<=len(ids)<=len(self.domain_paths)and all(type(i)is int and 0<=i<len(self.domain_paths)for i in ids)and len(ids)==len(set(ids)),'select only explicitly permitted inputs; pair mode needs at least two','E_SCOPE')
        doc=self.exact(self.domain_file,self.domain_hash,65536);self.need(doc==self.domain,'host seed changed','E_PIN');doc=copy.deepcopy(doc)
        # Only host-admitted leaf IDs enter the browser request. Preserve the
        # exact selected axis declaration/range, never browser-supplied values.
        doc['vary']=[doc['vary'][i]for i in sorted(ids)]if self.domain_axes else [self.domain_paths[i]for i in sorted(ids)]
        self.need(shutil.disk_usage(tempfile.gettempdir()).free>=24*1024*1024 and shutil.disk_usage(self.u.home).free>=10*1024*1024,'guided temporary disk floor','E_RESOURCE')
        goal=self.s.goal_head()if self.use_goal else None;approved=goal['approved']if goal else None;gp=approved['pin']if approved else None
        if self.use_goal:self.need(approved and self.goal and self.goal['approved']['pin']==gp and approved['object']['root_def_id']==doc['entry'],'independent goal changed or root differs; refresh','E_PIN')
        self.remaining-=1
        with tempfile.TemporaryDirectory(prefix='studio-guided-')as td:
            w=Path(td);p=w/'pin.json';p.write_bytes(self.u.canonical(pin));f=w/'scenario.json';f.write_bytes(self.u.canonical(doc));o=w/'output'
            cmd=['explore',*self.s.loc,'--pin',p,'--scenarios',f,'--scenarios-sha256',self.u.rawsha(f),'--output',o,'--max-executions',self.max_executions,'--max-total-budget',self.max_budget,'--analysis','none'if self.domain_profile=='virtual_timing_pairs'else'declared']
            if self.s.workspace:
                cmd+=['--root',doc['entry']]
                if self.domain_axes and self.s.args.checked_evidence:cmd+=['--checked-evidence',self.s.args.checked_evidence.resolve()]
            if self.s.historical_pin:cmd+=['--historical']
            if approved:
                ap=w/'approved.json';ap.write_bytes(self.u.canonical(approved));cmd+=['--approved-target',ap,'--approved-target-sha256',gp['approved_sha256']]
            x=self.run_cli(cmd,pin,conflict=True);view=self.load(o,x['manifest_sha256'],pin,grade='actual_cli_execution_this_request',target_pin=gp)
            self.need(view['entry']==doc['entry'],'actual guided entry differs','E_PIN')
            # Fresh source/goal check after actual execution; never publish.
            self.checked_pin(pin)
            if approved:self.need(self.s.goal_head()['approved']['pin']==gp,'goal approved revision changed during run','E_STALE')
            return {'ok':True,'program':pin,'view':view,'remaining_runs':self.remaining,'publication':'not_published','temporary_collection':'verified_in_original_actual_cli_output_then_removed; display receipt only'}
    def diagnose(self,pin,body):
        self.checked_pin(pin);self.need(set(body)=={'pin','evidence_id'} and type(body['evidence_id'])is int and 0<=body['evidence_id']<len(self.s.frame_specs) and self.s.workspace and self.enable_repair,'saved host-selected frame evidence required','E_SCOPE')
        directory,h,pp=self.s.frame_specs[body['evidence_id']];self.need(pp==pin,'saved frame observation belongs to another revision','E_STALE')
        goal=self.s.goal_head();approved=goal['approved'];self.need(approved and self.goal and approved['pin']==self.goal['approved']['pin'],'independent approval changed; refresh','E_STALE')
        with tempfile.TemporaryDirectory(prefix='studio-repair-')as td:
            w=Path(td);p=w/'pin.json';p.write_bytes(self.u.canonical(pin));ap=w/'approved.json';ap.write_bytes(self.u.canonical(approved))
            cmd=['repair','diagnose',*self.s.loc,'--pin',p,'--request','{"op":"preserve_frame"}','--observed-flow',directory,'--observed-flow-sha256',h,'--approved-target',ap,'--approved-target-sha256',approved['pin']['approved_sha256']]
            if self.s.historical_pin:cmd+=['--historical']
            x=self.run_cli(cmd,pin);v=self.verified_repair(x,pin,goal,self.frame,grade='actual_cli_diagnosis_from_recorded_single_run_no_program_replay')
        self.checked_pin(pin);return {'ok':True,'program':pin,'repair':v,'publication':'not_published'}
    def locate(self,pin,body):
        self.checked_pin(pin);kind=body.get('kind')
        if kind=='repair':
            self.need(set(body)=={'pin','kind'}and self.repair and self.repair.get('suggestion'),'no same-pin generated repair suggestion','E_SCOPE')
            a=self.repair['suggestion']['anchor'];fresh=self.source_anchor(pin,a['definition_id'],rel=a['relative_path'],node_sha=a['node_sha']);self.need(fresh==a,'repair source anchor changed','E_STALE')
            return {'ok':True,'program':pin,'anchor':a}
        self.need(kind=='branch'and set(body)=={'pin','kind','manifest_sha256','locator'}and body['manifest_sha256']in self.views,'exact verified exploration locator required','E_PIN')
        view=self.views[body['manifest_sha256']];v=body['locator']
        self.need(view['program']==pin and any(r['locator']==v for r in view['branches']),'branch locator absent from verified view','E_PIN')
        try:a=self.source_anchor(pin,v['definition'],checked_path=v['path'])
        except self.u.error as e:return {'ok':True,'program':pin,'anchor':None,'definition_id':v['definition'],'checked_locator':v,'checked_ir_sha256':view['checked_ir_sha256'],'message':str(e)}
        return {'ok':True,'program':pin,'anchor':a,'checked_locator':v,'checked_ir_sha256':view['checked_ir_sha256']}
