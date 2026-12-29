# Bind.Data.Immutable@1

The existing typed primitive already implements immutable replacement (not mutation).
For an inventory row with five fields, the direct object expression is:

    put(catalog, index, put(get(catalog, index), "stock", stock))

This is a human-readable expression illustration of the actual one nested object expression in fixtures/catalog-v2.json, not a second source language. No need to read all five fields or reconstruct a whole list in a loop. A Map keyed by a known sku can likewise use:

    put(catalog, sku, put(get(catalog, sku), "stock", stock))

These are data operations: existing independent application business policies still decide whether the supplied new stock value is legal.

The package defines list.replace_at<T>(list, index, value) and list.replace_at_block<T>(blocks, block, offset, value) (ordinary generic, same primitive and exact versioned lock). The second is useful when representing very large persistent logical collections by explicitly chosen blocks. A caller supplies actual block and offset; no inferred layout or new hidden runtime semantics. It replaces exactly one inner immutable list and the outer list; other blocks and records retain shared storage. No persistent tree implementation.

Run the ordinary package (D = this component directory, B = installed Bind CLI):
    "$B" run --package "$D/fixtures/InventoryImmutable@1.json" --package-entry library_update --library-dir "$D/src" --library-lock "$D/fixtures/library.lock.json" --args-file "$D/fixtures/args-10.json"

For exact static collection witnesses use installed V26 invariant core pin:
    --core RELEASE/bind-v26-invariant-join/bind-core-invariant-join-exact --core-sha256 6ae0b530a80da3f3430b6d68617c186e6ff4de1cef54ceb513ae597a8dda1515

With V27 exact native link kit, same package entry compiles via --emit shared-native-executable --target x86_64 --output NEW.elf; invoke NEW.elf --args-file args-10.json.

This five-field inventory is a synthetic reproduction of the described user pain point, not the user's original source. Before/after share the same UpdateCatalogStock DefID and port IDs/types/return type; use public query self to verify exact definition fingerprints. Existing operation-level identity remains relative to current source snapshot; not claiming generalized permanent NodeIDs across replacing a whole algorithm.

Results on actual V26 core: 46→10 operation nodes; flat standalone JSON 1766→591 bytes (original benchmark names old/new; same type declaration). For 1,000 rows old manual reconstruction 22,031 steps, direct nested put 10 steps, identical output. Three runs median ~133.9→14.1ms elapsed (process, input, and output included); exact V27 native ELF old/new 22,031→10 steps, same values and checked IR. Generic library uses 15 steps, checked ordinary/native equal. Old snapshots and unchanged row members preserved; wrong list index/type and changed stock type rejected. A keyed map missing old key raises E_BOUNDS rather than inventing a record.

Physical complexity: original per-row append repeatedly copies a vector and measures its values, roughly O(N²). Direct replacement copies N shallow Value slots and measures full logical value; time/auxiliary list storage O(N), not O(1) despite constant language instruction count. The five-field record copy is O(5) fixed. Map uses a copied std::map and measure, not O(log N) persistent update. Actual C++ harness linked the same verified runtime objects/headers: 1024 rows, 32×32 blocks, flat copied 1024 list slots vs blocked 64, 1023 unchanged records retain container identity in both, 31 unchanged block containers retain identity. The nested value measure still traverses the whole logical value with distinct objects; no claim of O(log N) physical CPU. This optional ordinary block abstraction improves allocation locality/sharing while keeping original immutable APIs.
