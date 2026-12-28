# BindC static C + immutable version evidence

Private synchronized source snapshot bindc-v1-test-nv1fi9c9, manifest copied here.
Built C separately: cc -std=c11 -O1 -Iinclude -c src/c_provider.c -o c_provider.o.
Linked actual C object + C++20 -O1 frontend/VM/scheduler/FFI/heap/versions/digest/value ops, no Python runtime and no dynamic symbol signature casting. test_bindc_versions ELF SHA256 1a2800f19c37c29e7a505ae3b910778db8170d27f1cfba810cc33155895924c9; C object SHA256 f7e9531db584c0f67135babff166078770df807c164312c59c92da2aa469293c.

- Same examples/bindc_demo.json: native VM and scheduler actual C numeric/Pair struct/byte buffer/opaque resource calls exact result. Actual allocation count returns zero after explicit release and after unreachable handle GC.
- Negative: no grant, fabricated resume value, wrong ABI/manifest layout, wrong typed import signature, limited operation grants, signed overflow, bytes element outside 0..255 and >65536 bound, wrong struct bool, foreign registry/forged handle, closed/stale handle, C adapter oversized output metadata. All rejected by native paths.
- Separate actual native lower negative wraps first C operation in atomic; E_ATOMIC. Root build's test_bindc_versions.cpp includes this check.
- Native SHA known empty/abc; immutable version graph+overlay tamper rejected, import dependency version changes with same types rejected, old memory revision collected. Native process A writes full revision2 snapshot containing actual add=43. Independent process B restores and executes actual sum43, null unbind leads new revision3 executing sum42. Independent Python hashlib over the exact exported sorted canonical bytes agrees on both content and transport SHA-256 (only test oracle, not native execution).

No external calls beyond trusted local C capability provider, no arbitrary C pointer casting/dynamic library loading, no auto-grant on restore, no universal ABI/sandbox/transparent live layout migration claim.
