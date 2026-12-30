"""Caller-side file value preparation only; no business parsing/approval."""
import argparse,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('year',type=int);p.add_argument('month',type=int);p.add_argument('orders',type=Path);p.add_argument('receipts',type=Path,nargs='+');a=p.parse_args()
def raw(path):
 with path.open('rb')as f:b=f.read(32769)
 if len(b)>32768:raise SystemExit('caller-side file exceeds documented input byte bound')
 return list(b)
print(json.dumps({'year':a.year,'month':a.month,'orders':raw(a.orders),'receipt_batches':[raw(x)for x in a.receipts]},separators=(',',':')))
