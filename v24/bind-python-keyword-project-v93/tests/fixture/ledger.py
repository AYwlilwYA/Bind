from bind_checked_py import i64, bind_add, bind_sub, bind_div, bind_get
from catalog import charge

def subtotal(quantities: list[i64], rate: i64) -> i64:
    total: i64 = 0
    for item in quantities:
        total = bind_add(total, charge(item, rate))
    return total

def liability(quantities: list[i64], divisor: i64) -> i64:
    total: i64 = 0
    for item in quantities:
        total = bind_add(total, bind_div(item, divisor))
    return total

def first(quantities: list[i64], index: i64) -> i64:
    return bind_get(quantities, index)

def count(quantities: list[i64]) -> i64:
    return len(quantities)

def flagged(flags: list[bool], amount: i64) -> i64:
    total: i64 = 0
    for flag in flags:
        if flag:
            total = bind_add(total, amount)
    return total
