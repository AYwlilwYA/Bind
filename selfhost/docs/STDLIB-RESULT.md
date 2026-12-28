# Standard library and compatibility evidence

## Actual native SDK
Independent coherent snapshot `stdlib-native-test-GCTaRzRo`, compiled real C11
objects (original BindC provider, new stdlib host, existing event provider),
native C++20 frontend/linker/VM+heap/scheduler/FFI, C++ stdlib adapter, and
`stdlib/test_stdlib.cpp`; no Python runtime or mocked external files.

First actual native SDK binary SHA256
`5a43998616506ca63b00d0b1f61d44d2a5e403fe66ac770e8d048d39fe069c78`.
Original BindC object SHA256
`f7e9531db584c0f67135babff166078770df807c164312c59c92da2aa469293c`;
this is the same object hash as the earlier V1 original provider build using
the same compile flags, demonstrating exact maintained C machine code (not
all executables byte-identical). New host C object
`8c118782afc774f8f0e9aea104a1e753f8b9786e9d887be22421b7d4d63807c8`.
Initial console label mistakenly counted 25 instead of 23 top-level expected
fields; the equality assertion compared the entire actual/expected 23-field
record including nested values. Log count subsequently changed to dynamic
expected map size; independent native/API groups also cover additional
behavior. See actual initial log and source manifest, not a rewritten result.

- 23-field multi-module application over actual exported calls: exact value
  comparison including checked arithmetic, deterministic random, typed
  cells/list, Unicode/text/byte operations, options/result, JSON, buffering.
  Package wrong version/missing export/type mismatch reject. Real virtual
  scheduler now=0.
- Actual native C addition+counter+bytes reversal, exact results, explicit
  grant, no leaking C handles.
- Real C++ std::to_chars/std::string provider: decimal and bytes including NUL
  and FF preserved, no grant/wrong manifest ABI/wrong provider version reject;
  deliberate 80,000-byte combined C++ result throws length_error caught inside
  adapter, translated to E_FFI_CALL instead of crossing ABI.
- Actual regular temporary input/output descriptors. Input binary 00 FF 11 80
  01 copied in two bounded chunks, verified external output file bytes with
  independent POSIX read, then EOF. No source-controlled paths. Explicit
  close and actual collector close both verified with live handle counter.
  Wrong mode/oversized random request/nonregular descriptor/second config/
  missing grant/after shutdown reject; no unauthorized external output.
  Actual clock_gettime and getrandom returned bounded values.
- Existing limited foreign source translator inspected actual supplied
  package declarations/rule files and mapped C bind_add(a,b) and C++
  cpp_format_i64(n) to exact stable exports. The generated graph must still
  be linked/executed with explicit capability grant; CLI runtime evidence
  separate.

Inventory: 62 exported ordinary Bind definitions (46 pure/core, 6 BindC,
2 BindCpp, 8 local host IO) across four package coordinates. This is an
implemented API count, not 62 independent tested cases or a complete package
ecosystem. Contracts and tooling independently conduct CLI checks.

Subsequent actual final native SDK retest from the same private coherent
objects reports dynamic **23** top-level field count and all three test
groups passing, `stage2-evidence/stdlib-final.log`.
Final SDK ELF SHA256 b06e8a3d48ea64e1589fd9cec31fd8f16bc9cd3ced1ef4c93339b4ab696a827e;
actual separately linked C++ provider object
ab4331ba5b6a61d53f8a5eb5bdfb44f80c8e3e612d930c9f591b075b8c928724.
Independent CLI seed SHA a90f80ddbfb661379e56c564c9be3a02f3600e1252fdc746eef8e8a6fd8c33a3.
Actual CLI base tests: ordinary Std application returned all 23 fields;
explicitly granted Bind.Native actual sum17/counter15/reverse [2,255,0];
library-supplied C direct call translation through exact stable export ran and
returned42. All **62/62** exports individually exercised as root via actual
native linker + full static lower check, raw
`stage2-evidence/stdlib-all-exports-check.jsonl`; this is static acceptance
of every public definition, not runtime test of every possible behavior.

Independent CLI regression command:
```sh
python3 stdlib/test_cli.py --bin /path/to/clean/bind
```
Actual base result `stage2-evidence/stdlib-cli-base.log`. The optional
`--host` additionally exercises explicit trusted C++ and IO CLI options once
that command surface is linked in; until then the SDK is the actual provider
positive/negative evidence. No implicit grant is substituted.

Additional real library-supplied C++ direct-call fixture was produced by the
existing converter from `cpp_format_i64(n);` and the exact library rule/export,
then actually executed through a C++ SDK with explicit grant. n=-123 produced
bytes [45,49,50,51]. Final native test log adds this result; latest test ELF
digest is recorded in `stage2-evidence/stdlib-final-binaries.sha256`.

CLI authority helper `include/stdlib_cli_host.hpp` actual linked SDK regression
passed no-grant paths, FIFO and symlink inputs rejected without creating outputs,
existing output refused unchanged, explicit trusted grant copied exact five
external binary bytes to a newly created regular file, and final registry
release permanently shut down descriptor configuration. Actual
`stage2-evidence/cli-host-helper-result.log`. Shared CLI parsing/integration is
a separate compilation step owned by tooling.

## Final shared CLI host gate (actual)
```sh
python3 stdlib/test_cli.py --bin build/bind --host
```
Ran against the latest linked shared CLI: all base and explicit real host cases
passed. Actual C++ translated call uses explicit stdlib-cpp grant and executes
std::to_chars. Actual stdlib-local grant plus caller path options copies five
binary bytes including 00/FF/80; observed EOF, actual wall/monotonic timestamps,
16 real OS entropy bytes. Missing capability, endpoint flags without grant,
FIFO/symlink inputs, existing output all reject without unauthorized creation
or overwrite. Raw `stage2-evidence/stdlib-cli-host.log`.
Host provider AOT integration remains a separate later task; this gate is
actual original CLI/VM and trusted native providers, not the full stage2 AOT
product.
