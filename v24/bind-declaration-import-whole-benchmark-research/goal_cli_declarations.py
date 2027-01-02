"""G09 declaration-only AST sketch; NOT installed/implemented or speed-tested.
No imports of goal implementation modules. Keep original full parser for every
non-selected command, help, guard failure and exception in a future candidate.
Each function below is the original register AST with only its name changed.
Original implementation dispatch and all original prechecks must stay intact.
"""

from pathlib import Path

MODES = ('typed-match', 'branch', 'direct-parent-context')

def declare_standard_goal_wizard(subs):
    p = subs.add_parser('standard-goal-wizard', help='author independent goal draft with explicit values, branch cases and causal edges; no approval')
    p.add_argument('action', choices=('catalog', 'preview', 'draft', 'align', 'serve'))
    for k in ('workspace', 'pin', 'store'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--profile', choices=MODES, required=True)
    p.add_argument('--request', type=Path)
    p.add_argument('--request-sha256')
    p.add_argument('--output', type=Path)
    p.add_argument('--preview-sha256')
    p.add_argument('--allow-draft-save', action='store_true')
    p.add_argument('--origin-preview', type=Path)
    p.add_argument('--origin-preview-sha256')
    p.add_argument('--port', type=int, default=0)
    p.add_argument('--trace-limit', type=int, default=4096)

def declare_standard_ordinary_connection_goal_repair(subs):
    p = subs.add_parser('standard-ordinary-connection-goal-repair', help='ordinary GraphMove finite explicit consumer connection repair vs original independent typed goal; read only')
    for k in ('workspace', 'pin', 'request', 'output'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--request-sha256', required=True)
    p.add_argument('--trace-limit', type=int, default=4096)

def declare_standard_locked_local_branch_witness(subs):
    p = subs.add_parser('standard-locked-local-branch-witness', help='SMT bounded checked local scalar predicate + actual independently approved finite root witness catalog; no global reachability')
    for k in ('workspace', 'pin', 'request', 'output'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--request-sha256', required=True)
    p.add_argument('--trace-limit', type=int, default=16384)
    p.add_argument('--budget', type=int, default=4000000)
    p.add_argument('--solver-ms', type=int, default=250)

def declare_standard_locked_workflow_goal_repair(subs):
    p = subs.add_parser('standard-locked-workflow-goal-repair', help='finite explicitly allowed correction of isolated stable argument draft, complete actual workflow and original Gate; no publication')
    for k in ('workspace', 'pin', 'request', 'output'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--request-sha256', required=True)
    p.add_argument('--trace-limit', type=int, default=16384)
    p.add_argument('--budget', type=int, default=4000000)

def declare_standard_locked_structured_rule_witness(subs):
    p = subs.add_parser('standard-locked-structured-rule-witness', help='generate lex-min novel pure one-row CSV test proposal from explicit finite rules and exact checked local comparisons; never execute or approve generated inputs')
    for k in ('workspace', 'pin', 'request', 'rule', 'output'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--request-sha256', required=True)
    p.add_argument('--rule-sha256', required=True)
    p.add_argument('--max-queries', type=int, default=96)
    p.add_argument('--solver-ms', type=int, default=250)

def declare_standard_locked_auto_dual_guard(subs):
    p = subs.add_parser('standard-locked-auto-dual-guard', help='locate a narrow dual threshold draft from approved branch selectors/current IDs; verify original solver and Gate without publishing')
    for k in ('workspace', 'pin', 'request', 'draft', 'output'):
        p.add_argument('--' + k, type=Path, required=True)
    for k in ('request-sha256', 'draft-sha256'):
        p.add_argument('--' + k, required=True)
    p.add_argument('--trace-limit', type=int, default=16384)
    p.add_argument('--budget', type=int, default=4000000)
    p.add_argument('--solver-ms', type=int, default=250)
    p.add_argument('--max-queries', type=int, default=2)

def declare_standard_locked_current_guard_repair(subs):
    p = subs.add_parser('standard-locked-current-guard-repair', help='from currently accepted source and independently approved exact branch goals infer local guard repairs; no correct baseline or publication')
    for k in ('workspace', 'pin', 'request', 'output'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--request-sha256', required=True)
    p.add_argument('--trace-limit', type=int, default=16384)
    p.add_argument('--budget', type=int, default=4000000)
    p.add_argument('--solver-ms', type=int, default=250)
    p.add_argument('--max-queries', type=int, default=2)

def declare_standard_locked_local_guard_repair(subs):
    p = subs.add_parser('standard-locked-local-guard-repair', help='from currently accepted source and independently approved exact branch goals infer one to four local guard repairs; no correct baseline or publication')
    for k in ('workspace', 'pin', 'request', 'output'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--request-sha256', required=True)
    p.add_argument('--trace-limit', type=int, default=16384)
    p.add_argument('--budget', type=int, default=4000000)
    p.add_argument('--solver-ms', type=int, default=250)
    p.add_argument('--max-queries', type=int, default=2)

def declare_standard_locked_observed_connection_repair(subs):
    p = subs.add_parser('standard-locked-observed-connection-repair', help='from independently approved consumer port goals and a supplied bad draft derive bounded record connection family and observed alignment graph; no publish')
    for k in ('workspace', 'pin', 'request', 'draft', 'output'):
        p.add_argument('--' + k, type=Path, required=True)
    for k in ('request-sha256', 'draft-sha256'):
        p.add_argument('--' + k, required=True)
    p.add_argument('--trace-limit', type=int, default=16384)
    p.add_argument('--budget', type=int, default=4000000)

def declare_standard_multi_data_prefix_coverage(subs):
    p = subs.add_parser('standard-multi-data-prefix-coverage', help='bounded original approved concrete case catalogue; predict verified monomorphic first-call prefix, actual root and selected branch witnesses')
    for k in ('workspace', 'pin', 'output'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--max-case-count', type=int, default=9)
    p.add_argument('--max-static-steps', type=int, default=12000)
    p.add_argument('--trace-limit', type=int, default=16384)

def declare_standard_multi_data_generic_witness(subs):
    p = subs.add_parser('standard-multi-data-generic-witness', help='bounded whole-root prediction of selected original approved concrete cases using exact independently checked generic seeds, then actual source/IR control')
    for k in ('workspace', 'pin', 'output'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--case', action='append', required=True, help='original approved case ID (1..3 distinct)')
    p.add_argument('--max-static-steps', type=int, default=12000)
    p.add_argument('--trace-limit', type=int, default=16384)

def declare_standard_multi_data_generic_catalog(subs):
    p = subs.add_parser('standard-multi-data-generic-catalog', help='finite whole-root concrete catalogue prediction and budgeted representative actual source/IR verification')
    for k in ('workspace', 'pin', 'output'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--max-case-count', type=int, default=9)
    p.add_argument('--max-static-steps', type=int, default=12000)
    p.add_argument('--trace-limit', type=int, default=16384)

def declare_standard_multi_data_distinguishing_witness(subs):
    p = subs.add_parser('standard-multi-data-distinguishing-witness', help='predict a minimum new distinguishing original-approved input across two explicit detached same-type candidates, then actual check; no repair/commit')
    for k in ('workspace', 'pin', 'request', 'output'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--request-sha256', required=True)
    p.add_argument('--trace-limit', type=int, default=16384)
    p.add_argument('--max-actual-cases', type=int, default=2)

def declare_standard_multi_data_workflow_goal_alignment(subs):
    p = subs.add_parser('standard-multi-data-workflow-goal-alignment', help='actual independent approved finite return/activation order and closed typed input observations for concrete multi roots; no commit')
    for k in ('workspace', 'pin', 'request', 'output'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--request-sha256', required=True)
    p.add_argument('--trace-limit', type=int, default=16384)

def declare_standard_fixed_int_goal_review(subs):
    p = subs.add_parser('standard-fixed-int-goal-review', help='exact ordinary current independently approved fixed integer activation/return/order review; no commit')
    for k in ('workspace', 'pin', 'request', 'output'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--request-sha256', required=True)
    p.add_argument('--trace-limit', type=int, default=16384)

def declare_standard_nested_fixed_goal_review(subs):
    p = subs.add_parser('standard-nested-fixed-goal-review', help='bounded independent typed target inside opaque root; exact selected branches and actual whole-root result, no commit')
    for k in ('workspace', 'pin', 'request', 'output'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--request-sha256', required=True)
    p.add_argument('--trace-limit', type=int, default=4096)
    p.add_argument('--case-budget', type=int, default=6)

def declare_standard_multi_data_workflow_goal_repair(subs):
    p = subs.add_parser('standard-multi-data-workflow-goal-repair', help='finite detached discarded pure field goal diagnosis; no commit')
    for k in ('workspace', 'pin', 'request', 'output'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--request-sha256', required=True)
    p.add_argument('--trace-limit', type=int, default=16384)
    p.add_argument('--max-candidates', type=int, default=2)
    p.add_argument('--full-original-gate', action='store_true')

def declare_standard_graph_order_goal_repair(subs):
    p = subs.add_parser('standard-graph-order-goal-repair', help='bounded independently approved adjacent mandatory direct call order repair; no commit')
    for k in ('workspace', 'pin', 'request', 'output'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--request-sha256', required=True)
    p.add_argument('--trace-limit', type=int, default=16384)
    p.add_argument('--max-candidates', type=int, default=2)

def declare_standard_multi_connection_goal_repair(subs):
    p = subs.add_parser('standard-multi-connection-goal-repair', help='explicit finite typed consumer repair across all ordinary independently approved roots; read-only')
    for k in ('workspace', 'pin', 'request', 'output'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--request-sha256', required=True)
    p.add_argument('--trace-limit', type=int, default=4096)

def declare_standard_branch_coverage(subs):
    p = subs.add_parser('standard-branch-coverage', help='derive actual branch/match coverage and bounded new input witnesses; no new approval')
    for k in ('workspace', 'pin', 'request', 'output'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--goal-store', type=Path)
    p.add_argument('--goal-revision', type=int)
    p.add_argument('--goal-sha256')
    p.add_argument('--origin-preview', type=Path)
    p.add_argument('--origin-preview-sha256')
    p.add_argument('--repair-request', type=Path)
    p.add_argument('--repair-request-sha256')
    p.add_argument('--request-sha256', required=True)
    p.add_argument('--max-searches', type=int, default=8)
    p.add_argument('--max-states', type=int, default=30000)
    p.add_argument('--max-queries', type=int, default=64)
    p.add_argument('--solver-ms', type=int, default=250)
    p.add_argument('--loop-backedges', type=int, default=8)
    p.add_argument('--trace-limit', type=int, default=16384)

def declare_standard_multi_goal_workflow(subs):
    p = subs.add_parser('standard-multi-goal-workflow', help='per-entry independent goals, actual coverage and explicitly finite all-root repair draft')
    p.add_argument('action', choices=('catalog', 'preview', 'draft', 'analyze'))
    for k in ('workspace', 'pin', 'output'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--entry')
    p.add_argument('--store', type=Path)
    p.add_argument('--request', type=Path)
    p.add_argument('--request-sha256')
    p.add_argument('--preview-sha256')
    p.add_argument('--allow-draft-save', action='store_true')
    p.add_argument('--max-states', type=int, default=12000)
    p.add_argument('--solver-ms', type=int, default=150)
    p.add_argument('--loop-backedges', type=int, default=8)
    p.add_argument('--trace-limit', type=int, default=16384)
    p.add_argument('--max-witnesses', type=int, default=4)

def declare_standard_multi_threshold_goal_repair(subs):
    p = subs.add_parser('standard-multi-threshold-goal-repair', help='solve single explicit stable i64 threshold interval using independently approved multi-root branch targets; private draft only')
    for k in ('workspace', 'pin', 'request', 'output'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--request-sha256', required=True)
    p.add_argument('--trace-limit', type=int, default=4096)
    p.add_argument('--max-states', type=int, default=12000)
    p.add_argument('--solver-ms', type=int, default=250)
    p.add_argument('--loop-backedges', type=int, default=8)

def declare_standard_affected_goal_review(subs):
    p = subs.add_parser('standard-affected-goal-review', help='re-observe affected ordinary roots against independent approved branch targets; finite private repair draft only')
    for k in ('workspace', 'base-pin', 'pin', 'index-cache', 'output'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--goal', nargs=4, action='append', required=True, metavar=('ROOT', 'GOAL_STORE', 'REVISION', 'APPROVED_SHA256'), help='explicit independent approved root target, repeat; original policy arguments matched by exact input hash')
    p.add_argument('--trace-limit', type=int, default=16384)
    p.add_argument('--repair-node', help='stable existing text literal NodeID; finite explicitly supplied replacements only')
    p.add_argument('--candidate-text', action='append', default=[], help='one literal text candidate, repeat; no automatic application')

def declare_standard_goal_revision_review(subs):
    p = subs.add_parser('standard-goal-revision-review', help='review explicit old independent root goals against a newer accepted program; no approval migration')
    for k in ('workspace', 'old-pin', 'pin', 'request', 'output'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--request-sha256', required=True)
    p.add_argument('--trace-limit', type=int, default=16384)
    p.add_argument('--loop-backedges', type=int, default=32)

def declare_standard_role_goal_workflow(subs):
    p = subs.add_parser('standard-role-goal-workflow', help='exact role lowered retained decisions, independent branch goal and finite all-root Gate repair draft')
    p.add_argument('action', choices=('catalog', 'preview', 'draft', 'analyze'))
    for k in ('workspace', 'pin', 'output'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--entry')
    p.add_argument('--store', type=Path)
    p.add_argument('--request', type=Path)
    p.add_argument('--request-sha256')
    p.add_argument('--preview-sha256')
    p.add_argument('--allow-draft-save', action='store_true')
    p.add_argument('--trace-limit', type=int, default=16384)
    p.add_argument('--max-states', type=int, default=20000)
    p.add_argument('--max-queries', type=int, default=64)
    p.add_argument('--solver-ms', type=int, default=250)

def declare_standard_multi_goal_workbench(subs):
    p = subs.add_parser('standard-multi-goal-workbench', help='host-pinned visual per-root goal author and read-only actual observations')
    for k in ('workspace', 'pin', 'manifest', 'analysis-output'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--manifest-sha256', required=True)
    p.add_argument('--allow-draft-save', action='store_true')
    p.add_argument('--allow-repair-preview', action='store_true')
    p.add_argument('--allow-repair-commit', action='store_true')
    p.add_argument('--port', type=int, default=0)
    p.add_argument('--loop-backedges', type=int, default=32)
    p.add_argument('--trace-limit', type=int, default=16384)
    p.add_argument('--max-witnesses', type=int, default=2)

def declare_standard_link_boundary_workflow(subs):
    p = subs.add_parser('standard-link-boundary', help='read-only actual cross-module product boundary diagnosis')
    for k in ('workspace', 'pin', 'oracle', 'output'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--oracle-sha256', required=True)
    p.add_argument('--trace-limit', type=int, default=16384)

def declare_standard_atomic_goal_workflow(subs):
    p = subs.add_parser('standard-atomic-goal-workflow', help='finite checked-IR atomic prediction and actual independently approved candidate evidence; no commit')
    for n in ('workspace', 'pin', 'request', 'output'):
        p.add_argument('--' + n, type=Path, required=True)
    p.add_argument('--request-sha256', required=True)

def declare_standard_virtual_counterexample(subs):
    p = subs.add_parser('standard-virtual-counterexamples', help='read-only finite exact approved virtual case counterexample analysis; no publication')
    for k in ('workspace', 'pin', 'request', 'output'):
        p.add_argument('--' + k, type=Path, required=True)
    p.add_argument('--request-sha256', required=True)
