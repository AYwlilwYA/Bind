# Original Bind.Std@2 compatibility recovery

An actual backward-compatibility regression exists across core versions. No old library/app or default core was changed. Exact original InventoryReport program and lock, copied candidate public CLI and selected core pins generated the recorded receipts. Earlier 41cdf8 (generics), 5bf436 (canonical), and da6ad8 (V5 shared runtime) return the old inventory value. Earlier 58f467 (atomic), V15, V16, V17 and V24 default instead fail E_TYPE at the same fold_until final return path, despite successful check. The original 3976c... historical binary is not present in the restored V24; no claim of re-running that binary. The failing runtime is not just a malformed lock. This bisects a compatibility boundary, not a proved causal core instruction.

For existing Std@2 users, select the explicit known-compatible VM engine profile, not a silent downgrade or SDK patch. From the installed release root:
```sh
B=bind-public-cli-release-v24-next/bind # or the next integrated CLI directory
C=bind-native-v5-runtime-kit/shared/bind-core
H=da6ad8bf3ccb7d6b021fe4af7f005092600bc550bca74cf6526c373f26ceeb9a
K=bind-stdlib-collections-v2
$B run --package "$K/examples/InventoryReport@1.json" --package-entry report \
  --library-dir "$K/stdlib" --library-lock "$K/examples/collections.lock.json" \
  --core "$C" --core-sha256 "$H" --args-file "$K/examples/args.json"
```
The receipt is independently verified IR, result identical to the historical report, same ProgramPin and exact library evidence, 1541 steps. Explicit wrong engine pin is rejected. The new package-lock command also supports this explicit engine and generated the exact old lock bytes.

Independent FoldProbe exercises the preserved ordinary API: normal [2,3]=>5, empty=>0, [2,3,0,99]=>5 (later trap not run), [2,99]=>E_DIV_ZERO, wrong accumulator=>E_TYPE. Core checks source and independently loads serialized IR on those successful runs. V24 native compile on this old engine is explicitly E_ENGINE (not a matched native driver kit), creates no ELF. Do not interpret VM recovery as a native fix, universal compatibility, security hardening, or SDK closure/runtime fix. Existing default engine remains unchanged, no automatic selection or fallback.

Run the portable regression script after copying probe.py into a fresh scratch directory and setting BIND_CLI to the candidate CLI and BIND_BASE to the exact release root. It emits standalone synthetic test package and receipts. Std2-compat-profile.json documents exact files/pins and scope; it is not a new execution authority or lock format.
