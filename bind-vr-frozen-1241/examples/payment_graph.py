"""Author migrated Bind VR payment graph. Python only constructs JSON source.

All business conditions, retry limits, backoff, late receipt routing, terminal
UI/reconciliation outputs and command lists are expressions/activations in the
JSON graph executed by runtime.engine.Engine. DurableRuntime is generic.
"""
import json
from pathlib import Path
from examples.build_examples import const as C, ref as R, prim as P, call as Call, record as Rec, array as Arr, bind as B, end as End, once as If, D, graph


def g(value,key):return P('get',value,C(key))
def f(name):return g(R('state'),name)
def e(name):return g(R('event'),name)
def eq(a,b):return P('eq',a,b)
def lt(a,b):return P('lt',a,b)
def add(a,b):return P('add',a,b)
def both(a,b):return P('and',a,b)
def either(a,b):return P('or',a,b)
def cmd(op,**fields):return Rec(op=C(op),**fields)
def append(a,x):return P('append',a,x)
def chain(prefix,*items):
    for item in items:prefix=append(prefix,item)
    return prefix

def output(state,commands,reconcile=None):
    return Rec(state=state,commands=commands,**({'reconcile':reconcile} if reconcile is not None else {}))

def state_record(state,round=None,known=None):
    return Rec(key=g(state,'key'),params=g(state,'params'),replaySafe=g(state,'replaySafe'),timer_error=g(state,'timer_error'),
               round=round if round is not None else g(state,'round'),limit=g(state,'limit'),
               known=known if known is not None else g(state,'known'),policy=g(state,'policy'))

def reconcile_record(state,front,known):
    return Rec(key=g(state,'key'),params=g(state,'params'),front=front,known=known,policy=g(state,'policy'))

def build(*,limit=3,timeout_ms=3000,backoff_ms=250,ttl_ms=5000,late_success=True,paid_priority=2,policy='v1'):
    defs={}
    # Public step delegates pure event decisions to definitions; no hidden
    # continuation is needed after a process crash. State carries round+policy.
    defs['Payment.initial']=D({'request':'any'},'any',[
       End(Rec(key=g(R('request'),'key'),params=g(R('request'),'params'),replaySafe=g(R('request'),'replaySafe'),
               timer_error=g(R('request'),'timer_error'),round=C(0),limit=P('select',g(R('request'),'replaySafe'),C(limit),C(1)),
               known=C('unknown'),policy=C(policy)))])
    defs['Payment.attempt']=D({'state':'any','round':'i64','prefix':{'list':'any'}},'any',[
        B('next_state',state_record(R('state'),round=R('round'))),
        End(output(R('next_state'),chain(R('prefix'),
            cmd('open',context=R('round'),parent=C('root'),timeout=C(timeout_ms)),
            cmd('dispatch',context=R('round'),endpoint=C('simulated_charge'),operation_key=f('key'),payload=f('params'),
                metadata=Rec(round=R('round')),receipt_kind=C('receipt'),priorities=C({'paid':paid_priority,'failed':20,'network':20,'pending409':20,'declined':20,'invalid_receipt':20}),
                allow_expired=C(['paid'] if late_success else []),allow_closed=C(['paid']),
                lease=C({'watchdog_ms':5000,'retain_on_expired':late_success,'watch_action':'terminate_if_isolated'})),
            cmd('schedule',context=R('round'),after=P('select',f('timer_error'),C(0),C(timeout_ms)),priority=C(10),
                kind=P('select',f('timer_error'),C('timer_failed'),C('timeout')),payload=Rec(round=R('round'))))))])
    defs['Payment.finish']=D({'state':'any','reason':'text','value':'any','prefix':{'list':'any'},'known':'text'},'any',[
        B('commands',append(R('prefix'),cmd('emit',name=P('concat',C('view.'),R('reason')),value=R('value')))),
        If(either(eq(R('reason'),C('unknown')),eq(R('reason'),C('cancelled'))),[
            B('commands',append(R('commands'),cmd('emit',name=P('concat',C('reconcile.'),R('reason')),value=f('key'))))]),
        B('commands',append(R('commands'),cmd('close',context=C('root')))),
        End(output(R('state'),R('commands'),reconcile_record(R('state'),R('reason'),R('known'))))])
    defs['Payment.advance']=D({'state':'any','prefix':{'list':'any'}},'any',[
        If(eq(f('known'),C('confirmed')),[End(Call('Payment.finish',state=R('state'),reason=C('unknown'),
            value=Rec(reason=C('confirmed_by_reconciliation')),prefix=R('prefix'),known=C('confirmed')))]),
        If(lt(f('round'),f('limit')),[End(Call('Payment.attempt',state=R('state'),round=add(f('round'),C(1)),prefix=R('prefix')))]),
        End(Call('Payment.finish',state=R('state'),reason=C('unknown'),value=Rec(reason=C('attempt_limit')),prefix=R('prefix'),known=C('unknown')))])
    defs['Payment.timeout']=D({'state':'any','event':'any'},'any',[
        If(eq(e('context'),f('round')), [End(Call('Payment.advance',state=R('state'),prefix=Arr(cmd('expire',context=e('context'),ttl=C(ttl_ms)))))]),
        End(output(R('state'),Arr()))])
    defs['Payment.late_reconcile']=D({'state':'any','event':'any','receipt':'any'},'any',[
        B('commands',Arr(cmd('resolve',operation_key=f('key'),status=C('confirmed')),
                         cmd('emit',name=C('reconcile.late'),value=g(R('receipt'),'result')))),
        If(eq(e('root_phase'),C('Closed')),[
            B('reconciled',reconcile_record(R('state'),f('front'),C('confirmed'))),
            End(output(R('reconciled'),R('commands'),R('reconciled')))]),
        End(output(state_record(R('state'),known=C('confirmed')),R('commands')))])
    defs['Payment.receipt']=D({'state':'any','event':'any'},'any',[
        B('receipt',e('receipt')),B('outcome',g(R('receipt'),'outcome')),
        If(both(both(eq(R('outcome'),C('paid')),g(R('receipt'),'authorized')),g(R('receipt'),'terminal')),[
            If(either(eq(e('phase'),C('Closed')),eq(e('root_phase'),C('Closed'))),[
                End(Call('Payment.late_reconcile',state=R('state'),event=R('event'),receipt=R('receipt')))]),
            End(Call('Payment.finish',state=R('state'),reason=C('paid'),value=g(R('receipt'),'result'),
                     prefix=Arr(cmd('resolve',operation_key=f('key'),status=C('confirmed'))),known=C('confirmed')))]),
        # Non-success from an earlier context is never allowed to affect a new
        # round. The journal also enforces the explicit receipt subscriptions.
        If(either(eq(e('phase'),C('Expired')),eq(e('phase'),C('Closed'))),[End(output(R('state'),Arr()))]),
        If(P('ne',e('context'),f('round')),[End(output(R('state'),Arr()))]),
        If(both(both(eq(R('outcome'),C('declined')),g(R('receipt'),'authorized')),g(R('receipt'),'terminal')),[
            End(Call('Payment.finish',state=R('state'),reason=C('declined'),value=g(R('receipt'),'result'),
                     prefix=Arr(cmd('resolve',operation_key=f('key'),status=C('failed'))),known=C('failed')))]),
        If(either(eq(R('outcome'),C('network')),eq(R('outcome'),C('pending409'))),[
            End(output(R('state'),Arr(cmd('close',context=e('context')),
                cmd('schedule',context=C('root'),priority=C(30),after=C(backoff_ms),kind=C('backoff'),payload=Rec(round=f('round'))))))]),
        End(Call('Payment.finish',state=R('state'),reason=C('unknown'),
                 value=P('select',eq(R('outcome'),C('invalid_receipt')),C({'source':'charge','detail':'unmatched receipt'}),g(R('receipt'),'result')),
                 prefix=Arr(),known=C('unknown')))])
    defs['Payment.step']=D({'state':'any','event':'any'},'any',[
        If(eq(e('kind'),C('start')),[End(Call('Payment.attempt',state=Call('Payment.initial',request=R('state')),round=C(1),prefix=Arr()))]),
        If(eq(e('kind'),C('receipt')),[End(Call('Payment.receipt',state=R('state'),event=R('event')))]),
        If(eq(e('kind'),C('cancel')),[End(Call('Payment.finish',state=R('state'),reason=C('cancelled'),
           value=Rec(reason=C('cancelled')),prefix=Arr(),known=f('known')))]),
        If(eq(e('kind'),C('timeout')),[End(Call('Payment.timeout',state=R('state'),event=R('event')))]),
        If(eq(e('kind'),C('timer_failed')),[End(Call('Payment.finish',state=R('state'),reason=C('unknown'),
            value=Rec(source=C('timer')),prefix=Arr(),known=C('unknown')))]),
        If(eq(e('kind'),C('backoff')),[
            If(eq(g(e('payload'),'round'),f('round')),[End(Call('Payment.advance',state=R('state'),prefix=Arr()))])]),
        End(output(R('state'),Arr()))])
    return graph('Payment.step',defs)


def request(key='o',safe=True,timer_error=False):
    return {'key':key,'params':{'amount':1200,'currency':'CNY'},'replaySafe':safe,'timer_error':timer_error}


def cancel_at(runtime,root,when):return runtime.post(root,'cancel',{},at=when,priority=1,event_id=f'cancel:{root}:{when}')

if __name__=='__main__':
    (Path(__file__).parent/'payment_vr.json').write_text(json.dumps(build(),ensure_ascii=False,indent=2)+'\n')
