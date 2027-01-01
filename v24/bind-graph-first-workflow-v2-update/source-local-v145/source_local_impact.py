"""Bounded read-only observed impact of one ordinary current graph edit.

Existing Gate rules, separately supplied references, and exploration are
distinct. No approval, commit, or arbitrary host/effect execution.
"""
import itertools
import json
import math
import subprocess
import tempfile
from pathlib import Path
from flat_profile import canon, sha, need
import standard_direct_large as direct

MAX_CASES = 16
MAX_GATE_CASES = 24
MAX_IR_BYTES = 8 * 1024 * 1024
MAX_PROBE_BYTES = 4096

def plan_cases(doc, names):
    if doc is None:
        doc = {}
    need(type(doc) is dict and set(doc) <= {'cases', 'domain'},
         'E_INPUT', 'impact input accepts only explicit cases and/or domain')
    cases = doc.get('cases', [])
    domain = doc.get('domain')
    need(type(cases) is list and len(cases) <= MAX_CASES,
         'E_RESOURCE', 'at most 16 explicit impact cases')
    out = []
    seen = set()
    for c in cases:
        need(type(c) is dict and set(c) in ({'args'}, {'args', 'expected', 'reference'})
             and type(c['args']) is dict and set(c['args']) == set(names),
             'E_INPUT', 'exact input port names; separately sourced expected needs reference')
        if 'expected' in c:
            need(type(c['reference']) is str and 0 < len(c['reference']) <= 256,
                 'E_INPUT', 'name independent expected source')
        h = sha(c['args'])
        need(len(canon(c)) <= MAX_PROBE_BYTES and h not in seen,
             'E_INPUT', 'bounded, distinct probe inputs')
        seen.add(h)
        out.append({**c, 'selection': 'explicit'})
    if domain is not None:
        need(type(domain) is dict and set(domain) == set(names),
             'E_INPUT', 'explicit ranges for every checked i64 port')
        values = []
        for n in names:
            d = domain[n]
            need(type(d) is dict and set(d) == {'min', 'max'}
                 and type(d['min']) is type(d['max']) is int
                 and -(2**63) <= d['min'] <= d['max'] < 2**63,
                 'E_INPUT', 'explicit inclusive i64 range')
            values.append(sorted({d['min'], (d['min'] + d['max']) // 2, d['max']}))
        need(math.prod(map(len, values)) <= MAX_CASES,
             'E_RESOURCE', 'range edge/midpoint product exceeds 16; narrow the domain or supply cases')
        for row in itertools.product(*values):
            args = dict(zip(names, row))
            h = sha(args)
            if h not in seen:
                seen.add(h)
                out.append({'args': args, 'selection': 'explicit_domain_edge_midpoint'})
    need(len(out) <= MAX_CASES,
         'E_RESOURCE', 'at most 16 unique impact inputs')
    return out

def ir_call(engine, command, path, h, rev, args=None):
    engine.verify_pins()
    cmd = [str(engine.core), command, str(path),
           '--expect-ir-sha', h, '--revision', str(rev)]
    if args is not None:
        cmd += ['--args', canon(args).decode(), '--budget', '15000000']
    z = subprocess.run(cmd, capture_output=True, timeout=30)
    engine.verify_pins()
    need(len(z.stdout) <= MAX_IR_BYTES, 'E_RESOURCE', 'bounded actual IR receipt')
    x = json.loads(z.stdout)
    need(type(x) is dict and type(x.get('ok')) is bool and (z.returncode == 0) == x['ok'],
         'E_ENGINE', 'actual IR status receipt differs')
    if x['ok']:
        need(x.get('checked_ir_sha256') == h and x.get('revision') == rev,
             'E_PIN', 'actual IR revision/digest differs')
    return x

def pure_receipt(x, h, rev, entry):
    need(x.get('independent_transport_verified') is True
         and x.get('checked_ir_sha256') == h and x.get('revision') == rev
         and x.get('entry') == entry
         and x.get('effect_mask') == 0 and x.get('requires_atomic') is False
         and x.get('may_pause') is False,
         'E_PIN', 'actual independent checked pure root receipt differs')

def prepare_observation(engine, src, rev, expected, path, entry):
    transport = engine.lower(src)
    t = engine.call(transport, rev, 'translate')
    ir = t['ir']
    h = sha(ir)
    need(t.get('independent_transport_verified') is True
         and h == t['checked_ir_sha256'] == expected
         and t.get('entry') == entry and t.get('revision') == rev
         and t.get('source_sha256') == sha(transport),
         'E_PIN', 'actual translated pure IR differs from exact checked revision')
    need(type(ir.get('schema')) is int and ir['schema'] in (1,4,5), 'E_SCOPE', 'exact admitted pure IR schema')
    fields={'entry','functions','imports','schema'}
    if ir['schema']==5:fields|={'constraints','atomic_regions','source_schema'}
    need(set(ir)==fields and (ir['schema']!=5 or
         (ir['constraints']==[] and ir['atomic_regions']==[] and type(ir['source_schema']) is int and ir['source_schema'] in (1,2)))
         and isinstance(ir.get('functions'),list) and ir['imports']==[]
         and all(type(f['effect_mask']) is int and f['effect_mask']==0 and f['requires_atomic'] is False and f['may_pause'] is False for f in ir['functions']),
         'E_SCOPE','exact pure IR wire fields and effect-free no-pause functions')
    raw = canon(ir)
    need(len(raw) <= MAX_IR_BYTES, 'E_RESOURCE', 'bounded checked IR bytes')
    path.write_bytes(raw)
    c = ir_call(engine, 'check-ir', path, h, rev)
    need(c['ok'] and c.get('checked_ir_raw_sha256') == h,
         'E_PIN', 'actual separate IR checker rejected exact transport')
    pure_receipt(c, h, rev, entry)
    return transport, path, h, rev

def observed(engine, t, args, entry):
    s, p, h, r = t
    try:
        x = engine.call(s, r, 'run', args=args, require_ok=False)
        y = ir_call(engine, 'run-ir', p, h, r, args)
    except subprocess.TimeoutExpired:
        return {'status': 'UNKNOWN', 'reason': 'bounded IR probe timeout'}
    except Exception as e:
        if getattr(e, 'code', None) == 'E_TIMEOUT':
            return {'status': 'UNKNOWN', 'reason': 'bounded source probe timeout'}
        raise
    if not x['ok'] or not y['ok']:
        return {'status': 'UNKNOWN', 'source_code': x.get('code'), 'ir_code': y.get('code')}
    pure_receipt(x, h, r, entry)
    pure_receipt(y, h, r, entry)
    need(x.get('source_sha256') == sha(s)
         and canon(x['value']) == canon(y['value'])
         and x['steps'] == y['steps'],
         'E_EVIDENCE', 'actual ordinary source/independent IR output diverged')
    if len(canon(x['value'])) > MAX_PROBE_BYTES:
        return {'status': 'UNKNOWN', 'reason': 'actual result exceeds bounded report size'}
    return {'status': 'OBSERVED', 'value': x['value'], 'steps': x['steps'],
            'checked_ir_sha256': h}

def impact(snap, profile, req, doc):
    need(type(req) is dict and req.get('op') in
         ('standard_replace_leaf_v1', 'standard_replace_operator_v1'),
         'E_SCOPE', 'one exact ordinary graph leaf or operator preview')
    need(doc is None or type(doc) is dict, 'E_INPUT', 'impact cases document must be object')
    policy = profile.policy
    eng = profile.engine
    old = snap['source']
    rev = snap['revision']
    ck = snap['gate']['checked']
    entry = ck['entry']
    ports = ck['ports']
    names = [p['id'] for p in ports]
    need(len(names) == len(set(names)) and all(type(n) is str for n in names),
         'E_PIN', 'checked root port identities')
    if doc and doc.get('domain') is not None:
        need(all(p['type'] == 'i64' for p in ports), 'E_SCOPE',
             'generated edge/midpoint probes require checked i64 ports')
    probes = plan_cases(doc, names)
    b, prepared, rep = profile.plan(snap, req)
    profile.require_ready(rep, rep['preview_token'])
    need(rep['candidate_source_sha256'] == sha(b)
         and prepared['source_sha256'] == sha(b),
         'E_PIN', 'exact candidate preview source')
    nid = req['node_id']
    reg = snap['relation_report']['identity_registry']['live']
    row = reg[nid]
    path = row['path']
    owner = row['definition_id']
    need(rep['identity_registry']['live'].get(nid) == row,
         'E_PIN', 'edited stable node identity differs')
    parents = [(k, v) for k, v in reg.items()
               if v['definition_id'] == owner and len(v['path']) < len(path)
               and path[:len(v['path'])] == v['path']]
    parent = max(parents, key=lambda z: len(z[1]['path'])) if parents else None
    new_snap = {'source': b, 'relation_report': {'identity_registry': rep['identity_registry']}}
    anchor = {'node_id': nid, 'definition_id': owner, 'path': path,
              'old_value': direct.canon_node(snap, nid),
              'candidate_value': direct.canon_node(new_snap, nid),
              'static_parent_node_id': parent[0] if parent else None,
              'static_parent_path': parent[1]['path'] if parent else None,
              'static_only': True}
    need(len(canon(anchor)) <= 8192, 'E_RESOURCE', 'bounded selected node report')
    approved = policy.doc['cases']
    if len(approved) > MAX_GATE_CASES:
        gate = {'status': 'UNKNOWN_GATE_NOT_REPLAYED', 'reason': 'approved case count exceeds impact replay limit',
                'approved_case_count': len(approved), 'replay_limit': MAX_GATE_CASES,
                'not_all_inputs_proved': True}
    else:
        try:
            receipt, _ = profile.validate(snap, b, prepared, rep)
            gate = {'status': 'ALL_EXISTING_APPROVED_CASES_TESTED_PASS',
                    'tested_cases': len(receipt['cases']),
                    'case_ids': [c['id'] for c in receipt['cases']],
                    'not_all_inputs_proved': True}
        except Exception as e:
            if getattr(e, 'code', None) == 'E_TIMEOUT':
                gate = {'status': 'UNKNOWN_GATE_NOT_REPLAYED', 'reason': 'original Gate execution timeout',
                        'not_all_inputs_proved': True}
            elif getattr(e, 'code', None) == 'E_VALIDATOR':
                z = e.evidence
                need(z['candidate_source_sha256'] == sha(eng.lower(b)), 'E_PIN', 'original Gate conflict transport differs')
                gate = {'status': 'EXISTING_INDEPENDENT_RULE_CONFLICT', 'code': 'E_VALIDATOR',
                        'case': z['case'], 'expected': z['expected'], 'actual': z['actual'],
                        'not_all_inputs_proved': True}
            else:
                raise
    results = []
    if probes:
        with tempfile.TemporaryDirectory(prefix='bind-readonly-impact-') as td:
            p = Path(td)
            o = prepare_observation(eng, old, rev, ck['checked_ir_sha256'], p / 'base.json', entry)
            n = prepare_observation(eng, b, rev + 1, prepared['check']['checked_ir_sha256'], p / 'candidate.json', entry)
            for probe in probes:
                a = probe['args']
                x = observed(eng, o, a, entry)
                y = observed(eng, n, a, entry)
                both = x['status'] == y['status'] == 'OBSERVED'
                same = canon(x.get('value')) == canon(y.get('value')) if both else None
                exact = [c['id'] for c in approved if c['entry'] == entry and canon(c['args']) == canon(a)]
                v = {'args': a, 'selection': probe['selection'],
                     'existing_exact_rule_ids': exact,
                     'exact_input_coverage': 'EXISTS' if exact else 'NOT_IN_EXISTING_APPROVED_ROOT_CASES',
                     'base': x, 'candidate': y,
                     'observed_change': 'UNKNOWN' if not both else 'NO_CHANGE_AT_THIS_INPUT' if same else 'CHANGED_AT_THIS_INPUT',
                     'business_truth': 'UNKNOWN_NO_INDEPENDENT_EXPECTED'}
                if 'expected' in probe:
                    v.update(independent_supplied_expected=probe['expected'],
                             reference=probe['reference'],
                             reference_provenance='caller_asserted_not_tool_verified',
                             business_truth='UNKNOWN' if not both else
                             'MATCHES_SUPPLIED_REFERENCE' if canon(y['value']) == canon(probe['expected']) else 'CONFLICTS_WITH_SUPPLIED_REFERENCE',
                             base_matches_supplied_reference=canon(x['value']) == canon(probe['expected']) if both else None)
                if both and not same and not exact:
                    v['suggested_case'] = {'entry': entry, 'args': a, 'expected': probe.get('expected'),
                                           'approval': 'requires independent decision; no policy change'}
                results.append(v)
    return {'ok': True, 'schema': 'bind.source-local-impact-v1', 'program': rep['program'],
            'preview_token': rep['preview_token'], 'candidate_source_sha256': sha(b),
            'approved_spec_sha256': policy.hash, 'anchor': anchor, 'existing_gate': gate, 'probes': results,
            'scope': 'bounded observational sensitivity; no direct/dynamic path coverage claim, no proof of all inputs',
            'coverage_of_other_inputs': 'UNKNOWN', 'business_approval_granted': False,
            'committed': False, 'host_granted': False}
