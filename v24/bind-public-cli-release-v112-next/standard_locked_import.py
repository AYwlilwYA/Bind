"""Exact locked ordinary package formation; derived evidence, no authority.
Uses one existing loader and one existing direct canonical converter.
"""
import copy
from pathlib import Path

SCHEMA='bind-standard-locked-package-provenance-v1'
WIRE_SCHEMA='bind-standard-bundle-v0.1'

def need(ok,msg):
    from library_lock import LibraryError
    if not ok:raise LibraryError(msg)

def coords(p):
    return p['id'],p['version']

def members(source):
    values={coords(p):p for p in source['packages']}
    need(len(values)==len(source['packages']),'duplicate package coordinate in canonical authority')
    return values

def formation(app,entry,lock,libroot,d):
    from library_lock import assemble,digest,canonical,validate_lock
    validate_lock(lock)
    bundle,proof=assemble(app,entry,lock,libroot)
    wire={**bundle,'schema':WIRE_SCHEMA,'types':{},'role_scope':[]}
    # Existing deterministic PortID allocation for a NEW project, not an
    # old-source migration or a guessed reconstruction.
    origins,defs=d.up.views(wire)
    ports=d.tp.initial(d.bn.port_view(defs))
    direct=d.direct_from_wire(wire,ports)
    inverse,actual_ports,_=d.wire_from_direct(direct)
    need(canonical(inverse)==canonical(wire)and canonical(actual_ports)==canonical(ports),'direct source exact inverse/PortID allocation differs')
    ordinary=members(inverse);encoded=members(direct);appkey=coords(app)
    need(set(ordinary)=={appkey}|{coords(p)for p in lock['packages']} and set(ordinary)==set(encoded),'exact locked package set differs')
    locked=[]
    for p in lock['packages']:
        k=coords(p)
        need(digest(ordinary[k])==p['sha256'],'ordinary versioned library digest differs')
        locked.append({**p,'canonical_direct_sha256':digest(encoded[k])})
    metadata={'schema':SCHEMA,'ordinary_input':proof,'ordinary_lock':copy.deepcopy(lock),
              'app':{'id':appkey[0],'version':appkey[1],'initial_sha256':digest(app)},
              'locked_dependencies':locked,'selected_root':copy.deepcopy(wire['entry']),
              'initial_compat_source_sha256':digest(wire),'initial_direct_source_sha256':digest(direct),
              'grant_source':'none_from_library_lock',
              'scope':'formation provenance and fixed dependency content/PortID guard; no lock upgrade or new package membership transaction'}
    validate(direct,metadata,d,initial=True)
    return direct,metadata

def validate(source,metadata,d,*,initial=False):
    from library_lock import digest,canonical,validate_lock
    need(isinstance(metadata,dict)and set(metadata)=={'schema','ordinary_input','ordinary_lock','app','locked_dependencies','selected_root','initial_compat_source_sha256','initial_direct_source_sha256','grant_source','scope'}and metadata['schema']==SCHEMA
         and metadata['grant_source']=='none_from_library_lock','invalid fixed lock provenance')
    original=metadata['ordinary_input'];lock=metadata['ordinary_lock'];validate_lock(lock)
    need(original.get('schema')=='bind-library-input-evidence-v1'and original.get('authority')=='ephemeral_exact_bundle'
         and original.get('grant_source')=='none_from_library_lock'and original.get('packages')==lock['packages']
         and original.get('lock_sha256')==digest(lock),'exact original ordinary lock evidence differs')
    a=metadata['app'];need(set(a)=={'id','version','initial_sha256'}and a['initial_sha256']==original['application_sha256'],'exact original application identity differs')
    need(isinstance(metadata['locked_dependencies'],list) and len(metadata['locked_dependencies'])==len(lock['packages']),'exact locked dependency table differs')
    for q in metadata['locked_dependencies']:
        need(isinstance(q,dict)and set(q)=={'id','version','sha256','canonical_direct_sha256'}and len(q['canonical_direct_sha256'])==64,'invalid exact direct dependency pin')
    need([{k:v for k,v in q.items()if k!='canonical_direct_sha256'}for q in metadata['locked_dependencies']]==lock['packages'],'ordinary dependency pins differ from original lock')
    wire,_,_=d.wire_from_direct(source)
    ordinary=members(wire);encoded=members(source);appkey=coords(a)
    coords_expected={appkey}|{coords(q)for q in lock['packages']}
    need(set(ordinary)==coords_expected and set(encoded)==coords_expected,'package membership/version change requires explicit future lock upgrade; no implicit upgrade')
    need(wire['entry']==metadata['selected_root'] and (wire['entry']['package'],wire['entry']['version'])==appkey,'locked project root changed')
    origins,_=d.up.views(wire)
    locked_coords={coords(p)for p in lock['packages']}
    need(all((origins[f]['package'],origins[f]['version']) not in locked_coords for f in wire['role_scope']),'locked dependency role scope changed')

    for q in metadata['locked_dependencies']:
        k=coords(q)
        need(digest(ordinary[k])==q['sha256'],'locked dependency ordinary bytes changed for '+k[0]+'@'+k[1]+'; explicit version upgrade required')
        need(digest(encoded[k])==q['canonical_direct_sha256'],'locked dependency direct canonical identity/labels changed for '+k[0]+'@'+k[1]+'; explicit version upgrade required')
    if initial:
        need(digest(ordinary[appkey])==a['initial_sha256'] and digest(wire)==metadata['initial_compat_source_sha256']and digest(source)==metadata['initial_direct_source_sha256'],'exact initial locked source differs')
        # The ordinary assembly source must be the same transport, before
        # adding the standard envelope / canonical direct encoding.
        ordinary_bundle={'schema':'bind-bundle-v1','entry':wire['entry'],'packages':wire['packages']}
        need(digest(ordinary_bundle)==original['derived_bundle_sha256'],'ordinary loader assembly identity differs')
    return metadata
