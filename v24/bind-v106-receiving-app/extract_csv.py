#!/usr/bin/env python3
"""Write the actual successful CSV-format value to stdout; no implicit saves."""
import argparse,json,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('receipt',type=Path);a=p.parse_args()
x=json.loads(a.receipt.read_text('utf8'));value=x.get('core',x).get('value')
if not isinstance(value,dict)or value.get('case')!='Ok':
 print(json.dumps(value,ensure_ascii=False),file=sys.stderr);raise SystemExit(1)
sys.stdout.buffer.write(bytes(value['value']['csv']))
