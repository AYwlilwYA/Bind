from bind_checked_py import i64, bind_add, bind_mul

def total(stock: dict[str, i64]) -> i64:
    result: i64 = 0
    for key in stock:
        result = bind_add(bind_mul(result, 10), stock[key])
    return result

def count(stock: dict[str, i64]) -> i64:
    return len(stock)

def lookup(stock: dict[str, i64], key: str) -> i64:
    return stock[key]

def exists(stock: dict[str, i64], key: str) -> bool:
    return key in stock

def missing(stock: dict[str, i64], key: str) -> bool:
    return key not in stock

def flags(status: dict[str, bool]) -> i64:
    result: i64 = 0
    for key in status:
        if status[key]:
            result = bind_add(result, 1)
    return result
