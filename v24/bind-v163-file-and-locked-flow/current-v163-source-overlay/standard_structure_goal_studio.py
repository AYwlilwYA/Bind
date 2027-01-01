"""Read-only ordinary GraphMove Workbench projection, original CLI owns authority."""
from pathlib import Path
import os, json, stat, tempfile, subprocess, selectors, time, signal
H=Path(__file__).resolve().parent
GRAPH='standard-0.1-workbench-direct-graph-move'
GUARD='739c5d6b77c7b1d4364e50eb6b504f6dd40371f2b064f7acb78c12a0192e48a7'
ACTIONS=('ordinary-structure','ordinary-context-catalog','ordinary-context-analyze')
def guard(u):
    q=H/'standard_ordinary_goal_diagnose.py'
    u.need(q.resolve()==q and u.rawsha(q)==GUARD,'原有界读取组件不符','E_ENGINE')
    import standard_ordinary_goal_diagnose as g
    u.need(Path(g.__file__).resolve()==q and u.rawsha(q)==GUARD,'原有界读取组件路径不符','E_ENGINE')
    return g
def external(u,p):
    p=Path(p)
    u.need(p.is_absolute() and p.resolve()==p and not p.is_relative_to(H.parent),'本机明确外部路径','E_SCOPE')
    return p
def cap(u,g,p,limit=128*1024):
    p=external(u,p)
    x=g.capture(p,limit)
    u.need(p.stat(follow_symlinks=False).st_nlink==1,'独立原文件不得有别名','E_INPUT')
    return x
def binding(u,path,manifest_hash,row):
    g=guard(u)
    m=cap(u,g,path,262144)
    u.need(m['sha']==manifest_hash and m['doc']=={'schema':'bind.graph-goal-studio-v1','targets':[row]},'精确整个直接上下文目录','E_PIN')
    u.need(type(row)is dict and set(row)=={'label','profile','binding','binding_sha256'} and type(row['label'])is str and 0<len(row['label'].encode())<=128 and row['profile']=='direct-parent-context','明确一个独立直接上下文目标','E_INPUT')
    b=cap(u,g,row['binding'])
    x=b['doc']
    u.need(b['sha']==row['binding_sha256'] and type(x)is dict and set(x)=={'schema','profile','store','approved_receipt','origin_preview'} and x['schema']=='bind.ordinary-goal-binding-v1' and x['profile']=='direct-parent-context','精确独立目标绑定','E_PIN')
    o=cap(u,g,x['origin_preview']);a=cap(u,g,x['approved_receipt'])
    sp=external(u,x['store'])
    u.need(all(not os.path.lexists(str(sp)+z) for z in ('-wal','-shm','-journal')),'独立GoalStore有SQLite旁文件；不用恢复','E_STALE')
    store=g.capture_store(sp)
    u.need(sp.stat(follow_symlinks=False).st_nlink==1 and all(not os.path.lexists(str(sp)+z) for z in ('-wal','-shm','-journal')),'精确独立GoalStore文件及旁文件边界','E_SCOPE')
    u.need(len({q['identity'][:2] for q in (m,b,o,a,store)})==5,'独立绑定文件不应别名','E_SCOPE')
    return {'label':row['label'],'refs':(m,b,o,a,store)}
def same(u,g,ref):
    for x in ref:
        u.need(x['path'].stat(follow_symlinks=False).st_nlink==1,'本机固定文件别名','E_STALE')
        if 'sqlite_stamp' in x:u.need(all(not os.path.lexists(str(x['path'])+z) for z in ('-wal','-shm','-journal')),'独立GoalStore有SQLite旁文件；不用恢复','E_STALE')
        g.same(x)
        if 'sqlite_stamp' in x:u.need(all(not os.path.lexists(str(x['path'])+z) for z in ('-wal','-shm','-journal')),'独立GoalStore旁文件变化','E_STALE')
def offered(s):
    return bool(s.workspace and s.workspace_kind=='flat' and s.workspace_edit_profile==GRAPH and s.historical_pin is None and not getattr(getattr(s,'ordinary_cache',None),'enabled',False))
def command(u,argv,work):
    u.need(u.rawsha(u.cli)==u.cli_sha,'确切当前CLI已变化','E_ENGINE')
    env={**os.environ,'TMPDIR':str(work),'PYTHONDONTWRITEBYTECODE':'1'}
    deadline=time.monotonic()+180
    with subprocess.Popen([str(u.cli),*map(str,argv)],cwd=work,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True) as p:
        data={p.stdout:bytearray(),p.stderr:bytearray()}
        sel=selectors.DefaultSelector()
        try:
            for f in data:sel.register(f,selectors.EVENT_READ)
            while sel.get_map():
                left=deadline-time.monotonic()
                u.need(left>0,'原CLI操作超时','E_TIMEOUT')
                for key,_ in sel.select(left):
                    chunk=os.read(key.fd,65536)
                    if not chunk:sel.unregister(key.fileobj);continue
                    data[key.fileobj].extend(chunk)
                    u.need(sum(map(len,data.values()))<=2*1024*1024,'原CLI回执超界','E_RESOURCE')
            rc=p.wait(timeout=max(0.01,deadline-time.monotonic()))
        except BaseException:
            # Only our own isolated child process group, no other server/client.
            try:os.killpg(p.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            p.wait()
            raise
        finally:sel.close()
    u.need(u.rawsha(u.cli)==u.cli_sha,'确切当前CLI已变化','E_ENGINE')
    x=u.parse_json(bytes(data[p.stdout]))
    u.need(type(x)is dict and type(x.get('ok'))is bool,'原CLI回执结构不符','E_ENGINE')
    if rc or not x['ok']:raise u.error(x.get('code','E_CLI'),x.get('error','原CLI拒绝'),x)
    return x
def invoke(w,p,b):
    s,u=w.s,w.u;g=guard(u)
    u.need(offered(s),'仅当前普通GraphMove原权威，不混旧缓存/历史','E_SCOPE')
    g.pin_shape(p)
    cfg=external(u,Path(s.args.workspace).absolute())
    loc=cap(u,g,cfg,16384)
    act=b['action']
    context=getattr(s.graph_goal_ui,'context_binding',None)
    if act=='ordinary-structure':
        w.exact(b,('definition_id','section','offset','graph_sha256'))
        f=b['definition_id'];section=b['section'];off=b['offset'];gh=b['graph_sha256']
        u.need((f is None or type(f)is str and 0<len(f.encode())<=512) and section in ('summary','edges') and type(off)is int and 0<=off<=20000 and (gh is None or type(gh)is str and len(gh)==64 and all(z in '0123456789abcdef' for z in gh)) and (section!='summary' or (off==0 and gh is None)) and (section!='edges' or gh is not None),'有界同图身份查询','E_INPUT')
        req={'relation':'flow','analysis':'none','detail':'full' if f else 'overview','section':section,'offset':off,'limit':20,'max_bytes':65536,'expected_source_sha256':p['source_sha256']}
        if f:req['select']=f
        if gh:req['expected_graph_sha256']=gh
        if section=='edges' and not f:req['kind']='call'
    else:
        u.need(act in ACTIONS and context is not None,'本机未选择独立直接上下文绑定','E_READONLY')
        w.exact(b,('case_id',) if act=='ordinary-context-analyze' else ())
        if act=='ordinary-context-analyze':u.need(type(b['case_id'])is str and 0<len(b['case_id'].encode())<=512,'明确原批准案例ID','E_INPUT')
        same(u,g,context['refs'])
    # Temp directory? The original observer requires output separate from every
    # authority/input directory, including the generated request Pin.
    with tempfile.TemporaryDirectory(prefix='bind-studio-ordinary-',dir='/tmp') as temp:
        t=Path(temp);work=t/'work';pins=t/'pins';work.mkdir(mode=0o700);pins.mkdir(mode=0o700)
        pp=pins/'pin.json'
        with pp.open('xb') as out:out.write(u.canonical(p)+b'\n')
        if act=='ordinary-structure':
            x=command(u,['query','--standard','bind-0.1','--workspace',cfg,'--pin',pp,'--request',u.canonical(req).decode()],work)
            u.need(x['checked']['program']==p and x['checked']['standard_source_sha256']==p['source_sha256'] and x['section']==section and x['scope']['definition_id']==f and (gh is None or x['graph_sha256']==gh) and x['coverage']['actual_runtime']=='not_run' and x['coverage']['independent_business_requirement']=='unavailable_in_structural_query','实际原结构回执身份不符','E_PIN')
            report={'ok':True,'program':p,'structure':x}
        else:
            _,bind,origin,approved,store=context['refs']
            args=['project','goal','catalog' if act=='ordinary-context-catalog' else 'analyze','--workspace',cfg,'--pin',pp,'--goal-binding',bind['path']]
            if act=='ordinary-context-analyze':args+=['--case',b['case_id'],'--trace-limit','16384','--output',t/'actual']
            x=command(u,args,work)
            same(u,g,context['refs'])
            o=origin['doc']
            u.need(x['route']=='ORDINARY_DIRECT_CONTEXT_GOAL' and x['program']==p and x['approved_goal']==approved['doc']['value'] and x['signed_context_origin']==o['signed_origin'] and o['program']==p and x['approval_granted'] is False and x['publication']=='NOT_PUBLISHED' and x['prediction']['status']=='NOT_SUPPORTED' and x['repair']['proposal'] is None,'实际独立目标回执身份不符','E_PIN')
            # The original current catalog/analyze proves exact signed payload /
            # origin; only AFTER that do we display its frozen target document.
            if act=='ordinary-context-catalog':
                u.need(x['status']=='CATALOG_READY' and x['observed']['status']=='NOT_EXECUTED','目录没有运行','E_PIN')
                doc=o['document'];cases=[]
                for row in x['cases']['items']:
                    ms=[q for q in doc['cases'] if q['input_sha256']==row['input_sha256']]
                    if row['target_status']=='EXACT_UNIQUE_INPUT' and len(ms)==1:
                        q=ms[0];cases.append({'id':row['id'],'target_case_id':q['id'],'relations':q['edges'],'expected_json':u.canonical(q['observations']).decode()})
                report={'ok':True,'program':p,'target':{'status':x['independent_target']['status'],'label':context['label'],'cases':cases,'approved_revision':x['approved_goal']['approved_revision']},'observed':{'status':'NOT_EXECUTED'}}
            else:
                a=x['independent_target'].get('alignment')
                report={'ok':True,'program':p,'observed':{'status':x['observed']['status'],'case_id':b['case_id'],'alignment_status':x['status']}}
                if a is not None:
                    report['observed'].update(complete=a['complete_validated_lifecycle'],resolved=a['resolved_context_relation_count'],total=a['selected_context_relation_count'],relations=a['relations'],steps=a['actual_steps'],events=a['actual_trace_events'],channels_json=u.canonical(a['channels']).decode(),result_json=u.canonical(a['actual_result']).decode())
        g.same(loc)
    u.need(len(u.canonical(report))<=128*1024,'界面回执超界','E_RESOURCE')
    return report
