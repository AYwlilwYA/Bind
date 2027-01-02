from bind_checked_py import i64, bind_signature, bind_div

@bind_signature
def eligible(check: bool, divisor: i64) -> bool:
    return bind_div(10, divisor) > 0 if check else False
