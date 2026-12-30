"""Unique source role declarations; exact static role check, derived typed Sum IR.
V37 core does not have native nominal Value; never erase role identity to layout.
A restricted closed direct-call source profile, not generic old-wire migration.
"""
from __future__ import annotations
import copy,re
from pathlib import Path
from typed_bundle_profile import BundleEngine, BundleProfile, CORE, CORE_SHA
from flat_profile import FlatProfile,pin,sha,canon,at,need,Error,file_sha
PROFILE='nominal-role-bundle-v1'
SCHEMA='bind-role-bundle-v1'
GEN='Bind.RoleGenerated'
SCALARS={'i64','text','bool','unit'}
def exact(x,keys,optional=()):
    need(isinstance(x,dict)and set(keys)<=set(x)<=set(keys)|set(optional),'E_SCHEMA','exact role source fields required')
def rid(x):return isinstance(x,str)and bool(re.fullmatch(r'R[1-9][0-9]{0,5}',x))
def fid(x):return isinstance(x,str)and bool(re.fullmatch(r'F[1-9][0-9]{0,5}',x))
def label(x):return isinstance(x,str)and bool(re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]{0,63}',x))
def role(t):return isinstance(t,dict)and set(t)=={'role'}and rid(t['role'])
def wide(t):return isinstance(t,dict)and set(t)=={'kind','bits','signed'}and t['kind']=='int'and t['bits']==64 and type(t['signed'])is bool
def scalar(t):return isinstance(t,str)and t in SCALARS or wide(t)
def qualified(p,n):return f"{p['id']}@{p['version']}::{n}"
def target(owner,x):
    if isinstance(x,str):return owner.split('::')[0]+'::'+x
    exact(x,('package','version','def'));need(all(isinstance(v,str)for v in x.values()),'E_REF','exact target coordinate');return x['package']+'@'+x['version']+'::'+x['def']
def lit(v):
    if type(v)is bool:return 'bool'
    if type(v)is int:need(-(1<<63)<=v<(1<<63),'E_TYPE','i64 bound');return 'i64'
    if type(v)is str:return 'text'
    if v is None:return 'unit'
    raise Error('E_TYPE','only scalar literal; role construction explicitly tagged')

class Lower:
    def __init__(self,s):
        exact(s,('schema','entry','types','packages'));need(s['schema']==SCHEMA and len(canon(s))<=1024*1024,'E_SCOPE','exact bounded nominal role source')
        self.source=s;self.types=s['types'];need(isinstance(self.types,dict)and bool(self.types)and len(self.types)<=128,'E_SCHEMA','unique role declarations required')
        field_ids=set();names=set()
        for r,v in self.types.items():
            need(rid(r),'E_SCHEMA','stable RoleID required');exact(v,('name','fields'));need(label(v['name'])and v['name']not in names,'E_SCHEMA','unique display role name');names.add(v['name'])
            fs=v['fields'];need(isinstance(fs,dict)and bool(fs)and len(fs)<=128,'E_SCHEMA','unique nonempty field declarations')
            fnames=set()
            for f,q in fs.items():
                exact(q,('name','type'));need(fid(f)and f not in field_ids and label(q['name'])and q['name']not in fnames and scalar(q['type']),'E_TYPE','globally distinct FieldID, per-role field name and scalar type required');field_ids.add(f);fnames.add(q['name'])
        self.defs={};self.pkgs={};self.exports=set();self.sites=[];self.refsites=[]
        need(isinstance(s['packages'],list)and len(s['packages'])<=128,'E_SCHEMA','bounded source packages')
        for p in s['packages']:
            exact(p,('id','version','exports','defs'));need(isinstance(p['id'],str)and p['id']!=GEN and isinstance(p['version'],str)and isinstance(p['defs'],dict)and isinstance(p['exports'],list)and all(isinstance(v,str)and v in p['defs']for v in p['exports']),'E_SCHEMA','explicit package/defs/exports')
            key=p['id']+'@'+p['version'];need(key not in self.pkgs,'E_SCHEMA','duplicate package');self.pkgs[key]=p
            for n,fn in p['defs'].items():
                need(isinstance(n,str),'E_SCHEMA','DefID');self.defs[qualified(p,n)]=fn
                if n in p['exports']:self.exports.add(qualified(p,n))
        exact(s['entry'],('package','version','def'));self.root=target('',s['entry']);need(self.root in self.defs,'E_REF','exact root')
        for f,fn in self.defs.items():
            exact(fn,('params','returns','body'),('type_params',));need(isinstance(fn['params'],dict)and all(label(n)for n in fn['params'])and isinstance(fn['body'],list)and 1<=len(fn['body'])<=128,'E_SCOPE','bounded ordered function source')
            tv=fn.get('type_params',[]);need(isinstance(tv,list)and all(label(v)and v not in SCALARS for v in tv)and len(tv)==len(set(tv))and len(tv)<=8,'E_TYPE','explicit generic vars')
            for t in list(fn['params'].values())+[fn['returns']]:self.valid(t,tv)
            if tv:
                # generic identity-only body is type preserving, no ordinary
                # Any erasure or unknown higher-order/foreign call admitted.
                need(len(fn['body'])==1 and fn['body'][0].get('op')=='end'and fn['body'][0].get('value',{}).get('op')=='ref'and fn['body'][0]['value'].get('id')in fn['params']and fn['params'][fn['body'][0]['value']['id']]==fn['returns']and fn['returns']in tv,'E_SCOPE','only direct generic identity witness admitted')
        need(all(scalar(t)for t in self.defs[self.root]['params'].values())and scalar(self.defs[self.root]['returns']),'E_EXTERN','root uses plain scalar boundary; role external ABI not admitted')
    def valid(self,t,tv=()):
        need(scalar(t)or role(t)and t['role']in self.types or isinstance(t,str)and t in tv,'E_TYPE','exact scalar, declared RoleID or generic variable only; Any not admitted')
    def lowered_type(self,t):
        if role(t):
            r=t['role'];return {'sum':{r:{'record':{i:q['type']for i,q in self.types[r]['fields'].items()}}}}
        return copy.deepcopy(t)
    def expr(self,f,x,env,path):
        need(isinstance(x,dict),'E_SCHEMA','exact role expression');op=x.get('op')
        if op=='const':exact(x,('op','value'));return lit(x['value']),copy.deepcopy(x)
        if op=='ref':
            exact(x,('op','id'));need(x['id']in env,'E_REF','unknown lexical ref');return env[x['id']],copy.deepcopy(x)
        if op=='make_role':
            exact(x,('op','role','fields'));r=x['role'];need(r in self.types and isinstance(x['fields'],dict)and set(x['fields'])==set(self.types[r]['fields']),'E_PENDING','constructor must explicitly supply every declared FieldID')
            fields={}
            for k,v in x['fields'].items():
                t,z=self.expr(f,v,env,path+('fields',k));need(t==self.types[r]['fields'][k]['type'],'E_TYPE','exact declared constructor field type differs');fields[k]=z
            self.sites.append({'role_id':r,'definition_id':f,'path':list(path),'old_node_sha':sha(x),'fields':sorted(x['fields'])})
            t={'role':r};return t,{'op':'variant','type':self.lowered_type(t),'case':r,'value':{'op':'record','fields':fields}}
        if op=='get_role':
            exact(x,('op','role','field','value'));r=x['role'];k=x['field'];need(r in self.types and k in self.types[r]['fields'],'E_REFERENCE','exact RoleID/FieldID required')
            t,z=self.expr(f,x['value'],env,path+('value',));need(t=={'role':r},'E_ROLE','get requires same declared RoleID, not equal layout')
            self.refsites.append({'role_id':r,'field_id':k,'definition_id':f,'path':list(path),'old_node_sha':sha(x)})
            return self.types[r]['fields'][k]['type'],{'op':'call','target':{'package':GEN,'version':'1','def':r+'_'+k},'args':[{'port':'value','value':z}]}
        if op=='call':
            exact(x,('op','target','args'));dst=target(f,x['target']);need(dst in self.defs and (dst.split('::')[0]==f.split('::')[0]or dst in self.exports),'E_REF','exact exported direct target required')
            fn=self.defs[dst];need(isinstance(x['args'],list),'E_SCHEMA','ordered named args');names=[];a=[];subst={};tv=fn.get('type_params',[])
            for j,e in enumerate(x['args']):
                exact(e,('port','value'));n=e['port'];need(n in fn['params']and n not in names,'E_BIND','unique exact argument port');names.append(n);t,z=self.expr(f,e['value'],env,path+('args',j,'value'));expected=fn['params'][n]
                if isinstance(expected,str)and expected in tv:need(expected not in subst or subst[expected]==t,'E_TYPE','generic role inference differs');subst[expected]=t
                else:need(t==expected,'E_ROLE'if role(t)or role(expected)else'E_TYPE','exact call role/type differs; equal shape is insufficient')
                a.append({'port':n,'value':z})
            need(set(names)==set(fn['params']),'E_BIND','every exact named port supplied');ret=fn['returns']
            if isinstance(ret,str)and ret in tv:need(ret in subst,'E_PENDING','explicit generic type inference unavailable');ret=subst[ret]
            return ret,{'op':'call','target':copy.deepcopy(x['target']),'args':a}
        if op=='prim':
            exact(x,('op','name','args'));need(x['name']in ('add','sub','mul','div','mod','eq','lt')and isinstance(x['args'],list)and len(x['args'])==2,'E_SCOPE','only checked scalar arithmetic in role profile')
            ts=[];zs=[]
            for j,e in enumerate(x['args']):t,z=self.expr(f,e,env,path+('args',j));ts.append(t);zs.append(z)
            need(ts==['i64','i64'],'E_TYPE','scalar primitive cannot erase or coerce nominal role');return ('bool'if x['name']in ('eq','lt')else'i64'),{'op':'prim','name':x['name'],'args':zs}
        raise Error('E_SCOPE','unknown/Any/dynamic/closure/foreign expression in role profile: '+str(op))
    def lower(self):
        b={'schema':'bind-bundle-v1','entry':copy.deepcopy(self.source['entry']),'packages':[]}
        for p in self.source['packages']:
            pp={k:copy.deepcopy(p[k])for k in ('id','version','exports')};pp['defs']={}
            for n,fn in p['defs'].items():
                f=qualified(p,n);env=copy.deepcopy(fn['params']);body=[]
                for j,st in enumerate(fn['body']):
                    op=st.get('op');exact(st,('op','value')if op=='end'else('op','target','value'))
                    need(op in ('bind','end')and (op=='end')==(j==len(fn['body'])-1),'E_SCOPE','straight-line checked bind/end only')
                    t,z=self.expr(f,st['value'],env,('body',j,'value'))
                    if op=='bind':need(label(st['target'])and st['target']not in env,'E_SCOPE','unique lexical bind required');env[st['target']]=t;body.append({'op':'bind','target':st['target'],'value':z})
                    else:need(t==fn['returns'],'E_ROLE'if role(t)or role(fn['returns'])else'E_TYPE','exact function return role/type differs');body.append({'op':'end','value':z})
                ff={'params':{k:self.lowered_type(v)for k,v in fn['params'].items()},'returns':self.lowered_type(fn['returns']),'body':body}
                if 'type_params'in fn:ff['type_params']=copy.deepcopy(fn['type_params'])
                pp['defs'][n]=ff
            b['packages'].append(pp)
        # One derived accessor per used stable field ID; exact case tag checked
        # by actual core match; runtime payload layout keys are stable FieldIDs.
        derived={}
        for site in self.refsites:
            r,k=site['role_id'],site['field_id'];n=r+'_'+k
            if n in derived:continue
            derived[n]={'params':{'value':self.lowered_type({'role':r})},'returns':self.types[r]['fields'][k]['type'],'body':[{'op':'match','value':{'op':'ref','id':'value'},'cases':{r:{'bind':'payload','body':[{'op':'end','value':{'op':'prim','name':'get','args':[{'op':'ref','id':'payload'},{'op':'const','value':k}]}}]}}}]}
        b['packages'].append({'id':GEN,'version':'1','exports':sorted(derived),'defs':derived})
        return b
def lower(s):
    l=Lower(s);b=l.lower();return b,l
class RoleEngine(BundleEngine):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);p=Path(__file__).resolve();self.components['nominal_role_profile']=p;self.pins['nominal_role_profile']=file_sha(p);self.verify_pins()
    def lower(self,s):return lower(s)[0]
    def prepare(self,s,revision):
        b,l=lower(s)
        for c in self.policy.doc['cases']:
            f=c['entry'];need(f in l.defs and all(scalar(t)for t in l.defs[f]['params'].values())and scalar(l.defs[f]['returns']),'E_EXTERN','policy executes only plain scalar explicit boundary')
        p=super().prepare(b,revision)
        return {**p,'source_sha256':sha(s),'transport_source_sha256':sha(b),'transport_prepared':p,'projection':{**p['projection'],'source_sha256':sha(s),'transport_source_sha256':sha(b),'role_declaration_count':len(l.types),'role_constructor_count':len(l.sites),'role_field_access_count':len(l.refsites)}}
    def verify(self,s,p):
        b,l=lower(s);need(p['source_sha256']==sha(s)and p['transport_source_sha256']==sha(b),'E_PIN','authority/derived transport differs')
        g=super().verify(b,p['transport_prepared'])
        return {**g,'mode':'actual_role_checked_derived_typed_sum_vm','program_sha':sha(s),'transport_source_sha256':sha(b),'projection':p['projection']}
class RoleProfile(FlatProfile):
    def __init__(self,policy,core=CORE,core_sha=CORE_SHA):self.policy=policy;self.engine=RoleEngine(policy,core,core_sha)
    def initialize(self,s):
        g,rep=super().initialize(s);return g,{**rep,'editor_profile':PROFILE}
    def verify_snapshot(self,s):
        need(set(s)=={'schema','store_id','revision','parent','status','source','approved_spec_sha','engine_pins','relation_report','gate'}and s['schema']=='bind-workspace-flat-revision-v1'and s['status']=='unpublished_workspace','E_STORE','exact role authority snapshot');g=s['gate'];b,l=lower(s['source']);need(s['relation_report']['editor_profile']==PROFILE and g['status']=='tested'and g['program_sha']==sha(s['source'])and g['transport_source_sha256']==sha(b)and g['checked']['source_sha256']==sha(b)and g['checked']['revision']==s['revision']and g['spec_sha']==self.policy.hash and g['pins']==self.engine.pins and g['checked']['checked_ir_sha256']==g['projection']['checked_ir_sha256'],'E_PIN','original role authority/derived checked source differs')
    def plan(self,s,req):
        b,c=apply(s['source'],req);p=self.engine.prepare(b,s['revision']+1)
        report={'schema':'bind-flat-preview-v1','editor_profile':PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':c,'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview'}
        report['preview_token']=sha(report);return b,p,report
def apply(s,req):
    old,l=lower(s);exact(req,('op','role_id','expected_role_sha','field_id','name'),('type','bindings'));r=req['role_id'];k=req['field_id'];need(r in l.types and sha(l.types[r])==req['expected_role_sha'],'E_STALE','exact role declaration fingerprint required')
    need(fid(k)and label(req['name'])and all(v['name']!=req['name']for v in l.types[r]['fields'].values()),'E_EDIT','fresh display field name')
    b=copy.deepcopy(s);fields=b['types'][r]['fields'];op=req['op'];bindings=[]
    if op=='role_field_rename_v1':
        exact(req,('op','role_id','expected_role_sha','field_id','name'));need(k in fields,'E_REFERENCE','exact stable FieldID');fields[k]['name']=req['name']
    elif op=='role_field_add_v1':
        exact(req,('op','role_id','expected_role_sha','field_id','name','type','bindings'));need(all(k not in v['fields']for v in l.types.values())and scalar(req['type']),'E_TYPE','fresh globally distinct field identity and scalar type')
        fields[k]={'name':req['name'],'type':req['type']}
        sites={(v['definition_id'],tuple(v['path'])):v for v in l.sites if v['role_id']==r};got=set();need(isinstance(req['bindings'],list),'E_EDIT','exact per-constructor bindings')
        bd={qualified(p,n):fn for p in b['packages']for n,fn in p['defs'].items()}
        for v in req['bindings']:
            exact(v,('definition_id','path','old_node_sha','value'));key=(v['definition_id'],tuple(v['path']));need(key in sites and key not in got and v['old_node_sha']==sites[key]['old_node_sha'],'E_STALE','exact distinct constructor selection');z=v['value'];need(isinstance(z,dict)and (set(z)=={'op','value'}and z['op']=='const'or set(z)=={'op','id'}and z['op']=='ref'),'E_PENDING','explicit scalar constructor leaf')
            at(bd[key[0]],key[1])['fields'][k]=copy.deepcopy(z);got.add(key);bindings.append(list(key))
        need(got==set(sites),'E_PENDING','every distinct constructor must supply new field')
    else:raise Error('E_EDIT','role field addition/rename only')
    new,nl=lower(b);need(op!='role_field_rename_v1'or canon(old)==canon(new),'E_DIFF','display rename must not alter lowered type or runtime')
    return b,{'operation':op,'role_id':r,'field_id':k,'changed_constructor_count':len(bindings),'field_access_sites':[v for v in l.refsites if v['role_id']==r and v['field_id']==k],'before_transport_sha256':sha(old),'after_transport_sha256':sha(new),'source_role_decl_sha256':sha(fields),'all_actual_field_id_refs_unchanged':True}
def query(s,req):
    exact(req,('relation','role_id'),('max_bytes',));need(req['relation']=='role-record','E_QUERY','explicit role query')
    b,l=lower(s['source']);r=req['role_id'];need(r in l.types,'E_REFERENCE','declared stable RoleID')
    out={'ok':True,'program':pin(s),'role_id':r,'declaration':l.types[r],'declaration_sha256':sha(l.types[r]),'constructor_sites':[v for v in l.sites if v['role_id']==r],'field_access_sites':[v for v in l.refsites if v['role_id']==r],'transport_source_sha256':sha(b),'role_identity_rule':'unique RoleID and stable FieldID; lowered actual tagged sum case, never layout erasure'}
    need(len(canon(out))+1<=req.get('max_bytes',65536),'E_BUDGET','role projection exceeds budget');return out
