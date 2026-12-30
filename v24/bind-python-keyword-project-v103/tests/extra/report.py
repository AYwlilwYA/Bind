from bind_checked_py import i64, bind_add, bind_signature
from catalog import stock, masks
from ledger import sales, flags, summarize
@bind_signature
def report(kind: i64, mode: i64, units: i64, threshold: i64, factor: i64, denominator: i64, gate: i64, item: i64) -> i64:
    values: list[i64] = stock(mode, units)
    if kind == 0:
        selected: list[i64] = sales(values, threshold, factor, denominator, gate)
        return summarize(selected, item)
    if kind == 1:
        selected_flags: list[bool] = flags(masks(units > 0), threshold > 0)
        return len(selected_flags)
    same: list[i64] = [values for values in values if values > threshold]
    return bind_add(len(same), item)
