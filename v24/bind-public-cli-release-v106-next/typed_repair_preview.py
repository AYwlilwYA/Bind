"""Read-only typed repair candidate proof.
Not a NodeID edit, not an authority migration, never a commit. The existing
node-edit-v1 currently rejects match in the actual admitted editor.
"""
from pathlib import Path
import copy,hashlib,json,re,subprocess
from experiments.object_view import Error,need,canon,sha
OLD='6f6735d00c0423e9ef81f1e1a275c0e05e773a4ffa88be1cff62bdbc8bdc89d3'
TRACE='bd55652bfda112fa6af027f064d047120369eb485de5575cdb690ae46e43cd34'
def raw(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,x):p.write_bytes(canon(x));return p
def read(p):return json.loads(p.read_bytes())
def valid_id(s):return type(s)is str and bool(re.fullmatch('[a-zA-Z0-9_.-]{1,64}',s))
def at(v,path):
    for k in path:
        need((type(v)is list and type(k)is int and 0<=k<len(v))or(type(v)is dict and type(k)is str and k in v),'E_REF','explicit source path not present in exact revision')
        v=v[k]
    return v
def apply(source,edits):
    new=copy.deepcopy(source);seen=[]
    for edit in edits:
        need(set(edit)=={'definition_id','path','old_node_sha256','replacement'}and edit['definition_id']in source['defs'],'E_INPUT','explicit definition, path, old node hash and replacement required')
        p=edit['path'];need(type(p)is list and 2<=len(p)<=48 and p[0]=='body' and all(type(k)is str or type(k)is int and k>=0 for k in p),'E_SCOPE','only explicitly located ordered definition body expression may be previewed')
        loc=(edit['definition_id'],*p)
        need(not any(loc[:len(q)]==q or q[:len(loc)]==loc for q in seen),'E_EDIT','overlapping candidate edits');seen.append(loc)
        old=at(source['defs'][edit['definition_id']],p)
        need(sha(old)==edit['old_node_sha256'],'E_STALE','source leaf hash changed; no NodeID identity inferred')
        need(type(old)is dict and old.get('op')in ('const','ref','prim','call','record','list','select')and type(edit['replacement'])is dict and edit['replacement'].get('op')in ('const','ref','prim','call','record','list','select'),'E_SCOPE','only explicit expression replacement in read-only preview')
        parent=at(new['defs'][edit['definition_id']],p[:-1]);parent[p[-1]]=copy.deepcopy(edit['replacement'])
    return new
def command(out,tag,cmd):
    try:q=subprocess.run([str(x)for x in cmd],capture_output=True,timeout=45)
    except subprocess.TimeoutExpired:return None,1
    (out/(tag+'.stdout')).write_bytes(q.stdout);(out/(tag+'.stderr')).write_bytes(q.stderr)
    try:return json.loads(q.stdout),q.returncode
    except (ValueError,TypeError):return None,q.returncode or 1
def outcome(a):return (a.get('ok'),a.get('status'),a.get('value'),a.get('code'),a.get('steps'))
def run(cli,source,policy,policy_sha,request,request_sha,out):
    root=cli.resolve().parents[1];old=root/'bind-v33-typed-exits/bind-core-typed-exits';trace=root/'bind-v39-typed-match-flow/bind-core-typed-match-flow'
    need(raw(old)==OLD and raw(trace)==TRACE,'E_ENGINE','exact old typed authority engine or observation core differs')
    need(raw(request)==request_sha,'E_PIN','explicit candidate request pin differs')
    source_raw=raw(source);policy_raw=raw(policy);doc=read(source);pd=read(policy);req=read(request)
    need(sha(pd)==policy_sha and pd.get('schema')=='bind-approved-flat-workspace-v1' and pd.get('ordinary_rule_pins')is None and type(pd.get('cases'))is list and 1<=len(pd['cases'])<=16,'E_SCOPE','explicit finite old policy pin required; not a substitute Project gate')
    need(set(req)=={'schema','source_sha256','candidates','goals','trace_limit'}and req['schema']=='bind.typed-repair-preview-request-v1'and req['source_sha256']==sha(doc),'E_PIN','exact source revision and explicit candidates required')
    candidates=req['candidates'];goals=req['goals'];limit=req['trace_limit']
    need(type(candidates)is list and 1<=len(candidates)<=8 and type(goals)is list and 1<=len(goals)<=4 and type(limit)is int and 1<=limit<=16384,'E_RESOURCE','bounded explicit candidate/goal/trace scope')
    ids=set();srcs=[]
    for c in candidates:
        need(set(c)=={'id','edits'}and valid_id(c['id'])and c['id']not in ids and c['id']!='baseline' and type(c['edits'])is list and 1<=len(c['edits'])<=4,'E_INPUT','unique explicit candidate ID and bounded edits required')
        ids.add(c['id']);srcs.append((c,apply(doc,c['edits'])))
    for g in goals:need(set(g)=={'id','store','revision','approved_sha256','args'}and valid_id(g['id'])and type(g['revision'])is int and g['revision']>0 and type(g['args'])is dict,'E_INPUT','exact independent approved goal pin and input required')
    need(len(set(g['id']for g in goals))==len(goals),'E_INPUT','duplicate goal case ID')
    need(not out.exists(),'E_INPUT','new preview evidence directory required');out.mkdir(parents=True)
    gs={}
    for g in goals:
        p=Path(g['store']);before=raw(p)
        a,rc=command(out,'approved-'+g['id'],[cli,'goal','view','--store',p,'--approved','--revision',g['revision']])
        need(rc==0 and a and a['ok']and a['value']['pin']['approved_sha256']==g['approved_sha256']and sha(a['value']['object'])==g['approved_sha256'],'E_PIN','goal approval missing or changed')
        gs[g['id']]=(p,before)
    def inspect(tag,candidate,edits):
        work=out/tag;work.mkdir();sp=save(work/'candidate-source.json',candidate);sh=sha(candidate)
        row={'id':tag,'candidate_source_sha256':sh,'edits':edits,'status':'unknown','old_policy_cases':[],'typed_goal_cases':[]}
        # Actual old V33 static admission; no surrogate checker or new
        # workspace authority. V39 trace core must compile exactly same wire.
        t,rc=command(work,'old-translate',[old,'translate',sp,'--expect-source-sha',sh])
        if rc or not t or not t.get('ok'):
            code=t.get('code')if t else None;row.update(status='invalid_static'if code in ('E_TYPE','E_MATCH','E_REF')else'unknown',static_code=code);return row
        u,ur=command(work,'trace-translate',[trace,'translate',sp,'--expect-source-sha',sh])
        ir=t['ir'];h=sha(ir)
        if ur or not u or not u.get('ok')or not t.get('independent_transport_verified')or not u.get('independent_transport_verified')or h!=t['checked_ir_sha256']or h!=u['checked_ir_sha256']or ir!=u['ir']:
            row['reason']='no exact same checked IR between old engine and trace core';return row
        ip=save(work/'checked-ir.json',ir)
        for k,co in [('old',old),('trace',trace)]:
            v,vr=command(work,k+'-check-ir',[co,'check-ir',ip,'--expect-ir-sha',h,'--revision',1])
            if vr or not v or not v.get('ok')or v['checked_ir_sha256']!=h or v['checked_ir_raw_sha256']!=h:row['reason']='independent checked IR admission refuted';return row
        row['checked_ir_sha256']=h
        def old_actual(prefix,args,entry):
            opts=['--args',canon(args).decode(),'--revision',1,'--budget',1000000]
            # Root only in this preview. No unrelated entry guessing.
            if entry!=candidate['entry']:return None
            a,ar=command(work,prefix+'-old-source',[old,'run',sp,'--expect-source-sha',sh,*opts]);b,br=command(work,prefix+'-old-ir',[old,'run-ir',ip,'--expect-ir-sha',h,*opts])
            if ar or br or not a or not b or not a.get('ok')or not b.get('ok')or outcome(a)!=outcome(b)or a['checked_ir_sha256']!=h or b['checked_ir_sha256']!=h:return None
            return a
        for i,c in enumerate(pd['cases']):
            need(type(c)is dict and set(c)=={'id','entry','args','expected'},'E_SCHEMA','explicit finite old policy case required')
            a=old_actual('policy-'+str(i),c['args'],c['entry'])
            row['old_policy_cases'].append({'case':c['id'],'status':'unknown'if a is None else'observed_match'if sha(a['value'])==sha(c['expected'])else'conflict','actual':a['value']if a else None})
        for g in goals:
            goalout=work/('goal-'+g['id']);a=old_actual('goal-'+g['id'],g['args'],candidate['entry'])
            v,rc=command(work,'goal-'+g['id']+'-result',[cli,'goal','typed-match-check','--store',gs[g['id']][0],'--approved','--revision',g['revision'],'--approved-target-sha256',g['approved_sha256'],'--source',sp,'--args',canon(g['args']).decode(),'--output',goalout,'--trace-limit',limit])
            if not a or not v or v.get('code')not in (None,'E_FLOW_CONFLICT','E_FLOW_UNKNOWN')or not goalout.is_dir():
                row['typed_goal_cases'].append({'goal':g['id'],'status':'unknown','reason':'old actual or typed target check unavailable'});continue
            try:x=read(goalout/'actual-source.stdout');y=read(goalout/'actual-ir.stdout')
            except (OSError,ValueError):row['typed_goal_cases'].append({'goal':g['id'],'status':'unknown','reason':'typed observation actual logs unavailable'});continue
            v=v['value']
            if outcome(a)!=outcome(x)or outcome(a)!=outcome(y)or x['checked_ir_sha256']!=h or y['checked_ir_sha256']!=h or not v['actual_source_ir_agreement']:
                row['typed_goal_cases'].append({'goal':g['id'],'status':'unknown','reason':'exact old/new source+IR actual compatibility not established'});continue
            row['typed_goal_cases'].append({'goal':g['id'],'approved_sha256':g['approved_sha256'],'status':v['alignment']['status'],'alignment':v['alignment'],'old_new_source_ir_agreement':True})
        r=[c['status']for c in row['old_policy_cases']+row['typed_goal_cases']]
        row['status']='conflict'if 'conflict'in r else'all_match'if r and all(x=='observed_match'for x in r)else'unknown'
        return row
    baseline=inspect('baseline',doc,[])
    rows=[inspect(c['id'],candidate,c['edits'])for c,candidate in srcs]
    matches=[r for r in rows if r['status']=='all_match']
    status='no_repair_needed'if baseline['status']=='all_match'else 'unique_preview_not_committable'if baseline['status']=='conflict'and len(matches)==1 and all(r['status']in ('all_match','conflict','invalid_static')for r in rows)else'UNKNOWN'
    need(raw(source)==source_raw and raw(policy)==policy_raw and raw(request)==request_sha and raw(old)==OLD and raw(trace)==TRACE and all(raw(p)==h for p,h in gs.values()),'E_PIN','source, request, old policy, core, or independent goal changed during preview')
    x={'schema':'bind.typed-goal-repair-preview-v1','status':status,'source_sha256':sha(doc),'policy_sha256':policy_sha,'request_sha256':request_sha,'baseline':baseline,'candidates':rows,'candidate_sha256':matches[0]['candidate_source_sha256']if status=='unique_preview_not_committable'else None,'authority_scope':'read-only revision-relative source path/hash; no stable NodeID registration, no ProgramPin, no Project gate/CAS, no commit','commit_supported':False,'old_policy_bytes_preserved':True,'approved_goal_bytes_preserved':True}
    save(out/'preview.json',x);return x
