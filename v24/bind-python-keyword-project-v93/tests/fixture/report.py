from bind_checked_py import i64, bind_add, bind_sub, bind_mul, bind_signature
from catalog import quantities, optional
from ledger import subtotal, liability, first, count, flagged

def extras(extra: i64, priority: bool, rate: i64) -> i64:
    total: i64 = 0
    for item in optional(extra, priority):
        extra_copy: i64 = bind_mul(item, rate)
        total = bind_add(total, extra_copy)
    return total

@bind_signature
def report(mode: i64, units: i64, extra: i64, returns: i64, rate: i64, index: i64, priority: bool) -> i64:
    items: list[i64] = quantities(units, extra, returns)
    if mode == 0:
        return bind_add(subtotal(items, rate), extras(extra, priority, rate))
    if mode == 1:
        return liability(items, rate)
    if mode == 2:
        return first(items, index)
    if mode == 3:
        return count(optional(extra, priority))
    flags: list[bool] = [priority, units > 0, returns < 0]
    return flagged(flags, extra)
