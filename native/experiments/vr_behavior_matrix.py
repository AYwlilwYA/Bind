"""Generate the 95-item frozen Python VR->native behavior mapping.

A row is a traceability mapping, not a passed test count. Native evidence
is C++/native CLI/ELF tests; Python orchestration does not execute semantics.
E = directly mapped behavior; I = native invariant verified with different interface; G = actual feature or exact fixture gap.
"""
import ast
import csv
from pathlib import Path
import os
ROOT=Path(__file__).resolve().parents[1]
REF=Path(os.environ.get("BIND_VR_REFERENCE",str(ROOT.parent/"bind-vr-frozen-1241")))
# In each frozen file, rows follow source definition order.
M={
"test_checker.py":[
("E","test_frontend:ports_and_dense_translation,missing_duplicate_wrong_stable_port; test_vm:primitive_tests"),
("E","test_frontend:lexical_binding_and_finite_paths; test_vm:closure_and_resource_tests"),
("E","test_frontend:lexical_binding_and_finite_paths"),
("E","test_frontend:lexical_binding_and_finite_paths; test_cli_differential:legacy_scan"),
("E","test_frontend:generic_inference_and_strict_types; test_cli_differential:dynamic_collection"),
("E","test_frontend:generic_inference_and_strict_types; test_vm:generic_tests"),
("E","test_frontend:capture_cells_and_remaining_ports,dynamic_closure_signature_boundary"),
("E","test_frontend:atomic_transitive_gate; test_async_aot:shared_cross_cell_atomic_rollback_and_commit"),
("E","test_frontend:atomic_transitive_gate; test_v1_semantics:imports_cannot_self_authorize_or_bypass_retry_safety"),
("I","test_frontend:strict_json_transport,missing_duplicate_wrong_stable_port; native closed primitive registry + typed imports, not arbitrary Python registry"),
("E","test_frontend:async_slot_lowering; test_scheduler:group_tests"),
("E","test_frontend:atomic_transitive_gate; test_vm:atomic_checkpoint_tests"),
("E","test_frontend:bounded_type_expansion,dynamic_generic_ref_not_any; test_vm:signature_resource_test"),
("E","test_vm:closure_and_resource_tests (alias DAG rejected before expansion)"),
("E","test_frontend:200_key_permutations; native durability 200 key permutations")],
"test_composite_oracle.py":[
("E","test_scheduler_cli:same_graph_dynamic_append_and_atomic_results; native-composite waves"),
("E","experiments/native_composite.py 10000, exact VersionStore snapshot handoff, real native OS worker/SQLite subprocess fault+SIGKILL")],
"test_concurrency.py":[
("E","test_vr_parity:counters 10000 for 1/2/4/8 real OS threads"),
("E","test_scheduler:thread_tests; native-composite per-row receipts and cancellation"),
("E","test_vr_parity:cell_overlap (two actual disjoint tx with common read)"),
("E","test_vr_parity:dynamic_access_set 600 transfer+600 observer native workers, exact dynamic sets and sum2000, untouched version0"),
("E","test_vr_parity:cell_overlap detached list snapshot; test_cli_differential:dynamic_collection"),
("E","test_nested_transactions:original_nested,nested_conflict,cancellation_and_deadline,parallel_savepoints; SDK nested savepoints/other-store reentry reject; lexical language nested atomic explicitly rejected, same old VR language rule"),
("E","test_scheduler:group_tests,thread_tests; native-composite conflict retry counts"),
("E","test_vr_parity:counters deterministic lost-update negative 2 concurrent loads ->1"),
("E","native-composite --scales 0/1/100; test_scheduler:dynamic_group"),
("E","test_scheduler:dynamic_group,thread_tests post-seal producer; native-composite two registered producers"),
("E","test_vr_parity:dynamic_group_and_deep_cancel real bounded reentrant producer and external admission E_BACKPRESSURE, queued job still returns1"),
("E","test_nested_transactions:timed_join actual host deadline/nonterminal then cancel/join, producers remain valid and 100 boundary races; test_vr_parity terminal isolation")],
"test_durability.py":[], # exact names in test_native_durability.py
"test_engine.py":[
("E","test_vm:primitive_tests; test_cli_differential:legacy_scan explicit reasons"),
("E","test_frontend:lexical_binding_and_finite_paths,short_circuit_and_evaluation_order; test_vm:closure_and_resource_tests"),
("E","test_scheduler:event_tests; test_async_aot:wait_timeout_priority_emit_and_trap"),
("E","test_scheduler:event_tests,expiry_resource_regressions; native durability TTL tests"),
("E","test_event_bridge:builtin_tests,typed_sdk_tests,cancellation_deadline_tests; test_v11_tooling:real_callback_cli; test_aot_v11:actual_c_callback_native_resumption; real C callback21/time4 and typed invalid/identity/cancel negatives, no arbitrary pointers"),
("E","test_scheduler:dynamic_group; native-composite late post-seal producers"),
("E","test_vr_parity:dynamic_group_and_deep_cancel direct zero/mixed E_DIV_ZERO,cancelled,5 success/capacity E_BACKPRESSURE"),
("E","test_scheduler:group_tests,thread_tests; test_async_aot:shared_cross_cell_atomic_rollback_and_commit"),
("E","test_vm:primitive_tests,dynamic_signature_tests; test_bindc_versions:ffi_test"),
("E","test_vr_parity:dynamic_group_and_deep_cancel actual depth2000 root, peak>1000, cancellation and independent root/GC"),
("E","test_vm:closure_and_resource_tests,signature_resource_test; test_scheduler:expiry_resource_regressions"),
("I","test_vr_parity:foreign_failure_and_detachment real trusted C status failure, invalid return and deliberate C++ adapter exception become terminal E_FFI_CALL/E_FFI_ABI/E_HOST, no active context"),
("E","test_scheduler:expiry_resource_regressions; native durability expired_context_cannot_initiate_new_effect_even_if_graph_mutated")],
"test_engine_concurrency.py":[
("E","test_scheduler:thread_tests; test_async_aot:shared_cross_cell_atomic_rollback_and_commit"),
("E","test_scheduler_differential:original_composite_wave; native-composite --scales 0/1/100/10000/100000"),
("E","test_vr_parity:counters 10000 on 1/2/4/8 actual native graph workers"),
("E","test_scheduler:thread_tests; native-composite exact comp/cancel count")],
"test_engine_heap_versions.py":[
("I","test_vr_parity:foreign_failure_and_detachment actual trusted adapter mutates private marshaled bytes, immutable original unchanged; arbitrary Python record/list callbacks absent by design"),
("E","test_heap_versions:native_versions; native-composite hot scheduler 5000+5000 sum15000"),
("E","test_heap_versions:native_closure self-callback retained v1 through v2 root"),
("E","test_vr_parity:dynamic_group_and_deep_cancel actual live nested descendant cancel affects parent only, independent root7 survives, heap0"),
("E","test_vr_parity:sibling_closure_gc exact shared cell reader retained, writer swept, reader20 then heap0"),
("E","test_vr_parity:migration_and_cas ordinary checked adapter, incompatible reject, explicit approval, old/new results"),
("E","test_v1_tooling:exact_snapshot_reopen_bind_unbind_and_tamper_reject; test_cli_differential:traps")],
"test_heap_versioning.py":[
("E","test_heap_versions:values,native_versions"),
("I","test_heap_versions:heap_gc; derived immutable value edges and transactional failed-write negative, no independent explicit edge authority"),
("E","test_heap_versions:heap_gc two/three cycles with rooted negative"),
("E","test_heap_versions:native_closure"),
("E","test_heap_versions:native_closure,heap_gc; native-composite heap/version sweeps"),
("E","test_heap_versions:heap_gc foreign refs fail before sweep"),
("E","test_heap_versions:heap_gc 20000/20000"),
("E","test_heap_versions:native_versions; test_v1_tooling:exact_snapshot_reopen_bind_unbind_and_tamper_reject"),
("I","test_vr_parity:migration_and_cas real new definition19 and null removal restores full graph; unknown top-level implicit map rejected by checked schema"),
("E","test_heap_versions:native_versions; test_vr_parity:migration_and_cas"),
("E","test_bindc_versions:version_test and native durability version_export; test_v1_tooling snapshot tamper"),
("E","test_validators:basic,timeout_cancel,reentry_and_cas,inventory; test_v11_tooling:protected_snapshot_business_gate_and_cross_process_restore; trusted immutable candidate callback rejection/throw/timeouts/CAS and independent finite business oracle"),
("E","test_vr_parity:migration_and_cas competing real threads")],
"test_legacy_payments.py":[
("E","test_native_durability:old_v2_timing_oracle_and_independent_balance"),
("E","test_native_durability:old_noncooperative_lease_is_quarantined_not_falsely_released,isolated_stuck_lease_terminates_real_child_and_waits_for_ack"),
("E","test_native_durability:interleaved_roots_keep_original_receipt_identity"),
("E","test_native_durability:only_json_mutations_change_limit_late_priority_and_backoff,negative_control_operation_key_dedup_disabled")],
"test_legacy_tooling.py":[
("E","test_v1_tooling:exact_snapshot_reopen_bind_unbind_and_tamper_reject; test_frontend:ports_and_dense_translation (actual CLI map alias)"),
("E","test_cli_differential:dynamic_collection_and_generic_library_through_reference"),
("E","test_v11_legacy:closure_chain exact unchanged frozen LegacyUnified source SHA; two Make, shared capture16->26, independent106, 40 native dispatch concurrent roots, actual cancel + independent310, retained20, deep50005020/10001 and heap0"),
("E","test_v11_legacy:scan_chain unchanged Scan4 cases, original1000-item native20 cutoff and real source-equivalent native18/Python20 trace, both actual cancel, independent root found, exact source edit old error/new handler, GC0"),
("E","test_v1_tooling:legacy_key_order_and_bad_connections"),
("E","test_v1_tooling:legacy_key_order_and_bad_connections")]}
def testnames(path):
     t=ast.parse(path.read_text())
     return [n.name for n in ast.walk(t) if isinstance(n,ast.FunctionDef) and n.name.startswith("test_")]
def main():
    rows=[]
    for file,entries in M.items():
        names=testnames(REF/"tests"/file)
        if file=="test_durability.py":
            actual=set(testnames(ROOT/"tests/test_native_durability.py"))
            assert set(names)<=actual
            entries=[("E","test_native_durability:"+n) for n in names]
        assert len(names)==len(entries),(file,len(names),len(entries))
        for name,(status,evidence) in zip(names,entries):
            rows.append((file,name,status,evidence))
    assert len(rows)==95,len(rows)
    p=ROOT/"VR95-MATRIX.csv"
    with p.open("w",newline="") as file:
        out=csv.writer(file);out.writerow(["frozen_reference_file","frozen_reference_case","mapping_scope","native_evidence"]);out.writerows(rows)
    from collections import Counter
    print(len(rows),Counter(r[2] for r in rows))
if __name__=="__main__":main()
