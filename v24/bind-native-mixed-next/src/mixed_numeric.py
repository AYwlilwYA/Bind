"""Existing typed32 encoder reused when both operands/target narrow.
Wide arithmetic uses the same operand encoder and existing checked policies.
No software execution or source-specific lowering.
"""
from mixed_admission import typename,bitliteral,need,INT_BIN,CMPS
from typed32 import emit_numeric as old_numeric
from x86_operands import X86,R,I,Mem

def emit(c,ins,types,stk,prefix):
    op=ins['op'];h=len(types)
    # Existing legacy Prim semantics project to the ordinary checked scalar
    # operator or eager Select; these are target operations, not rewritten IR.
    if op=='prim':
        k=ins['primitive']
        if k in ('and','or','not'):return False
        if k=='select':
            t=h-3;yes,done=c.gensym(),c.gensym()
            c.out('488b85',_d(stk(t)),'4885c0');c.cond('85',yes)
            c.out('488b85',_d(stk(t+2)));c.jmp(done);c.label(yes)
            c.out('488b85',_d(stk(t+1)));c.label(done);c.out('488985',_d(stk(t)));return True
        if k in CMPS and types[-1]=='bool':
            # bool equality/inequality only, strict carriers.
            c.out('488b85',_d(stk(h-2)),'483b85',_d(stk(h-1)),
                  '0f'+('94' if k=='eq' else '95')+'c0','0fb6c0','488985',_d(stk(h-2)));return True
        if k in INT_BIN:ins={'op':'int_binary','operator':k,'overflow':'checked'}
        elif k in CMPS:ins={'op':'int_compare','operator':k}
        else:return False
        op=ins['op']
    if op not in ('const_int','int_binary','bit_binary','bit_unary','shift','int_compare','cast_int'):return False
    if op=='const_int':wide=bitliteral(ins['literal'])[0]=='i64'
    elif op=='cast_int':wide=types[-1]=='i64' or typename(ins['to'])=='i64'
    elif op=='bit_unary':wide=types[-1]=='i64'
    else:wide=types[-2]=='i64'
    if not wide:return old_numeric(c,ins,types,stk,prefix,'amd64')
    x=X86(64);rax,rcx,rdx=R(0,64),R(1,64),R(2,64);eax,ecx=R(0),R(1);al,cl=R(0,8),R(1,8);base=R(5,64)
    def out(*xs):
        for a in xs:need(not a.fixups,'unexpected scalar fixup');c.out(a.data)
    def mem(k,bits=64):return Mem(bits,base,disp=stk(k))
    def load(k,r=rax):out(x.mov(r,mem(k,r.bits)))
    def store(k):out(x.mov(mem(k),rax))
    def fail(cc,name):c.cond(cc,prefix+name)
    if op=='const_int':
        out(x.mov(rax,I(bitliteral(ins['literal'])[1],64)));store(h);return True
    if op=='bit_unary':
        load(h-1);out(x.unary('not',rax));store(h-1);return True
    if op=='cast_int':
        src,dst=types[-1],typename(ins['to']);load(h-1)
        if dst=='i64':
            # All i32/u32 mathematical values fit in signed64. Sign extend
            # i32, zero extend u32, preserve the full i64 carrier.
            if src=='i32':out(x.extend(rax,eax,True))
            elif src=='u32':out(x.mov(eax,eax))
        else:
            need(src=='i64','cross-width conversion source')
            if ins['mode']=='checked':
                out(x.extend(rcx,eax,dst=='i32'),x.binary('cmp',rax,rcx));fail('85','overflow')
            # A 32-bit write clears the upper carrier bits.
            out(x.mov(eax,eax))
        store(h-1);return True
    k=h-2;name=ins['operator'];load(k)
    if op=='bit_binary':out(x.binary(name,rax,mem(h-1)))
    elif op=='shift':
        load(h-1,ecx);out(x.binary('cmp',ecx,I(63)));fail('87','bounds')
        out(x.shift({'shl':'shl','lshr':'shr','ashr':'sar'}[name],rax,cl,dynamic_count_checked=True))
    elif op=='int_compare':
        out(x.binary('cmp',rax,mem(h-1)),x.setcc(name if name in ('eq','ne') else 's'+name,al),x.extend(eax,al,False))
    elif op=='int_binary':
        checked=ins['overflow']=='checked'
        if name in ('add','sub'):
            out(x.binary(name,rax,mem(h-1)))
            if checked:fail('80','overflow')
        elif name=='mul':
            out(x.imul_low(rax,mem(h-1)))
            if checked:fail('80','overflow')
        else:
            load(h-1,rcx);out(x.binary('cmp',rcx,I(0,64)));fail('84','divzero')
            normal,done=c.gensym(),c.gensym()
            out(x.mov(rdx,I(1<<63,64)),x.binary('cmp',rax,rdx));c.cond('85',normal)
            out(x.binary('cmp',rcx,I(-1,64)));c.cond('85',normal)
            if name=='mod':out(x.mov(eax,I(0)));c.jmp(done)
            elif checked:c.jmp(prefix+'overflow')
            else:c.jmp(done)
            c.label(normal);out(x.accumulator_sign_extend(64),x.accumulator_div(rcx,signed=True,prechecked=True))
            if name=='mod':out(x.mov(rax,rdx))
            c.label(done)
    else:raise ValueError('unsupported mixed numeric operator')
    store(k);return True
def _d(i):
    return (i&0xffffffff).to_bytes(4,'little')
