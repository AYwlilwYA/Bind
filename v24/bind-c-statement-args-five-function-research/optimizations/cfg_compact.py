"""UNEXECUTED source-only proposal. Compiler-derived CFG and SSA names only.
No old graph, old output, VM, checker, limits change or runtime. The emitter
must independently rederive exact types, uses, phi and edges from actual SSA.
"""
from collections import defaultdict

def fail(ok,msg):
    if not ok:raise ValueError(msg)

def chains(blocks,edges,pred,entry,phi,plain_exit):
    nxt={k:next(iter(es))for k,es in edges.items()if len(es)==1
         and plain_exit[k] and len(pred[next(iter(es))])==1
         and not phi[next(iter(es))]and next(iter(es))!=entry}
    roots=set(blocks)-set(nxt.values());out={}
    for k in sorted(roots):
        seq=[k]
        while seq[-1]in nxt:
            t=nxt[seq[-1]]
            fail(t not in seq,'unadmitted pure chain cycle')
            seq.append(t)
        out[k]=tuple(seq)
    covered=[x for seq in out.values()for x in seq]
    fail(len(covered)==len(set(covered))==len(blocks)and set(covered)==set(blocks),'exact chain partition')
    for seq in out.values():
        for a,b in zip(seq,seq[1:]):
            fail(edges[a]=={b}and pred[b]=={a}and not phi[b]and plain_exit[a],'exact internal control edge')
        fail(edges[seq[-1]]<=roots,'every observable exit targets a dispatch head')
    return out

def allocation(blocks,edges,pred,entry,types,ops,phi):
    """types: nonmemory, non-dead scalar SSA -> exact type tuple/string.
    ops[b]: source-order (set(uses), set(defs)) for actual instructions.
    phi[b]: dst -> {actual predecessor: source SSA or None for exact literal}.
    No aggregate coalescing, all of which remain separate typed objects.
    """
    universe=set(types);pdefs={b:set(phi[b])for b in blocks}
    euses={};uses={};defs={}
    for b in blocks:
        for d,incoming in phi[b].items():
            fail(d in universe and set(incoming)==pred[b],'exact phi destination/predecessors')
            for p,s in incoming.items():
                if s is not None:
                    fail(s in universe and types[s]==types[d],'exact phi edge scalar type')
                    euses.setdefault((p,b),set()).add(s)
        defined=set(pdefs[b]);use=set()
        for u,d in ops[b]:
            fail((u|d)<=universe,'complete actual typed scalar instruction references')
            use|=u-defined;defined|=d
        uses[b]=use;defs[b]=defined
    il={b:set()for b in blocks};ol={b:set()for b in blocks}
    while True:
        changed=False
        for b in reversed(list(blocks)):
            out=set().union(*((il[t]-pdefs[t])|euses.get((b,t),set())for t in edges[b]))
            inn=uses[b]|(out-defs[b])
            if out!=ol[b]or inn!=il[b]:ol[b]=out;il[b]=inn;changed=True
        if not changed:break
    points=[];adj={n:set()for n in universe}
    def clique(values):
        f=frozenset(values);points.append(f)
        by=defaultdict(list)
        for n in f:by[types[n]].append(n)
        for group in by.values():
            for n in group:adj[n].update(set(group)-{n})
    for b in blocks:
        live=set(ol[b]);clique(live)
        for u,d in reversed(ops[b]):
            clique(live|u|d);live=(live-d)|u;clique(live)
        clique(live|pdefs[b])
        fail(live-pdefs[b]==il[b],'exact reverse/forward live equation')
        for p in pred[b]:clique(euses.get((p,b),set())|il[b])
    colors={};typed_groups=defaultdict(list)
    for n in sorted(universe,key=lambda x:(-len(adj[x]),x)):
        blocked={colors[z]for z in adj[n]if z in colors}
        t=types[n]
        color=next((x for x in typed_groups[t]if x not in blocked),None)
        if color is None:
            color='r'+str(sum(map(len,typed_groups.values())))
            typed_groups[t].append(color)
        colors[n]=color
    for point in points:
        fail(len({colors[n]for n in point})==len(point),'storage reuse interference proof')
    scratch={};bank=defaultdict(list)
    for b in blocks:
        counts=defaultdict(int)
        for n in sorted(phi[b]):
            t=types[n];i=counts[t];counts[t]+=1
            if i==len(bank[t]):bank[t].append('q'+str(sum(map(len,bank.values()))))
            scratch[b,n]=bank[t][i]
    fail(set(colors.values()).isdisjoint(scratch.values()),'phi scratch/main disjoint')
    return {'colors':colors,'phi_scratch':scratch,'slots':dict(typed_groups),'scratch_slots':dict(bank),
            'point_count':len(points),'max_live':max(map(len,points),default=0)}
def balanced(keys,leaf,branch,selector_ref,lit,lt):
    keys=tuple(sorted(keys));fail(bool(keys)and len(set(keys))==len(keys),'unique dispatch heads')
    if len(keys)==1:return leaf(keys[0])
    j=len(keys)//2;return [branch(lt(selector_ref,lit(keys[j])),balanced(keys[:j],leaf,branch,selector_ref,lit,lt),balanced(keys[j:],leaf,branch,selector_ref,lit,lt))]
