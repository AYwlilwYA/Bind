"""Executable, business-independent engine semantics; no legacy VM imported."""
import unittest
from runtime.engine import Engine, EngineError
from runtime.concurrency import CellStore
from runtime.heap import Ref
from runtime.versioning import VersionStore
from runtime.checker import check


def c(v):return {'op':'const','value':v}
def r(id):return {'op':'ref','id':id}
def prim(name,*args):return {'op':'prim','name':name,'args':list(args)}
def call(target,**args):return {'op':'call','target':target,'args':[{'port':k,'value':v} for k,v in args.items()]}
def closure(target,**args):return {'op':'closure','target':target,'captures':[{'port':k,'value':v} for k,v in args.items()]}
def invoke(value,**args):return {'op':'invoke','value':value,'args':[{'port':k,'value':v} for k,v in args.items()]}
def bind(target,value):return {'op':'bind','target':target,'value':value}
def end(value,reason='value'):return {'op':'end','value':value,'reason':reason}
def once(cond,*body,other=()):return {'op':'activate','mode':'once','cond':cond,'body':list(body),'else':list(other)}
def keep(cond,*body):return {'op':'activate','mode':'keep','cond':cond,'body':list(body)}
def spawn(group,target,args,save=None):
    node={'op':'spawn','group':group,'target':target,'args':[{'port':k,'value':v} for k,v in args.items()]}
    if save:node['bind']=save
    return node

def D(params,returns,*body,exits=None):
    d={'params':params,'returns':returns,'body':list(body)}
    if exits is not None:d['exits']=exits
    return d

def graph(entry,**defs):return {'schema':1,'entry':entry,'defs':defs}


class EngineTests(unittest.TestCase):
    def test_nonsymmetric_stable_port_bindings_and_explicit_reason(self):
        p=graph('main',main=D({'a':'i64','b':'i64'},'any',end(call('diff',right=r('b'),left=r('a')))),
                diff=D({'left':'i64','right':'i64'},'i64',end(prim('sub',r('left'),r('right')),'ok'),exits=['ok']))
        self.assertEqual(Engine(p).call(args={'a':7,'b':2}),{'reason':'ok','value':5})
        p['defs']['diff']['params']={'right':'i64','left':'i64'}
        self.assertEqual(Engine(p).call(args={'b':2,'a':7}),{'reason':'ok','value':5})

    def test_asymmetric_once_keep_and_local_rebinding(self):
        p=graph('main',main=D({},'i64',bind('x',c(2)),bind('i',c(1)),
                once(c(True),bind('x',prim('add',r('x'),c(3)))),
                keep(prim('lt',r('i'),c(4)),bind('x',prim('mul',r('x'),r('i'))),bind('i',prim('add',r('i'),c(1)))),
                end(r('x'))))
        e=Engine(p);self.assertEqual(e.call(),30)
        e.release_result(e.last_context);self.assertEqual(e.collect()['live'],0)

    def test_event_wait_priority_reverses_winner_at_same_virtual_time(self):
        p=graph('main',main=D({},'any',{'op':'wait','event':'answer','target':'reply','timeout':c(10)},end(r('reply'))))
        for cancel_priority,status in [(0,'cancelled'),(2,'returned')]:
            e=Engine(p);cid=e.submit();e.post(cid,'answer',42,delay=3,priority=1);e.cancel_at(cid,3,priority=cancel_priority);e.run()
            row=e.result(cid);self.assertEqual(row['status'],status);self.assertEqual(row['time'],3)
            if status=='returned':self.assertEqual(row['value'],{'status':'event','value':42})
            else:self.assertEqual(e.late_events[0]['value'],42)
            self.assertFalse(e.contexts)

    def test_event_timeout_and_expired_context_authorization_and_ttl(self):
        p=graph('main',main=D({},'any',{'op':'wait','event':'answer','target':'reply','timeout':c(30)},end(r('reply'))))
        e=Engine(p);cid=e.submit();e.run(until=5);self.assertEqual(e.result(cid)['status'],'waiting')
        e.expire(cid,ttl=10)
        e.post(cid,'answer','unapproved',delay=1)
        e.post(cid,'answer','authorized',delay=2,allow_expired=True)
        e.run();self.assertEqual(e.result(cid)['value'],{'status':'event','value':'authorized'})
        self.assertEqual(e.late_events[0]['value'],'unapproved')
        e=Engine(p);cid=e.submit();e.run(until=5);e.expire(cid,ttl=10);e.run();self.assertEqual(e.result(cid)['status'],'timed_out')
        self.assertEqual(e.result(cid)['time'],15)
        self.assertFalse(e.contexts)

    def test_unknown_host_result_type_and_event_bridge(self):
        p=graph('main',main=D({},'any',bind('request',prim('request',c(7))),
                               {'op':'wait','event':'answer','target':'answer','timeout':c(10)},end(r('answer'))))
        specs={'request':{'arity':1,'params':['i64'],'returns':'bool','effect':'external'}}
        def host(engine,ctx,args):engine.post(ctx.id,'answer',args[0]*3,delay=4);return True
        e=Engine(p,primitives=specs,hosts={'request':host});self.assertEqual(e.call(),{'status':'event','value':21})
        self.assertEqual(e.result(e.last_context)['time'],4)
        e=Engine(p,primitives=specs,hosts={'request':lambda *_:'oops'});cid=e.submit();e.run()
        self.assertEqual(e.result(cid)['error']['code'],'E_TYPE')

    def test_closed_group_waits_for_registered_worker_late_production(self):
        p=graph('main',main=D({},'any',bind('g',prim('group_new',c(1),c(5))),spawn(r('g'),'producer',{'g':r('g')}),
                              bind('close',prim('group_close',r('g'))),{'op':'join','group':r('g'),'target':'rows'},end(r('rows'))),
                producer=D({'g':'group'},'text',{'op':'wait','event':'delay','target':'wait','timeout':c(2)},
                           spawn(r('g'),'leaf',{'n':c(17)}),end(c('producer'))),
                leaf=D({'n':'i64'},'i64',end(prim('mul',r('n'),c(2)))))
        e=Engine(p);rows=e.call();self.assertEqual([row['value'] for row in rows],['producer',34])
        self.assertEqual(e.metrics['spawns'],2);self.assertTrue(all(row['status']=='returned' for row in rows))
        self.assertFalse(e.contexts);self.assertEqual(e.result(e.last_context)['time'],2)

    def test_dynamic_group_empty_partial_failure_cancel_and_backpressure(self):
        def source(n,capacity):
            return graph('main',main=D({},'any',bind('g',prim('group_new',c(1),c(capacity))),bind('i',c(0)),
                         keep(prim('lt',r('i'),c(n)),spawn(r('g'),'leaf',{'n':r('i')},'ticket'),
                              once(prim('eq',r('i'),c(1)),bind('cancel',prim('group_cancel',r('g'),r('ticket')))),
                              bind('i',prim('add',r('i'),c(1)))),bind('closed',prim('group_close',r('g'))),
                         {'op':'join','group':r('g'),'target':'rows'},end(r('rows'))),
                         leaf=D({'n':'i64'},'i64',{'op':'wait','event':'delay','target':'wait','timeout':c(1)},
                                end(prim('div',c(10),r('n')))))
        e=Engine(source(0,2));self.assertEqual(e.call(),[])
        e=Engine(source(3,5));rows=e.call();self.assertEqual([x['status'] for x in rows],['error','cancelled','returned'])
        self.assertEqual(rows[0]['error']['code'],'E_DIV_ZERO');self.assertEqual(rows[2]['value'],5)
        self.assertFalse(e.contexts)
        e=Engine(source(3,0));cid=e.submit();e.run();self.assertEqual(e.result(cid)['error']['code'],'E_BACKPRESSURE')
        self.assertFalse(e.contexts)

    def test_atomic_trap_no_commit_and_nested_def_carries_transaction(self):
        cells=CellStore();cells.create('a',1);cells.create('b',9)
        helper=D({},'i64',bind('a',prim('cell_read',c('a'))),bind('b',prim('cell_read',c('b'))),
                 bind('wa',prim('cell_write',c('a'),prim('add',r('a'),c(1)))),
                 bind('wb',prim('cell_write',c('b'),prim('sub',r('b'),c(1)))),end(prim('add',r('a'),r('b'))))
        p=graph('main',main=D({},'i64',{'op':'atomic','body':[bind('result',call('helper'))]},end(r('result'))),helper=helper)
        e=Engine(p,cells=cells);self.assertEqual(e.call(),10);self.assertEqual((cells.read('a'),cells.read('b')),(2,8))
        self.assertEqual(len(e.commit_receipts),1);self.assertEqual(set(e.commit_receipts[0]['writes']),{'a','b'})
        helper['body'].insert(-1,bind('trap',prim('div',c(1),c(0))))
        e=Engine(p,cells=cells);cid=e.submit();e.run();self.assertEqual(e.result(cid)['error']['code'],'E_DIV_ZERO')
        self.assertEqual((cells.read('a'),cells.read('b')),(2,8));self.assertEqual(e.commit_receipts,[])

    def test_external_type_guard_and_runtime_trap_not_host_coercion(self):
        p=graph('main',main=D({'n':'i64'},'i64',end(prim('add',r('n'),c(1)))))
        with self.assertRaises(EngineError) as caught:Engine(p).submit(args={'n':True})
        self.assertEqual(caught.exception.code,'E_TYPE')
        e=Engine(p);cid=e.submit(args={'n':(1<<63)-1});e.run();self.assertEqual(e.result(cid)['error']['code'],'E_OVERFLOW')
        self.assertFalse(e.contexts);e.release_result(cid);self.assertEqual(e.collect()['live'],0)

    def test_cancel_deep_recursive_chain_uses_iterative_context_cleanup(self):
        p=graph('main',main=D({'n':'i64'},'i64',once(prim('lt',r('n'),c(1)),end(c(0))),
                end(call('main',n=prim('sub',r('n'),c(1))))))
        e=Engine(p);deep=e.submit(args={'n':2000});e.run(max_steps=15000)
        self.assertGreater(len(e.contexts),1000)
        self.assertTrue(e.cancel(deep));self.assertFalse(e.contexts)
        self.assertEqual(e.result(deep)['status'],'cancelled');e.release_result(deep);self.assertEqual(e.collect()['live'],0)


    def test_dynamic_expansion_preflight_fails_closed_without_host_allocation_explosion(self):
        p=graph('main',main=D({'n':'i64'},'i64',bind('s',c('x')),bind('i',c(0)),
                keep(prim('lt',r('i'),r('n')),bind('s',prim('concat',r('s'),r('s'))),bind('i',prim('add',r('i'),c(1)))),
                end(prim('len',r('s')))))
        e=Engine(p);self.assertEqual(e.call(args={'n':3}),8)
        cid=e.submit(args={'n':40});e.run();row=e.result(cid)
        self.assertEqual((row['status'],row['error']['code']),('error','E_RESOURCE'))
        self.assertFalse(e.contexts)
        # The host DAG is small but denotes 2**30 logical leaves. Admission
        # must count logical appearances before copying this argument.
        q=graph('main',main=D({'value':'any'},'i64',end(c(1))))
        dag=0
        for _ in range(30):dag=[dag,dag]
        with self.assertRaises(EngineError) as caught:Engine(q).submit(args={'value':dag})
        self.assertEqual(caught.exception.code,'E_RESOURCE')

    def test_unexpected_host_exception_marks_error_and_closes_context(self):
        p=graph('main',main=D({},'any',end(prim('fault'))))
        specs={'fault':{'arity':0,'returns':'any','effect':'external'}}
        def bad(*_):raise RuntimeError('unexpected provider failure')
        e=Engine(p,primitives=specs,hosts={'fault':bad});cid=e.submit();e.run()
        self.assertEqual(e.result(cid)['status'],'error')
        self.assertEqual(e.result(cid)['error']['code'],'E_RUNTIME')
        self.assertFalse(e.contexts)


    def test_expired_ancestor_cannot_start_external_action_through_new_helper(self):
        p=graph('main',main=D({},'any',{'op':'wait','event':'late','target':'reply'},end(call('child'))),
                child=D({},'any',end(prim('host_call'))))
        requests=[]
        specs={'host_call':{'arity':0,'returns':'any','effect':'external'}}
        e=Engine(p,primitives=specs,hosts={'host_call':lambda *_:requests.append('unexpected')})
        cid=e.submit();e.run();e.expire(cid,ttl=20)
        e.post(cid,'late',None,delay=1,allow_expired=True);e.run()
        self.assertEqual(e.result(cid)['error']['code'],'E_EXPIRED')
        self.assertEqual(requests,[]);self.assertFalse(e.contexts)


if __name__=='__main__':unittest.main()
