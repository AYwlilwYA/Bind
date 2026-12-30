from bind_checked_py import i64, bind_add, bind_mul, bind_div

def values_report(values: list[i64], limit: i64) -> i64:
    total: i64 = 0
    for item in values:
        if item < 0:
            continue
        if item >= limit:
            break
        total = bind_add(total, item)
    else:
        total = bind_add(total, 10)
    return total

def nested(values: list[i64], start: i64, stop: i64, limit: i64) -> i64:
    total: i64 = 0
    for group in range(start, stop):
        if group < 0:
            continue
        if group >= limit:
            break
        for amount in values:
            if amount < 0:
                continue
            if amount >= limit:
                break
            total = bind_add(total, amount)
        else:
            total = bind_add(total, 3)
        total = bind_add(total, 1)
    else:
        total = bind_add(total, 20)
    return total

def backward(start: i64, stop: i64, limit: i64) -> i64:
    total: i64 = 0
    for item in range(start, stop, -1):
        if item > limit:
            continue
        if item < 0:
            break
        total = bind_add(total, 1)
    else:
        total = bind_add(total, 10)
    return total

def early(start: i64, stop: i64, limit: i64) -> i64:
    total: i64 = 0
    for item in range(start, stop):
        if item < limit:
            continue
        return item
    else:
        total = bind_add(total, 10)
    return total

def competing(start: i64, stop: i64, gate: i64) -> i64:
    total: i64 = 0
    for item in range(bind_add(start, 1), bind_div(stop, gate)):
        if item >= 0:
            break
        total = bind_add(total, 1)
    else:
        total = bind_add(total, 10)
    return total

def snapshot(values: list[i64], limit: i64) -> i64:
    current: list[i64] = values
    total: i64 = 0
    for item in current:
        current = [42]
        if item < 0:
            continue
        if item >= limit:
            break
        item = bind_add(item, 1)
        total = bind_add(total, item)
    else:
        total = bind_add(total, 10)
    return bind_add(total, len(current))

def only_continue(values: list[i64]) -> i64:
    total: i64 = 0
    for item in values:
        if item < 0:
            continue
        total = bind_add(total, item)
    else:
        total = bind_add(total, 10)
    return total
