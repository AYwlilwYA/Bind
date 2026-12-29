# Bind.Maintenance.Review@2: independent change-cause witnesses
Version 2 retains all version 1 definitions and adds review.cause_matrix; version 1 remains independently installable.
Multi-source impact gives a nearest witness, but can hide other changed targets reachable from the same file. This function obtains the shortest explicit source paths for each selected changed seed in both revisions and builds before/after per-file cause maps. This lets reviewers route overlapping work and see a lost explicit relationship even when the file remains reachable from another change.
It accepts 1–16 explicit distinct changed seed paths, and refuses unchanged or duplicate paths. It uses the existing review.plan and review.walk, with no separate fallback implementation. The output has program and edge table pins per impact, depth-cut/unknown indicators, exact paths and per-file cause lists. A missing cause is not a proof of absent dependence; input graph completeness, macro/cfg and language semantics remain the producer's responsibility. It does not execute foreign source nor prove behavioral equivalence.
Run from the V24 public CLI directory (D = this component directory):
```
./bind run --package "$D/fixtures/CauseApp@1.json" --package-entry main --library-dir "$D/src" --library-lock "$D/fixtures/library.lock.json" --args-file "$D/fixtures/synthetic.json" --budget 2000000
```
The public synthetic example intentionally removes one of two explicit dependencies while leaving the consumer reachable. The old cause list is [a.mod,b.mod], the new list [b.mod]. Both individual witness sets are preserved; the consumer remains part of the combined impact scope. The observed synthetic result is supplied separately.
