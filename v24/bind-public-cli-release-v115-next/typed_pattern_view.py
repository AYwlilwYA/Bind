"""Exact current ProgramPin bridge to V45 typed-pattern workbench for Studio.
Only the host-selected approved GoalStore may be used. No write authority.
"""
from pathlib import Path
import hashlib,json,subprocess,tempfile
from experiments.object_view import Error,need,canon,sha
import typed_pattern_workbench as tw
import typed_match_evidence as ev
import typed_case_witness as model
FIXED='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
TW='edb446af477ed6b6b2fdb5a0f73fbc741ff4c35bf15f9e704db5305151e8287c'
def raw(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def save(p,x):p.write_bytes(canon(x));return p
def command(args):
    q=subprocess.run(list(map(str,args)),capture_output=True,timeout=60)
    need(len(q.stdout)<=8*1024*1024,'E_RESOURCE','actual typed response too large')
    x=json.loads(q.stdout)
    need(q.returncode==0 and x.get('ok'),x.get('code','E_ENGINE'),x.get('message',x.get('error','actual typed command refused')))
    return x
def register(subs):
    p=subs.add_parser('typed-pattern-view',help='current exact pinned typed case workbench view, no source/goal edit')
    sub=p.add_subparsers(dest='typed_pattern_action',required=True)
    for n in ('info','run'):
        q=sub.add_parser(n);g=q.add_mutually_exclusive_group(required=True);g.add_argument('--source',type=Path);g.add_argument('--workspace',type=Path);q.add_argument('--pin',type=Path,required=True)
        q.add_argument('--goal-store',type=Path)
        if n=='run':
            q.add_argument('--request',type=Path,required=True);q.add_argument('--output',type=Path,required=True);q.add_argument('--max-inputs',type=int,default=64);q.add_argument('--max-static-steps',type=int,default=30000);q.add_argument('--trace-limit',type=int,default=2048);q.add_argument('--approved-goal-pin',type=Path)
def actual_ir(core,sp,source,w):
    a=command([core,'translate',sp,'--expect-source-sha',sha(source)]);ir=a['ir'];h=sha(ir);need(a['independent_transport_verified']and a['checked_ir_sha256']==h,'E_PIN','actual typed IR pin differs')
    ip=save(w/'verified-ir.json',ir);b=command([core,'check-ir',ip,'--expect-ir-sha',h,'--revision',1]);need(b['checked_ir_sha256']==b['checked_ir_raw_sha256']==h,'E_PIN','actual independent typed IR differs')
    return ir,ip
def typed_shape(f):
    ports=f['ports'];maps=[p for p in ports if p['type']=={'map':'i64'}];lists=[p for p in ports if isinstance(p['type'],dict)and set(p['type'])=={'list'}and isinstance(p['type']['list'],dict)and set(p['type']['list'])=={'record'}]
    need(len(ports)==2 and len(maps)==len(lists)==1,'E_SCOPE','当前界面支持一个整数Map和一个含文本、整数的记录列表，其他输入不猜')
    rec=lists[0]['type']['list']['record'];text=[k for k,v in rec.items()if v=='text'];ints=[k for k,v in rec.items()if v=='i64'];need(len(rec)==2 and len(text)==len(ints)==1,'E_SCOPE','当前记录列表表单需要一个文本字段与一个整数字段')
    return {'map_port':maps[0]['id'],'list_port':lists[0]['id'],'text_field':text[0],'int_field':ints[0]}
def path_of(f,p):return '$/defs/'+f+'/'+('/'.join(str(x).replace('~','~0').replace('/','~1')for x in p))
def sites(source,ir,reg):
    inv={(v['definition_id'],tuple(v['path'])):k for k,v in reg['live'].items()}if reg else {}
    out=[]
    for f in ir['functions']:
        for i in f['code']:
            if i['op']!='match':continue
            candidates=[p for g,p in inv if g==f['id']and path_of(g,p)==i['path']];p=candidates[0]if len(candidates)==1 else None
            out.append({'definition_id':f['id'],'source_path':i['path'],'pc':i['pc'],'cases':[a['case']for a in i['arms']],'match_node_id':inv.get((f['id'],p))if p is not None else None,'case_node_ids':{a['case']:inv.get((f['id'],p+('cases',a['case'])))for a in i['arms']}if p is not None else {}})
    need(out and len(out)<=64,'E_SCOPE','需要可核验的实际typed match位置（最多64）')
    return out
def goal_info(cli,p):
    if p is None:return None
    try:
        h=command([cli,'goal','view','--store',p,'--head'])['value']
        if not h['approved_revision']:return None
        v=command([cli,'goal','view','--store',p,'--approved','--revision',h['approved_revision']])['value']
        from typed_goal_profile import validate_common
        validate_common(v['object']);need(v['pin']==h and sha(v['object'])==h['approved_sha256'],'E_PIN','approved typed goal differs')
        return h
    except (Error,KeyError,TypeError,ValueError):return None
def invoke(a,Workspace,exact_config,read_json,pin_validate,file_pin,ROOT,cli):
    need(raw(tw.__file__)==TW,'E_ENGINE','exact V45 workbench component differs')
    pin=read_json(a.pin);ws=None;reg=None;fixed=None
    try:
        if a.workspace:
            cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')=='typed-node-edit-v1' and not cfg.get('source_profile'),'E_SCOPE','当前界面仅支持已接受的显式typed-node工作区')
            ws=Workspace(cfg);snap=ws.read(pin);source=snap['source'];reg=snap['relation_report']['identity_registry'];fixed=ws.impl.engine.core
            need(raw(fixed)==FIXED and ws.impl.engine.core_sha==FIXED,'E_ENGINE','exact typed workspace core required')
        else:source=read_json(a.source);pin_validate(pin,file_pin(source))
        need(sha(source)==pin['source_sha256'],'E_PIN','program source pin differs')
        core=ROOT/'bind-v39-typed-match-flow/bind-core-typed-match-flow';need(raw(core)==ev.CORE,'E_ENGINE','exact V39 observer required')
        with tempfile.TemporaryDirectory(prefix='typed-pattern-view-')as td:
            w=Path(td);sp=save(w/'source.json',source);ir,ip=actual_ir(core,sp,source,w)
            need(ir['schema']==5 and not ir['imports'] and not ir['constraints']and not ir['atomic_regions'],'E_SCOPE','当前仅限同步静态typed程序')
            if fixed:
                v=command([fixed,'translate',sp,'--expect-source-sha',sha(source)]);need(v['independent_transport_verified']and v['ir']==ir,'E_SCOPE','fixed authority与typed observer checked IR不同')
                k=command([fixed,'check-ir',ip,'--expect-ir-sha',sha(ir),'--revision',1]);need(k['checked_ir_raw_sha256']==sha(ir),'E_PIN','fixed independent checked wire differs')
            root=next(f for f in ir['functions']if f['index']==ir['entry']);shape=typed_shape(root);targets=sites(source,ir,reg)
            gp=goal_info(cli,a.goal_store)
            result={'ok':True,'program':pin,'entry':root['id'],'shape':shape,'sites':targets,'approved_goal_pin':gp,'scope':'only current exact program; read-only typed bounded prediction'}
            if a.typed_pattern_action=='run':
                req=read_json(a.request);need(type(req)is dict and req.get('goal')is None,'E_SCOPE','browser request cannot supply goal-store paths or grants')
                if a.approved_goal_pin is not None:
                    expected=read_json(a.approved_goal_pin);need(a.goal_store and gp and expected==gp,'E_STALE','exact selected independent goal approval changed')
                    req['goal']={'store':str(a.goal_store.resolve()),'revision':gp['approved_revision'],'approved_sha256':gp['approved_sha256']}
                rp=save(w/'request.json',req);v=tw.run(cli,sp,rp,a.output,a.max_inputs,a.max_static_steps,a.trace_limit,True)
                result['workbench']=tw.summary(v,a.output)
                # Private observer copy is never accepted workspace revision.
                # Real fixed-core source/IR reexecution verifies the exact
                # baseline/candidate accepted source for workspace display.
                compat=[]
                for tag in ('baseline-actual','candidate-actual'):
                    q=a.output/tag
                    if not (q/'source-journal.json').is_file():continue
                    j=read(q/'source-journal.json');z=read(q/'checked-ir-journal.json');actual=j['actual'];need(j['args']==z['args']and read(q/'checked-ir.json')==ir,'E_PIN','actual workbench checked wire differs')
                    if fixed:
                        opts=['--args',canon(j['args']).decode(),'--revision',1,'--budget',1000000]
                        x=command([fixed,'run',sp,'--expect-source-sha',sha(source),*opts]);y=command([fixed,'run-ir',ip,'--expect-ir-sha',sha(ir),*opts])
                        need(all((k['value'],k['steps'],k['checked_ir_sha256'])==(actual['value'],actual['steps'],sha(ir))for k in (x,y,z['actual'])),'E_EVIDENCE','fixed authority and observer actual run differs')
                        compat.append(tag)
                result['fixed_source_ir_compatible_runs']=compat
                result['workbench']['selected_input_json']=canon(v['selected_input']).decode()if v['selected_input'] is not None else None
                result['workbench']['actual_value_json']=canon(v['actual']['value']).decode()if v.get('actual',{}).get('status')=='actual_complete'else None
                result['workbench'].pop('selected_input',None);result['workbench'].pop('actual_value',None)
                result['workbench'].pop('workbench_evidence',None) # private temporary server path
                result['workbench']['actual_match_cards']=[]
                jfile=a.output/'candidate-actual'/'source-journal.json'
                if v['pattern_status']=='VERIFIED_ORDERED_CASE_PATTERN'and jfile.is_file():
                    j=read(jfile);need(ev.Evidence(j,ir).report()['status']=='verified_complete','E_EVIDENCE','actual selected case trace incomplete')
                    es=[e for e in j['actual']['trace']['events']if e['kind']=='match']
                    for e in es[:128]:
                        ts=next((s for s in targets if s['definition_id']==e['definition']and s['pc']==e['pc']and s['source_path']==e['path']),None)
                        ft=next(f for f in ir['functions']if f['id']==e['definition']);t=ft['code'][e['pc']]['type']['sum'][e['case']]
                        result['workbench']['actual_match_cards'].append({'definition_id':e['definition'],'pc':e['pc'],'path':e['path'],'case':e['case'],'payload_json':canon(ev.value(e['payload'],t)).decode(),'step':e['step'],'seq':e['seq'],'context':e['context'],'case_node_id':ts['case_node_ids'].get(e['case'])if ts else None})
                    result['workbench']['actual_match_omitted']=max(0,len(es)-128)
                result['goal_cards']=None
                cp=a.output/'approved-goal-diagram'/'cards.json'
                if cp.is_file():
                    d=read(cp);need(d['status']==v['approved_goal_status']and d['approved_target_sha256']==gp['approved_sha256'],'E_EVIDENCE','actual goal card identity differs')
                    result['goal_cards']={'status':d['status'],'cards':[{'id':c['id'],'title':c['title'],'status':c['status'],'expected_json':canon(c['expected']).decode(),'actual_json':canon(c['actual']).decode()if c['actual_retained']else None,'reason':c.get('reason')}for c in d['cards'][:64]],'relations':[{k:r.get(k)for k in ('from','to','kind','status','reason','actual_extra_id','actual_source_seq','expected_source_seq','expected_field','actual_field_path')}for r in d['relations'][:128]],'actual_extra_sources':[{'id':x['id'],'title':x['title'],'label':x['label'],'payload_json':canon(x['payload']).decode()}for x in d['actual_extra_sources'][:32]],'omitted':max(0,len(d['cards'])-64)+max(0,len(d['relations'])-128)+max(0,len(d['actual_extra_sources'])-32)}
            if ws:ws.read(pin)
            else:pin_validate(pin,file_pin(read_json(a.source)))
            if a.typed_pattern_action=='run'and a.approved_goal_pin is not None:need(goal_info(cli,a.goal_store)==gp,'E_STALE','goal approval changed during view')
            need(len(canon(result))<=1024*1024,'E_RESOURCE','bounded typed workbench view')
            return result,0
    finally:
        if ws:ws.close()
