"""Immutable structure snapshots, exact local bind overlays and version leases."""
from __future__ import annotations
from dataclasses import dataclass
from hashlib import sha256
import json
import math
from threading import RLock
from types import MappingProxyType
from uuid import uuid4


class VersionError(RuntimeError):
    code = 'E_VERSION'


_MISSING = object()
_MAX_NODES = 2_000_000


def _freeze(value, active=None, depth=0, budget=None):
    if depth > 192:
        raise VersionError('structure nesting limit')
    budget = [0] if budget is None else budget
    budget[0] += 1
    if budget[0] > _MAX_NODES:
        raise VersionError('structure logical node budget')
    if type(value) is str:
        value.encode('utf-8')
        return value
    if type(value) in (int,bool,type(None)):
        return value
    if type(value) is float and math.isfinite(value):
        return value
    if type(value) not in (dict,list):
        raise VersionError('structure must be JSON')
    active = set() if active is None else active
    if id(value) in active:
        raise VersionError('cyclic host structure; use stable ID references')
    active.add(id(value))
    try:
        if type(value) is dict:
            if any(type(k) is not str for k in value):
                raise VersionError('map keys must be text')
            for key in value:
                key.encode('utf-8')
            return MappingProxyType({k:_freeze(v,active,depth+1,budget) for k,v in value.items()})
        return tuple(_freeze(v,active,depth+1,budget) for v in value)
    finally:
        active.remove(id(value))


def _thaw(value):
    if type(value) is MappingProxyType:
        return {k:_thaw(v) for k,v in value.items()}
    if type(value) is tuple:
        return [_thaw(v) for v in value]
    return value


def content_hash(graph):
    return sha256(json.dumps(graph, ensure_ascii=False, sort_keys=True,
                             separators=(',', ':'),allow_nan=False).encode('utf-8')).hexdigest()


def _path(path):
    if type(path) not in (list,tuple) or not path or not all(
            (type(x) is str and x) or (type(x) is int and x>=0) for x in path):
        raise VersionError('bind path must be nonempty array of map keys/existing list indices')
    if len(path)>192:
        raise VersionError('bind path depth limit')
    if path[0] in ('schema',):
        raise VersionError('schema version is not a local structure binding')
    return tuple(path)


def _set(node,path,value):
    """Persistent copy of precisely the affected ancestor path."""
    if not path:
        return value
    segment,rest = path[0],path[1:]
    if type(segment) is str:
        if node is _MISSING:
            node = MappingProxyType({})
        if type(node) is not MappingProxyType:
            raise VersionError('map path traverses a non-map')
        prev = node.get(segment,_MISSING)
        replacement = _set(prev,rest,value)
        if replacement is prev:
            return node
        result = dict(node);result[segment] = replacement
        return MappingProxyType(result)
    if type(node) is not tuple or segment>=len(node):
        raise VersionError('array bind requires an existing index; replace whole array to change order/length')
    replacement = _set(node[segment],rest,value)
    if replacement is node[segment]:
        return node
    return node[:segment]+(replacement,)+node[segment+1:]


def _prefix(a,b):
    return len(a)<=len(b) and a==b[:len(a)]


def _resolve(base,overrides):
    tree=base
    for path,value in sorted(overrides.items(),key=lambda kv:len(kv[0])):
        tree=_set(tree,path,value)
    return tree


def _reuse(old,new):
    """On unbind, retain identity of unchanged immutable subtrees."""
    if old is new:
        return old
    if type(old) is not type(new):
        return new
    if type(new) is MappingProxyType:
        same = old.keys()==new.keys()
        children={}
        for k,v in new.items():
            child=_reuse(old[k],v) if k in old else v
            children[k]=child
            same = same and child is old[k]
        return old if same else MappingProxyType(children)
    if type(new) is tuple:
        children=tuple(_reuse(old[i],v) if i<len(old) else v for i,v in enumerate(new))
        return old if len(old)==len(children) and all(a is b for a,b in zip(old,children)) else children
    return old if old==new else new


def compatibility(old,new):
    """Conservative interface/layout differences; presentation names/order aren't identities."""
    issues=[]
    if old.get('entry') != new.get('entry'):
        issues.append('entry changed')
    before=old.get('defs',{});after=new.get('defs',{})
    if type(before) is dict and type(after) is dict:
        for key in before.keys() & after.keys():
            a,b=before[key],after[key]
            if type(a) is dict and type(b) is dict:
                for field in ('params','returns','layout','fields','type_params','exits'):
                    if a.get(field) != b.get(field):
                        issues.append(f'defs/{key}/{field}')
        # Private definitions may be removed when the whole candidate validator
        # sees no dangling references; pinned old closures keep their version.
        for key in before.keys()-after.keys():
            a=before[key]
            if type(a) is dict and a.get('exported') is True:
                issues.append(f'exported definition removed: {key}')
    for field in ('layout','state','types','exports'):
        if old.get(field)!=new.get(field):
            issues.append(field + ' changed')
    return tuple(sorted(issues))


@dataclass(frozen=True, slots=True)
class _Version:
    revision:int
    parent:int|None
    graph:object
    overrides:object
    hash:str


class VersionLease:
    """Internal runtime pin for context/closure/durable operation lifetimes."""
    __slots__=('_store','_version','_closed')
    def __init__(self,store,version):
        self._store,self._version,self._closed=store,version,False

    @property
    def version(self):
        return self._version

    def _snapshot(self):
        with self._store._lock:
            if self._closed:
                raise VersionError('closed version lease')
            return self._store._require(self._version)

    @property
    def graph(self):
        return _thaw(self._snapshot().graph)

    @property
    def content_hash(self):
        return self._snapshot().hash

    def get(self,defid):
        defs=self._snapshot().graph['defs']
        if defid not in defs:
            raise VersionError(f'unknown definition {defid!r} in version {self._version}')
        return _thaw(defs[defid])

    def child(self):
        with self._store._lock:
            self._snapshot()
            return self._store.pin(self._version)

    def close(self):
        with self._store._lock:
            if not self._closed:
                self._closed=True
                self._store._unpin(self._version)

    def __enter__(self):
        self._snapshot()
        return self

    def __exit__(self,*_):
        self.close()


class VersionStore:
    """Immutable, local-overlay structure revisions.

    A store starts from one shared immutable definition graph. Non-null bind
    replaces only a local subtree; null clears local overrides at and below
    that path, exposing the nearest inherited ancestor/base value. Contexts
    and heap closures own pins, not mutable graphs. The head is also a root.
    Metadata parent IDs don't retain entire obsolete snapshots: each snapshot
    owns its immutable subtrees. Rollback requires retained target (lease or
    persisted export) and creates a new head revision.
    """
    def __init__(self,graph,*,validator=None):
        if type(graph) is not dict:
            raise VersionError('graph must be a map')
        self._lock=RLock()
        self._validator=validator
        self._store_id=uuid4().hex
        self._base=_freeze(graph)
        self._validate(self._base)
        self._versions={1:_Version(1,None,self._base,MappingProxyType({}),content_hash(_thaw(self._base)))}
        self._pins={}
        self._head=1
        self._next=2
        self._publishing=False

    @property
    def current(self):
        with self._lock:
            return self._head

    @property
    def live_versions(self):
        with self._lock:
            return len(self._versions)

    def _require(self,version):
        if type(version) is not int or version not in self._versions:
            raise VersionError('unknown or reclaimed structure version')
        return self._versions[version]

    def _validate(self,graph):
        if type(graph) is not MappingProxyType or type(graph.get('defs')) is not MappingProxyType:
            raise VersionError('graph must contain definitions map')
        if self._validator is not None:
            candidate=_thaw(graph)
            expected=content_hash(candidate)
            result=self._validator(candidate)
            if content_hash(candidate)!=expected:
                raise VersionError('validator mutated structure candidate')
            if result is False or (type(result) is dict and result.get('ok') is False):
                raise VersionError('candidate structure rejected')

    def pin(self,version=None):
        with self._lock:
            version=self._head if version is None else version
            self._require(version)
            self._pins[version]=self._pins.get(version,0)+1
            return VersionLease(self,version)

    def _unpin(self,version):
        count=self._pins.get(version,0)
        if count<=0:
            raise VersionError('invalid version root release')
        if count==1: del self._pins[version]
        else:self._pins[version]=count-1

    def graph(self,version=None):
        with self._lock:
            return _thaw(self._require(self._head if version is None else version).graph)

    def hash(self,version=None):
        with self._lock:
            return self._require(self._head if version is None else version).hash

    def _expected(self,expected):
        if expected is not None and (type(expected) is not int or expected!=self._head):
            raise VersionError('stale expected version')

    def _publish(self,graph,overrides,*,migration=None):
        if self._publishing:
            raise VersionError('reentrant structure publication')
        self._publishing=True
        try:
            self._validate(graph)
            previous=self._versions[self._head]
            issues=compatibility(_thaw(previous.graph),_thaw(graph))
            if issues:
                # Explicit, trusted admission only. A migration function is a
                # host-level compatibility gate; it cannot mutate old snapshots,
                # and no runtime data is migrated implicitly.
                if not callable(migration) or migration(_thaw(previous.graph),_thaw(graph),issues) is not True:
                    raise VersionError('incompatible structure: '+', '.join(issues))
            revision=self._next; self._next+=1
            self._versions[revision]=_Version(revision,self._head,graph,MappingProxyType(dict(overrides)),
                                                content_hash(_thaw(graph)))
            self._head=revision
            return revision
        finally:
            self._publishing=False

    def bind(self,path,value,expected_version=None,*,migration=None):
        location=_path(path)
        frozen=None if value is None else _freeze(value)
        with self._lock:
            self._expected(expected_version)
            previous=self._versions[self._head]
            # Binding whole subtree replaces its old local child overlays.
            # Unbinding drops just that local subtree, not shared definitions.
            overrides={p:v for p,v in previous.overrides.items() if not _prefix(location,p)}
            if value is None:
                if len(overrides)==len(previous.overrides):
                    return self._head
                graph=_reuse(previous.graph,_resolve(self._base,overrides))
            else:
                overrides[location]=frozen
                graph=_set(previous.graph,location,frozen)
            return self._publish(graph,overrides,migration=migration)

    def rollback(self,target_version,expected_version=None,*,migration=None):
        with self._lock:
            self._expected(expected_version)
            target=self._require(target_version)
            # Historical rollback is still a new committed head. Existing
            # contexts remain pinned; incompatible interfaces need approval.
            return self._publish(target.graph,target.overrides,migration=migration)

    def collect(self):
        with self._lock:
            reachable={self._head,*self._pins}
            removed=tuple(v for v in sorted(self._versions) if v not in reachable)
            for version in removed:
                del self._versions[version]
            return {'reclaimed':len(removed),'removed':list(removed),'live':len(self._versions),
                    'head':self._head,'pins':dict(self._pins)}

    def shares(self,first,second,path):
        """Diagnostic structural sharing witness; no mutable node exposed."""
        with self._lock:
            def get(version):
                n=self._require(version).graph
                for p in path:n=n[p]
                return n
            return get(first) is get(second)

    def export(self,version=None):
        """Transport a pinned self-contained snapshot, not other live versions."""
        with self._lock:
            obj=self._require(self._head if version is None else version)
            payload={'schema':1,'store_id':self._store_id,'version':obj.revision,'parent':obj.parent,
                    'content_hash':obj.hash,'base':_thaw(self._base),'graph':_thaw(obj.graph),
                    'overrides':[{'path':list(p),'value':_thaw(v)} for p,v in obj.overrides.items()]}
            return {**payload,'transport_hash':content_hash(payload)}

    @classmethod
    def restore(cls,snapshot,*,validator=None):
        if type(snapshot) is not dict or set(snapshot)!={'schema','store_id','version','parent','content_hash','base','graph','overrides','transport_hash'} or snapshot.get('schema')!=1:
            raise VersionError('invalid version transport')
        # Binding authority includes the inherited base and local overlays,
        # not just the currently materialized graph. A different local layer
        # could otherwise produce identical current output but different unbind.
        safe=_thaw(_freeze(snapshot))
        payload={k:v for k,v in safe.items() if k!='transport_hash'}
        if content_hash(payload)!=safe['transport_hash']:
            raise VersionError('version transport hash mismatch')
        snapshot=safe
        rev=snapshot['version'];parent=snapshot['parent'];store_id=snapshot['store_id']
        if type(rev) is not int or rev<1 or (parent is not None and (type(parent) is not int or not 1<=parent<rev)) or type(store_id) is not str or not store_id:
            raise VersionError('invalid version identity')
        store=cls(snapshot['base'],validator=validator)
        if type(snapshot['overrides']) is not list:
            raise VersionError('invalid local overlays')
        overlays={}
        for item in snapshot['overrides']:
            if type(item) is not dict or set(item)!={'path','value'} or item['value'] is None:
                raise VersionError('invalid local overlay')
            p=_path(item['path'])
            if p in overlays:
                raise VersionError('duplicate local overlay')
            overlays[p]=_freeze(item['value'])
        resolved=_resolve(store._base,overlays)
        graph=_thaw(resolved)
        if content_hash(graph)!=snapshot['content_hash'] or content_hash(snapshot['graph'])!=snapshot['content_hash']:
            raise VersionError('version content hash mismatch')
        store._validate(resolved)
        store._store_id=store_id
        store._versions={rev:_Version(rev,parent,resolved,MappingProxyType(overlays),snapshot['content_hash'])}
        store._head=rev;store._next=rev+1
        return store
