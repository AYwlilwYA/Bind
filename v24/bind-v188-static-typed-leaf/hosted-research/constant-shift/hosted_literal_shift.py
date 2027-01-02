"""Research candidate: admit only actual unsigned immediate shifts in existing bounded scan.
No formal or original adapter changes. The compiler, source and range proof are unchanged.
"""
import pathlib,sys,hashlib,types,json,subprocess
P=pathlib.Path
def load():
    original=P(__file__).resolve().parent.parent/'hosted_leaf.py'
    raw=original.read_bytes()
    if hashlib.sha256(raw).hexdigest()!='bdf84f709cfb7ae911e5a37ebb858ea60ce48335c057fb8f284514abdc39b726':
        raise ValueError('exact original hosted adapter differs')
    s=raw.decode()
    a="    loads=[];adds={};induction=None"
    b=a+";literal_shifts=[]"
    c="            need(op in('plus_expr','minus_expr','mult_expr','bit_and_expr','bit_ior_expr','bit_xor_expr') and M.isscalar(t)and not t[1],'arithmetic undefined-domain or unsupported operation outside bounded scan')"
    d="""            if op in ('lshift_expr','rshift_expr'):
                need(M.isscalar(t) and not t[1] and (f.scalar_type(y)==t or f.scalar_type(y) is None),'only actual unsigned result/operand shifts')
                need(re.fullmatch(r'[0-9]+',z) is not None and 0<=int(z)<t[0],'only literal unsigned shift count below actual width')
                literal_shifts.append({'operator':op,'width':t[0],'count':int(z)})
                continue
"""+c
    e="    return {'index_initial':0,'index_increment':1,'strict_less_than_length':True,'bounded_by_fixture_length':True,'one_loop':True,'readonly_loads':len(loads),'no_pointer_escape_calls_stores':True,'unsigned_arithmetic_only':True}"
    f=e+" | ({'literal_unsigned_shifts':literal_shifts} if literal_shifts else {})"
    for x,y in ((a,b),(c,d),(e,f)):
        if s.count(x)!=1:raise ValueError('exact original guard anchor differs')
        s=s.replace(x,y)
    m=types.ModuleType('hosted_literal_shift_candidate');m.__file__=str(original)
    exec(compile(s,str(original),'exec'),m.__dict__)
    return m
if __name__=='__main__':
    try:
        if len(sys.argv)!=6:raise ValueError('usage: KIT SOURCE ENTRY LIMIT NEW_EXTERNAL_OUT')
        load().run(P(sys.argv[1]),P(sys.argv[2]),sys.argv[3],int(sys.argv[4]),P(sys.argv[5]))
    except (ValueError,OSError,KeyError,TypeError,subprocess.TimeoutExpired) as e:
        print(json.dumps({'ok':False,'error':str(e),'published':False,'scope':'research literal shift admission only'},sort_keys=True));sys.exit(1)
