"""Native port of the 19 frozen VR durability tests.

The Python import is ONLY the unchanged graph fixture factory (no Engine,
DurableRuntime or PaymentService is used to evaluate results). All graph
execution, journal writes, effect debits, subprocess/lease control and
recovery run in the native C++ worker. Disk tests additionally inspect the
two actual SQLite files independently of native report serialization.
"""
from copy import deepcopy
import json
import os
from pathlib import Path
import random
import signal
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT=Path(__file__).resolve().parents[1]
REF=Path(os.environ.get("BIND_VR_REFERENCE",ROOT.parent/"bind-vr-frozen-1241")).resolve()
BIN=Path(os.environ.get("BIND_DURABLE_WORKER",ROOT/"build/native-durability-worker")).resolve()
sys.path.insert(0,str(REF))
from examples.payment_graph import build,request
from examples.build_examples import call,ref,end,prim,array,const,once

def command(op,**kw):return dict(op=op,**kw)
def plan(entries,key="o",**kw):return command("plan",key=key,entries=entries,**kw)
def publish(graph=None):return command("publish",graph=graph if graph is not None else build())
def start(root="a",state=None):return command("start",root=root,state=state if state is not None else request())
def run(until):return command("run",until=until)
def report(root="a"):return command("report",root=root)
def provider():return command("provider")
def cancel(root,when):return command("post",root=root,kind="cancel",payload={},at=when,priority=1,event_id=f"cancel:{root}:{when}")

def invoke(commands=None,*,journal=":memory:",service=":memory:",dedup=True,args=(),expected=0):
    argv=[str(BIN),"--journal",str(journal),"--service",str(service)]
    if not dedup:argv.append("--no-dedup")
    argv.extend(map(str,args))
    r=subprocess.run(argv,input=None if commands is None else json.dumps(commands,ensure_ascii=False),cwd=ROOT,text=True,capture_output=True,timeout=90)
    if r.returncode!=expected:raise AssertionError(f"return code {r.returncode}, expected {expected}: {r.stdout[:1600]} {r.stderr[:1600]}")
    if expected:return r
    data=json.loads(r.stdout)
    assert data["ok"] is True
    return data["results"]

def front(r): 
    rows=[o for o in r["outputs"] if o["name"].startswith("view.")]
    assert len(rows)==1,rows
    return rows[0]
def names(r):return [(o["name"],o["time"]) for o in r["outputs"]]
def times(p,key="o"):return [x["first_time"] for x in p["requests"] if x["key"]==key]
def status(r):return [x["status"] for x in r["operations"]]
def virtual(plans,*,safe=True,timer_error=False,stop=None,dedup=True,graph=None,override=None,until=15000):
    cmds=[plan(plans,override_receipt=override or {}),publish(graph),start(state=request(safe=safe,timer_error=timer_error))]
    if stop is not None:cmds.append(cancel("a",stop))
    cmds.extend([run(until),report(),provider()])
    result=invoke(cmds,dedup=dedup)
    return result[-2:]

@unittest.skipUnless(BIN.is_file(),"build native-durability-worker first")
class NativeVirtualOracle(unittest.TestCase):
    def test_old_v2_timing_oracle_and_independent_balance(self):
        cases=[
            ("four-second-success",[(4000,"paid")]*3,{},"view.paid",4000,[0,3000],998800,"confirmed"),
            *[(f"late-{kind}",[(3300,kind),(900,"paid")],{},"view.paid",3900,[0,3000],998800,"confirmed") for kind in ("failed","network","pending409","declined")],
            ("lost-all",[(None,"paid")]*3,{},"view.unknown",9000,[0,3000,6000],998800,"unknown"),
            ("unsafe-one",[(None,"paid")],{"safe":False},"view.unknown",3000,[0],998800,"unknown"),
            ("decline",[(10,"declined")],{},"view.declined",10,[0],1000000,"failed"),
            ("failure",[(20,"failed")],{},"view.unknown",20,[0],1000000,"unknown"),
            ("timer-failure",[(800,"paid")],{"timer_error":True},"view.unknown",0,[0],998800,"confirmed"),
            ("backoff",[(100,"network"),(200,"pending409"),(20,"paid")],{},"view.paid",820,[0,350,800],998800,"confirmed"),
            ("unsafe-409",[(1,"pending409")],{"safe":False},"view.unknown",251,[0],1000000,"unknown"),
            ("cancel-wins",[(3000,"paid")],{"stop":3000},"view.cancelled",3000,[0],998800,"confirmed"),
            ("paid-wins-timeout",[(3000,"paid")],{},"view.paid",3000,[0],998800,"confirmed"),
            ("cancel-while-retrying",[(4000,"paid"),(900,"paid")],{"stop":3200},"view.cancelled",3200,[0,3000],998800,"confirmed"),
            ("third-late",[(None,"paid"),(None,"paid"),(5000,"paid")],{},"view.unknown",9000,[0,3000,6000],998800,"confirmed"),
            ("wrong-receipt",[(4000,"paid"),(1110,"paid")],{"override":{"key":"different"}},"view.unknown",4110,[0,3000],998800,"unknown"),
            ("decline-after-unconfirmed-debit",[(None,"paid"),(100,"declined")],{},"view.unknown",3100,[0,3000],998800,"unknown"),
        ]
        for name,entries,opts,label,when,requests,balance,op in cases:
            with self.subTest(name=name):
                r,p=virtual(entries,**opts)
                self.assertEqual((front(r)["name"],front(r)["time"]),(label,when))
                self.assertEqual(times(p),requests);self.assertEqual(p["balance"],balance)
                self.assertEqual(status(r),[op]);self.assertIsNone(r["root"]["state"])
                self.assertTrue(all(x["phase"]=="Closed" for x in r["contexts"]))
                self.assertTrue(all(x["local_live"]==0 for x in r["intents"]))
        a,_=virtual([(4000,"paid")]*3);self.assertIn(("reconcile.late",7000),names(a))
        b,_=virtual([(None,"paid"),(None,"paid"),(5000,"paid")]);self.assertIn(("reconcile.late",11000),names(b))
        self.assertEqual(b["root"]["reconcile"]["front"],"unknown")
        self.assertEqual(b["root"]["reconcile"]["known"],"confirmed")

    def test_negative_control_operation_key_dedup_disabled(self):
        plan=[(None,"paid")]*3
        a,x=virtual(plan);b,y=virtual(plan,dedup=False)
        self.assertEqual(front(a),front(b));self.assertEqual(times(x),times(y))
        self.assertEqual((len(x["debits"]),x["balance"]),(1,998800))
        self.assertEqual((len(y["debits"]),y["balance"]),(3,996400))
        self.assertEqual({row["key"] for row in y["debits"]},{"o"})

    def test_distinct_paid_receipts_without_operation_dedup_are_conflict_not_duplicate(self):
        a,x=virtual([(4000,"paid")]*3);b,y=virtual([(4000,"paid")]*3,dedup=False)
        self.assertEqual(front(a)["name"],"view.paid");self.assertEqual(front(b)["name"],"view.paid")
        self.assertEqual((len(x["debits"]),x["balance"],status(a)),(1,998800,["confirmed"]))
        self.assertEqual((len(y["debits"]),y["balance"],status(b)),(2,997600,["conflict"]))
        self.assertEqual({v["envelope"]["receipt_id"] for v in b["receipts"]},{"1","2"})

    def test_only_json_mutations_change_limit_late_priority_and_backoff(self):
        r,p=virtual([(None,"paid")]*3,graph=build(limit=2))
        self.assertEqual(times(p),[0,3000]);self.assertEqual(front(r)["time"],6000)
        r,p=virtual([(4000,"paid")]*3,graph=build(limit=2,late_success=False))
        self.assertEqual((front(r)["name"],front(r)["time"]),("view.unknown",6000))
        r,p=virtual([(3000,"paid")],stop=3000,graph=build(paid_priority=0))
        self.assertEqual(front(r)["name"],"view.paid")
        r,p=virtual([(1,"network"),(2,"paid")],graph=build(backoff_ms=500))
        self.assertEqual(front(r)["time"],503)

    def test_duplicate_delivery_same_identity_cannot_duplicate_output_or_debit(self):
        results=invoke([plan([(10,"paid")]),publish(),start(),run(50),report(),command("replay"),run(100),report(),provider()])
        a,b,p=results[4],results[-2],results[-1]
        self.assertEqual(a["outputs"],b["outputs"]);self.assertEqual(len(b["receipts"]),1)
        self.assertEqual((len(p["debits"]),p["balance"]),(1,998800))

    def test_interleaved_roots_keep_original_receipt_identity(self):
        a,b,p=invoke([plan([(4000,"paid"),(None,"paid")],key="a"),plan([(None,"paid"),(1600,"paid")],key="b"),publish(),
            start("root-a",request("a")),start("root-b",request("b")),run(15000),report("root-a"),report("root-b"),provider()])[-3:]
        self.assertEqual((front(a)["value"]["key"],front(a)["time"]),("a",4000))
        self.assertEqual((front(b)["value"]["key"],front(b)["time"]),("b",4600))
        self.assertEqual({x["key"] for x in p["debits"]},{"a","b"});self.assertEqual(p["balance"],997600)

    def test_expired_context_cannot_initiate_new_effect_even_if_graph_mutated(self):
        graph=build()
        graph["defs"]["Payment.receipt"]["body"].insert(0,once(prim("eq",prim("get",ref("event"),const("phase")),const("Expired")),[
            end(call("Payment.attempt",state=ref("state"),round=const(77),prefix=array()))]))
        result=invoke([plan([(4000,"paid")]*3),publish(graph),start(),run(3500),report(),
            command("run",until=4000,expect_error="cannot initiate work"),report(),provider()])
        self.assertTrue(result[5]["rejected"]);self.assertEqual(result[4]["root"],result[6]["root"])
        self.assertEqual(times(result[7]),[0,3000]);self.assertEqual(result[6]["outputs"],[])

    def test_old_noncooperative_lease_is_quarantined_not_falsely_released(self):
        r,p=invoke([plan([(None,"paid"),(100,"paid")],stuck=[0]),publish(),start(),run(10000),report(),provider()])[-2:]
        self.assertEqual(front(r)["time"],3100)
        leases={x["ctx"]:x for x in r["leases"]}
        self.assertEqual(leases[1]["status"],"quarantined")
        self.assertEqual((leases[1]["stop_requested"],leases[1]["watch_due"]),(3100,8100))
        self.assertIsNone(leases[1]["released_at"]);self.assertEqual(leases[2]["released_at"],3100)
        timer=next(e for e in r["events"] if e["kind"]=="timeout" and e["ctx"]==1)
        self.assertEqual((timer["status"],timer["processed_at"]),("consumed",3000))
        self.assertEqual(p["leases"][0]["status"],"quarantined")
        self.assertEqual((len(p["debits"]),p["balance"]),(1,998800))

    def test_isolated_stuck_lease_terminates_real_child_and_waits_for_ack(self):
        q=invoke([plan([(None,"paid"),(100,"paid")],stuck=[0],isolated=[0]),publish(),start(),run(8099),report(),
            command("child_status",root="a",context=1),run(8100),report(),command("child_status",root="a",context=1),run(8101),report(),provider()])
        first=next(x for x in q[4]["leases"] if x["ctx"]==1);self.assertEqual(first["status"],"stopping");self.assertIsNone(first["released_at"])
        self.assertTrue(q[5]["owned"] and q[5]["running"])
        watched=next(x for x in q[7]["leases"] if x["ctx"]==1);self.assertEqual((watched["status"],watched["terminate_requested"]),("terminating",8100))
        self.assertEqual(q[8]["pid"],q[5]["pid"]);self.assertFalse(q[8]["running"]);self.assertEqual(q[8]["exit_code"],-signal.SIGTERM);self.assertIsNone(watched["released_at"])
        released=next(x for x in q[10]["leases"] if x["ctx"]==1);self.assertEqual((released["status"],released["released_at"]),("released",8101))
        self.assertEqual(released["evidence"]["exit_code"],-signal.SIGTERM);self.assertEqual(released["evidence"]["proof"],"observed child exit")
        self.assertEqual(front(q[10])["time"],3100);self.assertEqual(q[11]["balance"],998800)

    def test_ttl_releases_old_context_and_preserves_unknown_reconciliation(self):
        q=invoke([plan([(None,"paid")]*3),publish(build(ttl_ms=1000)),start(),run(4000),report(),
                  publish(build(policy="other")),command("collect_versions"),run(15000),report(),command("collect_versions"),provider()])
        old=q[1];ctx={x["token"]:x for x in q[4]["contexts"]}
        self.assertEqual((ctx[1]["phase"],ctx[1]["closed"]),("Closed",4000));self.assertEqual(ctx[2]["phase"],"Active")
        self.assertEqual(q[4]["intents"][0]["local_live"],0);self.assertEqual(status(q[4]),["unknown"])
        self.assertNotIn(old,q[6]);self.assertEqual(front(q[8])["name"],"view.unknown");self.assertIsNone(q[8]["root"]["state"])
        self.assertEqual(status(q[8]),["unknown"]);self.assertNotIn(old,q[9]);self.assertEqual(q[10]["balance"],998800)

    def test_late_after_attempt_ttl_reconciles_without_new_retry(self):
        r,p=virtual([(5000,"paid"),(None,"paid"),(None,"paid")],graph=build(ttl_ms=1000))
        self.assertEqual(times(p),[0,3000]);self.assertEqual(p["balance"],998800)
        self.assertEqual(status(r),["confirmed"]);self.assertIn(("reconcile.late",5000),names(r));self.assertEqual(front(r)["name"],"view.unknown")

    def test_200_key_order_permutations_use_same_graph_semantics(self):
        rng=random.Random(291862);original=build();expected=None
        def permute(x):
            if isinstance(x,dict):
                items=list(x.items());rng.shuffle(items);return {k:permute(v) for k,v in items}
            if isinstance(x,list):return [permute(v) for v in x]
            return x
        for _ in range(200):
            r,p=virtual([(3300,"failed"),(900,"paid")],graph=permute(original))
            actual=(front(r),times(p),p["balance"],r["root"]["version"])
            if expected is None:expected=actual
            self.assertEqual(actual,expected)
        self.assertEqual(expected[0]["time"],3900);self.assertEqual(expected[1],[0,3000]);self.assertEqual(expected[2],998800)

@unittest.skipUnless(BIN.is_file(),"build native-durability-worker first")
class NativeRecovery(unittest.TestCase):
    def setUp(self):
        self.temp=TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.j=Path(self.temp.name)/"journal.db";self.s=Path(self.temp.name)/"service.db"
    def call(self,commands=None,*,args=(),expected=0):return invoke(commands,journal=self.j,service=self.s,args=args,expected=expected)
    def initialize(self,entries,graph=None):return self.call([plan(entries),publish(graph),start()])
    def worker(self,until,*args,expected=0):return self.call(args=("--until",until,*args),expected=expected)
    def read(self,database,sql,params=()):
        with sqlite3.connect(f"file:{database}?mode=ro",uri=True) as db:return db.execute(sql,params).fetchall()
    def external(self):
        # Independent read of actual effect and requests files. Not a value
        # calculated by the native business graph or native report.
        tf=self.read(self.s,"SELECT first_time FROM requests ORDER BY first_time,id")
        debits=self.read(self.s,"SELECT amount FROM effects ORDER BY seq")
        return [v[0] for v in tf],len(debits),1000000-sum(x[0] for x in debits)
    def observe(self):return self.call([report(),provider()])
    def test_actual_process_killed_virtual_5000_and_third_receipt_at_11000(self):
        self.initialize([(None,"paid"),(None,"paid"),(5000,"paid")])
        self.worker(5000,"--kill-after",expected=-signal.SIGKILL)
        r,p=self.observe();self.assertEqual(r["now"],5000);self.assertEqual(self.external(),([0,3000],1,998800));self.assertEqual(r["outputs"],[]);self.assertEqual(status(r),["unknown"])
        self.worker(10000);r,p=self.observe();self.assertEqual(front(r)["time"],9000);self.assertEqual(status(r),["unknown"]);self.assertIsNone(r["root"]["state"])
        self.assertEqual(self.read(self.s,"SELECT MIN(due) FROM deliveries WHERE acked=0"),[(11000,)])
        self.worker(15000);r,p=self.observe();self.assertEqual(names(r),[("view.unknown",9000),("reconcile.unknown",9000),("reconcile.late",11000)])
        self.assertEqual(self.external(),([0,3000,6000],1,998800));self.assertEqual(status(r),["confirmed"]);self.assertEqual(r["root"]["reconcile"]["front"],"unknown")

    def test_actual_downtime_until_receipt_does_not_backdate_or_reissue_known_operation(self):
        self.initialize([(11000,"paid"),(None,"network"),(100,"paid")])
        self.worker(5000,"--kill-after",expected=-signal.SIGKILL)
        self.assertEqual(self.read(self.s,"SELECT MIN(due) FROM deliveries WHERE acked=0"),[(11000,)])
        self.assertEqual(self.external(),([0,3000],1,998800))
        self.worker(16000,"--resume-at",11000)
        r,p=self.observe();self.assertEqual(self.external(),([0,3000],1,998800));self.assertEqual(status(r),["confirmed"])
        self.assertIn(("reconcile.late",11000),names(r));self.assertEqual(front(r)["name"],"view.unknown")
        suppressed=[i for i in r["intents"] if i["status"]=="suppressed"];self.assertEqual(len(suppressed),1);self.assertEqual(suppressed[0]["created"],11000)

    def test_single_dispatcher_lock_fails_closed_and_actual_kill_releases_it(self):
        self.initialize([(100,"paid")])
        holder=subprocess.Popen([str(BIN),"--journal",str(self.j),"--service",str(self.s),"--hold-ms","30000"],cwd=ROOT,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            self.assertEqual(holder.stderr.readline().strip(),"writer-ready")
            denied=self.worker(0,expected=1);self.assertIn("already has an active writer",denied.stderr)
        finally:
            holder.kill();holder.communicate(timeout=5)
        self.assertEqual(holder.returncode,-signal.SIGKILL)
        self.assertEqual(self.external(),([],0,1000000))
        self.worker(0,"--kill-after",expected=-signal.SIGKILL)
        self.worker(1000);r,p=self.observe();self.assertEqual(front(r)["name"],"view.paid");self.assertEqual(self.external(),([0],1,998800))

    def test_real_exit_mid_local_write_rolls_back_event_and_intent(self):
        self.initialize([(100,"paid")]);self.worker(0,"--fault","before_event_commit",expected=71)
        r,p=self.observe();self.assertEqual(self.external(),([],0,1000000));self.assertEqual(r["intents"],[]);self.assertEqual(len(r["contexts"]),1)
        self.assertEqual(r["root"]["state"],request());self.assertEqual(r["outputs"],[])
        self.assertEqual(self.read(self.j,"SELECT status FROM inbox WHERE id='start:a'"),[("pending",)])
        self.worker(1000);r,p=self.observe();self.assertEqual(front(r)["name"],"view.paid");self.assertEqual(self.external(),([0],1,998800))

    def test_real_exit_after_external_effect_before_local_mark_retry_same_intent(self):
        self.initialize([(100,"paid")]);self.worker(0,"--fault","after_external_submit",expected=71)
        r,p=self.observe();self.assertEqual(self.external(),([0],1,998800));self.assertEqual(r["intents"][0]["status"],"pending");first=p["requests"][0]["id"]
        self.worker(1000);r,p=self.observe();self.assertEqual(self.external(),([0],1,998800));self.assertEqual(p["requests"][0]["id"],first);self.assertEqual(front(r)["name"],"view.paid")

    def test_real_exit_ingress_before_commit_and_after_commit_before_ack(self):
        self.initialize([(100,"paid")]);self.worker(0)
        self.worker(100,"--fault","before_receipt_commit",expected=71)
        r,p=self.observe();self.assertEqual(r["receipts"],[]);self.assertEqual(r["outputs"],[]);self.assertEqual(self.read(self.s,"SELECT MIN(due) FROM deliveries WHERE acked=0"),[(100,)])
        self.worker(100,"--fault","after_receipt_commit",expected=71)
        r,p=self.observe();self.assertEqual(len(r["receipts"]),1);self.assertEqual(r["outputs"],[]);self.assertEqual(self.read(self.s,"SELECT MIN(due) FROM deliveries WHERE acked=0"),[(100,)])
        self.worker(1000);r,p=self.observe();self.assertEqual(len(r["receipts"]),1);self.assertEqual(len(r["outputs"]),1)
        self.assertEqual(self.read(self.s,"SELECT MIN(due) FROM deliveries WHERE acked=0"),[(None,)]);self.assertEqual(self.external(),([0],1,998800))

    def test_version_export_pin_survives_store_reclaim_and_process_reopen(self):
        q=self.call([plan([(None,"paid"),(None,"paid"),(5000,"paid")]),plan([(None,"paid")],key="new"),
            command("store_create",graph=build()),command("store_publish"),start(),run(1000),
            command("store_bind",path=["defs","Payment.initial"],value=build(limit=1,policy="v2")["defs"]["Payment.initial"],expected=1),
            command("store_publish"),command("store_collect"),command("collect_versions"),start("b",request("new")),run(10000),report(),report("b"),provider(),command("collect_versions")])
        old,latest=q[3],q[7];self.assertNotEqual(old,latest);self.assertEqual(q[6],2);self.assertEqual(q[8]["removed"],[1]);self.assertNotIn(old,q[9])
        a,b,p=q[12:15];self.assertEqual(times(p,"o"),[0,3000,6000]);self.assertEqual(times(p,"new"),[1000])
        self.assertEqual((front(a)["time"],front(b)["time"]),(9000,4000));self.assertEqual(a["root"]["reconcile"]["policy"],"v1");self.assertEqual(b["root"]["reconcile"]["policy"],"v2")
        self.assertNotIn(old,q[15])
        self.worker(15000)
        a,b,removed,versions,p=self.call([report(),report("b"),command("collect_versions"),command("versions"),provider()])
        self.assertEqual(status(a),["confirmed"]);self.assertEqual(a["root"]["reconcile"]["policy"],"v1");self.assertEqual(status(b),["unknown"])
        self.assertIn(old,removed);self.assertEqual([v["id"] for v in versions],[latest]);self.assertEqual(p["balance"],997600)

if __name__=="__main__":unittest.main()
