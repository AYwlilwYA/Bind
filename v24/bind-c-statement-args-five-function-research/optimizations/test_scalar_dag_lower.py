"""Own structural evaluator only; this is emphatically not the Bind core."""
import copy,itertools,json
import typed_cfg_contract as C
from scalar_dag_lower import lower

def val(x,env):
    if x['op']=='const':return x['value']
    if x['op']=='ref':return env[x['id']]
    assert x['op']=='prim' and x['name']=='eq'
    a,b=(val(z,env) for z in x['args']);return a==b
def run(f,args):
    env=dict(zip(f['params'],args))
    def body(ops):
        for o in ops:
            if o['op']=='bind':env[o['target']]=val(o['value'],env)
            elif o['op']=='activate':body(o['body'] if val(o['cond'],env) else o['else'])
            elif o['op']=='end':return val(o['value'],env)
            else:assert False
    return body(f['body'])
def blk(i,p,s,term,ops=(),phi=()):
    return dict(id=i,predecessors=p,successors=s,terminator=term,ops=list(ops),phi=list(phi),memory_phi=[])
def fixture(second=False):
    # Two parallel incoming values reverse source order on one edge.
    phi=[{'dst':d,'type':'i64','incoming':[{'pred':1,'src':{'ssa':a}},{'pred':2,'src':{'ssa':b}}]}for d,a,b in [('u','x','y'),('v','y','x')]]
    return dict(schema=C.SCHEMA,origin={'kind':'synthetic','fixture_sha256':'0'*64},entry=0,params=[dict(name='c',type='bool'),dict(name='x',type='i64'),dict(name='y',type='i64')],returns='i64',blocks=[
        blk(0,[],[1,2],dict(op='branch',cond='c',true=1,false=2)),blk(1,[0],[3],dict(op='goto',target=3)),blk(2,[0],[3],dict(op='goto',target=3)),blk(3,[1,2],[],dict(op='return',value='v' if second else 'u'),phi=phi)])
def lower_cfg(x):
    raw=C.canon(x);return lower(raw,expected_raw_sha256=C.digest(raw),expected_origin='synthetic')
count=0
for second in [False,True]:
    f,proof=lower_cfg(fixture(second))
    for c,x,y in itertools.product([False,True],[-2,0,5],[-9,0,7]):
        assert run(f,[c,x,y])==((y if c else x) if second else (x if c else y));count+=1
    paths=[e for e in proof['path_events'] if e['phi']]
    assert len(paths)==2 and all(len(e['phi'])==2 for e in paths)
    for branch in f['body'][1]['body'],f['body'][1]['else']:
        assert branch[0]['target']==paths[0 if branch is f['body'][1]['body'] else 1]['phi'][0]['scratch']
        p=[q for q in paths if q['phi'][0]['scratch']==branch[0]['target']][0]['phi']
        assert [x['target'] for x in branch[:4]]==[p[0]['scratch'],p[1]['scratch'],p[0]['destination'],p[1]['destination']]
controls=[]
def rejected(name,x):
    try:lower_cfg(x)
    except C.Refusal as e:controls.append((name,e.code))
    else:raise AssertionError(name)
x=fixture();x['blocks'][3]['phi'][0]['incoming'].pop();rejected('missing predecessor',x)
x=fixture();x['blocks'][3]['phi'][0]['incoming'][0]['src']={'ssa':'c'};rejected('wrong phi type',x)
x=fixture();x['blocks'][3]['memory_phi']=[{}];rejected('memory phi',x)
x=fixture();x['blocks'][0]['terminator']={'op':'indirect'};rejected('dynamic',x)
x=fixture();x['blocks'][3]['ops']=[dict(op='add',dst='z',type='i64',lhs='u',rhs='v')];rejected('unsupported op',x)
x=fixture();x['blocks'][3]['phi']=[];x['blocks'][3]['terminator']=dict(op='goto',target=1);x['blocks'][3]['successors']=[1];x['blocks'][1]['predecessors']=[0,3];rejected('reachable cycle',x)
print(json.dumps({'own_structural_evaluator_value_cases':count,'controls':controls,'original_bind_execution':False},sort_keys=True))
