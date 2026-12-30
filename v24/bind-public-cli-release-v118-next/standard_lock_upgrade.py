"""Explicit same-API locked dependency version transaction over one direct
Bind 0.1 source. No migration of prior engine pins, no implicit resolution.
"""
import copy,tempfile
from pathlib import Path
from flat_profile import need,Error,sha,canon,at,pin
import standard_direct_large as d,standard_locked_import as old,library_lock as ll
SCHEMA='bind-standard-lock-upgrade-design-v1'
def coord(x):return (x['id'],x['version'])
def key(x):return x['id']+'@'+x['version']
def exact(x,fields):need(type(x)is dict and set(x)==set(fields),'E_EDIT','exact independent lock upgrade design fields')
def lockmap(lock):
    ll.validate_lock(lock);rows=lock['packages'];m={x['id']:x for x in rows};need(len(m)==len(rows),'E_SCOPE','initial same-API upgrade scope requires one locked coordinate per package identity');return m
def signature(fn):return {k:v for k,v in fn.items()if k!='body'}
def design(s,q):
    exact(q,('schema','expected_lock_sha256','new_lock','replacement_packages'))
    need(q['schema']==SCHEMA and len(canon(q))<=8*1024**2,'E_EDIT','bounded explicit lock upgrade design')
    source=s['source'];proof=s['relation_report']['library_lock_provenance'];old.validate(source,proof,d);w,pr,labels=d.wire_from_direct(source)
    need(w['types']=={} and w['role_scope']==[] and source['retired_fields']=={},'E_SCOPE','initial ordinary pure exact same-API lock replacement only; role lifecycle not combined')
    before=proof['ordinary_lock'];need(sha(before)==q['expected_lock_sha256'],'E_STALE','exact previously accepted lock hash differs')
    a,b=lockmap(before),lockmap(q['new_lock']);need(proof['app']['id'] not in a and proof['app']['id'] not in b,'E_SCOPE','app identity must not share dependency package identity for this version mapping');need(set(a)==set(b),'E_LIBRARY_LOCK','package additions/removals need separate explicit migration')
    changed={k for k in a if a[k]!=b[k]};need(changed and all(a[k]['version']!=b[k]['version'] for k in changed),'E_LIBRARY_LOCK','new exact versions only; no same-version override')
    p=q['replacement_packages'];need(type(p)is list and len(p)==len(changed),'E_LIBRARY_LOCK','one explicit new ordinary package object per changed coordinate')
    rep={x['id']:x for x in p};need(set(rep)==changed and all(coord(rep[k])==coord(b[k]) and ll.digest(rep[k])==b[k]['sha256'] for k in changed),'E_LIBRARY_LOCK','replacement package exact new coordinate/content SHA differs')
    oldmembers=old.members(w);appcoord=coord(proof['app']);app=copy.deepcopy(oldmembers[appcoord]);origin,defs=d.up.views(w)
    # Same package module/public interface exactly. No implicit old-to-new
    # pairing for added/removed/renamed definitions, positional parameters,
    # changed types, or role/callable interface witness.
    for k in changed:
        op=oldmembers[coord(a[k])];np=rep[k]
        def envelope(x):
            z=copy.deepcopy(x);z.pop('version')
            for fn in z.get('defs',{}).values():fn.pop('body',None)
            for module in z.get('modules',{}).values():
                for fn in module.get('defs',{}).values():fn.pop('body',None)
            return z
        need(envelope(op)==envelope(np),'E_PENDING','exact same package/module/definition/signature/exports required; changed interface needs explicit future bindings')
    mapping={f:key(b[o['package']])+'::'+o['definition'] for f,o in origin.items()if o['package']in changed}
    need(all(f in defs for f in mapping),'E_SCOPE','foreign imports are not part of this pure package upgrade')
    def replacement_target(t):
        if type(t)is dict and set(t)=={'package','version','def'}:
            f=t['package']+'@'+t['version']+'::'+t['def']
            if f in mapping:
                pkg,n=mapping[f].split('::',1);i,v=pkg.split('@');return {'package':i,'version':v,'def':n}
        return t
    # Existing semantic walker, only actual call target in owned app. Never
    # reinterpret literal payload or rewrite unchanged locked dependencies.
    app_calls=[]
    for f,o in origin.items():
        if (o['package'],o['version'])!=appcoord:continue
        fn=at(app,o['path'][2:])
        for path,kind,x in d.bn.walk(fn):
            if kind=='expr'and x['op']=='call':
                t=x['target'];u=replacement_target(t)
                if u!=t:
                    app_calls.append({'definition_id':f,'path':list(path),'old_target':copy.deepcopy(t),'new_target':u,'ordered_named_ports':[z['port']for z in x['args']]});x['target']=u
            elif kind=='expr' and x['op'] in ('closure','invoke'):
                raise Error('E_SCOPE','owned callable graph upgrade requires separate explicit identity proof')
            elif kind=='closure_type':
                raise Error('E_SCOPE','owned callable type upgrade not admitted')
    # Assemble exact actual new lock from provided changed package objects
    # and unchanged OLD authority bytes, not mutable library files.
    with tempfile.TemporaryDirectory(prefix='bind-lock-revision-')as td:
        path=Path(td)
        for v in b.values():
            obj=rep[v['id']]if v['id']in changed else oldmembers[coord(v)]
            (path/(key(v)+'.json')).write_bytes(ll.canonical(obj))
        bundle,evidence=ll.assemble(app,w['entry']['def'],q['new_lock'],path)
    nw={**bundle,'schema':d.SCHEMA,'types':{},'role_scope':[]};norig,nds=d.up.views(nw)
    need(set(nds)=={mapping.get(f,f)for f in defs},'E_PENDING','exact definition membership after explicit version mapping')
    for f,fn in defs.items():need(signature(fn)==signature(nds[mapping.get(f,f)]),'E_PENDING','changed function signature needs explicit connection migration')
    newpr=copy.deepcopy(pr);newpr['display']={mapping.get(f,f):v for f,v in pr['display'].items()}
    portmap=[]
    for i,v in newpr['live'].items():
        f=v['definition_id'];g=mapping.get(f,f)
        if g!=f:
            portmap.append({'port_identity':i,'old_definition_id':f,'new_definition_id':g,'abi_name':v['name'],'type':defs[f]['params'][v['name']]});v['definition_id']=g
    # Never allocate or renumber a surviving signature's stable ports.
    d.tp.verify(d.bn.port_view(nds),newpr)
    ns=d.direct_from_wire(nw,newpr,labels,source['retired_fields']);nw2,p2,l2=d.wire_from_direct(ns);need(canon(nw2)==canon(nw)and canon(p2)==canon(newpr)and l2==labels,'E_DIFF','exact canonical/new named transport inverse')
    old_direct=d.defs_raw(source);new_direct=d.defs_raw(ns)
    # Compare app canonical call expressions: all ordered edge PortIDs and
    # argument expressions are unchanged except explicit nested call targets.
    # Walk canonical subtree through old ordinary paths, compare exact old
    # source with the permitted target-only mapping.
    def retarget_direct(x):
        if type(x)is list:return [retarget_direct(v)for v in x]
        if type(x)is not dict:return copy.deepcopy(x)
        if x.get('op') in ('const','const_int'):return copy.deepcopy(x)
        y={k:retarget_direct(v)for k,v in x.items()}
        if x.get('op')=='call'and x.get('target')in mapping:y['target']=mapping[x['target']]
        return y
    for f,o in origin.items():
        if (o['package'],o['version'])==appcoord:need(retarget_direct(old_direct[f])==new_direct[f],'E_DIFF','owned call PortID edges/evaluation/other facts changed')
    for f,o in origin.items():
        if o['package']not in changed and (o['package'],o['version'])!=appcoord:need(old_direct[f]==new_direct[f],'E_LIBRARY_LOCK','unchanged locked dependency altered; explicitly replace its version too')
    # Conservative node identity: app target-only edits preserve old node
    # IDs; exact unchanged dependency bodies mapped to new version preserve
    # their IDs; changed dependency definitions retire all old internal
    # nodes, and allocate every new node. No resemblance-based guessing.
    reg=copy.deepcopy(s['relation_report']['identity_registry']);changed_defs={f for f in mapping if retarget_direct(old_direct[f])!=new_direct[mapping[f]]};retired=[]
    for i,v in sorted(reg['live'].items(),key=lambda x:d.tn.serial(x[0])):
        f=v['definition_id']
        if f in changed_defs:retired.append(i);reg['retired'].append(i);del reg['live'][i]
        elif f in mapping:v['definition_id']=mapping[f]
    added=d.up.reindex(nw,reg)
    # Current lock proof same schema as prior immutable ordinary lock, with
    # exact new canonical objects at THIS successful formation boundary.
    nm=old.members(nw);dm=old.members(ns)
    lp=[{**v,'canonical_direct_sha256':ll.digest(dm[coord(v)])}for v in q['new_lock']['packages']]
    newproof={'schema':old.SCHEMA,'ordinary_input':evidence,'ordinary_lock':copy.deepcopy(q['new_lock']),'app':{'id':appcoord[0],'version':appcoord[1],'initial_sha256':ll.digest(app)},'locked_dependencies':lp,'selected_root':copy.deepcopy(nw['entry']),'initial_compat_source_sha256':ll.digest(nw),'initial_direct_source_sha256':ll.digest(ns),'grant_source':'none_from_library_lock','scope':'explicit lock revision formation provenance; fixed dependency content/PortID, no implicit version/authority/grant'}
    old.validate(ns,newproof,d,initial=True)
    result={'schema':'bind-standard-lock-upgrade-draft-v1','base_program':pin(s),'old_lock_sha256':sha(before),'new_lock_sha256':sha(q['new_lock']),'changed_packages':[{'old':a[k],'new':b[k]}for k in sorted(changed)],'definition_mapping':mapping,'retained_port_mapping':sorted(portmap,key=lambda x:d.tp.serial(x['port_identity'])),'app_call_retargets':app_calls,'changed_definition_nodes':sorted(changed_defs),'retired_node_ids':retired,'allocated_node_ids':added,'candidate_source_sha256':sha(ns),'candidate_ordinary_source_sha256':sha(nw),'candidate_lock_provenance_sha256':sha(newproof),'grant_source':'none_from_library_lock','business_approval':'unchanged independent policy; actual Gate required before commit'}
    return ns,reg,newproof,result
