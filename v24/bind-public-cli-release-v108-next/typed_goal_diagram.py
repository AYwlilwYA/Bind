"""Read-only faithful visualization of an independently approved typed goal
and actual V39 source+IR evidence. Re-run exact source/IR before drawing.
"""
from pathlib import Path
import json,hashlib,subprocess,os,tempfile
from experiments.object_view import Error,need,canon,sha
import typed_match_evidence as ev
import typed_match_observer as observer
import typed_goal_alignment as ta
align=ta.align
FILES=('approved-target-view.json','source-journal.json','checked-ir-journal.json','checked-ir.json','source-causal.json','checked-ir-causal.json','source-alignment.json','checked-ir-alignment.json')
def raw(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def save(p,x):p.write_bytes(canon(x))
def collection_pin(evidence):
    return sha({n:raw(evidence/n)for n in FILES})
def q(x):return json.dumps(str(x),ensure_ascii=False)
def short(v,n=110):
    s=canon(v).decode()
    return s if len(s)<=n else s[:n-1]+'… [完整值见 cards.json]'
STATUS={'observed_match':('匹配','#14804A','#ECFDF3'),'conflict':('冲突','#C52332','#FFF1F1'),'unknown':('未知','#64748B','#F1F5F9')}
REL={'typed_return_to_match':'返回 → 匹配','typed_return_to_port':'返回 → 消费端口','typed_match_to_port':'匹配 → 消费端口'}
def named(s):
    k=s['kind']
    if k=='result':return '业务返回结果 · '+s['def_id']
    if k=='activation_input':return '消费端口 · '+s['def_id']+'.'+s['port_id']
    typ='返回'if k=='return_payload'else'匹配'
    return typ+' · '+s['def_id']+' / '+s['case']+(' .'+'.'.join(s['value_path'])if s['value_path']else' / 完整载荷')
def source_info(e):
    if e.get('kind')=='return':return f"{e['definition']} / {e.get('exit','')} · ctx {e['context']} · seq {e['seq']}"
    if e.get('kind')=='match':return f"{e['definition']} / {e.get('case','')} · ctx {e['context']} · seq {e['seq']}"
    return f"{e.get('definition','?')} · ctx {e.get('context','?')} · seq {e.get('seq','?')}"
def cards(target,j,alignment,graph):
    # Select which independently authored target case to SHOW, not which
    # actual observation to guess. In incomplete trace all actual cards stay unknown.
    cases=[c for c in target['cases']if c['input_sha256']==j['args_sha256']]
    result={'schema':'bind.typed-goal-diagram-cards-v1','approved_target_sha256':sha(target),'checked_ir_sha256':j['actual']['checked_ir_sha256'],'journal_sha256':j['journal_sha256'],'status':alignment['status'],'case_id':cases[0]['id']if len(cases)==1 else None,'reason':alignment.get('reason'),'cards':[],'relations':[],'actual_extra_sources':[],'scope':'independently approved target vs freshly reverified actual evidence; not a business approval or source edit'}
    if len(cases)!=1:return result
    case=cases[0];ch={c['id']:c for c in target['channels']};actual_obs={o['occurrence']:o for o in alignment.get('observations',[])if 'occurrence'in o};channel_obs={o['channel']:o for o in alignment.get('observations',[])if 'occurrence'not in o}
    events={e['seq']:e for e in j['actual']['trace']['events']};rlookup={(r['kind'],r['from'],r['to']):r for r in alignment.get('relations',[])}
    for cid,xs in case['observations'].items():
        for ex in xs:
            s=ch[cid]['typed_match_leaf'];o=actual_obs.get(ex['id'])or channel_obs.get(cid);st=o['status']if o else'unknown';a_seq=o.get('actual_seq')if o else None
            result['cards'].append({'id':ex['id'],'channel':cid,'selector':s,'title':named(s),'status':st,'expected':ex['value'],'actual':o.get('actual')if o and 'actual'in o else None,'actual_retained':bool(o and 'actual'in o),'actual_occurrence':events.get(a_seq),'reason':o.get('reason')if o else alignment.get('reason')})
    by={c['id']:c for c in result['cards']};extras={}
    for edge in case['edges']:
        r=rlookup.get((edge['kind'],edge['from'],edge['to']));st=r['status']if r else'unknown';entry={**edge,'status':st,'reason':r.get('reason')if r else alignment.get('reason'),'actual_extra_id':None,'witness':r.get('witness')if r else None}
        if st=='observed_match':
            need(graph['status']=='verified_complete'and r.get('witness',{}).get('status')=='observed_payload_dependency','E_EVIDENCE','matched diagram edge lacks verified actual witness')
        if st=='conflict'and r:
            actual_seq=r.get('actual_return_seq',r.get('actual_source_seq'));p=r.get('actual_port_evidence')
            if actual_seq is not None:
                event=events.get(actual_seq);need(event is not None,'E_EVIDENCE','actual conflict producer absent')
                extra='producer-'+str(actual_seq);extras[extra]={'id':extra,'kind':'actual_other_producer','title':'实际来自另一生产者','actual_occurrence':event,'label':source_info(event),'payload':event.get('payload')}
                entry.update(actual_extra_id=extra,actual_source_seq=actual_seq,expected_source_seq=r.get('required_return_seq',r.get('expected_source_seq')))
            elif p is not None:
                pe=p['evidence'];m=events.get(pe['match_seq']);need(m is not None,'E_EVIDENCE','actual conflicting matched payload absent')
                fp=pe['field_path'];v=m['payload']
                for key in fp:v=v['fields'][key]
                extra='field-'+str(pe['match_seq'])+'-'+'.'.join(fp);extras[extra]={'id':extra,'kind':'actual_other_field','title':'实际消费另一字段','actual_occurrence':m,'label':source_info(m)+' · .'+'.'.join(fp),'payload':v,'field_path':fp}
                entry.update(actual_extra_id=extra,expected_field=r.get('expected_field'),actual_field_path=fp)
        result['relations'].append(entry)
    result['actual_extra_sources']=list(extras.values());return result
def dot_text(data,mode='comparison'):
    # Whitespace and value display are projections only. Exact records are
    # retained in cards.json and the newly checked journals.
    lines=['digraph typed_goal {','graph [rankdir=LR,bgcolor="#FFFFFF",pad="0.25",nodesep="0.35",ranksep="0.75",fontname="Noto Sans CJK SC",labelloc=t,fontsize=16];','node [shape=box,style="rounded,filled",fontname="Noto Sans CJK SC",fontsize=11,margin="0.16,0.12",color="#CBD5E1"];','edge [fontname="Noto Sans CJK SC",fontsize=10,color="#64748B",arrowsize=0.7];']
    s=STATUS[data['status']][0];n=len(data['cards']);r=len(data['relations'])
    title=f"独立批准的类型化目标 / {('仅目标要求（非运行事实）'if mode=='target'else'目标与实际对照')}\n{('批准目标'if mode=='target'else s)} · {n} 项观察 / {r} 条关系 · 批准 {data['approved_target_sha256'][:12]} · checked IR {data['checked_ir_sha256'][:12]}"
    if data.get('reason')and mode!='target':title+='\n'+{'incomplete or omitted actual selected payload':'实际轨迹截断或载荷省略，无法证明对齐','no unique independently approved exact input case':'未找到唯一精确批准输入用例'}.get(data['reason'],data['reason'])
    lines.append('label='+q(title)+';')
    by={c['id']:c for c in data['cards']};ids={c['id']:'n'+str(i)for i,c in enumerate(data['cards'])}
    for c in data['cards']:
        name=ids[c['id']];st,ink,fill=STATUS[c['status']]
        label=c['title']+'\n目标：'+short(c['expected'])
        if mode!='target':
            label+='\n实际：'+(short(c['actual'])if c['actual_retained']else'未获得完整对应观察')+'\n'+('值匹配'if c['status']=='observed_match'else st)
            if c['actual_occurrence']:label+=' · '+source_info(c['actual_occurrence'])
        else:ink='#64748B';fill='#F8FAFC'
        tooltip=canon(c).decode();lines.append(f'{name} [label={q(label)},tooltip={q(tooltip)},fillcolor={q(fill)},color={q(ink)},fontcolor="#172B4D"];')
    extraids={}
    if mode!='target':
        for i,e in enumerate(data['actual_extra_sources']):
            ident='x'+str(i);extraids[e['id']]=ident
            value=e['payload'];shown=value.get('value',value)if isinstance(value,dict)else value
            label=e['title']+'\n'+e['label']+'\n实际载荷：'+short(shown,90)
            lines.append(f'{ident} [label={q(label)},tooltip={q(canon(e).decode())},fillcolor="#FFF1F1",color="#C52332",fontcolor="#8C1525",penwidth=2];')
    drawn_extra=set()
    for r in data['relations']:
        a,b=ids[r['from']],ids[r['to']];st,ink,_=STATUS[r['status']];label=REL[r['kind']]
        if mode=='target':
            lines.append(f'{a} -> {b} [label={q(label)},color="#64748B"];');continue
        label+=' · '+st
        if r.get('expected_field') is not None:label+='\n目标 .'+'.'.join(r['expected_field'])+' ≠ 实际 .'+'.'.join(r['actual_field_path'])
        elif r.get('actual_source_seq')is not None:label+='\n实际来源 seq '+str(r['actual_source_seq'])
        style='solid'if r['status']=='observed_match'else'dashed'
        lines.append(f'{a} -> {b} [id={q("relation-"+str(len(lines)))},label={q(label)},color={q(ink)},fontcolor={q(ink)},style={style},penwidth=2,tooltip={q(canon(r).decode())}];')
        if r.get('actual_extra_id') is not None:
            x=extraids[r['actual_extra_id']]
            if (x,b)in drawn_extra:continue
            drawn_extra.add((x,b))
            lines.append(f'{x} -> {b} [label={q("已验证的实际来源" if r.get("actual_source_seq")is not None else "已验证的实际字段")},color="#C52332",fontcolor="#C52332",penwidth=2.4,tooltip={q(canon(r).decode())}];')
    if not data['cards']:lines.append('none [label="无唯一批准输入用例；不绘制实际关系",fillcolor="#F1F5F9"];')
    legend='灰色箭头：独立批准的目标关系，非实际运行事实'if mode=='target'else'节点表示值观察；箭头表示关系。垂直排版非时间顺序，seq为真实事件序号。\n绿色：真实证据匹配 | 红色虚线：目标冲突 | 红色实线：已知错误来源 | 灰色虚线：未知（不声称有实际边）'
    lines.append('legend [label='+q(legend)+',shape=note,fillcolor="#FFFFFF",color="#94A3B8"];')
    lines.append('}');return '\n'.join(lines)+'\n'
def render(out,data):
    save(out/'cards.json',data)
    for mode in ('target','comparison'):
        dp=out/(mode+'.dot');sp=out/(mode+'.svg');dp.write_text(dot_text(data,mode),encoding='utf8')
        with tempfile.TemporaryDirectory(prefix='bind-goal-diagram-font-')as cache:
            q_=subprocess.run(['dot','-Tsvg',str(dp),'-o',str(sp)],capture_output=True,timeout=20,env={**os.environ,'XDG_CACHE_HOME':cache})
        need(q_.returncode==0 and sp.is_file(),'E_RENDER','Graphviz SVG unavailable')
    return {'target_svg_sha256':raw(out/'target.svg'),'comparison_svg_sha256':raw(out/'comparison.svg'),'cards_sha256':raw(out/'cards.json')}
def run(cli,source,store,revision,approved_sha,evidence,out,evidence_sha=None):
    need(raw(ev.__file__)=='efe46f33bb1e429c1f21d1aff7bcbf5ab34215695b874b8d3b9cabd3765ad286'and raw(observer.__file__)=='b9b09a4bdc2a0a1213ebadd7417b2d57440a8c482fd8d0c2e55d4af52c4d9be6'and raw(ta.__file__)=='1c39da80d18a2b97ac2d8f2a697e740cc45ad3cfd69d43045dc030874434ae50','E_ENGINE','exact V39/V40 typed observation and alignment components required')
    need(not out.exists(),'E_INPUT','new diagram output directory required')
    need(all((evidence/n).is_file()for n in FILES),'E_EVIDENCE','complete pinned typed-match evidence collection required')
    pin=collection_pin(evidence)
    if evidence_sha is not None:need(evidence_sha==pin,'E_PIN','exact evidence collection pin differs')
    store_raw=raw(store);source_raw=raw(source)
    q_=subprocess.run([str(cli),'goal','view','--store',str(store),'--approved','--revision',str(revision)],capture_output=True,timeout=20)
    need(q_.returncode==0,'E_PIN','independent approved GoalStore view unavailable')
    v=json.loads(q_.stdout)['value'];target=v['object']
    need(v['pin']['approved_sha256']==approved_sha==sha(target)and read(evidence/'approved-target-view.json')==v,'E_PIN','supplied actual evidence does not bind exact independent approval')
    j=read(evidence/'source-journal.json');i=read(evidence/'checked-ir-journal.json');ir=read(evidence/'checked-ir.json')
    need(j['lock']['raw_sha256']==source_raw and j['lock']['canonical_sha256']==sha(read(source))and j['args']==i['args'],'E_PIN','actual source/input pin differs')
    try:
        g=ev.Evidence(j,ir).report();ig=ev.Evidence(i,ir).report();a=align(target,j,ir);ia=align(target,i,ir)
    except (ValueError,KeyError,TypeError)as err:raise Error('E_EVIDENCE','independent typed actual verification refused: '+str(err))
    need(g==read(evidence/'source-causal.json')and ig==read(evidence/'checked-ir-causal.json')and a==read(evidence/'source-alignment.json')and ia==read(evidence/'checked-ir-alignment.json'),'E_EVIDENCE','stored copied alignment/causal graph differs from independent actual verifier')
    need({k:v for k,v in a.items()if k!='journal_sha256'}=={k:v for k,v in ia.items()if k!='journal_sha256'},'E_EVIDENCE','source/IR actual alignment differs')
    # Reexecute instead of trusting forged, internally consistent copied journals.
    out.mkdir();fresh=out/'fresh-actual';core=cli.resolve().parents[1]/'bind-v39-typed-match-flow/bind-core-typed-match-flow'
    observer.run(core,source,j['args'],fresh,j['trace_limit'])
    need(read(fresh/'source-journal.json')==j and read(fresh/'checked-ir-journal.json')==i and read(fresh/'checked-ir.json')==ir,'E_EVIDENCE','fresh actual source/IR differs from supplied journal; no diagram drawn')
    need(raw(store)==store_raw and raw(source)==source_raw and collection_pin(evidence)==pin,'E_PIN','approved goal, source or evidence changed during diagram generation')
    data=cards(target,j,a,g);hashes=render(out,data)
    result={'ok':True,'schema':'bind.typed-goal-diagram-v1','status':a['status'],'approved_target_sha256':approved_sha,'evidence_sha256':pin,'source_raw_sha256':source_raw,'fresh_actual_source_ir_exact':True,'observations':len(data['cards']),'relations':len(data['relations']),'actual_extra_sources':len(data['actual_extra_sources']),**hashes,'scope':'visual projection of exact independently approved goal and freshly verified actual execution; no goal/source change'}
    save(out/'diagram-result.json',result);return result
