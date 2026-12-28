"""Mechanical source fixture constructor; no IR, native emission, or host I/O."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
C=lambda x:{'op':'const','value':x}
R=lambda x:{'op':'ref','id':x}
def P(n,*args):return {'op':'prim','name':n,'args':list(args)}
def B(k,v):return {'op':'bind','target':k,'value':v}
def E(v):return {'op':'end','value':v}
def rec(**fields):return {'op':'record','fields':fields}
def call(target,**args):return {'op':'call','target':target,'args':[{'port':k,'value':v} for k,v in args.items()]}
def pin(pkg,name):return {'package':pkg,'version':'1','def':name}
def fn(params,returns,body):return dict(params=params,returns=returns,body=body)
def io(op,**args):return call(pin('Bind.IO',op),**args)
def cpp(op,**args):return call(pin('Bind.Cpp',op),**args)
copy_body=[
 B('in',io('file.input')),B('first',io('file.read',handle=R('in'),max=C(3))),
 B('rest',io('file.read',handle=R('in'),max=C(64))),
 B('eof',io('file.read',handle=R('in'),max=C(1))),
 B('close1',io('file.close',handle=R('in'))),
 B('out',io('file.output')),B('written1',io('file.write',handle=R('out'),bytes=R('first'))),
 B('written2',io('file.write',handle=R('out'),bytes=R('rest'))),B('written',P('add',R('written1'),R('written2'))),
 B('close2',io('file.close',handle=R('out'))),
 B('wall',io('time.wall_ms')),B('mono',io('time.monotonic_ms')),B('random',io('random.os_bytes',count=C(16))),
 E(rec(first=R('first'),rest=R('rest'),eof=R('eof'),written=R('written'),wall=R('wall'),mono=R('mono'),random=R('random')))]
app={'id':'stdlib-native-probe','version':'1','exports':['copy','cpp','wait_copy','wrong_mode','double_close'],'defs':{
 'copy':fn({},'any',copy_body),
 'cpp':fn({'x':'i64'},'any',[B('formatted',cpp('cpp.format_i64',value=R('x'))),
     E(rec(formatted=R('formatted'),joined=cpp('cpp.join_bytes',left=R('formatted'),right=C([0,255]))))]),
 'wait_copy':fn({},'any',[{'op':'wait','event':'release','target':'released','timeout':C(10)},E(call('copy'))]),
 'wrong_mode':fn({},'any',[B('out',io('file.output')),E(io('file.read',handle=R('out'),max=C(1)))]),
 'double_close':fn({},'unit',[B('in',io('file.input')),B('first',io('file.close',handle=R('in'))),E(io('file.close',handle=R('in')))])
}}
def branch(mode,value):return {'op':'activate','mode':'once','cond':P('eq',R('mode'),C(mode)),'body':[E(value)],'else':[]}
app['exports'].append('main')
app['defs']['main']=fn({'mode':'text','x':'i64','count':'i64','left':{'list':'i64'},'right':{'list':'i64'},'fake':'any'},'any',[
 branch('copy',call('copy')),branch('cpp',call('cpp',x=R('x'))),branch('wait_copy',call('wait_copy')),
 branch('wrong_mode',call('wrong_mode')),branch('double_close',call('double_close')),
 branch('random',io('random.os_bytes',count=R('count'))),
 branch('oversize',cpp('cpp.join_bytes',left=R('left'),right=R('right'))),
 branch('forged',io('file.read',handle=R('fake'),max=C(1))),
 branch('no_output',io('file.output')),
 branch('builtin',call(pin('Bind.Native','c.add'),a=R('x'),b=C(5))),
 E(C(None))])
def provider(package='BindCpp',version='1',operation='format_i64',params=None,returns=None):
 return {'package':package,'version':version,'operation':operation,'abi':'bind-c-v1',
         'params':{'value':'bool'} if params is None else params,'returns':{'list':'i64'} if returns is None else returns}
def one(imp,arg,atomic=False):
 expr=call('native',**arg)
 body=[{'op':'atomic','body':[B('result',expr)]},E(C(None))] if atomic else [E(expr)]
 return {'schema':1,'entry':'main','imports':{'native':imp},'defs':{'main':fn({},'unit' if atomic else imp['returns'],body)}}
def fixtures():
 bundle={'schema':'bind-bundle-v1','entry':pin('stdlib-native-probe','main'),'packages':[app,*[json.loads((ROOT/'stdlib'/n).read_bytes()) for n in ('Bind.IO@1.json','Bind.Cpp@1.json','Bind.Native@1.json')]]}
 return {'bundle':bundle,
   'bad_signature':one(provider(),{'value':C(True)}),
   'atomic':one(provider(params={'value':'i64'}),{'value':C(1)},atomic=True),
   'future_version':one(provider(version='2',params={'value':'i64'}),{'value':C(1)}),
   'java':one(provider('BindJava','1','crc32',{'bytes':{'list':'i64'}},'i64'),{'bytes':C([0,255])})}
if __name__=='__main__':
 out=ROOT/'.codegen-tmp/stdlib-units'
 out.mkdir(parents=True,exist_ok=True)
 for name,obj in fixtures().items():
  (out/f'{name}-source.json').write_text(json.dumps(obj,separators=(',',':'),ensure_ascii=False))
 (out/'link-args.json').write_text(json.dumps({'source':fixtures()['bundle']},separators=(',',':'),ensure_ascii=False))
