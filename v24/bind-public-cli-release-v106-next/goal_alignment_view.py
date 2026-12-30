"""Human/Studio projection of one independently approved goal and a pinned
actual derived flow/journal. Recomputes observation and DAG alignment from
existing retained evidence, never re-executes a program or edits approval.
"""
from __future__ import annotations
import hashlib,json,os,re,shutil,subprocess
from pathlib import Path
from experiments.object_view import Error,need,canon,sha
import flow_evidence,goal_trace_alignment

MAX_COLLECTION=24*1024*1024
MAX_VISIBLE_LEAVES=64
MAX_VISIBLE_CAUSES=128

def pinned_file(path,h,read_json,max_bytes=MAX_COLLECTION):
    p=Path(path)
    need(isinstance(h,str)and re.fullmatch(r'[0-9a-f]{64}',h) and p.is_file()and not p.is_symlink()and p.stat().st_size<=max_bytes,'E_PIN','bounded regular evidence and exact SHA required')
    return flow_evidence.load_exact(p,h,read_json)

def load_observation(directory,manifest_sha,approved,read_json):
    p=Path(directory);m=p/'manifest.json';manifest=pinned_file(m,manifest_sha,read_json)
    need(manifest.get('schema')=='bind.flow-evidence-collection-v1','E_SCOPE','requires existing exact actual run collection')
    target=approved['object'];target_pin=approved['pin'];tsha=sha(target)
    need(target_pin['approved_sha256']==tsha and manifest['summary']['target']['approved_target_sha256']==tsha,
         'E_STALE','observation collection belongs to a different approved target revision')
    need(manifest['summary']['program']==manifest['program'],'E_PIN','collection ProgramPin differs')
    members={};size=0
    for r in manifest['files']:
        n=r['file'];need(set(r)=={'file','bytes','sha256'} and isinstance(n,str) and Path(n).name==n and n not in members and type(r['bytes'])is int and r['bytes']>=0,'E_PIN','invalid collection file entry')
        members[n]=r;size+=r['bytes']
    need(size<=MAX_COLLECTION and len(members)<=32,'E_RESOURCE','actual collection size/entry bound')
    def get(n):
        r=members[n];f=p/n;need(f.stat().st_size==r['bytes'],'E_PIN','collection member size differs')
        return pinned_file(f,r['sha256'],read_json)
    graph=get('flow.json');journal=get('journal.json');transport=get('run-input.json')
    need(members['run-input.json']['sha256']==journal['lock']['raw_program_sha256'] and sha(transport)==journal['lock']['expected_canonical_sha256'],'E_PIN','actual source/checked transport differs from journal')
    need(graph['program']==manifest['program']and graph['checked']['checked_ir_sha256']==manifest['summary']['flow']['checked_ir_sha256'],
         'E_PIN','same exact checked flow and selected ProgramPin required')
    alignment,_,_,causal,_,pins=flow_evidence.components()
    ev,_=flow_evidence.load_journal(journal,members['journal.json']['sha256'],manifest['program'],graph['checked'],causal)
    need(ev is not None and ev.run==manifest['summary']['journal_sha256'],'E_PIN','actual journal identity mismatch')
    actual_graph=ev.report()
    if 'causal.json'in members:
        stored=get('causal.json')
        need(stored==actual_graph,'E_PIN','saved causal graph does not match rederived exact actual trace')
    observed,mapping=goal_trace_alignment.align_runtime_case(target,graph,journal,ev,actual_graph,alignment,causal)
    need(flow_evidence.verify_components()==pins and flow_evidence.rawsha(m)==manifest_sha,'E_PIN','component/manifest changed')
    return target,target_pin,manifest,graph,journal,observed,mapping,actual_graph,ev.events,members,pins

def preview(v,limit=180):
    s=json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'))
    if len(s)<=limit:return s
    return s[:limit-1]+'… [完整值见实际对齐JSON]'

def make_view(directory,manifest_sha,approved,read_json):
    target,tp,m,g,j,obs,leaf,dag,events,members,pins=load_observation(directory,manifest_sha,approved,read_json)
    pin=g['program'];checked=g['checked']['checked_ir_sha256']
    case=next((x for x in target['cases']if x['id']==obs.get('case_id')),None)
    roles={n['id']:n for n in target['nodes']};channels={c['id']:c for c in target['channels']}
    actual_by={e['seq']:e for e in events};by_oid={n['id']:n for n in dag['occurrences']}
    values_by={r.get('occurrence'):r for r in obs.get('items',[])if r.get('occurrence')}
    observed_by={w['target_occurrence']:w for w in leaf.get('observed_value_witnesses',[])}
    rows=[];actual={};links=[];relations=[];actual_edges={};omitted_causes=0
    def add_actual(oid):
        if oid in actual:return actual[oid]
        n=by_oid[oid];e=actual_by[n['seq']]
        v={**n,'labels':[]}
        if 'callsite'in e:v['callsite']=e['callsite']
        if 'exit'in e:v['exit']=e['exit']
        if e.get('kind')=='branch':v.update(condition=e['condition'],successor_pc=e['successor_pc'])
        actual[oid]=v;return v
    if case:
        expected=[(cid,r)for cid,xs in case['observations'].items()for r in xs]
    else:
        expected=[(n['channel'],{'id':'role:'+n['id'],'role_id':n['id']})for n in target['nodes']if n.get('channel') in channels]
    # Prioritize first explicit conflicts, then unknowns, then ordinary values
    # if the visible card budget is reached; preserve omission count, not erase.
    severity={'conflict':0,'missing':1,'extra':1,'unknown':2,'observed_match':3}
    expected_order=list(expected);prior_index={r['id']:i for i,(_,r)in enumerate(expected_order)}
    conflicts=leaf.get('causal',{}).get('required_relations',[])
    conflict_endpoints={e[k]for e in conflicts if e['status']=='conflict'for k in ('from','to')}
    expected.sort(key=lambda pair:(0 if pair[1]['id']in conflict_endpoints else 1,severity.get(values_by.get(pair[1]['id'],{}).get('status','unknown'),2),prior_index[pair[1]['id']]))
    selected=expected[:MAX_VISIBLE_LEAVES];visible={e['id']for _,e in selected}
    for cid,r in expected_order:
        if r['id'] not in visible:continue
        rid=r['role_id'];role=roles[rid];ch=channels[cid];v=values_by.get(r['id'],{})
        status=v.get('status','unknown');w=observed_by.get(r['id']);anchor=leaf.get('channels',{}).get(cid,{})
        row={'id':r['id'],'role_id':rid,'role_label':role['role'],'channel':cid,'selector':ch.get('runtime_leaf'),
             'checked_node':anchor.get('checked_node'),'status':status,'reason':v.get('reason',anchor.get('reason','no exact actual observation')),
             'expected_value':r.get('value'),'has_expected_value':'value'in r,'actual_value':v.get('actual'),'has_actual_value':'actual'in v,'actual_occurrence':None}
        if w:
            need(w['actual_occurrence']in by_oid and by_oid[w['actual_occurrence']]['seq']==w['seq'] and actual_by[w['seq']]['definition']==w['definition'],'E_PIN','derived mapping not exact observed event')
            av=add_actual(w['actual_occurrence']);av['labels'].append({'target_occurrence':r['id'],'status':status,'channel':cid,'value':v.get('actual'),'has_value':'actual'in v,'selector':ch.get('runtime_leaf')})
            row['actual_occurrence']=w['actual_occurrence'];row['actual_witness']=w
            links.append({'from':r['id'],'to':w['actual_occurrence'],'kind':'explicit_observed_leaf_binding','status':status})
        rows.append(row)
    edge_rows={(e['from'],e['to'],e['kind']):e for e in obs.get('edges',[])}
    strict={(e['from'],e['to'],e['kind']):e for e in conflicts}
    specs=case['edges']if case else []
    # If a large view must omit causal witness edges, retain conflicts first.
    for e in sorted(specs,key=lambda x:0 if strict.get((x['from'],x['to'],x['kind']),{}).get('status')=='conflict' else 1):
        k=(e['from'],e['to'],e['kind']);r=strict.get(k,edge_rows.get(k,{}));status=r.get('status','unknown')
        relations.append({**e,'status':status,'reason':r.get('reason','no exact actual relation witness'),'causal_query':r.get('causal_query'),
                          'visible':e['from']in visible and e['to']in visible})
        q=r.get('causal_query')or{}
        for ae in q.get('witness',[]):
            key=(ae['from'],ae['to'],ae['kind'])
            if key not in actual_edges and len(actual_edges)>=MAX_VISIBLE_CAUSES:
                omitted_causes+=1;continue
            st='conflict'if status=='conflict' and q.get('status')=='observed_reverse' else 'observed_happens_before'
            if key not in actual_edges:
                add_actual(ae['from']);add_actual(ae['to']);actual_edges[key]={**ae,'status':st,'target_relations':[]}
            if st=='conflict':actual_edges[key]['status']='conflict'
            actual_edges[key]['target_relations'].append({'from':e['from'],'to':e['to'],'status':status})
    # One or more selected unknown leaves point to a distinctly NON-event
    # placeholder only at render time. It is never put in the actual event set.
    count=obs.get('counts',{})
    # An independent required relation may fail because its value endpoint
    # does not match. Do not call that an observed reversed causal direction.
    qstatuses=[(r.get('causal_query')or{}).get('status') for r in conflicts]
    direction_status=('not_specified' if not conflicts else 'conflict' if any(x in ('observed_reverse','same_occurrence') for x in qstatuses)
                      else 'observed_match' if all(x=='observed_happens_before'for x in qstatuses)else 'unknown')
    occurrence_counts={}
    for cid,r in expected_order:
        st=values_by.get(r['id'],{}).get('status','unknown');occurrence_counts[st]=occurrence_counts.get(st,0)+1
    extra_count=sum(1 for r in obs.get('items',[])if r.get('status')=='extra')
    if extra_count:occurrence_counts['extra']=extra_count
    unknown_channels=sum(1 for r in obs.get('items',[])if not r.get('occurrence')and r.get('status')=='unknown')
    value_status='conflict'if any(count.get(k,0) for k in ('conflict','missing','extra'))else 'unknown'if (not case or count.get('unknown',0))else 'observed_match'
    return {'schema':'bind.goal-actual-alignment-view-v1','program':pin,'checked_ir_sha256':checked,
            'approved_goal_pin':tp,'approved_target_sha256':sha(target),'goal_scope':target['authority']['scope'],
            'case_id':obs.get('case_id'),'actual_journal_sha256':j['journal_sha256'],
            'source_manifest_sha256':manifest_sha,'actual_core_sha256':j['lock']['core_sha256'],
            'actual_flow_file_sha256':members['flow.json']['sha256'],'actual_causal_graph_sha256':sha(dag),
            'runtime_leaf_components':leaf.get('components',{}),'existing_components':pins,
            'value_status':value_status,'overall_alignment_status':obs.get('status','unknown'),'value_counts':count,'value_occurrence_counts':occurrence_counts,'unknown_channel_count':unknown_channels,'causal_status':leaf['causal']['status'],'causal_direction_status':direction_status,
            'target_roles':target['nodes'],'target_role_edges':target['edges'],'target_occurrences':rows,
            'actual_events':list(sorted(actual.values(),key=lambda e:e['seq'])),'mappings':links,
            'target_relations':relations,'actual_causal_edges':list(actual_edges.values()),
            'event_stream_complete':leaf.get('event_stream_complete',False),'trace_omitted_events':leaf.get('omitted_events'),
            'retained_trace_event_count':len(events),'actual_trace_total_events':j['result']['actual']['trace']['total_events'],
            'target_occurrences_omitted':len(expected)-len(rows),'causal_witness_edges_omitted':omitted_causes,
            'repair_diagnostic':leaf.get('repair_diagnostic'),
            'scope':'read-only rederived from caller-pinned actual journal and exact separately approved target revision; not live authority revalidation, global proof, or source/goal edit'}

COLORS={'observed_match':('#e6f5e9','#347749','值符合'),'conflict':('#fde4e2','#bd382a','不符'),
        'missing':('#fde4e2','#bd382a','缺失（完整观察）'),'extra':('#fde4e2','#bd382a','多出（完整观察）'),
        'unknown':('#e9ecef','#687581','未知'),'observed_happens_before':('#e8f0fa','#426fa1','实际因果')}
def colors(s):return COLORS.get(s,COLORS['unknown'])
def causal_title(s):return {'observed_match':'已证实','conflict':'违背','unknown':'未知','not_specified':'未声明'}.get(s,'未知')
def q(v):return json.dumps(v,ensure_ascii=False)
def nid(prefix,key):return prefix+hashlib.sha256(key.encode()).hexdigest()[:20]
def render_dot(view):
    """A genuine bidirectional human view, not execution diagram fabrication."""
    program=view['program'];g=view['approved_goal_pin'];count=view['value_occurrence_counts'];case=view['case_id'] or '无具体批准场景'
    title='独立目标与实际流程对齐｜'+case+'\n值符合 '+str(count.get('observed_match',0))+' · 值不符 '+str(count.get('conflict',0))+' · 缺失 '+str(count.get('missing',0))+' · 多出 '+str(count.get('extra',0))+' · 未知叶 '+str(count.get('unknown',0))+' · 未知通道 '+str(view['unknown_channel_count'])+' · 严格因果方向 '+causal_title(view['causal_direction_status'])
    if view['causal_direction_status']!=view['causal_status']:title+=' · 独立关系 '+causal_title(view['causal_status'])
    title+='\nProgramPin: '+(str(program['store_id'])+' @rev '+str(program['revision'])+'  snapshot '+str(program['snapshot_sha256']) if program['store_id'] else 'immutable file revision '+program['revision'])
    title+='\nsource SHA256 '+program['source_sha256']+'\nchecked IR SHA256 '+view['checked_ir_sha256']+'\napproved '+g['target_id']+' @rev '+str(g['approved_revision'])+' SHA256 '+g['approved_sha256']
    title+='\njournal SHA256 '+view['actual_journal_sha256']
    title+='\n观察流 '+('完整'if view['event_stream_complete']else '不完整 / 未知')+' · 日志保留 '+str(view['retained_trace_event_count'])+'/'+str(view['actual_trace_total_events'])+' · 图内相关事件 '+str(len(view['actual_events']))+' · 图省略目标叶 '+str(view['target_occurrences_omitted'])+' · 省略因果证据边 '+str(view['causal_witness_edges_omitted'])
    title+='\n排版按实际事件位置对齐（不是全局因果顺序）；实线为独立要求或实际因果，虚线为叶映射'
    lines=['digraph goal_actual {','graph [rankdir=TB, newrank=true, labelloc=t, fontsize=14, fontname="Noto Sans CJK SC", bgcolor="#ffffff", nodesep=0.30, ranksep=0.5, pad=0.15];',
        'node [shape=box,style="rounded,filled",fontname="Noto Sans CJK SC",fontsize=11,margin="0.14,0.09"];',
        'edge [fontname="Noto Sans CJK SC",fontsize=10,arrowsize=0.7];','label='+q(title)+';']
    lines.append('subgraph cluster_goal { label="独立已批准目标（期望；非实际执行）"; color="#627b99"; style=rounded;')
    vis={x['id']for x in view['target_occurrences']}
    for n in view['target_occurrences']:
        fill,border,st=colors(n['status']);label=n['role_label']+'\n'+n['id']+' · '+st
        if n['has_expected_value']:label+='\n期望 '+preview(n['expected_value'],100)
        r=n.get('selector')
        if r:
            label+='\n'+r['def_id']+' / '+str(r.get('port_id',r.get('exit','branch')))
            if r.get('value_path'):label+=' / '+'.'.join(map(str,r['value_path']))
        if n['status']=='conflict' and n['has_actual_value']:label+='\n实际 '+preview(n['actual_value'],100)
        label+='\n'+('实际叶值符合独立期望'if n['status']=='observed_match'else n.get('reason','')[:64])
        lines.append(q(nid('T',n['id']))+' [label='+q(label)+',tooltip='+q(json.dumps(n,ensure_ascii=False,separators=(',',':')))+',fillcolor='+q(fill)+',color='+q(border)+'];')
    for e in view['target_relations']:
        if not e['visible']:continue
        _,color,status=colors(e['status'])
        if e['kind']=='causal_before':
            cstat=(e.get('causal_query')or{}).get('status')
            why='方向相反'if cstat=='observed_reverse'else '同一事件，非严格先后'if cstat=='same_occurrence'else '已证实'if cstat=='observed_happens_before'else '端点值不符；方向未知'if e['status']=='conflict'else '方向未知'
            label='要求严格前于 / '+why
        else:label=e['kind']+' / '+status
        style='dashed'if e['status']=='unknown'else 'bold'if e['status']=='conflict'else 'solid'
        lines.append(q(nid('T',e['from']))+' -> '+q(nid('T',e['to']))+' [constraint=false,label='+q(label)+',color='+q(color)+',style='+q(style)+',tooltip='+q(e['reason'])+'];')
    lines.append('}')
    lines.append('subgraph cluster_actual { label="实际保留事件与有证据的因果边（不是预测流）"; color="#627b99"; style=rounded;')
    for e in view['actual_events']:
        statuses=[x['status']for x in e['labels']]
        fill,border,st=colors('conflict'if 'conflict'in statuses else 'observed_match'if statuses and all(x=='observed_match'for x in statuses)else 'observed_happens_before')
        label=(e.get('definition')or e['kind'])+'\n'+e['kind']+' #'+str(e['seq'])+' / context '+str(e.get('context'))
        if e.get('pc') is not None:label+=' / PC '+str(e['pc'])
        if e.get('kind')=='branch':
            label+='\n实际 '+str(e.get('condition')).lower()+' → PC '+str(e.get('successor_pc'))
        if e.get('exit'):label+='\nexit '+e['exit']
        if e.get('callsite'):label+='\n调用来自 '+e['callsite']['definition']+' PC '+str(e['callsite']['pc'])+'\n'+e['callsite']['path']
        elif e.get('path') and e['path']!='$':label+='\n'+e['path']
        for l in e['labels']:
            label+='\n'+l['channel']+': '+(preview(l['value'],100)if l['has_value']else '未知')
        if not e['labels']:label+='\n因果路径中间事件（无目标叶声称）'
        lines.append(q(nid('A',e['id']))+' [label='+q(label)+',tooltip='+q(json.dumps(e,ensure_ascii=False,separators=(',',':')))+',fillcolor='+q(fill)+',color='+q(border)+'];')
    if any(n['actual_occurrence'] is None for n in view['target_occurrences']):
        lines.append('"UnknownEvidence" [label="未映射目标叶\n没有确切实际事件或值\n未知 ≠ 不存在",shape=note,fillcolor="#e9ecef",color="#687581",style="filled,dashed"];')
    for e in view['actual_causal_edges']:
        _,col,_=colors(e['status']);label=e['kind']+('\n实际反向证据'if e['status']=='conflict'else '\n实际因果')
        lines.append(q(nid('A',e['from']))+' -> '+q(nid('A',e['to']))+' [constraint=false,label='+q(label)+',color='+q(col)+',penwidth='+('2.4'if e['status']=='conflict'else '1.4')+',tooltip='+q(json.dumps(e['evidence'],ensure_ascii=False))+'];')
    lines.append('}')
    for l in view['mappings']:
        _,col,st=colors(l['status'])
        lines.append(q(nid('T',l['from']))+' -> '+q(nid('A',l['to']))+' [label='+q('精确叶映射 / '+st)+',style=dotted,constraint=false,color='+q(col)+',arrowhead=vee];')
    for n in view['target_occurrences']:
        if n['actual_occurrence'] is None:lines.append(q(nid('T',n['id']))+' -> "UnknownEvidence" [label="无确切映射",style=dashed,constraint=false,color="#687581"];')
    # Invisible layout scaffold, not semantic edges. Match the independent
    # observation card to the actual retained event row. Real arrows keep
    # their signed direction; target reverse requirements are never layout
    # constraints. Unmapped expected cards remain on separate gray rows.
    actual_order=sorted(view['actual_events'],key=lambda e:e['seq'])
    by={e['id']:[]for e in actual_order}
    for l in view['mappings']:by[l['to']].append(q(nid('T',l['from'])))
    left_chain=[]
    for e in actual_order:
        aid=q(nid('A',e['id']));left=by[e['id']]
        if left:
            lines.append('{rank=same; '+'; '.join(left+[aid])+';}')
            lines.append(' -> '.join(left+[aid])+' [style=invis,weight=100,constraint=false];')
            left_chain.append(left[0])
    for a,b in zip(actual_order,actual_order[1:]):
        lines.append(q(nid('A',a['id']))+' -> '+q(nid('A',b['id']))+' [style=invis,weight=100];')
    pending=[q(nid('T',n['id']))for n in view['target_occurrences']if n['actual_occurrence'] is None]
    if pending:
        lines.append('{rank=same; '+pending[0]+'; "UnknownEvidence";}')
        if actual_order:lines.append(q(nid('A',actual_order[-1]['id']))+' -> "UnknownEvidence" [style=invis,weight=100];')
        left_chain.extend(pending)
    for a,b in zip(left_chain,left_chain[1:]):lines.append(a+' -> '+b+' [style=invis,weight=100];')
    lines.append('}')
    return ('\n'.join(lines)+'\n').encode('utf8')

def produce(args,approved,read_json):
    need(args.approved and not args.head and not args.draft,'E_SCOPE','alignment view requires explicitly approved goal revision')
    need(args.observed_evidence and args.observed_manifest_sha256 and args.alignment_output,'E_INPUT','exact actual collection, digest and new output directory required')
    v=make_view(args.observed_evidence,args.observed_manifest_sha256,approved,read_json)
    dot=render_dot(v);files={'alignment-view.json':v,'alignment.dot':dot}
    need(len(dot)<=2*1024*1024,'E_RESOURCE','alignment diagram bound; select a smaller run')
    if args.alignment_format=='svg':
        tool=shutil.which('dot');need(tool is not None,'E_ENGINE','actual Graphviz unavailable; request DOT')
        try:p=subprocess.run([tool,'-Tsvg'],input=dot,capture_output=True,timeout=20)
        except subprocess.TimeoutExpired:raise Error('E_TIMEOUT','Graphviz alignment render timed out')
        need(p.returncode==0 and b'<svg 'in p.stdout and len(p.stdout)<=8*1024*1024,'E_ENGINE','actual alignment SVG rendering failed')
        files['alignment.svg']=p.stdout
    summary={'schema':'bind.goal-actual-view-receipt-v1','program':v['program'],'checked_ir_sha256':v['checked_ir_sha256'],'approved_goal_pin':v['approved_goal_pin'],
        'journal_sha256':v['actual_journal_sha256'],'value_status':v['value_status'],'overall_alignment_status':v['overall_alignment_status'],'value_counts':v['value_counts'],'causal_status':v['causal_status'],'causal_direction_status':v['causal_direction_status'],
        'observed_actual_event_count':len(v['actual_events']),'explicit_leaf_mapping_count':len(v['mappings']),
        'scope':'read-only visualization from exact pinned target and actual journal; no new run, no source/approval write'}
    out=flow_evidence.emit_dir(args.alignment_output,files,[{'kind':'actual_existing_journal_collection','file':str(args.observed_evidence),'manifest_sha256':args.observed_manifest_sha256}],summary)
    return {'summary':summary,'directory':out['directory'],'manifest_sha256':out['manifest_sha256']}
