from bind_checked_py import i64, bind_add

def scan(start: i64, stop: i64, limit: i64) -> i64:
    total: i64 = 0
    for i in range(start, stop):
        if i < 0:
            continue
        if i >= limit:
            break
        total = bind_add(total, 1)
    else:
        total = bind_add(total, 10)
    return total
