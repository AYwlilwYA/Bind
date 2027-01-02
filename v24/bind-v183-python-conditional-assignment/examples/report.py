from bind_checked_py import i64, bind_signature, bind_add, bind_sub
from rates import charge
from checks import eligible

@bind_signature
def bill(quantity: i64, unit: i64, divisor: i64, active: bool, check: bool,
         check_divisor: i64, fallback: i64, rebate: i64) -> i64:
    subtotal: i64 = charge(quantity, unit, divisor) if active else fallback
    eligible_now: bool = eligible(check, check_divisor) if active else False
    subtotal = bind_add(subtotal, 7) if eligible_now else bind_sub(subtotal, rebate)
    return subtotal
