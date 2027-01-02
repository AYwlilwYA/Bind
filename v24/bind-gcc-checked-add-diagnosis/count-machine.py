#!/usr/bin/env python3
"""Static exact instruction accounting for the two fixed compared objects."""
import argparse,collections,hashlib,json,re,subprocess
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
def account(path,pointer,expected):
 assert H(path.read_bytes())==expected
 dis=subprocess.check_output(['/usr/bin/x86_64-linux-gnu-objdump','-dw','--section=.text',str(path)],text=True)
 rows=[]
 for l in dis.splitlines():
  m=re.match(r'\s*([0-9a-f]+):\s*((?:[0-9a-f]{2} )+)[ \t]*(.*)$',l)
  if m:
   op=m[3].split()[0]
   rows.append((int(m[1],16),bytes.fromhex(m[2]),op,m[3][len(op):].strip()))
 assert rows[0][0]==0 and all(a[0]+len(a[1])==b[0]for a,b in zip(rows,rows[1:]))
 loads=[];stores=[];tests=[];branches=[];decs=[]
 for j,(a,b,o,s)in enumerate(rows):
  if o=='mov'and re.fullmatch(r'\(%'+pointer+r'\),%\w+',s):loads.append(j)
  if o=='mov'and re.fullmatch(r'%\w+,\(%'+pointer+r'\)',s):stores.append(j)
 assert len(loads)==len(stores)==31
 for k,l in enumerate(loads):
  reg=rows[l][3].split(',')[1];end=stores[k]
  assert rows[end][3]==reg+',(%'+pointer+')'
  b=[j for j in range(l,end)if rows[j][2]=='test'and rows[j][3]==reg+','+reg]
  c=[j for j in range(l,end)if rows[j][2]=='je']
  d=[j for j in range(l,end)if(rows[j][2]=='dec'and rows[j][3]==reg)or(rows[j][2]=='sub'and rows[j][3]=='$0x1,'+reg)]
  assert len(b)==len(c)==len(d)==1
  tests+=b;branches+=c;decs+=d
 groups={k:{'count':len(v),'bytes':sum(len(rows[i][1])for i in v),'length_histogram':dict(collections.Counter(len(rows[i][1])for i in v))}for k,v in [('load',loads),('store',stores),('test',tests),('branch',branches),('decrement',decs)]}
 tick=set(loads+stores+tests+branches+decs);guard={i for i,r in enumerate(rows)if r[0]<0x44};assert not tick&guard
 other=[r for i,r in enumerate(rows)if i not in tick|guard]
 total=sum(len(r[1])for r in rows)
 sizes={'carrier_guard':sum(len(rows[i][1])for i in guard),'fuel_groups':sum(g['bytes']for g in groups.values()),'other':sum(len(r[1])for r in other)}
 assert total==sum(sizes.values())
 return {'object_sha256':expected,'instruction_count':len(rows),'bytes':total,'groups':groups,'partition':sizes,'remaining_operations':[[hex(a),len(b),o,s]for a,b,o,s in other],'call_count':sum(r[2]=='call'for r in rows)}
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('bind','gcc'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args()
 print(json.dumps({'Bind':account(a.bind,'rsi','13c3c0de3bdce30fe1517ea99cff9c47a2e918ec8a3d1be87fa52188b2cbdc8b'),'GCC':account(a.gcc,'rax','d28c1f61a010492cd8e6c45104eaef192dbd999171b0cc2dc79f21b11805a03d')},indent=2))
if __name__=='__main__':main()
