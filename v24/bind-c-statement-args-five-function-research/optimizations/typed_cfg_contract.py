"""Portable first pure typed-CFG interface, not an official C capture / frontend.
Only explicitly selected canonical bytes are admitted. Structural verification
never authenticates a compiler or claims the caller's words are true metadata.
No IO (other than ordinary Python import), no runtime, no business authority.
"""
from __future__ import annotations
import hashlib,json,re
import forest
import cfg_compact as compact

SCHEMA='bind-bounded-typed-cfg-v1'
MAX_RAW=128*1024
MAX_BLOCKS=128
MAX_EDGES=256
MAX_OPS=256
MAX_VALUES=128
MAX_PHI=64
MAX_DOM_WORK=MAX_BLOCKS**3
MAX_INLINE_DEPTH=32
NAME=re.compile(r'[A-Za-z][A-Za-z0-9_]{0,63}\Z')
HEX=re.compile(r'[0-9a-f]{64}\Z')
TYPES={'bool','i64'}
class Refusal(ValueError):
    def __init__(self,code,message):super().__init__(message);self.code=code

def need(q,code,message):
    if not q:raise Refusal(code,message)
def exact(x,keys):need(type(x)is dict and set(x)==set(keys),'E_INPUT','exact typed CFG fields required')
def seq(x,limit):need(type(x)is list and len(x)<=limit,'E_RESOURCE','bounded explicit typed CFG list');return x
def ident(x):need(type(x)is str and NAME.fullmatch(x) is not None,'E_INPUT','exact bounded ASCII SSA name');return x
def bid(x):need(type(x)is int and 0<=x<2**31,'E_INPUT','exact nonnegative bounded block ID');return x
def typ(x):need(type(x)is str and x in TYPES,'E_SCOPE','only bool/i64 first-layer scalar types');return x
def sha_string(x):return type(x)is str and HEX.fullmatch(x) is not None
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(x):return hashlib.sha256(x).hexdigest()
def value(x,t):
    need((t=='bool' and type(x)is bool) or (t=='i64' and type(x)is int and -(2**63)<=x<2**63),'E_TYPE','exact scalar literal')
    return x

def parse(raw,expected):
    need(type(raw)is bytes and 0<len(raw)<=MAX_RAW,'E_RESOURCE','bounded canonical typed CFG bytes required')
    need(sha_string(expected) and digest(raw)==expected,'E_STALE','explicit selected raw typed CFG SHA mismatch')
    def pairs(z):
        out={}
        for k,v in z:need(k not in out,'E_INPUT','duplicate typed CFG JSON key');out[k]=v
        return out
    def bad(x):raise Refusal('E_TYPE','floating/nonfinite typed CFG values not admitted')
    try:
        x=json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_float=bad,parse_constant=bad)
        need(canon(x)==raw,'E_INPUT','canonical exact typed CFG bytes required')
    except Refusal:raise
    except (ValueError,UnicodeError,RecursionError,TypeError) as e:raise Refusal('E_INPUT','malformed or over-deep typed CFG input') from e
    return x

def origin_check(origin,expected_origin):
    need(expected_origin in ('synthetic','compiler_capture'),'E_INPUT','explicit expected upstream origin kind required')
    if expected_origin=='synthetic':
        exact(origin,('kind','fixture_sha256'));need(origin['kind']=='synthetic' and sha_string(origin['fixture_sha256']),'E_INPUT','explicit own synthetic fixture identity')
    else:
        exact(origin,('kind','source_sha256','compiler_sha256','metadata_sha256','capture_receipt_sha256'))
        need(origin['kind']=='compiler_capture' and all(sha_string(origin[k]) for k in ('source_sha256','compiler_sha256','metadata_sha256','capture_receipt_sha256')),'E_INPUT','exact upstream identity claims required')
    # This pure layer cannot prove those identities really came from GCC/Clang.

def verify(raw,*,expected_raw_sha256,expected_origin):
    """Check closed structural typed SSA subset; all capture origin claims stay unverified here."""
    cfg=parse(raw,expected_raw_sha256)
    exact(cfg,('schema','origin','entry','params','returns','blocks'))
    need(cfg['schema']==SCHEMA,'E_INPUT','unsupported typed CFG contract schema')
    origin_check(cfg['origin'],expected_origin);entry=bid(cfg['entry']);ret=typ(cfg['returns'])
    vals={};defs={};params=set(); phi_count=op_count=0
    def declare(v,t,b,i):
        v,t=ident(v),typ(t);need(v not in vals,'E_REF','each SSA value defined exactly once')
        need(len(vals)<MAX_VALUES,'E_RESOURCE','too many typed SSA values');vals[v]=t;defs[v]=(b,i);return v
    for p in seq(cfg['params'],MAX_VALUES):
        exact(p,('name','type'));params.add(declare(p['name'],p['type'],None,-2))
    blocks={};edges={};pred={}
    for b in seq(cfg['blocks'],MAX_BLOCKS):
        exact(b,('id','predecessors','successors','phi','memory_phi','ops','terminator'));k=bid(b['id']);need(k not in blocks,'E_INPUT','duplicate block')
        blocks[k]=b
        for fld,table in (('predecessors',pred),('successors',edges)):
            ids=[bid(z)for z in seq(b[fld],MAX_BLOCKS)];need(ids==sorted(set(ids)),'E_INPUT','unique sorted exact edge table');table[k]=set(ids)
        # Missing memory-phi inventory is rejected by exact fields. Actual
        # nonempty memory phi is out of scope until memory/effect proof exists.
        need(type(b['memory_phi'])is list and b['memory_phi']==[],'E_SCOPE','memory phi unsupported by first-layer pure scalar adapter')
        for p in seq(b['phi'],MAX_PHI):
            exact(p,('dst','type','incoming'));declare(p['dst'],p['type'],k,-1);phi_count+=1;need(phi_count<=MAX_PHI,'E_RESOURCE','too many phi declarations')
            seq(p['incoming'],MAX_BLOCKS)
        for i,o in enumerate(seq(b['ops'],MAX_OPS)):
            need(type(o)is dict,'E_INPUT','exact operation object');op=o.get('op');need(op in ('const','copy','eq_i64'),'E_SCOPE','unsupported normalized scalar operation')
            exact(o,('op','dst','type','value') if op=='const' else ('op','dst','type','src') if op=='copy' else ('op','dst','type','lhs','rhs'))
            declare(o['dst'],o['type'],k,i);op_count+=1;need(op_count<=MAX_OPS,'E_RESOURCE','too many normalized operations')
    need(bool(blocks)and entry in blocks,'E_REF','explicit existing entry');need(list(blocks)==sorted(blocks),'E_INPUT','blocks sorted by ID')
    need(sum(map(len,edges.values()))<=MAX_EDGES,'E_RESOURCE','too many fixed edges')
    for k,b in blocks.items():
        need(edges[k]<=set(blocks) and pred[k]=={x for x in blocks if k in edges[x]},'E_REF','complete reciprocal CFG inventory')
        t=b['terminator'];need(type(t)is dict,'E_INPUT','explicit terminal operation');op=t.get('op')
        need(op in ('goto','branch','return'),'E_SCOPE','unsupported or dynamic/indirect terminal')
        if op=='goto':exact(t,('op','target'));actual={bid(t['target'])}
        elif op=='branch':
            exact(t,('op','cond','true','false'));yes,no=bid(t['true']),bid(t['false']);need(yes!=no,'E_REF','distinct ordered branch targets');actual={yes,no}
        else:exact(t,('op','value'));actual=set()
        need(actual==edges[k],'E_REF','terminator successor inventory differs')
    need(not pred[entry] and not blocks[entry]['phi'],'E_SCOPE','entry must be rooted with no phi')
    reachable={entry};stack=[entry]
    while stack:
        k=stack.pop()
        for n in edges[k]-reachable:reachable.add(n);stack.append(n)
    need(reachable==set(blocks),'E_REF','all inventoried blocks must be reachable')
    # Dominators: finite descending fixed point, checked edge uses below.
    universe=set(blocks);dom={k:({entry} if k==entry else set(universe)) for k in blocks};work=0
    while True:
        changed=False
        for k in blocks:
            if k==entry:continue
            need(bool(pred[k]),'E_REF','reachable nonentry block has predecessor')
            z={k}|set.intersection(*(dom[p] for p in pred[k]));work+=len(pred[k]);need(work<=MAX_DOM_WORK,'E_RESOURCE','bounded dominance fixed point')
            if z!=dom[k]:need(z<=dom[k],'E_REF','dominance monotonicity');dom[k]=z;changed=True
        if not changed:break
    def use(v,b,i,t):
        v=ident(v);need(v in vals,'E_REF','unknown SSA use');need(vals[v]==t,'E_TYPE','exact SSA use type')
        d,j=defs[v];need(d is None or (d==b and j<i) or (d!=b and d in dom[b]),'E_REF','SSA definition must dominate this actual use');return v
    wire_ops={};wire_phi={}
    for k,b in blocks.items():
        pp={};oo=[]
        for p in b['phi']:
            incoming={};t=p['type']
            for row in p['incoming']:
                exact(row,('pred','src'));previous=bid(row['pred']);need(previous in pred[k] and previous not in incoming,'E_REF','exact unique phi predecessor')
                z=row['src'];need(type(z)is dict,'E_INPUT','explicit phi value object')
                if set(z)=={'ssa'}:incoming[previous]=use(z['ssa'],previous,len(blocks[previous]['ops']),t)
                elif set(z)=={'literal'}:value(z['literal'],t);incoming[previous]=None
                else:raise Refusal('E_SCOPE','unsupported phi source')
            need(set(incoming)==pred[k] and list(incoming)==sorted(incoming),'E_REF','complete phi predecessor inventory required');pp[p['dst']]=incoming
        for i,o in enumerate(b['ops']):
            op,t=o['op'],o['type'];uses=set()
            if op=='const':value(o['value'],t)
            elif op=='copy':uses.add(use(o['src'],k,i,t))
            else:
                need(t=='bool','E_TYPE','eq_i64 result must be bool');uses.update((use(o['lhs'],k,i,'i64'),use(o['rhs'],k,i,'i64')))
            oo.append((uses,{o['dst']}))
        t=b['terminator'];i=len(b['ops'])
        if t['op']=='branch':oo.append(({use(t['cond'],k,i,'bool')},set()))
        elif t['op']=='return':oo.append(({use(t['value'],k,i,ret)},set()))
        wire_ops[k]=oo;wire_phi[k]=pp
    # No emitter or runtime yet. Checked SSA structure solely for this closed subset.
    liveness=compact.allocation(list(blocks),edges,pred,entry,vals,wire_ops,wire_phi)
    return {'cfg':cfg,'raw_sha256':expected_raw_sha256,'scope':'closed_scalar_structural_only','origin_authentication':'not_performed_here','entry':entry,'blocks':blocks,'edges':edges,'pred':pred,'phi':wire_phi,'phi_count':phi_count,'ssa_count':len(vals),'dominance_work':work,'liveness':liveness}

def optimize(raw,*,expected_raw_sha256,expected_origin):
    """Return only detached dispatcher fragments, no full canonical Bind program.
    First emitter excludes every executable phi until a separate exact lowering
    of parallel copies is implemented and compared to original compiler proof.
    No dynamic/indirect destination, no raw AST injection or external callbacks.
    """
    v=verify(raw,expected_raw_sha256=expected_raw_sha256,expected_origin=expected_origin)
    need(v['phi_count']==0,'E_SCOPE','complete scalar phi structurally checked but first emitter refuses executable phi')
    entry,blocks,ne,np,phi=v['entry'],v['blocks'],v['edges'],v['pred'],v['phi']
    def c(x):return {'op':'const','value':x}
    def ref(n):return {'op':'ref','id':'v_'+n}
    def bind(n,x):return {'op':'bind','target':n,'value':x}
    def go(a,b):return [bind('s_prev',c(a)),bind('s_pc',c(b))]
    # forest.emit's inspect compares statements against trap(). Provide a
    # distinct unreachable sentinel rather than raising in its predicate.
    def trap_sentinel():return {'op':'bind','target':'s_trap','value':{'op':'prim','name':'get','args':[]}}
    def iff(cond,a,b):return {'op':'activate','mode':'once','cond':cond,'body':a,'else':b}
    branch={}
    for k,b in blocks.items():
        out=[]
        for o in b['ops']:
            x=c(o['value']) if o['op']=='const' else ref(o['src']) if o['op']=='copy' else {'op':'prim','name':'eq','args':[ref(o['lhs']),ref(o['rhs'])]}
            out.append(bind('v_'+o['dst'],x))
        t=b['terminator'];op=t['op']
        if op=='goto':out+=go(k,t['target'])
        elif op=='branch':out.append(iff(ref(t['cond']),go(k,t['true']),go(k,t['false'])))
        else:out.append({'op':'end','value':ref(t['value'])})
        branch[k]=out
    try:
        inline,roots,owner,inside,boundary=forest.plan(ne,np,entry,phi)
        for k in ne:
            depth=0
            while k in inline:k=inline[k];depth+=1;need(depth<=MAX_INLINE_DEPTH,'E_RESOURCE','bounded primary forest nesting')
        rendered,proof=forest.emit(ne,np,entry,phi,branch,go,trap_sentinel)
    except Refusal:raise
    except ValueError as e:raise Refusal('E_SCOPE','forest shape refused: '+str(e)) from e
    return {'schema':'bind-detached-forest-fragments-v1','input_sha256':expected_raw_sha256,'origin_authentication':'not_performed_here','entry':entry,'return_type':v['cfg']['returns'],'params':v['cfg']['params'],'fragments':rendered,'proof':proof,'scalar_storage_planning_only':v['liveness'],'complete_program':False,'business_accepted':False,'execution_performed':False}
