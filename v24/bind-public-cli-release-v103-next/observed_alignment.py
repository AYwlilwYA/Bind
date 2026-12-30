"""Independent target object -> checked-flow and actual observation alignment.

No execution semantics, no new predicate DSL. The first profile compares
exact typed observations along declared stable endpoints and ordered/indexed
relationships. Target authoring is independent from actual implementation.
Static reachability never becomes executed coverage, and a finite matched
case never becomes a proof of all behavior.
"""
from collections import defaultdict,deque
import json,hashlib
MISSING=object()

def canonical(v):
    return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')
def digest(v):return hashlib.sha256(canonical(v)).hexdigest()
def same(a,b):return a is not MISSING and b is not MISSING and canonical(a)==canonical(b)
def at(v,path):
    for k in path:
        if isinstance(v,dict) and type(k)is str and k in v:v=v[k]
        elif isinstance(v,list) and type(k)is int and 0<=k<len(v):v=v[k]
        else:return MISSING
    return v

def values(doc,channel):
    v=at(doc,channel['path'])
    if v is MISSING:return None,'missing'
    if channel['cardinality']=='one':return [v],None
    if channel['cardinality']=='sequence' and type(v)is list:return v,None
    return None,'shape'

def role_signature(v,channel):
    # Path projection and exact data equality, not a second logic language.
    if not channel['role_paths']:return []
    xs=[at(v,p) for p in channel['role_paths']]
    return None if any(x is MISSING for x in xs) else xs

def projected_role(channel,v):
    sig=role_signature(v,channel)
    if sig is None:return None
    # IDs derive from independently authored role signatures in this adapter;
    # explicitly authored target graphs may choose stable IDs themselves.
    return channel['id']+':'+digest(sig)[:20],sig

def make_target(*,target_id,revision,authority,root_def_id,interface,channels,cases,relations):
    """Construct a target *only from separately supplied independent policy*.
    This does not approve the target. The caller pins actual prior approval
    provenance; the program and its outputs are not parameters here.
    """
    role_nodes={};target_edges={};out_cases=[]
    ch={x['id']:x for x in channels};assert len(ch)==len(channels)
    assert set(authority)>={'constraint_id','policy_sha256','scope'}
    for case_id,expected in cases:
        ev={};links=[]
        for c in channels:
            seq,err=values(expected,c)
            if err:raise ValueError('approved target missing declared observation '+c['id'])
            ev[c['id']]=[]
            for i,v in enumerate(seq):
                role=projected_role(c,v)
                if role is None:raise ValueError('approved observation missing own role')
                rid,sig=role
                node={'id':rid,'role':c['role'],'channel':c['id'],'role_signature':sig,
                      'endpoint':c.get('endpoint'),'role_identity_basis':'independent observation signature'}
                if rid in role_nodes and role_nodes[rid]!=node:raise ValueError('role ID collision')
                role_nodes[rid]=node
                ev[c['id']].append({'id':c['id']+':'+str(i),'role_id':rid,'value':v,'value_sha256':digest(v)})
        for relation in relations:
            a,b=relation['from'],relation['to'];kind=relation['kind']
            aa,bb=ev[a],ev[b]
            if kind=='indexed_correspondence':
                if len(aa)!=len(bb):raise ValueError('approved indexed relation cardinalities differ')
                pairs=zip(aa,bb)
            elif kind=='same_completion':
                # Scope: one observed completed result, not physical ordering.
                pairs=[(aa[-1],bb[0])] if aa and bb else []
            elif kind=='observed_order':
                # Only meaningful where actual observation provides one genuine order.
                pairs=[(aa[0],bb[0])] if aa and bb else []
            else:raise ValueError('unknown target relation')
            for x,y in pairs:
                row={'from':x['id'],'to':y['id'],'kind':kind}
                links.append(row)
                key=(x['role_id'],y['role_id'],kind)
                target_edges[key]={'from':key[0],'to':key[1],'kind':kind}
        out_cases.append({'id':case_id,'input_sha256':digest(expected.get('args',{})),
                          'observations':ev,'edges':links})
    return {'schema':'bind.approved-flow-v1','id':target_id,'revision':revision,'authority':authority,
            'root_def_id':root_def_id,'interface':interface,'channels':channels,
            'nodes':list(role_nodes.values()),'edges':list(target_edges.values()),'cases':out_cases,
            'scope':'finite independently specified observable roles and relations; not exhaustive allowed behavior'}

def align_case(target,case_id,actual,*,approved_target_sha256,provenance,complete_channels,actual_order=None):
    """Exact observation comparison. Incomplete/mismatched scope stays unknown."""
    if digest(target)!=approved_target_sha256:
        return {'status':'unknown','reason':'independent target revision/hash changed; no approval/evidence reuse'}
    case=next(c for c in target['cases'] if c['id']==case_id)
    counts=defaultdict(int);items=[];edge_results=[];statuses={};actual_roles={}
    if digest(actual.get('args',{}))!=case['input_sha256']:
        return {'status':'unknown','reason':'observation input does not match independently specified scenario',
                'target_sha256':digest(target),'case_id':case_id,'provenance':provenance}
    role_lookup=defaultdict(list)
    for n in target['nodes']:
        role_lookup[n['channel'],canonical(n['role_signature'])].append(n['id'])
    def record(status,c,obs,got,reason,rids=()):
        ident=obs['id']
        row={'status':status,'occurrence':ident,'channel':c['id'],'endpoint':c.get('endpoint'),
             'expected_role':obs.get('role_id'),'actual_roles':list(rids),'reason':reason}
        if 'value' in obs:row['expected']=obs['value']
        if got is not MISSING:row['actual']=got
        counts[status]+=1;statuses[ident]=status;items.append(row)
    for c in target['channels']:
        # A finite independent case may intentionally leave a channel unspecified.
        # Such an observation is not an obligation, and no missing/extra result
        # may be inferred from the absence of a rule in that case.
        if c['id'] not in case['observations']:
            items.append({'status':'not_specified','channel':c['id'],'reason':'no independent assertion in this finite case'})
            continue
        seq,err=values(actual,c);expected=case['observations'][c['id']]
        complete=c['id'] in complete_channels
        if not complete:
            counts['unknown']+=1;items.append({'status':'unknown','channel':c['id'],'reason':'observation stream not proved complete; absent/extra coverage unknown'})
        if err:
            if err=='shape' and complete:counts['conflict']+=1;items.append({'status':'conflict','channel':c['id'],'reason':'wrong observation cardinality/shape'})
            for x in expected:record('missing' if complete and err=='missing' else 'unknown',c,x,MISSING,'complete observation absent' if complete and err=='missing' else 'observation unavailable or wrong shape')
            continue
        if c.get('match_by')=='role':
            # Open event channels can have other observations. Never shift
            # positions across distinct event roles, and never guess between
            # repeated same-role observations without a stable occurrence ID.
            got_by_role=defaultdict(list);used=set()
            for i,v in enumerate(seq):
                sig=role_signature(v,c)
                if sig is not None:got_by_role[canonical(sig)].append((i,v))
            for x in expected:
                sig=role_signature(x['value'],c);key=canonical(sig)
                candidates=got_by_role.get(key,[])
                if not candidates:
                    record('missing' if complete else 'unknown',c,x,MISSING,'required semantic event role absent')
                elif len(candidates)!=1:
                    used.update(i for i,_ in candidates)
                    record('unknown',c,x,MISSING,'multiple actual observations share role; need stable occurrence identity')
                else:
                    i,v=candidates[0];used.add(i);roles=role_lookup.get((c['id'],key),[])
                    if len(roles)!=1:record('unknown',c,x,v,'ambiguous role',roles)
                    elif not same(v,x['value']):record('conflict',c,x,v,'observed event role has conflicting value',roles)
                    else:record('observed_match',c,x,v,'required event matched by its role identity (not ordinal)',roles)
            for i,v in enumerate(seq):
                if i in used:continue
                sig=role_signature(v,c);roles=role_lookup.get((c['id'],canonical(sig)),[]) if sig is not None else []
                st='observed_extra_allowed' if c.get('open_channel') is True else 'extra' if complete else 'unknown'
                record(st,c,{'id':c['id']+':extra:'+str(i)},v,'additional observation in open channel' if st=='observed_extra_allowed' else 'unexpected occurrence',roles)
            continue
        for i in range(max(len(seq),len(expected))):
            if i>=len(expected):
                x={'id':c['id']+':'+str(i)}
                sig=role_signature(seq[i],c);roles=role_lookup.get((c['id'],canonical(sig)),[]) if sig is not None else []
                record('extra' if complete else 'unknown',c,x,seq[i],'unexpected observed occurrence in complete scenario' if complete else 'incomplete stream cannot establish extra occurrence',roles);continue
            x=expected[i]
            if i>=len(seq):
                record('missing' if complete else 'unknown',c,x,MISSING,'expected occurrence absent' if complete else 'observation incomplete');continue
            v=seq[i];sig=role_signature(v,c);roles=role_lookup.get((c['id'],canonical(sig)),[]) if sig is not None else []
            if len(roles)==1:actual_roles[x['id']]=roles[0]
            if not same(v,x['value']):
                record('conflict',c,x,v,'observed value contradicts independent requirement',roles)
            elif len(roles)!=1 or roles[0]!=x['role_id']:
                record('unknown',c,x,v,'role mapping ambiguous or absent despite equal value',roles)
            else:
                record('observed_match',c,x,v,'exact typed observation matches approved finite scenario',roles)
    for e in case['edges']:
        aa=statuses.get(e['from'],'unknown');bb=statuses.get(e['to'],'unknown')
        if 'conflict' in (aa,bb) or 'extra' in (aa,bb):s='conflict';why='endpoint observation conflicts'
        elif 'missing' in (aa,bb):s='missing';why='required endpoint unobserved in complete stream'
        elif aa!='observed_match' or bb!='observed_match':s='unknown';why='incomplete endpoint evidence'
        elif e['kind']=='observed_order':
            # Order is never inferred from timestamps across streams.
            order=actual_order or {}
            x=order.get(e['from']);y=order.get(e['to'])
            if not x or not y or x.get('stream')!=y.get('stream') or type(x.get('seq'))is not int or type(y.get('seq'))is not int:s='unknown';why='no shared actual causal order evidence'
            else:s='observed_match' if x['seq']<y['seq'] else 'conflict';why='actual ordered stream'
        elif e['kind'] in ('indexed_correspondence','same_completion'):s='observed_match';why='matched indexed/same-completion observation; not execution order proof'
        else:s='unknown';why='causal or unsupported relationship needs separately pinned actual occurrence evidence'
        edge_results.append({**e,'status':s,'reason':why})
    bad=any(counts[k] for k in ('conflict','missing','extra')) or any(e['status'] in ('conflict','missing') for e in edge_results)
    unknown=counts['unknown'] or any(e['status']=='unknown' for e in edge_results)
    return {'status':'conflict' if bad else 'unknown' if unknown else 'observed_match',
            'target_sha256':digest(target),'case_id':case_id,'counts':dict(counts),
            'scope':'finite scenario observations; never universal behavior proof',
            'provenance':provenance,'items':items,'edges':edge_results}

def paths(graph,starts,ends,kind='control'):
    adj=defaultdict(list)
    for e in graph['edges']:
        if e['kind']==kind and e.get('status')!='proven_unreachable':adj[e['from']].append(e['to'])
    todo=deque((x,[]) for x in starts);seen=set()
    while todo:
        v,prev=todo.popleft()
        if v in seen:continue
        seen.add(v);new=prev+[v]
        if v in ends:return new
        for w in adj[v]:todo.append((w,new))
    return None

def align_structure(target,flow,*,approved_target_sha256,program,checked_sha256):
    """Use actual checked flow generator output; do not infer business roles
    from names. Exact stable endpoint anchors, possible paths only.
    """
    if digest(target)!=approved_target_sha256:
        return {'status':'unknown','reason':'independent target revision/hash changed'}
    if not flow or flow.get('schema')!='bind.flow-evidence-v1':
        return {'status':'unknown','reason':'no exact checked flow evidence'}
    if flow.get('program')!=program or flow.get('checked',{}).get('checked_ir_sha256')!=checked_sha256:
        return {'status':'unknown','reason':'checked flow evidence belongs to another Program/IR'}
    nodes=flow['nodes'];root=target['root_def_id'];matches={}
    scope_roots=[n for n in nodes if n.get('def_id')==root and n.get('kind')=='definition' and n.get('checked_in_scope')]
    interface_status={'status':'unknown','reason':'no exact checked root/independent interface'}
    if len(scope_roots)==1 and isinstance(target.get('interface'),dict):
        rootdef=scope_roots[0];expected=target['interface']
        actual={'params':{p['id']:p['type'] for p in rootdef.get('ports',[])},'returns':rootdef.get('returns')}
        compatible=same(actual['params'],expected.get('params')) and same(actual['returns'],expected.get('returns'))
        ceil=target.get('authority',{}).get('effect_ceiling');mask=rootdef.get('effect_mask')
        effect_ok=type(ceil)is int and type(mask)is int and mask&~ceil==0
        interface_status={'status':'matched_observed_interface' if compatible and effect_ok else 'conflict' if not compatible or (type(ceil)is int and type(mask)is int and not effect_ok) else 'unknown',
                          'actual':actual,'expected':expected,'effect_mask':mask,'effect_ceiling':ceil,
                          'scope':'checked root declared ports/results/effect only; not role semantics or authority'}

    for c in target['channels']:
        e=c.get('endpoint');status='unknown';ids=[];why='external/ledger observation has no exact checked-graph endpoint'
        if e:
            chosen=[n for n in nodes if n.get('def_id')==e['def_id'] and n.get('kind')==e['kind']]
            if e['kind']=='input_port':chosen=[n for n in chosen if n.get('port_id',n.get('role'))==e['port_id']]
            if e['kind']=='return' and 'exit' in e:chosen=[n for n in chosen if n.get('exit',n.get('role','value')) in (e['exit'],'return')]
            ids=[n['id'] for n in chosen]
            status='bound_endpoint' if len(ids)==1 else 'unknown'
            why='exact stable definition and port/boundary; no role equivalence inferred' if len(ids)==1 else 'missing or ambiguous projection; cannot assert absence without exact coverage'
        matches[c['id']]={'status':status,'actual_nodes':ids,'reason':why}
    rolemap=[{'target_role_id':n['id'],'mapping':matches.get(n.get('channel'),{'status':'unknown','actual_nodes':[],'reason':'logical/obligation role has no observed implementation anchor'}),
              'internal_behavior_alignment':'unknown without actual role witness or independent precise binding'} for n in target['nodes']]
    entry=[n['id'] for n in nodes if n.get('def_id')==root and n.get('kind')=='entry']
    returns=[n['id'] for n in nodes if n.get('def_id')==root and n.get('kind')=='return']
    route=paths(flow,entry,set(returns),'control') if entry and returns else None
    return {'status':'conflict' if interface_status['status']=='conflict' else 'partial' if any(m['status']=='bound_endpoint' for m in matches.values()) else 'unknown',
            'root_interface':interface_status,
            'target_sha256':approved_target_sha256,'flow_sha256':digest(flow),'program':program,'checked_ir_sha256':checked_sha256,
            'endpoint_bindings':matches,'role_mappings':rolemap,
            'possible_root_control_route':route,'route_scope':'static possible only, not actual execution or requirement proof',
            'unmapped_internal_nodes_are_not_extra_business_roles':True}

def align_branch_trace(flow,trace,*,program,checked_sha256,trace_binding):
    """Verify actual recorded branch observations against exact checked CFG.
    Does not claim observed paths were required by goal or that unobserved
    branches are impossible.
    """
    if not flow or flow.get('program')!=program or flow.get('checked',{}).get('checked_ir_sha256')!=checked_sha256 or trace_binding.get('program')!=program or trace_binding.get('checked_ir_sha256')!=checked_sha256:
        return {'status':'unknown','reason':'flow/trace pin mismatch'}
    bysite={(n.get('def_id'),n.get('pc')):n for n in flow['nodes'] if n.get('kind')=='operation'}
    outgoing=defaultdict(set)
    for e in flow['edges']:
        if e['kind']=='control' and e.get('role') in ('branch_true','branch_false'):
            outgoing[e['from'],e['role']].add(e['to'])
    good=0;bad=[];unknown=[]
    for row in trace:
        if row.get('kind')!='branch':continue
        d=row.get('definition',row.get('def_id'));node=bysite.get((d,row.get('pc')))
        succ=bysite.get((d,row.get('successor_pc')));condition=row.get('condition')
        if node is None or succ is None or type(condition)is not bool or (type(program.get('revision'))is int and row.get('program_revision')!=program['revision']):unknown.append(row);continue
        if row.get('path')!=node.get('path'):bad.append(row);continue
        if succ['id'] in outgoing[node['id'],'branch_true' if condition else 'branch_false']:good+=1
        else:bad.append(row)
    return {'status':'conflict' if bad else 'partial','program':program,'checked_ir_sha256':checked_sha256,'flow_sha256':digest(flow),'trace_binding':trace_binding,'matched_actual_branches':good,'conflicts':bad,'unknown':unknown,
            'scope':'actual branch events checked against same graph; no inference of goal role or unobserved path feasibility'}


def decoded_outline(o):
    """Decode only *complete* typed subvalue. A truncated sibling does not
    poison this subtree, but no complete ancestor may be synthesized."""
    if not isinstance(o,dict) or o.get('omitted') or o.get('inspection_only'):return MISSING
    k=o.get('kind')
    if k in ('i64','bool','text','unit'):
        v=o.get('value',MISSING)
        valid=(k=='i64' and type(v)is int and -(1<<63)<=v<(1<<63) or
               k=='bool' and type(v)is bool or k=='text' and type(v)is str or k=='unit' and v is None)
        return v if valid else MISSING
    if k=='record':
        f=o.get('fields')
        if o.get('complete') is not True or type(f)is not dict or type(o.get('field_count'))is not int or len(f)!=o['field_count']:return MISSING
        values={k:decoded_outline(v) for k,v in f.items()}
        return values if all(v is not MISSING for v in values.values()) else MISSING
    if k=='list':
        a=o.get('prefix')
        if o.get('complete') is not True or type(a)is not list or type(o.get('length'))is not int or len(a)!=o['length']:return MISSING
        values=[decoded_outline(v) for v in a]
        return values if all(v is not MISSING for v in values) else MISSING
    # Fixed-width inspection values and references cannot be reinterpreted
    # as ordinary integers/authority by this legacy observation adapter.
    return MISSING

def outline_matches(o,expected,path=()):
    """All exact complete matching subtrees, never choose an ambiguous match."""
    result=[]
    v=decoded_outline(o)
    if v is not MISSING and same(v,expected):result.append(list(path))
    if isinstance(o,dict) and o.get('kind')=='record' and isinstance(o.get('fields'),dict):
        for k,x in o['fields'].items():result.extend(outline_matches(x,expected,path+(k,)))
    if isinstance(o,dict) and o.get('kind')=='list' and isinstance(o.get('prefix'),list):
        for i,x in enumerate(o['prefix']):result.extend(outline_matches(x,expected,path+(i,)))
    return result

def align_call_observations(target,case_id,actual,flow,trace,*,
                            approved_target_sha256,program,checked_sha256,trace_binding,
                            input_channel,output_channel):
    """Locate observed indexed target occurrences inside real direct child
    activations by exact values, stable checked callsite and context. Does
    not assume a business role from a DefID's spelling. Missing trace suffix
    remains unknown; no shifting across unverified gaps.
    """
    def unknown(why):
        return {'status':'unknown','reason':why,'scope':'no internal goal mapping asserted'}
    if digest(target)!=approved_target_sha256:return unknown('independent target pin changed')
    if flow.get('program')!=program or flow.get('checked',{}).get('checked_ir_sha256')!=checked_sha256:
        return unknown('actual flow pin differs')
    if trace_binding.get('program')!=program or trace_binding.get('checked_ir_sha256')!=checked_sha256:
        return unknown('actual trace pin differs')
    if trace_binding.get('input_sha256')!=digest(actual.get('args',{})) or trace_binding.get('result_sha256')!=digest(actual.get('result')):
        return unknown('trace actual input/result does not bind supplied observation')
    if trace.get('schema')!='bind.actual-flow-trace-v1' or trace.get('scope')!='interpreted_actual_dispatch' or trace.get('program',{}).get('checked_ir_sha256')!=checked_sha256:
        return unknown('no supported genuine actual dispatch trace with exact checked hash')
    if type(program.get('revision')) is int and trace.get('program_revision')!=program['revision']:
        return unknown('trace runtime revision differs')
    if trace.get('program_identity_mismatches')!=0 or trace.get('projection_failures')!=0:
        return unknown('trace includes identity mismatches or unlocated projection gaps')
    events=trace.get('events',[])
    if [r.get('seq') for r in events]!=list(range(1,len(events)+1)):
        return unknown('retained events are not a trustworthy complete prefix')
    root=target['root_def_id'];roots=[r for r in events if r.get('kind')=='activation' and r.get('definition')==root and r.get('parent_context') is None]
    if len(roots)!=1:return unknown('ambiguous actual root activation')
    root_context=roots[0]['context']
    c={x['id']:x for x in target['channels']}
    case=next(x for x in target['cases'] if x['id']==case_id)
    if digest(actual.get('args',{}))!=case['input_sha256']:return unknown('input outside approved scenario')
    inputs,err=values(actual,c[input_channel]);outputs,err2=values(actual,c[output_channel])
    if err or err2 or len(inputs)!=len(outputs):return unknown('actual indexed correspondence unavailable')
    links={x['from']:x['to'] for x in case['edges'] if x['kind']=='indexed_correspondence'}
    expin=case['observations'][input_channel];expout=case['observations'][output_channel]
    if len(expin)!=len(inputs) or len(expout)!=len(outputs) or any(links.get(x['id'])!=y['id'] for x,y in zip(expin,expout)):
        return unknown('case does not provide one exact indexed pairing for these channels')
    by_node={n['id']:n for n in flow['nodes']}
    # Real checked direct-call edges, not names or textual similarity.
    callsites={}
    for e in flow['edges']:
        if e['kind']=='call' and e.get('role')=='direct_call':
            x,y=by_node.get(e['from'],{}),by_node.get(e['to'],{})
            if x.get('def_id')==root and y.get('kind')=='definition':
                callsites[(x.get('pc'),y['def_id'])]=(e,x)
    groups=defaultdict(list);returns={};contexts={};branches=[]
    for row in events:
        if row.get('kind')=='activation':
            ctx=row.get('context')
            if ctx in contexts:return unknown('duplicate actual activation identity')
            contexts[ctx]=row
            site=row.get('callsite',{});key=(site.get('pc'),row.get('definition'))
            if row.get('parent_context')==root_context and site.get('definition')==root and key in callsites:
                e,node=callsites[key]
                if site.get('path')!=node.get('path'):return unknown('runtime callsite path differs from pinned checked operation')
                groups[key].append(row)
        elif row.get('kind')=='return':
            ctx=row.get('context')
            if ctx in returns:return unknown('duplicate actual return identity')
            returns[ctx]=row
        elif row.get('kind')=='branch':branches.append(row)
    candidates=[]
    for key,group in groups.items():
        if len(group)>len(inputs):continue
        mapped=[];consistent=True
        for i,row in enumerate(group):
            ret=returns.get(row['context'])
            if ret is None:
                # Incomplete suffix, not a failed relation.
                if i!=len(group)-1:consistent=False
                break
            if ret.get('parent_context')!=root_context or ret.get('definition')!=row.get('definition') or ret['seq']<=row['seq']:
                consistent=False;break
            matches=[]
            for port,v in row.get('inputs',{}).items():
                for path in outline_matches(v,inputs[i]):matches.append((port,path))
            rpaths=outline_matches(ret.get('value'),outputs[i])
            if len(matches)!=1 or len(rpaths)!=1:
                # Can't safely align a positional series beyond ambiguous or
                # omitted sub-observation; keep only proven observed prefix.
                break
            port,ipath=matches[0]
            # Require the matched input port is an actual checked call edge.
            node=callsites[key][1]
            if not any(e['kind']=='data' and e['from']==node['id'] and e.get('port_id')==port and e.get('target_def_id')==row['definition'] for e in flow['edges']):
                consistent=False;break
            descendants={row['context']}
            for event in events:
                if event.get('kind')=='activation' and event.get('parent_context') in descendants and row['seq']<event['seq']<ret['seq']:
                    descendants.add(event['context'])
            b=[{'def_id':e['definition'],'pc':e['pc'],'path':e['path'],'condition':e['condition'],
                'successor_pc':e['successor_pc'],'context':e['context'],'seq':e['seq']}
               for e in branches if e['context'] in descendants and row['seq']<e['seq']<ret['seq']]
            mapped.append({'index':i,'target_input_occurrence':expin[i]['id'],'target_output_occurrence':expout[i]['id'],
                'input_role_id':expin[i]['role_id'],'expected_output_role_id':expout[i]['role_id'],
                'actual_input':inputs[i],'actual_output':outputs[i],'target_expected_output':expout[i]['value'],
                'status':'observed_match' if same(outputs[i],expout[i]['value']) else 'conflict',
                'implementation':{'stable_def_id':row['definition'],'callsite':node['id'],'callsite_path':node.get('path'),
                    'input_port_id':port,'input_subpath':ipath,'return_subpath':rpaths[0],
                    'activation_context':row['context'],'parent_context':root_context,
                    'activation_seq':row['seq'],'return_seq':ret['seq'],'branches':b}})
        if consistent and mapped:candidates.append((key,mapped,len(group)))
    if len(candidates)!=1:return unknown('no unique checked direct-call occurrence correspondence from actual complete subvalues')
    key,mapped,n=candidates[0]
    return {'status':'conflict' if any(m['status']=='conflict' for m in mapped) else 'partial' if len(mapped)!=len(inputs) else 'observed_match',
            'target_sha256':approved_target_sha256,'program':program,'checked_ir_sha256':checked_sha256,
            'target_case_id':case_id,'matched_callsite':{'pc':key[0],'definition':key[1]},
            'mapped_occurrences':len(mapped),'total_target_occurrences':len(inputs),'unknown_occurrences':len(inputs)-len(mapped),
            'trace_event_stream_complete':trace.get('event_stream_complete'),'trace_omitted_events':trace.get('omitted_events'),'trace_binding':trace_binding,
            'matches':mapped,'scope':'observed unique matching indexed prefix with exact input/returned subvalues, stable direct callsite and actual context; identical repeated values use ordered observation correspondence, not a distinct semantic identity proof; no universal role or branch proof'}


def overlay_branch_prediction(flow,analysis,*,program,checked_sha256,actual_args=None,entry=None,trace=None,trace_binding=None):
    """Attach the static group's existing actual abstract-domain evidence to
    its exact CFG nodes. Explicit assumptions are never applied to a different
    activation by looking at a similar request label.
    """
    def unknown(why):return {'status':'unknown','reason':why}
    if flow.get('program')!=program or flow.get('checked',{}).get('checked_ir_sha256')!=checked_sha256 or analysis.get('program')!=program or analysis.get('checked_ir_sha256')!=checked_sha256:
        return unknown('branch analysis/flow pin mismatch')
    scope=analysis.get('scope');assumptions=analysis.get('assumptions',{})
    if scope=='explicit_input_assumptions':
        if actual_args is None or assumptions.get('entry')!=entry or assumptions.get('args_sha256')!=digest(actual_args) or not same(assumptions.get('args'),actual_args):
            return unknown('explicit branch assumptions do not match exact activation input')
    elif scope!='declared_parameter_domain':return unknown('unsupported branch analysis scope')
    bysite={(n.get('def_id'),n.get('pc')):n for n in flow['nodes'] if n.get('kind')=='operation'}
    edges={(e['from'],e['to'],e.get('role')) for e in flow['edges'] if e['kind']=='control'}
    predicted={};issues=[]
    for r in analysis.get('branches',[]):
        key=(r['def_id'],r['pc']);node=bysite.get(key)
        if node is None or node.get('path')!=r.get('path'):
            issues.append({'site':key,'reason':'missing exact checked branch locator'});continue
        pair={}
        for polarity,name in ((True,'true_edge'),(False,'false_edge')):
            v=r[name];dest=bysite.get((key[0],v['target_pc']))
            if dest is None or (node['id'],dest['id'],'branch_true' if polarity else 'branch_false') not in edges:
                issues.append({'site':key,'reason':'predicted successor differs from checked graph'});continue
            pair['true' if polarity else 'false']=v
        if len(pair)==2:predicted[key]={'op_id':node['id'],'def_id':key[0],'pc':key[1],'path':r['path'],
                                       'condition':r.get('condition'),'edges':pair,'scope':scope,'actual':[]}
    contradictions=[];observed=0
    if trace is not None:
        if not isinstance(trace_binding,dict) or trace_binding.get('program')!=program or trace_binding.get('checked_ir_sha256')!=checked_sha256 or trace_binding.get('entry')!=entry or trace_binding.get('input_sha256')!=digest(actual_args):
            return unknown('actual trace input/entry/checked pin differs')
        if trace.get('schema')!='bind.actual-flow-trace-v1' or trace.get('scope')!='interpreted_actual_dispatch' or trace.get('program_identity_mismatches')!=0:
            return unknown('trace not exact actual interpreted dispatch')
        for b in trace.get('events',[]):
            if b.get('kind')!='branch':continue
            key=(b['definition'],b['pc']);r=predicted.get(key)
            if r is None:continue
            if b.get('path')!=r['path'] or type(b.get('condition'))is not bool:
                contradictions.append({'site':key,'reason':'actual branch locator malformed'});continue
            edge=r['edges']['true' if b['condition'] else 'false'];other=r['edges']['false' if b['condition'] else 'true']
            r['actual'].append({'seq':b['seq'],'context':b['context'],'condition':b['condition'],'successor_pc':b['successor_pc']})
            if b['successor_pc']!=edge['target_pc'] or edge['status']=='impossible' or other['status']=='proven':
                contradictions.append({'site':key,'reason':'actual branch contradicts static conditional direction','prediction':edge,'observation':b})
            else:observed+=1
    return {'status':'conflict' if issues or contradictions else 'partial',
            'analysis_sha256':digest(analysis),'scope':scope,'program':program,'checked_ir_sha256':checked_sha256,
            'assumptions_sha256':digest(assumptions),'entry':entry,
            'predictions':list(predicted.values()),'issues':issues,'actual_observations_aligned':observed,
            'prediction_conflicts':contradictions,'trace_binding':trace_binding if trace is not None else None,
            'note':'proven/impossible only conditional on reaching site within exact assumptions; possible/unknown are not actual outcomes'}
