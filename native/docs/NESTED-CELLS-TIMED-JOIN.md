# V1.1: callback savepoints and timed native joining

## Real SDK transaction semantics

`CellStore::transaction(CellCallback, token?, max_retries=4096, timeout?)`
executes a repeatable C++ callback over a restricted `CellView`. It returns
`CallbackCommit` (`value`, `committed`, `attempts`, observed `reads` and
published `writes`). The view exposes only read/write and is owner-thread
bound. Copies may be retained but all accesses after its callback attempt
ends fail `E_TRANSACTION`. `CellStore::read()` in a callback routes to the
same observed transaction; it cannot bypass pending writes.

A same-store nested `transaction()` uses a savepoint of the outer staged
writes. A successful child returns `committed=false, attempts=0` and no
publication metadata; no cell version or token commit count changes. A
failed child restores prior staged writes while preserving observed read
versions, matching the original Python rule: a failed child read may have
influenced outer control. A conflicting external change therefore invalidates
and retries the entire outer attempt. Exception/cancel/deadline/conflict at
the outer boundary leaves all uncommitted child writes unpublished. Final
publication still acquires the observed sorted cell locks and token gate,
checks versions/cancellation/deadline, then installs preallocated immutable
values with no user callback under a lock.

Cross-store nested callback/reads, changed token/deadline, explicit `begin()`
inside the managed callback, and access or commit through a preexisting
unrelated explicit transaction fail `E_REENTRY`. Version observations, cell
creation, and heap-root scans inside a callback fail `E_TRANSACTION`.
Existing low-level `begin()/try_commit()` remain independent outside managed
callbacks, so multiple scheduler VM instances on one OS thread retain their
existing checkpoint behavior. The language's nested `atomic` activation
regions remain explicitly rejected `E_ATOMIC` by the common checker/VM/AOT;
this is an actual **SDK** savepoint feature, not a hidden second language
atomic semantics. The callbacks must be trusted/repeatable: arbitrary external
side effects cannot be rolled back by a CellStore. Timeout is cooperative and
checked on read/write and before publication, not a forcible native thread kill.

## Real thread joining

`ThreadGroup::join(duration)` uses steady-clock `condition_variable::wait_until`
with the same registration/terminal lock and predicate as unbounded `join()`.
It throws `E_TIMEOUT` until sealed, all reserved producer leases are closed,
and every registered task is terminal. A timeout does not alter group state,
close a producer, force a thread to stop, return partial outcomes, or undo
completed commits. After timeout a valid producer can still register children,
callers can cancel a task, and later `join()` returns all terminal records.
A task cannot wait for its own group (`E_REENTRY`).

`reserve_producer()` obtains a move-only explicit lease before seal, including
when there are zero tasks. Its submit and close are linearized by the group
lock; a sealed group can still receive valid pre-reserved work or children of
registered running tasks. The group must outlive producer leases and all calls
on them; lease lifetime is ordinary SDK ownership, not detached thread
ownership. The worker destructor joins actual native threads; no attempt is
made to force-terminate uncooperative code. Cancellation before terminal
admission marks uncommitted work cancelled, whereas an already completed
actual commit stays committed and may return normally.

## Independent evidence

`tests/test_nested_transactions.cpp` maps the frozen VR nested rollback and
timed group cases to actual SDK calls, adds deterministic read-dependency
conflict, token/deadline and cross-thread/closed-view negative controls, runs
1000 actual nested transactions on eight OS threads (checks every unique
published version), and checks 100 close/registration/deadline races. It also
contains a deliberately unprotected atomic-load/atomic-store lost-update
negative control (no C++ data race). No Python execution is necessary.

Run once all native sources have a single clean build:

```sh
make -j2 build/test_nested_transactions
build/test_nested_transactions
```

The isolated SDK-only first run compiled the actual native scheduler, Value,
JSON and heap sources with sections/GC linker removal of unused VM-driver
entry points; final root clean build separately exercises the complete linked
runtime, other SDK and VM/AOT regression suites and V1 durable tests. The
standalone SDK run is **not** itself an end-to-end VM or AOT regression.
