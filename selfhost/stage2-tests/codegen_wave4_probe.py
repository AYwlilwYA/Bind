"""Actual native async-generator + independent verified-IR execution audit.

Input files are Bind-produced raw IR from tooling's Wave4 source checker/lowerer.
The source programs themselves are not regenerated here, and no external
payment provider is invoked. Build prerequisites are the separately evidenced
candidate native generator and native-only kernel/provider link receipts. This
probe checks source/old-target equivalence before reusing any existing ELF.
"""
import hashlib, json, subprocess, os
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.codegen-tmp'
OUT=BASE/'wave4'
IR=ROOT/'stage2-evidence/lower-wave4'
GEN=BASE/'wave2-units/async-generator-multitu.elf'
VM=ROOT.parent/'bind-selfhost-v2-ir-cli-probe/build/bind'
VER=BASE/'wave2/verify-closure.elf'
DEST=ROOT/'stage2-evidence/codegen/wave4-native-actual-bind-ir.json'
NAMES=('native_callback','native_integrated','native_scale','payment_vr')
ELFS={n:(BASE/f'wave2-async/{n.removeprefix("native_")}-generated.elf' if n in NAMES[:2]
         else OUT/f'{n}.elf') for n in NAMES}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def read(path):return json.loads(Path(path).read_bytes())
def command(argv):
    p=subprocess.run([str(x) for x in argv],text=True,capture_output=True,timeout=120)
    try:r=json.loads(p.stdout)
    except Exception as e:raise AssertionError((p.returncode, str(argv[0]),p.stdout[:500],p.stderr[:500])) from e
    assert p.returncode==(0 if r['ok'] else 1),r
    return r

def ir_path(name):return IR/f'{name}-actual-ir.json'
def admit(name):
    p=ir_path(name); checked=command([VER,p]); assert checked['ok']
    ir=read(p); independent=read(IR/f'{name}-stage0.json')['ir']; assert ir==independent
    args=OUT/f'{name}-actual-args.json'
    args.write_text(canonical({'ir':ir}))
    result=command([GEN,'--args-file',args,'100000000']); assert result['mode']=='native_aot'
    descriptor=result['value']; assert descriptor['ok'] and descriptor['runtime']=='bind-selfhost-async-cpp-v1'
    emitted=descriptor['source'].encode()
    assert emitted==(OUT/f'{name}.cpp').read_bytes(),name
    if name in NAMES[:2]:
        assert emitted==(BASE/f'wave2-async/{name.removeprefix("native_")}-generated.cpp').read_bytes()
    # ELF proof is independent of receipt text.
    artifact=ELFS[name]
    symbols=subprocess.check_output(['nm','-C',artifact],text=True)
    assert 'VM::step(' not in symbols and 'VM::Impl::step(' not in symbols and 'bind::lower(' not in symbols
    assert 'bind_selfhost_resume_' in symbols and artifact.read_bytes()[:4]==b'\x7fELF'
    receipt={'ir_sha256':sha(p),'stage0_ir_equal':True,'verified_ir':checked,
             'generator_ticks':result['steps'],'source_sha256':sha(OUT/f'{name}.cpp'),
             'source_bytes':len(emitted),'elf_sha256':sha(artifact),'elf_bytes':artifact.stat().st_size,
             'reused_exact_generated_source':name in NAMES[:2],'no_old_lower_or_VM_step':True}
    print('codegen',name,receipt,flush=True)
    return receipt

def compare(name,label,args,*,entry=None,quantum=128,extra=(),large=False):
    opts=['--args',canonical(args),'--quantum',str(quantum),'--revision','73']
    if entry:opts+=['--entry',entry]
    opts+=list(extra)
    a=command([ELFS[name],*opts])
    b=command([VM,'run-ir',ir_path(name),'--scheduler','--max-frames','256',*opts])
    assert a['mode']=='native_async_aot'
    for key in ('ok','value','code','outcome','events','late_events','commits','cells','callback','path','steps'):
        assert a.get(key)==b.get(key),(name,label,key,a.get(key),b.get(key))
    ae,be=a.get('execution',{}),b.get('execution',{})
    for key in be:
        if key not in ('max_native_region_ticks','native_regions'):
            assert ae.get(key)==be[key],(name,label,key,ae.get(key),be[key])
    if ae.get('steps',0):assert ae['native_regions']>0 and ae['max_native_region_ticks']>0
    print('run',name,label,a['ok'],a.get('code'),ae.get('steps'),ae.get('native_regions'),flush=True)
    row={'label':label,'name':name,'args':args,'options':opts[2:],'actual':a,'independent_ir_vm':b}
    if large:
        values=a['value']
        assert [r['value'] for r in values]==list(range(args['n']))
        assert all(r['status']=='returned' and r['version']==73 and not r['commits'] for r in values)
        assert ae['spawns']==args['n'] and ae['active']==0 and ae['quiescent'] and ae['peak_group_active']<=8
        # Large result has been compared row by row; preserve canonical full
        # receipt digest and the sample/metrics instead of a duplicated tree.
        row={'label':label,'name':name,'args':args,'options':opts[2:],'count':len(values),
             'test':'full result rows + outcomes/steps/cell state exact to independent IR VM',
             'result_sha256':digest(values),'first':values[:1],'last':values[-1:],
             'execution':ae,'all_returned_ordered_version73':True}
    rows.append(row)
    return a

if __name__=='__main__':
    receipts={name:admit(name) for name in NAMES}; rows=[]
    grant=('--allow-callback','builtin-c.i64')
    c='native_callback'
    assert compare(c,'success',{'input':7,'timeout':8},extra=grant,quantum=1)['value']=={'status':'event','value':21}
    assert compare(c,'negative',{'input':-13,'timeout':8},extra=grant)['value']=={'status':'event','value':-39}
    assert compare(c,'cross',{'input':7,'timeout':8},entry='cross',extra=grant)['value']=={'inner':{'status':'event','value':21},'outer':{'status':'timeout','value':None}}
    timeout=compare(c,'timeout',{'input':7,'timeout':1},extra=grant); assert timeout['value']=={'status':'timeout','value':None} and timeout['callback']['delivered']==0
    cancel=compare(c,'cancel',{'input':7,'timeout':8},extra=(*grant,'--cancel',canonical([{'delay':2,'priority':0}]))); assert cancel['code']=='E_CANCELLED' and cancel['callback']['live']==0
    assert compare(c,'denied',{'input':7,'timeout':8})['code']=='E_FFI_DENIED'
    assert compare(c,'overflow',{'input':9223372036854775807,'timeout':8},extra=grant)['code']=='E_OVERFLOW'
    assert compare(c,'forged reserved origin',{'input':7,'timeout':8},extra=(*grant,'--post',canonical([{'event':'@callback/builtin-c.i64','value':777,'delay':1}])))['code']=='E_CAPABILITY'
    i='native_integrated'
    wave={'ids':[1,2,3,4,5,6,7],'initial':10,'counter':'count','workers':3,'pending':12,'cancel_mod':3,'append_event':True}
    opts=('--cells',canonical({'count':0}),'--post',canonical([{'event':'append','value':[8,9],'delay':1}]))
    for q in (1,128):
        r=compare(i,f'Wave quantum={q}',wave,entry='Wave',quantum=q,extra=opts)
        assert r['cells']=={'count':6} and len(r['value'])==9
        assert [x['status'] for x in r['value']].count('cancelled')==3
        assert len(r['commits'])==6
        if q==128:assert max(x['attempts'] for x in r['commits'])>1
    assert compare(i,'shared closure',{},entry='Demo')['value']=={'before':16,'after':26}
    for n in (0,1,100,10000):
        compare('native_scale',f'{n} task rows',{'n':n},large=True)
    assert compare('native_scale','checked overflow',{'x':9223372036854775807},entry='Hot.root')['code']=='E_OVERFLOW'
    assert compare('native_scale','valid boundary',{'x':9223372036854775806},entry='Hot.root')['value']==9223372036854775807
    # Only pure local business-decision graph. No real dispatch, bank,
    # network, payment provider or side effect; compare command data.
    p='payment_vr'
    request={'key':'synthetic-audit-order','params':{'amount':1200,'currency':'CNY'},'replaySafe':True,'timer_error':False}
    def step(label,state,event):return compare(p,label,{'state':state,'event':event})['value']
    r=step('simulated payment start',request,{'kind':'start'})
    assert r['state']['round']==1 and [x['op'] for x in r['commands']]==['open','dispatch','schedule']
    state=r['state']
    for n in (1,2,3):
        r=step(f'local timeout round {n}',state,{'kind':'timeout','context':n})
        state=r['state']
        if n<3:assert state['round']==n+1 and any(x['op']=='dispatch' for x in r['commands'])
        else:assert not any(x['op']=='dispatch' for x in r['commands']) and r['reconcile']['front']=='unknown'
    start=step('not replay-safe start',{**request,'replaySafe':False},{'kind':'start'})
    r=step('not replay-safe timeout',start['state'],{'kind':'timeout','context':1})
    assert r['reconcile']['front']=='unknown' and not any(x['op']=='dispatch' for x in r['commands'])
    first=step('new simulated start',request,{'kind':'start'})['state']
    receipt={'kind':'receipt','context':1,'phase':'Active','root_phase':'Active','receipt':{'outcome':'paid','authorized':True,'terminal':True,'result':{'receipt':'SIMULATED'}}}
    r=step('authorized terminal simulated receipt',first,receipt); assert r['reconcile']['known']=='confirmed' and r['reconcile']['front']=='paid'
    r=step('untrusted simulated receipt',first,{**receipt,'receipt':{**receipt['receipt'],'authorized':False}})
    assert r['reconcile']['front']=='unknown' and r['reconcile']['known']=='unknown'
    r=step('late receipt after local unknown',{**state,'front':'unknown'}, {**receipt,'phase':'Closed','root_phase':'Closed'})
    assert r['reconcile']['known']=='confirmed' and any(x.get('name')=='reconcile.late' for x in r['commands'])
    r=step('cancel decision',first,{'kind':'cancel'}); assert r['reconcile']['front']=='cancelled'
    r=step('network receipt decision',first,{**receipt,'receipt':{**receipt['receipt'],'outcome':'network','terminal':False}})
    assert [x['op'] for x in r['commands']]==['close','schedule'] and r['commands'][1]['kind']=='backoff'
    out={'scope':'Actual Bind source-produced Wave4 IR, independently verified IR, true native generator -> static native continuations; no old lower or VM step in target ELF. Payment pure local simulated decisions only.',
         'native_generator_sha256':sha(GEN),'actual_target_receipts':receipts,'rows':rows,'case_count':len(rows)}
    DEST.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print('PASS',len(rows),sha(DEST),flush=True)
