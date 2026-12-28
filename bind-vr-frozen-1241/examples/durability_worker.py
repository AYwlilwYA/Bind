"""Disposable subprocess entry for real durability crash/restart tests.

No real service/network. The independent provider and runtime have separate
SQLite databases. Fault hooks terminate this process without Python cleanup.
"""
import argparse
import os
import signal
from runtime.durability import DurableRuntime
from examples.payment_provider import PaymentService


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--journal',required=True);p.add_argument('--service',required=True)
    p.add_argument('--until',type=int,required=True);p.add_argument('--resume-at',type=int)
    p.add_argument('--fault',choices=('before_event_commit','after_external_submit','before_receipt_commit','after_receipt_commit'))
    p.add_argument('--kill-after',action='store_true');p.add_argument('--no-dedup',action='store_true')
    a=p.parse_args()
    def fault(point):
        if point==a.fault:os._exit(71)
    with PaymentService(a.service,dedup=not a.no_dedup) as service,DurableRuntime(a.journal,service,fault=fault) as runtime:
        if a.resume_at is not None:runtime.resume_at(a.resume_at)
        runtime.run_until(a.until)
        if a.kill_after:os.kill(os.getpid(),signal.SIGKILL)

if __name__=='__main__':main()
