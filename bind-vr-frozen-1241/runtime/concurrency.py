"""Bind VR scheduling and data-cell concurrency substrate.

No language or application names are interpreted here. Transactions run a
pure/repeatable activation callback over automatically observed cell edges.
Independent cell sets have no common execution lock. Task registration,
producer leases, sealing and terminal accounting share one short metadata lock.
Python threads are real OS threads; this is not proof of CPU parallel speedup
under the GIL or a durable external-effect transaction manager.
"""
from __future__ import annotations

from collections import OrderedDict, Counter
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass, field
from threading import Condition, Lock, Thread, get_ident, local
import time


class ConcurrencyError(Exception):
    def __init__(self, code, message):
        self.code = code
        super().__init__(f"{code}: {message}")


class Cancelled(ConcurrencyError):
    def __init__(self, reason="cancelled"):
        self.reason = reason
        super().__init__("E_TIMEOUT" if reason == "timed_out" else "E_CANCELLED", reason)


class CancellationToken:
    """Cancellation vs each commit is adjudicated by this same short lock.

    A winning commit remains committed. Cancellation prevents subsequent
    commits, not past ones; it is cooperative and cannot forcibly stop Python.
    """
    def __init__(self):
        self._lock = Lock()
        self._reason = None
        self._commits = 0

    def cancel(self, reason="cancelled"):
        if reason not in ("cancelled", "timed_out"):
            raise ConcurrencyError("E_INPUT", "invalid cancellation reason")
        with self._lock:
            if self._reason is not None:
                return False
            self._reason = reason
            return True

    @property
    def cancelled(self):
        with self._lock:
            return self._reason is not None

    @property
    def reason(self):
        with self._lock:
            return self._reason

    @property
    def commits(self):
        with self._lock:
            return self._commits

    def check(self):
        reason = self.reason
        if reason is not None:
            raise Cancelled(reason)


@dataclass
class _Cell:
    value: object
    version: int = 0
    lock: Lock = field(default_factory=Lock)


@dataclass(frozen=True)
class Commit:
    value: object
    reads: dict
    writes: dict
    attempts: int
    committed: bool = True


def _deadline(timeout):
    if timeout is None:
        return None
    if type(timeout) not in (int, float) or not 0 <= timeout < float("inf"):
        raise ConcurrencyError("E_INPUT", "timeout must be a finite nonnegative duration")
    return time.monotonic() + timeout


def _remaining(deadline):
    return None if deadline is None else max(0, deadline - time.monotonic())


_ACTIVE = local()


class Transaction:
    def __init__(self, store, token, deadline):
        self.store, self.token, self.deadline = store, token, deadline
        self._owner = get_ident()
        self._snapshots = {}  # key -> (cell object, version, private value)
        self._read_keys = set()
        self._writes = {}
        self._active = True

    def _check(self):
        if not self._active or get_ident() != self._owner:
            raise ConcurrencyError("E_TRANSACTION", "transaction is closed or used by a different thread")
        self.token.check()
        if self.deadline is not None and time.monotonic() >= self.deadline:
            raise Cancelled("timed_out")

    def _touch(self, key):
        self._check()
        if key not in self._snapshots:
            cell = self.store._cell(key)
            # A stored value is never mutated in place. Capture its private
            # pointer and version together, and copy outside the cell lock.
            while not cell.lock.acquire(blocking=False):
                self._check()
                time.sleep(0.00005)
            try:
                version, value = cell.version, cell.value
            finally:
                cell.lock.release()
            self._snapshots[key] = (cell, version, deepcopy(value))
        return self._snapshots[key]

    def read(self, key):
        _, _, value = self._touch(key)
        self._read_keys.add(key)
        return deepcopy(self._writes.get(key, value))

    def write(self, key, value):
        self._touch(key)  # blind writes also record a base version
        self._writes[key] = deepcopy(value)

    def _commit(self, value, attempt):
        self._check()
        # Precompute all publication metadata before the lock phase. Allocation
        # failure while building a receipt cannot leave a half-installed update.
        reads = {key: self._snapshots[key][1] for key in self._read_keys}
        writes = {key: self._snapshots[key][1] + 1 for key in self._writes}
        install = [(self._snapshots[key][0], new_value, writes[key]) for key, new_value in self._writes.items()]
        receipt = Commit(value, reads, writes, attempt)
        locked = []
        token_locked = False
        try:
            # Never block acquiring another lock while holding a cell. Failed
            # admission releases all locks before retrying the activation.
            for key in sorted(self._snapshots):
                cell, _, _ = self._snapshots[key]
                if not cell.lock.acquire(blocking=False):
                    return None
                locked.append(cell)
            if not self.token._lock.acquire(blocking=False):
                return None
            token_locked = True
            if self.token._reason is not None:
                raise Cancelled(self.token._reason)
            if self.deadline is not None and time.monotonic() >= self.deadline:
                raise Cancelled("timed_out")
            if any(cell.version != version for cell, version, _ in self._snapshots.values()):
                return None
            next_commits = self.token._commits + 1
            # All touched cells are locked throughout validation and install.
            # No user code, waits or copying occurs during publication.
            for cell, new_value, new_version in install:
                cell.value = new_value
                cell.version = new_version
            self.token._commits = next_commits
            return receipt
        finally:
            if token_locked:
                self.token._lock.release()
            for cell in reversed(locked):
                cell.lock.release()


class CellStore:
    """Optimistic serializable transactions over stable string cell IDs.

    Cell creation is a separate registry operation. Transactional creation and
    retirement are deliberately not silently simulated: transactions access
    already-existing cells. Read/write sets are inferred from actual access.
    """
    def __init__(self):
        self._cells = {}
        self._registry_lock = Lock()

    def create(self, key, value):
        if type(key) is not str or not key:
            raise ConcurrencyError("E_INPUT", "cell ID must be a nonempty string")
        if getattr(_ACTIVE, "tx", None) is not None:
            raise ConcurrencyError("E_TRANSACTION", "cell creation inside transaction is unsupported")
        detached = deepcopy(value)
        with self._registry_lock:
            if key in self._cells:
                raise ConcurrencyError("E_CELL", "cell ID already exists")
            self._cells[key] = _Cell(detached)
        return key

    def _cell(self, key):
        if type(key) is not str or not key:
            raise ConcurrencyError("E_INPUT", "invalid cell ID")
        with self._registry_lock:
            cell = self._cells.get(key)
        if cell is None:
            raise ConcurrencyError("E_CELL", f"unknown cell: {key}")
        return cell

    def read(self, key):
        # Reads of the owning store within a transaction cannot silently
        # bypass its observed read set. Cross-store access is not atomic.
        active = getattr(_ACTIVE, "tx", None)
        if active is not None:
            if active.store is not self:
                raise ConcurrencyError("E_REENTRY", "cross-store access in transaction")
            return active.read(key)
        cell = self._cell(key)
        with cell.lock:
            value = cell.value
        return deepcopy(value)

    def read_version(self, key):
        if getattr(_ACTIVE, "tx", None) is not None:
            raise ConcurrencyError("E_TRANSACTION", "external version observation inside transaction")
        cell = self._cell(key)
        with cell.lock:
            version, value = cell.version, cell.value
        return version, deepcopy(value)

    def root_values(self):
        """Values to include in the engine's logical-GC safe-point root scan.

        Call only after participating activations/transactions are quiescent;
        this is not a concurrent collector barrier or an atomic multi-read.
        """
        if getattr(_ACTIVE, "tx", None) is not None:
            raise ConcurrencyError("E_TRANSACTION", "roots require a quiescent transaction boundary")
        with self._registry_lock:
            keys = tuple(self._cells)
        return tuple(self.read(key) for key in keys)

    def transaction(self, fn, token=None, max_retries=4096, timeout=None):
        if not callable(fn) or type(max_retries) is not int or max_retries < 1:
            raise ConcurrencyError("E_INPUT", "expected transaction callback and positive retry bound")
        active = getattr(_ACTIVE, "tx", None)
        if active is not None:
            if active.store is not self or (token is not None and token is not active.token) or timeout is not None:
                raise ConcurrencyError("E_REENTRY", "nested transaction must share outer store, token and deadline")
            # Join one atomic outer activation. A nested failure rolls back its
            # writes but keeps observed reads (they may have affected control).
            prior = active._writes.copy()
            try:
                value = fn(active)
                active._check()
                return Commit(value, {}, {}, 0, committed=False)
            except BaseException:
                active._writes = prior
                raise
        token = CancellationToken() if token is None else token
        if not isinstance(token, CancellationToken):
            raise ConcurrencyError("E_INPUT", "invalid cancellation token")
        deadline = _deadline(timeout)
        for attempt in range(1, max_retries + 1):
            tx = Transaction(self, token, deadline)
            _ACTIVE.tx = tx
            try:
                tx._check()
                value = fn(tx)
                receipt = tx._commit(value, attempt)
            finally:
                tx._active = False
                _ACTIVE.tx = None
            if receipt is not None:
                return receipt
            token.check()
            if deadline is not None and _remaining(deadline) == 0:
                raise Cancelled("timed_out")
            # No cell/token lock is held while retrying/backing off.
            time.sleep(min(0.00001 * (2 ** min(attempt - 1, 7)), 0.001))
        raise ConcurrencyError("E_CONFLICT", "transaction retry limit exhausted")

    run = transaction


@dataclass
class _Task:
    callback: object
    token: CancellationToken
    version: object
    state: str = "pending"
    value: object = None
    error: object = None
    thread: int | None = None


@dataclass(frozen=True)
class TaskOutcome:
    state: str
    value: object
    error: object
    version: object
    thread: int | None
    commits: int


@dataclass(frozen=True)
class GroupReport:
    outcomes: dict
    counts: dict
    threads: tuple
    max_active: int
    max_pending: int
    registered: int

    @property
    def results(self):
        return {key: result.value for key, result in self.outcomes.items() if result.state == "succeeded"}

    @property
    def versions(self):
        return {key: result.version for key, result in self.outcomes.items()}


class _Producer:
    def __init__(self, group):
        self._group, self._open = group, True

    def add(self, callback, task_id=None, *, wait=True, timeout=None, version=None):
        return self._group._add(callback, task_id, wait=wait, timeout=timeout, version=version, producer=self)

    def close(self):
        group = self._group
        with group._condition:
            if self._open:
                self._open = False
                group._producers -= 1
                group._condition.notify_all()


class TaskGroup:
    """Bounded worker queue with atomic dynamic registration and completion.

    `close` seals unreserved external registration; pre-existing producer leases
    and running tasks may still register children. Those leases and running
    tasks are counted until completion. The terminal predicate is evaluated
    under the registration lock. A worker may not wait on its own full queue.
    """
    def __init__(self, workers=4, max_pending=1024):
        if type(workers) is not int or workers < 1 or type(max_pending) is not int or max_pending < 1:
            raise ConcurrencyError("E_INPUT", "workers and queue bound must be positive integers")
        self._condition = Condition(Lock())
        self._bound = max_pending
        self._queue = OrderedDict()
        self._tasks = {}
        self._next = 0
        self._active = self._terminal = self._producers = 0
        self._sealed = False
        self._threads = set()
        self._running_threads = set()
        self._peak_active = self._peak_pending = 0
        self._workers = [Thread(target=self._worker, name=f"bind-vr-worker-{i}", daemon=True) for i in range(workers)]
        for worker in self._workers:
            worker.start()

    def _done(self):
        return self._sealed and self._producers == 0 and self._terminal == len(self._tasks)

    @contextmanager
    def producer(self):
        with self._condition:
            if self._sealed:
                raise ConcurrencyError("E_SEALED", "cannot reserve a producer after seal")
            self._producers += 1
            lease = _Producer(self)
        try:
            yield lease
        finally:
            lease.close()

    def add(self, callback, task_id=None, *, wait=True, timeout=None, version=None):
        return self._add(callback, task_id, wait=wait, timeout=timeout, version=version, producer=None)

    def _add(self, callback, task_id, *, wait, timeout, version, producer):
        if not callable(callback) or type(wait) is not bool:
            raise ConcurrencyError("E_INPUT", "expected task callback and boolean wait")
        if task_id is not None and (type(task_id) not in (str, int) or task_id == ""):
            raise ConcurrencyError("E_INPUT", "task ID must be a string or integer")
        deadline = _deadline(timeout)
        with self._condition:
            while True:
                internal = get_ident() in self._running_threads
                if producer is not None and (producer._group is not self or not producer._open):
                    raise ConcurrencyError("E_SEALED", "producer lease is closed")
                if self._sealed and not (internal or producer is not None):
                    raise ConcurrencyError("E_SEALED", "task group is sealed")
                if len(self._queue) < self._bound:
                    break
                if internal or not wait:
                    raise ConcurrencyError("E_BACKPRESSURE", "task queue full; workers must not wait on their own queue")
                remaining = _remaining(deadline)
                if remaining == 0:
                    raise ConcurrencyError("E_BACKPRESSURE", "task registration timed out")
                self._condition.wait(remaining)
            if task_id is None:
                while self._next in self._tasks:
                    self._next += 1
                task_id = self._next
                self._next += 1
            if task_id in self._tasks:
                raise ConcurrencyError("E_TASK", "duplicate task ID")
            self._tasks[task_id] = _Task(callback, CancellationToken(), version)
            self._queue[task_id] = None
            self._peak_pending = max(self._peak_pending, len(self._queue))
            self._condition.notify_all()
            return task_id

    def close(self):
        with self._condition:
            self._sealed = True
            self._condition.notify_all()

    def cancel(self, task_id, reason="cancelled"):
        with self._condition:
            rec = self._tasks.get(task_id)
            if rec is None:
                raise ConcurrencyError("E_TASK", "unknown task ID")
            if rec.state not in ("pending", "running"):
                return False
            changed = rec.token.cancel(reason)
            if rec.state == "pending" and changed:
                self._queue.pop(task_id)
                rec.state = reason
                rec.callback = None
                self._terminal += 1
                self._condition.notify_all()
            return changed

    def cancel_all(self, reason="cancelled"):
        # Cancel registered tasks, not future work (seal first if desired).
        with self._condition:
            ids = [key for key, rec in self._tasks.items() if rec.state in ("pending", "running")]
        return sum(self.cancel(key, reason) for key in ids)

    def _worker(self):
        ident = get_ident()
        while True:
            with self._condition:
                while not self._queue:
                    if self._done():
                        return
                    self._condition.wait()
                key, _ = self._queue.popitem(last=False)
                rec = self._tasks[key]
                rec.state, rec.thread = "running", ident
                self._active += 1
                self._threads.add(ident)
                self._running_threads.add(ident)
                self._peak_active = max(self._peak_active, self._active)
                self._condition.notify_all()
            state, value, error = "succeeded", None, None
            try:
                rec.token.check()
                value = rec.callback(rec.token)
            except Cancelled as exc:
                state, error = exc.reason, str(exc)
            except BaseException as exc:
                state, error = "failed", f"{type(exc).__name__}: {exc}"
            with self._condition:
                # Terminal admission vs group cancellation shares this lock;
                # token cancellation vs data publication shares its own lock.
                # No-commit work canceled before terminal admission is not
                # reported as success. A completed committed operation wins.
                with rec.token._lock:
                    if state == "succeeded" and rec.token._reason is not None and rec.token._commits == 0:
                        state, value, error = rec.token._reason, None, str(Cancelled(rec.token._reason))
                    rec.state, rec.value, rec.error = state, value, error
                rec.callback = None
                self._running_threads.remove(ident)
                self._active -= 1
                self._terminal += 1
                self._condition.notify_all()

    def join(self, timeout=None):
        if get_ident() in self._running_threads:
            raise ConcurrencyError("E_REENTRY", "a task cannot wait for its own group")
        deadline = _deadline(timeout)
        with self._condition:
            while not self._done():
                remaining = _remaining(deadline)
                if remaining == 0:
                    raise ConcurrencyError("E_TIMEOUT", "task group still has open producers or nonterminal work")
                self._condition.wait(remaining)
            # A real terminal report, never an incomplete optimistic count.
            outcomes = {key: TaskOutcome(rec.state, rec.value, rec.error, rec.version, rec.thread, rec.token.commits)
                        for key, rec in self._tasks.items()}
            report = GroupReport(outcomes, dict(Counter(o.state for o in outcomes.values())),
                                 tuple(sorted(self._threads)), self._peak_active, self._peak_pending, len(outcomes))
        for worker in self._workers:
            worker.join()
        return report

    def __enter__(self):
        return self

    def __exit__(self, typ, value, traceback):
        self.close()
        if typ is not None:
            self.cancel_all()
        self.join()
