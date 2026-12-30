"""Bounded process-local derived explicit reference index; no persistent trust.

Every lookup verifies the actual selected source and complete ProgramPin.
Cache contents are neither source nor authorization and never choose a pin.
"""
from collections import OrderedDict,defaultdict
from copy import deepcopy
import hashlib,inspect,threading
from pathlib import Path
from query_object_view import canon,need,sha,locate,_ref_rows
import change_view
import query_object_view as view

MAX_BYTES=8*1024*1024
MAX_ENTRIES=4
_lock=threading.RLock()
_cache=OrderedDict()
_bytes=0
_stats={'hits':0,'scans':0,'uncached':0,'evictions':0}

def _engine():
    return tuple(hashlib.sha256(Path(inspect.getsourcefile(f)).read_bytes()).hexdigest()
                 for f in (_ref_rows,change_view.refs,locate))

_loaded_engine=_engine()
_loaded_walker=view.semantic_nodes

def stats():
    with _lock:return {**_stats,'entries':len(_cache),'canonical_bytes':_bytes}

def refs(source,program,origins):
    global _bytes
    need(isinstance(program,dict) and set(program)==change_view.PIN_KEYS,'E_PIN','exact ProgramPin required')
    need(sha(source)==program['source_sha256'] and source.get('schema')==program['source_schema'],'E_PIN','reference index source identity differs')
    # origins are supplied by the exact source walker, not by a request.
    # Include their canonical hash as a guard against internal misuse.
    engine=_engine()
    need(engine==_loaded_engine,"E_STALE","relation engine changed on disk; restart context session")
    key=(canon(program),sha(origins),engine)
    with _lock:
        # Composed profile temporarily delegates semantic walking to its
        # existing exact checked component; never cache these rows under
        # the ordinary walker identity.
        cacheable=view.semantic_nodes is _loaded_walker
        if cacheable and key in _cache:
            _stats['hits']+=1
            _cache.move_to_end(key)
            return deepcopy(_cache[key][0])
        _stats['scans']+=1
        rows,coverage=change_view.refs(source,origins)
        owner=defaultdict(list);target=defaultdict(list)
        incoming=defaultdict(list);outgoing=defaultdict(list)
        dangling=defaultdict(list)
        for i,r in enumerate(rows or ()):
            owner[r['owner']].append(i)
            target[r['target']].append(i)
            if r['target_status']=='present_source':
                incoming[r['target']].append(r)
                outgoing[r['owner']].append(r)
            else:dangling[r['owner']].append(i)
        value=(rows,coverage,dict(owner),dict(target),dict(incoming),dict(outgoing),dict(dangling))
        # Approximate retained serialized payload including adjacency copies;
        # excludes Python object's physical overhead.
        n=len(canon([rows,coverage,dict(owner),list(target.items()),dict(incoming),dict(outgoing),dict(dangling)]))
        if not cacheable or n>MAX_BYTES:
            _stats['uncached']+=1
            return value
        while _cache and (_bytes+n>MAX_BYTES or len(_cache)>=MAX_ENTRIES):
            _,(_,oldn)=_cache.popitem(last=False)
            _bytes-=oldn
            _stats['evictions']+=1
        _cache[key]=(deepcopy(value),n)
        _bytes+=n
        return value
