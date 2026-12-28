"""Independent task-6 expectations and actual process/restart evidence.

All business expectations here are authored from the agreed/V2 timing contract,
not by reading graph code or using actual outcomes as the expected values.
The provider's balance and debit/request rows are a separate SQLite database.
"""
from copy import deepcopy
import json
from pathlib import Path
import random
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from examples.payment_graph import build,request,cancel_at
from examples.payment_provider import PaymentService
from runtime.durability import DurableRuntime,DurableError
from runtime.versioning import VersionStore
from runtime.checker import check

PROJECT=Path(__file__).resolve().parents[1]


def front(runtime,root='a'):
    values=[o for o in runtime.outputs(root) if o['name'].startswith('view.')]
    assert len(values)==1,values
    return values[0]


def names(runtime,root='a'):return [(o['name'],o['time']) for o in runtime.outputs(root)]
def request_times(service,key='o'):return [x['first_time'] for x in service.requests() if x['key']==key]


def run_virtual(plans, *, safe=True,timer_error=False,stop=None,dedup=True,graph=None,override=None,until=15000):
    with PaymentService(':memory:',dedup=dedup) as s,DurableRuntime(':memory:',s) as r:
        s.plan('o',plans,override_receipt=override);r.publish(graph if graph is not None else build());r.start('a',request(safe=safe,timer_error=timer_error))
        if stop is not None:cancel_at(r,'a',stop)
        r.run_until(until)
        return {'front':front(r),'outputs':r.outputs('a'),'times':request_times(s),'balance':s.balance,'debits':s.debits(),
                'contexts':r.contexts('a'),'operations':r.operations('a'),'receipts':r.receipts('a'),'root':r.root('a'),'intents':r.intents('a')}


class PaymentOracleTests(unittest.TestCase):
    def test_old_v2_timing_oracle_and_independent_balance(self):
        cases=[
            ('four-second-success',[(4000,'paid')]*3,{},'view.paid',4000,[0,3000],998800,'confirmed'),
            *[(f'late-{kind}',[(3300,kind),(900,'paid')],{},'view.paid',3900,[0,3000],998800,'confirmed') for kind in ('failed','network','pending409','declined')],
            ('lost-all',[(None,'paid')]*3,{},'view.unknown',9000,[0,3000,6000],998800,'unknown'),
            ('unsafe-one',[(None,'paid')],{'safe':False},'view.unknown',3000,[0],998800,'unknown'),
            ('decline',[(10,'declined')],{},'view.declined',10,[0],1000000,'failed'),
            ('failure',[(20,'failed')],{},'view.unknown',20,[0],1000000,'unknown'),
            ('timer-failure',[(800,'paid')],{'timer_error':True},'view.unknown',0,[0],998800,'confirmed'),
            ('backoff',[(100,'network'),(200,'pending409'),(20,'paid')],{},'view.paid',820,[0,350,800],998800,'confirmed'),
            ('unsafe-409',[(1,'pending409')],{'safe':False},'view.unknown',251,[0],1000000,'unknown'),
            ('cancel-wins',[(3000,'paid')],{'stop':3000},'view.cancelled',3000,[0],998800,'confirmed'),
            ('paid-wins-timeout',[(3000,'paid')],{},'view.paid',3000,[0],998800,'confirmed'),
            ('cancel-while-retrying',[(4000,'paid'),(900,'paid')],{'stop':3200},'view.cancelled',3200,[0,3000],998800,'confirmed'),
            ('third-late',[(None,'paid'),(None,'paid'),(5000,'paid')],{},'view.unknown',9000,[0,3000,6000],998800,'confirmed'),
            ('wrong-receipt',[(4000,'paid'),(1110,'paid')],{'override':{'key':'different'}},'view.unknown',4110,[0,3000],998800,'unknown'),
            ('decline-after-unconfirmed-debit',[(None,'paid'),(100,'declined')],{},'view.unknown',3100,[0,3000],998800,'unknown'),
        ]
        for name,plan,opts,label,when,times,balance,status in cases:
            with self.subTest(name=name):
                result=run_virtual(plan,**opts)
                self.assertEqual((result['front']['name'],result['front']['time']),(label,when))
                self.assertEqual(result['times'],times);self.assertEqual(result['balance'],balance)
                self.assertEqual([x['status'] for x in result['operations']],[status])
                self.assertEqual(result['root']['state'],None)
                self.assertTrue(all(x['phase']=='Closed' for x in result['contexts']))
                self.assertTrue(all(x['local_live']==0 for x in result['intents']))
        a=run_virtual([(4000,'paid')]*3);self.assertIn(('reconcile.late',7000),[(o['name'],o['time']) for o in a['outputs']])
        b=run_virtual([(None,'paid'),(None,'paid'),(5000,'paid')]);self.assertIn(('reconcile.late',11000),[(o['name'],o['time']) for o in b['outputs']])
        self.assertEqual(b['root']['reconcile']['front'],'unknown')
        self.assertEqual(b['root']['reconcile']['known'],'confirmed')

    def test_negative_control_operation_key_dedup_disabled(self):
        plan=[(None,'paid')]*3
        yes,no=run_virtual(plan),run_virtual(plan,dedup=False)
        self.assertEqual(yes['front'],no['front'])
        self.assertEqual(yes['times'],no['times'])
        self.assertEqual((len(yes['debits']),yes['balance']),(1,998800))
        self.assertEqual((len(no['debits']),no['balance']),(3,996400))
        self.assertEqual({x['key'] for x in no['debits']},{'o'})

    def test_distinct_paid_receipts_without_operation_dedup_are_conflict_not_duplicate(self):
        yes=run_virtual([(4000,'paid')]*3)
        no=run_virtual([(4000,'paid')]*3,dedup=False)
        self.assertEqual(yes['front']['name'],'view.paid');self.assertEqual(no['front']['name'],'view.paid')
        self.assertEqual((len(yes['debits']),yes['balance'],yes['operations'][0]['status']),(1,998800,'confirmed'))
        self.assertEqual((len(no['debits']),no['balance'],no['operations'][0]['status']),(2,997600,'conflict'))
        self.assertEqual({x['envelope']['receipt_id'] for x in no['receipts']},{'1','2'})

    def test_only_json_mutations_change_limit_late_priority_and_backoff(self):
        reduced=run_virtual([(None,'paid')]*3,graph=build(limit=2))
        self.assertEqual(reduced['times'],[0,3000]);self.assertEqual(reduced['front']['time'],6000)
        no_late=run_virtual([(4000,'paid')]*3,graph=build(limit=2,late_success=False))
        self.assertEqual((no_late['front']['name'],no_late['front']['time']),('view.unknown',6000))
        paid_first=run_virtual([(3000,'paid')],stop=3000,graph=build(paid_priority=0))
        self.assertEqual(paid_first['front']['name'],'view.paid')
        slow=run_virtual([(1,'network'),(2,'paid')],graph=build(backoff_ms=500))
        self.assertEqual(slow['front']['time'],503)

    def test_duplicate_delivery_same_identity_cannot_duplicate_output_or_debit(self):
        with PaymentService(':memory:') as s,DurableRuntime(':memory:',s) as r:
            s.plan('o',[(10,'paid')]);r.publish(build());r.start('a',request());r.run_until(50)
            before=r.outputs('a');receipt=s.receipts()[0]['id'];s.replay_delivery(receipt);r.run_until(100)
            self.assertEqual(r.outputs('a'),before);self.assertEqual(len(r.receipts('a')),1)
            self.assertEqual((len(s.debits()),s.balance),(1,998800))

    def test_interleaved_roots_keep_original_receipt_identity(self):
        with PaymentService(':memory:') as s,DurableRuntime(':memory:',s) as r:
            s.plan('a',[(4000,'paid'),(None,'paid')]);s.plan('b',[(None,'paid'),(1600,'paid')])
            r.publish(build());r.start('root-a',request('a'));r.start('root-b',request('b'));r.run_until(15000)
            self.assertEqual((front(r,'root-a')['value']['key'],front(r,'root-a')['time']),('a',4000))
            self.assertEqual((front(r,'root-b')['value']['key'],front(r,'root-b')['time']),('b',4600))
            self.assertEqual({x['key'] for x in s.debits()},{'a','b'});self.assertEqual(s.balance,997600)

    def test_expired_context_cannot_initiate_new_effect_even_if_graph_mutated(self):
        # An invalid policy attempts to start another active round when an
        # expired success arrives. Generic lifecycle gate must stop it.
        graph=build();defs=graph['defs'];body=defs['Payment.receipt']['body']
        from examples.build_examples import call,ref,end,prim,array,const
        # Insert an early conditional before ordinary receipt routing.
        from examples.build_examples import once
        body.insert(0,once(prim('eq',prim('get',ref('event'),const('phase')),const('Expired')),[
            end(call('Payment.attempt',state=ref('state'),round=const(77),prefix=array()))]))
        with PaymentService(':memory:') as s,DurableRuntime(':memory:',s) as r:
            s.plan('o',[(4000,'paid')]*3);r.publish(graph);r.start('a',request());r.run_until(3500)
            before=r.root('a')
            with self.assertRaisesRegex(DurableError,'cannot initiate work'):
                r.run_until(4000)
            self.assertEqual(r.root('a'),before);self.assertEqual(request_times(s),[0,3000]);self.assertEqual(r.outputs('a'),[])

    def test_old_noncooperative_lease_is_quarantined_not_falsely_released(self):
        with PaymentService(':memory:') as s,DurableRuntime(':memory:',s) as r:
            s.plan('o',[(None,'paid'),(100,'paid')],stuck=[0]);r.publish(build());r.start('a',request());r.run_until(10000)
            self.assertEqual(front(r)['time'],3100)
            leases={x['ctx']:x for x in r.leases('a')};self.assertEqual(leases[1]['status'],'quarantined')
            self.assertEqual(leases[1]['stop_requested'],3100);self.assertEqual(leases[1]['watch_due'],8100)
            self.assertIsNone(leases[1]['released_at']);self.assertEqual(leases[2]['released_at'],3100)
            timer=next(e for e in r.events('a') if e['kind']=='timeout' and e['ctx']==1)
            self.assertEqual((timer['status'],timer['processed_at']),('consumed',3000))
            self.assertEqual(s.leases()[0]['status'],'quarantined')
            self.assertEqual((len(s.debits()),s.balance),(1,998800))

    def test_isolated_stuck_lease_terminates_real_child_and_waits_for_ack(self):
        with PaymentService(':memory:') as s,DurableRuntime(':memory:',s) as r:
            s.plan('o',[(None,'paid'),(100,'paid')],stuck=[0],isolated=[0]);r.publish(build());r.start('a',request());r.run_until(8099)
            first=next(x for x in r.leases('a') if x['ctx']==1);child=s._children[first['intent']]
            self.assertIsNone(child.poll());self.assertEqual(first['status'],'stopping');self.assertIsNone(first['released_at'])
            r.run_until(8100);watched=next(x for x in r.leases('a') if x['ctx']==1)
            self.assertEqual(watched['status'],'terminating');self.assertEqual(watched['terminate_requested'],8100)
            self.assertEqual(child.poll(),-signal.SIGTERM);self.assertIsNone(watched['released_at'])
            r.run_until(8101);released=next(x for x in r.leases('a') if x['ctx']==1)
            self.assertEqual((released['status'],released['released_at']),('released',8101))
            self.assertEqual(released['evidence']['exit_code'],-signal.SIGTERM)
            self.assertEqual(released['evidence']['proof'],'observed child exit')
            self.assertEqual(front(r)['time'],3100);self.assertEqual(s.balance,998800)

    def test_ttl_releases_old_context_and_preserves_unknown_reconciliation(self):
        with PaymentService(':memory:') as s,DurableRuntime(':memory:',s) as r:
            s.plan('o',[(None,'paid')]*3);v=r.publish(build(ttl_ms=1000));r.start('a',request());r.run_until(4000)
            ctx={c['token']:c for c in r.contexts('a')};self.assertEqual(ctx[1]['phase'],'Closed');self.assertEqual(ctx[1]['closed'],4000)
            self.assertEqual(ctx[2]['phase'],'Active');self.assertEqual(r.intents('a')[0]['local_live'],0)
            self.assertEqual(r.operations('a')[0]['status'],'unknown')
            r.publish(build(policy='other'));self.assertNotIn(v,r.collect_versions())
            r.run_until(15000);self.assertEqual(front(r)['name'],'view.unknown');self.assertIsNone(r.root('a')['state'])
            self.assertEqual(r.operations('a')[0]['status'],'unknown');self.assertNotIn(v,r.collect_versions());self.assertEqual(s.balance,998800)

    def test_late_after_attempt_ttl_reconciles_without_new_retry(self):
        # Old attempt closes at t=4000, then its receipt arrives t=5000.
        # Reconciliation knows the effect committed; it must not cause a new
        # business action from the closed context. Foreground remains distinct.
        result=run_virtual([(5000,'paid'),(None,'paid'),(None,'paid')],graph=build(ttl_ms=1000))
        self.assertEqual(result['times'],[0,3000]);self.assertEqual(result['balance'],998800)
        self.assertEqual(result['operations'][0]['status'],'confirmed')
        self.assertIn(('reconcile.late',5000),[(o['name'],o['time']) for o in result['outputs']])
        self.assertEqual(result['front']['name'],'view.unknown')

    def test_200_key_order_permutations_use_same_graph_semantics(self):
        rng=random.Random(291862);original=build()
        def permute(x):
            if isinstance(x,dict):
                items=list(x.items());rng.shuffle(items);return {k:permute(v) for k,v in items}
            if isinstance(x,list):return [permute(v) for v in x]
            return x
        expected=None
        for _ in range(200):
            r=run_virtual([(3300,'failed'),(900,'paid')],graph=permute(original))
            actual=(r['front'],r['times'],r['balance'])
            if expected is None:expected=actual
            self.assertEqual(actual,expected)
        self.assertEqual(expected[0]['time'],3900);self.assertEqual(expected[1],[0,3000]);self.assertEqual(expected[2],998800)


class RealRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp=TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.j=Path(self.temp.name)/'journal.db';self.s=Path(self.temp.name)/'service.db'
    def initialize(self,plan,*,graph=None):
        with PaymentService(self.s) as s,DurableRuntime(self.j,s) as r:
            s.plan('o',plan);r.publish(graph if graph is not None else build());r.start('a',request())
    def worker(self,until,*args):
        cmd=[sys.executable,'-m','examples.durability_worker','--journal',str(self.j),'--service',str(self.s),'--until',str(until),*map(str,args)]
        result=subprocess.run(cmd,cwd=PROJECT,text=True,capture_output=True,timeout=45)
        return result
    def assert_worker_ok(self,result):self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def test_actual_process_killed_virtual_5000_and_third_receipt_at_11000(self):
        self.initialize([(None,'paid'),(None,'paid'),(5000,'paid')])
        killed=self.worker(5000,'--kill-after');self.assertEqual(killed.returncode,-signal.SIGKILL,killed.stderr)
        with PaymentService(self.s) as s,DurableRuntime(self.j,s) as r:
            self.assertEqual(r.now,5000);self.assertEqual(request_times(s),[0,3000]);self.assertEqual(s.balance,998800)
            self.assertEqual(r.outputs('a'),[]);self.assertEqual(r.operations('a')[0]['status'],'unknown')
        self.assert_worker_ok(self.worker(10000))
        with PaymentService(self.s) as s,DurableRuntime(self.j,s) as r:
            self.assertEqual(front(r)['time'],9000);self.assertEqual(r.operations('a')[0]['status'],'unknown')
            self.assertEqual(s.next_due(),11000);self.assertIsNone(r.root('a')['state'])
        self.assert_worker_ok(self.worker(15000))
        with PaymentService(self.s) as s,DurableRuntime(self.j,s) as r:
            self.assertEqual(names(r),[('view.unknown',9000),('reconcile.unknown',9000),('reconcile.late',11000)])
            self.assertEqual(request_times(s),[0,3000,6000]);self.assertEqual((len(s.debits()),s.balance),(1,998800))
            self.assertEqual(r.operations('a')[0]['status'],'confirmed')
            self.assertEqual(r.root('a')['reconcile']['front'],'unknown')

    def test_actual_downtime_until_receipt_does_not_backdate_or_reissue_known_operation(self):
        self.initialize([(11000,'paid'),(None,'network'),(100,'paid')])
        self.assertEqual(self.worker(5000,'--kill-after').returncode,-signal.SIGKILL)
        # The local graph is not running. Independently scheduled host receipt
        # is available at virtual 11000, before the restart consumes old timers.
        with PaymentService(self.s) as s:
            self.assertEqual(s.next_due(),11000);self.assertEqual(len(s.pending(11000)),1)
            self.assertEqual(request_times(s),[0,3000]);self.assertEqual(s.balance,998800)
        self.assert_worker_ok(self.worker(16000,'--resume-at',11000))
        with PaymentService(self.s) as s,DurableRuntime(self.j,s) as r:
            self.assertEqual(request_times(s),[0,3000]) # no backdated or post-confirmation submission
            self.assertEqual((len(s.debits()),s.balance),(1,998800))
            self.assertEqual(r.operations('a')[0]['status'],'confirmed')
            self.assertIn(('reconcile.late',11000),names(r));self.assertEqual(front(r)['name'],'view.unknown')
            suppressed=[i for i in r.intents('a') if i['status']=='suppressed']
            self.assertEqual(len(suppressed),1);self.assertEqual(suppressed[0]['created'],11000)

    def test_single_dispatcher_lock_fails_closed_and_actual_kill_releases_it(self):
        self.initialize([(100,'paid')])
        with PaymentService(self.s) as s,DurableRuntime(self.j,s) as active:
            with self.assertRaisesRegex(DurableError,'already has an active writer'):
                DurableRuntime(self.j,s)
            self.assertEqual(active.now,0);self.assertEqual(s.requests(),[])
        self.assertEqual(self.worker(0,'--kill-after').returncode,-signal.SIGKILL)
        self.assert_worker_ok(self.worker(1000)) # kernel released the writer lock on actual process death
        with PaymentService(self.s) as s,DurableRuntime(self.j,s) as r:
            self.assertEqual(front(r)['name'],'view.paid');self.assertEqual(len(s.debits()),1)

    def test_real_exit_mid_local_write_rolls_back_event_and_intent(self):
        self.initialize([(100,'paid')])
        failed=self.worker(0,'--fault','before_event_commit');self.assertEqual(failed.returncode,71,failed.stderr)
        with PaymentService(self.s) as s,DurableRuntime(self.j,s) as r:
            self.assertEqual(s.requests(),[]);self.assertEqual(r.intents('a'),[]);self.assertEqual(len(r.contexts('a')),1)
            self.assertEqual(r.root('a')['state'],request());self.assertEqual(r.outputs('a'),[])
            self.assertEqual(r.db.execute("SELECT status FROM inbox WHERE id='start:a'").fetchone()[0],'pending')
        self.assert_worker_ok(self.worker(1000))
        with PaymentService(self.s) as s,DurableRuntime(self.j,s) as r:
            self.assertEqual(front(r)['name'],'view.paid');self.assertEqual((len(s.requests()),len(s.debits())),(1,1))

    def test_real_exit_after_external_effect_before_local_mark_retry_same_intent(self):
        self.initialize([(100,'paid')])
        failed=self.worker(0,'--fault','after_external_submit');self.assertEqual(failed.returncode,71,failed.stderr)
        with PaymentService(self.s) as s,DurableRuntime(self.j,s) as r:
            self.assertEqual((len(s.requests()),len(s.debits()),s.balance),(1,1,998800))
            self.assertEqual(r.intents('a')[0]['status'],'pending');first=s.requests()[0]['id']
        self.assert_worker_ok(self.worker(1000))
        with PaymentService(self.s) as s,DurableRuntime(self.j,s) as r:
            self.assertEqual((len(s.requests()),len(s.debits()),s.balance),(1,1,998800))
            self.assertEqual(s.requests()[0]['id'],first);self.assertEqual(front(r)['name'],'view.paid')

    def test_real_exit_ingress_before_commit_and_after_commit_before_ack(self):
        self.initialize([(100,'paid')]);self.assert_worker_ok(self.worker(0))
        before=self.worker(100,'--fault','before_receipt_commit');self.assertEqual(before.returncode,71,before.stderr)
        with PaymentService(self.s) as s,DurableRuntime(self.j,s) as r:
            self.assertEqual(r.receipts('a'),[]);self.assertEqual(s.next_due(),100);self.assertEqual(r.outputs('a'),[])
        after=self.worker(100,'--fault','after_receipt_commit');self.assertEqual(after.returncode,71,after.stderr)
        with PaymentService(self.s) as s,DurableRuntime(self.j,s) as r:
            self.assertEqual(len(r.receipts('a')),1);self.assertEqual(s.next_due(),100);self.assertEqual(r.outputs('a'),[])
        self.assert_worker_ok(self.worker(1000))
        with PaymentService(self.s) as s,DurableRuntime(self.j,s) as r:
            self.assertEqual(len(r.receipts('a')),1);self.assertEqual(len(r.outputs('a')),1);self.assertEqual(s.next_due(),None)
            self.assertEqual((len(s.debits()),s.balance),(1,998800))

    def test_version_export_pin_survives_store_reclaim_and_process_reopen(self):
        definitions=build();vs=VersionStore(definitions,validator=check)
        with PaymentService(self.s) as s,DurableRuntime(self.j,s) as r:
            s.plan('o',[(None,'paid'),(None,'paid'),(5000,'paid')]);s.plan('new',[(None,'paid')])
            old=r.publish(vs);r.start('a',request());r.run_until(1000)
            new_definition=build(limit=1,policy='v2')['defs']['Payment.initial']
            self.assertEqual(vs.bind(['defs','Payment.initial'],new_definition,expected_version=1),2)
            latest=r.publish(vs);self.assertNotEqual(old,latest);self.assertEqual(vs.collect()['removed'],[1])
            self.assertNotIn(old,r.collect_versions());r.start('b',request('new'));r.run_until(10000)
            self.assertEqual(request_times(s,'o'),[0,3000,6000]);self.assertEqual(request_times(s,'new'),[1000])
            self.assertEqual(front(r,'a')['time'],9000);self.assertEqual(front(r,'b')['time'],4000)
            self.assertEqual(r.root('a')['reconcile']['policy'],'v1');self.assertEqual(r.root('b')['reconcile']['policy'],'v2')
            self.assertNotIn(old,r.collect_versions())  # Unknown operation still pins independent old snapshot.
        self.assert_worker_ok(self.worker(15000))
        with PaymentService(self.s) as s,DurableRuntime(self.j,s) as r:
            self.assertEqual(r.operations('a')[0]['status'],'confirmed');self.assertEqual(r.root('a')['reconcile']['policy'],'v1')
            self.assertEqual(r.operations('b')[0]['status'],'unknown');self.assertIn(old,r.collect_versions())
            self.assertEqual([v['id'] for v in r.versions()],[latest]);self.assertEqual(s.balance,997600)


if __name__=='__main__':unittest.main()
