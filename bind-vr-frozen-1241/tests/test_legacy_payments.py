"""Independent migration verification against fixed original V2 payment outcomes.

Runs the new JSON graph, DurableRuntime and independent simulated service.
No assertion computes expected behavior by executing the old interpreter.
"""
import tempfile
from pathlib import Path
import unittest

from runtime.durability import DurableRuntime
from examples.payment_provider import PaymentService
from examples.payment_graph import build,request,cancel_at


class LegacyPaymentOracle(unittest.TestCase):
    def invoke(self,plan,*,safe=True,stop=None,dedup=True,override=None,timer_error=False,**config):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            with PaymentService(p/"service.db",dedup=dedup) as service, DurableRuntime(p/"journal.db",service) as rt:
                service.plan("o",plan,override_receipt=override)
                version=rt.publish(build(**config))
                rt.start("root",request("o",safe,timer_error),version=version)
                if stop is not None:cancel_at(rt,"root",stop)
                rt.run_until(16000)
                out=rt.outputs("root")
                fronts=[o for o in out if o["name"].startswith("view.")]
                self.assertEqual(len(fronts),1,out)
                self.assertTrue(all(c["phase"]=="Closed" for c in rt.contexts("root")))
                return fronts[0],out,service.requests(),service.debits(),service.balance

    def check_front(self,plan,reason,time,count,**opts):
        f,out,requests,debits,balance=self.invoke(plan,**opts)
        self.assertEqual(f["name"],"view."+reason)
        if time is not None:self.assertEqual(f["time"],time)
        self.assertEqual(len(requests),count)
        return f,out,requests,debits,balance

    def test_legacy_core_temporal_and_financial_oracle(self):
        # P01: first slow success is accepted from expired prior round.
        f,out,req,deb,bal=self.check_front([(4000,"paid")]*3,"paid",4000,2)
        self.assertEqual([x["first_time"] for x in req],[0,3000])
        self.assertEqual(f["value"]["receipt"],1)
        self.assertIn(("reconcile.late",7000),[(x["name"],x["time"]) for x in out])
        self.assertEqual((len(deb),bal),(1,998800))
        # P02: late failures cannot terminate the newer attempt.
        for stale in ("failed","network","pending409","declined"):
            with self.subTest(stale=stale):
                self.check_front([(3300,stale),(900,"paid")],"paid",3900,2)
        # P03: actual independently observed debit once despite three requests.
        f,out,req,deb,bal=self.check_front([(None,"paid")]*3,"unknown",9000,3)
        self.assertEqual(len({(x["key"],str(x["payload"])) for x in req}),1)
        self.assertEqual((len(deb),bal),(1,998800))
        self.assertIn(("reconcile.unknown",9000),[(x["name"],x["time"]) for x in out])
        # P04–P08
        self.check_front([(None,"paid")],"unknown",None,1,safe=False)
        self.check_front([(10,"declined")],"declined",10,1)
        f,_,_,_,_=self.check_front([(20,"failed")],"unknown",20,1)
        self.assertEqual(f["value"]["source"],"charge")
        f,_,_,_,_=self.check_front([(800,"paid")],"unknown",0,1,timer_error=True)
        self.assertEqual(f["value"]["source"],"timer")
        _,_,req,_,_=self.check_front([(100,"network"),(200,"pending409"),(20,"paid")],"paid",820,3)
        self.assertEqual([x["first_time"] for x in req],[0,350,800])
        self.check_front([(1,"pending409")],"unknown",None,1,safe=False)
        # P09/P10 generic lease/watch lifecycle isolated in a separate test.
        f,out,_,_,_=self.check_front([(3000,"paid")],"cancelled",3000,1,stop=3000)
        self.assertIn(("reconcile.cancelled",3000),[(x["name"],x["time"]) for x in out])
        self.assertTrue(any(x["name"]=="reconcile.late" for x in out))
        self.check_front([(3000,"paid")],"paid",3000,1)
        self.check_front([(4000,"paid"),(900,"paid")],"cancelled",3200,2,stop=3200)
        _,out,_,_,_=self.check_front([(None,"paid"),(None,"paid"),(5000,"paid")],"unknown",9000,3)
        self.assertIn(("reconcile.late",11000),[(x["name"],x["time"]) for x in out])
        self.check_front([(4000,"paid"),(1110,"paid")],"unknown",4110,2,override={"key":"different"})

    def test_legacy_stuck_resource_quarantine_and_isolated_confirmed_release(self):
        for isolated in ([],[0]):
            with self.subTest(isolated=isolated),tempfile.TemporaryDirectory() as d:
                p=Path(d)
                with PaymentService(p/"s.db") as service,DurableRuntime(p/"j.db",service) as rt:
                    service.plan("o",[(None,"paid"),(100,"paid")],stuck=[0],isolated=isolated)
                    rt.start("a",request(),version=rt.publish(build()))
                    rt.run_until(10000)
                    front=[x for x in rt.outputs("a") if x["name"].startswith("view.")]
                    self.assertEqual([(x["name"],x["time"]) for x in front],[("view.paid",3100)])
                    leases={x["ctx"]:x for x in rt.leases("a")}
                    self.assertEqual(leases[1]["stop_requested"],3100)
                    self.assertEqual(leases[1]["watch_due"],8100)
                    self.assertEqual(leases[2]["released_at"],3100)
                    # VR timers are journal events, not external leased
                    # worker objects. Verify the first timer's consumption
                    # rather than invent a timer-release receipt.
                    timer=[x for x in rt.events("a") if x["kind"]=="timeout" and x["ctx"]==1]
                    self.assertEqual(len(timer),1)
                    self.assertEqual(timer[0]["processed_at"],3000)
                    self.assertEqual(timer[0]["status"],"consumed")
                    if isolated:
                        self.assertEqual(leases[1]["status"],"released")
                        self.assertEqual(leases[1]["terminate_requested"],8100)
                        self.assertEqual(leases[1]["released_at"],8101)
                        self.assertEqual(leases[1]["evidence"]["proof"],"observed child exit")
                        self.assertEqual(leases[1]["evidence"]["exit_code"],-15)
                    else:
                        self.assertEqual(leases[1]["status"],"quarantined")
                        self.assertIsNone(leases[1]["released_at"])
                        self.assertIsNone(leases[1]["terminate_requested"])
                    self.assertEqual(len(service.debits()),1)

    def test_legacy_multi_root_isolation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            with PaymentService(p/"s.db") as service, DurableRuntime(p/"j.db",service) as rt:
                service.plan("a",[(4000,"paid"),(None,"paid")])
                service.plan("b",[(None,"paid"),(1600,"paid")])
                version=rt.publish(build())
                rt.start("a",request("a"),version=version)
                rt.start("b",request("b"),version=version)
                rt.run_until(15000)
                for root,expected in (("a",4000),("b",4600)):
                    f=[x for x in rt.outputs(root) if x["name"].startswith("view.")]
                    self.assertEqual(len(f),1)
                    self.assertEqual((f[0]["name"],f[0]["value"]["key"],f[0]["time"]),("view.paid",root,expected))
                self.assertEqual({x["key"] for x in service.debits()},{"a","b"})

    def test_legacy_config_mutations_and_independent_negative_dedup(self):
        self.check_front([(None,"paid")]*3,"unknown",6000,2,limit=2)
        self.check_front([(4000,"paid")]*2,"unknown",6000,2,limit=2,late_success=False)
        self.check_front([(3000,"paid")],"paid",3000,1,stop=3000,paid_priority=0)
        self.check_front([(1,"network"),(2,"paid")],"paid",503,2,backoff_ms=500)
        _,_,_,deb,bal=self.check_front([(None,"paid")]*3,"unknown",9000,3,dedup=False)
        self.assertEqual((len(deb),bal),(3,996400))


if __name__=="__main__":unittest.main()
