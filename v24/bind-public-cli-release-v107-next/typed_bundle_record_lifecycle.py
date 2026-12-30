"""Stable field identity scoped to a unique direct record-return producer.
Never identifies structural types by field spelling. Closed bundle, exact consumers.
"""
from __future__ import annotations
import copy,re
from pathlib import Path
import typed_bundle_port_profile as bp
from typed_bundle_node_profile import tn,sha,canon,at,need,Error,pin,file_sha,exact,source_views,node,verify,portreg,refs,locations
PROFILE='typed-bundle-record-lifecycle-v1'
SCALARS={'i64','text','bool','unit'}
REG='bind-return-record-field-registry-v2'
CTOR=('body',0,'value','fields')
def anchors(defs):
    out={}
    for f,fn in defs.items():
        b=fn['body'];t=fn.get('returns')
        if not(isinstance(t,dict)and set(t)=={'record'}and isinstance(t['record'],dict)and len(b)==1 and b[0].get('op')=='end'and isinstance(b[0].get('value'),dict)and b[0]['value'].get('op')=='record'):continue
        fields=b[0]['value'].get('fields');need(isinstance(fields,dict)and set(fields)==set(t['record']),'E_SCOPE','direct record constructor field set differs')
        out[f]=t['record']
    return out
def allocate(r,f,n):
    i='field:'+str(r['next']);r['next']+=1;need(r['next']<=16384,'E_RESOURCE','field identity budget');r['live'][i]={'definition_id':f,'name':n};return i
def initial(defs):
    r={'schema':REG,'next':1,'live':{},'retired':{},'initial_next':1}
    for f,fields in sorted(anchors(defs).items()):
        for n in sorted(fields):allocate(r,f,n)
    r['initial_next']=r['next'];return check(defs,r)
def check(defs,r):
    exact(r,('schema','next','live','retired','initial_next'));need(r['schema']==REG and type(r['next'])is int and 1<=r['next']<=16384 and isinstance(r['live'],dict),'E_STORE','field identity registry shape')
    need(type(r['initial_next'])is int and 1<=r['initial_next']<=r['next'] and isinstance(r['retired'],dict) and not set(r['live'])&set(r['retired']) and set(r['live'])|set(r['retired'])=={'field:'+str(i)for i in range(1,r['next'])},'E_STORE','stable field identity sequence differs')
    pairs=[]
    for i,v in r['retired'].items():
        exact(v,('definition_id','name','type','retired_revision'));need(int(i.split(':')[1])>=r['initial_next'] and type(v['retired_revision'])is int and v['retired_revision']>=2 and isinstance(v['definition_id'],str)and isinstance(v['name'],str),'E_STORE','invalid field tombstone')
    for v in r['live'].values():exact(v,('definition_id','name'));pairs.append((v['definition_id'],v['name']))
    need(len(pairs)==len(set(pairs)) and set(pairs)=={(f,n)for f,fields in anchors(defs).items()for n in fields},'E_STORE','stable field registry exact anchor coverage differs')
    need(not set(pairs)&{(v['definition_id'],v['name'])for v in r['retired'].values()},'E_STORE','retired field name reused');return r
def schema(s):
    source=s['source'];orig,defs=source_views(source);rep=s['relation_report'];return orig,defs,verify(defs,rep['identity_registry']),portreg(defs,rep['port_registry']),check(defs,rep['field_registry'])
def consumers(orig,defs,r,pr,f):
    rel=refs(orig,defs,r,pr,f);need(not rel['closures'] and not rel['type_refs'],'E_DYNAMIC','closure or type-level producer reference needs separate semantic migration')
    for q in rel['dynamic']:need(set(q['argument_ports'])-set(defs[f]['params']),'E_DYNAMIC','dynamic invocation may return selected producer shape')
    inv={tn.loc(v):i for i,v in r['live'].items()};out=[]
    for site in rel['calls']:
        owner=site['owner'];p=tuple(site['path']);kind='escape';par=None;key=None;ki=None
        if len(p)>=2 and p[-2:]==('args',0):
            parent=p[:-2];x=at(defs[owner],parent)
            if isinstance(x,dict)and x.get('op')=='prim'and x.get('name')in ('get','has','drop_key')and isinstance(x.get('args'),list)and len(x['args'])==2:
                k=x['args'][1];need(isinstance(k,dict)and k.get('op')=='const'and type(k.get('value'))is str,'E_DYNAMIC','record key is not an exact constant')
                kind=x['name'];par=inv[owner,parent];key=k['value'];ki=inv[owner,parent+('args',1)]
        out.append({**site,'consumer_kind':kind,'consumer_node_id':par,'key':key,'key_node_id':ki,'key_node_sha':sha(node(defs,r['live'][ki]))if ki else None})
    return out,rel['dynamic']
def draft(s,d,policy):
    exact(d,('action','definition_id','expected_definition_sha'),('field_identity','new_name','new_type'))
    orig,defs,r,pr,fr=schema(s);f=d['definition_id'];a=d['action'];need(f in defs and sha(defs[f])==d['expected_definition_sha'],'E_STALE','exact producer fingerprint differs')
    need(f in anchors(defs),'E_SCOPE','only a unique direct record-return constructor is admitted; structural record type is not nominal')
    need(f not in {q['entry']for q in policy.doc['cases']}and f!=bp.bn.eligibility(s['source'])[0],'E_EXTERN','approved entry record contract external migration required')
    fields=anchors(defs)[f];n=None;ty=None
    if a in ('rename','type','delete'):
        i=d.get('field_identity');need(i not in fr['retired'],'E_ID_RETIRED','field identity retired');need(i in fr['live'] and fr['live'][i]['definition_id']==f,'E_REFERENCE','exact field identity in this producer')
        n=fr['live'][i]['name'];ty=fields[n]
    if a in ('rename','add'):
        new=d.get('new_name');need(isinstance(new,str)and bool(re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]{0,63}',new))and new not in fields,'E_EDIT','new distinct field name required');need(not any(v['definition_id']==f and v['name']==new for v in fr['retired'].values()),'E_ID_RETIRED','retired field name cannot be reused')
    if a in ('type','add'):
        need(isinstance(d.get('new_type'),str)and d['new_type']in SCALARS,'E_SCOPE','explicit scalar field type supported')
    if a=='type':need(bp.leaf(at(defs[f],CTOR)[n]),'E_EFFECT','type migration would replace existing executable constructor expression')
    if a=='rename':exact(d,('action','definition_id','expected_definition_sha','field_identity','new_name'))
    elif a=='add':exact(d,('action','definition_id','expected_definition_sha','new_name','new_type'))
    elif a=='type':exact(d,('action','definition_id','expected_definition_sha','field_identity','new_type'))
    elif a=='delete':
        exact(d,('action','definition_id','expected_definition_sha','field_identity'));need(int(d['field_identity'].split(':')[1])>=fr['initial_next'],'E_EXTERN','deletion limited to explicitly added field; original contract cannot be removed');need(bp.leaf(at(defs[f],CTOR)[n]),'E_EFFECT','deleted constructor field may evaluate an effect')
    else:raise Error('E_EDIT','add/rename/type field change required')
    sites,dyn=consumers(orig,defs,r,pr,f);need(len(sites)<=256,'E_RESOURCE','bounded field migration sites')
    # Any direct whole-record escape must be explicitly adapted on addition,
    # not inferred. Subsequent rename/type only known key users admitted.
    for site in sites:
        if a=='delete':need(site['consumer_kind']=='drop_key' and site['key']==n,'E_PENDING','deleting only field hidden by exact explicit old-shape adapter is supported')
        if a=='add'and site['consumer_kind']=='drop_key':raise Error('E_PENDING','existing whole-record drop requires separate projection for new field')
        if a=='rename'and site['key']==d['new_name']:raise Error('E_PENDING','destination field already observed by this consumer')
        if site['consumer_kind']=='escape':need(a=='add','E_PENDING','whole record escapes: explicit compatible projection needed before rename/type')
        if a in ('rename','type') and site['consumer_kind']=='drop_key' and site['key']!=n:
            raise Error('E_PENDING','drop of another key leaves selected field escaping')
    return {'schema':'bind-return-record-field-draft-v1','program':pin(s),'design':copy.deepcopy(d),'old_name':n,'old_type':ty,'fields':copy.deepcopy(fields),'sites':sites,'dynamic_exclusions':[v['node_id']for v in dyn],'field_registry_sha256':sha(fr),'node_registry_sha256':sha(r),'scope':'exact direct producer-return record identity, not all same shaped records'}
def apply(s,d,req):
    if d['design']['action']=='delete':return delete(s,d,req)
    orig,defs,oldr,pr,oldfr=schema(s);r=copy.deepcopy(oldr);fr=copy.deepcopy(oldfr);src=s['source'];b=copy.deepcopy(src);_,bd=source_views(b);design=d['design'];f=design['definition_id'];a=design['action'];n=d['old_name'];name=design.get('new_name',n)
    field_type=bd[f]['returns']['record'];ctor=at(bd[f],CTOR)
    sites={q['call_node_id']:q for q in d['sites']};conf=req['confirmations'];need(isinstance(conf,list),'E_EDIT','explicit consumer confirmations');got={}
    for q in conf:
        exact(q,('call_node_id','old_node_sha','handling'));i=q['call_node_id'];need(i in sites and i not in got and q['old_node_sha']==sites[i]['old_node_sha'],'E_STALE','exact distinct call fingerprint')
        expected='drop_added'if sites[i]['consumer_kind']=='escape'else'keep_constant_key'
        if a=='rename'and sites[i]['key']==n:expected='rename_constant_key'
        need(q['handling']==expected,'E_PENDING','explicit precise consumer handling required');got[i]=q
    need(set(got)==set(sites),'E_PENDING','explicitly confirm every known producer call')
    val=req['constructor_value']
    if a in ('add','type'):
        need(bp.leaf(val),'E_PENDING','explicit scalar constructor value required')
        ctor[name]=copy.deepcopy(val);field_type[name]=design['new_type']
    else:
        need(val is None,'E_EDIT','rename preserves actual constructor expression');ctor[name]=ctor.pop(n);field_type[name]=field_type.pop(n)
    if a=='add':pid=allocate(fr,f,name)
    else:
        pid=design['field_identity']
        if a=='rename':fr['live'][pid]['name']=name
    wraps=[];keyed=[]
    for i,site in sites.items():
        owner=site['owner'];p=tuple(site['path'])
        if got[i]['handling']=='drop_added':
            # Existing call is evaluated exactly once as first argument;
            # outer constant-key drop is explicit compatibility projection.
            old=at(bd[owner],p);at(bd[owner],p[:-1])[p[-1]]={'op':'prim','name':'drop_key','args':[old,{'op':'const','value':name}]};wraps.append((owner,p))
        elif got[i]['handling']=='rename_constant_key':
            k=oldr['live'][site['key_node_id']];at(bd[owner],k['path'])['value']=name;keyed.append(site['key_node_id'])
    for i,v in r['live'].items():
        owner,p=tn.loc(v);q=list(p)
        if a=='rename'and owner==f and tn.prefix(CTOR+(n,),p):q[len(CTOR)]=name
        for g,k in wraps:
            if owner==g and tn.prefix(k,p):q[len(k):len(k)]=['args',0]
        v['path']=q
    wanted=locations(bd);have={tn.loc(v):v['kind']for v in r['live'].values()};need(all(wanted.get(k)==v for k,v in have.items()),'E_DIFF','existing NodeID path migration differs')
    newids=[]
    for (owner,p),k in sorted(wanted.items(),key=lambda z:tn.order_key(z[0])):
        if (owner,p)not in have:newids.append(tn.allocate(r,owner,p,k))
    verify(bd,r);portreg(bd,pr);check(bd,fr)
    restored=copy.deepcopy(b);_,rd=source_views(restored)
    rt=rd[f]['returns']['record'];rc=at(rd[f],CTOR)
    if a=='add':del rt[name];del rc[name]
    elif a=='rename':rt[n]=rt.pop(name);rc[n]=rc.pop(name)
    else:rt[n]=copy.deepcopy(d['old_type']);rc[n]=copy.deepcopy(at(defs[f],CTOR)[n])
    for owner,p in sorted(wraps,key=lambda t:len(t[1])):
        z=at(rd[owner],p);at(rd[owner],p[:-1])[p[-1]]=z['args'][0]
    for i in keyed:
        v=oldr['live'][i];at(rd[v['definition_id']],v['path'])['value']=n
    need(canon(restored)==canon(src),'E_DIFF','inverse exact source migration differs')
    for i,site in sites.items():
        actual=node(bd,r['live'][i]);need(actual['op']=='call'and actual['args']==node(defs,oldr['live'][i])['args'],'E_DIFF','original actual call edges changed during field edit')
    return b,r,pr,fr,{'operation':a,'field_identity':pid,'producer':f,'original_node_count':len(oldr['live']),'preserved_node_count':len(oldr['live']),'allocated_node_ids':newids,'constant_key_nodes_renamed':keyed,'explicit_drop_compatibility_calls':[i for i,q in got.items()if q['handling']=='drop_added'],'old_calls':list(sites),'inverse_source_exact':True,'dynamic_exclusions':d['dynamic_exclusions']}
class BundleRecordLifecycle(bp.BundlePortProfile):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);p=Path(__file__).resolve();self.engine.components['typed_bundle_record_lifecycle']=p;self.engine.pins['typed_bundle_record_lifecycle']=file_sha(p);self.engine.verify_pins()
    def initialize(self,s):
        g,rep=super().initialize(s);_,defs=source_views(s);return g,{**rep,'editor_profile':PROFILE,'field_registry':initial(defs)}
    def verify_snapshot(self,s):
        need(s['relation_report']['editor_profile']==PROFILE,'E_STORE','explicit record field profile required')
        super().verify_snapshot({**s,'relation_report':{**s['relation_report'],'editor_profile':bp.PROFILE}});schema(s)
    def plan(self,s,req):
        if req.get('op')!='bundle_field_change_v1':
            b,p,report=super().plan(s,req);_,defs=source_views(b);fr=s['relation_report']['field_registry'];check(defs,fr);report.update(editor_profile=PROFILE,field_registry=fr);report.pop('preview_token')
        else:
            exact(req,('op','design','draft_sha256','confirmations','constructor_value'));d=draft(s,req['design'],self.policy);need(sha(d)==req['draft_sha256'],'E_STALE','exact field draft differs');b,r,pr,fr,change=apply(s,d,req);p=self.engine.prepare(b,s['revision']+1)
            report={'schema':'bind-flat-preview-v1','editor_profile':PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':change,'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r,'port_registry':pr,'field_registry':fr}
        report['preview_token']=sha(report);return b,p,report
def query(s,req,profile):
    rel=req.get('relation')
    if rel not in ('bundle-fields','bundle-field-draft','bundle-field-producers','bundle-field'):
        out=bp.query(s,req,profile);out['editor_profile']=PROFILE
    else:
        budget=req.get('max_bytes',65536);need(type(budget)is int and 512<=budget<=65536,'E_QUERY','exact byte budget')
        out={'ok':True,'program':pin(s),'editor_profile':PROFILE,'max_bytes':budget}
        if rel=='bundle-field-draft':
            exact(req,('relation','design'),('max_bytes',));d=draft(s,req['design'],profile.policy);out.update(draft=d,draft_sha256=sha(d))
        elif rel=='bundle-field-producers':
            exact(req,('relation',),('max_bytes',));orig,defs,r,pr,fr=schema(s);out.update(producers=[{'definition_id':f,'definition_sha256':sha(defs[f]),'field_count':len(fields)}for f,fields in sorted(anchors(defs).items())])
        elif rel=='bundle-field':
            exact(req,('relation','field_identity'),('max_bytes',));orig,defs,r,pr,fr=schema(s);i=req['field_identity'];v=fr['live'].get(i)or fr['retired'].get(i);need(v is not None,'E_REFERENCE','unknown FieldID');out.update(field_identity=i,status='retired'if i in fr['retired']else'live',field=v if i in fr['retired']else{**v,'type':anchors(defs)[v['definition_id']][v['name']]})
        else:
            exact(req,('relation','definition_id'),('max_bytes',));orig,defs,r,pr,fr=schema(s);f=req['definition_id'];need(f in anchors(defs),'E_SCOPE','unique direct record-return constructor required')
            out.update(definition_sha256=sha(defs[f]),retired=[{'field_identity':i,**v}for i,v in fr['retired'].items()if v['definition_id']==f],fields=[{'field_identity':i,**v,'type':anchors(defs)[f][v['name']]}for i,v in fr['live'].items()if v['definition_id']==f])
    need(len(canon(out))+1<=out['max_bytes'],'E_BUDGET','exact field query exceeds byte budget');return out

def delete(s,d,req):
    orig,defs,oldr,pr,oldfr=schema(s);r=copy.deepcopy(oldr);fr=copy.deepcopy(oldfr);src=s['source'];b=copy.deepcopy(src);_,bd=source_views(b)
    f=d['design']['definition_id'];pid=d['design']['field_identity'];n=d['old_name'];need(req['constructor_value'] is None,'E_EDIT','deletion removes explicitly selected field only')
    sites={q['call_node_id']:q for q in d['sites']};got=set()
    need(isinstance(req['confirmations'],list),'E_EDIT','explicit adapter confirmations required')
    for q in req['confirmations']:
        exact(q,('call_node_id','old_node_sha','handling'));i=q['call_node_id'];need(i in sites and i not in got and q['old_node_sha']==sites[i]['old_node_sha'],'E_STALE','exact adapter call differs');need(q['handling']=='remove_drop_adapter','E_PENDING','explicit old-shape adapter removal required');got.add(i)
    need(got==set(sites),'E_PENDING','all exact adapters need confirmation')
    ctor=at(bd[f],CTOR);oldvalue=ctor.pop(n);ty=bd[f]['returns']['record'].pop(n);del fr['live'][pid];fr['retired'][pid]={'definition_id':f,'name':n,'type':ty,'retired_revision':s['revision']+1}
    wraps=[];retire=set()
    for i,z in oldr['live'].items():
        owner,p=tn.loc(z)
        if owner==f and tn.prefix(CTOR+(n,),p):need(p==CTOR+(n,),'E_DIFF','only exact constructor scalar leaf may retire');retire.add(i)
    for i,q in sites.items():
        owner=q['owner'];callp=tuple(q['path']);pp=callp[:-2];need(callp[-2:]==('args',0),'E_DIFF','exact drop adapter parent')
        v=at(bd[owner],pp);need(v['op']=='prim'and v['name']=='drop_key'and v['args'][1]=={'op':'const','value':n},'E_DIFF','exact selected drop adapter differs')
        at(bd[owner],pp[:-1])[pp[-1]]=v['args'][0];wraps.append((owner,pp));retire.update((q['consumer_node_id'],q['key_node_id']))
    for i,v in list(r['live'].items()):
        owner,p=tn.loc(v)
        if i in retire:del r['live'][i];r['retired'].append(i);continue
        q=list(p)
        for g,k in wraps:
            if owner==g and tn.prefix(k,p):need(tn.prefix(k+('args',0),p),'E_DIFF','unexpected node in removed adapter');del q[len(k):len(k)+2]
        v['path']=q
    verify(bd,r);portreg(bd,pr);check(bd,fr)
    restored=copy.deepcopy(b);_,rd=source_views(restored);rd[f]['returns']['record'][n]=copy.deepcopy(ty);at(rd[f],CTOR)[n]=copy.deepcopy(oldvalue)
    for owner,p in sorted(wraps,key=lambda z:len(z[1]),reverse=True):
        x=at(rd[owner],p);at(rd[owner],p[:-1])[p[-1]]={'op':'prim','name':'drop_key','args':[x,{'op':'const','value':n}]}
    need(canon(restored)==canon(src),'E_DIFF','inverse deletion source differs')
    for i in sites:need(node(defs,oldr['live'][i])==node(bd,r['live'][i]),'E_DIFF','underlying call changed by deletion')
    return b,r,pr,fr,{'operation':'delete','field_identity':pid,'producer':f,'preserved_node_count':len(r['live']),'retired_node_ids':sorted(retire,key=tn.serial),'allocated_node_ids':[],'removed_drop_adapters':list(sites),'inverse_source_exact':True,'dynamic_exclusions':d['dynamic_exclusions'],'field_tombstone':fr['retired'][pid]}
