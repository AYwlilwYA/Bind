from bind_checked_py import i64, bind_signature
from catalog import stock, flags
from ledger import lookup, last, strict, dynamic, assigned, nested, permitted
@bind_signature
def report(kind: i64, mode: i64, units: i64, rate: i64, position: i64, scale: i64, enabled: bool) -> i64:
    if kind == 0:
        return dynamic(mode, units, rate, position, scale)
    if kind == 1:
        return lookup(stock(mode, units, rate), position)
    if kind == 2:
        return last(stock(mode, units, rate))
    if kind == 3:
        return strict(stock(mode, units, rate), position)
    if kind == 4:
        return assigned(stock(mode, units, rate), position, scale)
    if kind == 5:
        return nested(stock(mode, units, rate), position)
    if permitted(flags(enabled),position,enabled):
        return 11
    return 7
