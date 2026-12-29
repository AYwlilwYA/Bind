"""Independent local relation probe, using ordinary checked Bind graph predicates.

Not a second source checker, runtime, universal proof system or approval gate.
The trusted program checker supplies admitted graph and effect footprints.
Only literal/immutable-scalar bindings and a small sound guard abstraction
are projected. Unknown remains an explicit runtime-check obligation.
"""
from dataclasses import dataclass
import hashlib,json
from copy import deepcopy
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'bind-vr'))
from runtime.checker import analyze

SCALARS={'i64','bool','text'}
LO=-(1<<63);HI=(1<<63)-1
CMP={'eq','ne','lt','le','gt','ge'}
NEG={'eq':'ne','ne':'eq','lt':'ge','le':'gt','gt':'le','ge':'lt'}
REV={'eq':'eq','ne':'ne','lt':'gt','le':'ge','gt':'lt','ge':'le'}

def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def literal_type(v):
    if type(v)is bool:return 'bool'
    if type(v)is int and LO<=v<=HI:return 'i64'
    if type(v)is str:return 'text'
    return None

@dataclass(frozen=True)
class Value:
    typ:str
    constant:bool
    value:object

@dataclass(frozen=True)
class Atom:
    op:str
    left:Value
    right:Value

def const(v):
    t=literal_type(v)
    return Value(t,True,v) if t else None

def variable(t,key):
    return Value(t,False,key) if isinstance(t,str) and t in SCALARS else None

def get_value(expr,env):
    if not isinstance(expr,dict):return None
    if expr.get('op')=='const':return const(expr['value'])
    if expr.get('op')=='ref':return env.get(expr['id'])
    # Other computations are legal Bind; no abstract result is fabricated.
    return None

def _compare(op,L,R):
    return {'eq':lambda:L==R,'ne':lambda:L!=R,'lt':lambda:L<R,'le':lambda:L<=R,'gt':lambda:L>R,'ge':lambda:L>=R}[op]()

def normal_form(e,env,polarity=True):
    """Facts sound on a *normal* true/false edge. Return atoms, completeness."""
    if not isinstance(e,dict):return [],False
    v=get_value(e,env)
    if v is not None and v.typ=='bool':
        return [Atom('eq',v,const(polarity))],True
    if e.get('op')!='prim':return [],False
    k=e.get('name');args=e.get('args',[])
    if k=='not' and len(args)==1:return normal_form(args[0],env,not polarity)
    if (k=='and' and polarity or k=='or' and not polarity) and len(args)==2:
        a,ac=normal_form(args[0],env,polarity);b,bc=normal_form(args[1],env,polarity)
        return a+b,ac and bc
    if k not in CMP or len(args)!=2:return [],False
    L,R=(get_value(a,env) for a in args)
    if L is None or R is None or L.typ!=R.typ or k not in ('eq','ne') and L.typ!='i64':return [],False
    # Only unary comparisons to a constant, or reflexive comparisons.
    if not L.constant and not R.constant and L!=R:return [],False
    return [Atom(k if polarity else NEG[k],L,R)],True

def feasible(atoms):
    """Exact satisfiability for the recognized conjunction of unary atoms."""
    ds={}
    for a in atoms:
        op,l,r=a.op,a.left,a.right
        if l.typ!=r.typ:raise ValueError('internal typed comparison mismatch')
        if l.constant and r.constant:
            if not _compare(op,l.value,r.value):return False
            continue
        if l==r:
            if op in ('ne','lt','gt'):return False
            continue
        if l.constant:l,r=r,l;op=REV[op]
        if not r.constant:raise ValueError('unsupported internal atom')
        # Value's type is part of observation identity, even bool/int.
        domain=ds.setdefault(l,{'lo':LO,'hi':HI,'equal':None,'has_eq':False,'exclude':set()})
        z=r.value
        if op=='eq':
            if domain['has_eq'] and domain['equal']!=z:return False
            domain['has_eq']=True;domain['equal']=z
        elif op=='ne':domain['exclude'].add(z)
        elif op=='lt':domain['hi']=min(domain['hi'],z-1)
        elif op=='le':domain['hi']=min(domain['hi'],z)
        elif op=='gt':domain['lo']=max(domain['lo'],z+1)
        elif op=='ge':domain['lo']=max(domain['lo'],z)
    for key,d in ds.items():
        lo,hi=d['lo'],d['hi'];x=d['equal'];neq=d['exclude']
        if key.typ=='i64':
            if d['has_eq'] and not lo<=x<=hi:return False
            if lo>hi or hi-lo+1<=sum(lo<=v<=hi for v in neq):return False
        elif key.typ=='bool' and neq=={False,True}:return False
        if d['has_eq'] and x in neq:return False
    return True

def imply(premises,goals,complete):
    if not feasible(premises):return 'runtime_check','inconsistent antecedent; separate reachability evidence needed'
    if not feasible(premises+goals):return 'rejected','recognized input facts contradict required predicate on this edge (not a reachability proof)'
    if complete and all(not feasible(premises+[Atom(NEG[g.op],g.left,g.right)]) for g in goals):
        return 'proven','normal edge facts entail exact recognized predicate'
    return 'runtime_check','unsupported predicate or insufficient facts; obligation remains'

def _collect_bound_names(node):
    result=set()
    todo=[node]
    while todo:
        x=todo.pop()
        if isinstance(x,list):todo.extend(x)
        elif isinstance(x,dict):
            if x.get('op')=='const':continue
            if x.get('op')=='bind':result.add(x['target'])
            if x.get('op')=='wait':result.add(x['target'])
            if x.get('op')=='spawn' and 'bind' in x:result.add(x['bind'])
            todo.extend(x.values())
    return result

def _captured_targets(graph):
    todo=[graph['defs']];out=set()
    while todo:
        x=todo.pop()
        if isinstance(x,list):todo.extend(x)
        elif isinstance(x,dict):
            if x.get('op')=='const':continue
            if x.get('op')=='closure':out.add(x['target'])
            todo.extend(x.values())
    return out

def _edge_environment(fn,caller,path,use_values):
    """Path is a revision-bound locator, not a stable NodeID in old schema1.
    Only direct call as end.value/bind.value inside explicit activation blocks.
    For effectful/captured functions we derive only literal arguments.
    """
    env={k:variable(v,('entry-port',caller,k)) for k,v in fn['params'].items()} if use_values else {}
    facts=[];block=fn['body'];tail=list(path);uncertain=False
    # path is [body,statement_index,...,value] under a caller definition.
    if not tail or tail.pop(0)!='body':raise ValueError('invalid call location')
    while True:
        if not tail or type(tail[0])is not int or not 0<=tail[0]<len(block):raise ValueError('invalid statement location')
        ix=tail.pop(0)
        for prev in block[:ix]:
            if not use_values:continue
            op=prev.get('op')
            if op=='bind':env[prev['target']]=get_value(prev.get('value'),env)
            elif op=='end':uncertain=True
            else:
                # No whole-program execution or speculation; prior branch/loop
                # may assign any of these locals, so discard their relationship.
                for name in _collect_bound_names(prev):env[name]=None
        stmt=block[ix]
        if tail==['value'] and stmt.get('op') in ('bind','end'):
            if stmt['value'].get('op')!='call':raise ValueError('target not a direct call expression')
            return stmt['value'],env,facts,uncertain
        if not tail or tail[0] not in ('body','else') or stmt.get('op')!='activate':raise ValueError('not a supported direct branch call location')
        branch=tail.pop(0)
        if use_values:
            if stmt['mode']!='once':
                # Loop values and guards may involve repeated/changed locals.
                for name in _collect_bound_names(stmt):env[name]=None
            else:
                f,_=normal_form(stmt['cond'],env,branch=='body')
                facts.extend(f)
        block=stmt.get(branch,[])

def prove_edge(program,caller,path,expected_target,rule_graph,rule_id,port_binding):
    """Local connect/receipt extension. Rule graph is *separate input*.
    Does not grant approval or install the guard. Reuses actual checker.
    """
    # Existing checker owns transport/resource validation. Exact checked
    # snapshots are copied, then processed, never mutate caller objects.
    analyze(program);analyze(rule_graph) # validate input before materializing
    p=deepcopy(program);r=deepcopy(rule_graph)
    pa=analyze(p);ra=analyze(r) # evidence must bind exact checked snapshots
    pdef=p['defs'][caller];rule=r['defs'][rule_id]
    ruleinfo=ra['definitions'][rule_id]
    if ruleinfo['effects'] or rule['returns']!='bool' or rule.get('exits',['value'])!=['value'] or rule.get('type_params',[]):raise ValueError('relation must be pure single-exit Bool definition')
    use_values=not pa['definitions'][caller]['effects'] and caller not in _captured_targets(p)
    call,env,premises,uncertain=_edge_environment(pdef,caller,path,use_values)
    target=call['target']
    base={'program_sha256':digest(p),'constraint_graph_sha256':digest(r),'constraint_def_id':rule_id,'caller':caller,'revision_bound_path':list(path),'target':target,'expected_target':expected_target,'port_binding':dict(port_binding),
          'proof_scope':'local normal edge in direct by-value activation; no reachability or independent business proof','guard_installed':False,
          'evidence_kind':'static-local-implication','independent_approval':'not asserted','whole_connection_status':'not evaluated',
          'actual':p['defs'][target]['params'],'formal':rule['params'],
          'connection_types':'existing checker admitted graph; this probe only exact scalar ports',
          'actual_effects':pa['definitions'][target]}
    def result(status,reason,**extra):
        return {**base,'status':status,'reason':reason,
                'obligations':[] if status=='proven' else [{'kind':'local-relation','status':status,'rule':rule_id,'reason':reason}],**extra}
    if target!=expected_target:return result('rejected','stable target identity changed')
    if set(port_binding)!=set(rule['params']):return result('rejected','rule formal binding changed')
    formal=p['defs'][target]['params'];args={v['port']:v['value'] for v in call['args']}
    remap={}
    for q,t in rule['params'].items():
        port=port_binding[q]
        if port not in formal or port not in args:return result('rejected','stable observed port missing')
        if not isinstance(t,str) or t not in SCALARS or formal[port]!=t:
            return result('runtime_check','needs shared canonical type/role connection; no scalar proof')
        v=get_value(args[port],env)
        if v is None or v.typ!=t:
            # It can be a valid complex expression; do not guess its value.
            v=variable(t,('unproved-call-port',caller,str(path),port))
        remap[q]=v
    if uncertain:return result('runtime_check','prior control may be unreachable; not establishing proof')
    if len(rule['body'])!=1 or rule['body'][0]['op']!='end':return result('runtime_check','predicate outside automatic fragment; can execute on real observation')
    goals,complete=normal_form(rule['body'][0]['value'],remap)
    status,why=imply(premises,goals,complete)
    return result(status,why,recognized_guard_atoms=len(premises),recognized_goal_atoms=len(goals),predicate_complete=complete,
                  derivation='constant bindings and conservative branch-local scalar facts' if use_values else 'constant bindings only')

def observation_survives(kind,identity,*,effect_summary,boundary='sequential'):
    """Derived frame *condition*, not a proof that shared state remains current.
    A local checked footprint cannot exclude writes by other activations.
    A separate Context version/transaction witness is needed for that.
    """
    if kind=='immutable_scalar_snapshot':return 'proven','value snapshot is immutable (not current-state claim)'
    if boundary!='sequential':return 'runtime_check','shared current state/resource may have changed across boundary'
    effects=set(effect_summary['effects']);writes=set(effect_summary['writes'])
    if kind!='current_cell':return 'runtime_check','need genuine live resource/external observation and identity'
    if '*' in writes or identity in writes or effects-{'read','write'}:
        return 'runtime_check','possible write, dynamic alias, or activation effect invalidates fact'
    return 'runtime_check','local checked footprint disjoint; still needs actual isolation/version witness against other activations'


class CellObservations:
    """In-process trusted runtime adapter; no caller-supplied proof fields.

    This small adapter reads the actual CellStore version/value through its
    lock-backed API. Revalidation establishes only an observed point-in-time
    fact; no lease, future-current-state claim, or universal proof.
    """
    def __init__(self,store):
        from runtime.concurrency import CellStore
        if type(store) is not CellStore:raise ValueError('trusted CellStore instance required')
        self._store=store
        self._observed={}
        self._next=1
    def observe(self,key):
        version,value=self._store.read_version(key)
        t=literal_type(value)
        if t is None:raise ValueError('first observation probe requires scalar state')
        token=self._next;self._next+=1
        self._observed[token]=(key,version,value,t)
        return {'observation':token,'cell':key,'version':version,'value':value,'type':t,'status':'observed'}
    def revalidate(self,token):
        if type(token)is not int or token not in self._observed:raise ValueError('unknown local observation')
        key,version,value,t=self._observed[token]
        actual_version,actual_value=self._store.read_version(key)
        same=actual_version==version and literal_type(actual_value)==t and actual_value==value
        return {'observation':token,'cell':key,'observed_version':version,'current_observed_version':actual_version,
                'same_observation':same,'status':'observed' if same else 'runtime_check',
                'reason':'same version/value at revalidation point; no future lease' if same else 'stale observation; new observation or transaction needed'}
