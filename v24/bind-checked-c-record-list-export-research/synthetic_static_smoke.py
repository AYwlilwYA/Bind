# synthetic_static_smoke.py (new own normalized instruction facts, not authenticated compiler output)
from pathlib import Path
import sys,types
if not sys.flags.isolated or sys.flags.optimize or not sys.dont_write_bytecode:raise SystemExit('use python3 -I -S -B')
# Trusted checked-out own wrapper source, loaded from its bytes (no pyc).
wp=Path(__file__).resolve().with_name('render_checked.py');w=types.ModuleType('synthetic_local_wrapper');w.__file__=str(wp)
exec(compile(wp.read_bytes(),str(wp),'exec',dont_inherit=True,optimize=0),w.__dict__)
mods={n:w.capture(wp.parent/n,1<<20)for n in w.MODULE_PINS}
Q,SP,E,V=w.source_modules(mods)
def need(x,m):
    if not x:raise ValueError(m)
I32={'kind':'int','bits':32,'signed':True}
REC={'record':{'a':I32,'b':I32}}
def make(field='a',wrong=False):
    code=[]
    def op(kind,a=0,b=0,**kw):
        code.append(dict(pc=len(code),op=kind,a=a,b=b,path='synthetic/'+str(len(code)),**kw))
    def lit(n):op('const_int',literal={'type':I32,'bits_hex':format(n,'08x')})
    # Private bool list capacity2, nonescaping local; exact get result is discarded by bind.
    op('const',literal=True);op('const',literal=False);op('list',2);op('bind',0)
    op('load',0);op('const',literal=0);op('prim',16,2,primitive='get');op('bind',1)
    # Private signed-i32 list capacity1; exact get value becomes second record field.
    lit(7);op('list',1);op('bind',2);op('load',2);op('const',literal=0);op('prim',16,2,primitive='get');op('bind',3)
    lit(3);op('load',3);op('record',2,literal=['a','b'])
    op('const',literal=field)
    if wrong:op('const',literal=False)
    else:lit(9)
    op('prim',34,3,primitive='put');op('end')
    f={'index':0,'id':'Synthetic::demo','code':code,'effect_mask':0,'exits':['value'],'locals':['p0','p1','p2','p3'],'may_pause':False,'ports':[],'requires_atomic':False,'returns':REC,'type_params':[]}
    return {'schema':5,'source_schema':1,'entry':0,'functions':[f],'imports':[],'constraints':[],'atomic_regions':[]}
x=make();s,p,e=Q.inspect_ir(x)
proof=E.prepare_private_scalar_lists(x,s,p)
need({tuple(r['type'][1]):r['capacity']for r in proof}=={('bool',):2,('int',32,True):1},'exact synthetic capacities')
# Static code generation only, not compiler-verified input or native execution.
c,m=E.render(x)
need('f_a = 'in c and 'f_b' in c and len(m['private_scalar_list_capacity_proof'])==2,'synthetic known field replacement')
for bad in (make(field='unknown'),make(wrong=True)):
    try:Q.inspect_ir(bad)
    except ValueError:pass
    else:raise ValueError('synthetic negative unexpectedly admitted')
# Type-correct returning list, yet new private capacity cannot enter a function signature.
z=make();f=z['functions'][0];f['locals']=[];f['returns']={'list':I32};f['code']=[{'pc':0,'op':'const_int','a':0,'b':0,'path':'synthetic/0','literal':{'type':I32,'bits_hex':'00000007'}},{'pc':1,'op':'list','a':1,'b':0,'path':'synthetic/1'},{'pc':2,'op':'end','a':0,'b':0,'path':'synthetic/2'}]
s,p,e=Q.inspect_ir(z)
try:E.prepare_private_scalar_lists(z,s,p)
except ValueError as exc:need(str(exc)=='only unnested private fixed-scalar list type','specific private capacity signature refusal')
else:raise ValueError('synthetic exposed private list unexpectedly admitted')
print('Synthetic static smoke only: one normalized positive, two typed-shape negatives, one type-correct private-capacity signature refusal. No original core, C compiler or runtime invoked.')