"""Trusted small scalar adapter for executable Python projection.
Python itself has arbitrary-precision int and floor division. Explicit i64
annotations + these operations implement the existing Bind checked domain.
"""
import functools, inspect, typing
I64_MIN=-(1<<63); I64_MAX=(1<<63)-1
i64=int
class BindTrap(Exception):
 def __init__(self,code):super().__init__(code);self.code=code

def _integer(v):
 if type(v) is not int:raise BindTrap('E_TYPE')
 if not I64_MIN<=v<=I64_MAX:raise BindTrap('E_OVERFLOW')
 return v

def _typed(v,t):
 if t is int:return _integer(v)
 if t is bool and type(v) is bool:return v
 if t is str and type(v) is str:
  try:v.encode('utf-8')
  except UnicodeError:raise BindTrap('E_TYPE') from None
  return v
 if typing.get_origin(t) is dict:
  ts=typing.get_args(t)
  if len(ts)!=2 or ts[0] is not str or type(v) is not dict:raise BindTrap('E_TYPE')
  return {_typed(k,str):_typed(val,ts[1]) for k,val in v.items()}
 if typing.get_origin(t) is list:
  ts=typing.get_args(t)
  if len(ts)!=1 or ts[0] not in (int,bool,str) or type(v) is not list:raise BindTrap('E_TYPE')
  # Bind list is a value, not a Python mutable alias. Accepted operations
  # never mutate the caller's collection; detach checked boundary snapshots.
  if len(v)>=2_000_000:raise BindTrap('E_RESOURCE')
  return [_typed(x,ts[0]) for x in v]
 raise BindTrap('E_TYPE')

def bind_signature(fn):
 """Enforce scalar input/return at an actual Python call boundary."""
 sig=inspect.signature(fn)
 @functools.wraps(fn)
 def wrapped(*a,**kw):
  try:args=sig.bind(*a,**kw)
  except TypeError as e:raise BindTrap('E_PORT') from e
  for k,v in args.arguments.items():args.arguments[k]=_typed(v,sig.parameters[k].annotation)
  return _typed(fn(*args.args,**args.kwargs),sig.return_annotation)
 return wrapped

def bind_add(a,b):return _integer(_integer(a)+_integer(b))
def bind_sub(a,b):return _integer(_integer(a)-_integer(b))
def bind_mul(a,b):return _integer(_integer(a)*_integer(b))
def _trunc(a,b):
 a=_integer(a);b=_integer(b)
 if b==0:raise BindTrap('E_DIV_ZERO')
 q=abs(a)//abs(b)
 return -q if (a<0)!=(b<0) else q

def bind_div(a,b):return _integer(_trunc(a,b))
def bind_mod(a,b):
 q=_trunc(a,b);return _integer(a-q*b)


def bind_get(xs,index):
 # Explicit checked projection; Python's raw negative indexing differs.
 if type(xs) is dict:
  if type(index) is not str:raise BindTrap('E_TYPE')
  if index not in xs:raise BindTrap('E_BOUNDS')
  return xs[index]
 if type(xs) is not list:raise BindTrap('E_BOUNDS')
 try:i=_integer(index)
 except BindTrap:raise BindTrap('E_BOUNDS') from None
 if i<0 or i>=len(xs):raise BindTrap('E_BOUNDS')
 return xs[i]


def bind_map_has(xs,key):
 if type(xs) is not dict or type(key) is not str:raise BindTrap('E_TYPE')
 return key in xs

def bind_map_get(xs,key):
 return bind_get(xs,key)
