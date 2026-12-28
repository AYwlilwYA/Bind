# Native durable event activation — semantics and scope

This is the C++20 implementation of the frozen VR durable host protocol. The
graph is unchanged: its entry takes explicit `state,event` and returns
`state,commands,reconcile?`. The native host checks/lowers the graph and calls
the native VM. No payment retry, amount, policy, or view condition appears in the
journal implementation. Generic commands schedule an event, open/expire/close
a context, dispatch an external intent, emit output, or resolve an operation.
Native external effects are initiated only by committed outbox records, never
by replaying an arbitrary serialized process stack.

## Persistence and identity

* `src/sqlite_local.cpp` loads the existing system SQLite C library
  (`libsqlite3.so.0`) by an exact, narrow C ABI: opaque SQLite handles, prepared
  statements, typed bound parameters and checked result codes. It checks WAL
  and FULL synchronous modes for disk databases; the two in-memory test
  databases deliberately use SQLite memory journaling. No development headers,
  Python runtime, external installation or network service are required.
* A native dispatcher obtains a Linux kernel exclusive nonblocking flock on the
  actual journal main-file inode. Thus aliases of the same inode cannot
  independently dispatch. Actual SIGKILL releases its process-held lock. The
  sample worker refuses to use one physical file for both journal and effect
  databases.
* A single local transaction consumes event, advances clock/state, appends
  output, creates outbox intents and records lifecycle. Independent service
  effects commit separately. Transport identity replays after a failure before
  the local sent bit; business operation-key deduplication is a separate
  provider guarantee, not a local transaction guarantee. Disabled-dedup
  negative control proves multiple effect rows and differing receipts really
  occur. Invalid endpoint/key/payload, reused delivery with changed bytes,
  expired actions and unsupported terminal resolution are fail-closed.
* SHA-256 binds canonical native graph bytes; a supplied immutable
  `VersionStore` envelope is restored and verified including graph, base,
  overlays, original revision and transport hash. Every activation checks the
  persisted content identity; old graphs remain pinned by active contexts,
  unsettled operations or live intents. Settled inactive versions can be
  collected; audit rows remain.
* Closed context state is removed; a graph-supplied reconciliation record may
  remain. Expired contexts cannot initiate work; explicit subscriptions may
  receive authorized late receipt types. Durable catch-up prevents dispatch
  backdating after downtime by ingesting available receipts and draining due
  local work before flushing new intents.

## Actual external isolation

The independent provider owns a separate SQLite balance/request/effect/receipt
ledger. It is synthetic, local, and offline; there is no real payment. A
stuck isolated lease starts a genuine `/bin/cat` child blocked on a private
pipe. The watchdog only signals a child identity it actually owns, observes
`waitpid` exit status, and waits for an explicit later virtual acknowledgement.
Unknown noncooperative resources are quarantined, not reported released.
Parent death closes the child input pipe. A PID persisted by another process
is never authority to signal that process. Stop/TERMINATE evidence and actual
wait results are kept distinct from business effect outcome.

## Reproduction

```sh
make -j2 build/native-durability-worker
python -B -m unittest discover -s tests -p test_native_durability.py -v
```

The worker takes a JSON sequence of generic test/driver operations on stdin
(or `--script FILE`). `--journal FILE --service FILE` chooses independent disk
databases; defaults use two independent `:memory:` connections. The
`--budget N` option bounds each graph activation. `--until N` resumes actual
stored events; `--resume-at N` records a catch-up barrier after downtime.
`--kill-after` sends SIGKILL to the actual worker; test-only `--fault POINT`
exits the process via `_exit(71)` at a specific transaction boundary
(`before_event_commit`, `after_external_submit`, `before_receipt_commit`,
`after_receipt_commit`, `after_lease_action`). No fixture rewrites a database
to impersonate a crash. Reports return native observed journal and provider
rows; independent test queries use Python's SQLite reader only to check the
two databases, not to implement either runtime.

This is a single-dispatcher local, explicit graph-state recovery prototype.
Virtual milliseconds are not a claim of real wall-clock payment latency.
It does not provide arbitrary stack capture, network API authentication,
distributed exactly-once effects, multi-machine consensus, unlimited audit
retention or automatic remote resource termination.
