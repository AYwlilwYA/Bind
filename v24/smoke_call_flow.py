#!/usr/bin/env python3
"""Source rebuilt interpreted call-flow v2: actual producer vs equal-valued unused producer."""
import argparse,copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
R=Path(__file__).resolve().parent;sys.path.insert(0,str(R/'bind-v35-call-flow/src'))
from call_flow_evidence import Evidence,canon,sha,journal,reach_data
p=argparse.ArgumentParser();p.add_argument('--call-flow-core',type=Path,required=True);a=p.parse_args()
c=a.call_flow_core.resolve();h=hashlib.sha256(c.read_bytes()).hexdigest()
def call(*args):
    p=subprocess.run([str(c),*map(str,args)],capture_output=True,text=True,timeout=120);x=json.loads(p.stdout);assert not p.returncode and x['ok'],x;return x
C=lambda v:{'op':'const','value':v};Ref=lambda n:{'op':'ref','id':n};Bind=lambda n,v:{'op':'bind','target':n,'value':v};End=lambda v:{'op':'end','value':v};Call=lambda n,**args:{'op':'call','target':n,'args':[{'port':k,'value':v}for k,v in args.items()]}
source={'schema':1,'entry':'main','defs':{'one':{'params':{},'returns':'i64','body':[End(C(7))]},'two':{'params':{},'returns':'i64','body':[End(C(7))]},'consumer':{'params':{'payload':'i64'},'returns':'i64','body':[End(Ref('payload'))]},'main':{'params':{},'returns':'i64','body':[Bind('a',Call('one')),Bind('b',Call('two')),End(Call('consumer',payload=Ref('b')))]}}}
with tempfile.TemporaryDirectory(prefix='bind-call-flow-test-')as t:
    d=Path(t);src=d/'source.json';wire=d/'checked.json';src.write_bytes(canon(source))
    tr=call('translate',src,'--expect-source-sha',sha(source));ir=tr['ir'];wire.write_bytes(canon(ir));digest=sha(ir)
    assert call('check-ir',wire,'--expect-ir-sha',digest,'--revision','1')['independent_transport_verified']
    def observe(limit):
        common=['--args','{}','--trace-limit',limit,'--budget','100000','--revision','1','--call-flow-trace']
        x=call('run',src,'--expect-source-sha',sha(source),*common)
        y=call('run-ir',wire,'--expect-ir-sha',digest,*common)
        assert x['value']==y['value']==7 and x['steps']==y['steps'] and x['trace']['events']==y['trace']['events']
        lock={'core_sha256':h,'raw_program_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'kind':'source','expected_canonical_sha256':sha(source),'revision':1,'authority':None}
        j=journal(lock,'main','same-value',{},x,0,limit);e=Evidence(j,ir,h);return j,e,e.report()
    j,e,g=observe(512)
    one=next(x for x in e.events if x['kind']=='return'and x['definition']=='one');two=next(x for x in e.events if x['kind']=='return'and x['definition']=='two');cons=next(x for x in e.events if x['kind']=='activation'and x['definition']=='consumer')
    assert one['value']==two['value'] and reach_data(g,one['seq'],cons['seq'])['status']=='unknown' and reach_data(g,two['seq'],cons['seq'])['status']=='observed_data_dependency'
    bad=copy.deepcopy(j);next(x for x in bad['result']['actual']['trace']['events']if x['kind']=='call_flow_result'and x['child_definition']=='two')['child_context']=one['context']
    bad['result_sha256']=sha(bad['result']);bad.pop('journal_sha256');bad['journal_sha256']=sha(bad)
    try:Evidence(bad,ir,h)
    except ValueError:pass
    else:raise AssertionError('forged actual producer admitted')
    _,_,short=observe(8);assert short['status']=='unknown' and not short['edges']
    print(json.dumps({'ok':True,'actual_source_core_sha256':h,'same_source_ir_events':True,'unused_equal_producer':'unknown','actual_consumed_producer':'observed_data_dependency','forged_child_rejected':True,'truncated':'unknown','scope':'new interpreted call-flow v2, no native/scheduler or arbitrary mathematical causality'},sort_keys=True))
