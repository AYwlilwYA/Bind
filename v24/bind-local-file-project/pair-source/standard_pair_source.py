"""Exact existing direct PortID encoding including two known ordinary ABI imports.
No pseudo-function execution or grant from source. Imported PortIDs are allocated
with the existing ordinary parameter registry. Old pure adapters are unchanged.
"""
import copy,sys
from types import SimpleNamespace
from flat_profile import need,sha,canon,at
import standard_direct_large as direct
from experiments.object_view import locate
from standard_locked_import import formation as locked_formation,validate as locked_validate
bn,tp=direct.bn,direct.tp
SCHEMA=direct.SCHEMA;ENC=direct.ENC;INV=direct.INV
FIRST='Bind.IO.InputPair@1::native.read_first';SECOND='Bind.IO.InputPair@1::native.read_second';OUTPUT='Bind.IO.OutputCursor@1::native.write_next'
KNOWN={
 FIRST:dict(abi='bind-c-v1',package='Bind.StdInputPair',version='1',operation='read_first',params={'max':'i64'},returns={'list':'i64'}),
 SECOND:dict(abi='bind-c-v1',package='Bind.StdInputPair',version='1',operation='read_second',params={'max':'i64'},returns={'list':'i64'}),
 OUTPUT:dict(abi='bind-c-v1',package='Bind.StdOutput',version='1',operation='write_next',params={'bytes':{'list':'i64'}},returns='i64')}
CARRIER_PINS={'Bind.IO.InputPair':'3b0facc83ce1607efbb3b53f22c832e693252ab6602c1d93dcbf3849799e99d8','Bind.IO.OutputCursor':'3e7ed07be09dfd664d3c798c2ccbc9f87a5264e331c70534acc9287688efd13e'}
MODES={'stdlib-pair-stream':{FIRST,SECOND,OUTPUT}}
def bundle(w):return {'schema':'bind-bundle-v1','entry':w['entry'],'packages':w['packages']}
def origins(w):
    need(set(w)=={'schema','entry','packages','types','role_scope'} and w['schema']==SCHEMA and w['types']=={}and w['role_scope']==[],'E_SCOPE','ordinary closed file scope without role/state/callable extension')
    b=bundle(w);need(isinstance(b['packages'],list)and 0<len(canon(b))<=8*1024**2,'E_RESOURCE','bounded source')
    for p in b['packages']:
        need(isinstance(p,dict)and set(p)<={'id','version','exports','defs','modules','imports'} and not p.get('imports'),'E_SCOPE','only exact module-owned ordinary ABI import')
        for m in p.get('modules',{}).values():
            need(isinstance(m,dict)and set(m)<={'defs','imports','exports'},'E_SCOPE','ordinary module only')
    oo=locate(b);need(isinstance(w['entry'],dict)and set(w['entry'])=={'package','version','def'},'E_SCOPE','exact root')
    root=w['entry']['package']+'@'+w['entry']['version']+'::'+w['entry']['def']
    need(root in oo and oo[root]['section']=='defs','E_REFERENCE','root is ordinary definition')
    return root,oo
def views(w):
    root,oo=origins(w);decl={f:at(w,o['path'])for f,o in oo.items()}
    definitions={f:d for f,d in decl.items()if oo[f]['section']=='defs'}
    imports={f:d for f,d in decl.items()if oo[f]['section']=='imports'}
    need(set(imports)==set(KNOWN),'E_SCOPE','only exact existing input/output ABI declarations')
    for f,d in imports.items():
        need(d==KNOWN[f] and oo[f]['module']==('cursor' if f==OUTPUT else 'pair'),'E_SCOPE','exact pinned ordinary foreign ABI signature required')
    bn.locations(definitions)
    return oo,decl
# Existing lock formation asks an adapter for exact view/port allocation/inverse.
up=SimpleNamespace(views=views)
def all_raw(w):
    b=bundle(w);oo=locate(b);return {f:at(w,o['path'])for f,o in oo.items()}
def registry(w):
    oo,ds=views(w);return tp.initial(bn.port_view(ds))
def direct_from_wire(w,pr,labels=None):
    oo,ds=views(w);tp.verify(bn.port_view(ds),pr);labels=labels or {};b=copy.deepcopy(w);bd=all_raw(b);scope=set(ds)
    for f,fn in bd.items():
        params=fn.pop('params');ps=direct.slots(pr,f);need(set(params)==set(ps),'E_DIFF','exact definition/import port coverage')
        for field in ('body','returns','exits','type_params'):
            if field in fn:fn[field]=direct.visit(fn[field],f,pr,True,scope)
        fn['ports']={ps[n]:{'name':labels.get(ps[n],n),'abi_name':n,'type':direct.visit(t,f,pr,True,scope)}for n,t in params.items()};fn['port_display_order']=copy.deepcopy(pr['display'][f])
    b.update(port_encoding=ENC,invoke_encoding=INV,retired_ports=copy.deepcopy(pr['retired']),next_port_serial=pr['next_serial'],retired_fields={});return b
def wire_from_direct(s):
    need(set(s)=={'schema','entry','packages','types','role_scope','port_encoding','invoke_encoding','retired_ports','next_port_serial','retired_fields'}and s['port_encoding']==ENC and s['invoke_encoding']==INV and s['retired_fields']=={},'E_SCOPE','single direct-static source including imported ports, no roles')
    b=copy.deepcopy(s);b.pop('port_encoding');b.pop('invoke_encoding');b.pop('retired_fields')
    pr={'schema':tp.REGISTRY,'next_serial':b.pop('next_port_serial'),'retired':b.pop('retired_ports'),'live':{},'display':{}};ds=all_raw(b);labels={}
    for f,fn in ds.items():
        need('params'not in fn and isinstance(fn.get('ports'),dict)and isinstance(fn.get('port_display_order'),list),'E_SCHEMA','single stable port declaration')
        ps=fn.pop('ports');order=fn.pop('port_display_order');names=set();abis=set();params={}
        for i,v in ps.items():
            bn.exact(v,('name','abi_name','type'));tp.serial(i);need(i not in pr['live']and direct.exact_imported_name(v['name'])and direct.exact_imported_name(v['abi_name'])and v['name']not in names and v['abi_name']not in abis,'E_STORE','unique import/definition PortID, label and ABI alias')
            names.add(v['name']);abis.add(v['abi_name']);pr['live'][i]={'definition_id':f,'name':v['abi_name']};labels[i]=v['name'];params[v['abi_name']]=copy.deepcopy(v['type'])
        fn['params']=params;pr['display'][f]=order
    scope=set(ds)
    for f,fn in ds.items():
        for field in ('params','body','returns','exits','type_params'):
            if field in fn:fn[field]=direct.visit(fn[field],f,pr,False,scope)
    oo,actual=views(b);tp.verify(bn.port_view(actual),pr)
    need(canon(direct_from_wire(b,pr,labels))==canon(s),'E_DIFF','exact direct input/output canonical inverse differs')
    return b,pr,labels
def formation(app,entry,lock,lib):
    s,proof=locked_formation(app,entry,lock,lib,sys.modules[__name__]);validate(s,proof,initial=True);return s,proof
def validate(source,proof,initial=False):
    result=locked_validate(source,proof,sys.modules[__name__],initial=initial)
    w,_,_=wire_from_direct(source);_,oo=origins(w);locked={(x['id'],x['version']):x['sha256']for x in proof['ordinary_lock']['packages']}
    for f,o in oo.items():
        if o['section']=='imports':
            need(locked.get((o['package'],o['version']))==CARRIER_PINS[o['package']],'E_LIBRARY_LOCK','exact original ordinary input/output package must be a pinned dependency, not an app-authored import carrier')
    return result
def lower(s):return bundle(wire_from_direct(s)[0])
def definitions(s):
    w,pr,labels=wire_from_direct(s);oo,decl=views(w);return w,pr,oo,{f:d for f,d in decl.items()if oo[f]['section']=='defs'}
def initial_nodes(s):
    w,pr,oo,ds=definitions(s)
    return direct.up.initial(w,oo,ds) # role_scope empty, uses exact existing nodes
def verify_nodes(s,reg):
    w,pr,oo,ds=definitions(s)
    return direct.up.verify_nodes(w,oo,ds,reg)
