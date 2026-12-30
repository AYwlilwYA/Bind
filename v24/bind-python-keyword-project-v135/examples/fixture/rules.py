from bind_checked_py import i64, bind_add, bind_div

def check(n: i64, d: i64) -> bool:
    return bind_div(n, d) > 0

def qualify(a: i64, b: i64, d: i64, active: bool) -> bool:
    return active and check(a, d) and check(b, d)

def recover(a: i64, b: i64, d: i64, active: bool) -> bool:
    return active or check(a, d) or check(b, d)

def choose(a: i64, b: i64, d: i64, active: bool) -> i64:
    return bind_add(a, 1) if active else bind_div(b, d)

def decide(a: i64, b: i64, d: i64, active: bool) -> i64:
    if active:
        return a if b > 0 else bind_div(a, d)
    return bind_add(b, 1) if a > 0 else bind_div(b, d)
