"""Host authority transport for actual ordinary Bind toolchain graph engine.
Reads existing exact reference rows; never computes graph reachability in Python.
Returned certificates are verified locally against the exact source relation projection.
"""
from pathlib import Path
import hashlib,json,subprocess,tempfile,time
from query_object_view import Error,need,canon,sha
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;KIT=ROOT/'bind-toolchain-context-graph';EXE=KIT/'graph-query.elf';SOURCE=KIT/'source.json';PACKAGE=KIT/'library/Bind.Toolchain.Graph@1.json';APP=KIT/'context-app.json';LOCK=KIT/'library.lock.json';WIRE=KIT/'checked-ir.json';PINS={'elf': 'e8db1c7bb4b5106c3682807025b98c4326eed9da02fcaf13bde05cd39067fd01', 'source': '4fb4ce98994d0b2e1a2a9d34a3c3d11060298f3d48d6f5bcf48e2b851c4a5f91', 'package': '54e0a27a746639e7b6e18d0064f8602cf6c476cae151ca9fd360f56e74e61a5f', 'app': '2e1934c2f55e27945b692507f2308c9261b7bf2dabf03c571b6103316d54d3dc', 'lock': '3d9d36467f7486fe184cb77e7470478b08d807648b117f04cbfd8fa3b65e9bcf', 'wire': '974b70e1642876645aed9058a908dda657ce92655ae7aa668345d4f190dd6e6a'}
MAX_DEFS=4096;MAX_EDGES=100000;MAX_BYTES=16*1024*1024

def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def identity():
    need(PINS and all(p.is_file() and h(p)==PINS[k]for k,p in [('elf',EXE),('source',SOURCE),('package',PACKAGE),('app',APP),('lock',LOCK),('wire',WIRE)]),'E_ENGINE','exact ordinary Bind context graph component differs or unavailable')
    return {'engine':'actual_bind_native_context_graph_v1','component_source_sha256':PINS['source'],'component_package_sha256':PINS['package'],'component_checked_ir_sha256':PINS['wire'],'native_elf_sha256':PINS['elf'],'adapter_sha256':h(Path(__file__))}

def transport(rs,seeds,origins,program,cov):
    need(len(origins)<=MAX_DEFS and len(rs)<=MAX_EDGES,'E_RESOURCE','Bind context graph input above exact context scope')
    names=sorted(origins);idx={k:i for i,k in enumerate(names)};incoming=[[]for _ in names];outgoing=[[]for _ in names];order=[]
    for i,r in enumerate(rs):
        if r['target_status']!='present_source':order.append(None);continue
        need(r['owner']in idx and r['target']in idx,'E_PIN','actual explicit source relation endpoint absent');key=canon(r);order.append(key);a=idx[r['owner']];b=idx[r['target']];outgoing[a].append((key,i,b));incoming[b].append((key,i,a))
    def csr(side):
        off=[0];ends=[];edges=[]
        for group in side:
            for _,j,k in sorted(group,key=lambda x:x[0]):ends.append(k);edges.append(j)
            off.append(len(ends))
        return {'offsets':off,'endpoints':ends,'edges':edges}
    sc=sorted(idx[q]for q in set(seeds)&set(names));u=cov.get('unresolved_dynamic_invokes');v=cov.get('unresolved_static_targets');need(type(u)is int and u>=0 and type(v)is int and v>=0,'E_PIN','actual unresolved coverage must retain exact counts')
    a={'forward_graph':csr(outgoing),'reverse_graph':csr(incoming),'seeds':sc,'row_count':len(rs),'program_pin_sha256':sha(program),'edge_table_sha256':sha(rs),'unknown_dynamic':u,'unknown_static':v}
    need(len(canon(a))<=MAX_BYTES,'E_RESOURCE','ordinary Bind graph argument exceeds explicit 16 MiB transport bound');return a,names,order

def verify_paths(rows,rs,names,csr,seed_ids,order,forward):
    # Certificate checking only. No frontier/visited construction here: the
    # actual Bind engine already provides every path, order and parent witness.
    n=len(names);by={};rank={};last=-1
    need(isinstance(rows,list)and len(rows)<=n,'E_ENGINE','invalid actual Bind path directory')
    for at,p in enumerate(rows):
        need(isinstance(p,dict)and set(p)=={'node','distance','seed','parent','via','edges'},'E_ENGINE','actual Bind path shape differs');i,d,s,pa,e=[p[k]for k in ('node','distance','seed','parent','via')];es=p['edges'];need(all(type(x)is int for x in(i,d,s,pa,e))and 0<=i<n and i not in by and 0<=d<n and d>=last and s in seed_ids and isinstance(es,list)and len(es)==min(16,d)and all(type(z)is int and 0<=z<len(rs)for z in es),'E_ENGINE','invalid actual Bind path fields');last=d;by[i]=p;rank[i]=at
    need([p['node']for p in rows if p['distance']==0]==seed_ids,'E_ENGINE','actual Bind seed order differs')
    expected={}
    for i,p in by.items():
        d=p['distance'];a,b=csr['offsets'][i:i+2]
        # Returned set must be closed under every known explicit edge, and
        # distance upper bounds must satisfy each edge. This checks the
        # certificate rather than constructing another path search.
        for z in range(a,b):
            t=csr['endpoints'][z];e=csr['edges'][z];need(t in by and by[t]['distance']<=d+1,'E_ENGINE','actual Bind path certificate not closed/shortest')
            if by[t]['distance']==d+1:
                candidate=(rank[i],order[e],i,e)
                if t not in expected or candidate<expected[t]:expected[t]=candidate
    out={}
    for i,p in by.items():
        d,s,pa,e,es=[p[k]for k in('distance','seed','parent','via','edges')]
        if d==0:need(i==s and pa==e==-1 and es==[],'E_ENGINE','actual seed path differs')
        else:
            need(pa in by and by[pa]['distance']==d-1 and by[pa]['seed']==s and i in expected and expected[i][2:]==(pa,e),'E_ENGINE','actual Bind parent witness/tie order differs');pp=by[pa]['edges'];want=(pp+[e])[:16]if forward else([e]+pp)[:16];need(es==want,'E_ENGINE','actual Bind local witness extension differs')
        evidence=[{k:rs[z][k]for k in ('owner','target','locator','node_fingerprint','relation')}for z in es]
        out[names[i]]={'distance':d,'seed':names[s],'edges':evidence,'omitted_edges':max(0,d-16),'scope':'explicit_source_dependency_not_runtime_reachability'}if forward else {'distance':d,'changed_seed':names[s],'edges':evidence,'omitted_edges':max(0,d-16),'status':'explicit_source_path_witness_not_execution'}
    return out

def run_paths(rs,seeds,origins,program,cov):
    engine=identity();a,names,order=transport(rs,seeds,origins,program,cov);raw=canon(a);start=time.perf_counter()
    with tempfile.TemporaryDirectory(prefix='bind-self-context-native-')as d:
        p=Path(d)/'args.json';p.write_bytes(raw)
        try:r=subprocess.run([str(EXE),'--args-file',str(p),'--budget','50000000'],capture_output=True,timeout=60)
        except subprocess.TimeoutExpired as e:raise Error('E_RESOURCE','actual Bind context graph exceeded bounded time')from e
    need(identity()==engine,'E_ENGINE','actual Bind context component changed during execution');need(len(r.stdout)<=MAX_BYTES and len(r.stderr)<=MAX_BYTES,'E_RESOURCE','actual Bind graph result exceeds transport bound')
    try:x=json.loads(r.stdout)
    except(ValueError,UnicodeError)as e:raise Error('E_ENGINE','actual Bind native context transport invalid')from e
    need(r.returncode==0 and x.get('ok')is True,'E_ENGINE','actual Bind native context execution refused: '+str(x.get('code'))+' '+str(x.get('message',''))[:300]);need(x.get('checked_ir_sha256')==PINS['wire']and x.get('independent_transport_verified')is True and x.get('effect_mask')==0 and x.get('mode')=='native_direct_shared_activation'and x.get('native_regions',0)>0,'E_PIN','actual Bind native context execution identity differs')
    val=x['value'];need(isinstance(val,dict)and set(val)=={'case','value'}and val['case']=='Ok','E_ENGINE','actual Bind context algorithm refused input '+str(val)[:300]);v=val['value'];need(set(v)=={'forward','reverse','program_pin_sha256','edge_table_sha256','unknown_dynamic','unknown_static','can_rule_out_indirect_callers'}and all(v[k]==a[k]for k in('program_pin_sha256','edge_table_sha256','unknown_dynamic','unknown_static'))and v['can_rule_out_indirect_callers']is False,'E_PIN','actual Bind context result identity differs')
    f=verify_paths(v['forward'],rs,names,a['forward_graph'],a['seeds'],order,True);b=verify_paths(v['reverse'],rs,names,a['reverse_graph'],a['seeds'],order,False)
    receipt={**engine,'edge_table_sha256':a['edge_table_sha256'],'program_pin_sha256':a['program_pin_sha256'],'args_sha256':sha(a),'result_paths_sha256':sha([b,f]),'actual_steps':x['steps'],'actual_native_regions':x['native_regions'],'definition_count':len(names),'explicit_reference_count':len(rs),'actual_mode':x['mode'],'local_certificate_verified':True,'can_rule_out_indirect_callers':False}
    # Deterministic receipt only; wall time not a page identity, no duplicate authority.
    return b,f,receipt
