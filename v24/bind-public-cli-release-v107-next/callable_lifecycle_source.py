"""Direct ordered edges to a declared callable interface; no dynamic target inference.
Existing closure types remain structural at the verified ABI. A stable interface is
owned by an existing stable input PortID or exact DefID return slot, not a guessed runtime target.
"""
from __future__ import annotations
import copy
import standard_direct_large as old
from flat_profile import need,Error,canon,sha,at
INV='direct-declared-callable-result-v1'
MAX_INTERFACES=16384

def result_owner(fid):
    need(isinstance(fid,str)and '::'in fid,'E_REFERENCE','exact result DefID')
    return 'return:'+fid
def owner_serial(owner):
    if isinstance(owner,str)and owner.startswith('return:'):return 'ret:'+sha(owner[len('return:'):])
    old.tp.serial(owner);return owner[5:]
def iid(owner):return 'callable:'+owner_serial(owner)
def cpid(owner,n):return 'callable-port:'+owner_serial(owner)+':'+str(n)
MAX_INTERFACE_SERIAL=16384
def next_serial(z):return z.get('next_port_serial',len(z['ports'])+1)
def retired(z):return z.get('retired_ports',{})
def exact_shape(owner,z):
    old.bn.exact(z,('interface_id','ports','port_display_order','returns'),('retired_ports','next_port_serial'))
    need(('retired_ports'in z)==('next_port_serial'in z),'E_STORE','paired inline callable retirement and allocation metadata')
    need(z['interface_id']==iid(owner) and isinstance(z['ports'],dict)and len(z['ports'])<=256 and isinstance(z['port_display_order'],list),'E_STORE','exact stable callable signature declaration')
    ps=z['ports'];order=z['port_display_order'];dead=retired(z);n=next_serial(z)
    need(isinstance(dead,dict)and type(n)is int and 1<=n<=MAX_INTERFACE_SERIAL+1 and not(set(ps)&set(dead)) and set(ps)|set(dead)=={cpid(owner,k)for k in range(1,n)}and len(order)==len(ps)and all(isinstance(k,str)for k in order)and set(order)==set(ps),'E_STORE','stable callable identity allocation/retirement/display permutation')
    names=set();abis=set();params={}
    for i,v in ps.items():
        old.bn.exact(v,('name','abi_name','type'));need(old.exact_imported_name(v['name'])and old.exact_imported_name(v['abi_name'])and v['name']not in names and v['abi_name']not in abis,'E_STORE','unique callable interface display and ABI aliases')
        names.add(v['name']);abis.add(v['abi_name']);params[v['abi_name']]=copy.deepcopy(v['type'])
    for i,v in dead.items():
        old.bn.exact(v,('name','abi_name','type','retired_revision'));need(old.exact_imported_name(v['name'])and old.exact_imported_name(v['abi_name'])and v['name']not in names and v['abi_name']not in abis and type(v['retired_revision'])is int and v['retired_revision']>=2,'E_ID_RETIRED','retired callable identity/name reused or invalid history')
        # current exact retirement scope scalar typed, not arbitrary hidden type.
        need(v['type']in ('i64','bool'),'E_SCOPE','retired callable scalar port type');names.add(v['name']);abis.add(v['abi_name'])
    return {'params':params,'returns':copy.deepcopy(z['returns'])}
def new_shape(owner,z):
    old.bn.exact(z,('params','returns'));need(isinstance(z['params'],dict)and len(z['params'])<=256,'E_SCOPE','bounded exact structural callable interface')
    ps={cpid(owner,j):{'name':n,'abi_name':n,'type':copy.deepcopy(t)}for j,(n,t)in enumerate(sorted(z['params'].items()),1)}
    return {'interface_id':iid(owner),'ports':ps,'port_display_order':list(ps),'returns':copy.deepcopy(z['returns'])}
def declared(s,*,encoded):
    out={}
    def add(i,f,t):
        if not isinstance(t,dict)or set(t)!={'closure'}:return
        z=t['closure'];need(isinstance(z,dict),'E_SCOPE','exact callable declaration')
        if encoded:exact_shape(i,z)
        else:old.bn.exact(z,('params','returns'))
        need(i not in out,'E_STORE','callable owner identity reused');out[i]=(f,z)
        need(len(out)<=MAX_INTERFACES,'E_RESOURCE','bounded callable declaration count')
    for f,fn in old.defs_raw(s).items():
        for i,p in fn['ports'].items():add(i,f,p['type'])
        if 'returns'in fn:add(result_owner(f),f,fn['returns'])
    return out

def interface_of(value,owner,interfaces):
    need(isinstance(value,dict),'E_DYNAMIC','exact declared callable value')
    if value.get('op')=='ref':
        i=value.get('id');need(isinstance(i,str)and i in interfaces and interfaces[i][0]==owner and not i.startswith('return:'),'E_DYNAMIC','exact declared unrebound callable input')
    elif value.get('op')=='call':
        i=result_owner(value.get('target'));need(i in interfaces,'E_DYNAMIC','exact static call must have declared callable result')
    else:raise Error('E_DYNAMIC','invoke requires explicit callable input or exact declared static result; no runtime target inference')
    return i
def proven_sites(wire):
    """Use existing strict semantic walker, not arbitrary JSON keys, as evidence.
    This bounded implementation admits declared top-level input/result interfaces only.
    """
    orig,defs=old.up.views(wire);out={}
    for f,fn in defs.items():
        if f in wire['role_scope']:continue
        for p,k,v in old.bn.walk(fn):
            if k=='closure_type':
                need(((len(p)==3 and p[0]=='params' and p[2]=='closure')or p==('returns','closure'))and set(v)=={'params','returns'},'E_SCOPE','nested/targeted or non-input/non-result callable signature requires explicit interface witness')
            if k=='expr'and v['op']=='invoke':out[f,tuple(p)]=v
    return out
def transform_body(x,owner,interfaces,forward,observed,path=()):
    """Preserve original expression evaluation list order. Literal contents opaque."""
    if isinstance(x,list):return [transform_body(v,owner,interfaces,forward,observed,path+(j,))for j,v in enumerate(x)]
    if not isinstance(x,dict):return copy.deepcopy(x)
    op=x.get('op')
    if isinstance(op,str)and op in ('const','const_int','const_float'):return copy.deepcopy(x)
    if op in ('bind','unbind') and isinstance(x.get('target'),str) and x['target'] in interfaces:
        need(False,'E_SCOPE','callable parameter reassignment requires an exact local interface proof')
    z={k:transform_body(v,owner,interfaces,forward,observed,path+(k,))for k,v in x.items()}
    if op!='invoke':return z
    old.bn.exact(x,('op','value','args'));need(isinstance(x['args'],list),'E_SCHEMA','ordered callable invocation edges');val=x['value']
    k=interface_of(val,owner,interfaces);ps=interfaces[k][1]['ports'];by_name={q['abi_name']:i for i,q in ps.items()};seen=set();edges=[]
    for a,v in zip(x['args'],z['args']):
        if forward:
            old.bn.exact(a,('port','value'));need(a['port']in by_name,'E_BIND','named edge outside exact interface');i=by_name[a['port']];need(i not in seen,'E_BIND','duplicate callable interface PortID');edges.append({'port_id':i,'value':v['value']})
        else:
            old.bn.exact(a,('port_id','value'));i=a['port_id'];need(i in ps and i not in seen,'E_BIND','foreign or duplicate callable interface PortID');edges.append({'port':ps[i]['abi_name'],'value':v['value']})
        seen.add(i)
    need(seen==set(ps),'E_BIND','all exact callable interface ports required')
    observed.add((owner,path));z['args']=edges;return z

def _lift(s,prior,wire):
    """Explicit fresh projection from an exact V55 direct source, or retain all
    already assigned interface identities on supported same-project changes."""
    actual=proven_sites(wire);interfaces=declared(s,encoded=False);previous=declared(prior,encoded=True)if prior else {}
    need(prior is None or set(previous)==set(interfaces),'E_SCOPE','callable lifecycle edit requires explicit independent interface transaction')
    b=copy.deepcopy(s);bd=old.defs_raw(b);out={}
    for i,(f,z) in interfaces.items():
        if prior:
            pf,prev=previous[i];need(pf==f and canon(exact_shape(i,prev))==canon(z),'E_SCOPE','callable signature ABI rewrite requires explicit migration')
            q=copy.deepcopy(prev)
        else:q=new_shape(i,z)
        if i.startswith('return:'):bd[f]['returns']={'closure':q}
        else:bd[f]['ports'][i]['type']={'closure':q}
        out[i]=(f,q)
    observed=set()
    for f,fn in bd.items():fn['body']=transform_body(fn['body'],f,out,True,observed,('body',))
    need(observed==set(actual),'E_DIFF','exact actual semantic invoke coverage differs')
    b['invoke_encoding']=INV
    return b

def lift(s,prior=None):
    wire,_,_=old.wire_from_direct(s);return _lift(s,prior,wire)

def decode(s,check_inverse=True):
    need(s['invoke_encoding']==INV,'E_SCHEMA','explicit direct callable interface encoding')
    interfaces=declared(s,encoded=True);b=copy.deepcopy(s);bd=old.defs_raw(b)
    for i,(f,z) in interfaces.items():
        if i.startswith('return:'):bd[f]['returns']={'closure':exact_shape(i,z)}
        else:bd[f]['ports'][i]['type']={'closure':exact_shape(i,z)}
    observed=set()
    for f,fn in bd.items():fn['body']=transform_body(fn['body'],f,interfaces,False,observed,('body',))
    b['invoke_encoding']=old.INV
    wire,pr,labels=old.wire_from_direct(b);need(observed==set(proven_sites(wire)),'E_DIFF','exact strict semantic invoke coverage differs')
    if check_inverse:need(canon(_lift(b,s,wire))==canon(s),'E_DIFF','exact callable signature/edge inverse differs')
    return b,wire,pr,labels

def lower(s,check_inverse=True):
    return decode(s,check_inverse)[0]
