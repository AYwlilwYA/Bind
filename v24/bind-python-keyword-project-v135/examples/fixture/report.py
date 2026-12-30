from bind_checked_py import i64, bind_signature
from rules import qualify, recover, choose, decide
@bind_signature
def report(mode: i64, a: i64, b: i64, d: i64, active: bool) -> i64:
    if mode == 0:
        return 1 if qualify(a, b, d, active) else 0
    if mode == 1:
        return 1 if recover(a, b, d, active) else 0
    if mode == 2:
        return choose(a, b, d, active)
    return decide(a, b, d, active)
