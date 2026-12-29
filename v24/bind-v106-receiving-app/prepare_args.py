#!/usr/bin/env python3
"""Only convert an explicitly chosen CSV file into the normal Bind argument."""
import argparse,json,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('csv_file',type=Path);p.add_argument('year',type=int);p.add_argument('month',type=int);a=p.parse_args()
with a.csv_file.open('rb')as f:data=f.read(32769)
if len(data)>32768:p.error('CSV exceeds 32768 bytes; no partial input was prepared')
json.dump({'bytes':list(data),'year':a.year,'month':a.month},sys.stdout,ensure_ascii=False,separators=(',',':'));print()
