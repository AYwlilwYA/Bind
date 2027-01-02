from bind_checked_py import i64, bind_signature, bind_mul, bind_div

@bind_signature
def charge(quantity: i64, unit: i64, divisor: i64) -> i64:
    return bind_div(bind_mul(quantity, unit), divisor)
