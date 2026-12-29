from bind_checked_py import i64, bind_add, bind_mul

def quantities(units: i64, extra: i64, returns: i64) -> list[i64]:
    values: list[i64] = [units, extra, returns]
    return values

def optional(extra: i64, priority: bool) -> list[i64]:
    if priority:
        return [extra, bind_mul(extra, 2)]
    return []

def charge(units: i64, rate: i64) -> i64:
    return bind_mul(units, rate)
