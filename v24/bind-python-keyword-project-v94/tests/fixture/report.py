from bind_checked_py import i64, bind_signature, bind_add, bind_mul
from catalog import stock, optional, status, sku
from ledger import total, count, lookup, exists, missing, flags

def optional_score(enabled: bool, units: i64) -> i64:
    score: i64 = 0
    for key in optional(enabled, units):
        # Deliberately order-sensitive key test. z is first even after update.
        if key == "z":
            score = bind_add(bind_mul(score, 10), 1)
        else:
            score = bind_add(bind_mul(score, 10), 2)
    return score

@bind_signature
def report(mode: i64, selector: i64, first: i64, second: i64, third: i64, rate: i64, enabled: bool) -> i64:
    if mode == 3:
        return optional_score(enabled, second)
    if mode == 4:
        return flags(status(enabled))
    if mode == 5:
        return total(optional(enabled, second))
    values: dict[str, i64] = stock(selector, first, second, third, rate)
    if mode == 0:
        return total(values)
    if mode == 1:
        return count(values)
    if mode == 2:
        return lookup(values, sku(2))
    key: str = sku(selector)
    if exists(values, key) and missing(values, "missing"):
        return lookup(values, key)
    return 0
