from bind_checked_py import i64, bind_mul, bind_div

def sku(mode: i64) -> str:
    if mode == 0:
        return "z"
    if mode == 1:
        return "a"
    if mode == 2:
        return "库存"
    if mode == 3:
        return ""
    return "z"

def stock(mode: i64, first: i64, second: i64, third: i64, rate: i64) -> dict[str, i64]:
    return {"z": bind_mul(first, rate), "a": second, sku(mode): bind_div(third, rate)}

def optional(enabled: bool, units: i64) -> dict[str, i64]:
    if enabled:
        return {"z": units, "a": units, "z": 0}
    return {}

def status(enabled: bool) -> dict[str, bool]:
    return {"z": enabled, "": False, "z": True}
