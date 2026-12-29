"""Draft C value conversion adapter, not a language evaluator or ABI authority.

Only emits existing exact typed operands / cast_int / compare / select nodes.
C ranks and underlying typedefs are target-pinned projection metadata.
Not integrated with the frozen C bridge; not actual Bind runtime evidence.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class CInteger:
    name: str
    rank: int
    bits: int
    signed: bool
    is_bool: bool = False

    def interval(self):
        if self.is_bool:
            return 0,1
        if self.signed:
            return -(1<<(self.bits-1)),(1<<(self.bits-1))-1
        return 0,(1<<self.bits)-1

    def descriptor(self):
        if self.is_bool:
            return {'kind':'bool'}
        return {'kind':'int','bits':self.bits,'signed':self.signed}

@dataclass(frozen=True)
class ABI:
    """Initial value-only ILP32/LP64 subsets; no pointer/storage ABI grant."""
    plain_char_signed: bool
    long_bits: int
    signed_narrowing: str # ABI-proved low_bits OR restricted defined_range_only
    typedefs: tuple[tuple[str,str], ...] = ()  # pinned compiler/header evidence

    def __post_init__(self):
        if type(self.plain_char_signed)is not bool or type(self.long_bits)is not int or self.long_bits not in (32,64):
            raise ValueError('explicit supported int32/char8 ILP32|LP64 value ABI')
        if self.signed_narrowing not in ('low_bits','defined_range_only'):
            raise ValueError('signed narrowing behavior must be pinned or restricted')
        names=[n for n,_ in self.typedefs]
        if len(set(names))!=len(names)or any(n in self.base_names() for n in names):
            raise ValueError('duplicate or reserved typedef')
        for name,underlying in self.typedefs:
            if not isinstance(name,str)or not name or underlying not in self.base_names():
                raise ValueError('typedef must explicitly name canonical ABI integer')

    def base_names(self):
        return ('_Bool','char','signed char','unsigned char','short','unsigned short',
                'int','unsigned int','long','unsigned long','long long','unsigned long long')

    def type(self,name):
        name=dict(self.typedefs).get(name,name)
        types={
          '_Bool':(0,1,False,True),
          'char':(1,8,self.plain_char_signed,False),
          'signed char':(1,8,True,False),
          'unsigned char':(1,8,False,False),
          'short':(2,16,True,False),
          'unsigned short':(2,16,False,False),
          'int':(3,32,True,False),
          'unsigned int':(3,32,False,False),
          'long':(4,self.long_bits,True,False),
          'unsigned long':(4,self.long_bits,False,False),
          'long long':(5,64,True,False),
          'unsigned long long':(5,64,False,False)}
        if name not in types:
            raise ValueError('unresolved C integer spelling/typedef')
        return CInteger(name,*types[name])

    def validate(self,t):
        if not isinstance(t,CInteger)or t!=self.type(t.name):
            raise ValueError('C type not derived from this pinned ABI')

def contains(outer,inner):
    lo,hi=outer.interval();a,b=inner.interval()
    return lo<=a and b<=hi

def promote(t,abi):
    abi.validate(t)
    if t.rank>=abi.type('int').rank:
        return t
    i=abi.type('int')
    return i if contains(i,t) else abi.type('unsigned int')

def usual(a,b,abi):
    a,b=promote(a,abi),promote(b,abi)
    if a.signed==b.signed:
        return a if a.rank>=b.rank else b
    s,u=(a,b)if a.signed else(b,a)
    if u.rank>=s.rank:
        return u
    if contains(s,u):
        return s
    return abi.type('unsigned '+s.name)

def literal(t,n):
    lo,hi=t.interval()
    if type(n)is not int or not lo<=n<=hi:
        raise ValueError('literal outside exact derived C value range')
    if t.is_bool:
        return {'op':'const','value':bool(n)}
    return {'op':'const_int','type':t.descriptor(),
            'bits_hex':format(n&((1<<t.bits)-1),f'0{t.bits//4}x')}

def convert(expr,source,target,abi):
    """C conversion projection; preserve type provenance outside execution."""
    abi.validate(source);abi.validate(target)
    note=None
    if source.descriptor()==target.descriptor():
        node=expr  # distinct rank/spelling retained in projection map
    elif target.is_bool:
        node={'op':'int_compare','operator':'ne','args':[expr,literal(source,0)]}
    elif source.is_bool:
        node={'op':'prim','name':'select','args':[expr,literal(target,1),literal(target,0)]}
    else:
        full=contains(target,source)
        if full:
            mode='checked'
        elif not target.signed or abi.signed_narrowing=='low_bits':
            mode='wrap'
        else:
            mode='checked';note={'kind':'defined_source_domain','target_interval':list(target.interval())}
        node={'op':'cast_int','to':target.descriptor(),'mode':mode,'value':expr}
    return {'value':node,'source_c_type':source.name,'target_c_type':target.name,
            'required_original_domain':note}
