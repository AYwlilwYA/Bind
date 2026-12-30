from bind_checked_py import i64, bind_mul, bind_div
def observed(values: list[i64], gate: i64) -> list[i64]:
    check: i64 = bind_div(1, gate)
    return values
def worth(value: i64, threshold: i64, denominator: i64) -> bool:
    return value > threshold and bind_div(value, denominator) > 0
def score(value: i64, factor: i64) -> i64:
    return bind_mul(value, factor)
def stock(mode: i64, units: i64) -> list[i64]:
    if mode == 0:
        return []
    if mode == 1:
        return [units]
    return [units, 0, -2, 3]
def masks(active: bool) -> list[bool]:
    return [active, False, True]
