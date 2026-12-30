"""Own two-function test source; not the C importer. Reuse original authored prefix loop."""
import pathlib,json,hashlib,sys
P=pathlib.Path
if len(sys.argv)!=2:raise ValueError('usage: author_graph.py exact-predecessor-own-wire.json')
old=P(sys.argv[1]).read_bytes()
assert hashlib.sha256(old).hexdigest()=='14fb9c4fa36251814d1cbe6584ebb200945cc2db236a45240976fd48a37d178a'
w=json.loads(old); p=w['packages'][0];name='ApplyTwo';callee='UpdatePrefix'
f=p['defs'][callee];u8=f['params']['amount'];lst=f['params']['bytes'];ret=f['returns']
def ref(x):return {'op':'ref','id':x}
def bind(n,v):return {'op':'bind','target':n,'value':v}
def call(a,c,d):return {'op':'call','target':callee,'args':[{'port':k,'value':v}for k,v in [('bytes',a),('count',ref(c)),('amount',ref(d))]]}
f2={'params':{'bytes':lst,'count1':'i64','amount1':u8,'count2':'i64','amount2':u8},'returns':ret,'body':[bind('first',call(ref('bytes'),'count1','amount1')),bind('second',call({'op':'prim','name':'get','args':[ref('first'),{'op':'const','value':'bytes'}]},'count2','amount2')),{'op':'end','value':ref('second')}]}
p['defs'][name]=f2;p['exports']=[name];w['entry']['def']=name
P('wire.json').open('xb').write(json.dumps(w,sort_keys=True,separators=(',',':')).encode())
