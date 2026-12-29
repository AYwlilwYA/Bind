# V29 reproducible synthetic smoke tests

All tests create new temporary workspaces/cache directories. No private projects, cache keys, generated ELF, or full run receipts are stored in Git.

## Build from the public source chain
~~~
./build-persistent-map.sh /path/to/new-persistent-build
python3 smoke_v29.py --persistent-core /path/to/new-persistent-build/build/bind-core
~~~
Optional `--old-unified-core /path/to/new-unified-build/build/bind-core` compares actual source VM values, logical steps, and checked IR against the independently rebuilt prior unified core. The new source build has its own digest, not the exact historical named profile.

## Complete separately installed V29 kit
~~~
python3 v29-tests/verify_named_profiles.py /path/to/Bind-V29
python3 v29-tests/index/verify.py /path/to/Bind-V29
python3 v29-tests/cpp/verify.py /path/to/Bind-V29
python3 v29-tests/bundle/verify.py /path/to/Bind-V29
python3 v29-tests/verify_extract.py /path/to/Bind-V29
~~~

Actual named profile tests verify old default unchanged, exact new VM/native equality and incompatible selections refusing. Index test builds, queries from separate process and deliberately tampers with a disposable authenticated cache, confirming wrong pin and corruption fail closed. C++ case checks actual compiler symbol, real typed port ID, -12 matching independent original GCC+UBSan, and invalid symbol does not publish. Bundle synthetic fixture is the independent small stock/orders/workflow example (not real approved user policy); checks owned migration, locked caller refusal and unchanged old approved row. Extract test uses the already published V28 synthetic order fixture; verifies all 147 old nodes, 10 moved, 7 new, and actual independent gate cases.

For exact runtime and full historical component proofs, use the matching verified kit. This preview does not redistribute the exact runtime objects or compiled core.
