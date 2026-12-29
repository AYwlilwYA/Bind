"""Shared integer-carrier SysV AMD64 physical placement; checked out/fuel
consume RDI/RSI. The remaining first four argument carriers use RDX/RCX/R8/R9;
later carriers occupy ordered caller stack slots. ABI unchanged for <=4.
"""
MAX_PORTS=16
def stack_bytes(n):
    return ((max(0,n-4)*8+15)//16)*16
def incoming(k):
    assert k>=4
    return 16+8*(k-4)
def prepare(c,h,b,byport,stk,load,mem,regload,u32):
    size=stack_bytes(b)
    if size:
        c.out('4881ec',u32(size))
        for port in range(4,b):
            load(stk(h-b+byport[port]))
            c.out('48898424',u32(8*(port-4))) # [rsp+d] = rax
    for port in range(min(b,4)):
        mem(regload[port],stk(h-b+byport[port]))
    return size
def release(c,size,u32):
    if size:c.out('4881c4',u32(size))
