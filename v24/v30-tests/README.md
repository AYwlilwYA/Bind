# V30 source preview tests

All tests use local synthetic fixtures, explicit version/goal scope and temporary output directories; no historical private projects, cache keys, databases or generated ELF are shipped.

Source-only persistent collections:
~~~
./build-persistent-collections.sh /path/to/new-collections-build
python3 smoke_v30.py --collections-core /path/to/new-collections-build/build/bind-core
~~~
Optional `--old-map-core /path/to/new-map-build/build/bind-core` compares actual previous V31 source build results, checked IR and logical steps.

On separately verified exact V30 kit:
~~~
python3 v30-tests/verify_named_collections.py /path/to/Bind-V30
python3 v30-tests/verify_sparse_index.py /path/to/Bind-V30
python3 v30-tests/verify_cpp_roundtrip.py /path/to/Bind-V30
python3 v30-tests/goal-repair/verify.py /path/to/Bind-V30
~~~

Tests demonstrate actual pure collections VM/native, accepted Node edit and sparse index cold equivalence/corruption refusal, concrete real C++ edit/reimport/GCC UBSan output, and a synthetic finite goal repair with a brand-new ephemeral synthetic-only test key. The synthetic owner and approved fixture are not user business approval. Test never changes an existing real target or program. For actual historical benchmark and module-AOT experiments, use the corresponding matching installed kit; source preview does not include exact historical binaries or massive repeated fixtures.
