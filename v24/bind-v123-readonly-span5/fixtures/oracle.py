"""Independent authored model and proposed actual inputs, not adapter output."""
MASK=0xffffffff
def expected(table,data,seed):
    if len(table)!=256 or len(data)>4096 or not 0<=seed<=MASK:
        raise ValueError('outside declared caller contract')
    acc=seed
    for byte in data:
        acc=((acc*33)^table[(acc^byte)&255])&MASK
    return acc

def cases():
    # Valid object layouts expressed explicitly; native caller may reuse one
    # actual backing allocation with overlapping readonly spans.
    backing=bytes((i*73+19)&255 for i in range(4608))
    for shared in ('disjoint','same','subspan'):
        for n in (0,1,3,17,255,256,4096):
            for seed in (0,1,255,256,0xffffffff):
                if shared=='disjoint':
                    t=bytes((i*13+7)&255 for i in range(256));d=backing[:n]
                elif shared=='same':t=backing[:256];d=backing[:n]
                else:t=backing[:256];d=backing[37:37+n]
                yield {'shared_layout':shared,'table':list(t),'data':list(d),'seed':seed,'expected':expected(t,d,seed)}
