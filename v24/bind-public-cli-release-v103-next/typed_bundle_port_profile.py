"""Explicit next bundle PortID profile; original Project/Gate/CAS, no migration.
Delete narrowly safe arguments; rename exact lexical references; display only.
"""
from __future__ import annotations
import copy,re
from pathlib import Path
import typed_bundle_node_profile as bn
from typed_bundle_node_profile import tn,tp,sha,canon,at,need,Error,pin,file_sha,exact,source_views,node,verify,portreg,refs,locations
PROFILE='typed-bundle-port-edit-v1'
SCALARS={'i64','bool','text','unit'}
def leaf(v):
    return isinstance(v,dict) and ((set(v)=={'op','id'} and v['op']=='ref' and isinstance(v['id'],str)) or (set(v)=={'op','value'} and v['op']=='const' and type(v['value']) in (str,int,bool,type(None))))
def draft(s,d,policy):
    exact(d,('action','definition_id','expected_definition_sha','port_identity'),('new_name','display_order'))
    src=s['source'];orig,defs=source_views(src);rr=s['relation_report'];r=verify(defs,rr['identity_registry']);pr=portreg(defs,rr['port_registry'])
    f=d['definition_id'];need(f in defs and sha(defs[f])==d['expected_definition_sha'],'E_STALE','exact target definition differs')
    i=d['port_identity'];v=tp.resolve(pr,i);n=v['name'];need(v['definition_id']==f,'E_REFERENCE','stable port belongs to another definition')
    fn=defs[f];action=d['action'];need(action in ('rename','delete','display'),'E_EDIT','explicit port action')
    out={'schema':'bind-bundle-port-change-draft-v1','program':pin(s),'design':copy.deepcopy(d),'old_name':n,'type':fn['params'][n],'identity_registry_sha256':sha(r),'port_registry_sha256':sha(pr),'sites':[],'body_references':[],'dynamic_exclusions':[]}
    if action=='display':
        need(set(d)=={'action','definition_id','expected_definition_sha','port_identity','display_order'} and isinstance(d['display_order'],list)and all(isinstance(i,str)for i in d['display_order'])and len(d['display_order'])==len(pr['display'][f])and set(d['display_order'])==set(pr['display'][f]),'E_EDIT','exact current stable display permutation')
        return out
    need(f not in {policy_case['entry']for policy_case in policy.doc['cases']} and f!=bn.eligibility(src)[0],'E_EXTERN','approved entry signature changes require explicit independent external contract migration')
    need(action!='delete' or isinstance(fn['params'][n],str)and fn['params'][n]in SCALARS,'E_SCOPE','only scalar parameter deletion supported; composite/resource disposal not inferred')
    new=d.get('new_name')
    if action=='rename':
        need(set(d)=={'action','definition_id','expected_definition_sha','port_identity','new_name'} and isinstance(new,str)and bool(re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]{0,63}',new))and new not in fn['params'],'E_EDIT','fresh explicit parameter name required')
        need(not any(v['definition_id']==f and v['name']==new for v in pr['retired'].values()),'E_ID_RETIRED','retired port name cannot be reused')
    else:need(set(d)=={'action','definition_id','expected_definition_sha','port_identity'},'E_EDIT','exact delete fields')
    rel=refs(orig,defs,r,pr,f);need(not rel['closures']and not rel['type_refs'],'E_DYNAMIC','explicit closure/type dependence requires separate migration')
    oldset=set(fn['params']);newset=oldset-{n}|({new}if new else set())
    for q in rel['dynamic']:
        oldbad=sorted(set(q['argument_ports'])-oldset);newbad=sorted(set(q['argument_ports'])-newset)
        need(oldbad and newbad,'E_DYNAMIC','dynamic invocation may match old/new target parameter names')
        out['dynamic_exclusions'].append({'node_id':q['node_id'],'absent_old':oldbad,'absent_new':newbad})
    removed=set()
    for c in rel['calls']:
        a=next(e for e in c['evaluation_edges']if e['port_identity']==i);z=node(defs,r['live'][a['argument_node_id']])
        if action=='delete':need(leaf(z),'E_EFFECT','deleted argument may have effects or trap')
        out['sites'].append({**c,'argument_index':a['evaluation_index'],'argument_node_id':a['argument_node_id'],'argument_sha':sha(z),'argument_value':copy.deepcopy(z)})
        if action=='delete':removed.add(a['argument_node_id'])
    for ni,v in r['live'].items():
        if v['definition_id']!=f:continue
        z=node(defs,v);names={n,new}-{None}
        if v['kind']=='binder':need(z not in names,'E_SCOPE','parameter name collides with payload binder')
        if v['kind']=='stmt':need(not isinstance(z.get('target'),str)or z['target'] not in names,'E_SCOPE','parameter name collides with local rebinding')
        if v['kind']=='expr'and z['op']=='ref'and z['id']==n and ni not in removed:out['body_references'].append({'node_id':ni,'path':v['path'],'old_node_sha':sha(z)})
    need(len(out['sites'])+len(out['body_references'])<=bn.LIMIT_SITES,'E_RESOURCE','too many exact signature sites')
    return out

def apply(s,d,req):
    src=s['source'];orig,defs=source_views(src);old=s['relation_report'];r=copy.deepcopy(old['identity_registry']);pr=copy.deepcopy(old['port_registry']);b=copy.deepcopy(src);_,bd=source_views(b)
    design=d['design'];f=design['definition_id'];pid=design['port_identity'];n=d['old_name'];action=design['action']
    sites=d['sites'];refs0=d['body_references'];conf=req['confirmations'];repls=req['replacements']
    need(isinstance(conf,list)and isinstance(repls,list),'E_EDIT','explicit confirmations/replacements lists')
    def check(rows,expected,key,fields):
        expected={v[key]:v for v in expected};got={}
        for v in rows:
            exact(v,fields);i=v[key];need(i in expected and i not in got and all(v[k]==expected[i][k]for k in fields if k!='value'),'E_STALE','exact edit confirmation differs');got[i]=v
        need(set(got)==set(expected),'E_PENDING','all exact affected sites require confirmation');return got
    check(conf,sites,'call_node_id',('call_node_id','old_node_sha','argument_node_id','argument_sha'))
    if action=='delete':
        rr=check(repls,refs0,'node_id',('node_id','old_node_sha','value'))
        for v in refs0:
            val=rr[v['node_id']]['value'];need(leaf(val)and not(val['op']=='ref'and val['id']==n),'E_SCOPE','explicit replacement scalar leaf required')
            at(bd[f],v['path'][:-1])[v['path'][-1]]=copy.deepcopy(val)
    else:
        need(not repls,'E_EDIT','rename/display require no body guesses')
        if action=='rename':
            for v in refs0:at(bd[f],v['path'])['id']=design['new_name']
    removed=[]
    if action=='display':pr['display'][f]=copy.deepcopy(design['display_order'])
    else:
        for v in sorted(sites,key=lambda v:len(v['path']),reverse=True):
            args=at(bd[v['owner']],v['path'])['args'];j=v['argument_index'];need(args[j]['port']==n,'E_DIFF','old precise calling edge changed')
            if action=='delete':del args[j]
            else:args[j]['port']=design['new_name']
        ty=bd[f]['params'].pop(n)
        if action=='rename':
            nn=design['new_name'];bd[f]['params'][nn]=ty;pr['live'][pid]['name']=nn
        else:
            del pr['live'][pid];pr['display'][f].remove(pid);pr['retired'][pid]={'definition_id':f,'name':n,'type':ty,'retired_revision':s['revision']+1}
            for ni,v in list(r['live'].items()):
                owner,p=tn.loc(v);path=list(p);drop=False
                for site in sites:
                    if site['owner']!=owner:continue
                    q=tuple(site['path'])+('args',)
                    if not tn.prefix(q,p)or len(p)<=len(q):continue
                    ix=p[len(q)];jj=site['argument_index']
                    if ix==jj:
                        need(ni==site['argument_node_id'] and len(p)==len(q)+2,'E_DIFF','removed argument is exact single leaf')
                        drop=True;break
                    if ix>jj:path[len(q)]-=1
                if drop:del r['live'][ni];r['retired'].append(ni);removed.append(ni)
                else:v['path']=path
            need(set(removed)=={v['argument_node_id']for v in sites},'E_DIFF','retired identity differs')
    # Reconstruct source with inverse transport, preserving all unrelated original facts.
    restored=copy.deepcopy(b);_,rd=source_views(restored)
    if action!='display':
        if action=='rename':del rd[f]['params'][design['new_name']]
        rd[f]['params'][n]=copy.deepcopy(d['type'])
        for v in sorted(sites,key=lambda v:len(v['path'])):
            a=at(rd[v['owner']],v['path'])['args'];j=v['argument_index']
            if action=='delete':a.insert(j,{'port':n,'value':copy.deepcopy(v['argument_value'])})
            else:a[j]['port']=n
        for v in refs0:at(rd[f],v['path'][:-1])[v['path'][-1]]={'op':'ref','id':n}
    need(canon(restored)==canon(src),'E_DIFF','inverse exact original source differs')
    verify(bd,r);portreg(bd,pr)
    inv={tn.loc(v):i for i,v in r['live'].items()};migrations=[]
    for v in sites:
        owner,p=tn.loc(r['live'][v['call_node_id']]);order=[e['port']for e in node(bd,r['live'][v['call_node_id']])['args']]
        expected=[e for e in v['evaluation_edges']if action!='delete'or e['port_identity']!=pid]
        need(order==[design['new_name']if action=='rename'and e['port_identity']==pid else e['name']for e in expected],'E_DIFF','surviving call edge order changed')
        for j,e in enumerate(expected):need(inv[owner,p+('args',j,'value')]==e['argument_node_id'],'E_DIFF','surviving argument identity changed')
        migrations.append({'call_node_id':v['call_node_id'],'owner':owner,'before':[e['name']for e in v['evaluation_edges']],'after':order,'surviving_argument_node_ids':[e['argument_node_id']for e in expected]})
    return b,r,pr,{'operation':action,'definition_id':f,'port_identity':pid,'retired_node_ids':removed,'preserved_node_count':len(r['live']),'migrations':migrations,'body_reference_ids':[v['node_id']for v in refs0],'inverse_source_exact':True,'dynamic_exclusions':d['dynamic_exclusions']}

class BundlePortProfile(bn.BundleNodeProfile):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);p=Path(__file__).resolve();self.engine.components['typed_bundle_port_profile']=p;self.engine.pins['typed_bundle_port_profile']=file_sha(p);self.engine.verify_pins()
    def initialize(self,s):
        g,rep=super().initialize(s);return g,{**rep,'editor_profile':PROFILE}
    def verify_snapshot(self,s):
        need(s['relation_report']['editor_profile']==PROFILE,'E_STORE','explicit bundle port authority required')
        super().verify_snapshot({**s,'relation_report':{**s['relation_report'],'editor_profile':bn.PROFILE}})
    def plan(self,s,req):
        if req.get('op')!='bundle_port_change_v1':
            b,p,report=super().plan(s,req);report['editor_profile']=PROFILE;report.pop('preview_token')
        else:
            exact(req,('op','draft_sha256','design','confirmations','replacements'));d=draft(s,req['design'],self.policy);need(sha(d)==req['draft_sha256'],'E_STALE','exact port change draft differs')
            b,r,pr,change=apply(s,d,req);p=self.engine.prepare(b,s['revision']+1)
            report={'schema':'bind-flat-preview-v1','editor_profile':PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':change,'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r,'port_registry':pr}
        report['preview_token']=sha(report);return b,p,report
def query(s,req,profile):
    rel=req.get('relation')
    if rel not in ('bundle-port-change-draft','bundle-port'):
        out=bn.query(s,req);out['editor_profile']=PROFILE
    else:
        budget=req.get('max_bytes',65536);need(type(budget)is int and 512<=budget<=65536,'E_QUERY','exact byte budget')
        out={'ok':True,'program':pin(s),'editor_profile':PROFILE,'max_bytes':budget}
        if rel=='bundle-port-change-draft':
            exact(req,('relation','design'),('max_bytes',));d=draft(s,req['design'],profile.policy);out.update(draft=d,draft_sha256=sha(d))
        else:
            exact(req,('relation','port_identity'),('max_bytes',));pr=s['relation_report']['port_registry'];i=req['port_identity'];v=pr['live'].get(i)or pr['retired'].get(i);need(v is not None,'E_REFERENCE','unknown PortID');out.update(port_identity=i,status='retired'if i in pr['retired']else'live',port=v)
    need(len(canon(out))+1<=out['max_bytes'],'E_BUDGET','exact typed bundle projection exceeds byte budget');return out
