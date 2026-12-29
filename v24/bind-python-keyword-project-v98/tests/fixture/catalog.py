from bind_checked_py import i64, bind_mul, bind_div
def stock(mode: i64, units: i64, rate: i64) -> list[i64]:
    if mode == 0:
        return []
    if mode == 1:
        return [bind_mul(units, rate)]
    return [bind_mul(units, rate), units, rate]
def flags(enabled: bool) -> list[bool]:
    return [enabled, False, True]
def index(position: i64, scale: i64) -> i64:
    return bind_div(position, scale)
