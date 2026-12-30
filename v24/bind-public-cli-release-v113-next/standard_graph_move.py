"""Stable graph relocation and display order. Existing ordinary source authority only."""
from __future__ import annotations
import copy
from pathlib import Path
from flat_profile import need,pin,sha,canon,at,file_sha
import standard_signature_lifecycle as prev
from standard_signature_lifecycle import base,v,previous,EXACT,prefix
import standard_control_clipboard_project as clip
import standard_statement_project as st
PROFILE='standard-0.1-workbench-direct-graph-move'
MOVE='standard_statement_move_v1'
ORDER='standard_port_display_reorder_v1'
HISTORY='bind-standard-graph-move-history-v1'
MAX_HISTORY=128

def lexical(s,f):
    fn=base.canonical_defs(s)[f];r=s['relation_report']['identity_registry'];rows={tuple(z['path']):(i,z['kind'])for i,z in r['live'].items()if z['definition_id']==f};out={};seen=set()
    # Strict lexical subset. No shared unknown capture/escaping type or inferred
    # branch join binding. Parameters are direct identities; local declarations
    # and their writes/read uses are independently resolved to stable NodeIDs.
    declarations={}
    def mark(p,kind,detail):
        need(p in rows and rows[p][1]==kind,'E_STORE','exact stable lexical semantic node');i=rows[p][0];need(i not in out,'E_DIFF','duplicate lexical event');out[i]=detail
    def expr(p,env):
        for q,(i,k)in rows.items():
            if k!='expr'or not prefix(p,q):continue
            need(i not in seen,'E_DIFF','lexical expression visited twice');seen.add(i);x=at(fn,q)
            need(x['op']not in ('closure','invoke','attempt'),'E_SCOPE','unknown callable/early-exit expression cannot be moved under ordinary lexical proof')
            if x['op']=='ref':
                n=x['id'];need(n in env,'E_SCOPE','unproved lexical reference across source/destination control scope')
                mark(q,'expr',{'access':'read','binding':env[n]})
    def decl(n,q,kind,env):
        need(isinstance(n,str)and n not in fn['ports']and n not in {z['abi_name']for z in fn['ports'].values()}and n not in declarations,'E_SCOPE','ambiguous shadow/branch join local binding')
        i=rows[q][0];declarations[n]=i;env[n]={'kind':'local','node_id':i};mark(q,kind,{'access':'declare','binding':env[n]})
    def block(body,p,env,loops):
        env=dict(env)
        for j,x in enumerate(body):
            q=p+(j,);op=x['op']
            if op=='bind':
                expr(q+('value',),env);n=x['target']
                if n in env:
                    need(env[n]['kind']=='local','E_SCOPE','mutable formal input scope not proven')
                    mark(q,'stmt',{'access':'write','binding':env[n]})
                else:decl(n,q,'stmt',env)
            elif op=='activate':
                need(x['mode']in ('once','keep'),'E_SCOPE','ordinary existing control only')
                expr(q+('cond',),env)
                block(x['body'],q+('body',),env,loops+([rows[q][0]]if x['mode']=='keep'else[]))
                if 'else'in x:block(x['else'],q+('else',),env,loops)
            elif op=='match':
                expr(q+('value',),env)
                for tag,arm in sorted(x['cases'].items()):
                    q2=q+('cases',tag);ae=dict(env)
                    if 'bind'in arm:
                        n=arm['bind'];need(n not in ae,'E_SCOPE','payload shadow scope not proven');decl(n,q2+('bind',),'binder',ae)
                    block(arm['body'],q2+('body',),ae,loops)
            elif op in ('break','continue'):
                need(loops,'E_SCOPE','exact enclosing loop target required');mark(q,'stmt',{'access':op,'target_loop_node_id':loops[-1]})
            elif op=='end':
                need('target'not in x,'E_SCOPE','unproved nonlocal exit target');expr(q+('value',),env);mark(q,'stmt',{'access':'end','definition_id':f,'reason':x.get('reason')})
            else:raise base.Error('E_SCOPE','runtime/effect transfer outside ordinary lexical move scope')
    block(fn['body'],('body',),{i:{'kind':'port','port_id':i}for i in fn['ports']},[])
    need(seen=={i for i,k in rows.values()if k=='expr'},'E_DIFF','exact lexical expression coverage')
    return out

def order_edit(s,req):
    EXACT(req,('op','definition_id','expected_definition_sha','port_display_order'))
    f=req['definition_id'];ds=base.canonical_defs(s);need(f in ds and sha(ds[f])==req['expected_definition_sha'],'E_STALE','exact canonical definition')
    fn=ds[f];new=req['port_display_order'];old=fn['port_display_order'];need(isinstance(new,list)and all(isinstance(i,str)for i in new)and len(new)==len(set(new))and set(new)==set(old),'E_EDIT','exact permutation of all live stable PortIDs')
    need(new!=old,'E_EDIT','display permutation must change presentation')
    b=copy.deepcopy(s['source']);base.defs_raw(b)[f]['port_display_order']=list(new)
    w0,_,_=base.wire_from_direct(s['source']);w1,_,_=base.wire_from_direct(b)
    need(canon(w0)==canon(w1),'E_DIFF','presentation reorder changed wire or actual ABI')
    inv=copy.deepcopy(b);base.defs_raw(inv)[f]['port_display_order']=copy.deepcopy(old);need(canon(inv)==canon(s['source']),'E_DIFF','unrelated canonical object changed')
    return b,copy.deepcopy(s['relation_report']['identity_registry']),{'operation':'reorder_port_display','definition_id':f,'old_display_order':old,'new_display_order':new,'wire_sha256':sha(w0),'machine_wire_unchanged':True,'all_node_ids_preserved':True,'ordered_call_edges_unchanged':True}

def move(s,req):
    EXACT(req,('op','source_block_id','source_block_sha','first_statement_id','last_statement_id','destination_block_id','destination_block_sha','previous_statement_id','next_statement_id'))
    v.allowed(s);f,S,old,srows=st.block(s,req['source_block_id']);g,T,target,trows=st.block(s,req['destination_block_id'])
    need(f==g,'E_SCOPE','moving between owners requires explicit interface migration; use copy with bindings')
    need(sha(old)==req['source_block_sha'] and sha(target)==req['destination_block_sha'],'E_STALE','exact source/destination block fingerprints')
    ss=[z['statement_id']for z in srows];ts=[z['statement_id']for z in trows];a,b=req['first_statement_id'],req['last_statement_id']
    need(a in ss and b in ss and ss.index(a)<=ss.index(b),'E_EDIT','exact contiguous selected ordered statements')
    lo,hi=ss.index(a),ss.index(b)+1;n=hi-lo;need(n<=32,'E_RESOURCE','bounded statement move')
    slots=[j for j in range(len(ts)+1)if (ts[j-1]if j else None)==req['previous_statement_id']and (ts[j]if j<len(ts)else None)==req['next_statement_id']]
    need(len(slots)==1,'E_STALE','exact destination adjacent stable anchors');j0=slots[0]
    need(not(len(T)>len(S)and prefix(S,T)and type(T[len(S)])is int and lo<=T[len(S)]<hi),'E_SCOPE','cannot move graph into its own descendant')
    if S==T:need(not lo<=j0<=hi,'E_EDIT','destination must be outside selected range')
    before=lexical(s,f)
    source=copy.deepcopy(s['source']);fn=base.defs_raw(source)[f];reg=copy.deepcopy(s['relation_report']['identity_registry']);orig=copy.deepcopy(reg)
    raw=at(fn,S);slice_=copy.deepcopy(raw[lo:hi]);need(len(canon(slice_))<=65536,'E_RESOURCE','bounded complete source move')
    del raw[lo:hi];selected={}
    for i,z in reg['live'].items():
        p=tuple(z['path'])
        if z['definition_id']!=f or not(prefix(S,p)and len(p)>len(S)):continue
        k=p[len(S)];need(type(k)is int,'E_STORE','ordered source block index')
        if lo<=k<hi:selected[i]=(k-lo,*p[len(S)+1:])
        elif k>=hi:z['path']=list(S+(k-n,)+p[len(S)+1:])
    need(selected and len(selected)<=1024,'E_RESOURCE','bounded exact moved semantic identities')
    T1=tuple(reg['live'][req['destination_block_id']]['path']);j=j0-n if S==T and j0>hi else j0
    dest=at(fn,T1);need(0<=j<=len(dest),'E_DIFF','destination gap after removal')
    dest[j:j]=slice_
    for i,z in reg['live'].items():
        if z['definition_id']!=f:continue
        if i in selected:z['path']=list(T1+(j+selected[i][0],)+selected[i][1:]);continue
        p=tuple(z['path'])
        if len(p)>len(T1)and prefix(T1,p):
            k=p[len(T1)];need(type(k)is int,'E_STORE','ordered destination block index')
            if k>=j:z['path']=list(T1+(k+n,)+p[len(T1)+1:])
    inv=copy.deepcopy(source);ifn=base.defs_raw(inv)[f];del at(ifn,T1)[j:j+n];at(ifn,S)[lo:lo]=slice_
    need(canon(inv)==canon(s['source']),'E_DIFF','exact inverse proves only graph relocation')
    wire,_,_=base.wire_from_direct(source);new=base.up.reindex(wire,reg);need(not new and set(reg['live'])==set(orig['live']) and reg['retired']==orig['retired']and reg['next_id']==orig['next_id'],'E_DIFF','move must not allocate, retire or rebind identity')
    candidate={**s,'source':source,'relation_report':{**s['relation_report'],'identity_registry':reg}}
    after=lexical(candidate,f);need(canon(before)==canon(after),'E_SCOPE','move would change a local/formal read/write or enclosing control-transfer target')
    for i in selected:
        o=orig['live'][i];z=reg['live'][i]
        need(o['kind']==z['kind']and canon(at(base.canonical_defs(s)[f],o['path']))==canon(at(fn,z['path'])),'E_DIFF','moved semantic object content changed')
    changes=[{'node_id':i,'kind':orig['live'][i]['kind'],'old_path':orig['live'][i]['path'],'new_path':z['path']}for i,z in reg['live'].items()if z['path']!=orig['live'][i]['path']]
    audit={'operation':'move_statement_range','definition_id':f,'source_block_id':req['source_block_id'],'destination_block_id':req['destination_block_id'],'source_range':[lo,hi],'destination_index':j,'selected_statement_ids':ss[lo:hi],'moved_node_ids':sorted(selected,key=base.tn.serial),'allocated_node_ids':[],'retired_node_ids':[],'changed_paths':sorted(changes,key=lambda z:base.tn.serial(z['node_id'])),'lexical_binding_control_sha256':sha(before),'lexical_fact_count':len(before),'internal_slice_sha256':sha(slice_),'unchanged_binding_and_transfer_targets':True,'scope':'same owner explicit relocation; changed control/ordering may alter runtime; approved independent Gate required'}
    return source,reg,audit

def history(s):
    h=s['relation_report']['graph_edits'];EXACT(h,('schema','items'));need(h['schema']==HISTORY and isinstance(h['items'],list)and len(h['items'])<=MAX_HISTORY,'E_STORE','exact bounded graph relocation history')
    r=s['relation_report']['identity_registry'];known=set(r['live'])|set(r['retired']);last=1
    for z in h['items']:
        EXACT(z,('revision','predecessor','action'));a=z['action']
        need(type(z['revision'])is int and last<z['revision']<=s['revision'] and z['predecessor']['store_id']==s['store_id'] and z['predecessor']['revision']==z['revision']-1,'E_STORE','exact move/reorder accepted revision')
        last=z['revision']
        if a['operation']=='move_statement_range':
            need(set(a['moved_node_ids'])<=known and not a['allocated_node_ids']and not a['retired_node_ids']and a['unchanged_binding_and_transfer_targets']is True,'E_STORE','stable moved graph history')
        elif a['operation']=='reorder_port_display':need(set(a['old_display_order'])==set(a['new_display_order'])and a['machine_wire_unchanged']is True,'E_STORE','exact display permutation history')
        else:raise base.Error('E_STORE','unknown graph edit history')
    return h

def query(s,req):
    rel=req.get('relation')
    if rel=='standard-statement-move-draft':
        EXACT(req,('relation','design'),('max_bytes',));need('op'not in req['design'],'E_EDIT','explicit move design without op');_,_,a=move(s,{'op':MOVE,**req['design']});out={'ok':True,'program':pin(s),'draft':a}
    elif rel=='standard-graph-edit-history':
        EXACT(req,('relation',),('max_bytes',));out={'ok':True,'program':pin(s),'history':history(s)}
    else:return prev.query(s,req)
    n=req.get('max_bytes',65536);need(type(n)is int and 512<=n<=262144 and len(canon(out))+1<=n,'E_BUDGET','bounded exact graph edit query');return out

class Engine(prev.Engine):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);p=Path(__file__).resolve();self.components['graph_relocation_editor']=p;self.pins['graph_relocation_editor']=file_sha(p);self.verify_pins()
class Profile(prev.Profile):
    def __init__(self,policy,core=base.bn.CORE,core_sha=base.bn.CORE_SHA):
        self.policy=policy;self.engine=Engine(policy,core,core_sha)
    def initialize(self,s):
        g,r=super().initialize(s);return g,{**r,'editor_profile':PROFILE,'graph_edits':{'schema':HISTORY,'items':[]}}
    def verify_snapshot(self,s):
        need(s['relation_report']['editor_profile']==PROFILE,'E_STORE','exact graph relocation authority');history(s)
        return super().verify_snapshot({**s,'relation_report':{**s['relation_report'],'editor_profile':prev.PROFILE}})
    def plan(self,s,req):
        if req.get('op')not in (MOVE,ORDER):
            b,p,r=super().plan(s,req);r={**r,'editor_profile':PROFILE,'graph_edits':copy.deepcopy(history(s))};r.pop('preview_token');r['preview_token']=sha(r);return b,p,r
        b,r,a=move(s,req)if req['op']==MOVE else order_edit(s,req);h=copy.deepcopy(history(s));need(len(h['items'])<MAX_HISTORY,'E_RESOURCE','graph edit history limit');h['items'].append({'revision':s['revision']+1,'predecessor':pin(s),'action':a})
        p=self.engine.prepare(b,s['revision']+1);tr=self.engine.call(self.engine.lower(b),s['revision']+1,'translate')
        need(tr['checked_ir_sha256']==p['check']['checked_ir_sha256']and sha(tr['ir'])==tr['checked_ir_sha256'],'E_PIN','actual independently checked graph transport')
        if req['op']==ORDER:
            need(tr['checked_ir_sha256']==s['gate']['checked']['checked_ir_sha256'],'E_DIFF','presentation-only change altered actual independent checked IR')
            a['checked_ir_unchanged']=True
        else:
            live={x['id']for x in tr['ir']['functions']};need(a['definition_id']in live,'E_PENDING','moved owner actually linked/checked')
        report={'schema':'bind-flat-preview-v1','editor_profile':PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':a,'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r,'definition_lifecycle':copy.deepcopy(v.metadata(s)),'original_definition_retirements':copy.deepcopy(previous.history(s)),'clipboard_pastes':copy.deepcopy(clip.history(s)),'static_port_retirements':copy.deepcopy(prev.history(s)),'graph_edits':h}
        report['preview_token']=sha(report);return b,p,report
