"""A human overview/basic-block diagram from the same immutable flow graph."""
import json,subprocess,tempfile,shutil
from pathlib import Path
from experiments.object_view import Error,need,sha

def q(x):return json.dumps(str(x),ensure_ascii=False)
def attr(**kw):return "["+",".join(k+"="+q(v) for k,v in kw.items())+"]"
def basic_blocks(graph):
    """Human grouping of existing normal CFG nodes, not new semantics."""
    ns={x['id']:x for x in graph['nodes']};edges=graph['edges'];sel=graph['scope']['definition_id']
    need(isinstance(sel,str),'E_SCOPE','basic blocks require selected definition')
    op=sorted((v for v in ns.values() if v['kind']=='operation' and v['def_id']==sel and v['structurally_reachable']),key=lambda v:v['pc'])
    reachable={v['pc'] for v in op};lookup={v['pc']:v for v in op}
    ce=[e for e in edges if e['kind']=='control' and e['role']!='runtime_trap_or_cancel_possible' and ns[e['from']].get('def_id')==sel]
    leaders={0}
    for e in ce:
        a,b=ns[e['from']],ns[e['to']]
        if b.get('pc') in reachable and e['role']!='next':leaders.add(b['pc'])
        if a.get('pc') in reachable and e['role']!='next' and a['pc']+1 in reachable:leaders.add(a['pc']+1)
    # Unreachable holes must never fabricate a fall-through block.
    for i,n in enumerate(op):
        if i==0 or n['pc']!=op[i-1]['pc']+1:leaders.add(n['pc'])
    bypc={};blocks={};b=None
    for n in op:
        pc=n['pc']
        if pc in leaders or b is None:b='B'+str(pc);blocks[b]=[]
        blocks[b].append(n);bypc[pc]=b
    return blocks,bypc,ce

def dot_diagram(graph,overlay=None,actual_trace=None):
    ns={x['id']:x for x in graph['nodes']};edges=graph['edges']
    sel=graph['scope']['definition_id']
    title='Derived static flow • '+(sel or graph['checked'].get('scope_root_def_id') or 'checked root')
    lines=['digraph BindFlow {','graph '+attr(rankdir='TB',bgcolor='white',labelloc='t',label=title,
             fontname='Helvetica',fontsize='15',pad='0.3',nodesep='0.35',ranksep='0.45')+';',
             'node '+attr(shape='box',style='rounded,filled',color='#52647a',fillcolor='#edf5fc',
             fontname='Helvetica',fontsize='11')+';',
             'edge '+attr(color='#536b7e',fontname='Helvetica',fontsize='9',arrowsize='0.7')+';']
    def node(n,**k):lines.append(q(n)+' '+attr(**k)+';')
    def edge(a,b,**k):lines.append(q(a)+' -> '+q(b)+' '+attr(**k)+';')
    if sel:
        blocks,bypc,ce=basic_blocks(graph)
        def ports_label():
            p=ns['def:'+sel]['ports'];return ', '.join(t['id'] for t in p) or 'no parameters'
        node('entry',shape='oval',label='Entry\n'+ports_label(),fillcolor='#e3f5e8',color='#42865b')
        node('trap',shape='octagon',label='Possible runtime trap / stop\nnot predicted',fillcolor='#fff0ec',color='#b7796b')
        for b,ops in blocks.items():
            labels=[x['label'] for x in ops]
            if len(labels)>12:
                important=[x['label'] for x in ops if x['op'] not in ('load','const','const_int')]
                chosen=(important or labels)[:11];labels=chosen+['… '+str(len(ops)-len(chosen))+' IR ops not shown']
            effect=sorted({e['effect'] for e in edges if e['kind']=='effect' and e['from'] in {x['id']for x in ops}})
            label=b+' · PC '+str(ops[0]['pc'])+'–'+str(ops[-1]['pc'])+'\n'+'\n'.join(labels)
            if effect:label+='\nEffects: '+', '.join(effect)
            if ops[-1]['op']=='jump_false':label+='\nCondition not predicted'
            node(b,label=label,fillcolor='#fff3d9' if effect else '#eef5fd')
        for n in ns.values():
            if n['kind']=='return' and n['def_id']==sel:node(n['id'],shape='oval',label=n['label'],fillcolor='#e3f5e8',color='#42865b')
        drawn=set()
        for e in ce:
            a,b=ns[e['from']],ns[e['to']]
            an='entry' if a['kind']=='entry' else bypc.get(a.get('pc'))
            bn=b['id'] if b['kind']=='return' else bypc.get(b.get('pc'))
            if not an or not bn:continue
            if an==bn and e['role']=='next':continue
            key=(an,bn,e['role'],e.get('guard',{}).get('condition'))
            if key in drawn:continue
            drawn.add(key)
            role=e['role'];label={'entry':'','next':'','jump':'jump','branch_true':'true possible','branch_false':'false possible','return':'return','transaction_conflict_retry':'retry / restore checkpoint'}.get(role,role)
            if overlay and 'guard' in e and role in ('branch_true','branch_false'):
                g=e['guard'];pred=overlay['edge_annotations'].get((g['def_id'],g['pc'],g['path'],g['condition']))
                if pred:label += '\n'+pred['scope']+': '+('not reached in abstract scope' if not pred['abstract_reachable'] else pred['analysis_status'])
            if role=='match_case':label='case '+e['guard']['condition']+' possible'
            if actual_trace and 'guard' in e and role in ('branch_true','branch_false','match_case'):
                g=e['guard'];obs=actual_trace['edge_annotations'].get((g['def_id'],g['pc'],g['path'],g['condition']))
                if obs:label += '\\n'+obs['actual_status']+' ('+str(obs['count'])+')'
            color='#9c68ac' if role=='transaction_conflict_retry' else '#568b62' if role=='branch_true' else '#b27d54' if role=='branch_false' else '#536b7e'
            edge(an,bn,label=label,color=color,style='dashed' if e.get('backedge_candidate') else 'solid')
        edge('entry','trap',label='runtime error / cancellation may occur',style='dotted',color='#b7796b')
    else:
        modules=[n for n in ns.values() if n['kind']=='module']
        for index,m in enumerate(modules):
            lines.append('subgraph cluster_'+str(index)+' {')
            lines.append('label='+q(m['label'])+';color="#b7c6d4";style=rounded;')
            for e in edges:
                if e['from']==m['id'] and e['role']=='module_owns_definition':
                    v=ns[e['to']]
                    node(v['id'],label=v['label']+('\n(not in checked root)' if not v['checked_in_scope'] else ''),
                         style='rounded,filled' if v['checked_in_scope'] else 'rounded,dashed',
                         fillcolor='#fff3d9' if v.get('effect_mask') else '#edf5fc')
            lines.append('}')
        for n in ns.values():
            if n['kind']=='unknown_target':node(n['id'],label='dynamic invocation\nunknown target',style='dashed',shape='ellipse')
        agg={}
        for e in edges:
            if e['kind']!='call':continue
            a=ns[e['from']];src=a['id'] if a['kind']=='definition' else 'def:'+a['def_id']
            k=(src,e['to'],e['role']);agg[k]=agg.get(k,0)+1
        for (a,b,k),count in sorted(agg.items()):
            edge(a,b,label=k.replace('_',' ')+(f' ×{count}' if count>1 else ''),
                 style='dashed' if 'dynamic' in k or 'closure' in k else 'solid')
    lines.append('}')
    return ('\n'.join(lines)+'\n').encode()

def diagram_bytes(graph,target,overlay=None,actual_trace=None):
    dot=dot_diagram(graph,overlay,actual_trace)
    if str(target).endswith('.dot'):return dot
    need(str(target).endswith('.svg'),'E_INPUT','diagram output must be .dot or .svg')
    tool=shutil.which('dot')
    need(tool is not None,'E_ENGINE','Graphviz dot not installed; use .dot output')
    try:r=subprocess.run([tool,'-Tsvg'],input=dot,capture_output=True,timeout=20)
    except subprocess.TimeoutExpired as e:raise Error('E_TIMEOUT','actual Graphviz render timed out') from e
    need(r.returncode==0 and b'<svg ' in r.stdout and len(r.stdout)<16*1024**2,'E_ENGINE','Graphviz render failed')
    return r.stdout


def outline(graph):
    """Compact entry/selected-definition path summary. No predicted values."""
    blocks,bypc,ce=basic_blocks(graph)
    ns={n['id']:n for n in graph['nodes']}
    rows=[]
    for bid,ops in blocks.items():
        meaningful=[n['label'] for n in ops if n['op'] not in ('load','const','const_int')]
        labs=(meaningful or [n['label'] for n in ops])
        row={'block':bid,'first_pc':ops[0]['pc'],'last_pc':ops[-1]['pc'],
             'operations':labs[:8],'omitted_labels':max(0,len(labs)-8),
             'normal_paths':[],'effects':sorted({e['effect'] for e in graph['edges'] if e['kind']=='effect' and e['from'] in {x['id']for x in ops}})}
        for e in ce:
            a,b=ns[e['from']],ns[e['to']]
            if a.get('pc') not in bypc or bypc[a['pc']]!=bid:continue
            bn=b['id'] if b['kind']=='return' else bypc.get(b.get('pc'))
            if not bn or (bn==bid and e['role']=='next'):continue
            path={'to':bn,'role':e['role'],'status':e['status'],'from_pc':a['pc']}
            if 'guard'in e:path['guard']=e['guard']
            if path not in row['normal_paths']:row['normal_paths'].append(path)
        rows.append(row)
    return rows
