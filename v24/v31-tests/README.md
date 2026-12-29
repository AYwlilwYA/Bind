# V31 source preview tests

Source-only exact changed-source rebuilds in independent directories:
~~~
./build-typed-exits.sh /path/to/typed-build
python3 smoke_v31.py --typed-core /path/to/typed-build/build/bind-core
./build-call-flow.sh /path/to/flow-build
python3 smoke_call_flow.py --call-flow-core /path/to/flow-build/build/bind-core
~~~
Optional `--old-collections-core /path/to/collections-build/build/bind-core` compares prior legacy reason/Record result, old wire and steps. The typed-source test uses real distinct payload results, exhaustive match, weak Any/four static negative controls and malformed independent checked wire refusal. The flow test uses two same-valued actual producers, true consumed producer identity, exact source/IR event equality, forged journal rejection and trace truncation unknown. Independently rebuilt binaries have their own explicit digests; they are not substitutions for exact historical profiles.

On separately verified exact V31 installed kit:
~~~
python3 v31-tests/verify_text.py /path/to/Bind-V31
python3 v31-tests/verify_precise_index.py /path/to/Bind-V31
~~~
Advanced text is a read-only projection with exact unchanged roundtrip; changed text refuses. Precise authenticated cached stable node matches actual Project node, survives a new accepted insertion and reads old pin separately. Tests create fresh temporary workspace/cache/output; no existing user data, independent approval, key, compiled object or private audit log is shipped.

Additional synthetic exact-kit tests:
~~~
python3 v31-tests/verify_named_typed.py /path/to/Bind-V31
python3 v31-tests/node-signature-ui/verify.py /path/to/Bind-V31
python3 v31-tests/verify_strong_causal_repair.py /path/to/Bind-V31
python3 v31-tests/cpp-control/verify.py /path/to/Bind-V31
python3 v31-tests/verify_utc.py /path/to/Bind-V31
python3 v31-tests/verify_args_library.py /path/to/Bind-V31
~~~
Actual named typed exits source/IR/native all four outcomes; one real beginner visual derived signature with original Gate/CAS, unbound/wrong candidate refused; strong finite synthetic repair with legacy UNKNOWN versus explicit actual v2 data-proven repair, no altered old target or approval; bounded Bool/local-loop C++ inbound/edit/reverse/GCC UBSan; real UTC pre-epoch and leap-day plus typed args application report. All synthetic fixture approvals are new temporary test-only data; no existing approval/key/cache is shipped.

## Known optional typed-exits compatibility regression (not fixed)

    python3 v31-tests/verify_mapdiff_regression.py /path/to/Bind-V31

This tiny probe uses the existing published Bind.Std@9 package (no duplicate large fixture) and confirms the real old-default Modified/Added outcome versus exact optional typed-exit core E_IR at Bind.Std@9::map.diff. Reproduced failure is not a passing compatibility claim.
