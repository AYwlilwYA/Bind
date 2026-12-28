# V1.1 gap 4 – independent actual native publish gate

Actual original frozen Python check:
```
cd ../bind-vr-frozen-1241
PYTHONPATH=. python3 -m unittest discover -s tests -p test_heap_versioning.py -k test_validator_cannot_mutate_or_publish_rejected_graph -v
...
Ran 1 test in 0.001s
OK
```

C++ synchronized copy `validators-v1.1-test-AWEjr45J` comprising actual native
frontend, VM, Value/Heap, FFI provider, version store, digest, validator registry;
copied before compilation to avoid mixed translation-unit edits by other groups.
The source manifest, actual ELF/C object hashes, exact console log are adjacent.

```sh
cc -std=c11 -O1 -Iinclude -c src/c_provider.c -o c_provider.o
g++ -std=c++20 -O1 -pthread -Iinclude src/*.cpp tests/test_validators.cpp c_provider.o -o validator-test
./validator-test
```

Pass: constructor and valid edits, false rejection, C++ exception, static
type error with callback not invoked (even allow_incompatible), immutable const
candidate types plus detached mutation isolation, prior HEAD envelope unchanged,
rollback/unbind independently rechecked, exact receipt graph+overlay transport
hashes, legacy 9-field transport, protected restore without/same ID/wrong ID,
historical receipt tamper with recomputed transport digest rejects, same-ID
current rejection prevents restore, explicit policy over legacy snapshots.

Pass: actual late true with elapsed deadline (noncooperative sleep returns, does
not publish), pre-cancel and cancellation of active callback from second thread,
subsequent normal edit. Read-only callback reentry works; swallowed nested same
store mutation cannot mask rejection. Two real concurrently validated drafts
from the same HEAD, one blocked in independent check while the other commits:
both callbacks returned true, only CAS winner published. Verified even calling
without expected revision.

Pass: independent inventory finite-domain business oracle enumerates 143
stock/request pairs for accepted revisions, pure/isolated native VM execution,
cap6 to cap4 legitimate, cap9 and cap3 rejected. Exact cap9 graph structurally
accepted and actually returns accepted=true for stock9/request9 absent independent
policy, a business-only negative. No arbitrary i64 proof, untrusted callback
sandbox, durable validator registry or distributed CAS is claimed.

CLI integration is owned and separately retested by tooling. The whole-project
clean linked V1.1 suite is owned by root.
