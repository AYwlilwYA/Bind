"""One-pass static reference index over an authenticated accepted local graph.

This is navigation/impact planning only. It never grants approval, reuses
checker verdicts, or changes the original engine, full checker, Gate or CAS.
"""
from collections import defaultdict, deque
from flat_profile import need, pin, sha, canon, at
import standard_direct_large as direct

RELATION = 'standard-affected-definitions'
MAX_TARGETS = 16
MAX_NODES = 100000
MAX_DEFINITIONS = 4096

def query(snap, req):
    direct.bn.exact(req, ('relation', 'targets'), ('max_bytes',))
    need(req['relation'] == RELATION, 'E_QUERY', 'exact dependency query')
    budget = req.get('max_bytes', 8192)
    need(type(budget) is int and 512 <= budget <= 65536, 'E_BUDGET', 'max_bytes must be 512..65536')
    targets = req['targets']
    need(type(targets) is list and 0 < len(targets) <= MAX_TARGETS, 'E_INPUT', 'one to sixteen exact selectors')
    need(not snap['source']['types'] and not snap['source']['role_scope'], 'E_SCOPE', 'ordinary static graph only')
    # Original direct-to-wire inverse and state validate the canonical source,
    # stable NodeID and PortID registry. Build all reverse edges in one walk.
    v, _ = direct.compat(snap)
    src, orig, defs, registry, _ = direct.up.state(v)
    live = registry['live']
    canonical = direct.canonical_defs(snap)
    need(len(defs) <= MAX_DEFINITIONS and len(live) <= MAX_NODES, 'E_RESOURCE', 'bounded complete dependency index')
    app = snap['relation_report']['library_lock_provenance']['app']
    prefix = app['id'] + '@' + app['version'] + '::'
    selected = []
    seeds = set()
    for target in targets:
        need(type(target) is dict and set(target) in ({'definition_id'}, {'node_id'}), 'E_INPUT', 'exact NodeID or DefID selector')
        if 'node_id' in target:
            node = target['node_id']
            need(type(node) is str, 'E_INPUT', 'exact NodeID')
            row = direct.tn.resolve(registry, node)
            f = row['definition_id']
            item = {'definition_id': f, 'node_id': node,
                    'node_sha256': sha(at(canonical[f], row['path']))}
        else:
            f = target['definition_id']
            need(type(f) is str and f in defs, 'E_REFERENCE', 'exact definition')
            item = {'definition_id': f}
        item['app_owned'] = f.startswith(prefix)
        need(item not in selected, 'E_INPUT', 'duplicate selector')
        selected.append(item)
        seeds.add(f)
    reverse = defaultdict(list)
    total_edges = 0
    # Match original standard-refs' actual reference resolution; don't scan
    # untyped dictionaries or guess a target from a display name.
    for i, row in live.items():
        if row['kind'] != 'expr':
            continue
        owner, path = direct.tn.loc(row)
        x = at(defs[owner], path)
        op = x['op']
        need(op not in ('invoke', 'closure', 'host_call'), 'E_SCOPE',
             'dynamic/closure/host edge unresolved; complete dependency index unavailable')
        if op != 'call':
            continue
        dst = direct.up.Q.target_q(orig[owner], x['target'])
        need(dst in defs, 'E_REFERENCE', 'unknown static call destination')
        order = [a['port'] for a in x['args']]
        need(len(order) == len(set(order)) and set(order) == set(defs[dst]['params']),
             'E_BIND', 'exact static call ports')
        reverse[dst].append((owner, i, path))
        total_edges += 1
    for owner, fn in defs.items():
        for _, k, x in direct.bn.walk(fn):
            need(k != 'closure_type', 'E_SCOPE', 'callable type dependency unresolved')
    # BFS terminates even with static recursion; distance is a minimum
    # caller-hop count, not a proof that a path executes.
    dist = {f: 0 for f in seeds}
    todo = deque(sorted(seeds))
    while todo:
        callee = todo.popleft()
        for caller, _, _ in reverse.get(callee, ()):
            if caller not in dist:
                dist[caller] = dist[callee] + 1
                todo.append(caller)
    edges = []
    for callee in sorted(dist):
        for caller, i, path in sorted(reverse.get(callee, ())):
            edges.append({'caller': caller, 'callee': callee, 'call_node_id': i,
                          'call_node_sha256': sha(at(canonical[caller], path))})
    # Gate roots are fixed by the original independent policy. Unreached
    # roots are NOT automatically safe: future edits can introduce edges.
    cases = snap['gate']['cases']
    candidate_cases = []
    all_cases = []
    for case in cases:
        root = case['entry']
        need(root in defs, 'E_PIN', 'exact current Gate root')
        all_cases.append(case['id'])
        if root in dist:
            candidate_cases.append(case['id'])
    e = src['entry']
    entry = e['package']+'@'+e['version']+'::'+e['def']
    out = {'ok': True, 'relation': RELATION, 'program': pin(snap),
           'scope': 'accepted_static_reverse_calls_only',
           'analysis_only': True, 'database_write': False,
           'complete_static_call_walk': True, 'all_inputs_proved': False,
           'checker_executed': False, 'approval_granted': False,
           'original_full_check_and_gate_required': True,
           'original_gate_case_count': len(all_cases),
           'potential_gate_case_ids': sorted(candidate_cases),
           'gate_cases_to_skip': [],
           'entry_statically_affected': entry in dist,
           'targets': selected,
           'affected_definitions': [
               {'definition_id': f, 'minimum_caller_hops': dist[f],
                'app_owned': f.startswith(prefix)}
               for f in sorted(dist, key=lambda x: (dist[x], x))],
           'call_sites': edges,
           'index_stats': {'definitions': len(defs), 'live_nodes': len(live),
                           'static_call_edges': total_edges,
                           'reverse_index_builds': 1}}
    need(len(canon(out))+1 <= budget, 'E_BUDGET', 'complete impact result does not fit; no partial closure')
    return out
