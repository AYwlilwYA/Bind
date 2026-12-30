"""Explicit V33 append-port + V32 stable node transformations over one Project.
Existing V32/older profiles are left byte-identical. Exact static call events
are replayed as explicit append proofs, not matched by content or spelling.
"""
from __future__ import annotations
import copy,os,uuid
from pathlib import Path
import relations as R
from relations import need,Error,sha,canon,at
from authority import ProgramAuthority,program_pin
import bundle_node_profile as V
import bundle_node_algorithms as N
import bundle_semantic_profile as S
import semantic_edit_next as E
from semantic_edit import registry
PROFILE='bundle-node-signature-v1'
BASE={'bundle_node_profile.py':'3c045144a6722d740b51a3bd34dc28f4688df35c2739b799c0ac91bd8057d24a',
      'bundle_node_algorithms.py':'4b633ebec239beea97252963559830e095352d894927abc2824d934bb7bcf1d2',
      'bundle_semantic_profile.py':'7372412130a8aeb91f3be8acef620078f4392d06c4a492087fb4f562d1a3653a',
      'semantic_edit_next.py':'53b9c9936c6468a0e88311985ebb8ff7d6c60315ad87f45851b9a43c8d20a3dc',
      'semantic_edit.py':'c8dcadd4c8ea391dca68a423ee019952a419495f97c2a99de43cf670a6d07ab7',
      'flat_profile.py':'ac79f4650d95bccec609c90bd89d10d7b4afe37db6f7bbc3277c443273e65137'}
def components():
    p=Path(__file__).resolve().parent
    files=[Path(__file__),*(p/k for k in BASE if k!='flat_profile.py'),Path(E.source_profile.__code__.co_filename)]
    d={f.name:R.file_sha(f)for f in files};need(all(d[k]==v for k,v in BASE.items()),'E_ENGINE','exact V32 and existing semantic editor components required')
    return d
def editor_sha():return sha(components())
def same_except_signature(old,new):
    return {k:v for k,v in old.items()if k!='signatures'}=={k:v for k,v in new.items()if k!='signatures'}
def verify_added(initial,current,added):
    need(same_except_signature(initial,current),'E_SCOPE','package/module/definition/export identities changed')
    need(isinstance(added,list),'E_STORE','invalid append-only port registry')
    seen={}
    for row in added:
        need(isinstance(row,dict)and set(row)=={'definition_id','port','type'},'E_STORE','invalid append port entry')
        f,p=row['definition_id'],row['port'];need(f in initial['signatures'] and isinstance(p,str)and p and p not in initial['signatures'][f]['params'] and (f,p)not in seen,'E_STORE','stale or reused added port')
        seen[f,p]=row['type']
    for f,old in initial['signatures'].items():
        cur=current['signatures'][f]
        need({k:v for k,v in old.items()if k!='params'}=={k:v for k,v in cur.items()if k!='params'},'E_SCOPE','return or type parameter interface changed')
        need(cur['params']=={**old['params'],**{p:t for (q,p),t in seen.items()if q==f}},'E_STORE','signature differs from exact append-only PortID registry')
    return added

class Engine(V.Engine):
    def __init__(self,policy,scope):
        super().__init__(policy,scope);self.signature_components=components()
        self.pins.update(bundle_node_signature_editor=sha(self.signature_components))
    def verify_pins(self):
        super().verify_pins();need(self.signature_components==components(),'E_ENGINE','signature editor source changed')

class Profile(V.Profile):
    def __init__(self,policy,scope,expected):
        self.policy=policy;self.scope=V.editable(scope);need(expected==editor_sha(),'E_ENGINE','exact node signature editor pin differs')
        self.engine=Engine(policy,self.scope)
    def initialize(self,b):
        gate,rep=super().initialize(b)
        rep.update(editor_profile=PROFILE,editor_sha256=editor_sha(),initial_structure=copy.deepcopy(rep['structure']),added_ports=[])
        return gate,rep
    def verify_snapshot(self,s):
        b=V.canonical(s['bundle']);r=V.require_scope(b);rep=s['relation_report'];g=s['gate']
        need(s['schema']=='bind-workspace-relationship-revision-v1'and s['status']=='unpublished_workspace' and s['engine_pins']==self.engine.pins and s['approved_spec_sha']==self.policy.hash,'E_STORE','invalid signature-node snapshot')
        need(V.permission(b,self.scope,s['original_release_locks'])==s['package_locks'],'E_STORE','package lock differs')
        need(rep['editor_profile']==PROFILE and rep['editor_sha256']==editor_sha()and rep['editable_packages']==self.scope and rep['original_release_locks']==s['original_release_locks'],'E_STORE','exact scope/profile mismatch')
        need(rep['structure']==V.structure(b,r) and rep['relation_sha']==sha(r) and rep['constraint_edges']==self.policy.binding_edges(r),'E_STORE','stored owner/module/interface/relation evidence differs')
        verify_added(rep['initial_structure'],rep['structure'],rep['added_ports'])
        need(g['pins']==self.engine.base.pins and g['program_sha']==sha(b)and g['spec_sha']==self.policy.hash and g['status']=='tested' and all(x['passed']for x in g['observed']),'E_GATE','stored original compiler/policy gate differs')
        need({x['root']for x in g['compilations']}==set(r['exports'])|{x['root']for x in self.policy.objects} and set(g['covered'])==set(r['origins']),'E_GATE','stored root/coverage set differs')
        expected={(c['id'],o['id']):sha(o['expected'])for c in self.policy.objects for o in c['cases']}
        need(len(g['observed'])==len(expected)and {(o['constraint_id'],o['case']):o['expected_sha']for o in g['observed']}==expected and all(o['actual_sha']==o['expected_sha']for o in g['observed']),'E_GATE','stored independent observation evidence differs')
        N.verify(V.flat_view(b,r),rep['node_registry'])
    def plan(self,old,req):
        need(isinstance(req,dict),'E_EDIT','exact edit object required')
        if req.get('op')=='add_port':return self.append(old,req)
        b,prepared,preview=super().plan(old,req)
        rep=old['relation_report'];prepared.update(initial_structure=rep['initial_structure'],added_ports=rep['added_ports'])
        preview['impact'].update(editor_profile=PROFILE,editor_sha256=editor_sha(),initial_structure_sha256=sha(rep['initial_structure']),added_ports_sha256=sha(rep['added_ports']))
        blocked=preview['preview_token'] is None;preview.pop('preview_token');preview['preview_token']=None if blocked else sha(preview)
        return b,prepared,preview
    def append(self,old,req):
        need(set(req)=={'op','definition_id','expected_definition_sha','port','type','default_literal'},'E_EDIT','exact append-port source request required')
        b0=V.canonical(old['bundle']);r0=V.require_scope(b0);rep=old['relation_report'];flat0=V.flat_view(b0,r0);reg0=rep['node_registry'];N.verify(flat0,reg0)
        fid=req['definition_id'];need(isinstance(fid,str)and fid in flat0['defs'],'E_REFERENCE','unknown exact definition')
        need(sha(flat0['defs'][fid])==req['expected_definition_sha'],'E_STALE','exact definition fingerprint differs')
        need(not r0['unknown']and not r0['unresolved'],'E_UNKNOWN','cannot migrate unknown or unbound references')
        sites=[c for c in r0['calls']if c['to']==fid]
        affected={fid}|{c['from']for c in sites}
        locked=sorted(q for q in affected if V.coordinate(rep['structure']['owners'][q])not in self.scope)
        if locked:
            e=Error('E_READONLY','signature migration requires changes to locked dependency callers or target');e.evidence={'locked_definitions':locked,'affected_definitions':sorted(affected)};raise e
        # Existing trusted shared semantic editor performs the real source
        # signature/call migration with explicit default and exact anchors.
        b,change=E.apply(b0,req,registry(),context=S.CTX);b=V.canonical(b);r=V.require_scope(b);flat=V.flat_view(b,r)
        current=V.structure(b,r);added=copy.deepcopy(rep['added_ports'])+[{'definition_id':fid,'port':req['port'],'type':req['type']}]
        verify_added(rep['initial_structure'],current,added)
        locks=V.permission(b,self.scope,old['original_release_locks'])
        migrations=change['direct_call_migrations']
        # Verify and replay exact event order against only affected definition
        # objects, retaining even nested-call identities. No content search.
        expected={(c['from'],tuple(c['relative_path'])):c for c in sites}
        need(len(expected)==len(sites)==len(migrations),'E_DIFF','incomplete direct call migration coverage')
        replay={q:copy.deepcopy(flat0['defs'][q])for q in affected}
        replay[fid]['params'][req['port']]=copy.deepcopy(req['type'])
        inv={N.loc(v):i for i,v in reg0['live'].items()};new_locations={};call_rows=[]
        for m in migrations:
            q=m['from'];path=tuple(m['relative_path']);key=(q,path)
            need(key in expected,'E_DIFF','unknown or repeated migration event')
            site=expected.pop(key);n=at(replay[q],path);before=[e['port']for e in n['args']]
            need(m['to']==fid and m['action']=='append_explicit_literal'and m['before']==before==site['eval_order']and m['old_node_sha']==site['node_sha']==sha(n),'E_DIFF','old direct call anchor or evaluation order differs')
            need(key in inv and reg0['live'][inv[key]]['kind']=='expr','E_STORE','static call lacks prior NodeID')
            old_edges=copy.deepcopy(n['args'])
            n['args'].append({'port':req['port'],'value':{'op':'const','value':copy.deepcopy(req['default_literal'])}})
            need(m['after']==before+[req['port']] and m['new_node_sha']==sha(n)and n['args'][:-1]==old_edges,'E_DIFF','appended argument event differs')
            loc=(q,path+('args',len(before),'value'));need(loc not in new_locations,'E_DIFF','duplicate new argument location')
            new_locations[loc]=m
            call_rows.append({**m,'call_node_id':inv[key],'old_argument_value_node_ids':[inv[q,path+('args',i,'value')]for i in range(len(before))],
                              'new_argument_relative_path':list(loc[1]),'new_port_id':req['port']})
        need(not expected and set(change['changed_definitions'])==affected and all(replay[q]==flat['defs'][q]for q in affected)and all(flat0['defs'][q]==flat['defs'][q]for q in flat0['defs']if q not in affected),'E_DIFF','replayed candidate is not exact migrated source')
        # All old concrete semantic paths keep the same IDs/kinds; only new
        # literal argument value nodes may be allocated. No identity retirement.
        want=N.locations(flat);have=N.locations(flat0)
        need(all(want.get(k)==v for k,v in have.items())and set(want)-set(have)==set(new_locations),'E_DIFF','migration did not preserve exact old structure')
        reg=copy.deepcopy(reg0);allocated={}
        for (q,p)in sorted(new_locations,key=N.order_key):
            need(want[q,p]=='expr','E_DIFF','new argument must be expression')
            allocated[q,p]=N.new_id(reg,q,p,'expr')
        N.verify(flat,reg)
        for i,v in reg0['live'].items():
            q,p=N.loc(v);related=any(q==f and N.prefix(p,path)for f,path in [(x['from'],tuple(x['relative_path']))for x in migrations])
            need(reg['live'][i]==v,'E_DIFF','prior stable identity moved')
            if not related:need(sha(N.node(flat0,v))==sha(N.node(flat,reg['live'][i])),'E_DIFF','unaffected old expression changed')
        for row in call_rows:
            row['new_argument_value_node_id']=allocated[row['from'],tuple(row['new_argument_relative_path'])]
            node=at(flat['defs'][row['from']],row['relative_path']);row['final_call_node_sha']=sha(node)
        # Original independent policy decides whether the affected boundary
        # needs explicit reapproval; source edit never changes that policy.
        changed=sorted(q for q in r['definitions']if r0['definitions'][q]!=r['definitions'][q]);need(set(changed)==affected,'E_DIFF','unexpected source definitions changed')
        impact=self.policy.impact(r0,r,changed);pending=[x for x in impact if x['status']=='needs_reapproval'];blocked=bool(pending or r['unknown']or r['unresolved'])
        info={'editor_profile':PROFILE,'editor_sha256':editor_sha(),'operation':'append_explicit_port','target_definition_id':fid,
              'new_port_id':req['port'],'direct_call_migrations':call_rows,'allocated_node_ids':list(allocated.values()),'retired_node_ids':[],
              'editable_packages':self.scope,'original_release_locks':old['original_release_locks'],'candidate_package_locks':locks,
              'changed_definitions':changed,'reverse_dependency_closure':sorted(R.reverse(r0,changed)|R.reverse(r,changed)),
              'signature_changed':[fid],'workspace_only_release_review':[fid]if fid in r['exports']else[],
              'constraints':impact,'pending_approval':pending,'unresolved':r['unresolved'],'unknown':r['unknown'],
              'relation_sha':sha(r),'identity_registry_sha256':sha(reg),'initial_structure_sha256':sha(rep['initial_structure']),
              'added_ports_sha256':sha(added),'state':'draft_requires_checks'}
        preview={'schema':'bind-public-project-preview-v1','program':program_pin(old),'request':copy.deepcopy(req),'normalized_request':copy.deepcopy(req),
                 'candidate_source_sha256':sha(b),'spec_sha256':self.policy.hash,'impact':info,'status':'needs_reapproval'if pending else 'blocked_connections'if blocked else 'unvalidated_proposal'}
        preview['preview_token']=None if blocked else sha(preview)
        return b,{'relations':r,'node_registry':reg,'structure':current,'initial_structure':rep['initial_structure'],'added_ports':added},preview
    def validate(self,old,b,prepared,report):
        need(sha(prepared['initial_structure'])==report['impact']['initial_structure_sha256']and sha(prepared['added_ports'])==report['impact']['added_ports_sha256'],'E_STORE','private port/structure data differs from preview')
        g,rep=super().validate(old,b,prepared,report)
        rep.update(initial_structure=prepared['initial_structure'],added_ports=prepared['added_ports']);return g,rep

class Authority(V.Authority):
    def __init__(self,path,policy,*,expected_store_id,expected_approved_sha256,expected_frozen_head_sha256=None,allow_write=False,editor_sha256,editable_packages):
        self.path=Path(path).resolve();self.policy=policy;self.expected_id=expected_store_id;self.frozen=expected_frozen_head_sha256 is not None;self.allow_write=allow_write
        need(policy.hash==expected_approved_sha256 and not(self.frozen and allow_write),'E_POLICY','host approval or readonly differs')
        self.profile=Profile(policy,editable_packages,editor_sha256);self.engine=self.profile.engine
        self.project=R.Project(self.path,policy,self.profile,readonly=True,create=False)
        try:
            h=self.head_pin()
            if self.frozen:need(h['snapshot_sha256']==expected_frozen_head_sha256,'E_STALE','frozen host head differs')
        except BaseException:self.project.close();raise
    def query_input(self,pin,*,historical=False):
        x=super().query_input(pin,historical=historical);x['authority']['editor_profile']=PROFILE;return x

def new_project(path,policy,scope,source):
    profile=Profile(policy,scope,editor_sha());b=V.canonical(source);gate,rep=profile.initialize(b)
    s=profile.snapshot(b,1,uuid.uuid4().hex,None,gate,rep)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_CLOEXEC,0o600);os.close(fd)
    p=R.Project(path,policy,profile)
    try:p._verify_snapshot(s,s['store_id'],1,sha(s));p._insert_initial(s)
    finally:p.close()
    return s

def query(s,req):
    budget=req.get('max_bytes',8192);need(type(budget)is int and 512<=budget<=65536,'E_QUERY','byte budget 512..65536')
    if req['relation']!='signature-anchor':
        out=V.query(s,req);out['editor_profile']=PROFILE
        if len(canon(out))+1>budget and req['relation']=='node-list':
            while out['nodes'] and len(canon(out))+1>budget:
                out['nodes'].pop();out['next_cursor']=req.get('cursor',0)+len(out['nodes'])
            need(out['nodes'],'E_BUDGET','cannot fit next identity row')
        need(len(canon(out))+1<=budget,'E_BUDGET','metadata exceeds byte budget');return out
    need(set(req)<={'relation','definition_id','call_node_id','max_bytes'}and ('definition_id'in req)!=('call_node_id'in req),'E_QUERY','one exact definition or call node anchor required')
    r=V.require_scope(s['bundle']);flat=V.flat_view(s['bundle'],r);rep=s['relation_report'];reg=N.verify(flat,rep['node_registry'])
    if 'call_node_id'in req:
        row=N.resolve(reg,req['call_node_id']);node=N.node(flat,row);need(row['kind']=='expr' and node.get('op')=='call','E_QUERY','exact ordinary call NodeID required')
        fid=R.target_q(rep['structure']['owners'][row['definition_id']],node['target'])
    else:fid=req['definition_id']
    need(isinstance(fid,str)and fid in flat['defs'],'E_REFERENCE','unknown exact definition')
    owner=rep['structure']['owners'][fid];k=V.coordinate(owner)
    rows=[c for c in r['calls']if c['to']==fid]
    out={'ok':True,'program':program_pin(s),'editor_profile':PROFILE,'definition_id':fid,'definition_sha256':sha(flat['defs'][fid]),
         'signature':r['definitions'][fid]['signature'],'owner':{**owner,'package_sha256':s['package_locks'][k],'editable':k in rep['editable_packages']},
         'inbound_static_calls':len(rows),'locked_caller_count':sum(V.coordinate(rep['structure']['owners'][c['from']])not in rep['editable_packages']for c in rows),'max_bytes':budget}
    if 'call_node_id'in req:out['source_call_node_id']=req['call_node_id']
    need(len(canon(out))+1<=budget,'E_BUDGET','signature exceeds byte budget');return out
