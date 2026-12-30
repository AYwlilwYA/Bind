"""Stable block/statement insertion and retirement for existing direct pure graph.
No language operation, schema or second authority is introduced.
"""
from __future__ import annotations
import copy
from pathlib import Path
from flat_profile import need,pin,sha,canon,at,file_sha
import standard_direct_large as base
PROFILE='standard-0.1-workbench-direct-statement'
MAX_STATEMENT_BYTES=32768
OPS=('standard_statement_insert_v1','standard_statement_delete_v1')

def block(s,i):
    r=s['relation_report']['identity_registry'];v=base.tn.resolve(r,i)
    need(v['kind']=='block','E_EDIT','exact stable BlockID required')
    f=v['definition_id'];path=tuple(v['path']);need(f not in s['source']['role_scope'],'E_SCOPE','ordinary direct definition block only')
    x=at(base.canonical_defs(s)[f],path);need(isinstance(x,list),'E_STORE','actual block must be ordered statements')
    inv={base.tn.loc(q):n for n,q in r['live'].items()}
    rows=[]
    for j,t in enumerate(x):
        n=inv.get((f,path+(j,)));need(n and r['live'][n]['kind']=='stmt','E_STORE','each immediate ordered statement has stable identity')
        rows.append({'statement_id':n,'index':j,'statement_sha256':sha(t),'op':t['op']})
    return f,path,x,rows

def query(s,req):
    if req.get('relation')!='standard-block':return base.query(s,req)
    base.bn.exact(req,('relation','block_id'),('max_bytes',));f,path,x,rows=block(s,req['block_id'])
    out={'ok':True,'program':pin(s),'block_id':req['block_id'],'definition_id':f,'path':list(path),'block_sha256':sha(x),'statements':rows,'scope':'exact existing ordered block, no inference'}
    n=req.get('max_bytes',65536);need(type(n)is int and 512<=n<=65536 and len(canon(out))+1<=n,'E_BUDGET','bounded exact block projection')
    return out

def edit(s,req):
    op=req['op'];ins=op==OPS[0]
    if ins:base.bn.exact(req,('op','block_id','old_block_sha','previous_statement_id','next_statement_id','statement'))
    else:base.bn.exact(req,('op','block_id','old_block_sha','statement_node_id','old_statement_sha'))
    f,path,old,rows=block(s,req['block_id']);need(sha(old)==req['old_block_sha'],'E_STALE','exact block fingerprint differs')
    ids=[z['statement_id']for z in rows];oldreg=s['relation_report']['identity_registry'];r=copy.deepcopy(oldreg)
    if ins:
        prev,nxt=req['previous_statement_id'],req['next_statement_id']
        for v in (prev,nxt):
            if v is not None:base.tn.resolve(oldreg,v)
        # Both neighbors are explicit, including null only at the true boundary.
        slots=[j for j in range(len(ids)+1)if (ids[j-1]if j else None)==prev and (ids[j]if j<len(ids)else None)==nxt]
        need(len(slots)==1,'E_STALE','exact adjacent stable statement anchors required')
        j=slots[0];z=req['statement']
        need(isinstance(z,dict)and isinstance(z.get('op'),str)and len(canon(z))<=MAX_STATEMENT_BYTES,'E_EDIT','bounded explicit canonical statement object')
        need(z['op'] in ('bind','activate','match','end','break','continue'),'E_SCOPE','existing pure ordinary statements only; no new runtime scope')
    else:
        sid=req['statement_node_id'];loc=base.tn.resolve(oldreg,sid);need(sid in ids and loc['kind']=='stmt','E_EDIT','exact immediate statement in selected block')
        j=ids.index(sid);z=old[j];need(sha(z)==req['old_statement_sha'],'E_STALE','exact statement fingerprint differs')
    b=copy.deepcopy(s['source']);bt=at(base.defs_raw(b)[f],path)
    if ins:bt.insert(j,copy.deepcopy(z))
    else:bt.pop(j)
    # Exact inverse source comparison; no neighbor content or relative order may change.
    inv=copy.deepcopy(b);it=at(base.defs_raw(inv)[f],path)
    if ins:it.pop(j)
    else:it.insert(j,copy.deepcopy(z))
    need(canon(inv)==canon(s['source']),'E_DIFF','statement edit changed unrelated canonical program')
    shifted=[];retired=[];prefix=len(path)
    for i,v in list(r['live'].items()):
        p=tuple(v['path'])
        if v['definition_id']!=f or len(p)<=prefix or p[:prefix]!=path:continue
        k=p[prefix];need(type(k)is int and 0<=k<len(old),'E_STORE','existing block descendant has exact ordered statement index')
        if not ins and k==j:
            del r['live'][i];r['retired'].append(i);retired.append(i)
        elif k>=j if ins else k>j:
            v['path']=list(p[:prefix]+(k+(1 if ins else -1),)+p[prefix+1:]);shifted.append(i)
            # Each moved stable identity carries byte-identical canonical subtree.
            need(canon(at(base.canonical_defs(s)[f],p))==canon(at(base.defs_raw(b)[f],v['path'])),'E_DIFF','moved old identity content changed')
    wire,_,_=base.wire_from_direct(b);new=base.up.reindex(wire,r)
    if ins:
        need(not retired and bool(new),'E_DIFF','insertion must preserve all old IDs and allocate new subtree')
        expected={i for i,q in r['live'].items()if q['definition_id']==f and tuple(q['path'])[:prefix+1]==path+(j,)}
        need(set(new)==expected,'E_DIFF','fresh identities must cover only inserted subtree')
    else:
        need(not new and req['statement_node_id'] in retired,'E_DIFF','deletion must retire exactly selected subtree; no ID reuse')
    need(not(set(oldreg['live'])&set(new)) and not(set(oldreg['retired'])&set(new)),'E_DIFF','new identity may not rebind accepted ID')
    need(set(r['live'])==(set(oldreg['live'])-set(retired))|set(new),'E_DIFF','exact preserved and retired identity partition')
    # Port identity/edge ordering stays in canonical source; edit did not edit declarations.
    return b,r,{'operation':'insert_statement'if ins else'delete_statement','definition_id':f,'block_id':req['block_id'],'index':j,'old_statement_sha256':None if ins else sha(z),'new_statement_sha256':sha(z)if ins else None,'inserted_statement_id':next((i for i in new if r['live'][i]['kind']=='stmt'and tuple(r['live'][i]['path'])==path+(j,)),None),'retired_node_ids':sorted(retired,key=base.tn.serial),'allocated_node_ids':new,'shifted_node_ids':sorted(shifted,key=base.tn.serial),'old_node_count':len(oldreg['live']),'new_node_count':len(r['live']),'unaffected_identities_preserved':True,'unrelated_statement_order_preserved':True}

class Engine(base.Engine):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        p=Path(__file__).resolve();self.components['stable_statement_editor']=p;self.pins['stable_statement_editor']=file_sha(p);self.verify_pins()

class Profile(base.DirectProfile):
    def __init__(self,policy,core=base.bn.CORE,core_sha=base.bn.CORE_SHA):
        self.policy=policy;self.engine=Engine(policy,core,core_sha)
    def initialize(self,s):
        g,r=super().initialize(s);return g,{**r,'editor_profile':PROFILE}
    def verify_snapshot(self,s):
        need(s['relation_report']['editor_profile']==PROFILE,'E_STORE','exact stable statement authority')
        return super().verify_snapshot({**s,'relation_report':{**s['relation_report'],'editor_profile':base.PROFILE}})
    def plan(self,s,req):
        if req.get('op') not in OPS:
            b,p,r=super().plan(s,req);r={**r,'editor_profile':PROFILE};r.pop('preview_token');r['preview_token']=sha(r);return b,p,r
        b,r,c=edit(s,req);p=self.engine.prepare(b,s['revision']+1)
        # The real independent checked IR must actually include the edited owner.
        tr=self.engine.call(self.engine.lower(b),s['revision']+1,'translate')
        need(tr['checked_ir_sha256']==p['check']['checked_ir_sha256']and sha(tr['ir'])==tr['checked_ir_sha256'],'E_PIN','actual exact independent typed transport')
        need(c['definition_id'] in {v['id']for v in tr['ir']['functions']},'E_PENDING','edited definition is not actually linked/checked')
        report={'schema':'bind-flat-preview-v1','editor_profile':PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':c,'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r}
        report['preview_token']=sha(report);return b,p,report
