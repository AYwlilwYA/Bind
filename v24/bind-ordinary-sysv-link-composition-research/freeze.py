import argparse,pathlib,json,hashlib
a=argparse.ArgumentParser();a.add_argument('--prior-cases',type=pathlib.Path,required=True);a.add_argument('--output',type=pathlib.Path,required=True);x=a.parse_args()
here=x.output
raw=x.prior_cases.read_bytes()
assert hashlib.sha256(raw).hexdigest()=="8f3444f48e2e6e21268b2f042631f96fd443178e57b0deb8d81903dab247a7df"
here.mkdir(mode=0o700)
M=(1<<64)-1
def b(q):
    a,b,c,d,e,f,g,h=q
    return ((((3*a+5*b-c)&M)^((d+7*e)&M))+f*g-h)&M
def c(q):
    a,b,c,d,e,f,g,h=q
    return (((((a^(11*b&M))+13*c-d)&M)^((e+17*f)&M))^((g-h)&M))&M
rows=[]
for priorrow in json.loads(raw):
    q=tuple(int(x,16)for x in priorrow['args']); pre=b(q); ext=c((pre,*q[1:])); post=b((ext,*q[1:]))
    rows.append({'args':priorrow['args'],'pre':f'{pre:016x}','external':f'{ext:016x}','expected':f'{post:016x}'})
assert len(rows)==len({tuple(r['args']) for r in rows})==164
for name,data in [('cases.json',json.dumps(rows,sort_keys=True,separators=(',',':')).encode()),('input.txt',''.join(' '.join(r['args'])+'\n'for r in rows).encode()),('expected.txt',''.join(r['expected']+'\n'for r in rows).encode())]:
    with (here/name).open('xb')as f:f.write(data)
