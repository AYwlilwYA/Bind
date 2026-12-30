from bind_checked_py import i64, bind_add, bind_sub, bind_div

def route(a: i64, b: i64, d: i64, reverse: bool) -> i64:
    left: i64 = a
    right: i64 = b
    if reverse:
        left, right = right, left
    left, right = bind_add(left, 1), bind_div(right, d)
    return bind_sub(left, right)

def roll(a: i64, b: i64, d: i64, reverse: bool) -> i64:
    left: i64 = a
    right: i64 = b
    _bindParallel1: i64 = 2
    i: i64 = 0
    while i < _bindParallel1:
        left, right = right, left
        i = bind_add(i, 1)
    if reverse:
        left, right = bind_div(left, d), bind_add(right, 1)
    return bind_sub(left, right)

def mixed(a: i64, b: i64, reverse: bool) -> i64:
    left: i64 = a
    right: i64 = b
    first: bool = reverse
    second: bool = not reverse
    left, first, right, second = right, second, left, first
    if first:
        return left
    if second:
        return right
    return 0
