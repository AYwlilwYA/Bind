# Native scheduler evidence and boundaries

The graph is checked and lowered once by `lower`. The cooperative C++ scheduler runs the same translated instructions as the direct VM. Its asynchronous driver consumes typed VM pauses, not AST nodes. A pure function can instead run directly in the VM or through the available AOT subset.

* Stable actual frame identities route event mailboxes and event-targeted waits. Virtual time and integer priorities arbitrate wait/timeout/cancel; closed messages are recorded as late. An expired context cannot initiate an emit, spawn, group mutation or atomic write. A host explicitly authorizing an expired event to resume a live waiter is not proof of an authenticated or durable external receipt.
* Admission, group sealing, registration, outstanding limits, terminal accounting and join are coupled. A registered active producer can add a descendant after external sealing; join completes only after all registered rows are terminal.
* Each activation VM retains the exact immutable Program and revision. Changing the current head does not change a suspended old activation or its spawned child.
* Native shared cells have per-cell version and lock. A transaction records an immutable read snapshot and tentative writes, takes the ordered touched-cell lock set, validates versions, and uses a per-task cancellation gate at the commit linearization point. Failed conflict/cancel leaves cells unchanged. Value publication installs already allocated immutable shared pointers, not per-key allocating values. An actual VM checkpoint restores attempt-local bindings and retries without rewinding consumed dispatch budget or unique context IDs. Shared-cell writes outside atomic regions and unsafe operations inside atomic regions fail.
* `ThreadGroup` and `run_thread_vm` run the same bytecode using actual OS threads and shared cells/heap. They accept the non-suspending/atomic worker subset. Event/group/time/host-effect pauses are explicitly rejected at that worker entry point. The cooperative graph group scheduler is **not** an OS-thread executor. Both avoid pretending that a C++ callback can forcibly interrupt arbitrary foreign code.
* This prototype is in-process. Event timing is virtual; fine-grained scheduling/interleavings and opaque context IDs need not equal the Python reference. The VM instruction budget is per activation execution (including nested call frames); the scheduler has a separate dispatch-turn guard. Native cancellation of an alias in a nested synchronous VM closes its owning VM execution tree, rather than reconstructing the Python generator continuation stack. No cross-process suspended stack restore, native SQLite/outbox, authenticated host capability registry, or actual remote payment is offered. `ReceiptLedger` is an explicit in-memory identity/evidence boundary only. The existing frozen Python durable integration remains distinct.
* Heap collection requires the scheduler's quiescent collection safe point (no active transaction); retained results, frames, messages and cell values are roots. The OS-thread embedding must stop all users of a shared heap before collection. Native ordinary unaliased local slots do not allocate logical Heap cells like the Python reference does. Count native heap reclamation separately from RSS or Python binding allocations.

## Reproduction

After building current native sources:

```sh
make -j2 all
g++ -std=c++20 -O2 -pthread -Iinclude tests/test_scheduler.cpp \
  build/scheduler.o build/frontend.o build/vm.o build/value_ops.o \
  build/heap.o build/versions.o build/json.o -o build/test-scheduler
build/test-scheduler
python -B -m unittest discover -s tests -p test_scheduler_differential.py -v

g++ -std=c++20 -O2 -pthread -Iinclude experiments/native_dynamic_pressure.cpp \
  build/scheduler.o build/frontend.o build/vm.o build/value_ops.o \
  build/heap.o build/json.o -o build/native-dynamic-pressure
python -B experiments/native_dynamic_pressure.py
```

The independent C++ assertions cover precise virtual events/priority, old version retention, real dynamic group join, conflict/retry, rollback, 10,000 actual bytecode operations through eight OS worker threads, and two-cell conservation through cancellation. Python differential uses the unchanged frozen composite graph across nine configurations (270 worker rows) and five exact wait/emit races, not a second native business implementation. The pressure script imports the frozen graph factory only to emit the identical graph and SHA-256; each independent C++ process checks actual returned rows and unique task identities, termination, group bounds, virtual time, and zero live logical heap objects after releasing the result. The Python reference is not part of a native execution.
