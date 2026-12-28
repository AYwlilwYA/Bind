"""Reproduce Bind VR's dynamic-collection pressure runs using the real Engine.

From the repository root:
    python experiments/dynamic_pressure.py
    python experiments/dynamic_pressure.py --sizes 0 1 100 --wait-size 100
    python experiments/dynamic_pressure.py --only-wait --wait-size 100000

The graph has a constant number of definitions and activation nodes for every
input size. A waiting worker has one additional wait activation. Each scenario
uses a fresh process for a meaningful peak RSS measurement (where available).
This is the virtual event scheduler, not a native OS-thread benchmark.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from runtime.engine import Engine


LIMIT = 100000
WORKERS = 8
DEFAULT_SIZES = (0, 1, 100, 10000, 100000)


def c(value):
    return {'op': 'const', 'value': value}


def r(name):
    return {'op': 'ref', 'id': name}


def prim(name, *args):
    return {'op': 'prim', 'name': name, 'args': list(args)}


def bind(target, value):
    return {'op': 'bind', 'target': target, 'value': value}


def graph(waiting=False):
    """Constant-size checked source as used by the dynamic pressure experiment."""
    worker = [{'op': 'end', 'value': prim('mul', r('x'), c(2))}]
    if waiting:
        worker.insert(0, {'op': 'wait', 'event': 'delay', 'target': 'wait',
                          'timeout': c(1)})
    return {'schema': 1, 'entry': 'wave', 'defs': {
        'double': {'params': {'x': 'i64'}, 'returns': 'i64', 'body': worker},
        'wave': {'params': {'items': {'list': 'i64'}, 'grow': 'bool'},
                 'returns': {'list': 'any'}, 'body': [
            bind('group', prim('group_new', c(WORKERS), c(LIMIT))),
            bind('i', c(0)),
            {'op': 'activate', 'mode': 'keep',
             'cond': prim('lt', r('i'), prim('len', r('items'))), 'body': [
                {'op': 'spawn', 'group': r('group'), 'target': 'double',
                 'args': [{'port': 'x', 'value': prim('get', r('items'), r('i'))}]},
                {'op': 'activate', 'mode': 'once',
                 'cond': prim('and', r('grow'), prim('eq', r('i'), c(0))),
                 'body': [bind('items', prim('append', r('items'), c(1001)))]},
                bind('i', prim('add', r('i'), c(1))),
            ]},
            bind('closed', prim('group_close', r('group'))),
            {'op': 'join', 'group': r('group'), 'target': 'rows'},
            {'op': 'end', 'value': r('rows')},
        ]},
    }}


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def peak_rss_kib():
    try:
        import resource
        value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except (ImportError, AttributeError):
        return None
    # Linux uses KiB; macOS uses bytes. Other OS units are not assumed.
    if sys.platform.startswith('linux'):
        return value
    if sys.platform == 'darwin':
        return math.ceil(value / 1024)
    return None


def run_scenario(n, *, waiting):
    require(type(n) is int and 0 <= n <= LIMIT, 'size outside test range')
    source = graph(waiting)
    canonical = json.dumps(source, sort_keys=True, separators=(',', ':')).encode()
    begin = time.perf_counter()
    vm = Engine(source, budget=10_000_000)
    rows = vm.call('wave', {'items': list(range(n)), 'grow': False})
    require(len(rows) == n, f'expect {n} result rows, got {len(rows)}')
    ids = set()
    for i, row in enumerate(rows):
        require(row['status'] == 'returned' and row['version'] == 1
                and row['value'] == 2*i and row['error'] is None,
                f'row {i}: {row!r}')
        require(row['context'] not in ids, f'duplicate task context in row {i}')
        ids.add(row['context'])
    require(vm.metrics['spawns'] == n, 'spawn count mismatch')
    require(not vm.contexts and not vm.ready and not vm.scheduled,
            'unfinished contexts/events after root return')
    expected_steps = (22 if waiting else 20)*n + 18
    require(vm.steps == expected_steps, f'dispatch count mismatch: {vm.steps}')
    expected_time = (n + WORKERS-1)//WORKERS if waiting else 0
    require(vm.now == expected_time, f'virtual time mismatch: {vm.now}')
    expected_active = min(n, WORKERS) if waiting else min(n, 1)
    expected_pending = max(0, n-WORKERS) if waiting else 0
    require(vm.metrics['peak_group_active'] == expected_active, 'active group peak mismatch')
    require(vm.metrics['peak_group_pending'] == expected_pending, 'pending group peak mismatch')
    before = vm.heap.stats()
    for cid in list(vm.outcomes):
        vm.release_result(cid)
    collected = vm.collect()
    require(collected['live'] == 0, f'unreachable heap cells remain: {collected!r}')
    require(collected['reclaimed'] == (2 if waiting else 1)*n + 6,
            f'reclaimed-cell count mismatch: {collected!r}')
    elapsed = time.perf_counter() - begin
    return {'size': n, 'waiting': waiting, 'scheduler': 'virtual',
            'source_sha256': hashlib.sha256(canonical).hexdigest(),
            'source_bytes': len(canonical), 'checked_rows': len(rows),
            'unique_task_contexts': len(ids), 'steps': vm.steps,
            'virtual_time': vm.now, 'metrics': dict(vm.metrics),
            'heap_before_collect': before, 'collect': collected,
            'elapsed_seconds': round(elapsed, 6), 'maxrss_kib': peak_rss_kib(),
            'passed': True}


def size_arg(value):
    n = int(value)
    if not 0 <= n <= LIMIT:
        raise argparse.ArgumentTypeError(f'size must be 0..{LIMIT}')
    return n


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--sizes', nargs='+', type=size_arg, default=DEFAULT_SIZES)
    p.add_argument('--wait-size', type=size_arg, default=LIMIT)
    exclusive = p.add_mutually_exclusive_group()
    exclusive.add_argument('--no-wait', action='store_true')
    exclusive.add_argument('--only-wait', action='store_true')
    # Internal child mode: each run independently measures process high-water RSS.
    p.add_argument('--_scenario', nargs=2, metavar=('SIZE', 'WAIT'), help=argparse.SUPPRESS)
    args = p.parse_args(argv)
    if args._scenario:
        n, waiting = args._scenario
        print(json.dumps(run_scenario(size_arg(n), waiting=waiting == '1'),
                         sort_keys=True), flush=True)
        return
    scenarios = [] if args.only_wait else [(n, False) for n in args.sizes]
    if not args.no_wait:
        scenarios.append((args.wait_size, True))
    for size, waiting in scenarios:
        subprocess.run([sys.executable, str(Path(__file__).resolve()), '--_scenario',
                        str(size), str(int(waiting))], cwd=ROOT, check=True)


if __name__ == '__main__':
    main()
