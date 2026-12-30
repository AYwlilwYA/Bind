"""Stable FieldID lifecycle across one shared composed role declaration.
Explicit adapters modify original source atomically, old source/Gate/CAS.
"""
from __future__ import annotations
import copy
from pathlib import Path
import composed_role_profile as cr
from flat_profile import FlatProfile,pin,sha,canon,at,need,Error,file_sha
PROFILE='shared-role-lifecycle-v1'
SCHEMA=cr.SCHEMA
def tombstones(s):
    _,l=cr.lower(s['source']);r=s['relation_report']['field_tombstones'];need(isinstance(r,dict),'E_STORE','exact role tombstone map')
    live={k for v in l.types.values()for k in v['fields']}
    for k,v in r.items():
        cr.exact(v,('role_id','name','type','revision'));need(cr.fid(k)and k not in live and v['role_id']in l.types and cr.label(v['name']) and type(v['revision'])is int and 2<=v['revision']<=s['revision'],'E_STORE','retired FieldID identity invalid')
        cr.valid_type(v['type'],l.types)
        need(all(q['name']!=v['name']for q in l.types[v['role_id']]['fields'].values()),'E_STORE','retired field name reused')
    return r
def scoped(s,r):
    _,l=cr.lower(s['source']);need(r in l.types,'E_REFERENCE','exact stable RoleID');return l
def site_key(v):return v['definition_id'],tuple(v['path'])
def defs(s):return {cr.qualified(p,n):fn for p in s['packages']for n,fn in p['defs'].items()}
def check_sites(rows,sites,mode,with_value=False):
    need(isinstance(rows,list)and len(rows)<=256,'E_EDIT','bounded precise affected-site confirmations')
    wanted={site_key(v):v for v in sites};got={}
    for q in rows:
        cr.exact(q,('definition_id','path','old_node_sha','handling'),('value',)if with_value else ())
        k=site_key(q);need(k in wanted and k not in got and q['old_node_sha']==wanted[k]['old_node_sha'],'E_STALE','exact distinct source site differs')
        need(q['handling']==mode and ('value'in q)==with_value,'E_PENDING','explicit compatible source treatment required')
        got[k]=q
    need(set(got)==set(wanted),'E_PENDING','all exact constructors/accesses require explicit confirmation')
    return got
def draft(s,d):
    cr.exact(d,('action','role_id','expected_role_sha','field_id'),('name','type','member'))
    r=d['role_id'];l=scoped(s,r);ty=l.types[r];need(sha(ty)==d['expected_role_sha'],'E_STALE','exact current declaration differs')
    k=d['field_id'];ret=tombstones(s);a=d['action'];need(cr.fid(k)and k not in ret,'E_ID_RETIRED','live or fresh FieldID required; retired identity cannot be reused')
    fields=ty['fields'];constructors=[v for v in l.sites if v['role_id']==r];accesses=[v for v in l.refsites if v['role_id']==r and v['field_id']==k]
    if a=='add':
        cr.exact(d,('action','role_id','expected_role_sha','field_id','name','type'));need(all(k not in v['fields']for v in l.types.values()),'E_REFERENCE','fresh globally unique FieldID');cr.valid_type(d['type'],l.types)
    else:need(k in fields,'E_REFERENCE','exact live FieldID')
    if a=='rename':
        cr.exact(d,('action','role_id','expected_role_sha','field_id','name'))
    if a in ('add','rename'):
        n=d['name'];need(cr.label(n)and all(v['name']!=n for v in fields.values()),'E_EDIT','fresh role display field name');need(not any(v['role_id']==r and v['name']==n for v in ret.values()),'E_ID_RETIRED','retired field name reused')
    if a=='delete':
        cr.exact(d,('action','role_id','expected_role_sha','field_id'));need(not accesses,'E_PENDING','field is consumed; explicit safe adapter/migration required before deletion')
    if a=='type':
        cr.exact(d,('action','role_id','expected_role_sha','field_id','type'));need(not accesses,'E_PENDING','used field requires explicit compatible adapter; use wrap member or separate migration');cr.valid_type(d['type'],l.types)
    if a=='wrap':
        cr.exact(d,('action','role_id','expected_role_sha','field_id','member'));need(cr.label(d['member']),'E_EDIT','explicit structural member label')
        # Paths remain original source evidence. Unsupported overlapping sites
        # are rejected, not guessed after a path shift.
        allsites=constructors+accesses
        for i,x in enumerate(allsites):
            f,p=site_key(x)
            for y in allsites[i+1:]:
                g,q=site_key(y)
                need(f!=g or not(p[:len(q)]==q or q[:len(p)]==p),'E_SCOPE','overlapping constructor/access migration requires separate topology plan')
    need(a in ('add','rename','type','wrap','delete'),'E_EDIT','explicit field lifecycle action')
    if a in ('type','delete'):
        by=defs(s['source'])
        for v in constructors:
            z=at(by[v['definition_id']],v['path'])['fields'][k]
            need(isinstance(z,dict)and(z.get('op')=='const'and set(z)=={'op','value'}or z.get('op')=='ref'and set(z)=={'op','id'}),'E_EFFECT','deleting/replacing non-leaf constructor may discard evaluation')
    if a=='rename':constructors=[];accesses=[]
    return {'schema':'bind-shared-role-field-draft-v1','program':pin(s),'design':copy.deepcopy(d),'current_field':fields.get(k),'constructors':constructors,'accesses':accesses,'field_tombstones_sha256':sha(ret),'scope':'one shared role declaration; all actual constructor/access sites'}
def apply(s,d,req):
    original=s['source'];oldwire,l=cr.lower(original);ret=copy.deepcopy(tombstones(s));design=d['design'];r=design['role_id'];k=design['field_id'];a=design['action'];b=copy.deepcopy(original);fs=b['types'][r]['fields'];by=defs(b);oldby=defs(original)
    cs=d['constructors'];ac=d['accesses']
    if a=='rename':
        check_sites(req['constructors'],[],'');check_sites(req['accesses'],[],'')
        fs[k]['name']=design['name']
    elif a=='add':
        got=check_sites(req['constructors'],cs,'bind_new',True);check_sites(req['accesses'],[],'')
        fs[k]={'name':design['name'],'type':copy.deepcopy(design['type'])}
        for (f,p),q in got.items():
            z=q['value'];need(isinstance(z,dict)and(z.get('op')=='const'and set(z)=={'op','value'}or z.get('op')=='ref'and set(z)=={'op','id'}),'E_PENDING','explicit new literal or visible ref required')
            at(by[f],p)['fields'][k]=copy.deepcopy(z)
    elif a=='delete':
        got=check_sites(req['constructors'],cs,'delete_leaf');check_sites(req['accesses'],[],'')
        old=fs.pop(k);ret[k]={'role_id':r,'name':old['name'],'type':old['type'],'revision':s['revision']+1}
        for f,p in got:del at(by[f],p)['fields'][k]
    elif a=='type':
        got=check_sites(req['constructors'],cs,'replace_leaf',True);check_sites(req['accesses'],[],'')
        fs[k]['type']=copy.deepcopy(design['type'])
        for (f,p),q in got.items():
            z=q['value'];need(isinstance(z,dict)and(z.get('op')=='const'and set(z)=={'op','value'}or z.get('op')=='ref'and set(z)=={'op','id'}),'E_PENDING','explicit replacement leaf required')
            at(by[f],p)['fields'][k]=copy.deepcopy(z)
    else:
        m=design['member'];got=check_sites(req['constructors'],cs,'wrap_existing');get=check_sites(req['accesses'],ac,'project_member');old=fs[k]['type'];fs[k]['type']={'record':{m:old}}
        for f,p in got:
            fields=at(by[f],p)['fields'];fields[k]={'op':'record','fields':{m:fields[k]}}
        for f,p in get:
            x=at(by[f],p);at(by[f],p[:-1])[p[-1]]={'op':'prim','name':'get','args':[x,{'op':'const','value':m}]}
    newwire,nl=cr.lower(b)
    # Exact inverse transport check, not merely graph statistics.
    restored=copy.deepcopy(b);rb=defs(restored);rf=restored['types'][r]['fields']
    if a=='rename':rf[k]=copy.deepcopy(original['types'][r]['fields'][k])
    elif a=='add':
        del rf[k]
        for f,p in got:del at(rb[f],p)['fields'][k]
    elif a in ('delete','type'):
        rf[k]=copy.deepcopy(original['types'][r]['fields'][k])
        for f,p in got:at(rb[f],p)['fields'][k]=copy.deepcopy(at(oldby[f],p)['fields'][k])
    else:
        rf[k]=copy.deepcopy(original['types'][r]['fields'][k])
        for f,p in got:
            x=at(rb[f],p)['fields'];x[k]=x[k]['fields'][m]
        for f,p in get:
            x=at(rb[f],p);at(rb[f],p[:-1])[p[-1]]=x['args'][0]
    need(canon(restored)==canon(original),'E_DIFF','inverse role lifecycle changed unrelated source facts')
    if a=='rename':need(canon(oldwire)==canon(newwire),'E_DIFF','label rename changed runtime transport')
    return b,ret,{'operation':a,'role_id':r,'field_id':k,'constructor_count':len(cs),'access_count':len(ac),'constructor_sites':cs,'access_sites':ac,'before_transport_sha256':sha(oldwire),'after_transport_sha256':sha(newwire),'inverse_source_exact':True,'field_tombstone':ret.get(k),'explicit_access_adapter':'project_member'if a=='wrap'else None}
class LifecycleEngine(cr.ComposedRoleEngine):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);p=Path(__file__).resolve();self.components['shared_role_lifecycle']=p;self.pins['shared_role_lifecycle']=file_sha(p);self.verify_pins()
class SharedRoleProfile(cr.ComposedRoleProfile):
    def __init__(self,policy,core=cr.CORE,core_sha=cr.CORE_SHA):self.policy=policy;self.engine=LifecycleEngine(policy,core,core_sha)
    def initialize(self,s):
        g,rep=super().initialize(s);return g,{**rep,'editor_profile':PROFILE,'field_tombstones':{}}
    def verify_snapshot(self,s):
        need(s['relation_report']['editor_profile']==PROFILE,'E_STORE','exact shared role lifecycle snapshot')
        super().verify_snapshot({**s,'relation_report':{**s['relation_report'],'editor_profile':cr.PROFILE}});tombstones(s)
    def plan(self,s,req):
        cr.exact(req,('op','design','draft_sha256','constructors','accesses'));need(req['op']=='shared_role_field_change_v1','E_EDIT','explicit field lifecycle operation')
        d=draft(s,req['design']);need(sha(d)==req['draft_sha256'],'E_STALE','exact field draft differs')
        b,ret,c=apply(s,d,req);p=self.engine.prepare(b,s['revision']+1)
        report={'schema':'bind-flat-preview-v1','editor_profile':PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':c,'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','field_tombstones':ret}
        report['preview_token']=sha(report);return b,p,report
def query(s,req):
    rel=req.get('relation');b,l=cr.lower(s['source']);ret=tombstones(s)
    if rel=='shared-role-list':
        cr.exact(req,('relation',),('max_bytes',));out={'ok':True,'program':pin(s),'roles':[{'role_id':r,'name':v['name'],'field_count':len(v['fields'])}for r,v in l.types.items()]}
    elif rel=='shared-role-draft':
        cr.exact(req,('relation','design'),('max_bytes',));d=draft(s,req['design']);out={'ok':True,'program':pin(s),'draft':d,'draft_sha256':sha(d)}
    elif rel=='shared-role-field':
        cr.exact(req,('relation','field_id'),('max_bytes',));k=req['field_id'];v=ret.get(k);out={'ok':True,'program':pin(s),'field_id':k}
        if v:out.update(status='retired',field=v)
        else:
            a=[(r,q['fields'][k])for r,q in l.types.items()if k in q['fields']];need(len(a)==1,'E_REFERENCE','exact known FieldID required');out.update(status='live',role_id=a[0][0],field=a[0][1])
    else:
        out=cr.query(s,req);out['retired_fields']={k:v for k,v in ret.items()if v['role_id']==req['role_id']}
    if rel in ('shared-role-list','role-record'):
        nums=[int(k[1:])for v in l.types.values()for k in v['fields']]+[int(k[1:])for k in ret];n=max(nums,default=0)+1;need(n<=999999,'E_RESOURCE','field identity allocation proposal exhausted');out['next_field_id']='F'+str(n)
    budget=req.get('max_bytes',65536);need(type(budget)is int and 512<=budget<=65536 and len(canon(out))+1<=budget,'E_BUDGET','exact shared role query budget');return out
