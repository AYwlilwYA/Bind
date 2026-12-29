# V32 authenticated persistent read-only derived graph index

Single new executable `graph_index.py` in **next CLI directory** next to bind, change_view.py, and V31 versioned query engine. Baseline actual V28 installation; no existing source, authority, Project, Gate/CAS, or historical profile files modified. No external service, no daemon, no second writable source or approval store. Cache is disposable local derived data.

## Usage

```sh
# Build actual pinned file source (optional --pin also verifies exact expected pin).
python graph_index.py build --source application.source.json --cache-dir /path/private-cache > build-receipt.json
# Save exact build-receipt.program as pin.json.
python graph_index.py query --cache-dir /path/private-cache --pin pin.json --request '{"relation":"context","select":"Exact.DefID","max_bytes":8192,"limit":10}'

# Real accepted workspace: explicit ProgramPin is mandatory; old pin additionally --historical.
python graph_index.py build --workspace project.json --pin old-pin.json --cache-dir /path/private-cache
# Commit through original Bind preview/Gate/CAS, not index. Then:
python graph_index.py build --workspace project.json --pin new-pin.json --base-pin old-pin.json --cache-dir /path/private-cache
python graph_index.py query --cache-dir /path/private-cache --pin new-pin.json --request '{"relation":"outgoing","select":"main","max_bytes":8192}'
```

Query supports self, incoming, outgoing, context. Continuations require exact pin + expected_index_context_sha256 and offset. Oversized row explicitly digest-stubbed, recover with larger cap/same offset and identity. Every result states cached exact historical/explicit pin, current head not checked. It is not a complete V31 context pack: no runtime reachability, original independent approvals, GoalStore, checked constraints, or authoritative source body expansion. For those continue to call original Bind CLI and authority. Returned route and, if actual node-edit-v1 registry exists, stable NodeID read request identify exact pinned original node; never infer NodeID. Use exact source/workspace ProgramPin, explicit historical flag where required.

## Integrity and concurrency

Private local cache root current-user 0700 (no final symlink), 32-byte local key 0600, per-exact-pin SQLite 0600. HMAC-SHA256 authenticates every canonical record against schema, exact canonical StoreID/revision/snapshot/source hash/schema, actual projection/reference/index/CLI code hashes, record kind, record ID and payload. Signed manifest contains complete DefID directory and coverage; every known owner/target has signed empty or nonempty postings, so missing record is corruption, NOT an empty edge set. Only requested signed records loaded; no full DB hash required. Cache directory must be trusted under same OS user (same-user arbitrary attacker with key can forge; not a remote cryptographic proof or protection from that user). Do not send/share the key or database. Corruption returns E_CACHE; wrong pin/engine returns E_CACHE_MISS, never silent fallback. Existing accepted snapshot validated through original Workspace.read exact pin, complete source/semantic scan initially. Key and completed image publish via atomic no-replace hard link; competing build cannot overwrite completed image; SQLite query is mode=ro/immutable. Keep cache on local filesystem supporting atomic hard links. Cache image can be disposed and rebuilt; no global automatic retention/eviction in this small step; each file limit 256MiB and payload 32MiB, source cap 32MiB, 4096 origins, 100k edges.

Adjacent accepted incremental build checks same StoreID, revision+1, parent snapshot SHA. It still verifies current full source and hashes all new definition cards. When same source schema/domain + complete old coverage, authenticate each old card/outgoing posting and only traverse new/changed definition bodies; regenerate inbound postings and current accepted stable-node anchors, write new immutable entire image. Domain/schema change or old unsupported coverage falls back explicitly to full scan. Dynamic invokes remain unknown. Unknown op/field produces unknown scan coverage, no fabricated negative edge assertion. Composed delegated profile currently refuses persistent index; use original composed context.

## Actual measured evidence (V28)

- Shipped Percent source: 91 defs, 150033 source canonical bytes, 76 explicit relations; actual full independent structural oracle agrees on every edge including fingerprint, locator, and order. Local selected context 7 rows reads 8 authenticated records / 6234 logical payload bytes; source reads 0, full semantic scans 0 on warm separate process. SQLite image 225280B.
- Actual Bind mother compiler source (existing canonical bundle, not a toy): 118 defs / 690641 canonical bytes / 779 edges, every row independently matches structural oracle. Local check.coordinate context 19 rows reads 15 authenticated records/15771 bytes; source reads 0, full scans 0. SQLite image 921600B.
- 12 alternating independent-process outgoing queries per source: original source query median 132.36 / 176.53 ms vs signed derived 67.31 / 67.48 ms, comparing actual same explicit rows (different outer metadata/scope, not full original policy context). Cached graph query does not import authority CLI or open source/workspace; verified query after private source test copy actually deleted. Counts are logical authenticated record payload bytes and instrumented source reads, not OS disk page, kernel I/O, memory or token billing. Manifest/graph reachability may still read many records; no O(1) search or global speed claim.
- Actual node-edit-v1 order workspace accepted revision1→2 through original preview and CAS. One new statement shifted 16 call paths, 16 stable NodeIDs + fingerprints unchanged, all 16 directly verified actual authoritative node read. Incremental index traversed 1/17 definitions, reused 16, 69 canonical authenticated payloads equal to independent cold full rebuild, old pinned cache unchanged. Original independent configured actual runtime still 116/46/121. Incremental ~168.45ms vs full ~154.65ms on this tiny graph: not faster (full source verification and fresh SQLite rewrite remain). Full current source read is still mandatory for a new accepted-pin index; acceleration is subsequent explicit cached pin queries.
- Corrupted or missing posting refused E_CACHE, different pin E_CACHE_MISS, missing DefID E_NOT_FOUND (signed directory), wrong page E_STALE, two concurrent builds produced exactly one new immutable image, one reuse; unsupported op/field and dynamic/unresolved source evidence retained. Source pin stale current build rejected. No cache key, database, or private source copy exported.

Evidence files contain real receipts from local projects and synthetic independent order fixture only. Test script uses explicit paths to frozen actual V28/V29 fixtures and creates disposable cache/DB directories. This executable can be placed alongside final next Bind CLI unchanged; code hash binds that final CLI at index creation, so no historical cache reuse under new engine bytes.

## Public source-preview note

The integrated public CLI includes this original implementation; historical component patch/receipt and exact runtime paths described above refer to the matching verified installed kit, not another mutable program or standalone source-preview bundle. See [V29 actual test entry points](../v29-tests/README.md) for small synthetic regression scripts. No historical caches, keys, large run logs, private program evidence, or compiled runtime objects are redistributed.
