"""Additive public CLI receipt labels and compact navigation; no authority logic.
Never derive a ProgramPin from input or a candidate digest; only label existing
trusted command result fields. Detached source identities are not accepted Pins.
"""
import argparse,json,re,shlex
from pathlib import Path
PIN_FIELDS={'store_id','revision','snapshot_sha256','source_sha256','source_schema'}
COMMON=frozenset(('init','new-project','query','check','run','compile','preview','commit'))
PROJECT=frozenset(('new','start','rules','plan','run','compile','graph','flow','branch','preview','impact','commit','current-pin','snapshot-source','batch-gate-start','batch-gate-read','batch-gate-audit','policy-branch','policy-epoch-transition','policy-epoch-read','policy-epoch-adopt'))
TEXT=frozenset(('view','roundtrip','preview','commit'))
SOURCE_LOCAL_TEXT=frozenset('source-local/text/'+a for a in ('view','preview','commit'))
SOURCE_LOCAL=frozenset('source-local/'+a for a in ('build','rules','plan','start','read','check','run','query','preview','commit'))|SOURCE_LOCAL_TEXT
INIT_STATUSES=frozenset(('initialized','initialized_verified_fork','initialized_verified_typed_editor_branch','initialized_separate_independent_policy_branch','initialized_role_workbench'))
SHA=re.compile(r'[0-9a-f]{64}\Z')
def accepted_pin(p):
    # Strict typed accepted Pin, not `file_pin` with null store/sha revision.
    return (type(p)is dict and set(p)==PIN_FIELDS and type(p['store_id'])is str and bool(p['store_id'])
            and type(p['revision'])is int and p['revision']>0
            and all(type(p[k])is str and SHA.fullmatch(p[k]) for k in ('snapshot_sha256','source_sha256'))
            and ((type(p['source_schema'])is int and p['source_schema']>0) or (type(p['source_schema'])is str and bool(p['source_schema']))))
def next_pin(base,head):
    return accepted_pin(base) and accepted_pin(head) and base['store_id']==head['store_id'] and head['revision']>base['revision'] and base['source_schema']==head['source_schema']
def scope(command,sub):
    return command in COMMON or command=='project' and sub in PROJECT|SOURCE_LOCAL or command=='text' and sub in TEXT
def local_head_matches(selected,current,claim):
    # The source-local recovery reader independently authenticates selected
    # and live-current pins. Equality is canonical, not Python bool==int.
    return (accepted_pin(selected) and accepted_pin(current) and type(claim)is bool and
            ((claim and exact_equal(selected,current))or(not claim and next_pin(selected,current))))
def source_local_labels(action,r,ok):
    p=r.get('program');b=r.get('previous_program');current=r.get('actual_current_head')
    if action=='source-local/start':
        success=ok and r.get('status')=='local_source_project_initialized' and r.get('official_equivalence_claimed')is False
        late=(not ok and r.get('code')=='E_ACCEPTED_LOCATOR_NOT_PUBLISHED' and r.get('status')=='accepted_revision_recoverable' and r.get('committed')is True and 'previous_program'in r and b is None and r.get('normal_output_publication_complete')is False and r.get('do_not_retry')is True and local_head_matches(p,current,r.get('current_head_matches')))
        if success or late:
            if accepted_pin(p)and p['revision']==1:return None,p,None
            return None,None,'invalid_original_source_local_initial_pin'
        return None,None,None
    if action in ('source-local/commit','source-local/text/commit'):
        success=ok and r.get('status')=='committed' and r.get('committed')is True and r.get('next_pin_written')is True
        late=(not ok and r.get('code')=='E_PIN_PUBLISH_AFTER_COMMIT' and r.get('status')=='accepted_revision_recoverable' and r.get('committed')is True and r.get('normal_output_publication_complete')is False and r.get('do_not_retry')is True)
        if success or late:
            if next_pin(b,p)and p['revision']==b['revision']+1 and local_head_matches(p,current,r.get('current_head_matches')):return b,p,None
            return None,None,'invalid_original_source_local_commit_pins'
        return None,None,None
    if not ok:return None,None,None
    if action=='source-local/read' and r.get('status')=='accepted_revision_confirmed':
        if r.get('read_only')is True and local_head_matches(p,current,r.get('current_head_matches')):return p,current,None
        return None,None,'invalid_original_source_local_recovery_pins'
    if action in ('source-local/read','source-local/check','source-local/run','source-local/preview'):
        if accepted_pin(p):return p,None if action=='source-local/preview' else p,None
        return None,None,'invalid_original_source_local_selected_pin'
    if action in ('source-local/text/view','source-local/text/preview'):
        # The read/preview programs are selected accepted Pins, never claims
        # that a candidate was committed or is the current accepted head.
        if accepted_pin(p):return p,None,None
        return None,None,'invalid_original_source_local_selected_pin'
    # build/rules are not any Store authority; query unchanged by caller.
    return None,None,None

def _labels(command,sub,r,rc):
    ok=rc==0 and r.get('ok')is True
    base=head=None
    if command=='project' and sub in SOURCE_LOCAL:return source_local_labels(sub,r,ok)
    if command=='project' and sub in ('commit','policy-epoch-transition') and not ok and r.get('schema')=='bind-standard-epoch-publication-outcome-v1' and r.get('code')=='E_POSTCOMMIT' and r.get('status')=='committed_recovery_required' and r.get('committed')is True:
        # Epoch adapter actually verifies acceptance, but deliberately supplies
        # no prior Pin in this recovery receipt. Never infer it.
        h=r.get('program')
        if accepted_pin(h):return None,h,None
        return None,None,'invalid_original_epoch_recovery_pin'
    if (command=='commit' or command=='project'and sub=='commit'):
        # Original ordinary direct CAS, batch ordinary CAS, interval epoch CAS.
        success=ok and (r.get('status')=='committed' or r.get('schema')=='bind-standard-epoch-ordinary-commit-v1' and r.get('original_project_cas')is True)
        late=(not ok and r.get('code')=='E_PIN_PUBLISH_AFTER_COMMIT' and r.get('committed')is True)
        if success or late:
            b,h=r.get('previous_program'),r.get('program')
            if next_pin(b,h):return b,h,None
            return None,None,'invalid_original_commit_pin_fields'
        return None,None,None
    if command=='text' and sub=='commit':
        marker=r.get('publication')
        success=ok and marker=='published_by_original_Project_Gate_CAS'
        # Exact V146 original accepted snapshot readback (not mere candidate).
        recovered=(not ok and r.get('code')=='E_POSTCOMMIT' and r.get('status')=='committed_recovery_required' and r.get('committed')is True and marker=='verified_actual_accepted_snapshot' and r.get('retry_same_proposal')is False)
        # V147 explicit exclusive next-Pin file can fail *after* actual CAS;
        # old program remains predecessor, new_program remains actual successor.
        late_pin=(not ok and r.get('code')=='E_PIN_PUBLISH_AFTER_COMMIT' and r.get('committed')is True and r.get('pin_file_written')is False and marker in ('published_by_original_Project_Gate_CAS','verified_actual_accepted_snapshot') and r.get('retry_same_proposal')is False)
        if success or recovered or late_pin:
            b,h=r.get('program'),r.get('new_program')
            if next_pin(b,h):return b,h,None
            return None,None,'invalid_original_text_commit_pin_fields'
        return None,None,None
    if command=='project' and sub=='policy-epoch-transition':
        if ok and r.get('schema')=='bind-standard-policy-epoch-transition-v1' and r.get('same_store')is True:
            b,h=r.get('previous_program'),r.get('program')
            if next_pin(b,h):return b,h,None
            return None,None,'invalid_original_epoch_transition_pin_fields'
        return None,None,None
    initial=command in ('init','new-project') or command=='project' and sub in ('new','start','policy-branch','batch-gate-start')
    if initial:
        p=r.get('program')
        confirmed=ok and (r.get('status')in INIT_STATUSES or r.get('status')=='initialized_demo_workspace' or r.get('approval_granted')is True and r.get('workspace') is not None and type(r.get('gate_case_count'))is int and r['gate_case_count']>0 or r.get('schema')=='bind-explicit-batch-gate-start-v1' and r.get('new_explicit_store')is True)
        if not ok and command=='project' and sub=='start':
            # V150 explicit recovery state supersedes the older result shape.
            # Unknown/unconfirmed state must NEVER fall through to E_OUTPUT.
            if 'acceptance_state'in r:
                confirmed=r['acceptance_state']=='confirmed_accepted'
                p=r.get('accepted_program')if confirmed else None
            elif r.get('code')=='E_OUTPUT' and accepted_pin(r.get('accepted_program')):
                # Existing original local_project confirmed-init Pin publication error.
                p=r['accepted_program'];confirmed=True
        if not ok and command=='project' and sub=='batch-gate-start' and r.get('code')=='E_ACCEPTED_LOCATOR_NOT_PUBLISHED' and r.get('accepted_head_committed')is True:confirmed=True
        if confirmed:
            if accepted_pin(p)and p['revision']==1:return None,p,None
            return None,None,'invalid_original_initial_pin_field'
        # Descriptions and detached source creation intentionally have no head.
        return None,None,None
    if not ok:return None,None,None
    p=r.get('program')
    # Historical/current-only receipt selection; no hidden re-read of a newer
    # live head. `current_program` where supplied retains its old semantics.
    if accepted_pin(p):
        base=p
        # Compact/legacy preview may deliberately authenticate a historical
        # base (Workspace.preview calls historical=True in compact mode).
        # No public current-head witness in the preview receipt itself.
        head=None if command=='preview' or sub=='preview' else p
    elif p is not None and not (type(p)is dict and p.get('store_id')is None):
        return None,None,'invalid_or_unavailable_original_selected_pin'
    return base,head,None

def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def exact_equal(a,b):
    try:return canonical(a)==canonical(b)
    except (TypeError,ValueError):return False

def bounded_compatibility(args,command,sub,result,rc):
    # Preserve legacy read-result bytes when the original request explicitly
    # bounds the result or when the exact actual default cap is unavailable.
    # Never reread request files or guess a default from unrelated scopes.
    if command=='query' or command=='project' and sub in ('graph','source-local/query'):return True,None
    if command=='project' and sub=='source-local/text/view' and rc==0:
        cap=getattr(args,'max_bytes',None)
        if type(cap)is not int or not 1024<=cap<=1024*1024:return True,None
        # The actual original renderer already bounds this request. Do not
        # enlarge its returned response by decoration past the chosen cap.
        return False,cap
    if command=='text' and sub=='view':
        if getattr(args,'max_bytes',None) is not None or result.get('format')!='bind-standard-direct-structural-read-v1' or rc!=0:return True,None
        # Existing exact standard renderer's default actual whole-result cap.
        return False,65536
    if command=='text' and sub=='preview' and getattr(args,'node_id',None) is not None:return False,32768
    return False,None

def annotate(argv,result,rc):
    """Outer response decoration only; do not mutate nested Gate/request/token.
    Old fields retained including program/new_program and accepted receipt errors.
    """
    command=getattr(argv,'command',None)
    sub=getattr(argv,'project_action',None)if command=='project' else getattr(argv,'text_command',None)if command=='text' else None
    if command=='project'and sub=='source-local':
        sub='source-local/'+str(getattr(argv,'source_local_action',None))
        if sub=='source-local/text':sub+='/'+str(getattr(argv,'local_text_action',None))
    if not scope(command,sub)or type(result)is not dict:return result
    keep,cap=bounded_compatibility(argv,command,sub,result,rc)
    if keep:return result
    b,h,issue=_labels(command,sub,result,rc)
    # Historical selected Pin is never promoted to current head. Only the
    # dedicated epoch read actually authenticates both selected and current.
    historical=(getattr(argv,'historical',False)is True or result.get('historical')is True)
    scope_label='not_confirmed_or_not_an_accepted_store'
    if b is not None and h is not None and exact_equal(b,h):
        if historical:
            h=None;scope_label='historical_selected_head_not_verified'
            if command=='project' and sub=='policy-epoch-read' and result.get('schema')=='bind-standard-policy-epoch-read-v1':
                current=result.get('current_program')
                if next_pin(b,current):h=current;scope_label='historical_selected_and_current_verified'
        else:scope_label='selected_current_at_verified_observation'
    elif h is not None:
        if command=='project' and sub=='source-local/read' and b is not None and result.get('status')=='accepted_revision_confirmed':scope_label='historical_selected_and_current_verified'
        else:scope_label='accepted_commit_receipt' if r_is_commit_outcome(command,sub,result) else 'initial_accepted_receipt'
    elif b is not None:scope_label='preview_selected_head_not_verified' if command=='preview' or sub in ('preview','source-local/preview','source-local/text/preview') else 'selected_only_head_not_verified'
    labels={'base_program':b,'selected_program':b,'head_program':h,'program_scope':scope_label}
    out=dict(result)
    for k,v in labels.items():
        if k in out:
            if not exact_equal(out[k],v):issue=issue or 'existing_original_label_conflict_preserved'
        else:out[k]=v
    if issue and 'pin_labels_status'not in out:out['pin_labels_status']=issue
    if cap is not None and len(canonical(out))+1>cap:return result
    return out

def r_is_commit_outcome(command,sub,result):return command=='commit' or sub in ('commit','policy-epoch-transition','source-local/commit','source-local/text/commit')

def annotate_error(argv,result):
    # Parser/authority exceptions have no complete confirmed receipt. Never
    # guess an accepted Pin from argv, filesystem, exception evidence or head.
    command=argv[0]if argv else None;sub=argv[1]if len(argv)>1 else None
    if command=='project'and sub=='source-local'and len(argv)>2:
        sub='source-local/'+argv[2]
        if sub=='source-local/text' and len(argv)>3:sub+='/'+argv[3]
    if command=='query' or command=='project'and sub in ('graph','source-local/query') or command=='text'and sub=='view':return result
    if not scope(command,sub):return result
    out=dict(result)
    for k,v in {'base_program':None,'selected_program':None,'head_program':None,'program_scope':'not_confirmed_or_not_an_accepted_store'}.items():out.setdefault(k,v)
    return out

def choices(parser):
    return {k:v for action in parser._actions if isinstance(action,argparse._SubParsersAction)for k,v in action.choices.items()}
COMMON_HELP=(('project','创建、运行、查看图、规则及小提交：project --help'),('init','从明确独立规则建立新工程'),('check','检查程序'),('run','运行程序'),('query','查看结构/节点/调用'),('text','文字结构视图与小改动'),('preview','预览，不接受'),('commit','显式原门禁提交'),('compile','编译生成产物'))
VERIFY=('check','test','goal','flow','flow-trace','flow-evidence','branch-witness','typed-goal-diagram','typed-match-observe','typed-case-witness','project')
REPAIR=('repair','goal','preview','commit','preview-graph-edit-compact','repropose-graph-edit','repropose-small-submit','preview-typed-structural-batch','typed-goal-repair-preview','project')
def show_help(parser,argv):
    """Only intercept exact help requests; all old command syntax unchanged."""
    topic=None
    if argv in (['--help'],['-h'],['help']):topic='start'
    elif argv==['--help-full'] or argv==['help','all']:topic='all'
    elif len(argv)==2 and argv[0]=='help' and argv[1]in ('verify','repair','advanced','start'):topic=argv[1]
    if topic is None:return False
    all_routes=choices(parser)
    if topic=='all':print(parser.format_help(),end='');return True
    executable=shlex.quote(str(Path(__file__).resolve().parent/'bind'))
    print('Bind 0.1 — 程序图是真实程序，文字只是可读投影')
    if topic=='start':
        print('典型开发：查询稳定节点/端口 → 预览一项语义修改 → 显式提交并保存新 Pin。')
        print('常用命令（参数详见 '+executable+' 命令 --help）：')
        for name,description in COMMON_HELP:
            if name in all_routes:print('  '+name.ljust(12)+description)
        print('\n安装包导览：'+executable+' project guide --topic start\n源码本机模式：'+executable+' project source-local --help\n创建项目：'+executable+' project new --help    图查询：'+executable+' query --help\n多库开发：'+executable+' project guide --topic library    小提交：'+executable+' project commit --help\n修改影响：'+executable+' project impact --help\n验证：'+executable+' help verify    修复：'+executable+' help repair\n其他工具：'+executable+' help advanced    完整旧帮助：'+executable+' --help-full')
    else:
        names=(VERIFY if topic=='verify' else REPAIR if topic=='repair' else sorted(set(all_routes)-{n for n,_ in COMMON_HELP}))
        print(('验证' if topic=='verify' else '修复' if topic=='repair' else '进阶')+'命令入口（仅导航，不执行或批准）：')
        for name in names:
            if name in all_routes:print('  '+executable+' '+name+' --help')
        if topic in ('verify','repair'):
            print('  '+executable+' project impact --help')
            print('  '+executable+' project guide --topic '+('goal' if topic=='repair' else 'inspect'))
        print('全部原参数及命令：'+executable+' --help-full')
    return True
