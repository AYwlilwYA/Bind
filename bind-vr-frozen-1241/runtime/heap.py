"""Explicit traced heap for Bind runtime values, independent of Python GC."""
from __future__ import annotations
from dataclasses import dataclass
from threading import RLock
from uuid import uuid4
import math


class HeapError(RuntimeError):
    code = 'E_HEAP'


@dataclass(frozen=True, slots=True)
class Ref:
    """Logical handle scoped to one heap; never recycled."""
    heap: str
    id: int


def _copy_value(value, seen=None, depth=0, budget=None):
    # Language containers hold handles, not raw Python reference cycles. A
    # cycle in the language lives in the heap's edges and is traced explicitly.
    if depth > 192:
        raise HeapError('value nesting limit')
    budget = [0] if budget is None else budget
    budget[0] += 1
    if budget[0] > 2_000_000:
        raise HeapError('value logical node limit')
    if type(value) in (str, int, bool, type(None), Ref):
        return value
    if type(value) is float and math.isfinite(value):
        return value
    seen = set() if seen is None else seen
    if type(value) not in (dict, list, tuple):
        raise HeapError('heap value must be a finite language value or Ref')
    if id(value) in seen:
        raise HeapError('raw host cyclic container; use heap Ref edges')
    seen.add(id(value))
    try:
        if type(value) is dict:
            if any(type(k) is not str for k in value):
                raise HeapError('record keys must be text')
            return {k: _copy_value(v, seen, depth + 1, budget) for k,v in value.items()}
        copied = [_copy_value(v, seen, depth + 1, budget) for v in value]
        return copied if type(value) is list else tuple(copied)
    finally:
        seen.remove(id(value))


def references(value):
    """Enumerate actual data/capture edges in a detached value; names aren't refs."""
    todo = [value]
    seen = set()
    while todo:
        v = todo.pop()
        if type(v) is Ref:
            yield v
        elif type(v) in (list, tuple, dict, set, frozenset):
            identity = id(v)
            if identity in seen:
                continue
            seen.add(identity)
            todo.extend(v.values() if type(v) is dict else v)
        elif type(v) not in (str,int,bool,float,type(None)):
            raise HeapError('invalid value in root/reference traversal')


@dataclass(slots=True)
class _Cell:
    kind: str
    value: object
    data_refs: tuple
    explicit_refs: tuple
    lease: object
    cleanup: object


class Root:
    """Explicit runtime-owned root token; releasing it isn't a language op."""
    __slots__ = ('_heap','_id','_closed')
    def __init__(self, heap, root_id):
        self._heap, self._id, self._closed = heap, root_id, False

    def close(self):
        self._heap._remove_root(self._id)
        self._closed = True

    def __enter__(self):
        return self

    def __exit__(self,*_):
        self.close()


class Heap:
    """Stop-the-world mark/sweep over the logical object table.

    The embedding runtime supplies roots (active contexts, pending event
    payloads, results, external handles) at a safe point. A host Ref variable
    *by itself* does not root anything. An unreachable cycle is removed from
    the actual object table; a rooted cycle is retained. Allocation and root
    publication must be coordinated with collection by the embedding engine;
    allocate_rooted performs both atomically for external exported handles.
    """
    def __init__(self):
        self._identity = uuid4().hex
        self._lock = RLock()
        self._objects = {}
        self._roots = {}
        self._next_id = 1
        self._next_root = 1
        self._allocations = 0
        self._reclaimed = 0

    def _require(self, ref):
        if type(ref) is not Ref or ref.heap != self._identity or ref.id not in self._objects:
            raise HeapError('stale or foreign heap reference')
        return self._objects[ref.id]

    def _check_refs(self, value):
        for ref in references(value):
            self._require(ref)

    def allocate(self, kind, value, *, refs=(), version=None, cleanup=None):
        # A closure pin is owned independently by the heap cell. Finalization
        # will release it after logical sweep, not when a Python variable dies.
        if type(kind) is not str or not kind:
            raise HeapError('invalid object kind')
        if cleanup is not None and (kind != 'resource' or not callable(cleanup)):
            raise HeapError('cleanup only for explicit host resource objects')
        saved = _copy_value(value)
        data_refs = tuple(dict.fromkeys(references(saved)))
        extra = tuple(refs)
        if any(type(ref) is not Ref for ref in extra):
            raise HeapError('explicit references must be Ref handles')
        lease = version.child() if version is not None else None
        try:
            with self._lock:
                for ref in data_refs:
                    self._require(ref)
                self._check_refs(extra)
                ref = Ref(self._identity, self._next_id)
                self._next_id += 1
                self._objects[ref.id] = _Cell(kind, saved, data_refs, extra, lease, cleanup)
                self._allocations += 1
                return ref
        except BaseException:
            if lease is not None:
                lease.close()
            raise

    # Friendly aliases for internal engine call sites.
    alloc = allocate

    def allocate_rooted(self, kind, value, **kwargs):
        with self._lock:
            ref = self.allocate(kind, value, **kwargs)
            return ref,self.add_root(ref)

    def get(self, ref):
        with self._lock:
            return _copy_value(self._require(ref).value)

    def _view(self, ref):
        """Internal trusted snapshot + unique data edges, in O(1).

        The interpreter must treat the returned containers as read-only:
        Heap.write publishes a new detached value and edge cache instead of
        editing the previous one. No language/user/host boundary may expose
        this private raw snapshot. Its cached edges belong to *that* snapshot;
        a caller retaining it across a safe point must root those handles
        before the referenced cell can be overwritten/swept. Public get()
        continues to return a detached copy.
        """
        with self._lock:
            cell = self._require(ref)
            return cell.value, cell.data_refs

    def kind(self,ref):
        with self._lock:
            return self._require(ref).kind

    def version(self,ref):
        with self._lock:
            lease = self._require(ref).lease
            return None if lease is None else lease.version

    def pin_version(self,ref):
        with self._lock:
            lease = self._require(ref).lease
            if lease is None:
                raise HeapError('object has no structure version')
            return lease.child()

    def write(self,ref,value,*,refs=None):
        saved = _copy_value(value)
        data_refs = tuple(dict.fromkeys(references(saved)))
        extra = None if refs is None else tuple(refs)
        if extra is not None and any(type(r) is not Ref for r in extra):
            raise HeapError('explicit references must be Ref handles')
        with self._lock:
            record = self._require(ref)
            for edge in data_refs:
                self._require(edge)
            if extra is not None:
                self._check_refs(extra)
                record.explicit_refs = extra
            record.value = saved
            record.data_refs = data_refs

    def add_root(self,value):
        saved = _copy_value(value)
        with self._lock:
            self._check_refs(saved)
            token = self._next_root
            self._next_root += 1
            self._roots[token] = saved
            return Root(self,token)

    root = add_root

    def _remove_root(self,token):
        with self._lock:
            self._roots.pop(token,None)

    def remove_root(self,root):
        if not isinstance(root,Root) or root._heap is not self:
            raise HeapError('foreign root token')
        root.close()

    def alive(self,ref):
        with self._lock:
            return type(ref) is Ref and ref.heap == self._identity and ref.id in self._objects

    @property
    def live(self):
        with self._lock:
            return len(self._objects)

    def stats(self):
        with self._lock:
            kinds = {}
            for cell in self._objects.values():
                kinds[cell.kind] = kinds.get(cell.kind,0)+1
            return {'allocated':self._allocations,'reclaimed':self._reclaimed,
                    'live':len(self._objects),'roots':len(self._roots),'kinds':kinds}

    def collect(self,extra_roots=()):
        """Mark actual reachable handles, delete all unmarked rows, release leases.

        Extra roots can be a list/tuple of handles or nested values. An invalid
        root is a runtime bug: fail before sweeping, rather than freeing data.
        Resource cleanup runs outside the table lock once, does not decide
        external business outcomes; failures are explicitly reported.
        """
        with self._lock:
            seeds = list(references(extra_roots))
            for value in self._roots.values():
                seeds.extend(references(value))
            marked = set()
            for ref in seeds:
                self._require(ref)
            while seeds:
                ref = seeds.pop()
                if ref.id in marked:
                    continue
                cell = self._require(ref)
                marked.add(ref.id)
                seeds.extend(cell.data_refs)
                seeds.extend(cell.explicit_refs)
            dead = [i for i in self._objects if i not in marked]
            removed = [self._objects.pop(i) for i in dead]
            self._reclaimed += len(removed)
            result = {'marked':len(marked),'reclaimed':len(removed),'live':len(self._objects)}
        failures = []
        for cell in removed:
            if cell.lease is not None:
                try:
                    cell.lease.close()
                except Exception as exc:
                    failures.append(f'version release: {type(exc).__name__}: {exc}')
            if cell.cleanup is not None:
                try:
                    cell.cleanup(_copy_value(cell.value))
                except Exception as exc:
                    failures.append(f'resource cleanup: {type(exc).__name__}: {exc}')
        result['finalizer_failures'] = failures
        return result
