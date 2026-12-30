"""New explicit typed-port-edit-v1 profile. One original Project snapshot.
Independent persistent PortIDs, retired names, and display order in authority
relation_report; actual compiler slot order and call evaluation are projections.
"""
from __future__ import annotations
import copy,json,subprocess,tempfile
from pathlib import Path
import typed_node_profile as tn
import typed_signature as add
import typed_signature_delete as remove
from flat_profile import FlatProfile,pin,sha,canon,at,need,Error,file_sha
PROFILE='typed-port-edit-v1'
REGISTRY='bind-stable-port-registry-v1'
LIMIT=16384
# Reuse exact independently tested adapter functions, not scoped monkeypatches.
add.tn=tn;remove.tn=tn

def exact(x,required,optional=()):
    need(isinstance(x,dict)and set(required)<=set(x)<=set(required)|set(optional),'E_EDIT','exact port identity profile fields')

def serial(i):
    need(isinstance(i,str)and i.startswith('port:')and i[5:].isascii()and i[5:].isdigit()and str(int(i[5:]))==i[5:] and int(i[5:])>0,'E_STORE','invalid PortIdentity')
    return int(i[5:])

def alloc(r,f,n,pos):
    k=r['next_serial'];need(k<=LIMIT,'E_RESOURCE','PortIdentity allocation exhausted');i='port:'+str(k);r['next_serial']+=1
    r['live'][i]={'definition_id':f,'name':n}
    r['display'][f].insert(pos,i);return i

def initial(source):
    r={'schema':REGISTRY,'next_serial':1,'live':{},'retired':{},'display':{}}
    for f,d in sorted(source['defs'].items()):
        r['display'][f]=[]
        for n,t in sorted(d['params'].items()):alloc(r,f,n,len(r['display'][f]))
    verify(source,r);return r

def verify(source,r):
    exact(r,('schema','next_serial','live','retired','display'));need(r['schema']==REGISTRY and type(r['next_serial'])is int and 1<=r['next_serial']<=LIMIT+1,'E_STORE','invalid port registry')
    need(all(isinstance(r[k],dict)for k in ('live','retired','display')),'E_STORE','invalid registry tables')
    ids=list(r['live'])+list(r['retired']);need(len(ids)==len(set(ids))and sorted(serial(i)for i in ids)==list(range(1,r['next_serial'])),'E_STORE','PortIdentity allocation reuse/gap')
    actual={};tombs=set()
    for i,v in r['live'].items():
        exact(v,('definition_id','name'));f,n=v['definition_id'],v['name'];need(isinstance(f,str)and isinstance(n,str)and(f,n)not in actual,'E_STORE','ambiguous live port identity')
        actual[f,n]=i
    for i,v in r['retired'].items():
        exact(v,('definition_id','name','type','retired_revision'));f,n=v['definition_id'],v['name'];need(isinstance(f,str)and isinstance(n,str)and(f,n)not in actual and(f,n)not in tombs and type(v['retired_revision'])is int and v['retired_revision']>=2,'E_STORE','retired port name reused/ambiguous')
        tn.type_value(v['type']);tombs.add((f,n))
    wanted={(f,n)for f,d in source['defs'].items()for n in d['params']}
    need(set(actual)==wanted,'E_STORE','live PortIdentity coverage differs from exact source')
    need(set(r['display'])==set(source['defs']),'E_STORE','display function coverage differs')
    for f,order in r['display'].items():
        need(isinstance(order,list)and all(isinstance(i,str)for i in order)and len(order)==len(set(order)) and set(order)=={i for i,v in r['live'].items()if v['definition_id']==f},'E_STORE','display order is not a precise permutation of live PortIDs')
    return r

def resolve(r,i):
    need(isinstance(i,str),'E_EDIT','stable PortID required')
    need(i not in r['retired'],'E_ID_RETIRED','stable PortID retired')
    need(i in r['live'],'E_REFERENCE','unknown stable PortID');return r['live'][i]

def abi(engine,source,revision,expected_ir):
    """Actual checked-IR VM function port slots; not assumed native C ABI."""
    engine.verify_pins()
    with tempfile.TemporaryDirectory(prefix='port-abi-')as d:
        p=Path(d)/'src.json';p.write_bytes(canon(source))
        try:q=subprocess.run([str(engine.core),'translate',str(p),'--expect-source-sha',sha(source),'--revision',str(revision)],capture_output=True,timeout=30)
        except subprocess.TimeoutExpired as e:raise Error('E_TIMEOUT','actual VM ABI translation deadline') from e
    engine.verify_pins();need(len(q.stdout)<=64*1024**2,'E_RESOURCE','actual checked IR exceeds ABI query budget')
    x=json.loads(q.stdout);need(q.returncode==0 and x.get('ok')is True and x.get('source_sha256')==sha(source)and x.get('revision')==revision and x.get('independent_transport_verified')is True and x.get('checked_ir_sha256')==expected_ir and isinstance(x.get('ir'),dict)and sha(x['ir'])==expected_ir,'E_PIN','actual checked IR ABI receipt differs')
    functions=x['ir']['functions'];out={}
    for fn in functions:
        f=fn['id'];need(f in source['defs']and f not in out,'E_PIN','actual VM function identity differs')
        ports=fn['ports'];need([p['slot']for p in ports]==list(range(len(ports))) and {p['id']:p['type']for p in ports}==source['defs'][f]['params'],'E_PIN','actual VM port slots/types differ from exact source')
        out[f]=[p['id']for p in ports]
    need(set(out)==set(source['defs']),'E_SCOPE','actual checked VM function coverage differs')
    return out

def sigdraft(s,action,design,index=None,identity=None):
    source=s['source'];rep=s['relation_report'];r=verify(source,rep['port_registry']);nodes=rep['identity_registry'];tn.verify(source,nodes)
    need(action in ('add','delete')and isinstance(design,dict),'E_EDIT','exact port signature action')
    f=design.get('definition_id');n=design.get('port_id');need(isinstance(f,str)and f in source['defs']and isinstance(n,str),'E_REFERENCE','exact named function and port key')
    if action=='add':
        need(identity is None and type(index)is int and 0<=index<=len(r['display'][f]),'E_EDIT','explicit display insertion position')
        need(not any(v['definition_id']==f and v['name']==n for v in r['retired'].values()),'E_ID_RETIRED','deleted port name cannot be reused in this definition')
        d=add.draft(source,nodes,pin(s),design)
    else:
        need(index is None,'E_EDIT','deletion uses exact stable PortIdentity')
        v=resolve(r,identity);need((v['definition_id'],v['name'])==(f,n),'E_STALE','PortIdentity does not identify selected definition/name')
        d=remove.draft(source,nodes,pin(s),design)
    return {'schema':'bind-port-signature-draft-v1','action':action,'program':pin(s),'port_identity':identity,'display_index':index,'port_registry_sha256':sha(r),'design':copy.deepcopy(design),'adapter_draft':d}

class PortProfile(tn.TypedNodeProfile):
    def __init__(self,policy,core=tn.CORE,core_sha=tn.CORE_SHA):
        super().__init__(policy,core,core_sha)
        extra={'typed_port_profile':Path(__file__).resolve(),'port_add_planner':Path(add.__file__).resolve(),'port_delete_planner':Path(remove.__file__).resolve()}
        self.engine.components.update(extra);self.engine.pins.update({k:file_sha(v)for k,v in extra.items()});self.engine.verify_pins()
    def initialize(self,s):
        g,rep=super().initialize(s)
        return g,{**rep,'editor_profile':PROFILE,'port_registry':initial(s)}
    def verify_snapshot(self,s):
        FlatProfile.verify_snapshot(self,s);rep=s['relation_report'];need(rep.get('editor_profile')==PROFILE,'E_STORE','not explicit typed-port-edit-v1')
        tn.verify(s['source'],rep['identity_registry']);r=verify(s['source'],rep['port_registry'])
        need(all(v['retired_revision']<=s['revision'] for v in r['retired'].values()),'E_STORE','future retired PortIdentity')
    def plan(self,old,req):
        need(isinstance(req,dict)and isinstance(req.get('op'),str),'E_EDIT','exact port profile operation')
        s=old['source'];r=copy.deepcopy(old['relation_report']['port_registry']);nodes=old['relation_report']['identity_registry'];op=req['op']
        if op=='port_display_reorder_v1':
            exact(req,('op','definition_id','expected_port_registry_sha','order'));f=req['definition_id'];need(isinstance(f,str)and f in r['display'],'E_REFERENCE','exact definition')
            need(req['expected_port_registry_sha']==sha(r),'E_STALE','port registry/version differs')
            order=req['order'];need(isinstance(order,list)and all(isinstance(i,str)for i in order)and len(order)==len(set(order))and set(order)==set(r['display'][f]),'E_EDIT','display order must be exact live PortID permutation')
            before=copy.deepcopy(r['display'][f]);r['display'][f]=copy.deepcopy(order);b=s;nr=copy.deepcopy(nodes);change={'definition_id':f,'operation':op,'before_display_order':before,'after_display_order':order,'source_unchanged':True,'retired_port_ids':[],'allocated_port_ids':[]}
        elif op in ('port_signature_add_v1','port_signature_delete_v1'):
            isadd=op=='port_signature_add_v1'
            exact(req,('op','draft_sha256','design','display_index','bindings')if isadd else('op','draft_sha256','design','port_identity','confirmations','replacements'))
            d=sigdraft(old,'add'if isadd else'delete',req['design'],req.get('display_index'),req.get('port_identity'))
            need(sha(d)==req['draft_sha256'],'E_STALE','exact port signature draft differs')
            f=req['design']['definition_id'];name=req['design']['port_id'];before=copy.deepcopy(r['display'][f])
            if isadd:
                b,nr,change=add.complete(s,nodes,d['adapter_draft'],req['bindings']);i=alloc(r,f,name,req['display_index']);created=[i];retired=[]
            else:
                b,nr,change=remove.complete(s,nodes,d['adapter_draft'],req['confirmations'],req['replacements']);i=req['port_identity'];v=r['live'].pop(i);r['retired'][i]={**v,'type':copy.deepcopy(s['defs'][f]['params'][name]),'retired_revision':old['revision']+1};r['display'][f].remove(i);retired=[i];created=[]
            change={**change,'before_display_order':before,'after_display_order':copy.deepcopy(r['display'][f]),'retired_port_ids':retired,'allocated_port_ids':created}
        else:
            b,nr,change=tn.apply(s,req,nodes);f=change['definition_id']
        verify(b,r);tn.verify(b,nr)
        prepared=self.engine.prepare(b,old['revision']+1);p=prepared['projection'];pending=prepared['impact']['pending_approval']
        # Reorder is source-identical and specifically must not change the actual checked VM.
        if op=='port_display_reorder_v1':
            need(sha(b)==sha(s)and prepared['check']['checked_ir_sha256']==old['gate']['checked']['checked_ir_sha256'],'E_DIFF','display reorder altered actual source or checked ABI')
            change['checked_ir_unchanged']=True
        report={'schema':'bind-flat-preview-v1','editor_profile':PROFILE,'program':pin(old),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':old['revision']+1,'change':change,'approval_impact':prepared['impact'],'checked_receipt_sha256':sha(prepared['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'needs_reapproval'if pending else'checked_candidate_execution_pending','affected_constraints':[{'constraint_id':k,'predicate_dependencies':v['predicate_dependencies'],'target_dependencies':v['observed_implementation_dependencies']}for k,v in sorted(p['rows'].items())if f in {d['def_id']for d in v['predicate_dependencies']+v['observed_implementation_dependencies']}],'runtime_cases':'not_run_in_preview','identity_registry':nr,'port_registry':r}
        report['preview_token']=None if pending else sha(report);return b,prepared,report

def query(s,req,profile):
    source=s['source'];rep=s['relation_report'];need(rep.get('editor_profile')==PROFILE,'E_SCOPE','explicit typed port profile needed')
    r=verify(source,rep['port_registry']);nr=rep['identity_registry'];tn.verify(source,nr)
    rel=req.get('relation')
    if rel in ('node','node-list'):
        # New explicit profile reads the same exact original registry, with the
        # true authority snapshot pin and the additional PortRegistry digest.
        budget=req.get('max_bytes',8192);need(type(budget)is int and 512<=budget<=65536,'E_QUERY','node byte budget 512..65536')
        inv={tn.loc(v):i for i,v in nr['live'].items()}
        out={'ok':True,'program':pin(s),'editor_profile':PROFILE,'identity_registry_sha256':sha(nr),'port_registry_sha256':sha(r),'max_bytes':budget}
        def card(i):
            v=tn.resolve(nr,i);f,p=tn.loc(v);x=tn.node(source,v);n={'node_id':i,**v,'node_sha':sha(x)}
            if v['kind']=='stmt':
                bp=p[:-1];j=p[-1];n.update(block_id=inv[f,bp],previous_node_id=inv.get((f,bp+(j-1,))),next_node_id=inv.get((f,bp+(j+1,))))
            elif v['kind']=='case':
                n.update(case_id=p[-1],match_node_id=inv[f,p[:-2]],body_block_id=inv[f,p+('body',)],binder_node_id=inv.get((f,p+('bind',))))
            elif v['kind']=='binder':n.update(bound_name=x,case_node_id=inv[f,p[:-1]])
            elif v['kind']=='exit':n.update(exit_id=p[-1],payload_type=x)
            return n
        if rel=='node':
            exact(req,('relation','node_id'),('max_bytes','expand'));need(type(req.get('expand',True))is bool,'E_QUERY','expand must be Bool')
            i=req['node_id'];out['node']=card(i)
            if req.get('expand',True):out['node']['value']=tn.node(source,nr['live'][i])
        else:
            exact(req,('relation','definition_id'),('max_bytes','cursor'));f=req['definition_id'];need(isinstance(f,str)and f in source['defs'],'E_REFERENCE','exact definition')
            ids=[i for i in sorted(nr['live'],key=tn.serial)if nr['live'][i]['definition_id']==f];cur=req.get('cursor',0);need(type(cur)is int and 0<=cur<=len(ids),'E_QUERY','cursor outside definition')
            out.update(definition_id=f,total=len(ids),nodes=[],next_cursor=None)
            for j,i in enumerate(ids[cur:],cur):
                v=nr['live'][i];out['nodes'].append({'node_id':i,**v,'node_sha':sha(tn.node(source,v))});out['next_cursor']=j+1 if j+1<len(ids)else None
                if len(canon(out))+1>budget:out['nodes'].pop();out['next_cursor']=j;break
            need(out['nodes']or cur==len(ids),'E_BUDGET','next typed port identity row exceeds budget')
        need(len(canon(out))+1<=budget,'E_BUDGET','node response exceeds requested byte budget');return out
    if rel=='port-display':
        exact(req,('relation','definition_id'),('max_bytes',));f=req['definition_id'];need(isinstance(f,str)and f in r['display'],'E_REFERENCE','exact definition')
        out={'ok':True,'program':pin(s),'editor_profile':PROFILE,'definition_id':f,'port_registry_sha256':sha(r),'display_order':r['display'][f],'ports':[{'port_identity':i,**r['live'][i],'type':source['defs'][f]['params'][r['live'][i]['name']],'display_index':j}for j,i in enumerate(r['display'][f])]}
        budget=req.get('max_bytes',65536);need(type(budget)is int and 512<=budget<=65536 and len(canon(out))+1<=budget,'E_BUDGET','exact display query exceeds byte budget');return out
    if rel=='port-signature-draft':
        exact(req,('relation','action','design'),('display_index','port_identity','max_bytes'));d=sigdraft(s,req['action'],req['design'],req.get('display_index'),req.get('port_identity'))
        out={'ok':True,'program':pin(s),'draft':d,'draft_sha256':sha(d),'editor_profile':PROFILE}
    else:
        exact(req,('relation',),('definition_id','port_identity','include_retired','max_bytes'));need(rel in ('port-list','port'),'E_QUERY','exact port query')
        if rel=='port':
            f=resolve(r,req.get('port_identity'))['definition_id'];ident=req['port_identity']
        else:
            f=req.get('definition_id');ident=None;need(isinstance(f,str)and f in r['display'],'E_REFERENCE','exact definition')
        vm=abi(profile.engine,source,s['revision'],s['gate']['checked']['checked_ir_sha256'])[f]
        names={v['name']:i for i,v in r['live'].items()if v['definition_id']==f};order=r['display'][f]
        rows=[{'port_identity':i,**r['live'][i],'type':source['defs'][f]['params'][r['live'][i]['name']],'display_index':j,'vm_abi_slot':vm.index(r['live'][i]['name'])}for j,i in enumerate(order)if ident is None or i==ident]
        calls=[];inv={tn.loc(v):i for i,v in nr['live'].items()}
        for i,v in nr['live'].items():
            if v['kind']!='expr':continue
            z=tn.node(source,v)
            if z.get('op')!='call'or z.get('target')!=f:continue
            owner,p=tn.loc(v);edges=[{'port_identity':names[e['port']],'name':e['port'],'argument_node_id':inv[owner,p+('args',j,'value')],'evaluation_index':j}for j,e in enumerate(z['args'])]
            calls.append({'call_node_id':i,'owner':owner,'evaluation_edges':edges})
        out={'ok':True,'program':pin(s),'editor_profile':PROFILE,'definition_id':f,'port_registry_sha256':sha(r),'ports':rows,'display_order':order,'checked_vm_abi_order':[names[n]for n in vm],'checked_ir_sha256':s['gate']['checked']['checked_ir_sha256'],'calls':calls,'abi_scope':'actual checked IR VM slots, not platform native binary ABI','call_scope':'exact direct static call source projection; no dynamic reachability claims','retired_ports':[{'port_identity':i,**v}for i,v in r['retired'].items()if v['definition_id']==f]if req.get('include_retired')is True else[]}
    budget=req.get('max_bytes',65536);need(type(budget)is int and 512<=budget<=65536 and len(canon(out))+1<=budget,'E_BUDGET','bounded exact port query exceeds requested bytes');return out
