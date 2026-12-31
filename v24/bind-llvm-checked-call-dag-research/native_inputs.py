"""Independent finite fixture tick/arithmetic model; no Bind checker/IR execution."""
import hashlib,json,pathlib,struct,sys
P=pathlib.Path;D=P(sys.argv[1]);H=lambda b:hashlib.sha256(b).hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
p=D/'independent-cases.json';need(H(p.read_bytes())=='e34df8e3f934c33b5a11a733a6a441b94edd73e18e8918ac6e9cc1c2c57c43f1','exact authored fixture')
m=json.loads(p.read_bytes());need(len(m)==153,'fixture count')
lo,hi=-(1<<31),(1<<31)-1
def model(a):
 n,q,unit,rebate=a;t=6;total=0
 for j in range(n):
  t+=4+4+3+3;gross=q*unit
  if not lo<=gross<=hi:return t,1,0,'product'
  t+=1+4+3;net=gross-rebate
  if not lo<=net<=hi:return t,1,0,'rebate'
  t+=1+3+6+(3 if net<0 else 0)+2+1+4
  total+=max(net,0)
  if not lo<=total<=hi:return t,1,0,'total'
  t+=4+5
  if j+1<n:
   t+=3;q+=1
   if not lo<=q<=hi:return t,1,0,'quantity'
   t+=3
  else:t+=1
 return t+4+2,0,total&0xffffffff,None
def save(n,b):
 with (D/n).open('xb')as f:f.write(b)
save('entry.h',('#define ENTRY bind_'+H(b'settlement')[:24]+'\n').encode())
lines=['static const struct Case rows[153]={'];rows=[];sentinel=0x1122334455667788
for i,c in enumerate(m):
 t,status,v,stage=model(c['mathematical_input']);e=c['expected']
 need((status==0)==e['ok'] and (v==int(e['value']['bits_hex'],16)if status==0 else e['stage']==stage),'independent value and stage')
 lines.append('{'+','.join([*(str(int(c['args'][n]['bits_hex'],16))+'ULL'for n in ('count','first','rebate','unit')),str(t)+'U'])+'},')
 fs=list(range(t+2))if i<149 else [*range(9),t//2,t-1,t,t+1]
 for f in [*fs,15000000]:
  rc=2 if f<t else status
  rows.append((i,f,rc,f-min(f,t),v if rc==0 else sentinel))
for j in range(3):rows.append((153+j,15000000,3,15000000,sentinel))
lines.append('};');save('cases.h',('\n'.join(lines)+'\n').encode())
expected=b''.join(struct.pack('<IIIIQ',*r)for r in rows);need(len(rows)==18835 and len(expected)==452040 and H(expected)=='8d0a73203b4ecd4072b53e3e4a65e4fc7335231151e12c46bacbb5d58acc3c2b','exact finite matrix expected')
save('expected.raw',expected)
t,status,v,_=model(m[151]['mathematical_input']);need(status==0,'benchmark expected success')
bench=struct.pack('<IIIIQ',151,15000000,0,15000000-t,v)*16;need(H(bench)=='d8703378c2eac846b9752ead31f580cfa255ad5d71fc5115eb1f97f6bd9f6566','exact benchmark expected')
save('expected-bench.raw',bench)
print(json.dumps({'rows':len(rows),'expected_sha256':H(expected),'bench_sha256':H(bench),'bench_ticks_per_process':16*t},sort_keys=True))
