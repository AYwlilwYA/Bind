import hashlib,json,pathlib,random
P=pathlib.Path(__file__).resolve().parent
can=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
# This explicit authored Bind program does not implement the C operations.
# Its imported declarations are required to be byte-identical to generator output before check.
def r(n):return {'op':'ref','id':n}
def call(target,entries):return {'op':'call','target':target,'args':[{'port':p,'value':r(v)}for p,v in entries]}
imports={}
for op in json.loads((P/'descriptor.json').read_bytes())['operations']:
    imports[op['id']]={'package':'Bind.Research.CScalar','version':'1','operation':op['id'],'abi':'bind-c-v1','params':{p['id']:{'int64_t':'i64','_Bool':'bool'}[p['c_type']]for p in op['ports']},'returns':{'int64_t':'i64','_Bool':'bool'}[op['returns']]}
g={'schema':1,'entry':'evaluate','imports':imports,'defs':{'evaluate':{'params':{'choose':'bool','left':'i64','right':'i64'},'returns':{'record':{'selected':'i64','less':'bool'}},'body':[{'op':'bind','target':'selected','value':call('select_value',[('when_false','right'),('choose','choose'),('when_true','left')])},{'op':'end','value':{'op':'record','fields':{'selected':r('selected'),'less':call('signed_lt',[('right','right'),('left','selected')])}}}]}}}
vals=[-(1<<63),-(1<<63)+1,-1,0,1,(1<<63)-2,(1<<63)-1]
cases=[(a,b,c)for a in vals for b in vals for c in (False,True)]
rng=random.Random(84917)
cases += [(rng.randint(-(1<<63),(1<<63)-1),rng.randint(-(1<<63),(1<<63)-1),bool(rng.getrandbits(1)))for _ in range(64)]
assert len(cases)==len(set(cases))==162
rows=[{'args':{'left':a,'right':b,'choose':c},'expected':{'selected':a if c else b,'less':(a if c else b)<b}}for a,b,c in cases]
for n,v in [('source.json',g),('expected-imports.json',imports),('cases.json',rows)]:
    with (P/n).open('xb')as f:f.write(can(v))
