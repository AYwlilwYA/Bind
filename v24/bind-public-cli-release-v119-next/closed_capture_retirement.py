"""Isolated bounded private closed-capture retirement planner.

No runtime or publication authority here. Existing exact Project, actual
closed proof and independent Gate are required by the eventual adapter.
"""
import copy
import standard_direct_large as direct
import standard_locked_project as locked
import standard_local_closed_editor as editor
import closed_capture_signature as capture
from flat_profile import need,sha,canon,pin,at
up,bn,tn=direct.up,direct.bn,direct.tn
OP='standard_signature_delete_v1'
DRAFT='bind-closed-capture-signature-delete-draft-v1'

def leaf_i64(x):
    return type(x)is dict and set(x)=={'op','value'} and x['op']=='const' and type(x['value'])is int and -2**63<=x['value']<2**63

def draft(s,d):
    bn.exact(d,('definition_id','expected_definition_sha','port_id'))
    f=d['definition_id'];pid=d['port_id'];ds=direct.canonical_defs(s);proof=capture.root_proof(s)
    need(pid not in s['source']['retired_ports'],'E_ID_RETIRED','stable port already retired')
    need(f in ds and sha(ds[f])==d['expected_definition_sha'],'E_STALE','exact canonical definition fingerprint')
    fn=ds[f];need(pid in fn['ports'] and fn['ports'][pid]['type']=='i64','E_TYPE','exact owned live i64 port')
    v,_=direct.compat(s);src,orig,defs,r,pr=up.state(v)
    need(capture.own(s,f) and f in proof['reachable_defs'] and f!=proof['root'],'E_SCOPE','reachable private app-owned definition')
    app=next(p for p in src['packages']if p['id']+'@'+p['version']==f.split('::',1)[0]);need(f.split('::',1)[1] not in app.get('exports',[]),'E_SCOPE','exported signature cannot retire')
    rel=up.refs(src,orig,defs,r,pr,f);need(rel['closures'] and not rel['type_refs'],'E_DYNAMIC','exact closure construction without external target type migration')
    need(any(f in ts for ts in proof['interface_targets'].values()),'E_DYNAMIC','explicit actual finite callable target required')
    rows=capture.exact_capture_rows(proof);want={k for k,z in rows.items()if z['target']==f};found=set();oldops=set();calls=[];closures=[]
    def row(z,field,key,isclosure):
        i=z[field];loc=tn.resolve(r,i);owner=loc['definition_id'];path=tuple(loc['path']);k=(owner,path)
        need(capture.own(s,owner)and owner in proof['reachable_defs'],'E_SCOPE','only checked app-owned site, not locked or unreachable')
        x=direct.canon_node(s,i);need(x['op']==('closure'if isclosure else 'call')and x['target']==f,'E_PIN','actual exact stable target')
        es=capture.exact_source_edge_rows(x,owner,path,r,key);ids=[a['port_id']for a in es];need(pid in ids,'E_DYNAMIC'if isclosure else 'E_BIND','retiring port must already be captured at every closure and explicit call')
        pos=ids.index(pid);e=es[pos];val=x[key][pos]['value']
        need(leaf_i64(val),'E_SCOPE','only explicit by-value i64 literal can be retired, never alias/read/computation')
        q={'owner':owner,'path':list(path),field:i,'old_node_sha':sha(x),'removed_port_id':pid,'removed_evaluation_index':pos,'argument_node_id':e['argument_node_id'],'old_argument_sha':sha(val),'argument_value':copy.deepcopy(val),'old_evaluation_edges':es,'surviving_ordered_port_ids':[a for a in ids if a!=pid],'surviving_argument_node_ids':[a['argument_node_id']for a in es if a['port_id']!=pid]}
        if isclosure:
            need(k in want,'E_DYNAMIC','actual independently proved closure site required')
            w=rows[k];need(set(ids)==set(w['captured_ports'])and len(ids)==len(w['refs'])==len(w['edges'])and w['refs'][pos]==-1,'E_DYNAMIC','actual removed capture proven by-value; no alias removal')
            q.update(old_alias_modes=copy.deepcopy(w['refs']),old_checked_slots=copy.deepcopy(w['edges']),exposed_port_ids=sorted(set(fn['ports'])-set(ids)));found.add(k)
        else:need(set(ids)==set(fn['ports']),'E_BIND','exact existing static call ports')
        oldops.add(e['argument_node_id']);return q
    for z in rel['calls']:calls.append(row(z,'call_node_id','args',False))
    for z in rel['closures']:closures.append(row(z,'node_id','captures',True));closures[-1]['closure_node_id']=closures[-1].pop('node_id')
    need(found==want,'E_DYNAMIC','all proved capture sites covered')
    refs=[]
    for i,z in r['live'].items():
        if z['definition_id']!=f:continue
        x=at(fn,z['path'])
        if z['kind']=='stmt' and type(x)is dict:need(x.get('target')!=pid,'E_DYNAMIC','mutable retiring port')
        if z['kind']!='expr' or i in oldops or type(x)is not dict or x.get('op')!='ref'or x.get('id')!=pid:continue
        # Reject references inside any invocation or captured/direct edge, so
        # surviving body rewires do not alter an existing binding or alias.
        path=tuple(z['path'])
        for n in range(1,len(path)):
            parent=at(fn,path[:n])
            if type(parent)is dict:need(parent.get('op')not in ('call','closure','invoke'),'E_SCOPE','explicit body leaf only, not old call/capture/invoke binding')
        refs.append({'node_id':i,'path':z['path'],'old_node_sha':sha(x)})
    return {'schema':DRAFT,'program':pin(s),'design':copy.deepcopy(d),'retiring_port':{'port_id':pid,**copy.deepcopy(fn['ports'][pid])},'display_index':fn['port_display_order'].index(pid),'sites':calls,'closure_sites':closures,'body_references':refs,'original_closed_proof_sha256':sha(proof),'scope':'explicit all non-effectful literal edge removals, all surviving references, exact exposed interface'}

def removals(rows,values,key):
    by={z[key]:z for z in rows};got=set()
    need(type(values)is list,'E_EDIT','explicit site removal list')
    for x in values:
        bn.exact(x,(key,'old_node_sha','argument_node_id','old_argument_sha'));i=x[key]
        need(i in by and i not in got and all(x[k]==by[i][k]for k in ('old_node_sha','argument_node_id','old_argument_sha')),'E_STALE','exact unique actual edge removal');got.add(i)
    need(got==set(by),'E_PENDING','authorize every actual argument/capture removal')

def edit(s,req):
    bn.exact(req,('op','design','draft_sha256','removals','closure_removals','body_replacements'));need(req['op']==OP,'E_EDIT','existing explicit retirement operation')
    d=draft(s,req['design']);need(sha(d)==req['draft_sha256'],'E_STALE','exact retirement draft')
    removals(d['sites'],req['removals'],'call_node_id');removals(d['closure_sites'],req['closure_removals'],'closure_node_id')
    f=d['design']['definition_id'];pid=d['design']['port_id'];fn=direct.canonical_defs(s)[f];rb={z['node_id']:z for z in d['body_references']};vals={}
    need(type(req['body_replacements'])is list,'E_EDIT','explicit body replacements')
    for x in req['body_replacements']:
        bn.exact(x,('node_id','old_node_sha','value'));i=x['node_id'];need(i in rb and i not in vals and x['old_node_sha']==rb[i]['old_node_sha'],'E_STALE','exact stable body reference')
        n=x['value'];need(editor.scalar(n,fn['ports'])=='i64'and not(n.get('op')=='ref'and n.get('id')==pid),'E_TYPE','explicit i64 literal or different live owned input');vals[i]=copy.deepcopy(n)
    need(set(vals)==set(rb),'E_PENDING','every surviving retired-port reference explicitly replaced')
    b=copy.deepcopy(s['source']);bd=direct.defs_raw(b);r=copy.deepcopy(s['relation_report']['identity_registry']);r0=s['relation_report']['identity_registry']
    for i,x in vals.items():p=rb[i]['path'];at(bd[f],p[:-1])[p[-1]]=x
    sites=sorted([('args',z,'call_node_id')for z in d['sites']]+[('captures',z,'closure_node_id')for z in d['closure_sites']],key=lambda q:len(q[1]['path']),reverse=True)
    byowner={}
    for key,z,idkey in sites:
        owner=z['owner'];p=tuple(z['path']);j=z['removed_evaluation_index'];x=at(bd[owner],p)
        need(x[key][j]['port_id']==pid and x[key][j]['value']==z['argument_value'],'E_DIFF','exact old literal edge')
        x[key].pop(j);byowner.setdefault(owner,[]).append((p,key,j))
    oldp=bd[f]['ports'].pop(pid);bd[f]['port_display_order'].remove(pid)
    b['retired_ports'][pid]={'definition_id':f,'name':oldp['abi_name'],'type':oldp['type'],'retired_revision':s['revision']+1}
    # Exact whole-source inverse in original coordinate space.
    inv=copy.deepcopy(b);idf=direct.defs_raw(inv);idf[f]['ports'][pid]=copy.deepcopy(oldp);idf[f]['port_display_order'].insert(d['display_index'],pid);del inv['retired_ports'][pid]
    for key,z,idkey in reversed(sites):at(idf[z['owner']],z['path'])[key].insert(z['removed_evaluation_index'],{'port_id':pid,'value':copy.deepcopy(z['argument_value'])})
    for i,z in rb.items():p=z['path'];at(idf[f],p[:-1])[p[-1]]={'op':'ref','id':pid}
    need(canon(inv)==canon(s['source']),'E_DIFF','entire canonical inverse differs')
    retired=[];shifted=[]
    for i,z in list(r['live'].items()):
        old=tuple(z['path']);new=list(old);dead=False
        for p,key,j in byowner.get(z['definition_id'],[]):
            n=len(p)
            if len(old)>n+1 and old[:n]==p and old[n]==key:
                k=old[n+1];need(type(k)is int,'E_STORE','exact original ordered edge coordinate')
                if k==j:dead=True;break
                if k>j:new[n+1]=k-1
        if dead:del r['live'][i];r['retired'].append(i);retired.append(i)
        elif tuple(new)!=old:z['path']=new;shifted.append(i)
    need(set(retired)=={z['argument_node_id']for _,z,_ in sites},'E_DIFF','only explicitly removed leaf operands retired')
    w,pr,_=direct.wire_from_direct(b);need(not up.reindex(w,r) and set(r['live'])==set(r0['live'])-set(retired)and r['next_id']==r0['next_id'] and b['next_port_serial']==s['source']['next_port_serial'],'E_DIFF','no unrelated identity change or allocation')
    ix={tn.loc(z):i for i,z in r['live'].items()}
    for key,z,idkey in sites:
        loc=r['live'][z[idkey]];p=tuple(loc['path']);x=at(bd[z['owner']],p);old=direct.canon_node(s,z[idkey])
        need(x['target']==f and x[key]==[a for a in old[key]if a['port_id']!=pid] and [ix[z['owner'],p+(key,j,'value')]for j in range(len(x[key]))]==z['surviving_argument_node_ids'],'E_DIFF','surviving ordered expressions and argument NodeIDs unchanged')
    for i,x in vals.items():need(canon(at(bd[f],r['live'][i]['path']))==canon(x),'E_DIFF','same original stable body leaf')
    locked.locks.validate(b,s['relation_report']['library_lock_provenance'],direct)
    audit={'operation':'retire_private_closed_capture_port','definition_id':f,'port_id':pid,'retired_revision':s['revision']+1,'old_definition_sha256':d['design']['expected_definition_sha'],'old_display_name':oldp['name'],'old_abi_name':oldp['abi_name'],'old_type':oldp['type'],'old_display_index':d['display_index'],'sites':d['sites'],'closure_sites':d['closure_sites'],'body_replacements':[{**rb[i],'value':copy.deepcopy(x),'new_node_sha':sha(x)}for i,x in vals.items()],'retired_node_ids':sorted(retired,key=tn.serial),'shifted_node_ids':sorted(shifted,key=tn.serial),'surviving_eval_order_preserved':True,'inverse_source_exact':True}
    return b,r,d,audit

def verify_actual(s,b,r,d,audit,prepared,old_prepared):
    old=capture.root_proof(s);new=prepared['proof'];f=audit['definition_id'];pid=audit['port_id']
    need(old_prepared['proof']==old and old_prepared['source_sha256']==sha(s['source'])and prepared['source_sha256']==sha(b)and new['source_sha256']==sha(b),'E_PIN','actual independently re-prepared old/new source')
    need(all(new[k]==old[k]for k in capture.UNCHANGED),'E_DYNAMIC','same finite callable targets, exposed root and effects')
    need({tuple(x)for x in new['immutable_captured_ports']}=={tuple(x)for x in old['immutable_captured_ports']}-{(f,pid)},'E_DYNAMIC','only explicit retired literal capture target loses immutable marker')
    oldrows=capture.exact_capture_rows(old);newrows=capture.exact_capture_rows(new)
    oldr=s['relation_report']['identity_registry'];ix={tn.loc(v):i for i,v in oldr['live'].items()}
    changed={(z['owner'],tuple(z['path'])):z for z in d['closure_sites']}
    olds={g['id']:[p['id']for p in g['ports']]for g in old_prepared['ir']['functions']};news={g['id']:[p['id']for p in g['ports']]for g in prepared['ir']['functions']}
    oldnames=capture.slot_names(s['source'],f);newnames=capture.slot_names(b,f)
    need(set(oldnames.values())==set(olds[f]) and set(newnames.values())==set(news[f]),'E_PIN','actual old/new checked ABI port names')
    found=set()
    for key,a in oldrows.items():
        node=ix.get(key);need(node in r['live'],'E_PIN','original closure construction retained')
        loc=r['live'][node];nk=(loc['definition_id'],tuple(loc['path']));need(nk in newrows and nk not in found,'E_PIN','exact remapped closure path');found.add(nk);z=newrows[nk]
        if key not in changed:
            # First bounded subset: only path shift is admitted for unrelated
            # closure sites; a numeric alias slot change elsewhere refuses.
            need({**a,'path':loc['path']}==z,'E_DYNAMIC','unrelated actual closure proof altered');continue
        site=changed[key];j=site['removed_evaluation_index'];allow=[e['port_id']for e in site['old_evaluation_edges']]
        need(a['target']==z['target']==f and z['captured_ports']==sorted(set(a['captured_ports'])-{pid}) and a['refs'][j]==-1 and len(z['refs'])==len(a['refs'])-1,'E_DYNAMIC','only verified by-value capture removed')
        oldedge=[olds[f][i]for i in a['edges']];need(oldedge==[oldnames[i]for i in allow] and [news[f][i]for i in z['edges']]==oldedge[:j]+oldedge[j+1:],'E_PIN','actual old ordered surviving ABI capture slots')
        alias=lambda a,table:[-1 if i==-1 else table[i]for i in a]
        oldalias=alias(a['refs'],olds[key[0]]);need(alias(z['refs'],news[key[0]])==oldalias[:j]+oldalias[j+1:],'E_DYNAMIC','existing alias modes and inputs retained')
        need(set(newnames)-set(z['captured_ports'])==set(site['exposed_port_ids']),'E_DYNAMIC','exposed callable interface changed')
    need(found==set(newrows),'E_DYNAMIC','no new/removed unrelated closure construction')
    return True
