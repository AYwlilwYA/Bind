import pathlib,json,itertools
P=pathlib.Path(__file__).resolve().parent
rows=[]
for member,budget in itertools.product((False,True),(999,1000,1298,1299,1500)):
    p=1000 if member else 1299
    rows.append({'args':{'standard_price':1299,'member_price':1000,'member':member,'budget':budget},'expected':{'price':p,'affordable':p<=budget}})
for standard,discount,budget in [(0,0,0),(1,0,0),(2**63-1,1,1),(2**63-1,2**63-2,2**63-2),(500,500,499),(500,500,500)]:
    for member in (False,True):
        p=discount if member else standard
        rows.append({'args':{'standard_price':standard,'member_price':discount,'member':member,'budget':budget},'expected':{'price':p,'affordable':p<=budget}})
assert len(rows)==len({json.dumps(r['args'],sort_keys=True) for r in rows})==22
with (P/'expected.json').open('x')as f:json.dump(rows,f,sort_keys=True,separators=(',',':'))
