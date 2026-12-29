# Automatic explicit threshold inference across ordinary exported roots
Existing ordinary multi-root branch repair accepts explicitly enumerated
literal edits. This new outer workflow infers a single exact threshold value
from independently approved branch observations (not old return values).

    bind standard-multi-threshold-goal-repair --workspace WORKSPACE
      --pin CURRENT_PIN --request REQUEST --request-sha256 RAW_SHA
      --output NEW_PRIVATE_DIR

Request schema `bind.standard-multi-threshold-goal-repair-v1` fields:
`node_id`, `old_node_sha` exact existing stable i64 RHS literal, explicit
`family:{kind:"i64_rhs_threshold",min:...,max:...}` (bounded signed i64;
the full range comprises 18,446,744,073,709,551,616 possibilities), and
`goals:[{id,store,revision,approved_sha256,args}...]`. One independent current
GoalStore per observed root; exact complete input cases for each supplied
GoalStore; every supplied input must be in the original independently
approved numeric Gate. Goal documents must explicitly select the existing
ordinary branch/result endpoint in the exact checked catalog. All original
roots require independent goal evidence for a proposal. Unsupported role,
external/concurrent effect, dynamic, loop-driven or arbitrary expression
mutation is not admitted by this initial exact family.

Only a first-frame static checked i64 formal load, the selected literal,
ge/gt/le/lt and activate-once branch is admitted, with that unique literal
located by stable NodeID/old hash. Each linked root's checked shape is
independently verified; only an actual complete first and sole activation
with the exact selected predicate and actual formal input yields a necessary
constraint. The first exposure to that literal cannot influence its own
earlier input under this pure exact family. Actual callsite, context, PortID,
branch PC and executed argument are independently retained; root inputs need
not equal the helper input (ordinary callers compute it). Explicit independent
expected branch gives a mathematical interval constraint, not a guessed
business rule. Exact interval intersection and existing SMT SAT/excluded-model
UNSAT must independently agree on a unique value. Multiple necessary models
remain UNKNOWN (they are not all claimed valid), empty domain is UNKNOWN/no
repair in the family, incomplete/missing goal evidence cannot select.

All root source/IR predictions are frozen before goal observation; candidate
original Project plan is checked before new predictions and original Gate
executed only after candidate predictions are frozen. Complete original
all-root Gate, exact actual fixed/observer source+IR and all explicit approved
root case observations must then independently agree; unchanged stable input,
branch endpoints and identity registry are verified. No new underlying rule,
automatic approval, publication or global proof.

## Actual V76-isolated proof
Fresh 4-package synthetic fee-routing project, 3 original exported root
numeric Gate8; independent synthetic owner fixes 3 strong independent goal
documents / 6 inputs before running source (and separate weaker alternative
checkout target). Checkout subtotal109 rebate10 supplies actual effective
net99 to Rates.classify (must be false); Renewal amount91 credit9 supplies
net100 (must be true). Old threshold101 yields wrong Renewal priority branch
although actual fee102 matches numeric approval. Bound from Checkout gives
T>=100, Renewal T<=100. Full signed i64 domain -> [100,100], two actual SMT
queries, excluded alternative UNSAT. Automatic exact N17 -> 100 draft passes
all 8 original Gate cases and all 3 independent root goals; actual output
unchanged. Third Estimate root is independent result-only observed, not
affected by the helper threshold. No candidate was published/approved.
Original source, policy, accepted revision1/empty history, and all original
synthetic GoalStores remain unchanged. Alternate weaker independent checkout
target yields [90,100], second model SAT and UNKNOWN. Missing root UNKNOWN;
min101 excludes needed value and SMT UNSAT/no solution within family; actual
trace limit1 UNKNOWN; incorrect approved SHA and independently approved absent
checked locator E_STALE. These are actual fixed/observer source and separately
checked IR/trace predictions, not a native or rendered-browser claim.
Only generic product source and documentation are distributable; private
GoalStores, raw original DB, independent approval/evidence remain private.
