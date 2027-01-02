#!/usr/bin/env python3
"""Generate or independently test original pure Bind text partition."""
import argparse,base64,gzip,hashlib,json,os,pathlib,subprocess,sys
P=pathlib.Path
HERE=P(__file__).resolve().parent
H=lambda b:hashlib.sha256(b).hexdigest()
C=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
RET={'sum':{'Error':{'record':{'kind':'text','actual':'i64','limit':'i64'}},'Ok':{'record':{'before':'text','after':'text','found':'bool'}}}}
def c(x):return {'op':'const','value':x}
def r(x):return {'op':'ref','id':x}
def p(n,*a):return {'op':'prim','name':n,'args':list(a)}
def bind(n,v):return {'op':'bind','target':n,'value':v}
def end(k,**fields):return {'op':'end','value':{'op':'variant','type':RET,'case':k,'value':{'op':'record','fields':fields}}}
def act(cond,body,otherwise=(),mode='once'):return {'op':'activate','cond':cond,'body':list(body),'else':list(otherwise),'mode':mode}
def reject(cond,kind,actual,limit):return act(cond,[end('Error',kind=c(kind),actual=actual,limit=c(limit))])
t=r('text');s=r('delimiter');n=r('n');m=r('m');i=r('i')
body=[bind('n',p('len',t)),bind('m',p('len',s)),reject(p('gt',n,c(1024)),'TextLimit',n,1024),reject(p('gt',m,c(128)),'DelimiterLimit',m,128),reject(p('eq',m,c(0)),'EmptyDelimiter',m,1),bind('i',c(0)),
act(p('le',p('add',i,m),n),[act(p('eq',p('slice',t,i,p('add',i,m)),s),[end('Ok',before=p('slice',t,c(0),i),after=p('slice',t,p('add',i,m),n),found=c(True))],[bind('i',p('add',i,c(1)))])],mode='keep'),end('Ok',before=t,after=c(''),found=c(False))]
source=C({'id':'Bind.Text.Partition','version':'1','exports':['partition'],'modules':{'partition':{'defs':{'partition':{'params':{'text':'text','delimiter':'text'},'returns':RET,'body':body}}}}})
CORE='5799c3b6dd7eceedf05dccba62e07274b53b18f45157607bb8a62f3d87613a01'
CLI='0b8232e0cdb3ba50e059ce60429721252e59de98fb06538ccb25c820c4faf2cd'
def cases():
 for t,s in [('host:443:extra',':'),('key=value=more','='),('::a','::'),('中🙂é🙂A','🙂'),('abc','z'),('',':'),('éé','é')]:
  a,m,b=t.partition(s);yield {'text':t,'delimiter':s},{'case':'Ok','value':{'before':a,'after':b,'found':bool(m)}}
 for t,s,k,a,l in [('x','','EmptyDelimiter',0,1),('x'*1025,':','TextLimit',1025,1024),('x','🙂'*129,'DelimiterLimit',129,128)]:
  yield {'text':t,'delimiter':s},{'case':'Error','value':{'kind':k,'actual':a,'limit':l}}
def main():
 a=argparse.ArgumentParser(description=__doc__);q=a.add_subparsers(dest='action',required=True);q.add_parser('generate');v=q.add_parser('verify')
 for k in ('bind','core','receipt'):v.add_argument('--'+k,required=True)
 a=a.parse_args()
 if a.action=='generate':sys.stdout.buffer.write(source);return
 cli=P(a.bind).resolve();core=P(a.core).resolve();receipt=P(a.receipt).absolute();package=HERE/'Bind.Text.Partition@1.json';lock=HERE/'empty.lock.json'
 if receipt.exists() or package.read_bytes()!=source or H(core.read_bytes())!=CORE or H(cli.read_bytes())!=CLI or json.loads(lock.read_bytes())!={'schema':'bind-library-lock-v1','packages':[]}:raise ValueError('exact source/tool/lock and fresh receipt required')
 args=['--package',str(package),'--package-entry','partition','--library-dir',str(HERE),'--library-lock',str(lock),'--core',str(core),'--core-sha256',CORE];env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
 with gzip.open(receipt,'wt',encoding='utf-8')as f:
  for tag,arg,val in [('check',None,None)]+[(str(i),ar,x) for i,(ar,x) in enumerate(cases())]:
   z=subprocess.run([str(cli),'check' if tag=='check' else 'run']+args+([]if arg is None else ['--args',json.dumps(arg,ensure_ascii=False)]),env=env,capture_output=True,timeout=120);r=json.loads(z.stdout);v=r.get('core',{})
   ok=z.returncode==0 and r.get('ok')is True and v.get('effect_mask')==0 and v.get('independent_transport_verified')is True and (tag=='check' or v.get('value')==val)
   rec={'case':tag,'match':ok,'actual':v.get('value'),'expected':val,'ir':v.get('checked_ir_sha256'),'rc':z.returncode,'stdout':base64.b64encode(z.stdout).decode(),'stderr':base64.b64encode(z.stderr).decode(),'stdout_sha256':H(z.stdout),'stderr_sha256':H(z.stderr)}
   f.write(C(rec).decode()+'\n');f.flush();print(tag,ok,flush=True)
   if not ok:raise ValueError('actual mismatch, raw receipt retained')
if __name__=='__main__':main()
