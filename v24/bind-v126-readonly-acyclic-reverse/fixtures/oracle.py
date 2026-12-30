"""Independently authored proposed expected values, not actual execution."""
def expected(table,data,seed):
    assert len(table)==256 and len(data)<=4096 and 0<=seed<=0xffffffff
    if not data:
        return seed
    return (seed+table[data[0]]+table[data[-1]])&0xffffffff

def changed_xor_expected(table,data,seed):
    # Proposed future graph change of final addition only; explicitly separate
    # model before any actual edited result, no accepted policy.
    assert len(table)==256 and len(data)<=4096 and 0<=seed<=0xffffffff
    if not data:
        return seed
    return (((seed+table[data[0]])&0xffffffff)^table[data[-1]])&0xffffffff
