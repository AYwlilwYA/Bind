import random
import threading
import time
import unittest

from runtime.concurrency import CancellationToken, Cancelled, CellStore, ConcurrencyError, TaskGroup


def increment(store, token=None, delay=False):
    def body(tx):
        value = tx.read('counter')
        if delay:
            time.sleep(0.00005)  # test-only scheduling disturbance, no cell lock retained
        tx.write('counter', value + 1)
        return value + 1
    return store.transaction(body, token=token)


class CellConcurrencyTests(unittest.TestCase):
    def test_10000_increments_multiple_worker_counts(self):
        for workers in (1, 2, 4, 8):
            with self.subTest(workers=workers):
                store = CellStore()
                store.create('counter', 0)
                group = TaskGroup(workers, max_pending=256)
                order = list(range(10_000))
                random.Random(10 + workers).shuffle(order)
                for i in order:
                    group.add(lambda token, i=i: increment(store, token, delay=i % 17 == 0), task_id=i, version='v1')
                group.close()
                report = group.join(timeout=60)
                self.assertEqual(report.counts, {'succeeded': 10_000})
                self.assertEqual(store.read_version('counter'), (10_000, 10_000))
                self.assertEqual({r.value.writes['counter'] for r in report.outcomes.values()}, set(range(1, 10_001)))
                self.assertTrue(all(r.commits == 1 and r.version == 'v1' for r in report.outcomes.values()))
                self.assertLessEqual(report.max_pending, 256)
                if workers > 1:
                    self.assertGreater(len(report.threads), 1)
                    self.assertGreater(report.max_active, 1)

    def test_cancel_race_counts_exact_commit_receipts(self):
        store = CellStore()
        store.create('counter', 0)
        group = TaskGroup(8, max_pending=128)
        selected = set(random.Random(632).sample(range(10_000), 3000))
        for i in range(10_000):
            group.add(lambda token, i=i: increment(store, token, delay=i % 13 == 0), task_id=i)
            if i in selected:
                group.cancel(i)
        group.close()
        report = group.join(timeout=60)
        committed = sum(result.commits for result in report.outcomes.values())
        self.assertEqual(store.read('counter'), committed)
        self.assertEqual(report.registered, 10_000)
        self.assertEqual(sum(report.counts.values()), 10_000)
        self.assertGreater(report.counts.get('cancelled', 0), 0)
        self.assertEqual(report.counts.get('failed', 0), 0)
        self.assertEqual(committed, report.counts.get('succeeded', 0))
        self.assertEqual({o.value.writes['counter'] for o in report.outcomes.values() if o.state == 'succeeded'},
                         set(range(1, committed + 1)))

    def test_independent_cell_commits_and_shared_reads_really_overlap(self):
        store = CellStore()
        store.create('a', 3)
        store.create('b', 4)
        # Block A's data lock. B must commit before A is released; a global
        # cell/transaction execution lock would fail this probe.
        a = store._cell('a')
        complete = threading.Event()
        def independent():
            store.transaction(lambda tx: tx.write('b', tx.read('b') + 1))
            complete.set()
        with a.lock:
            thread = threading.Thread(target=independent)
            thread.start()
            self.assertTrue(complete.wait(2))
        thread.join()
        self.assertEqual(store.read('b'), 5)
        # Shared read callbacks rendezvous with no lock held across their work.
        barrier = threading.Barrier(2, timeout=3)
        def observer(token):
            def body(tx):
                value = tx.read('a')
                barrier.wait()
                return value
            return store.transaction(body, token=token)
        group = TaskGroup(2)
        group.add(observer)
        group.add(observer)
        group.close()
        report = group.join(5)
        self.assertEqual(report.counts, {'succeeded': 2})
        self.assertEqual(report.max_active, 2)
        self.assertEqual(len(report.threads), 2)
        self.assertEqual([c.value for c in report.results.values()], [3, 3])
        self.assertTrue(all(c.reads == {'a': 0} and c.writes == {} for c in report.results.values()))

    def test_cross_cell_atomicity_and_dynamic_access_set(self):
        store = CellStore()
        store.create('left', 1000)
        store.create('right', 1000)
        store.create('untouched', 'still')
        group = TaskGroup(6)
        def transfer(token, reverse):
            a, b = ('right', 'left') if reverse else ('left', 'right')
            def body(tx):
                x, y = tx.read(a), tx.read(b)
                tx.write(a, x - 1)
                tx.write(b, y + 1)
                return x + y
            return store.transaction(body, token=token)
        def observe(token):
            return store.transaction(lambda tx: tx.read('left') + tx.read('right'), token=token)
        for i in range(600):
            group.add(lambda t, reverse=i % 2 == 0: transfer(t, reverse))
            group.add(observe)
        group.close()
        report = group.join(30)
        self.assertEqual(report.counts, {'succeeded': 1200})
        self.assertTrue(all(receipt.value == 2000 for receipt in report.results.values()))
        self.assertEqual(store.read('left'), 1000)
        self.assertEqual(store.read('right'), 1000)
        self.assertEqual(store.read_version('untouched'), (0, 'still'))
        self.assertTrue(all(set(receipt.reads) == {'left','right'} for receipt in report.results.values()))
        self.assertTrue(all(set(receipt.writes) in (set(), {'left','right'}) for receipt in report.results.values()))

    def test_dynamic_collection_updates_and_detached_root_scan(self):
        store = CellStore(); store.create('items', [])
        group = TaskGroup(4, max_pending=32)
        def append(token, item):
            def body(tx):
                current = tx.read('items'); current.append(item); tx.write('items', current)
            return store.transaction(body, token=token)
        for i in range(100):
            group.add(lambda token, i=i: append(token, i))
        group.close(); report=group.join(10)
        self.assertEqual(report.counts, {'succeeded':100})
        self.assertEqual(sorted(store.read('items')), list(range(100)))
        def transform(tx):
            current = tx.read('items')
            # Generic collection operations in a callback, not hidden business
            # primitives of the scheduler. Engine's JSON bindings supply them.
            current = [n * 2 for n in current if n % 2 == 0]
            tx.write('items', current)
            return sum(current)
        result = store.transaction(transform)
        self.assertEqual(result.value, sum(range(0,200,4)))
        self.assertEqual(len(store.read('items')),50)
        roots = store.root_values()
        roots[0].clear()
        self.assertEqual(len(store.read('items')),50)

    def test_nested_rollback_reentry_and_detached_values(self):
        s, other = CellStore(), CellStore()
        s.create('a', [1]); s.create('b', 0); other.create('x', 0)
        value = s.read('a'); value.append(9)
        self.assertEqual(s.read('a'), [1])
        def outer(tx):
            tx.write('b', 2)
            nested = s.transaction(lambda inner: inner.write('a', [3]))
            self.assertFalse(nested.committed)
            def failed(inner):
                inner.write('a', [4]); inner.read('b'); raise ValueError('rollback nested')
            try:
                s.transaction(failed)
            except ValueError:
                pass
            self.assertEqual(tx.read('a'), [3])
            with self.assertRaises(ConcurrencyError) as rejected:
                other.transaction(lambda inner: inner.write('x', 1))
            self.assertEqual(rejected.exception.code, 'E_REENTRY')
            return tx
        receipt = s.transaction(outer)
        self.assertEqual(s.read('a'), [3]); self.assertEqual(s.read('b'), 2)
        self.assertEqual(other.read('x'), 0)
        self.assertEqual(set(receipt.writes), {'a','b'})
        self.assertEqual(set(receipt.reads), {'a','b'})
        with self.assertRaises(ConcurrencyError):
            receipt.value.write('a', [])
        def abort(tx):
            tx.write('a', []); tx.write('b', 99); raise ValueError('outer abort')
        with self.assertRaises(ValueError):
            s.transaction(abort)
        self.assertEqual(s.read('a'), [3]); self.assertEqual(s.read('b'), 2)

    def test_conflict_retries_and_cancellation_arbitration(self):
        s = CellStore(); s.create('counter', 0)
        reached, release = threading.Event(), threading.Event()
        token = CancellationToken()
        calls = []
        def body(tx):
            value = tx.read('counter')
            calls.append(value)
            if len(calls) == 1:
                reached.set()
                self.assertTrue(release.wait(3))
            tx.write('counter', value + 1)
            return value + 1
        group = TaskGroup(1)
        group.add(lambda t: s.transaction(body, token=t))
        self.assertTrue(reached.wait(3))
        # Real conflicting commit happens while body waits; must force retry.
        increment(s)
        release.set(); group.close()
        report = group.join(5)
        receipt = report.results[0]
        self.assertGreaterEqual(receipt.attempts, 2)
        self.assertEqual(calls[:2], [0, 1])
        self.assertEqual(s.read('counter'), 2)
        # Cancel-before-commit: no writes may be published.
        reached, release = threading.Event(), threading.Event()
        group = TaskGroup(1)
        def canceled(t):
            def body(tx):
                tx.write('counter', 999); reached.set(); release.wait(5)
            return s.transaction(body, token=t)
        task = group.add(canceled); self.assertTrue(reached.wait(3))
        group.cancel(task); release.set(); group.close()
        self.assertEqual(group.join(5).counts, {'cancelled': 1})
        self.assertEqual(s.read('counter'), 2)
        # Commit knows it won before cancellation: a later cancel cannot undo
        # the publication even though the task has not returned yet.
        committed, release = threading.Event(), threading.Event()
        group = TaskGroup(1)
        def wins(t):
            result = increment(s, t); committed.set(); release.wait(3); return result
        task = group.add(wins); self.assertTrue(committed.wait(3))
        group.cancel(task); release.set(); group.close()
        report = group.join(5)
        self.assertEqual(report.counts, {'succeeded': 1})
        self.assertEqual(report.outcomes[task].commits, 1)
        self.assertEqual(s.read('counter'), 3)

    def test_negative_lost_update_without_transaction(self):
        shared = {'counter': 0}
        barrier = threading.Barrier(2, timeout=3)
        def unsafe():
            old = shared['counter']; barrier.wait(); shared['counter'] = old + 1
        threads = [threading.Thread(target=unsafe) for _ in range(2)]
        for thread in threads: thread.start()
        for thread in threads: thread.join()
        self.assertEqual(shared['counter'], 1)  # two successful but unprotected writes


class DynamicGroupTests(unittest.TestCase):
    def test_zero_one_100_and_dynamic_producer_seal(self):
        for size in (0, 1, 100):
            group = TaskGroup(4, max_pending=16)
            for i in range(size):
                group.add(lambda t, i=i: i * 2, task_id=i, version='old')
            group.close(); report = group.join(5)
            self.assertEqual(report.registered, size)
            self.assertEqual(report.results, {i: i * 2 for i in range(size)})
        # A paused producer is counted even when no work exists and the group
        # has been externally sealed. Later registration is still legitimate.
        group = TaskGroup(2)
        with group.producer() as producer:
            group.close()
            with self.assertRaises(ConcurrencyError) as not_done:
                group.join(timeout=0.02)
            self.assertEqual(not_done.exception.code, 'E_TIMEOUT')
            producer.add(lambda t: 9, task_id='late', version='new')
        result = group.join(5)
        self.assertEqual(result.results, {'late': 9})
        self.assertEqual(result.versions, {'late': 'new'})
        with self.assertRaises(ConcurrencyError) as after:
            group.add(lambda t: 1)
        self.assertEqual(after.exception.code, 'E_SEALED')

    def test_children_may_register_after_seal_before_parent_completion(self):
        group = TaskGroup(2, max_pending=8)
        waiting, go = threading.Event(), threading.Event()
        def parent(token):
            waiting.set(); go.wait(3)
            group.add(lambda t: 7, task_id='child', version='parent-version')
            return 5
        group.add(parent, task_id='parent', version='parent-version')
        self.assertTrue(waiting.wait(3)); group.close()
        with self.assertRaises(ConcurrencyError): group.join(0.02)
        go.set(); report = group.join(5)
        self.assertEqual(report.results, {'parent': 5, 'child': 7})
        self.assertEqual(report.versions, {'parent':'parent-version','child':'parent-version'})

    def test_bounded_queue_reentrant_producer_cannot_deadlock(self):
        group = TaskGroup(1, max_pending=1)
        waiting, go = threading.Event(), threading.Event()
        def parent(token):
            waiting.set(); go.wait(3)
            try:
                group.add(lambda t: None)
            except ConcurrencyError as error:
                return error.code
            return 'unexpected'
        group.add(parent, task_id='parent'); self.assertTrue(waiting.wait(3))
        group.add(lambda t: 1, task_id='queued')
        with self.assertRaises(ConcurrencyError) as full:
            group.add(lambda t: None, wait=False)
        self.assertEqual(full.exception.code, 'E_BACKPRESSURE')
        group.close(); go.set(); report = group.join(5)
        self.assertEqual(report.results, {'parent':'E_BACKPRESSURE','queued':1})
        self.assertEqual(report.max_pending, 1)

    def test_partial_failure_timeout_and_cooperative_cancellation(self):
        group = TaskGroup(2)
        waiting, go = threading.Event(), threading.Event()
        def blocked(token):
            waiting.set(); go.wait(3); token.check(); return 1
        def bad(token): raise ValueError('expected failure')
        group.add(blocked, task_id='slow'); self.assertTrue(waiting.wait(3))
        group.add(bad, task_id='bad'); group.add(lambda t: 9, task_id='good')
        group.close(); group.cancel('slow', reason='timed_out')
        with self.assertRaises(ConcurrencyError) as timeout:
            group.join(timeout=0.02)
        self.assertEqual(timeout.exception.code, 'E_TIMEOUT')
        go.set(); report = group.join(5)
        self.assertEqual(report.counts, {'timed_out':1,'failed':1,'succeeded':1})
        self.assertEqual(report.results, {'good':9})


if __name__ == '__main__':
    unittest.main()
