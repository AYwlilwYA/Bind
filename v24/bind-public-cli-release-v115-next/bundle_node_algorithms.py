"""Exact V29 stable NodeID allocator/path-transform functions; source projection only.
Origin SHA256: 61c4cbc8ab7c8c026d1d1e234d48b56cfdcc2765c23a307a6ce89530a4a3aa17
"""
import copy
from relations import sha,need,canon,at,semantic_nodes
LIMIT=16384

def locations(source):
    out={}
    for fid,fn in sorted(source['defs'].items()):
        # Ordinary source only; semantic_nodes fails unknown operations rather
        # than treating arbitrary JSON literals as executable children.
        need(isinstance(fn.get('body'),list),'E_SCOPE','expected exact ordinary body block')
        out[fid,('body',)]='block'
        for path,kind,node in semantic_nodes(fn):
            if kind not in ('stmt','expr'):continue
            need(node.get('op')!='invoke','E_DYNAMIC','dynamic invocation not admitted by this stable node profile')
            out[fid,tuple(path)]=kind
            if kind=='stmt' and node['op'] in ('activate','atomic'):
                for k in ('body','else'):
                    if k in node:
                        need(isinstance(node[k],list),'E_SCOPE','expected exact nested block')
                        out[fid,tuple(path)+(k,)]='block'
        need(len(out)<=LIMIT,'E_RESOURCE','live stable node limit')
    return out

def order_key(item):return canon([item[0],list(item[1])])
def new_id(r,fid,path,kind):
    i=r['next_id'];need(i<=LIMIT,'E_RESOURCE','stable node allocation limit reached')
    r['next_id']+=1
    ident=('B' if kind=='block' else 'N')+str(i)
    r['live'][ident]={'definition_id':fid,'path':list(path),'kind':kind}
    return ident

def initial(source):
    r={'schema':'bind-stable-node-registry-v1','next_id':1,'live':{},'retired':[]}
    for (fid,path),kind in sorted(locations(source).items(),key=lambda x:order_key(x[0])):new_id(r,fid,path,kind)
    verify(source,r);return r

def loc(row):return row['definition_id'],tuple(row['path'])
def serial(i):
    need(isinstance(i,str) and len(i)>1 and i[0]in 'NB' and i[1:].isascii() and i[1:].isdigit() and str(int(i[1:]))==i[1:],'E_STORE','invalid NodeID/BlockID')
    return int(i[1:])

def verify(source,r):
    need(isinstance(r,dict)and set(r)=={'schema','next_id','live','retired'}and r['schema']=='bind-stable-node-registry-v1'and type(r['next_id'])is int and 1<=r['next_id']<=LIMIT+1,'E_STORE','invalid stable registry')
    need(isinstance(r['live'],dict)and isinstance(r['retired'],list)and len(r['live'])+len(r['retired'])==r['next_id']-1,'E_STORE','identity allocation coverage')
    ids=list(r['live'])+r['retired'];need(len(ids)==len(set(ids)) and sorted(serial(i)for i in ids)==list(range(1,r['next_id'])),'E_STORE','identity reuse/gap')
    found={}
    for i,row in r['live'].items():
        need(isinstance(row,dict)and set(row)=={'definition_id','path','kind'}and isinstance(row['definition_id'],str)and isinstance(row['path'],list)and all(type(x)in (int,str)for x in row['path'])and row['kind'] in ('stmt','expr','block'),'E_STORE','invalid stable locator')
        key=loc(row);need(key not in found and (i[0]=='B')==(row['kind']=='block'),'E_STORE','duplicate locator or kind mismatch')
        found[key]=row['kind']
    need(found==locations(source),'E_STORE','registry differs from exact semantic structure')
    return r

def resolve(r,i):
    need(isinstance(i,str),'E_EDIT','stable NodeID/BlockID required')
    need(i not in r['retired'],'E_ID_RETIRED','stable identity retired')
    need(i in r['live'],'E_REFERENCE','unknown stable identity')
    return r['live'][i]

def node(source,row):return at(source['defs'][row['definition_id']],row['path'])
def prefix(a,b):return len(a)<=len(b) and b[:len(a)]==a

def apply(source,req,old_registry):
    # One unambiguous edit; caller provides exact NodeID + old digest.
    r=copy.deepcopy(verify(source,old_registry));b=copy.deepcopy(source)
    need(isinstance(req,dict),'E_EDIT','node edit object required');op=req.get('op')
    fields={'replace_node':{'op','node_id','old_node_sha','value'},'delete_node':{'op','node_id','old_node_sha','block_id'},'insert_before':{'op','node_id','old_node_sha','block_id','value'},'insert_after':{'op','node_id','old_node_sha','block_id','value'}}
    need(op in fields and set(req)==fields[op],'E_EDIT','exact stable node request required')
    i=req['node_id'];row=resolve(r,i);fid,path=loc(row);kind=row['kind']
    need(kind in ('stmt','expr')and sha(node(source,row))==req['old_node_sha'],'E_STALE','exact node fingerprint changed')
    if 'value'in req:need(isinstance(req['value'],dict)and isinstance(req['value'].get('op'),str),'E_EDIT','semantic operation required')
    retired=[]
    def retire(j):
        retired.append(j);del r['live'][j];r['retired'].append(j)
    parent=at(b['defs'][fid],path[:-1])
    if op=='replace_node':
        parent[path[-1]]=copy.deepcopy(req['value'])
        # Root identity means the requested operation, not its content. Old
        # descendants explicitly retire, even if replacement looks identical.
        for j,v in list(r['live'].items()):
            f,p=loc(v)
            if j!=i and f==fid and prefix(path,p):retire(j)
    else:
        block=resolve(r,req['block_id']);bf,bp=loc(block)
        need(kind=='stmt' and block['kind']=='block' and fid==bf and path[:-1]==bp and type(path[-1])is int and isinstance(parent,list),'E_EDIT','anchor is not a direct statement in the selected block')
        ix=path[-1]
        if op=='delete_node':
            del parent[ix]
            for j,v in list(r['live'].items()):
                f,p=loc(v)
                if f==fid and prefix(path,p):retire(j)
            start=ix+1;delta=-1
        else:
            start=ix+(op=='insert_after');parent.insert(start,copy.deepcopy(req['value']));delta=1
        for v in r['live'].values():
            f,p=loc(v)
            if f==fid and prefix(bp,p)and len(p)>len(bp)and type(p[len(bp)])is int and p[len(bp)]>=start:
                v['path'][len(bp)]+=delta
    wanted=locations(b);have={loc(v):v['kind']for v in r['live'].values()}
    need(all(wanted.get(k)==v for k,v in have.items()),'E_SCOPE','replacement cannot prove same root operation kind / preserved mapping')
    allocated=[]
    for (f,p),k in sorted(wanted.items(),key=lambda x:order_key(x[0])):
        if (f,p)not in have:allocated.append(new_id(r,f,p,k))
    verify(b,r)
    # Check all unaffected mapped nodes verbatim. Only ancestors and the
    # explicitly replaced root may have changed semantic subtree bytes.
    for j,v in old_registry['live'].items():
        if j in retired:continue
        f,p=loc(v)
        if f!=fid or not prefix(p,path):
            need(sha(node(source,v))==sha(node(b,r['live'][j])),'E_DIFF','unaffected stable identity content changed')
    return b,r,{'definition_id':fid,'target_node_id':i,'operation':op,'old_node_sha':req['old_node_sha'],'allocated_node_ids':allocated,'retired_node_ids':retired,'old_path':list(path),'new_path':r['live'][i]['path']if i in r['live']else None}

