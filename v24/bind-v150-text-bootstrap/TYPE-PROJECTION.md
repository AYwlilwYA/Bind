## Draft-only type shorthand (source candidate; no runtime yet)
The real locked exported signature already determines each parameter and return descriptor. Reuse it in an annotation instead of copying nested JSON:
```
use("Bind.Interval.I64@1::measure", "measure_intervals")
def main(items: Param("measure_intervals", "items"), subtotal: i64) -> Record(amount=i64, measure=Returns("measure_intervals")):
    return {"amount": nonnegative(subtotal=subtotal), "measure": measure_intervals(items=items)}
```
Only an already explicit exact local lock-resolved exported monomorphic single-return alias is accepted. Param names must match actual signature. Record is merely ordinary record type composition, no inference, execution, new language type, changed existing reader or persistent alias. Existing Type descriptors unchanged. Actual formation/check still determines whether graph/type is supported. The shorthand must derive the identical canonical graph and checked IR of the actual previously accepted long example (source6b16fb4e…); compare old and new plan receipt source/IR/lock/Policy before accepting the new example. Negative unknown alias, wrong port, nonexport/unlocked, generic and malformed Record. No hidden library upgrade, no authority migration.

Second independent audit: recursively validate exactly closed scalar i64/bool/text/unit and list/map/record/sum descriptors before projecting. Any/open symbolic/nominal/role/callable/fixed-int/unknown or excessive nesting reject shorthand, even inside containers. Existing explicit Type route unchanged. Fixed-int intentionally excluded until independent proof. No runtime during source-only stage.
