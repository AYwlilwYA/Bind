from bind_checked_py import i64, bind_add, bind_get
from catalog import stock, flags, index
def lookup(values: list[i64], position: i64) -> i64:
    return values[position]
def last(values: list[i64]) -> i64:
    return values[-1]
def strict(values: list[i64], position: i64) -> i64:
    return bind_get(values, position)
def dynamic(mode: i64, units: i64, rate: i64, position: i64, scale: i64) -> i64:
    return stock(mode, units, rate)[index(position, scale)]
def assigned(values: list[i64], position: i64, scale: i64) -> i64:
    result: i64 = 1
    result = values[index(position, scale)]
    return result
def nested(values: list[i64], position: i64) -> i64:
    return bind_add(values[position], 2)
def permitted(values: list[bool], position: i64, enabled: bool) -> bool:
    return enabled and values[position]
