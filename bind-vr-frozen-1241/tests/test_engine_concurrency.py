"""The real unified Engine's checked JSON root runs on actual worker threads."""
from threading import local
from time import perf_counter
import random
import unittest

from runtime.checker import analyze, check
from runtime.concurrency import CellStore, TaskGroup
from runtime.engine import Engine
from runtime.versioning import VersionStore


def c(value): return {'op':'const','value':value}
def r(name): return {'op':'ref','id':name}
def prim(name,*args): return {'op':'prim','name':name,'args':list(args)}
def bind(target,value): return {'op':'bind','target':target,'value':value}


def increment_graph():
    return {'schema':1, 'entry':'increment', 'defs': {'increment': {
        'params':{}, 'returns':'i64', 'body': [
            {'op':'atomic','body':[
                bind('old',prim('cell_read',c('counter'))),
                bind('next',prim('add',r('old'),c(1))),
                bind('written',prim('cell_write',c('counter'),r('next'))),
            ]},
            {'op':'end','value':r('next')},
        ],
    }}}


def dynamic_graph():
    return {'schema':1,'entry':'wave','defs':{
        'double':{'params':{'x':'i64'},'returns':'i64','body':[{'op':'end','value':prim('mul',r('x'),c(2))}]},
        'wave':{'params':{'items':{'list':'i64'},'grow':'bool'},'returns':{'list':'any'},'body':[
            bind('group',prim('group_new',c(8),c(256))),bind('i',c(0)),
            {'op':'activate','mode':'keep','cond':prim('lt',r('i'),prim('len',r('items'))),'body':[
                {'op':'spawn','group':r('group'),'target':'double','args':[{'port':'x','value':prim('get',r('items'),r('i'))}]},
                {'op':'activate','mode':'once','cond':prim('and',r('grow'),prim('eq',r('i'),c(0))),
                 'body':[bind('items',prim('append',r('items'),c(1001)))]},
                bind('i',prim('add',r('i'),c(1))),
            ]},
            bind('closed',prim('group_close',r('group'))),
            {'op':'join','group':r('group'),'target':'rows'},
            {'op':'end','value':r('rows')},
        ]},
    }}


def engine_counter(workers, *, cancel=False, size=10_000):
    graph = increment_graph()
    analysis = analyze(graph)['definitions']['increment']
    assert analysis['reads'] == ['counter'] and analysis['writes'] == ['counter']
    versions = VersionStore(graph, validator=check)
    cells = CellStore(); cells.create('counter',0)
    # Each OS worker uses its own Engine/Heap, and all engines use the same
    # checked graph version and the same real transactional cell store. The
    # batch reservation is a real version lease, not merely a version label.
    thread_local = local()
    start = perf_counter()
    with versions.pin() as batch:
        group = TaskGroup(workers,max_pending=128)
        def root(token):
            e = getattr(thread_local,'engine',None)
            if e is None:
                e = Engine(versions,cells=cells,budget=10_000_000)
                thread_local.engine=e
                thread_local.runs=0
            before = e.metrics['commits'], e.metrics['transaction_attempts']
            cid=e.submit('increment',{},token=token,version=batch.version)
            e.run()
            row=e.result(cid)
            e.release_result(cid)
            thread_local.runs += 1
            if thread_local.runs % 100 == 0:
                e.collect()
            return {'row':row,'commits':e.metrics['commits']-before[0],
                    'attempts':e.metrics['transaction_attempts']-before[1]}
        selected = set(random.Random(738).sample(range(size),size*3//10)) if cancel else set()
        order=list(range(size));random.Random(2026).shuffle(order)
        for ident in order:
            group.add(root,task_id=ident,version=batch.version)
            if ident in selected:group.cancel(ident)
        group.close();report=group.join(180)
    return cells, report, perf_counter()-start


class EngineConcurrencyIntegration(unittest.TestCase):
    def test_unified_engine_nested_call_cross_cell_atomic_and_trap_rollback(self):
        transfer={'params':{},'returns':'i64','body':[
            bind('left',prim('cell_read',c('left'))),bind('right',prim('cell_read',c('right'))),
            bind('w1',prim('cell_write',c('left'),prim('sub',r('left'),c(1)))),
            bind('w2',prim('cell_write',c('right'),prim('add',r('right'),c(1)))),
            {'op':'end','value':prim('add',r('left'),r('right'))},
        ]}
        graph={'schema':1,'entry':'root','defs':{'transfer':transfer,'root':{'params':{},'returns':'i64','body':[
            {'op':'atomic','body':[bind('result',{'op':'call','target':'transfer','args':[]})]},
            {'op':'end','value':r('result')},
        ]}}}
        analysis=analyze(graph)['definitions']
        self.assertEqual(analysis['root']['reads'],['left','right'])
        self.assertEqual(analysis['root']['writes'],['left','right'])
        cells=CellStore();cells.create('left',1000);cells.create('right',1000)
        e=Engine(graph,cells=cells);self.assertEqual(e.call(),2000)
        row=e.result(e.last_context);self.assertEqual(len(row['commits']),1)
        self.assertEqual(row['commits'][0]['reads'],{'left':0,'right':0})
        self.assertEqual(row['commits'][0]['writes'],{'left':1,'right':1})
        self.assertEqual((cells.read('left'),cells.read('right')),(999,1001))
        # The same direct helper may be statically valid yet trap after a
        # tentative write. The enclosing activation must publish neither cell.
        transfer['body'].insert(3,bind('trap',prim('div',c(1),c(0))))
        check(graph)
        e=Engine(graph,cells=cells);cid=e.submit();e.run();row=e.result(cid)
        self.assertEqual(row['status'],'error');self.assertEqual(row['error']['code'],'E_DIV_ZERO')
        self.assertEqual(row['commits'],[])
        self.assertEqual((cells.read_version('left'),cells.read_version('right')),((1,999),(1,1001)))

    def test_same_checked_json_graph_virtual_dynamic_collection(self):
        graph=dynamic_graph();check(graph)
        for inputs,grow in (([],False),([7],False),(list(range(100)),False),([1,2,3],True)):
            with self.subTest(size=len(inputs),grow=grow):
                e=Engine(graph,budget=1_000_000)
                results=e.call('wave',{'items':inputs,'grow':grow})
                expected=inputs+([1001] if inputs and grow else [])
                self.assertEqual([row['value'] for row in results],[2*x for x in expected])
                self.assertTrue(all(row['status']=='returned' and row['version']==1 for row in results))
                self.assertEqual(e.metrics['spawns'],len(expected))
                self.assertFalse(e.contexts)
                for cid in list(e.outcomes):e.release_result(cid)
                self.assertEqual(e.collect()['live'],0)

    def test_real_checked_graph_10000_per_thread_configuration(self):
        for workers in (1,8):
            with self.subTest(workers=workers):
                cells, report, elapsed=engine_counter(workers)
                self.assertEqual(report.counts,{'succeeded':10_000})
                self.assertEqual(cells.read_version('counter'),(10_000,10_000))
                self.assertEqual({o.value['row']['value'] for o in report.outcomes.values()},set(range(1,10_001)))
                for outcome in report.outcomes.values():
                    self.assertEqual(outcome.version,outcome.value['row']['version'])
                    self.assertEqual(outcome.value['row']['status'],'returned')
                    self.assertEqual(outcome.commits,outcome.value['commits'])
                    self.assertEqual(outcome.commits,1)
                    receipts=outcome.value['row']['commits']
                    self.assertEqual(len(receipts),1)
                    self.assertEqual(receipts[0]['version'],outcome.version)
                    self.assertEqual(receipts[0]['reads']['counter']+1,receipts[0]['writes']['counter'])
                    self.assertEqual(receipts[0]['writes']['counter'],outcome.value['row']['value'])
                if workers>1:
                    self.assertGreater(report.max_active,1)
                    self.assertGreater(len(report.threads),1)
                print(f'Engine JSON 10000 increment: workers={workers} actual_threads={len(report.threads)} peak={report.max_active} elapsed={elapsed:.3f}s attempts={sum(o.value["attempts"] for o in report.outcomes.values())}')

    def test_real_checked_graph_random_cancel_commit_count(self):
        cells, report, elapsed = engine_counter(8,cancel=True)
        self.assertEqual(report.registered,10_000)
        self.assertGreater(report.counts.get('cancelled',0),0)
        self.assertEqual(report.counts.get('failed',0),0)
        committed=sum(o.commits for o in report.outcomes.values())
        self.assertEqual(cells.read_version('counter'),(committed,committed))
        self.assertTrue(all(o.commits in (0,1) for o in report.outcomes.values()))
        seen=set()
        for outcome in report.outcomes.values():
            if outcome.value is not None:
                self.assertEqual(outcome.version,outcome.value['row']['version'])
                self.assertEqual(outcome.commits,outcome.value['commits'])
                receipts=outcome.value['row']['commits']
                self.assertEqual(len(receipts),outcome.commits)
                if receipts:
                    self.assertEqual(receipts[0]['version'],outcome.version)
                    seen.add(receipts[0]['writes']['counter'])
        self.assertEqual(seen,set(range(1,committed+1)))
        print(f'Engine JSON 10000 cancel: commits={committed} counts={report.counts} elapsed={elapsed:.3f}s')


if __name__=='__main__': unittest.main()
