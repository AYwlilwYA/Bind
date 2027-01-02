#!/usr/bin/env python3
"""Original checked graph: signed integer formatting in radix 2..36."""
import argparse,base64,gzip,hashlib,json,os,pathlib,subprocess,sys
P=pathlib.Path;HERE=P(__file__).resolve().parent
H=lambda b:hashlib.sha256(b).hexdigest()
C=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
RET={'sum':{'Error':{'record':{'radix':'i64','min':'i64','max':'i64'}},'Ok':'text'}}
DIGITS='0123456789abcdefghijklmnopqrstuvwxyz'
def c(x):return {'op':'const','value':x}
def r(x):return {'op':'ref','id':x}
def p(n,*a):return {'op':'prim','name':n,'args':list(a)}
def bind(n,v):return {'op':'bind','target':n,'value':v}
def end(k,v):return {'op':'end','value':{'op':'variant','type':RET,'case':k,'value':v}}
def act(cond,body,other=(),mode='once'):return {'op':'activate','cond':cond,'body':list(body),'else':list(other),'mode':mode}
v=r('value');b=r('radix');remaining=r('remaining');digit=r('digit');out=r('out')
body=[act(p('or',p('lt',b,c(2)),p('gt',b,c(36))),[end('Error',{'op':'record','fields':{'radix':b,'min':c(2),'max':c(36)}})]),
act(p('eq',v,c(0)),[end('Ok',c('0'))]),
# Keep the magnitude NEGATIVE. This avoids overflowing abs(INT64_MIN).
bind('remaining',v),act(p('gt',v,c(0)),[bind('remaining',p('sub',c(0),v))]),bind('out',c('')),
act(p('ne',remaining,c(0)),[bind('digit',p('sub',c(0),p('mod',remaining,b))),bind('out',p('concat',p('slice',c(DIGITS),digit,p('add',digit,c(1))),out)),bind('remaining',p('div',remaining,b))],mode='keep'),
act(p('lt',v,c(0)),[end('Ok',p('concat',c('-'),out))]),end('Ok',out)]
source=C({'id':'Bind.Int.Radix','version':'1','exports':['format'],'modules':{'radix':{'defs':{'format':{'params':{'value':'i64','radix':'i64'},'returns':RET,'body':body}}}}})
CORE='5799c3b6dd7eceedf05dccba62e07274b53b18f45157607bb8a62f3d87613a01'
CLI='0b8232e0cdb3ba50e059ce60429721252e59de98fb06538ccb25c820c4faf2cd'
def ref(v,b):
 if not 2<=b<=36:return {'case':'Error','value':{'radix':b,'min':2,'max':36}}
 n=abs(v);s=''
 while n:n,m=divmod(n,b);s=DIGITS[m]+s
 return {'case':'Ok','value':('-'if v<0 else '')+(s or '0')}
def main():
 a=argparse.ArgumentParser(description=__doc__);q=a.add_subparsers(dest='action',required=True);q.add_parser('generate');z=q.add_parser('verify')
 for k in ('bind','core','receipt'):z.add_argument('--'+k,required=True)
 a=a.parse_args()
 if a.action=='generate':sys.stdout.buffer.write(source);return
 cli=P(a.bind).resolve();core=P(a.core).resolve();receipt=P(a.receipt).absolute();pkg=HERE/'Bind.Int.Radix@1.json';lock=HERE/'empty.lock.json'
 if receipt.exists() or pkg.read_bytes()!=source or H(core.read_bytes())!=CORE or H(cli.read_bytes())!=CLI or json.loads(lock.read_bytes())!={'schema':'bind-library-lock-v1','packages':[]}:raise ValueError('exact source/tool/lock and new receipt required')
 args=['--package',str(pkg),'--package-entry','format','--library-dir',str(HERE),'--library-lock',str(lock),'--core',str(core),'--core-sha256',CORE];env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
 cases=[(0,2),(255,16),(-255,16),(35,36),(36,36),(-2**63,2),(-2**63,10),(-2**63,16),(-2**63,36),(2**63-1,36),(7,1),(7,37)]
 with gzip.open(receipt,'wt',encoding='utf-8')as f:
  for tag,arg,expected in [('check',None,None)]+[(str(i),{'value':v,'radix':b},ref(v,b)) for i,(v,b) in enumerate(cases)]:
   z=subprocess.run([str(cli),'check'if tag=='check'else'run']+args+([]if arg is None else ['--args',json.dumps(arg)]),env=env,capture_output=True,timeout=120);r=json.loads(z.stdout);v=r.get('core',{})
   ok=z.returncode==0 and r.get('ok')is True and v.get('effect_mask')==0 and v.get('independent_transport_verified')is True and (tag=='check' or v.get('value')==expected)
   f.write(C({'case':tag,'args':arg,'match':ok,'expected':expected,'actual':v.get('value'),'ir':v.get('checked_ir_sha256'),'rc':z.returncode,'stdout':base64.b64encode(z.stdout).decode(),'stderr':base64.b64encode(z.stderr).decode(),'stdout_sha256':H(z.stdout),'stderr_sha256':H(z.stderr)}).decode()+'\n');f.flush();print(tag,ok,flush=True)
   if not ok:raise ValueError('actual mismatch; raw receipt retained')
if __name__=='__main__':main()
