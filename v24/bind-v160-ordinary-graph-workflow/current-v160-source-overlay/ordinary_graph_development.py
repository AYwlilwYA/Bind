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

def expand_signature_recipe(s,design,recipe):
    prior.require_unlocked(s)
    need(type(design)is dict and type(recipe)is dict and len(canon(recipe))<=4096,'E_INPUT','explicit bounded independent parameter recipe')
    draft,_=direct.signature_design(s,design)
    f=design['definition_id'];ds=direct.canonical_defs(s)
    cv,_=direct.compat(s);_,orig,_,_,_=direct.up.state(cv)
    # Private same package only; do not silently change entry/exported ABI.
    entry=s['source']['entry'];need(f!=entry['package']+'@'+entry['version']+'::'+entry['def'],'E_SCOPE','entry signature needs separately approved interface migration')
    pkg=s['source']['packages'][0];member=f.split('::',1)[1]
    need(member not in pkg.get('exports',[]) and (orig[f]['module'] is None or member not in pkg['modules'][orig[f]['module']].get('exports',[])),'E_SCOPE','exported signature needs explicit consumer migration')
    sites=draft['sites'];need(1<=len(sites)<=MAX_RECIPE_SITES,'E_SCOPE','recipe needs 1..256 exact existing static callsites; use explicit original bindings beyond scope')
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

def recipe_query(s,req):
    direct.bn.exact(req,('relation','design','recipe'),('max_bytes',))
    expanded,draft,samples=expand_signature_recipe(s,req['design'],req['recipe'])
    return {'ok':True,'program':pin(s),'relation':req['relation'],'status':'RECIPE_READY_FOR_ORIGINAL_PREVIEW',
            'definition_id':req['design']['definition_id'],'static_call_count':len(expanded['bindings']),
            'callsite_samples':samples,'expanded_request_sha256':sha(expanded),
            'request_template':{'op':RECIPE_OP,'design':copy.deepcopy(req['design']),'draft_sha256':expanded['draft_sha256'],'recipe':copy.deepcopy(req['recipe'])},
            'scope':'explicit uniform recipe; original signature planner, actual checker and Gate/CAS required; original call evaluation order retained; not business approval'}

def query(s,req):
    rel=req.get('relation')
    if rel not in RELATIONS:return prior.query(s,req)
    prior.require_unlocked(s)
    budget=req.get('max_bytes',8192)
    need(type(budget) is int and 512<=budget<=65536,'E_BUDGET','max_bytes 512..65536')
    out=capability(s,req) if rel==RELATIONS[0] else recipe_query(s,req) if rel==RELATIONS[2] else options(s,req)
    need(len(canon(out))+1<=budget,'E_BUDGET','bounded development query; increase max_bytes')
    return out

def derive(s,req):
    prior.require_unlocked(s)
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
    cs={**s,'source':b,'relation_report':{**s['relation_report'],'identity_registry':r}};prior.require_unlocked(cs)
    need(canon(direct.canon_node(cs,req['node_id']))==canon(new),'E_DIFF','actual new canonical expression differs')
    return b,r,{'operation':'replace_expression','node_id':req['node_id'],'definition_id':f,
                'old_node_sha':sha(old),'new_node_sha':sha(new),'preserved_node_identity':True,
                'retired_node_ids':sorted(retired,key=direct.tn.serial),'allocated_node_ids':allocated,
                'unrelated_source_unchanged':True,'identity_scope':'old descendants intentionally retired; no inferred identity reuse'}

class Profile(prior.UnlockedProfile):
    def plan(self,s,req):
        if req.get('op')==RECIPE_OP:
            self.verify_snapshot(s)
            need(s['engine_pins']==self.engine.pins,'E_ENGINE','original ordinary engine pins differ')
            direct.bn.exact(req,('op','design','draft_sha256','recipe'))
            expanded,draft,_=expand_signature_recipe(s,req['design'],req['recipe'])
            need(req['draft_sha256']==expanded['draft_sha256'],'E_STALE','exact current complete signature draft differs')
            b,p,report=super().plan(s,expanded)
            c=report['change'];old=s['relation_report']['identity_registry'];new=report['identity_registry']
            need(report['request']==expanded and report['program']==pin(s) and c['operation']=='signature_add' and set(c['affected_calls'])=={z['call_node_id']for z in draft['sites']} and len(c['affected_calls'])==len(draft['sites']) and set(old['live'])<=set(new['live']) and old['retired']==new['retired'],'E_DIFF','original signature planner must preserve old graph and cover exact static callsites')
            f=req['design']['definition_id'];pid=c['field_or_port_identity'];fn=direct.defs_raw(b)[f];oldfn=direct.canonical_defs(s)[f]
            need(all(fn['ports'][i]==v for i,v in oldfn['ports'].items()) and set(fn['ports'])==set(oldfn['ports'])|{pid} and fn['port_display_order'][req['design']['display_index']]==pid,'E_DIFF','original stable ports and explicit new display position')
            report=dict(report);report.pop('preview_token',None);report['request']=copy.deepcopy(req)
            report['expanded_signature_request_sha256']=sha(expanded);report['recipe_static_call_count']=len(expanded['bindings']);report['graph_development_editor_sha256']=file_sha(Path(__file__).resolve())
            if p['impact']['pending_approval']:report['status']='needs_reapproval';report['preview_token']=None
            else:report['preview_token']=sha(report)
            return b,p,report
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
