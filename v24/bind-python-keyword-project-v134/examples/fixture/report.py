from bind_checked_py import i64, bind_signature
from pairs import route, roll, mixed

@bind_signature
def report(mode: i64, a: i64, b: i64, d: i64, reverse: bool) -> i64:
    if mode == 0:
        return route(a, b, d, reverse)
    if mode == 1:
        return roll(a, b, d, reverse)
    return mixed(a, b, reverse)
