"""Read-only ordinary default project impact using the original GraphMove
authority and the existing bounded source/independent checked-IR observer.

No alternative execution engine, profile ID, DB writer, approval, or policy
migration. Only the exact current single-package ordinary graph is admitted.
"""
from pathlib import Path
import hashlib
import importlib
import os
import re
import stat
from experiments.object_view import need, canon, sha

CORE = '72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
PROFILE = 'standard-0.1-workbench-direct-graph-move'
CONFIG = {'schema', 'kind', 'database', 'store_id', 'writable', 'policy',
          'approved_spec_sha256', 'core', 'core_sha256', 'edit_profile'}
PIN = {'store_id', 'revision', 'snapshot_sha256', 'source_sha256', 'source_schema'}
SCALARS = {'i64', 'bool', 'text', 'unit'}
MB = 1024**2
PINS = {
    'project_policy_transition_review.py': '73a1db0f9c4f5db375a83d1acce3420d2095655d856f4d0d428639fe0ae9648a',
    'source_local_impact.py': '0ab2a934da9ce66054f786575f6814f022fb710c0864d3a0c35d0523debde8d8',
    'ordinary_graph_operator.py': '4602dc82683b844fcf7bcc55b0401eee0070677ebee6e10470754f0d7d8951a3',
    'ordinary_graph_development.py': '4de0c9f4ffb920983ce18adbfea6c4294da25f3cde35bf4bf85a09ad94de183b',
    'source_local_graph_ops.py': 'ae0134ad8261bd0232106324931a469b01d0ca27921c02f69d22ad916355798d',
    'source_local_locked.py': '874e319637bd6705273df9684c06b203b9d0adf434728cf45327c0ac4cd4c9f8',
    'standard_graph_move.py': '78dee46c59695f84357e0f16b302e08522b10c11cd0fd780e2adc92da300c433',
}
POLICY_FIELDS = {'schema', 'revision', 'ordinary_rule_pins', 'cases', 'provenance'}
SHA = re.compile('[0-9a-f]{64}\\Z')

def raw(x):
    return hashlib.sha256(x).hexdigest()

def exact_path(p):
    p = Path(p).absolute()
    need(p.resolve() == p, 'E_INPUT', 'exact ordinary impact input path required')
    return p

def ident(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_size, s.st_mtime_ns, s.st_ctime_ns)

def capture(path, limit):
    p = exact_path(path)
    fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        a = os.fstat(fd)
        need(stat.S_ISREG(a.st_mode) and 0 <= a.st_size <= limit,
             'E_RESOURCE', 'bounded regular impact input required')
        with os.fdopen(fd, 'rb', closefd=False) as f:
            b = f.read(limit + 1)
        z = os.fstat(fd)
        need(len(b) <= limit and len(b) == a.st_size
             and ident(a) == ident(z) == ident(p.stat()) and p.resolve() == p,
             'E_STALE', 'captured impact input changed')
        return b, ident(a)
    finally:
        os.close(fd)

def db_ident(p):
    p = exact_path(p)
    s = p.stat()
    need(stat.S_ISREG(s.st_mode), 'E_PIN', 'original authority database must be regular')
    return ident(s)

def invoke(a, result, *, Workspace, exact_config, helper_sha):
    try:
        return _invoke(a, result, Workspace=Workspace, exact_config=exact_config,
                       helper_sha=helper_sha)
    except Exception as e:
        # A scope refusal is not a successful diagnostic or business verdict.
        if getattr(e, 'code', None) == 'E_SCOPE':
            return {'ok': False, 'code': 'E_SCOPE', 'status': 'UNKNOWN_UNSUPPORTED_SCOPE',
                    'error': str(e), 'business_approval_granted': False,
                    'committed': False, 'host_granted': False}, 1
        raise

def _invoke(a, result, *, Workspace, exact_config, helper_sha):
    need(Workspace is not None and exact_config is not None and a.project_action == 'impact',
         'E_SCOPE', 'ordinary exact installed Workspace callbacks required')
    root = exact_path(result['root'])
    cli = exact_path(result['current_cli'])
    here = cli.parent
    cwd = exact_path(Path.cwd())
    need(not cwd.is_relative_to(root), 'E_SCOPE', 'ordinary project directory outside installation required')
    need(a.pin is not None and a.request_file is not None, 'E_INPUT',
         'exact current Pin and graph edit request required')
    rows = {}
    limits = {}
    def add(path, lim, digest=None, mode=None):
        p = exact_path(path)
        z = capture(p, lim)
        need(p not in rows and all(z[1][:2] != r[1][:2] for r in rows.values()),
             'E_INPUT', 'distinct original impact inputs required')
        if digest is not None:
            need(raw(z[0]) == digest, 'E_ENGINE', 'exact impact component differs: ' + p.name)
        if mode is not None:
            need(stat.S_IMODE(z[1][2]) == mode, 'E_ENGINE', 'component mode differs: ' + p.name)
        rows[p] = z
        limits[p] = lim
        return p
    helper = add(here / 'ordinary_project_impact.py', MB, helper_sha, 0o644)
    need(Path(__file__).absolute() == helper, 'E_ENGINE', 'exact active impact adapter import path')
    add(cli, MB, result['entry_sha256'], 0o755)
    quick = add(here / 'project_quickstart.py', MB, mode=0o644)
    mf = add(here / 'PACK-MANIFEST.json', 64*MB, mode=0o644)
    for n, h in PINS.items():
        add(here / n, MB, h, 0o644)
    review = importlib.import_module('project_policy_transition_review')
    need(Path(review.__file__).absolute() == here / 'project_policy_transition_review.py',
         'E_ENGINE', 'exact original bounded parser module path')
    manifest = review.parse(rows[mf][0])
    files = manifest['files']
    need(manifest['entry'] == str(cli.relative_to(root)), 'E_PIN', 'exact installed entry manifest')
    def selected_member(p):
        r = files.get(str(p.relative_to(root)), {})
        z = rows[p]
        need(r.get('sha256') == raw(z[0]) and r.get('bytes') == len(z[0])
             and r.get('mode') == oct(stat.S_IMODE(z[1][2])), 'E_ENGINE',
             'exact formal installation member differs: ' + p.name)
    for p in [helper, cli, quick, *(here / n for n in PINS)]:
        selected_member(p)
    cf = add(cwd / 'workspace.json', MB)
    pf = add(a.pin, 64*1024)
    rf = add(a.request_file, 64*1024)
    xf = add(a.cases_file, 64*1024) if a.cases_file is not None else None
    for p in [cf, pf, rf, *([xf] if xf else [])]:
        need(not p.is_relative_to(root), 'E_INPUT', 'project inputs must remain outside installed kit')
    d = review.parse(rows[cf][0])
    p = review.parse(rows[pf][0])
    req = review.parse(rows[rf][0])
    cases = review.parse(rows[xf][0]) if xf else None
    need(type(d) is dict and set(d) == CONFIG and d['schema'] == 'bind-public-workspace-v1'
         and d['kind'] == 'flat' and d['edit_profile'] == PROFILE and d['core_sha256'] == CORE
         and d['writable'] is True and type(d['store_id']) is str and bool(d['store_id'])
         and type(d['approved_spec_sha256']) is str and SHA.fullmatch(d['approved_spec_sha256']),
         'E_SCOPE', 'exact ordinary default GraphMove project only; no alternate profile/locator/core')
    need(type(p) is dict and set(p) == PIN and p['store_id'] == d['store_id']
         and type(p['revision']) is int and p['revision'] > 0
         and p['source_schema'] == 'bind-standard-bundle-v0.1'
         and all(type(p[k]) is str and SHA.fullmatch(p[k]) for k in ('snapshot_sha256','source_sha256')),
         'E_PIN', 'exact typed current ProgramPin required')
    need(type(req) is dict and req.get('op') in ('standard_replace_leaf_v1','standard_replace_operator_v1'),
         'E_SCOPE', 'one ordinary scalar literal or binary comparator graph edit only')
    comparator = req['op'] == 'standard_replace_operator_v1'
    def config_path(k):
        need(type(d[k]) is str and bool(d[k]), 'E_INPUT', 'explicit original config path')
        return exact_path(cf.parent / d[k])
    policy_path = add(config_path('policy'), 8*MB)
    core = add(config_path('core'), 64*MB, CORE, 0o755)
    db = config_path('database')
    need(core == root / 'bind-v37-flow-fix' / 'bind-core-flow-fix',
         'E_SCOPE', 'exact current installed standard engine path only')
    selected_member(core)
    need(not policy_path.is_relative_to(root) and not db.is_relative_to(root),
         'E_SCOPE', 'ordinary local project policy and authority outside kit')
    node = db_ident(db)
    need(node[:2] not in {z[1][:2] for z in rows.values()}, 'E_INPUT',
         'database alias to captured input')
    policy_doc = review.parse(rows[policy_path][0])
    need(type(policy_doc) is dict and set(policy_doc) == POLICY_FIELDS
         and policy_doc['schema'] == 'bind-approved-flat-workspace-v1'
         and policy_doc['ordinary_rule_pins'] is None
         and sha(policy_doc) == d['approved_spec_sha256'],
         'E_SCOPE', 'only exact original independent finite pure policy')
    c = exact_config(cf)
    need(set(c) == CONFIG and c['database'] == db and c['policy'] == policy_path and c['core'] == core
         and all(c[k] == d[k] for k in CONFIG - {'database','policy','core'}),
         'E_PIN', 'original authenticated workspace config differs')
    def unchanged():
        need(db_ident(db) == node and exact_config(cf) == c
             and all(capture(q, limits[q]) == z for q,z in rows.items()),
             'E_STALE', 'ordinary impact captured input or database changed')
    unchanged()
    # Original Workspace opens its original Project mode=ro + query_only.
    # local_query_current defers first head verification until our read watcher.
    ws = Workspace(c, write=False, local_query_current=True, graph_operator=comparator)
    try:
        conn = ws.impl.db
        need(ws.impl.readonly is True and conn.execute('PRAGMA query_only').fetchone()[0] == 1,
             'E_READONLY', 'actual original Project must be read-only')
        version = conn.execute('PRAGMA data_version').fetchone()[0]
        def watch():
            unchanged()
            need(conn.execute('PRAGMA data_version').fetchone()[0] == version,
                 'E_STALE', 'ordinary authority changed during impact observation')
            ws.impl.engine.verify_pins()
        watch()
        s = ws.read(p, False)
        need(canon(ws.flat_pin(s)) == canon(p), 'E_PIN', 'actual current ProgramPin differs')
        watch()
        graph = importlib.import_module('standard_graph_move')
        ordinary = importlib.import_module('ordinary_graph_operator')
        helper_mod = importlib.import_module('source_local_impact')
        for m in (graph, ordinary, helper_mod):
            need(Path(m.__file__).absolute() == here / (m.__name__ + '.py'),
                 'E_ENGINE', 'exact active ordinary observer/graph module path')
        eng = ws.impl.engine
        profile = ws.impl.profile
        need(type(profile) is (ordinary.UnlockedProfile if comparator else graph.Profile)
             and type(eng) is graph.Engine and eng is profile.engine
             and eng.core == core and eng.core_sha == CORE
             and s['engine_pins'] == eng.pins
             and eng.pins.get('graph_relocation_editor') == PINS['standard_graph_move.py'],
             'E_ENGINE', 'actual original GraphMove Profile/Engine provenance differs')
        ordinary.require_unlocked(s)
        need(canon(ws.impl.policy.doc) == canon(policy_doc)
             and ws.impl.policy is profile.policy
             and ws.impl.policy.hash == s['approved_spec_sha'] == s['gate']['spec_sha'] == d['approved_spec_sha256'],
             'E_PIN', 'original independent accepted policy differs')
        ck = s['gate']['checked']
        need(s['gate']['status'] == 'tested' and ck['ok'] is True
             and ck['effect_mask'] == 0 and ck['requires_atomic'] is False
             and ck['may_pause'] is False and ck['independent_transport_verified'] is True
             and ck['revision'] == p['revision'] and ck['source_kind'] == 'bundle_source'
             and ck['source_schema'] == 'bind-bundle-v1'
             and ck.get('type_params') == [] and ck.get('exits') == ['value']
             and type(ck.get('returns')) is str and ck['returns'] in SCALARS
             and type(ck.get('ports')) is list
             and all(type(z.get('type')) is str and z['type'] in SCALARS for z in ck['ports'])
             and all(z['entry'] == ck['entry'] for z in policy_doc['cases']),
             'E_SCOPE', 'only exact ordinary static scalar single-root independently checked pure graph')
        if not comparator:
            # Original standard_replace_leaf_v1 still does exact fingerprint,
            # checker and Gate; narrow this observational route to one scalar
            # literal of the same basic value kind.
            need(set(req) == {'op','node_id','old_node_sha','value'}, 'E_INPUT',
                 'exact literal graph request')
            node_value = ordinary.direct.canon_node(s, req['node_id'])
            new = req['value']
            need(type(node_value) is dict and set(node_value) == {'op','value'}
                 and node_value['op'] == 'const' and type(new) is dict and set(new) == {'op','value'}
                 and new['op'] == 'const' and type(node_value['value']) in (int,bool,str)
                 and type(new['value']) is type(node_value['value'])
                 and canon(node_value) != canon(new),
                 'E_SCOPE', 'same-kind changed scalar literal only')
        watch()
        try:
            report = helper_mod.impact(s, profile, req, cases)
        finally:
            watch()
            z = ws.read(p, False)
            need(canon(z) == canon(s), 'E_STALE', 'accepted current graph changed during impact')
            watch()
        need(report.get('ok') is True and canon(report.get('program')) == canon(p)
             and report.get('approved_spec_sha256') == ws.impl.policy.hash
             and report.get('committed') is False and report.get('business_approval_granted') is False
             and report.get('host_granted') is False,
             'E_EVIDENCE', 'actual ordinary impact helper receipt scope differs')
        # Rename only the result envelope schema, retaining every original
        # observed value, source/IR binding, Gate, witness and preview token.
        return {**report, 'schema':'bind.ordinary-project-impact-v1',
                'observation_helper_schema': report['schema'], 'standard':'bind-0.1',
                'engine_sha256': CORE, 'ordinary_profile': PROFILE,
                'base_program':p, 'head_program':p, 'selected_program':p,
                'program_scope':'selected_current_at_verified_observation',
                'request_raw_sha256':raw(rows[rf][0]),
                'cases_raw_sha256':raw(rows[xf][0]) if xf else None,
                'database_write':False}, 0
    finally:
        ws.close()
