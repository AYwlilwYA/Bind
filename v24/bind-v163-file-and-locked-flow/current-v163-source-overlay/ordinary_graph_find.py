"""Bounded structural locator for a selected accepted ordinary definition.
Read-only; returns stable original NodeIDs and fingerprints, not edit grants.
"""
from flat_profile import need,pin,sha,canon,at
import ordinary_graph_operator as prior
import standard_direct_large as direct
RELATION='standard-find-expression'
MAX_REGISTRY_ROWS=100000
MAX_DEFINITION_EXPRESSIONS=8192
MATCH_KEYS={'op','name','target','id','args','value'}
def query(s,req):
    direct.bn.exact(req,('relation','definition_id','match'),('cursor','limit','max_bytes'))
    need(req['relation']==RELATION,'E_QUERY','exact structural expression locator')
    locked='library_lock_provenance' in s['relation_report']
    if locked:prior.require_locked(s)
    else:prior.require_unlocked(s)
    budget=req.get('max_bytes',8192);limit=req.get('limit',16);cursor=req.get('cursor',0)
    need(type(budget)is int and 512<=budget<=65536,'E_BUDGET','max_bytes 512..65536')
    need(type(limit)is int and 1<=limit<=128 and type(cursor)is int and cursor>=0,'E_QUERY','bounded stable match page')
    f=req['definition_id'];m=req['match']
    need(type(f)is str and bool(f) and type(m)is dict and 'op'in m and set(m)<=MATCH_KEYS
         and type(m['op'])is str and 0<len(m['op'])<=64 and len(canon(m))<=8192,'E_QUERY','explicit bounded canonical expression match')
    for k in ('name','target','id'):
        if k in m:need(type(m[k])is str and 0<len(m[k])<=512,'E_QUERY','exact textual expression field')
    if 'args'in m:need(type(m['args'])is list,'E_QUERY','exact canonical operand array')
    ds=direct.canonical_defs(s);need(f in ds,'E_REFERENCE','exact known DefID required')
    fn=ds[f];live=s['relation_report']['identity_registry']['live']
    need(type(live)is dict and len(live)<=MAX_REGISTRY_ROWS,'E_BUDGET','bounded original stable registry metadata')
    rows=[(nid,loc)for nid,loc in live.items()if loc['definition_id']==f and loc['kind']=='expr']
    need(len(rows)<=MAX_DEFINITION_EXPRESSIONS,'E_BUDGET','bounded selected definition expressions')
    bypath={tuple(loc['path']):nid for nid,loc in rows}
    need(len(bypath)==len(rows),'E_STORE','exact original expression identity paths')
    matched=[]
    for nid,loc in sorted(rows,key=lambda item:direct.tn.serial(item[0])):
        # Exactly the original canonical node access; no source projection or
        # full graph serialization. Only values in this selected DefID read.
        x=at(fn,loc['path'])
        need(type(x)is dict,'E_STORE','exact original expression node')
        if all(k in x and canon(x[k])==canon(v)for k,v in m.items()):matched.append((nid,loc,x))
    need(cursor<=len(matched),'E_QUERY','exact current match cursor')
    out={'ok':True,'program':pin(s),'relation':RELATION,'definition_id':f,
         'definition_sha256':sha(fn),'match':m,'scanned_definition_expression_count':len(rows),
         'total_matches':len(matched),'matches':[],'next_cursor':None,
         'app_owned':prior.graph.app_owner(s,f)if locked else True,
         'scope':'read-only exact structural matches; no edit eligibility or approval'}
    for j,(nid,loc,x) in enumerate(matched[cursor:cursor+limit],cursor):
        row={'node_id':nid,**loc,'node_sha':sha(x),'value':x}
        if x.get('op')=='prim' and type(x.get('args'))is list:
            argnodes=[]
            for k,arg in enumerate(x['args']):
                p=tuple(loc['path'])+('args',k);i=bypath.get(p)
                need(i is not None,'E_STORE','exact original argument expression identity')
                argnodes.append({'index':k,'node_id':i,'path':list(p),'node_sha':sha(arg)})
            row['direct_primitive_argument_nodes']=argnodes
        out['matches'].append(row);out['next_cursor']=j+1 if j+1<len(matched)else None
        if len(canon(out))+1>budget:
            out['matches'].pop();out['next_cursor']=j;break
    need(out['next_cursor']!=cursor and len(canon(out))+1<=budget,'E_BUDGET','match row cannot fit; increase max_bytes')
    return out
