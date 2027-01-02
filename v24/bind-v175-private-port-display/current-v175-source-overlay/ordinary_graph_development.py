"""Graph-first daily development on existing ordinary GraphMove authority.
One bounded expression replacement, and exact discovery of existing operations.
No new public profile, language primitive, engine pin or policy grant.
"""
import copy
from pathlib import Path
from flat_profile import need,pin,sha,canon,at,file_sha
import ordinary_graph_operator as prior
import standard_direct_large as direct
import standard_graph_move as move
import standard_statement_project as statements

OP='standard_replace_expression_v1'
RECIPE_OP='standard_signature_add_recipe_v1'
RELATIONS=('standard-development-capabilities','standard-development-options','standard-signature-recipe')
MAX_RECIPE_SITES=256
MAX_EXPRESSION_BYTES=8192
supports_config=prior.supports_config
def choose_profile(c,original,op):
    if op not in (OP,RECIPE_OP):return prior.choose_profile(c,original)
    if op==OP and c.get('edit_profile')==prior.locked.PROFILE:
        need(supports_config(c)and original is prior.locked.LockedDirectProfile,'E_SCOPE','exact original ordinary locked app editor required')
        return LockedProfile
    need(supports_config(c) and c['edit_profile']==move.PROFILE and original is move.Profile,
         'E_SCOPE','exact ordinary default GraphMove development editor required')
    return Profile

def capability(s,req):
    direct.bn.exact(req,('relation',),('max_bytes',))
    out={'ok':True,'program':pin(s),'relation':req['relation'],
         'workflow':'query stable IDs and hashes; draft if required; preview explicit request; commit exact preview token and prior ProgramPin; select returned successor Pin',
         'operations':[
          {'task':'replace existing expression subtree','operation':OP,'query':'standard-development-options','scope':'one owned expression; root keeps NodeID; old descendants retired, new descendants get fresh IDs; actual checker and Gate'},
          {'task':'edit literal/ref or expand existing leaf','operation':'standard_replace_leaf_v1 / standard_replace_node_v1','query':'node','scope':'old expression must be literal/ref; explicit canonical value'},
          {'task':'change i64 comparison without rebuilding operands','operation':prior.OP,'query':'standard-edit-options','scope':'two unchanged direct formal/literal i64 operands; all NodeIDs retained'},
          {'task':'insert/delete statement','operation':'standard_statement_insert_v1 / standard_statement_delete_v1','query':'standard-block','scope':'exact BlockID+hash, two actual adjacency anchors or exact selected StatementID+hash; existing pure statements'},
          {'task':'move ordered statements','operation':'standard_statement_move_v1','query':'standard-statement-move-draft','scope':'same definition, exact contiguous range and destination adjacency; lexical/transfer proof'},
          {'task':'add parameter','operation':'standard_signature_add_v1 / '+RECIPE_OP,'query':'standard-signature-draft / standard-signature-recipe','scope':'exact DefID; explicit per-call values or uniform literal/old-PortID copy recipe for all private static sites; no guessed arguments or dynamic targets'},
          {'task':'delete parameter','operation':'standard_signature_delete_v1','query':'standard-signature-delete-draft','scope':'private ordinary static definition, explicit all call removals and body references; safe argument expressions'},
          {'task':'add private function','operation':'standard_definition_add_v1','query':'standard-definition-add-draft','scope':'explicit signature/body and connected existing same-package expression leaves'},
          {'task':'delete new private function','operation':'standard_definition_delete_v1','query':'standard-definition-delete-draft','scope':'previously created private member, explicit replacement of all admitted static call sites'},
          {'task':'retire original private function by equivalent migration','operation':'standard_existing_definition_retire_v1','query':'standard-existing-definition-retirement-draft','scope':'exact admissible original private static function and equivalent replacement mapping'},
          {'task':'rename function/port display or reorder port display','operation':'standard_definition_display_rename_v1 / standard_port_display_rename_v1 / standard_port_display_reorder_v1','query':'standard-definition-identity / standard-ports','scope':'presentation only; original stable identities and machine ABI retained'},
          {'task':'copy/paste local graph','operation':'standard_paste_graph_v1','query':'standard-copy-graph / standard-paste-graph-draft','scope':'same accepted workspace; explicit external and local bindings, fresh pasted IDs; no copied approval'}
         ],
         'request_fields_besides_op':{
          OP:'node_id old_node_sha value','standard_replace_leaf_v1':'node_id old_node_sha value','standard_replace_node_v1':'node_id old_node_sha value',
          prior.OP:'node_id old_node_sha new_operator',
          'standard_statement_insert_v1':'block_id old_block_sha previous_statement_id next_statement_id statement',
          'standard_statement_delete_v1':'block_id old_block_sha statement_node_id old_statement_sha',
          'standard_statement_move_v1':'source_block_id source_block_sha first_statement_id last_statement_id destination_block_id destination_block_sha previous_statement_id next_statement_id',
          'standard_signature_add_v1':'design draft_sha256 bindings',RECIPE_OP:'design draft_sha256 recipe','standard_signature_delete_v1':'design draft_sha256 removals body_replacements',
          'standard_definition_add_v1':'design draft_sha256 body connections','standard_definition_delete_v1':'design draft_sha256 replacements',
          'standard_existing_definition_retire_v1':'design draft_sha256 migrations',
          'standard_definition_display_rename_v1':'definition_id expected_definition_sha old_display_name new_display_name',
          'standard_port_display_rename_v1':'definition_id port_id expected_definition_sha name',
          'standard_port_display_reorder_v1':'definition_id expected_definition_sha port_display_order',
          'standard_paste_graph_v1':'design draft_sha256'},
         'draft_scope':'Listed operations exist in the original ordinary planner chain; each specific request may be refused. Read exact draft, user-specified changes, checker and Gate; no promised eligibility from listing.',
         'limitations':'exact single-package ordinary pure GraphMove; arbitrary exported/dynamic signature migration, host/state operations, implicit multi-package ownership or universal proof not provided'}
    return out

def options(s,req):
    direct.bn.exact(req,('relation',),('node_id','definition_id','max_bytes'))
    need(('node_id'in req)!=('definition_id'in req),'E_QUERY','select one stable node or definition')
    out={'ok':True,'program':pin(s),'relation':req['relation']}
    if 'definition_id'in req:
        f=req['definition_id'];ds=direct.canonical_defs(s);need(f in ds,'E_REFERENCE','exact owned DefID')
        out.update(definition_id=f,definition_sha256=sha(ds[f]),
            routes=['standard-ports','standard-refs','standard-signature-draft','standard-signature-recipe','standard-signature-delete-draft','standard-definition-add-draft','standard-definition-delete-draft','standard-existing-definition-retirement-draft','standard-definition-identity'],
            note='Original draft decides exact eligibility; obtain all call-site identities and explicit bindings before preview.')
        return out
    nid=req['node_id'];r=s['relation_report']['identity_registry'];loc=direct.tn.resolve(r,nid);x=direct.canon_node(s,nid)
    f=loc['definition_id'];out.update(node_id=nid,definition_id=f,kind=loc['kind'],node_sha=sha(x))
    if loc['kind']=='expr':
        out['replace_expression']={'request_template':{'op':OP,'node_id':nid,'old_node_sha':sha(x),'value':None},'scope':'explicit canonical expression; retain root NodeID, retire its former descendants, allocate fresh replacement descendants, actual checker and Gate'}
        if direct.up.leaf(x):
            out['replace_leaf']={'request_template':{'op':'standard_replace_leaf_v1','node_id':nid,'old_node_sha':sha(x),'value':None}}
        opt=prior.query_unlocked(s,{'relation':'standard-edit-options','node_id':nid})
        if opt['operator_edit_supported']:out['operator_edit']=opt['request_template'];out['allowed_operators']=opt['allowed_operators']
    elif loc['kind']=='block':
        _,_,body,_=statements.block(s,nid)
        out['insert_statement']={'request_template':{'op':'standard_statement_insert_v1','block_id':nid,'old_block_sha':sha(body),'previous_statement_id':None,'next_statement_id':None,'statement':None},
          'adjacency_query':{'relation':'standard-block','block_id':nid},'note':'Select actual adjacent StatementIDs; null only at real beginning/end (or both for empty block).'}
    elif loc['kind']=='stmt':
        parent=tuple(loc['path'][:-1]);inv={direct.tn.loc(v):i for i,v in r['live'].items()}
        bid=inv.get((f,parent));need(bid is not None and r['live'][bid]['kind']=='block','E_STORE','exact immediate statement parent block')
        _,_,body,rows=statements.block(s,bid)
        out['delete_statement']={'request_template':{'op':'standard_statement_delete_v1','block_id':bid,'old_block_sha':sha(body),'statement_node_id':nid,'old_statement_sha':sha(x)},
          'note':'Deletes selected statement subtree. Actual checker and original Gate may reject.'}
    return out

def recipe_scalar(value,t):
    return (type(value)is int and -(1<<63)<=value<(1<<63) if t=='i64'
            else type(value)is bool if t=='bool'
            else type(value)is str and len(value.encode())<=4096 if t=='text'
            else value is None if t=='unit' else False)

def expand_signature_recipe(s,design,recipe,*,locked_local=False):
    if locked_local:
        app_owner,app_orig=locked_scope(s)
    else:
        prior.require_unlocked(s)
    need(type(design)is dict and type(recipe)is dict and len(canon(recipe))<=4096,'E_INPUT','explicit bounded independent parameter recipe')
    if locked_local:
        f=design.get('definition_id');ds=direct.canonical_defs(s)
        need(type(f)is str and f in ds,'E_REFERENCE','exact existing signature target')
        need(owned(app_owner,app_orig,f),'E_SCOPE','exact app-owned signature, locked dependency is read-only')
    draft,_=direct.signature_design(s,design)
    f=design['definition_id'];ds=direct.canonical_defs(s)
    cv,_=direct.compat(s);_,orig,_,_,_=direct.up.state(cv)
    # Private same package only; do not silently change entry/exported ABI.
    entry=s['source']['entry'];need(f!=entry['package']+'@'+entry['version']+'::'+entry['def'],'E_SCOPE','entry signature needs separately approved interface migration')
    if locked_local:
        need(canon(orig)==canon(app_orig),'E_SCOPE','exact canonical app and module ownership')
        matches=[p for p in s['source']['packages']if (p['id'],p['version'])==app_owner]
        need(len(matches)==1,'E_SCOPE','exact unique original app package')
        pkg=matches[0]
    else:
        pkg=s['source']['packages'][0]
    member=f.split('::',1)[1]
    need(member not in pkg.get('exports',[]) and (orig[f]['module'] is None or member not in pkg['modules'][orig[f]['module']].get('exports',[])),'E_SCOPE','exported signature needs explicit consumer migration')
    sites=draft['sites'];need(1<=len(sites)<=MAX_RECIPE_SITES,'E_SCOPE','recipe needs 1..256 exact existing static callsites; use explicit original bindings beyond scope')
    if locked_local:
        need(all(owned(app_owner,orig,z['owner'])for z in sites),'E_SCOPE','all exact static callsites must be app-owned; cross-package consumer migration refused')
    tp=design['type'];kind=recipe.get('kind')
    if kind=='literal':
        direct.bn.exact(recipe,('kind','value'))
        need(recipe_scalar(recipe['value'],tp),'E_TYPE','literal recipe must exactly match new scalar parameter type')
        literal={'op':'const','value':copy.deepcopy(recipe['value'])};source_port=None
    elif kind=='copy_argument':
        direct.bn.exact(recipe,('kind','source_port_id'));source_port=recipe['source_port_id']
        need(type(source_port)is str and source_port in ds[f]['ports'],'E_REFERENCE','recipe source must be an exact existing target PortID')
        need(ds[f]['ports'][source_port]['type']==tp,'E_TYPE','copied old parameter type must exactly match new scalar parameter type')
    else:need(False,'E_SCOPE','explicit literal or copy_argument recipe required; use original per-site bindings for other intent')
    bindings=[];seen=set();samples=[]
    for site in sites:
        i=site['call_node_id'];owner=site['owner'];x=direct.canon_node(s,i)
        need(i not in seen and x['op']=='call' and x['target']==f and sha(x)==site['old_node_sha'],'E_STALE','exact complete original static call identity')
        seen.add(i)
        if kind=='literal':value=copy.deepcopy(literal)
        else:
            args=[a['value']for a in x['args']if a['port_id']==source_port]
            need(len(args)==1,'E_BIND','exact old stable PortID argument')
            value=args[0]
            # A copy is never a guessed rewrite or repeated computation.
            # Const or exact same-type caller formal only for the automatic
            # recipe. Complex argument or local ref needs explicit per-site choice.
            safe=(direct.up.leaf(value) and ((value['op']=='const' and recipe_scalar(value['value'],tp)) or
                   (value['op']=='ref' and value['id'] in ds[owner]['ports'] and ds[owner]['ports'][value['id']]['type']==tp)))
            need(safe,'E_SCOPE','copy recipe requires literal or matching caller formal at '+i+'; use original explicit per-site bindings')
            value=copy.deepcopy(value)
        bindings.append({'call_node_id':i,'old_node_sha':site['old_node_sha'],'value':value})
        if len(samples)<4:samples.append({'call_node_id':i,'owner':owner,'value':copy.deepcopy(value)})
    need(len(seen)==len(sites),'E_DIFF','complete unique static callsite coverage')
    expanded={'op':'standard_signature_add_v1','design':copy.deepcopy(design),'draft_sha256':sha(draft),'bindings':bindings}
    return expanded,draft,samples

def recipe_query(s,req,*,locked_local=False):
    direct.bn.exact(req,('relation','design','recipe'),('max_bytes',))
    expanded,draft,samples=expand_signature_recipe(s,req['design'],req['recipe'],locked_local=locked_local)
    return {'ok':True,'program':pin(s),'relation':req['relation'],'status':'RECIPE_READY_FOR_ORIGINAL_PREVIEW',
            'definition_id':req['design']['definition_id'],'static_call_count':len(expanded['bindings']),
            'callsite_samples':samples,'expanded_request_sha256':sha(expanded),
            'request_template':{'op':RECIPE_OP,'design':copy.deepcopy(req['design']),'draft_sha256':expanded['draft_sha256'],'recipe':copy.deepcopy(req['recipe'])},
            'scope':'explicit uniform recipe; original signature planner, actual checker and Gate/CAS required; original call evaluation order retained; not business approval'}

def query(s,req):
    rel=req.get('relation')
    if rel not in RELATIONS:return prior.query(s,req)
    budget=req.get('max_bytes',8192)
    need(type(budget) is int and 512<=budget<=65536,'E_BUDGET','max_bytes 512..65536')
    if s['relation_report'].get('editor_profile')==direct.PROFILE and 'library_lock_provenance'in s['relation_report']:
        out=locked_query(s,req)
    else:
        prior.require_unlocked(s)
        out=capability(s,req) if rel==RELATIONS[0] else recipe_query(s,req) if rel==RELATIONS[2] else options(s,req)
    need(len(canon(out))+1<=budget,'E_BUDGET','bounded development query; increase max_bytes')
    return out

def derive(s,req,guard=prior.require_unlocked):
    guard(s)
    direct.bn.exact(req,('op','node_id','old_node_sha','value'))
    need(req['op']==OP,'E_EDIT','explicit expression replacement operation')
    r0=s['relation_report']['identity_registry'];loc=direct.tn.resolve(r0,req['node_id'])
    need(loc['kind']=='expr','E_SCOPE','select an owned expression NodeID, not statement or block')
    old=direct.canon_node(s,req['node_id']);need(sha(old)==req['old_node_sha'],'E_STALE','exact old expression fingerprint')
    new=req['value'];need(type(new)is dict and type(new.get('op'))is str and len(canon(new))<=MAX_EXPRESSION_BYTES,'E_EDIT','bounded explicit canonical expression object')
    need(canon(new)!=canon(old),'E_EDIT','replacement must change selected expression')
    f=loc['definition_id'];path=tuple(loc['path']);oldsrc=s['source'];b=copy.deepcopy(oldsrc)
    at(direct.defs_raw(b)[f],path[:-1])[path[-1]]=copy.deepcopy(new)
    inv=copy.deepcopy(b);at(direct.defs_raw(inv)[f],path[:-1])[path[-1]]=copy.deepcopy(old)
    need(canon(inv)==canon(oldsrc),'E_DIFF','expression replacement changed unrelated canonical source')
    # Explicit replacement semantics, never infer old->new identity from equal
    # text or child position. Selected expression root is the stable anchor.
    r=copy.deepcopy(r0);retired=[]
    for i,v in list(r['live'].items()):
        q=tuple(v['path'])
        if v['definition_id']==f and len(q)>len(path) and q[:len(path)]==path:
            del r['live'][i];r['retired'].append(i);retired.append(i)
    wire,_,_=direct.wire_from_direct(b);allocated=direct.up.reindex(wire,r)
    descendants={i for i,v in r['live'].items() if v['definition_id']==f and len(v['path'])>len(path) and tuple(v['path'])[:len(path)]==path}
    need(set(allocated)==descendants and set(r['live'])==(set(r0['live'])-set(retired))|set(allocated),'E_DIFF','exact replaced expression identity partition')
    need(r['live'][req['node_id']]==loc and not set(allocated)&(set(r0['live'])|set(r0['retired'])),'E_DIFF','stable expression root preserved; no ID reuse')
    cs={**s,'source':b,'relation_report':{**s['relation_report'],'identity_registry':r}};guard(cs)
    need(canon(direct.canon_node(cs,req['node_id']))==canon(new),'E_DIFF','actual new canonical expression differs')
    return b,r,{'operation':'replace_expression','node_id':req['node_id'],'definition_id':f,
                'old_node_sha':sha(old),'new_node_sha':sha(new),'preserved_node_identity':True,
                'retired_node_ids':sorted(retired,key=direct.tn.serial),'allocated_node_ids':allocated,
                'unrelated_source_unchanged':True,'identity_scope':'old descendants intentionally retired; no inferred identity reuse'}

# Locked projects keep their original authority and dependency bytes. The
# same structural replacement below is shared with the original unlocked route.
LOCKED_FIXED={'add':'i64','sub':'i64','mul':'i64','div':'i64','mod':'i64','len':'i64','text_i64':'i64',
 'eq':'bool','ne':'bool','lt':'bool','le':'bool','gt':'bool','ge':'bool','and':'bool','or':'bool','not':'bool','has':'bool',
 'is_bool':'bool','is_record':'bool','is_list':'bool','is_i64':'bool','is_text':'bool','is_unit':'bool','is_ref':'bool',
 'concat':'text','i64_text':'text','bytes_text':'text','json_text':'text','join_text':'text','text_bytes':{'list':'i64'},'keys':{'list':'text'}}
def closed_type(t,depth=0,meter=None):
    if meter is None:meter=[0]
    meter[0]+=1
    if depth>32 or meter[0]>8192:return False
    if type(t)is str:return t in ('i64','bool','text','unit')
    if type(t)is not dict or len(t)!=1:return False
    k,v=next(iter(t.items()))
    if k in ('list','map'):return closed_type(v,depth+1,meter)
    return k in ('record','sum')and type(v)is dict and (k=='record'or bool(v))and all(type(n)is str and closed_type(q,depth+1,meter)for n,q in v.items())
def locked_scope(s):
    need(s['relation_report'].get('editor_profile')==direct.PROFILE and 'library_lock_provenance'in s['relation_report'],'E_SCOPE','exact original locked direct snapshot')
    prior.require_locked(s);proof=s['relation_report']['library_lock_provenance'];a=proof['app'];owner=(a['id'],a['version'])
    cv,_=direct.compat(s);_,orig,defs,reg,_=direct.up.state(cv)
    need(set(orig)==set(defs)==set(direct.canonical_defs(s)) and canon(reg)==canon(s['relation_report']['identity_registry']),'E_SCOPE','exact validated package/module ownership and stable registry')
    return owner,orig
def owned(owner,orig,f):
    z=orig.get(f);return bool(z and (z['package'],z['version'])==owner and f.startswith(owner[0]+'@'+owner[1]+'::'))
def root_type(s,f,x,depth=0,ds=None):
    # Deliberately not a second compiler. Only result types that follow from
    # exact declared interfaces, literal types or existing intrinsic rules.
    # Local slots without serialized types, Any, contextual empty list, etc.
    # do not produce a witness. The actual checked IR must also agree.
    if depth>32 or type(x)is not dict:return None
    if depth==0 and len(canon(x))>MAX_EXPRESSION_BYTES:return None
    op=x.get('op');ds=direct.canonical_defs(s)if ds is None else ds
    def sub(y):return root_type(s,f,y,depth+1,ds)
    def closed(y):return copy.deepcopy(y)if closed_type(y)else None
    if op=='const':
        z=x.get('value')
        return 'bool'if type(z)is bool else'i64'if type(z)is int and -(1<<63)<=z<1<<63 else'text'if type(z)is str else'unit'if z is None else None
    if op=='ref':return closed(ds[f]['ports'].get(x['id'],{}).get('type'))if type(x.get('id'))is str else None
    if op=='call':
        if type(x.get('target'))is not str:return None
        d=ds.get(x['target'],{});return None if d.get('type_params')or 'returns'not in d else closed(d['returns'])
    if op=='variant':return closed(x.get('type'))
    if op=='record':
        if 'type'in x:return closed(x['type'])if type(x['type'])is dict and 'map'in x['type']else None
        if type(x.get('fields'))is not dict:return None
        fields={k:sub(v)for k,v in x['fields'].items()};return {'record':fields}if all(t is not None for t in fields.values())else None
    if op=='list':
        if type(x.get('items'))is not list:return None
        ts=[sub(v)for v in x['items']]
        return {'list':ts[0]}if ts and ts[0]is not None and all(t==ts[0]for t in ts)else None
    if op!='prim':return None
    n=x.get('name');args=x.get('args')
    if type(args)is not list:return None
    if type(n)is not str:return None
    if n in LOCKED_FIXED:return copy.deepcopy(LOCKED_FIXED[n])
    if n=='select'and len(args)==3:
        a,b=sub(args[1]),sub(args[2]);return a if a is not None and a==b else None
    if not args:return None
    t=sub(args[0])
    if n=='get'and len(args)==2 and type(t)is dict:
        if 'list'in t:return t['list']
        if 'map'in t:return t['map']
        k=args[1];return t['record'].get(k.get('value'))if 'record'in t and type(k)is dict and k.get('op')=='const'and type(k.get('value'))is str else None
    if n=='put'and type(t)is dict and ('map'in t or 'list'in t):return t
    if n=='drop_key'and type(t)is dict and 'map'in t:return t
    if n=='remove'and type(t)is dict and 'list'in t:return t
    if n=='slice'and (t=='text'or type(t)is dict and 'list'in t):return t
    if n=='append'and type(t)is dict and 'list'in t and len(args)==2 and sub(args[1])==t['list']:return t
    return None
def expr_path(f,p):
    return '$/defs/'+f+'/'+('/'.join(str(x).replace('~','~0').replace('/','~1')for x in p))
def checked_type(s,ir,f,p,x,depth=0):
    need(depth<=32,'E_RESOURCE','closed root type witness nesting')
    t=root_type(s,f,x);need(t is not None and closed_type(t),'E_SCOPE','selected expression result lacks exact closed type witness; no Any or inferred local-only root')
    need(ir['schema']==5 and not ir['imports']and not ir['atomic_regions']and not ir['constraints']and all(not q['effect_mask']and not q['requires_atomic']and not q['may_pause']for q in ir['functions']),'E_SCOPE','exact independent closed pure schema5 checked IR required')
    fs={q['id']:q for q in ir['functions']};q=fs.get(f);need(q is not None,'E_SCOPE','selected owning definition not in actual checked IR')
    rows=[i for i in q['code']if i['path']==expr_path(f,p)];op=x['op'];ok=False
    if op=='prim'and x['name']in ('and','or'):
        n=x['name'];pattern=(['prim']if n=='or'else[])+['jump_false','prim','prim','jump','const']
        ok=[i['op']for i in rows]==pattern and all(i.get('primitive')=='not'for i in rows if i['op']=='prim')and type(rows[-1].get('literal'))is bool and rows[-1]['literal']==(n=='or')
    elif len(rows)==1:
        i=rows[0]
        if op=='prim':ok=i['op']=='prim'and i.get('primitive')==x['name']
        elif op=='const':ok=i['op']=='const'and canon(i.get('literal'))==canon(x['value'])
        elif op=='ref':
            port=direct.canonical_defs(s)[f]['ports'][x['id']]
            ok=i['op']=='load'and any(z['slot']==i['a']and z['id']==port['abi_name']and z['type']==t for z in q['ports'])
        elif op=='call'and i['op']=='call'and type(i['a'])is int and 0<=i['a']<len(ir['functions']):
            dst=ir['functions'][i['a']];ok=dst['id']==x['target']and not dst['type_params']and dst['returns']==t and dst['exits']==['value']
        elif op=='variant':ok=i['op']=='variant'and i.get('type')==t and i.get('case')==x['case']
        elif op=='record':ok=i['op']=='record'and i.get('literal')==sorted(x['fields'])and (i.get('type')==t if 'type'in x else 'type'not in i)
        elif op=='list':ok=i['op']=='list'and i['a']==len(x['items'])
    need(ok,'E_SCOPE','selected typed expression does not have exact recognized original checked origin')
    # When the result type depends on children, prove those precise checked
    # origins too. Fixed result intrinsics only need the real checker to
    # admit operands; not an inferred local-slot type table.
    depends=[]
    if op=='prim'and x['name']not in LOCKED_FIXED:
        n=x['name'];depends=[(('args',j),x['args'][j])for j in ([1,2]if n=='select'else[0,1]if n=='append'else[0])]
    elif op=='record'and 'type'not in x:depends=[(('fields',k),v)for k,v in x['fields'].items()]
    elif op=='list':depends=[(('items',j),v)for j,v in enumerate(x['items'])]
    for q,v in depends:checked_type(s,ir,f,p+q,v,depth+1)
    return t,{'type':t,'source_path':expr_path(f,p),'checked_pcs':[i['pc']for i in rows]}
def foreign_calls(s,f,p,owner,orig,*,candidate=False):
    # Only semantic expression nodes, never inspect literal JSON as graph.
    cv,_=direct.compat(s);_,_,ds,_,_=direct.up.state(cv);fn=direct.canonical_defs(s)[f];out=[]
    for path,k,x in direct.bn.walk(ds[f]):
        if k!='expr'or tuple(path)[:len(p)]!=p:continue
        if candidate:
            need(x.get('op')!='attempt','E_SCOPE','attempt descendants not admitted in first locked expression adapter')
            if x.get('op')=='prim':need(x.get('name')!='text_json','E_SCOPE','Any-producing text_json descendants not admitted in first locked expression adapter')
            need(x.get('op')in ('const','ref','const_int','prim','list','record','variant','call','int_binary','bit_binary','bit_unary','int_compare','shift','cast_int'),'E_SCOPE','explicit pure data expression only; no callable/host/state/role operation')
            if x.get('op')=='prim':need(x.get('name')in set(LOCKED_FIXED)|{'get','put','drop_key','append','remove','slice','select'},'E_SCOPE','explicit original pure data primitive only')
        if x.get('op')!='call':continue
        call=at(fn,list(path));target=call['target'];need(target in orig,'E_REFERENCE','unknown static target')
        if not owned(owner,orig,target):out.append(canon(call))
    return sorted(out)
def locked_query(s,req):
    owner,orig=locked_scope(s);rel=req['relation'];out={'ok':True,'program':pin(s),'relation':rel,'scope':'ordinary locked app-owned graph; existing library coordinates and bytes read-only'}
    if rel=='standard-development-capabilities':
        direct.bn.exact(req,('relation',),('max_bytes',))
        out['operations']=[
          {'task':'replace owned expression subtree with exact closed result type','operation':OP,'query':'standard-development-options','scope':'old/new root same provable closed result type; original independent checker and Gate/CAS; no new cross-package direct calls'},
          {'task':'replace existing leaf','operation':'standard_replace_leaf_v1 / standard_replace_node_v1','query':'node','scope':'original direct leaf/ref planner, unchanged dependency bytes and independent Gate'},
          {'task':'change i64 comparator','operation':prior.OP,'query':'standard-edit-options','scope':'existing bounded owned comparison'},
          {'task':'move adjacent pure app calls','operation':'standard_statement_move_v1','query':'standard-block','scope':'existing V165 exact two adjacent total pure scalar app calls; not arbitrary move'},
          {'task':'add static parameter with complete explicit callsite bindings','operation':'standard_signature_add_v1','query':'standard-signature-draft','scope':'original direct signature planner and unchanged package lock; compact recipe only unlocked'}]
        out['request_fields_besides_op']={OP:'node_id old_node_sha value'}
        out['workflow']='query current stable NodeID + SHA; preview existing request; only explicit commit after original Gate/CAS; use returned successor Pin'
        out['limitations']='unproven root result type, library-owned edit, new direct cross-package call, dynamic/host/state/role, attempt or text_json descendants, arbitrary insert/delete or compact signature recipe not admitted; no general proof of all descendant types, totality, control equivalence or all-input business behavior'
        return out
    need(rel=='standard-development-options','E_SCOPE','compact signature recipe remains original unlocked route')
    direct.bn.exact(req,('relation',),('node_id','definition_id','max_bytes'))
    need(('node_id'in req)!=('definition_id'in req),'E_QUERY','select one stable node or definition')
    if 'definition_id'in req:
        f=req['definition_id'];ds=direct.canonical_defs(s);need(f in ds,'E_REFERENCE','exact definition')
        out.update(definition_id=f,definition_sha256=sha(ds[f]),app_owned=owned(owner,orig,f))
        out['routes']=['standard-ports','standard-refs','node-list']+(['standard-signature-draft']if out['app_owned']else[])
        return out
    nid=req['node_id'];loc=direct.tn.resolve(s['relation_report']['identity_registry'],nid);f=loc['definition_id'];x=direct.canon_node(s,nid)
    out.update(node_id=nid,definition_id=f,kind=loc['kind'],node_sha=sha(x),app_owned=owned(owner,orig,f))
    if not out['app_owned']:out['reason']='locked dependency read-only';return out
    if loc['kind']!='expr':out['reason']='this adapter requires existing expression root';return out
    t=root_type(s,f,x);out['source_result_type']=t
    if t is None:out['reason']='no exact closed result type witness from this source root';return out
    out['replace_expression']={'request_template':{'op':OP,'node_id':nid,'old_node_sha':sha(x),'value':None},'scope':'root must retain exact provable closed result type; original checked IR verifies both sides at preview; descendants retired/reallocated; candidate attempt and text_json refused; descendant types/control/total equivalence are not generally proved; exact Gate/CAS at explicit commit'}
    return out
def _locked_expression_plan(self,s,req,expected_engine):
    self.verify_snapshot(s);engine=self.engine;engine.verify_pins()
    need(type(engine)is expected_engine and s['engine_pins']==engine.pins,'E_ENGINE','exact original locked engine and stored pins')
    owner,orig=locked_scope(s);direct.bn.exact(req,('op','node_id','old_node_sha','value'))
    loc=direct.tn.resolve(s['relation_report']['identity_registry'],req['node_id']);f=loc['definition_id'];p=tuple(loc['path'])
    need(loc['kind']=='expr'and owned(owner,orig,f),'E_SCOPE','select exact app-owned expression, not locked dependency')
    old=direct.canon_node(s,req['node_id']);need(sha(old)==req['old_node_sha'],'E_STALE','exact current root fingerprint')
    need(type(req['value'])is dict and len(canon(req['value']))<=MAX_EXPRESSION_BYTES,'E_EDIT','bounded explicit canonical expression')
    if req['value'].get('op')=='call':need(type(req['value'].get('target'))is str and req['value']['target']in orig,'E_REFERENCE','exact existing static DefID required')
    t0=root_type(s,f,old);t1=root_type(s,f,req['value']);need(t0 is not None and t0==t1,'E_TYPE','old/new expression must have same exact closed result type')
    def guard(z):
        a,o=locked_scope(z);need(a==owner and set(o)==set(orig)and canon(o)==canon(orig),'E_SCOPE','canonical application/module ownership changed')
    b,r,c=derive(s,req,guard=guard)
    cs={**s,'source':b,'relation_report':{**s['relation_report'],'identity_registry':r}}
    # No newly minted direct cross-owner edge. Existing locked direct
    # dependency calls may be retained verbatim, or removed; use existing
    # app-owned typed adapters for normal cross-module call composition.
    from collections import Counter
    need(not(Counter(foreign_calls(cs,f,p,owner,orig,candidate=True))-Counter(foreign_calls(s,f,p,owner,orig))),'E_SCOPE','new direct cross-package call refused; use known app adapter under original lock')
    tr=engine.call(engine.lower(s['source']),s['revision'],'translate');need(tr['checked_ir_sha256']==sha(tr['ir'])==s['gate']['checked']['checked_ir_sha256'],'E_PIN','actual original accepted checked IR')
    v0,w0=checked_type(s,tr['ir'],f,p,old)
    rev=s['revision']+1;prep=engine.prepare(b,rev);tt=engine.call(engine.lower(b),rev,'translate')
    need(tt['checked_ir_sha256']==sha(tt['ir'])==prep['check']['checked_ir_sha256'],'E_PIN','actual original candidate independent checked IR')
    v1,w1=checked_type(cs,tt['ir'],f,p,req['value']);need(v0==v1==t0,'E_TYPE','exact original and candidate checked closed result types differ')
    c.update(locked_app_owned=True,checked_root_result_type=v0,original_type_witness=w0,candidate_type_witness=w1,no_new_cross_package_calls=True,candidate_attempt_and_text_json_refused=True,all_descendants_closed_types_proved=False,totality_proved=False,control_equivalence_proved=False,all_input_equivalence_proved=False)
    proof=s['relation_report']['library_lock_provenance']
    report={'schema':'bind-flat-preview-v1','editor_profile':s['relation_report']['editor_profile'],'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':rev,'change':c,'approval_impact':prep['impact'],'checked_receipt_sha256':sha(prep['check']),'engine_pins':engine.pins,'approved_spec_sha256':self.policy.hash,'status':'needs_reapproval'if prep['impact']['pending_approval']else'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r,'library_lock_provenance':copy.deepcopy(proof),'graph_development_editor_sha256':file_sha(Path(__file__).resolve())}
    report['preview_token']=None if prep['impact']['pending_approval']else sha(report)
    return b,prep,report

class LockedProfile(prior.Profile):
    def plan(self,s,req):
        if req.get('op')!=OP:return super().plan(s,req)
        return _locked_expression_plan(self,s,req,prior.locked.Engine)

LOCAL_DELETE_OP='standard_signature_delete_v1'
LOCAL_DELETE_REL='standard-signature-delete-draft'

def _unused_local_delete_draft(s,design):
    # Same original locked direct authority; do not admit a new profile.
    owner,orig=locked_scope(s);direct.bn.exact(design,('definition_id','expected_definition_sha','port_id'))
    f=design['definition_id'];pid=design['port_id'];ds=direct.canonical_defs(s)
    need(type(f)is str and f in ds,'E_REFERENCE','exact existing signature target')
    need(owned(owner,orig,f),'E_SCOPE','retirement only for app-owned private definition; locked dependency read-only')
    need(sha(ds[f])==design['expected_definition_sha'],'E_STALE','exact canonical definition fingerprint')
    need(pid not in s['source']['retired_ports'],'E_ID_RETIRED','stable PortID already retired')
    fn=ds[f];need(pid in fn['ports'],'E_REFERENCE','exact live target PortID')
    t=fn['ports'][pid]['type'];need(t in ('i64','bool','text','unit'),'E_SCOPE','unused ordinary scalar formal only')
    # Stronger than original general lifecycle: no body replacements and no
    # body uses, even a reference that would itself disappear with recursive
    # call argument retirement. Inspect exact registry-covered expressions.
    r=s['relation_report']['identity_registry']
    for i,z in r['live'].items():
        if z['definition_id']!=f or z['kind']!='expr':continue
        x=at(fn,z['path'])
        need(not(x.get('op')=='ref'and x.get('id')==pid),'E_SCOPE','selected formal still used by stable body node '+i)
    # Use the original complete private signature lifecycle draft. It already
    # rejects entry/exports, closure/type references, ambiguous dynamic
    # invocations and discarding non-leaf evaluated subtrees.
    life=move.prev
    d=life.draft(s,design)
    need(not d['body_references']and not d['excluded_dynamic_invokes'],'E_SCOPE','unused completely static signature only')
    sites=d['sites'];need(1<=len(sites)<=MAX_RECIPE_SITES,'E_SCOPE','retirement needs 1..256 exact existing static callsites')
    need(all(owned(owner,orig,z['owner'])for z in sites),'E_SCOPE','all static callsites must be app-owned; no locked consumer migration')
    removals=[];seen=set()
    for z in sites:
        i=z['call_node_id'];need(i not in seen,'E_DIFF','unique exact static call anchors');seen.add(i)
        x=direct.canon_node(s,i);val=z['argument_value']
        need(x['op']=='call'and x['target']==f and sha(x)==z['old_node_sha']and z['removed_port_id']==pid,'E_STALE','exact original static call edge differs')
        safe=direct.up.leaf(val)and ((val['op']=='const'and recipe_scalar(val['value'],t))or (val['op']=='ref'and val['id']in ds[z['owner']]['ports']and ds[z['owner']]['ports'][val['id']]['type']==t))
        need(safe,'E_SCOPE','cannot drop evaluated argument at '+i+'; exact matching scalar literal or caller input read only')
        removals.append({k:z[k]for k in ('call_node_id','old_node_sha','argument_node_id','old_argument_sha')})
    request={'op':LOCAL_DELETE_OP,'design':copy.deepcopy(design),'draft_sha256':sha(d),'removals':removals,'body_replacements':[]}
    return d,request

def _unused_local_delete_query(s,req):
    direct.bn.exact(req,('relation','design'),('max_bytes',))
    d,x=_unused_local_delete_draft(s,req['design'])
    return {'ok':True,'program':pin(s),'relation':LOCAL_DELETE_REL,'status':'UNUSED_PRIVATE_PORT_DRAFT_READY','draft':d,'draft_sha256':x['draft_sha256'],'request_template':x,'static_call_count':len(d['sites']),'scope':'original private unused scalar port retirement draft; same locked app ownership, explicit all static edge removals; no business approval'}

def _unused_local_delete_plan(self,s,req):
    self.verify_snapshot(s);engine=self.engine;engine.verify_pins()
    need(type(engine)is prior.graph.old.LocalEngine and s['engine_pins']==engine.pins,'E_ENGINE','exact original local engine and stored pins')
    direct.bn.exact(req,('op','design','draft_sha256','removals','body_replacements'))
    owner,orig=locked_scope(s);d,expected=_unused_local_delete_draft(s,req['design'])
    need(req['draft_sha256']==expected['draft_sha256'],'E_STALE','exact current complete unused-port draft differs')
    # Preserve the original explicit per-site fields, but refuse incomplete or
    # changed packets; no inferred body replacement or silently skipped caller.
    need(req['body_replacements']==[],'E_SCOPE','unused retirement never changes body references')
    need(type(req['removals'])is list and canon(req['removals'])==canon(expected['removals']),'E_STALE','exact complete draft removal list required')
    # The actual original lifecycle edit performs inverse source proof,
    # retirement tombstone and surviving ordered-edge/stable identity checks.
    life=move.prev;b,r,a=life.edit(s,req)
    before=s['relation_report']['identity_registry'];cs={**s,'source':b,'relation_report':{**s['relation_report'],'identity_registry':r}}
    after_owner,after_orig=locked_scope(cs);need(owner==after_owner and canon(orig)==canon(after_orig),'E_SCOPE','original locked package and module ownership changed')
    f=d['design']['definition_id'];pid=d['design']['port_id'];fn0=direct.canonical_defs(s)[f];fn1=direct.defs_raw(b)[f]
    gone={z['argument_node_id']for z in d['sites']}
    need(set(r['live'])==set(before['live'])-gone and set(r['retired'])==set(before['retired'])|gone and r['next_id']==before['next_id'],'E_DIFF','retire only exact argument NodeIDs; no allocation or reuse')
    need(set(fn1['ports'])==set(fn0['ports'])-{pid} and all(fn1['ports'][k]==v for k,v in fn0['ports'].items()if k!=pid) and fn1['port_display_order']==[i for i in fn0['port_display_order']if i!=pid] and b['next_port_serial']==s['source']['next_port_serial'],'E_DIFF','only explicit unused formal retired; original live port identities unchanged')
    tomb=b['retired_ports'];need(tomb=={**s['source']['retired_ports'],pid:{'definition_id':f,'name':fn0['ports'][pid]['abi_name'],'type':fn0['ports'][pid]['type'],'retired_revision':s['revision']+1}},'E_DIFF','exact original stable port retirement tombstone')
    need(a['surviving_eval_order_preserved']and set(a['retired_node_ids'])==gone and not a['body_replacements'],'E_DIFF','original lifecycle retirement audit differs')
    # Both the accepted and candidate graphs must actually link and be checked
    # by the original local engine. Do not infer dead/unlinked-call semantics.
    old=engine.call(engine.lower(s['source']),s['revision'],'translate');need(old['checked_ir_sha256']==sha(old['ir'])==s['gate']['checked']['checked_ir_sha256'],'E_PIN','actual original accepted checked IR')
    rev=s['revision']+1;p=engine.prepare(b,rev);tr=engine.call(engine.lower(b),rev,'translate')
    need(tr['checked_ir_sha256']==sha(tr['ir'])==p['check']['checked_ir_sha256'],'E_PIN','actual independently checked port retirement transport')
    required={f}|{z['owner']for z in d['sites']}
    need(required<={x['id']for x in old['ir']['functions']} and required<={x['id']for x in tr['ir']['functions']},'E_PENDING','edited definition and all call owners must actually link and check')
    change={'operation':'retire_static_port','audit':a,'unused_formal_only':True,'preserved_call_node_ids':[z['call_node_id']for z in d['sites']], 'retired_port_id':pid,'retired_node_ids':a['retired_node_ids'],'surviving_eval_order_preserved':True,'no_new_node_ids':True,'all_inputs_proved':False}
    report={'schema':'bind-flat-preview-v1','editor_profile':s['relation_report']['editor_profile'],'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':rev,'change':change,'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':engine.pins,'approved_spec_sha256':self.policy.hash,'status':'needs_reapproval'if p['impact']['pending_approval']else'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r,'library_lock_provenance':copy.deepcopy(s['relation_report']['library_lock_provenance']),'graph_development_editor_sha256':file_sha(Path(__file__).resolve()),'original_signature_lifecycle_sha256':file_sha(Path(life.__file__).resolve())}
    report['preview_token']=None if p['impact']['pending_approval']else sha(report)
    return b,p,report

LOCAL_EXPLICIT_ADD_OP='standard_signature_add_v1'
LOCAL_EXPLICIT_ADD_REL='standard-signature-draft'

def _local_sig_formals(s,ds,f):
    # The same typed input may be read once more only if it is a real
    # caller formal, not a guessed local or a shadowed/rebound parameter.
    ps=ds[f]['ports'];bad=set()
    for z in s['relation_report']['identity_registry']['live'].values():
        if z['definition_id']!=f or z['kind'] not in ('binder','stmt'):continue
        x=at(ds[f],z['path']);target=x if z['kind']=='binder' else x.get('target')
        for i,v in ps.items():
            if target in (i,v['abi_name']):bad.add(i)
    return {i:v for i,v in ps.items()if i not in bad}

def _explicit_local_add_draft(s,design):
    # A new source-local surface of the exact existing ordinary operation.
    # Independent original engine/profile/lock and source schema unchanged.
    owner,orig=locked_scope(s)
    direct.bn.exact(design,('definition_id','expected_definition_sha','new_port','type','display_index'),('body_leaf_id','old_body_leaf_sha'))
    f=design['definition_id'];ds=direct.canonical_defs(s);t=design['type']
    need(type(f)is str and f in ds,'E_REFERENCE','exact existing signature target')
    need(owned(owner,orig,f),'E_SCOPE','addition only for app-owned private definition; locked dependency read-only')
    entry=s['source']['entry'];need(f!=entry['package']+'@'+entry['version']+'::'+entry['def'],'E_SCOPE','entry signature requires separately reviewed interface migration')
    pkg=[p for p in s['source']['packages']if(p['id'],p['version'])==owner]
    need(len(pkg)==1,'E_SCOPE','exact original app package');pkg=pkg[0]
    member=f.split('::',1)[1];module=orig[f]['module']
    need(member not in pkg.get('exports',[]) and (module is None or member not in pkg['modules'][module].get('exports',[])),'E_SCOPE','exported signature requires separately reviewed consumer migration')
    need(t in ('i64','bool','text','unit'),'E_SCOPE','explicit ordinary scalar addition only')
    d,_=direct.signature_design(s,design)
    need(not d['dynamic_exclusions'],'E_SCOPE','completely static signature only')
    sites=d['sites'];need(1<=len(sites)<=MAX_RECIPE_SITES,'E_SCOPE','addition needs 1..256 exact existing static callsites')
    need(all(owned(owner,orig,z['owner'])for z in sites),'E_SCOPE','all static callsites must be app-owned; no locked consumer migration')
    seen=set();choices=[];bindings=[]
    for z in sites:
        i=z['call_node_id'];v=direct.canon_node(s,i);f2=z['owner']
        need(i not in seen and v['op']=='call' and v['target']==f and sha(v)==z['old_node_sha'],'E_STALE','exact complete original static call identity')
        seen.add(i)
        ports=_local_sig_formals(s,ds,f2)
        choices.append({'call_node_id':i,'owner':f2,'module':z['module'],'matching_caller_formals':[{'port_id':p,'abi_name':v['abi_name'],'name':v['name'],'type':v['type']} for p,v in sorted(ports.items())if v['type']==t],'literal_type':t})
        bindings.append({k:z[k]for k in ('call_node_id','old_node_sha')})
    if d['body_leaf'] is not None:
        x=direct.canon_node(s,d['body_leaf']['node_id']);ps=_local_sig_formals(s,ds,f)
        need(direct.up.leaf(x) and ((x['op']=='const' and recipe_scalar(x['value'],t)) or (x['op']=='ref' and x['id'] in ps and ps[x['id']]['type']==t)),'E_SCOPE','optional selected old body leaf must be exact same-type literal or unshadowed target formal')
    # No chosen values in the return packet. Each value must be explicitly
    # supplied by the caller; the original checker evaluates the entire edit.
    request={'op':LOCAL_EXPLICIT_ADD_OP,'design':copy.deepcopy(design),'draft_sha256':sha(d),'bindings':bindings}
    return d,request,choices

def _explicit_local_add_query(s,req):
    direct.bn.exact(req,('relation','design'),('max_bytes',))
    d,x,choices=_explicit_local_add_draft(s,req['design'])
    return {'ok':True,'program':pin(s),'relation':LOCAL_EXPLICIT_ADD_REL,'status':'EXPLICIT_PRIVATE_SIGNATURE_VALUES_REQUIRED',
       'draft':d,'draft_sha256':x['draft_sha256'],'request_template':x,'binding_choices':choices,
       'static_call_count':len(d['sites']),'all_values_explicitly_required':True,'scope':'exact original private app-owned signature planner; each site explicitly gets one same-type scalar literal or actual unshadowed caller formal PortID; no guessed values, no business approval'}

def _explicit_local_add_plan(self,s,req):
    self.verify_snapshot(s);engine=self.engine;engine.verify_pins()
    need(type(engine)is prior.graph.old.LocalEngine and s['engine_pins']==engine.pins,'E_ENGINE','exact original local engine and stored pins')
    direct.bn.exact(req,('op','design','draft_sha256','bindings'))
    owner,orig=locked_scope(s);d,x,choices=_explicit_local_add_draft(s,req['design'])
    need(req['draft_sha256']==x['draft_sha256'],'E_STALE','exact current complete explicit signature draft differs')
    sites={z['call_node_id']:z for z in d['sites']};seen=set();ds=direct.canonical_defs(s);t=req['design']['type'];f=req['design']['definition_id']
    need(type(req['bindings'])is list and len(req['bindings'])<=MAX_RECIPE_SITES,'E_INPUT','bounded explicit callsite binding list')
    for q in req['bindings']:
        direct.bn.exact(q,('call_node_id','old_node_sha','value'));i=q['call_node_id']
        need(type(i)is str and i in sites and i not in seen and q['old_node_sha']==sites[i]['old_node_sha'],'E_STALE','exact current unique static call edge')
        seen.add(i);v=q['value'];f2=sites[i]['owner']
        need(direct.up.leaf(v),'E_SCOPE','explicit same-type scalar literal or exact caller formal only')
        if v['op']=='const':need(recipe_scalar(v['value'],t),'E_TYPE','explicit literal type differs at '+i)
        else:
            ps=_local_sig_formals(s,ds,f2)
            need(v['id'] in ps,'E_SCOPE','reference must be exact unshadowed caller formal at '+i)
            need(ps[v['id']]['type']==t,'E_TYPE','explicit caller formal type differs at '+i)
    need(seen==set(sites),'E_PENDING','explicit binding required for every actual static call')
    # Delegate the real existing graph transaction and all source/inverse
    # checking, including complete locked import validation, without invoking
    # a new engine or altering the already-accepted policy.
    b,p,report=prior.locked.LockedDirectProfile.plan(self,s,req)
    c=report['change'];old=s['relation_report']['identity_registry'];new=report['identity_registry']
    need(report['request']==req and report['program']==pin(s)and c['operation']=='signature_add'and c['inverse_source_exact'] and len(c['affected_calls'])==len(sites)and set(c['affected_calls'])==set(sites),'E_DIFF','original complete signature planner and inverse proof')
    pid=c['field_or_port_identity'];fn0=ds[f];fn1=direct.defs_raw(b)[f];idx=req['design']['display_index'];dp=fn0['port_display_order']
    need(set(fn1['ports'])==set(fn0['ports'])|{pid} and all(fn1['ports'][k]==v for k,v in fn0['ports'].items())and fn1['ports'][pid]=={'name':req['design']['new_port'],'abi_name':req['design']['new_port'],'type':t} and fn1['port_display_order']==dp[:idx]+[pid]+dp[idx:],'E_DIFF','only explicit new stable port and display position')
    need(b['retired_ports']==s['source']['retired_ports'] and b['retired_fields']==s['source']['retired_fields'] and b['next_port_serial']==s['source']['next_port_serial']+1,'E_DIFF','exact original monotone port allocation, no retirement')
    cs={**s,'source':b,'relation_report':{**s['relation_report'],'identity_registry':new}}
    owner2,orig2=locked_scope(cs);need(owner2==owner and canon(orig2)==canon(orig),'E_SCOPE','original app and module ownership unchanged')
    need(all(new['live'].get(i)==v for i,v in old['live'].items())and set(new['live'])-set(old['live'])==set(c['allocated_node_ids'])and len(c['allocated_node_ids'])==len(sites)and new['retired']==old['retired'],'E_DIFF','exact existing live node identity/path and one new scalar argument node per caller')
    for q in req['bindings']:
        i=q['call_node_id'];v=direct.canon_node(s,i);w=direct.canon_node(cs,i)
        need(w['target']==v['target']and w['args'][:-1]==v['args']and w['args'][-1]=={'port_id':pid,'value':q['value']},'E_DIFF','old evaluation edges and original explicit new argument preserved')
    if d['body_leaf'] is not None:need(direct.canon_node(cs,d['body_leaf']['node_id'])=={'op':'ref','id':pid},'E_DIFF','exact selected original body NodeID now bound to new formal')
    need(report['library_lock_provenance']==s['relation_report']['library_lock_provenance']and report['engine_pins']==engine.pins,'E_PIN','original lock and execution identities unchanged')
    # Both accepted and candidate actual checked IR must link all impacted
    # functions. No claim of complete input equivalence from this finite Gate.
    old_ir=engine.call(engine.lower(s['source']),s['revision'],'translate')
    tr=engine.call(engine.lower(b),s['revision']+1,'translate')
    need(old_ir['checked_ir_sha256']==sha(old_ir['ir'])==s['gate']['checked']['checked_ir_sha256'] and tr['checked_ir_sha256']==sha(tr['ir'])==p['check']['checked_ir_sha256'],'E_PIN','exact actual old and new checked IR')
    required={f}|{z['owner']for z in sites.values()}
    need(required<={x['id']for x in old_ir['ir']['functions']} and required<={x['id']for x in tr['ir']['functions']},'E_PENDING','edited definition and all call owners must actually link and check')
    report=dict(report);report.pop('preview_token',None);report['explicit_static_call_count']=len(sites);report['graph_development_editor_sha256']=file_sha(Path(__file__).resolve())
    report['all_binding_values_explicit']=True;report['surviving_eval_order_preserved']=True
    if p['impact']['pending_approval']:report['status']='needs_reapproval';report['preview_token']=None
    else:report['preview_token']=sha(report)
    return b,p,report

LOCAL_DISPLAY_RENAME_OP='standard_port_display_rename_v1'

def _private_local_port_display_rename(self,s,req):
    # Existing typed direct source stores a display label separate from ABI
    # and PortID; use the original rename operation, no new metadata/profile.
    self.verify_snapshot(s);engine=self.engine;engine.verify_pins()
    need(type(engine)is prior.graph.old.LocalEngine and s['engine_pins']==engine.pins,'E_ENGINE','exact original local engine and stored pins')
    direct.bn.exact(req,('op','definition_id','port_id','expected_definition_sha','name'))
    f=req['definition_id'];pid=req['port_id'];name=req['name'];ds=direct.canonical_defs(s)
    need(type(f)is str and f in ds,'E_REFERENCE','exact existing definition')
    owner,orig=locked_scope(s);need(owned(owner,orig,f),'E_SCOPE','display rename only for app-owned private definition; locked dependency read-only')
    entry=s['source']['entry'];need(f!=entry['package']+'@'+entry['version']+'::'+entry['def'],'E_SCOPE','entry public interface not admitted in private display rename')
    pkg=[p for p in s['source']['packages']if(p['id'],p['version'])==owner]
    need(len(pkg)==1,'E_SCOPE','exact original app package');pkg=pkg[0]
    member=f.split('::',1)[1];module=orig[f]['module']
    need(member not in pkg.get('exports',[]) and (module is None or member not in pkg['modules'][module].get('exports',[])),'E_SCOPE','exported function interface needs independent migration')
    fn=ds[f];need(sha(fn)==req['expected_definition_sha'],'E_STALE','exact current canonical definition fingerprint')
    need(type(pid)is str,'E_INPUT','exact string PortID required')
    need(pid not in s['source']['retired_ports'],'E_ID_RETIRED','stable PortID already retired')
    need(pid in fn['ports'],'E_REFERENCE','exact live PortID belongs to selected definition')
    need(not fn.get('type_params') and all(closed_type(v['type'])for v in fn['ports'].values()) and closed_type(fn.get('returns')),'E_SCOPE','ordinary closed-type private function signature only')
    old=fn['ports'][pid]
    need(direct.cr.label(name) and name!=old['name'],'E_EDIT','new distinct original bounded identifier display label')
    need(all(name not in (v['name'],v['abi_name'])for i,v in fn['ports'].items()if i!=pid),'E_EDIT','display name conflicts with another current display or ABI alias')
    # The original query enumerates full checked static call edge closure.
    # No detached/unknown or dynamic target inference. Bound the actual
    # original returned complete graph facts, not a guessed list of callers.
    qr={'relation':'standard-refs','definition_id':f,'max_bytes':65536}
    refs0=direct.query(s,qr);calls=refs0['calls']
    need(not refs0['dynamic']and not refs0['closures']and not refs0['type_refs'] and 1<=len(calls)<=MAX_RECIPE_SITES,'E_SCOPE','complete bounded static private caller closure required')
    need(all(owned(owner,orig,z['owner'])for z in calls),'E_SCOPE','all exact static callers must be app-owned')
    seen=set()
    for z in calls:
        i=z['call_node_id'];x=direct.canon_node(s,i);need(i not in seen and x['op']=='call' and x['target']==f and sha(x)==z['old_node_sha'] and sum(1 for e in x['args']if e['port_id']==pid)==1,'E_STALE','exact unique static call identity and selected port edge')
        seen.add(i)
    # Delegate unchanged original locked direct profile; it validates locked
    # dependencies, exact canonical object, actual check and candidate receipt.
    b,p,report=prior.locked.LockedDirectProfile.plan(self,s,req)
    change=report['change'];oldreg=s['relation_report']['identity_registry'];newreg=report['identity_registry']
    expected=copy.deepcopy(s['source']);direct.defs_raw(expected)[f]['ports'][pid]['name']=name
    need(report['request']==req and report['program']==pin(s) and change.get('operation')=='rename_display_port' and change.get('wire_unchanged') is True and canon(b)==canon(expected) and newreg==oldreg,'E_DIFF','exact one display label changed; all stable graph and registry retained')
    w0,pr0,labels0=direct.wire_from_direct(s['source']);w1,pr1,labels1=direct.wire_from_direct(b)
    need(canon(w0)==canon(w1)and canon(pr0)==canon(pr1)and labels1=={**labels0,pid:name},'E_DIFF','wire, type, ABI, port registry and all other display labels unchanged')
    cs={**s,'source':b};owner2,orig2=locked_scope(cs);need(owner2==owner and canon(orig2)==canon(orig),'E_SCOPE','original app and module ownership unchanged')
    refs1=direct.query(cs,qr)
    # Internal derived read-only projection, never expose a synthetic Pin
    # from the candidate. Every actual call and original edge remains equal;
    # only the selected human label in reverse references may change.
    want={k:copy.deepcopy(v)for k,v in refs0.items()if k!='program'}
    for z in want['calls']:
        for e in z['evaluation_edges']:
            if e['port_identity']==pid:e['name']=name
    need({k:v for k,v in refs1.items()if k!='program'}==want,'E_DIFF','exact reverse call references and unchanged edge order; only human label updated')
    need(report['library_lock_provenance']==s['relation_report']['library_lock_provenance']and report['engine_pins']==engine.pins and report['approved_spec_sha256']==s['approved_spec_sha'],'E_PIN','exact original lock, checked engine and approved specification')
    transport0=engine.lower(s['source']);transport1=engine.lower(b)
    need(canon(transport0)==canon(transport1)and sha(transport0)==s['gate']['transport_source_sha256'],'E_DIFF','actual original lowered transport unchanged')
    tr0=engine.call(transport0,s['revision'],'translate');tr1=engine.call(transport1,s['revision']+1,'translate')
    need(tr0['source_sha256']==tr1['source_sha256']==sha(transport0) and tr0['checked_ir_sha256']==sha(tr0['ir'])==s['gate']['checked']['checked_ir_sha256']==tr1['checked_ir_sha256']==sha(tr1['ir'])==p['check']['checked_ir_sha256'] and canon(tr0['ir'])==canon(tr1['ir']),'E_DIFF','actual checked source/IR byte-equivalent presentation rename')
    required={f}|{z['owner']for z in calls};need(required<={x['id']for x in tr1['ir']['functions']},'E_PENDING','renamed function and all call owners actually linked')
    report=dict(report);report.pop('preview_token',None)
    report['change']={**change,'old_display_name':old['name'],'new_display_name':name,'abi_name_unchanged':old['abi_name'],'type_unchanged':copy.deepcopy(old['type']),'all_node_ids_preserved':True,'ordered_call_edges_unchanged':True,'checked_ir_unchanged':True,'checked_ir_sha256':tr1['checked_ir_sha256'],'transport_source_sha256':sha(transport1),'static_call_count':len(calls),'stable_call_node_ids':[z['call_node_id']for z in calls],'reverse_display_labels_synchronized':True}
    report['graph_development_editor_sha256']=file_sha(Path(__file__).resolve())
    if p['impact']['pending_approval']:report['status']='needs_reapproval';report['preview_token']=None
    else:report['preview_token']=sha(report)
    return b,p,report

class LocalExpressionPlanner(prior.graph.old.LocalProfile):
    def plan(self,s,req):
        if req.get('op')==LOCAL_DISPLAY_RENAME_OP:return _private_local_port_display_rename(self,s,req)
        if req.get('op')==LOCAL_EXPLICIT_ADD_OP:return _explicit_local_add_plan(self,s,req)
        if req.get('op')==LOCAL_DELETE_OP:return _unused_local_delete_plan(self,s,req)
        if req.get('op')==RECIPE_OP:
            # Original locked direct method; the self.engine remains exact
            # LocalEngine, original check, lock validation, Gate and CAS.
            original=prior.locked.LockedDirectProfile.plan
            return _signature_recipe_plan(self,s,req,lambda ss,rr:original(self,ss,rr),locked_local=True)
        if req.get('op')!=OP:return super().plan(s,req)
        return _locked_expression_plan(self,s,req,prior.graph.old.LocalEngine)

def local_development_query(s,req):
    # Only existing expression, comparator, leaf and compact signature recipe.
    prior.graph.old.require_scope(s['source'])
    rel=req.get('relation');budget=req.get('max_bytes',8192)
    need(rel in RELATIONS+(LOCAL_DELETE_REL,LOCAL_EXPLICIT_ADD_REL) and type(budget)is int and 512<=budget<=65536,'E_SCOPE','exact local existing expression and signature lifecycle discovery')
    if rel==LOCAL_EXPLICIT_ADD_REL:
        out=_explicit_local_add_query(s,req);need(len(canon(out))+1<=budget,'E_BUDGET','bounded explicit static signature draft');return out
    if rel==LOCAL_DELETE_REL:
        out=_unused_local_delete_query(s,req);need(len(canon(out))+1<=budget,'E_BUDGET','bounded unused signature retirement draft');return out
    if rel==RELATIONS[2]:
        out=recipe_query(s,req,locked_local=True)
        out['scope']='source-local app-owned private signature; original locked static draft and explicit uniform recipe; display position is not argument evaluation order; original Gate/CAS'
        need(len(canon(out))+1<=budget,'E_BUDGET','bounded local signature recipe query')
        return out
    out=locked_query(s,req)
    out['scope']='source-local app-owned pure locked graph; exact attested original core, no official/native/host authority'
    if rel==RELATIONS[0]:
        out['operations']=[out['operations'][0],
            {'task':'replace existing scalar leaf','operation':'standard_replace_leaf_v1','query':'node','scope':'original local leaf planner and independent Gate'},
            out['operations'][2],
            {'task':'add parameter and synchronize every admitted static callsite','operation':RECIPE_OP,'query':'standard-signature-recipe','scope':'same app private target and all static same-app callers; literal or copy actual old target PortID argument; display order separate from original evaluation order'}]
        out['request_fields_besides_op'][RECIPE_OP]='design draft_sha256 recipe'
        out['operations'].append({'task':'remove unused private formal and synchronize calls','operation':LOCAL_DELETE_OP,'query':LOCAL_DELETE_REL,'scope':'original private app-owned unused scalar formal; complete static callers; literal or exact same-type frame input only; explicit all removals'})
        out['request_fields_besides_op'][LOCAL_DELETE_OP]='design draft_sha256 removals body_replacements'
        out['operations'].append({'task':'add private parameter with explicit different values at each static caller','operation':LOCAL_EXPLICIT_ADD_OP,'query':LOCAL_EXPLICIT_ADD_REL,'scope':'same app private complete static calls; literal or unshadowed matching caller formal PortID per site; no default or guessed value'})
        out['request_fields_besides_op'][LOCAL_EXPLICIT_ADD_OP]='design draft_sha256 bindings'
        out['operations'].append({'task':'rename private parameter display without changing caller or ABI','operation':LOCAL_DISPLAY_RENAME_OP,'query':'standard-ports / standard-refs','scope':'same app private closed-type function, complete static caller closure, display label only; original checks and Gate/CAS, no ABI name change'})
        out['request_fields_besides_op'][LOCAL_DISPLAY_RENAME_OP]='definition_id port_id expected_definition_sha name'
        out['workflow']='query current local stable NodeID + SHA; preview with original locator and separate current Pin; only explicit commit with original Gate/CAS; use successor Pin'
        out['limitations']=out['limitations'].replace('arbitrary insert/delete or compact signature recipe not admitted','arbitrary insert/delete not admitted')
        out['limitations']+='; no installed-only statement, used/formal replacement deletion, non-scalar or complex per-site signature binding, function add/delete, generic expression impact or locator migration; compact recipe only private app-owned complete static calls, literal or safe old argument copy'
    elif 'routes'in out:
        out['routes']=['standard-ports','standard-refs','node-list']
        if out.get('app_owned'):
            # Private entry/export eligibility is established by actual
            # recipe draft; do not represent listing as permission.
            out['routes'].extend(('standard-signature-recipe',LOCAL_DELETE_REL,LOCAL_EXPLICIT_ADD_REL))
            out['port_display_rename']={'request_template':{'op':LOCAL_DISPLAY_RENAME_OP,'definition_id':out['definition_id'],'expected_definition_sha':out['definition_sha256'],'port_id':None,'name':None},'scope':'select actual live PortID and distinct original identifier label; eligibility and full static caller closure are checked during preview; display only, ABI and call identities unchanged'}
    need(len(canon(out))+1<=budget,'E_BUDGET','bounded local development query')
    return out

def _signature_recipe_plan(self,s,req,original_plan,*,locked_local=False):
    self.verify_snapshot(s)
    need(s['engine_pins']==self.engine.pins,'E_ENGINE','original ordinary engine pins differ')
    direct.bn.exact(req,('op','design','draft_sha256','recipe'))
    if locked_local:
        need(type(self.engine)is prior.graph.old.LocalEngine,'E_ENGINE','exact original local execution engine for signature recipe')
    expanded,draft,_=expand_signature_recipe(s,req['design'],req['recipe'],locked_local=locked_local)
    need(req['draft_sha256']==expanded['draft_sha256'],'E_STALE','exact current complete signature draft differs')
    b,p,report=original_plan(s,expanded)
    c=report['change'];old=s['relation_report']['identity_registry'];new=report['identity_registry']
    need(report['request']==expanded and report['program']==pin(s) and c['operation']=='signature_add' and set(c['affected_calls'])=={z['call_node_id']for z in draft['sites']} and len(c['affected_calls'])==len(draft['sites']) and set(old['live'])<=set(new['live']) and old['retired']==new['retired'],'E_DIFF','original signature planner must preserve old graph and cover exact static callsites')
    f=req['design']['definition_id'];pid=c['field_or_port_identity'];fn=direct.defs_raw(b)[f];oldfn=direct.canonical_defs(s)[f]
    need(all(fn['ports'][i]==v for i,v in oldfn['ports'].items()) and set(fn['ports'])==set(oldfn['ports'])|{pid} and fn['port_display_order'][req['design']['display_index']]==pid,'E_DIFF','original stable ports and explicit new display position')
    if locked_local:
        owner,orig=locked_scope(s)
        changed={**s,'source':b,'relation_report':{**s['relation_report'],'identity_registry':new}}
        owner2,orig2=locked_scope(changed)
        need(owner2==owner and canon(orig2)==canon(orig),'E_SCOPE','original app and module ownership unchanged')
        need(all(new['live'].get(i)==v for i,v in old['live'].items()) and set(new['live'])-set(old['live'])==set(c['allocated_node_ids']) and len(c['allocated_node_ids'])==len(expanded['bindings']),'E_DIFF','exact original node locations and one new argument node per static call')
        for binding in expanded['bindings']:
            before=direct.canon_node(s,binding['call_node_id']);after=direct.canon_node(changed,binding['call_node_id'])
            need(after['target']==before['target'] and after['args'][:-1]==before['args'] and after['args'][-1]=={'port_id':pid,'value':binding['value']},'E_DIFF','original call argument evaluation order and exact explicit appended argument')
        need(report['library_lock_provenance']==s['relation_report']['library_lock_provenance'] and report['engine_pins']==self.engine.pins,'E_PIN','original locked provenance and local engine preserved')
    report=dict(report);report.pop('preview_token',None);report['request']=copy.deepcopy(req)
    report['expanded_signature_request_sha256']=sha(expanded);report['recipe_static_call_count']=len(expanded['bindings']);report['graph_development_editor_sha256']=file_sha(Path(__file__).resolve())
    if p['impact']['pending_approval']:report['status']='needs_reapproval';report['preview_token']=None
    else:report['preview_token']=sha(report)
    return b,p,report

class Profile(prior.UnlockedProfile):
    def plan(self,s,req):
        if req.get('op')==RECIPE_OP:
            return _signature_recipe_plan(self,s,req,super().plan)
        if req.get('op')!=OP:return super().plan(s,req)
        self.verify_snapshot(s)
        need(s['engine_pins']==self.engine.pins,'E_ENGINE','original ordinary engine pins differ')
        b,r,c=derive(s,req)
        rev=s['revision']+1;p=self.engine.prepare(b,rev)
        tr=self.engine.call(self.engine.lower(b),rev,'translate')
        need(tr['checked_ir_sha256']==p['check']['checked_ir_sha256']==sha(tr['ir'])
             and c['definition_id'] in {z['id']for z in tr['ir']['functions']},'E_PENDING','actual independently checked edited definition required')
        meta={'definition_lifecycle':copy.deepcopy(move.v.metadata(s)),
              'original_definition_retirements':copy.deepcopy(move.previous.history(s)),
              'clipboard_pastes':copy.deepcopy(move.clip.history(s)),
              'static_port_retirements':copy.deepcopy(move.prev.history(s)),
              'graph_edits':copy.deepcopy(move.history(s))}
        report={'schema':'bind-flat-preview-v1','editor_profile':move.PROFILE,'program':pin(s),'request':copy.deepcopy(req),
                'candidate_source_sha256':sha(b),'candidate_revision':rev,'change':c,'approval_impact':p['impact'],
                'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,
                'status':'needs_reapproval' if p['impact']['pending_approval'] else 'checked_candidate_execution_pending',
                'affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r,**meta,
                'graph_development_editor_sha256':file_sha(Path(__file__).resolve())}
        report['preview_token']=None if p['impact']['pending_approval'] else sha(report)
        return b,p,report
