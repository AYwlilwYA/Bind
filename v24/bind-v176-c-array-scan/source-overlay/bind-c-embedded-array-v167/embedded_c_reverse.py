"""Derive checked C source from current ordinary Bind graph, no original body text."""
from embedded_c_bridge import *
def isprim(x,n,arity):return isinstance(x,dict)and set(x)=={'op','name','args'}and x['op']=='prim'and x['name']==n and len(x['args'])==arity
def isref(x,n=None):return isinstance(x,dict)and set(x)=={'op','id'}and x['op']=='ref'and(n is None or x['id']==n)
def cv(x):need(isinstance(x,dict)and set(x)=={'op','value'}and x['op']=='const','E_PROJECTION','literal exact graph value');return x['value']
def record(x):need(isinstance(x,dict)and set(x)=={'op','fields'}and x['op']=='record','E_PROJECTION','exact record constructor');return x['fields']
def literal(x):v=cv(x);need(type(v)is int and -(1<<63)<v<(1<<63),'E_SCOPE','exact signed long literal projection');return str(v)+'L'
class Emit:
 def __init__(self,w,o):
  self.w=w;self.o=o;self.st=o['struct'];self.fields={f['id']:f for f in self.st['fields']};self.fns=o['functions'];self.entry=o['entry'];self.ver=o['version'];self.defs={}
  need(w['types']=={}and w['role_scope']==[],'E_SCOPE','ordinary exact value transport only')
  for p in w['packages']:
   need(set(p)=={'id','version','exports','defs'}and p['version']==self.ver,'E_SCOPE','exact original package envelope')
   for n,d in p['defs'].items():
    f=self.fns.get(n);need(f and f['package']==p['id']and (n in p['exports'])==(f['storage']=='external')and n not in self.defs,'E_IDENTITY','original exact function and owner')
    ps={p['id']:'i64'for p in f['ports']};rt='i64'
    if n!=self.entry:ps={MEM:whole(self.st),**ps};rt=result_type(self.st)
    need(set(d)=={'params','returns','body'}and d['params']==ps and d['returns']==rt,'E_SCOPE','original exact lowered signature')
    self.defs[n]=d
  need(set(self.fns)==set(self.defs)and w['entry']=={'package':self.fns[self.entry]['package'],'version':self.ver,'def':self.entry},'E_IDENTITY','original exact root and definitions')
 def region(self,x,asarg=False):
  if isref(x):
   p=self.refs.get(x['id']);need(p and isptr(p['type']),'E_SCOPE','known borrowed pointer only');return p['name'] if asarg else p['name']+'->'
  r=cv(x);need(type(r)is int and r in self.owners,'E_SCOPE','exact root owner region only');return '&'+self.owners[r]if asarg else self.owners[r]+'.'
 def field(self,x):
  # Recognize exact read of current region state and field identity.
  if not isprim(x,'get',2):return None
  a,k=x['args']
  if isprim(a,'get',2)and isref(a['args'][0],MEM)and isinstance(k,dict)and k.get('op')=='const'and isinstance(k.get('value'),str)and k['value']in self.fields:
   f=self.fields[cv(k)];return a['args'][1],f,None
  if isprim(a,'get',2):
   q=self.field(a)
   if q and q[1]['extent']and q[2]is None:return q[0],q[1],k
  return None
 def expr(self,x):
  need(isinstance(x,dict),'E_SCOPE','exact expression')
  if isref(x):
   p=self.refs.get(x['id']);need(p and p['type']=='long','E_SCOPE','ordinary scalar reference only');return p['name']
  if x.get('op')=='const':return literal(x)
  f=self.field(x)
  if f:
   r,q,i=f;need(bool(q['extent'])==(i is not None),'E_SCOPE','no embedded array decay');return self.region(r)+q['name']+('['+self.expr(i)+']'if i is not None else '')
  ops={'add':'+','sub':'-','mul':'*','div':'/','mod':'%','lt':'<','le':'<=','gt':'>','ge':'>=','eq':'==','ne':'!=','and':'&&','or':'||'}
  if isprim(x,'not',1):return '(!'+self.expr(x['args'][0])+')'
  need(x.get('name')in ops and isprim(x,x['name'],2),'E_SCOPE','exact supported checked pure C expression');return '('+self.expr(x['args'][0])+' '+ops[x['name']]+' '+self.expr(x['args'][1])+')'
 def scalar(self,k,v,scope):
  p=self.refs.get(k);need(p and p['type']=='long'and k not in self.paramids,'E_SCOPE','original scalar local only')
  first=k not in scope;scope.add(k);return ('long 'if first else '')+p['name']+' = '+v+';'
 def write(self,x):
  need(isprim(x,'put',3)and isref(x['args'][0],MEM),'E_SCOPE','exact single shared region assignment');_,r,new=x['args'];fs=record(new);need(set(fs)==set(self.fields),'E_SCOPE','complete original fixed layout')
  old=prim('get',ref(MEM),r);changed=[k for k in fs if fs[k]!=get(old,k)];need(len(changed)==1,'E_SCOPE','exact single original payload field update, no unrelated state edits');k=changed[0];f=self.fields[k];v=fs[k];lhs=self.region(r)+f['name']
  if f['extent']:
   need(isprim(v,'put',3)and v['args'][0]==get(old,k),'E_SCOPE','exact same embedded array update');_,i,v=v['args'];lhs+='['+self.expr(i)+']'
  return lhs+' = '+self.expr(v)+';'
 def target(self,x):
  if isinstance(x,str):n=x;need(n in self.fns and self.fns[n]['package']==self.f['package'],'E_SCOPE','exact local function reference')
  else:need(isinstance(x,dict)and set(x)=={'package','version','def'}and x['version']==self.ver and x['def']in self.fns and self.fns[x['def']]['package']==x['package'],'E_SCOPE','exact qualified function reference');n=x['def']
  need(n!=self.entry,'E_SCOPE','root cannot be called');return n
 def counted_for(self,x,y,scope,indent):
  k=x['target'];p=self.refs.get(k);need(p and p['type']=='long'and k in scope and k not in self.paramids and x==bind(k,const(0)),'E_SCOPE','exact original counted scan initial local')
  need(set(y)=={'op','mode','cond','body','else'}and y['mode']=='keep'and y['else']==[]and isinstance(y['body'],list)and len(y['body'])>=2 and isprim(y['cond'],'lt',2)and y['cond']['args'][0]==ref(k),'E_SCOPE','exact original counted scan guard')
  limit=cv(y['cond']['args'][1]);need(type(limit)is int and 1<=limit<=64 and {'function':self.f['name'],'local_id':k,'limit':limit}in self.o.get('loop_contracts',[]),'E_BOUNDS','exact original loop bound contract')
  need(y['body'][-1]==bind(k,prim('add',ref(k),const(1))),'E_SCOPE','exact original loop increment')
  q='    '*indent;nm=p['name'];return [q+'for ('+nm+' = 0L; '+nm+' < '+str(limit)+'L; '+nm+' = '+nm+' + 1L) {',*self.body(y['body'][:-1],scope,indent+1,k),q+'}']
 def body(self,xs,scope,indent=1,loop=None):
  out=[];scope=set(scope);i=0;q='    '*indent
  while i<len(xs):
   x=xs[i];i+=1;op=x.get('op')
   if op=='bind':
    need(set(x)=={'op','target','value'},'E_SCOPE','exact binding');k,v=x['target'],x['value']
    if k==MEM:out.append(q+self.write(v));continue
    need(k!=loop,'E_SCOPE','no index mutation inside counted scan')
    if i<len(xs)and xs[i].get('op')=='activate'and xs[i].get('mode')=='keep':
     need(loop is None,'E_SCOPE','no nested counted scan')
     out.extend(self.counted_for(x,xs[i],scope,indent));i+=1;continue
    if k.startswith('_bindCall'):
     need(v.get('op')=='call'and set(v)=={'op','target','args'}and i+1<len(xs),'E_SCOPE','exact direct state-threading call');n=self.target(v['target']);f=self.fns[n];args=v['args'];need([z['port']for z in args]==[MEM]+[p['id']for p in f['ports']]and args[0]['value']==ref(MEM),'E_ORDER','original source argument order and shared state')
     t=xs[i];u=xs[i+1];i+=2;need(t==bind(MEM,get(ref(k),'memory'))and u.get('op')=='bind'and u.get('value')==get(ref(k),'value'),'E_SCOPE','call must adopt actual returned state before result')
     need(u['target']!=loop,'E_SCOPE','no borrowed call result writes loop index')
     vs=[self.region(z['value'],True)if isptr(p['type'])else self.expr(z['value'])for z,p in zip(args[1:],f['ports'])];out.append(q+self.scalar(u['target'],n+'('+', '.join(vs)+')',scope));continue
    out.append(q+self.scalar(k,self.expr(v),scope));continue
   if op=='end':
    need(set(x)=={'op','value'},'E_SCOPE','exact ordinary return');v=x['value']
    if self.f['name']!=self.entry:
     fs=record(v);need(set(fs)=={'memory','value'}and fs['memory']==ref(MEM),'E_SCOPE','return exact current borrowed state');v=fs['value']
    out.append(q+'return '+self.expr(v)+';');continue
   if op=='break':
    need(loop is not None and x=={'op':'break'}and i==len(xs),'E_SCOPE','nearest counted scan terminal break only');out.append(q+'break;');continue
   if op=='activate':
    need(set(x)=={'op','mode','cond','body','else'}and x['mode']=='once','E_SCOPE','ordinary if only')
    out.append(q+'if ('+self.expr(x['cond'])+') {');out.extend(self.body(x['body'],scope,indent+1,loop));out.append(q+'}')
    if x['else']:out[-1]+=' else {';out.extend(self.body(x['else'],scope,indent+1,loop));out.append(q+'}')
    continue
   raise Reject('E_SCOPE','unsupported current graph statement')
  return out
 def sig(self,f):return ('static 'if f['storage']=='static'else '')+'long '+f['name']+'('+', '.join(declaration(p['type'],p['name'])for p in f['ports'])+')'
 def emit(self):
  m=self.o['manifest'];header=m['header']['path'];files={};lines=['struct '+self.st['tag']+' {']
  for f in self.st['fields']:lines.append('    long '+f['name']+('['+str(f['extent'])+']'if f['extent']else '')+';')
  lines+=['};']+[self.sig(f)+';'for _,f in sorted(self.fns.items())if f['storage']=='external'];files[header]=('\n'.join(lines)+'\n').encode()
  for row in m['units']:
   unit=row['path'];lines=['#include "'+header+'"']+[self.sig(f)+';'for _,f in sorted(self.fns.items())if f['unit']==unit and f['storage']=='static']
   for n,f in sorted(self.fns.items()):
    if f['unit']!=unit:continue
    self.f=f;self.refs={p['id']:p for p in f['ports']+f['locals']};self.paramids={p['id']for p in f['ports']};self.owners={x['region']:x['name']for x in f['owners']};b=self.defs[n]['body'];lines.append(self.sig(f)+' {')
    if n==self.entry:
     need(b and b[0].get('op')=='bind'and b[0].get('target')==MEM and b[0]['value'].get('op')=='list','E_SCOPE','exact original stack owner initialization');xs=b[0]['value']['items'];need(len(xs)==len(self.owners),'E_SCOPE','preserve original stack owner count')
     for i,v in enumerate(xs):
      fs=record(v);need(set(fs)==set(self.fields),'E_SCOPE','exact root initialization fields');vals=[]
      for fld in self.st['fields']:
       x=fs[fld['id']]
       if fld['extent']:need(x.get('op')=='list'and len(x['items'])==fld['extent'],'E_SCOPE','exact complete root embedded array');vals.append('{'+', '.join(literal(v)for v in x['items'])+'}')
       else:vals.append(literal(x))
      lines.append('    struct '+self.st['tag']+' '+self.owners[i]+' = {'+', '.join(vals)+'};')
     b=b[1:]
    lines.extend(self.body(b,set(self.paramids)));lines.append('}')
   files[unit]=('\n'.join(lines)+'\n').encode()
  manifest=copy.deepcopy(m)
  for row in [manifest['header'],*manifest['units']]:row['sha256']=sha(files[row['path']])
  return files,manifest
