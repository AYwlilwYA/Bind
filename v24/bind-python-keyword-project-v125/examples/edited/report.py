from bind_checked_py import i64, bind_signature
from scan import scan
from inventory import values_report, nested, backward, early, competing, snapshot, only_continue
@bind_signature
def report(kind: i64, size: i64, a: i64, b: i64, start: i64, stop: i64, limit: i64, gate: i64) -> i64:
    values: list[i64] = []
    if size == 1:
        values = [a]
    if size == 2:
        values = [a, b]
    if size == 3:
        values = [a, b, a]
    if size >= 4:
        values = [a, b, a, b]
    if kind == 0:
        return scan(start, stop, limit)
    if kind == 1:
        return values_report(values, limit)
    if kind == 2:
        return nested(values, start, stop, limit)
    if kind == 3:
        return backward(start, stop, limit)
    if kind == 4:
        return early(start, stop, limit)
    if kind == 5:
        return competing(start, stop, gate)
    if kind == 6:
        return snapshot(values, limit)
    return only_continue(values)
