"""One role graph authority: human projection + atomic reachable creation.
No executable text parser or independently maintained source.
"""
from __future__ import annotations
import copy,re
from pathlib import Path
import shared_role_lifecycle as life
import composed_role_profile as cr
from flat_profile import pin,sha,canon,at,need,Error,file_sha
PROFILE='role-workbench-v1'
SCHEMA=cr.SCHEMA
def typ(t,l):
    if cr.role(t):return l.types[t['role']]['name']+'['+t['role']+']'
    if cr.container(t,'list'):return 'List<'+typ(t['list'],l)+'>'
    if cr.container(t,'map'):return 'Map<'+typ(t['map'],l)+'>'
    if cr.container(t,'record'):return '{'+', '.join(k+': '+typ(v,l)for k,v in t['record'].items())+'}'
    if cr.container(t,'sum'):return 'Sum<'+', '.join(k+': '+typ(v,l)for k,v in t['sum'].items())+'>'
    if cr.wide(t):return ('i'if t['signed']else'u')+str(t['bits'])
    return str(t)
def fmt(x,l,depth=0):
    if depth>=16:return '…'
    op=x['op'];show=lambda v:fmt(v,l,depth+1)
    if op=='ref':return x['id']
    if op=='const':return repr(x['value'])
    if op=='make_role':return l.types[x['role']]['name']+'{'+', '.join(l.types[x['role']]['fields'][k]['name']+': '+show(v)for k,v in x['fields'].items())+'}'
    if op=='get_role':return show(x['value'])+'.'+l.types[x['role']]['fields'][x['field']]['name']+'['+x['field']+']'
    if op=='call':
        t=x['target'];name=t if isinstance(t,str)else t['package']+'@'+t['version']+'::'+t['def']
        return name+'('+', '.join(e['port']+'='+show(e['value'])for e in x['args'])+')'
    if op=='prim':return x['name']+'('+', '.join(show(v)for v in x['args'])+')'
    if op=='list':return '['+', '.join(show(v)for v in x['items'])+']'
    if op=='record':return '{'+', '.join(k+': '+show(v)for k,v in x['fields'].items())+'}'
    if op=='variant':return x['case']+'('+show(x['value'])+')'
    return op
class Projection(cr.Lower):
    def __init__(self,s):super().__init__(s);self.rows=[]
    def expr(self,f,x,env,path):
        t,z=super().expr(f,x,env,path);op=x['op'];leaf=op in ('ref','const')
        row={'definition_id':f,'path':list(path),'expr_sha256':sha(x),'op':op,'type':copy.deepcopy(t),'type_label':typ(t,self),'label':fmt(x,self),'replace_leaf':leaf}
        if op=='call':row['target']=cr.target(f,x['target'])
        if op in ('make_role','get_role'):row['role_id']=x['role']
        if op=='get_role':row['field_id']=x['field']
        if leaf:row.update(source=copy.deepcopy(x),visible_refs=[{'name':k,'type':copy.deepcopy(v)}for k,v in env.items()])
        self.rows.append(row);return t,z
def projection(s):
    l=Projection(s);b=l.lower();return l,b
def function_view(s,f):
    l,b=projection(s);need(f in l.defs,'E_REFERENCE','exact declared function')
    fn=l.defs[f];rows=[v for v in l.rows if v['definition_id']==f]
    paths={tuple(v['path'])for v in rows};edges=[]
    for v in rows:
        p=tuple(v['path']);parents=[q for q in paths if len(q)<len(p)and p[:len(q)]==q]
        if parents:edges.append({'from':list(p),'to':list(max(parents,key=len)),'relation':'operand_value'})
    lines=['fn '+f+'('+', '.join(k+': '+typ(t,l)for k,t in fn['params'].items())+') -> '+typ(fn['returns'],l)]
    def block(body,prefix):
        for st in body:
            op=st['op']
            if op in ('bind','end'):lines.append(prefix+('let '+st['target']+' = 'if op=='bind'else'return ')+fmt(st['value'],l))
            elif op=='activate':
                lines.append(prefix+'once '+fmt(st['cond'],l));block(st['body'],prefix+'  ')
                if st['else']:lines.append(prefix+'else');block(st['else'],prefix+'  ')
            elif op=='match':
                lines.append(prefix+'match '+fmt(st['value'],l))
                for tag,a in st['cases'].items():lines.append(prefix+'  '+tag+(' '+a['bind']if 'bind'in a else''));block(a['body'],prefix+'    ')
    block(fn['body'],'  ')
    return {'definition_id':f,'definition_sha256':sha(fn),'text_view':'\n'.join(lines),'nodes':rows,'edges':edges,'source_scope':'exact declared function, revision-relative paths, not persistent NodeID','transport_source_sha256':sha(b)}
def role_decl_text(r,v,l):return 'role '+v['name']+' ['+r+'] { '+', '.join(q['name']+'['+k+']: '+typ(q['type'],l)for k,q in v['fields'].items())+' }'
def pkg_coord(x):
    cr.exact(x,('package','version','def'))
    need(isinstance(x['package'],str)and bool(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.]{0,127}',x['package']))and x['package']!=cr.GEN and isinstance(x['version'],str)and bool(re.fullmatch(r'[A-Za-z0-9_.-]{1,32}',x['version']))and cr.label(x['def']),'E_SCHEMA','explicit ordinary package/version/definition')
    return x['package']+'@'+x['version']+'::'+x['def']
def draft(s,d):
    cr.exact(d,('role_name','fields','producer','consumer','connection'));p=d['producer'];q=d['consumer'];cr.exact(q,('package','version','def','field_name'));q0={k:v for k,v in q.items()if k!='field_name'}
    l,b=projection(s['source']);pn=pkg_coord(p);qn=pkg_coord(q0);need(pn!=qn and pn not in l.defs and qn not in l.defs,'E_REFERENCE','new distinct producer and consumer DefID required')
    n=d['role_name'];need(cr.label(n)and all(v['name']!=n for v in l.types.values()),'E_EDIT','unique role display name')
    fields=d['fields'];need(isinstance(fields,list)and 1<=len(fields)<=16,'E_RESOURCE','bounded explicit role fields')
    next_r=max(int(k[1:])for k in l.types)+1;used=[int(k[1:])for v in l.types.values()for k in v['fields']]+[int(k[1:])for k in life.tombstones(s)]
    next_f=max(used,default=0)+1;need(next_r<=999999 and next_f+len(fields)<=1000000,'E_RESOURCE','stable identity proposal exhausted')
    r='R'+str(next_r);fs={};names=set()
    for j,v in enumerate(fields):
        cr.exact(v,('name','type'));need(cr.label(v['name'])and v['name']not in names,'E_EDIT','unique field label');names.add(v['name']);cr.valid_type(v['type'],l.types);fs['F'+str(next_f+j)]=copy.deepcopy(v)
    pick=[k for k,v in fs.items()if v['name']==q['field_name']];need(len(pick)==1,'E_REFERENCE','explicit reader field')
    conn=d['connection'];cr.exact(conn,('definition_id','path','old_node_sha'));need(isinstance(conn['definition_id'],str)and isinstance(conn['path'],list),'E_EDIT','exact existing leaf selector')
    rows=[v for v in l.rows if v['definition_id']==conn['definition_id']and v['path']==conn['path']]
    need(len(rows)==1 and rows[0]['replace_leaf'] and rows[0]['expr_sha256']==conn['old_node_sha'],'E_STALE','exact existing safe scalar/reference leaf required')
    leaf=rows[0];need(leaf['type']==fs[pick[0]]['type'],'E_ROLE','new reader result must equal old selected leaf exact role/type')
    return {'schema':'bind-role-create-draft-v1','program':pin(s),'design':copy.deepcopy(d),'role_id':r,'fields':fs,'producer_definition_id':pn,'consumer_definition_id':qn,'reader_field_id':pick[0],'selected_leaf':leaf,'new_packages':[k for k in sorted({pn.split('::')[0],qn.split('::')[0]})if k not in l.pkgs],'scope':'explicit atomic new role/producer/consumer + actual existing leaf connection'}
def apply(s,d,bindings):
    need(isinstance(bindings,list)and len(bindings)<=16,'E_EDIT','explicit role constructor bindings');fs=d['fields'];got={}
    for v in bindings:
        cr.exact(v,('field_id','value'));k=v['field_id'];need(k in fs and k not in got,'E_REFERENCE','exact distinct new FieldID');z=v['value'];need(isinstance(z,dict)and(z.get('op')=='const'and set(z)=={'op','value'}or z.get('op')=='ref'and set(z)=={'op','id'}),'E_SCOPE','explicit scalar literal or visible ref at selected source leaf');got[k]=copy.deepcopy(z)
    need(set(got)==set(fs),'E_PENDING','explicitly bind every new constructor field')
    old=s['source'];b=copy.deepcopy(old);r=d['role_id'];design=d['design'];b['types'][r]={'name':design['role_name'],'fields':copy.deepcopy(fs)}
    p=design['producer'];q={k:v for k,v in design['consumer'].items()if k!='field_name'};fn={
        d['producer_definition_id']:{'params':{v['name']:v['type']for v in fs.values()},'returns':{'role':r},'body':[{'op':'end','value':{'op':'make_role','role':r,'fields':{k:{'op':'ref','id':v['name']}for k,v in fs.items()}}}]},
        d['consumer_definition_id']:{'params':{'value':{'role':r}},'returns':fs[d['reader_field_id']]['type'],'body':[{'op':'end','value':{'op':'get_role','role':r,'field':d['reader_field_id'],'value':{'op':'ref','id':'value'}}}]}}
    for x in (p,q):
        target=next((y for y in b['packages']if y['id']==x['package']and y['version']==x['version']),None)
        if target is None:target={'id':x['package'],'version':x['version'],'exports':[],'defs':{}};b['packages'].append(target)
        need(x['def']not in target['defs']and x['def']not in target['exports'],'E_REFERENCE','new function identity differs');target['defs'][x['def']]=fn[pkg_coord(x)];target['exports'].append(x['def'])
    conn=design['connection'];by=life.defs(b);f=conn['definition_id'];path=conn['path']
    call={'op':'call','target':q,'args':[{'port':'value','value':{'op':'call','target':p,'args':[{'port':v['name'],'value':got[k]}for k,v in fs.items()]}}]}
    at(by[f],path[:-1])[path[-1]]=call
    # Full strict type admission of original candidate and lower.
    nl,wire=projection(b)
    restored=copy.deepcopy(b);rb=life.defs(restored);at(rb[f],path[:-1])[path[-1]]=copy.deepcopy(d['selected_leaf']['source']);del restored['types'][r]
    for x in (p,q):
        target=next(y for y in restored['packages']if y['id']==x['package']and y['version']==x['version']);del target['defs'][x['def']];target['exports'].remove(x['def'])
    restored['packages']=[y for y in restored['packages']if y['id']+'@'+y['version']not in d['new_packages']]
    need(canon(restored)==canon(old),'E_DIFF','inverse creation changed unrelated original source')
    return b,{'operation':'create_shared_role_connected','role_id':r,'field_ids':list(fs),'producer':d['producer_definition_id'],'consumer':d['consumer_definition_id'],'connection':conn,'new_packages':d['new_packages'],'inverse_source_exact':True,'derived_transport_sha256':sha(wire)}
class WorkbenchEngine(life.LifecycleEngine):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);p=Path(__file__).resolve();self.components['role_workbench_profile']=p;self.pins['role_workbench_profile']=file_sha(p);self.verify_pins()
class WorkbenchProfile(life.SharedRoleProfile):
    def __init__(self,policy,core=cr.CORE,core_sha=cr.CORE_SHA):self.policy=policy;self.engine=WorkbenchEngine(policy,core,core_sha)
    def initialize(self,s):
        g,rep=super().initialize(s);return g,{**rep,'editor_profile':PROFILE}
    def verify_snapshot(self,s):
        need(s['relation_report']['editor_profile']==PROFILE,'E_STORE','exact role workbench snapshot');super().verify_snapshot({**s,'relation_report':{**s['relation_report'],'editor_profile':life.PROFILE}})
    def plan(self,s,req):
        if req.get('op')!='role_create_connected_v1':
            b,p,report=super().plan(s,req);report['editor_profile']=PROFILE;report.pop('preview_token')
        else:
            cr.exact(req,('op','design','draft_sha256','bindings'));d=draft(s,req['design']);need(sha(d)==req['draft_sha256'],'E_STALE','exact creation draft differs');b,c=apply(s,d,req['bindings']);p=self.engine.prepare(b,s['revision']+1)
            # Genuine linker reachability, not merely declared definitions.
            wire=self.engine.lower(b);tr=self.engine.call(wire,s['revision']+1,'translate');need(tr['checked_ir_sha256']==p['check']['checked_ir_sha256'] and sha(tr['ir'])==tr['checked_ir_sha256'],'E_PIN','actual role creation checked IR differs')
            actual={v['id']for v in tr['ir']['functions']};need(c['producer']in actual and c['consumer']in actual,'E_PENDING','new role functions are not both reachable in actual linked entry')
            c['actual_linked_definition_count']=len(actual);c['actual_linked_new_defs']=[c['producer'],c['consumer']]
            report={'schema':'bind-flat-preview-v1','editor_profile':PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':c,'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','field_tombstones':copy.deepcopy(life.tombstones(s))}
        report['preview_token']=sha(report);return b,p,report
def query(s,req):
    rel=req.get('relation');out={'ok':True,'program':pin(s)}
    if rel=='role-workbench-project':
        cr.exact(req,('relation',),('max_bytes',));l,b=projection(s['source']);out.update(roles=[{'role_id':r,'name':v['name'],'text':role_decl_text(r,v,l),'type_definition_sha256':sha(v)}for r,v in l.types.items()],functions=[{'definition_id':f,'params':{k:typ(t,l)for k,t in fn['params'].items()},'returns':typ(fn['returns'],l)}for f,fn in l.defs.items()],packages=sorted(l.pkgs),transport_source_sha256=sha(b))
    elif rel=='role-function-view':
        cr.exact(req,('relation','definition_id'),('max_bytes',));out.update(function_view(s['source'],req['definition_id']))
    elif rel=='role-create-draft':
        cr.exact(req,('relation','design'),('max_bytes',));d=draft(s,req['design']);out.update(draft=d,draft_sha256=sha(d))
    else:out=life.query(s,req)
    budget=req.get('max_bytes',65536);need(type(budget)is int and 512<=budget<=65536 and len(canon(out))+1<=budget,'E_BUDGET','bounded workbench projection');return out

def scaffold(d):
    """Explicit from-empty source creation. No generated/guessed approval."""
    cr.exact(d,('role_name','fields','producer','consumer','entry'));p=d['producer'];q=d['consumer'];e=d['entry'];cr.exact(q,('package','version','def','field_name'));q0={k:v for k,v in q.items()if k!='field_name'}
    names=[pkg_coord(v)for v in (p,q0,e)];need(len(set(names))==3,'E_REFERENCE','distinct producer/consumer/entry identity required')
    need(cr.label(d['role_name'])and isinstance(d['fields'],list)and 1<=len(d['fields'])<=16,'E_EDIT','explicit initial role and nonempty fields')
    fs={};used=set()
    for i,v in enumerate(d['fields'],1):
        cr.exact(v,('name','type'));need(cr.label(v['name'])and v['name']not in used and cr.scalar(v['type']),'E_TYPE','initial external fields require explicit ordinary scalar types');used.add(v['name']);fs['F'+str(i)]=copy.deepcopy(v)
    sel=[k for k,v in fs.items()if v['name']==q['field_name']];need(len(sel)==1,'E_REFERENCE','explicit scalar output field')
    field=sel[0];r='R1';params={v['name']:v['type']for v in fs.values()}
    fns=[
      {'params':params,'returns':{'role':r},'body':[{'op':'end','value':{'op':'make_role','role':r,'fields':{k:{'op':'ref','id':v['name']}for k,v in fs.items()}}}]},
      {'params':{'value':{'role':r}},'returns':fs[field]['type'],'body':[{'op':'end','value':{'op':'get_role','role':r,'field':field,'value':{'op':'ref','id':'value'}}}]},
      {'params':params,'returns':fs[field]['type'],'body':[{'op':'end','value':{'op':'call','target':q0,'args':[{'port':'value','value':{'op':'call','target':p,'args':[{'port':v['name'],'value':{'op':'ref','id':v['name']}}for v in fs.values()]}}]}}]}]
    packages={}
    for v,fn in zip((p,q0,e),fns):
        key=v['package']+'@'+v['version'];target=packages.setdefault(key,{'id':v['package'],'version':v['version'],'exports':[],'defs':{}});target['exports'].append(v['def']);target['defs'][v['def']]=fn
    s={'schema':SCHEMA,'entry':copy.deepcopy(e),'types':{r:{'name':d['role_name'],'fields':fs}},'packages':list(packages.values())};projection(s);return s
