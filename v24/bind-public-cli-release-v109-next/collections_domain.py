"""Opt-in bounded abstract collection transfers for the existing Bind Analyzer.

A private, digest-verified instance of the original abstract module preserves
old callers. This extends normal-return overapproximation; it is NOT a source
checker, VM, compiler, whole-program totality/resource proof or approval.
The schema1 profile deliberately excludes distinct Map/Sum/host semantics.
"""
from __future__ import annotations
import hashlib,importlib.util,sys
from pathlib import Path

SCHEMA='bind.abstract-collections-v1'
BASE_SHA='0ac9697a93b48176293c3efafb823d12d3f759025a8b56427890ec72f85d9b58'
COMPOSITION_SHA='ada135cd52d2bbbbdbd925167f603952b65cf4754479ed38ae11235a712cc6ab'

def rawsha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(base_path):
    base_path=Path(base_path).resolve();composition=base_path.parent/'composition.py'
    if rawsha(base_path)!=BASE_SHA or rawsha(composition)!=COMPOSITION_SHA:
        raise ValueError('pinned base collection abstract evaluator changed')
    # One exact copied module instance; original imports/old engine are untouched.
    # composition is existing pure comparison-domain dependency, not a second checker.
    sys.path.insert(0,str(base_path.parent))
    try:
        import composition as comp
        if Path(comp.__file__).resolve()!=composition or rawsha(comp.__file__)!=COMPOSITION_SHA:
            raise ValueError('wrong actual comparison domain module')
        name='_bind_abstract_collections_v1_base'
        spec=importlib.util.spec_from_file_location(name,base_path)
        ab=importlib.util.module_from_spec(spec);sys.modules[name]=ab;spec.loader.exec_module(ab)
    finally:sys.path.pop(0)
    orig_prim=ab.primitive;orig_cmp=ab.cmp
    metrics={'transfers':{},'unknown_transfers':{}}
    def track(table,n):table[n]=table.get(n,0)+1
    def fallback(n,args,traps):
        try:return orig_prim(n,args,traps)
        except NotImplementedError:
            track(metrics['unknown_transfers'],n);raise
    def both_or(mask,unknown=False):
        return ab.boolean(mask,unknown)
    def eqmask(a,b,depth=0):
        # Structural equality may safely prove false from disjoint exact
        # collection shape even if payload types remain unknown. Correlation
        # is NOT invented across independently abstract elements.
        if depth>ab.DEPTH:return ab.BOTH
        a,b=ab.plain(a),ab.plain(b)
        if a.kind=='record' and b.kind=='record':
            x,y=dict(a.data),dict(b.data)
            if x.keys()!=y.keys():return ab.F
            masks=[eqmask(x[k],y[k],depth+1)for k in x]
        elif a.kind=='list' and b.kind=='list':
            al,ah,ai,_=a.data;bl,bh,bi,_=b.data
            if ah<bl or bh<al:return ab.F
            if ah==bh==0:return ab.T
            if ai is None or bi is None or al!=ah or bl!=bh or al!=bl or len(ai)!=len(bi):return ab.BOTH
            masks=[eqmask(x,y,depth+1)for x,y in zip(ai,bi)]
        else:
            return orig_cmp('eq',a,b).data
        if any(m==ab.F for m in masks):return ab.F
        return ab.T if all(m==ab.T for m in masks)else ab.BOTH
    def compare(op,a,b):
        if op in ('eq','ne') and a.kind==b.kind and a.kind in ('record','list'):
            track(metrics['transfers'],'collection_'+op)
            # Same exact local identity retains original equality meaning.
            if a.origin is not None and a.origin==b.origin:return orig_cmp(op,a,b)
            m=eqmask(a,b)
            return ab.boolean(m if op=='eq'else ab.BOTH^m,
                              (a.unknown or b.unknown or m==ab.BOTH))
        return orig_cmp(op,a,b)
    def definite_wrong(v,kind):return v.kind not in (kind,'any')
    def uncertain_or_type(traps,wrong):
        traps.add(('E_TYPE','certain'if wrong else 'possible'))
        return None if wrong else ab.ANY
    def keyset(a,b,traps):
        if a.kind=='record' and b.kind=='text':return dict(a.data),b.data
        wrong=definite_wrong(a,'record')or definite_wrong(b,'text')
        traps.add(('E_TYPE','certain'if wrong else 'possible'))
        return None,None
    def text_scalar(v):
        if ab.signed_type(v):
            lo,hi=v.data[2:]
            if hi-lo<=7:return ab.text([str(i)for i in range(lo,hi+1)],v.unknown)
            return ab.text(unknown=v.unknown)
        return None
    def primitive(n,args,traps):
        if n not in ('has','keys','put','drop_key','i64_text','join_text','remove','slice','text_bytes','bytes_text'):
            return fallback(n,args,traps)
        track(metrics['transfers'],n)
        if n=='has':
            a,b=args;x,keys=keyset(a,b,traps)
            if x is None:
                return None if definite_wrong(a,'record')or definite_wrong(b,'text')else ab.boolean(unknown=True)
            if not x:return ab.boolean(ab.F)
            if keys is None:return ab.boolean(unknown=a.unknown or b.unknown)
            m=0
            for k in keys:m|=ab.T if k in x else ab.F
            return ab.boolean(m,a.unknown or b.unknown)
        if n=='keys':
            a=args[0]
            if a.kind!='record':return uncertain_or_type(traps,definite_wrong(a,'record'))
            # Actual key ordering uses UTF-8 byte-sorted std::map; Unicode
            # codepoint sorting is the same for valid transported UTF-8.
            items=[ab.text([k])if len(k)<=256 else ab.text()for k,_ in a.data]
            return ab.seq(len(items),len(items),items if len(items)<=ab.ITEMS else None,ab.merged(items))
        if n in ('put','drop_key'):
            a,b,*rest=args
            if n=='put' and a.kind=='list':
                if not ab.signed_type(b):
                    return uncertain_or_type(traps,b.kind!='any')
                lo,hi,items,elem=a.data;l,h=b.data[2:]
                if h<0 or l>=hi:traps.add(('E_BOUNDS','certain'));return None
                if l<0 or h>=lo:traps.add(('E_BOUNDS','possible'))
                v=rest[0]
                if items is not None and lo==hi==len(items):
                    # One possible written position; joins per-slot only where
                    # index uncertain. Keeping unchanged possibilities is sound.
                    out=[]
                    for i,old in enumerate(items):
                        out.append(v if l==h==i else ab.join(old,v)if l<=i<=h else old)
                    return ab.seq(lo,hi,out,ab.merged(out),a.unknown or b.unknown)
                return ab.seq(lo,hi,None,ab.join(elem,v),a.unknown or b.unknown)
            x,keys=keyset(a,b,traps)
            if x is None:return None if definite_wrong(a,'record')or definite_wrong(b,'text')else ab.ANY
            if keys is None:
                # Unknown key changes key set/size. Never keep the old exact
                # shape; empty drop is invariant, all other unknowns widen.
                return a if n=='drop_key' and not x else ab.ANY
            vals=[]
            for k in keys:
                y=dict(x)
                if n=='drop_key':y.pop(k,None)
                else:y[k]=rest[0]
                vals.append(ab.product(y)if len(y)<=ab.FIELDS else ab.ANY)
            return ab.mark(ab.merged(vals))if a.unknown or b.unknown else ab.merged(vals)
        if n=='i64_text':
            a=args[0];v=text_scalar(a)
            return v if v is not None else uncertain_or_type(traps,a.kind!='any')
        if n=='text_bytes':
            a=args[0]
            if a.kind!='text':return uncertain_or_type(traps,definite_wrong(a,'text'))
            if a.data is None:return ab.seq(0,ab.HI,None,ab.integer(lo=0,hi=255),True)
            variants=[]
            for text in a.data:
                try:raw=text.encode('utf-8',errors='strict')
                except UnicodeError:
                    traps.add(('E_TYPE','possible'));continue
                xs=[ab.integer(lo=b,hi=b)for b in raw]
                variants.append(ab.seq(len(xs),len(xs),xs if len(xs)<=ab.ITEMS else None,
                                       ab.merged(xs)if xs else ab.integer(lo=0,hi=255),a.unknown))
            return ab.merged(variants)if variants else None
        if n=='bytes_text':
            a=args[0]
            if a.kind!='list':return uncertain_or_type(traps,definite_wrong(a,'list'))
            lo,hi,items,elem=a.data
            if hi==0:return ab.text([''])
            if items is None or any(not ab.signed_type(x)or not ab.exact(x)for x in items):
                traps.add(('E_BOUNDS','possible'));traps.add(('E_TYPE','possible'));return ab.text(unknown=True)
            bs=[ab.only(x)for x in items]
            if any(not 0<=b<=255 for b in bs):traps.add(('E_BOUNDS','certain'));return None
            try:text=bytes(bs).decode('utf-8',errors='strict')
            except UnicodeError:traps.add(('E_TYPE','certain'));return None
            return ab.text([text],a.unknown)if len(text)<=256 else ab.text(unknown=a.unknown)
        if n=='join_text':
            a,b=args
            if a.kind!='list'or b.kind!='text':
                return uncertain_or_type(traps,definite_wrong(a,'list')or definite_wrong(b,'text'))
            lo,hi,items,elem=a.data
            if hi==0:return ab.text([''])
            if items is None or b.data is None:return ab.text(unknown=True)
            # Enumerate only small finite text domains. Unknown/invalid item
            # may cause type failure, not proof that normal return impossible.
            if any(definite_wrong(x,'text')for x in items):traps.add(('E_TYPE','certain'));return None
            if any(x.kind!='text'or x.data is None for x in items):
                if any(x.kind=='any'for x in items):traps.add(('E_TYPE','possible'))
                return ab.text(unknown=True)
            variants=set()
            for sep in b.data:
                cur={''}
                for i,x in enumerate(items):
                    cur={a+(sep if i else '')+z for a in cur for z in x.data}
                    if len(cur)>8 or max(map(len,cur),default=0)>256:return ab.text(unknown=True)
                variants.update(cur)
                if len(variants)>8:return ab.text(unknown=True)
            return ab.text(variants,a.unknown or b.unknown or any(x.unknown for x in items))
        if n=='remove':
            a,b=args
            if a.kind!='list'or not ab.signed_type(b):
                traps.add(('E_BOUNDS','possible'));return ab.ANY
            lo,hi,items,elem=a.data;l,h=b.data[2:]
            if hi==0 or h<0 or l>=hi:traps.add(('E_BOUNDS','certain'));return None
            if l<0 or h>=lo:traps.add(('E_BOUNDS','possible'))
            if items is not None and lo==hi==len(items):
                return ab.merged([ab.seq(lo-1,hi-1,list(items[:i]+items[i+1:]),ab.merged(items[:i]+items[i+1:]),a.unknown or b.unknown)
                                  for i in range(max(0,l),min(h+1,hi))])
            return ab.seq(max(0,lo-1),hi-1,None,elem,a.unknown or b.unknown)
        if n=='slice':
            a,b,c=args
            if a.kind not in ('list','text')or not ab.signed_type(b)or not ab.signed_type(c):
                traps.add(('E_TYPE','possible'));return ab.ANY
            l,h=ab.only(b),ab.only(c)
            if l is None or h is None:return ab.seq(0,ab.HI,None,a.data[3],True)if a.kind=='list'else ab.text(unknown=True)
            # Match half-open bounds. Unknown length or invalid ranges retain
            # conservative possible faults. The normal result is bounded.
            if l<0 or h<l:traps.add(('E_BOUNDS','certain'));return None
            if a.kind=='list':
                lo,hi,items,elem=a.data
                if h>hi:traps.add(('E_BOUNDS','certain'));return None
                if h>lo:traps.add(('E_BOUNDS','possible'))
                xs=None if items is None else items[l:h]
                return ab.seq(h-l,h-l,xs,elem,a.unknown or b.unknown or c.unknown)
            if a.data is None:return ab.text(unknown=True)
            valid=[x[l:h]for x in a.data if h<=len(x)]
            if len(valid)<len(a.data):traps.add(('E_BOUNDS','certain'if not valid else 'possible'))
            return ab.text(valid,a.unknown or b.unknown or c.unknown)if valid else None
        raise AssertionError(n)
    ab.cmp=compare;ab.primitive=primitive
    ab.collection_transfer_metrics=metrics
    return ab
