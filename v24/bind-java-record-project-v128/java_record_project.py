"""Official javac record and immutable JDK list AST to existing Bind nominal role/list."""
import hashlib,json,os,re,subprocess,tempfile
from pathlib import Path,PurePosixPath
HERE=Path(__file__).resolve().parent
JAVA=Path('/usr/bin/java').resolve();MODULES=JAVA.parent.parent/'lib/modules'
JAVA_SHA='4b384afb65f3d79edb5b8d0a089e7d50073c954e7a0b2775fc4c47ca50355d70'
MODULES_SHA='04c6a3549da9ce4b86d5c84c786709531dec5cb1f28389b719ec64bd75e023ac'
AST_SHA='072a6c6a93b7b95c68135a27a7977f30500bcf1222c56f961044a2ad1af35a63'
def can(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def h(x):return hashlib.sha256(x).hexdigest()
def fs(p):
 with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
class Refusal(ValueError):
 def __init__(self,c,m):super().__init__(m);self.code=c
def need(b,c,m):
 if not b:raise Refusal(c,m)
def strict_pairs(pairs):
 x={}
 for k,v in pairs:
  need(k not in x,'E_INPUT','duplicate manifest object key');x[k]=v
 return x
def snapshot(source):
 p=Path(source).absolute();need(p.is_file()and not p.is_symlink()and p.stat().st_size<=128*1024,'E_INPUT','bounded regular Java source-set manifest');raw=p.read_bytes();m=json.loads(raw,object_pairs_hook=strict_pairs)
 need(isinstance(m,dict)and set(m)=={'schema','primary','files'}and m['schema']=='bind-java-source-set-v1'and isinstance(m['files'],list)and 1<=len(m['files'])<=16,'E_INPUT','exact bounded Java source-set manifest required')
 files={}
 for row in m['files']:
  need(isinstance(row,dict)and set(row)=={'path','sha256'},'E_INPUT','exact pinned closure member');n=row['path'];q=PurePosixPath(n)
  need(isinstance(n,str)and not q.is_absolute()and str(q)==n and len(q.parts)<=12 and q.suffix=='.java'and all(re.fullmatch('[A-Za-z_][A-Za-z_0-9]*',v)for v in q.parts[:-1])and re.fullmatch('[A-Za-z_][A-Za-z_0-9]*\\.java',q.name)and n not in files and re.fullmatch('[0-9a-f]{64}',row['sha256']),'E_SCOPE','safe unique relative Java source member')
  f=p.parent
  for part in q.parts:
   f=f/part;need(not f.is_symlink(),'E_SCOPE','source closure symlink forbidden')
  need(f.is_file()and f.stat().st_size<=128*1024,'E_INPUT','bounded regular Java source member');v=f.read_bytes();need(h(v)==row['sha256'],'E_PIN','Java source member differs '+n);files[n]=v
 need(m['primary']in files and sum(map(len,files.values()))<=2*1024*1024,'E_RESOURCE','exact primary and bounded source closure')
 return m,raw,files
def ast(source):
 m,raw,files=snapshot(source)
 helper=HERE/'BindJavaRecordProjectAst.java';need(fs(JAVA)==JAVA_SHA and fs(MODULES)==MODULES_SHA and fs(helper)==AST_SHA,'E_ENGINE','exact installed Java21 and AST helper required')
 with tempfile.TemporaryDirectory(prefix='bind-record-project-javac-')as td:
  w=Path(td);src=w/'foreign';src.mkdir();empty=w/'empty';empty.mkdir();cl=w/'classes';cl.mkdir()
  for name,v in files.items():
   p=src/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)
  r=subprocess.run([JAVA,'-Xmx256m','-m','jdk.compiler/com.sun.tools.javac.Main','-version'],capture_output=True,timeout=30);v=(r.stdout+r.stderr).decode().strip();need(r.returncode==0 and v=='javac 21.0.13.1','E_ENGINE','exact javac version')
  r=subprocess.run([JAVA,'-Xmx256m','-m','jdk.compiler/com.sun.tools.javac.Main','-source','21','-target','21','-proc:none','-classpath',empty,'-sourcepath',empty,'-d',cl,helper],capture_output=True,timeout=60);need(r.returncode==0,'E_ENGINE','actual AST helper compile refused: '+r.stderr.decode(errors='replace')[:1000])
  r=subprocess.run([JAVA,'-Xmx256m','-cp',cl,'BindJavaRecordProjectAst',src,empty,*files],capture_output=True,timeout=60);x=json.loads(r.stdout);need(r.returncode==0 and x.get('ok'),x.get('code','E_JAVA_CHECK'),x.get('error','actual attributed AST refusal'))
 need(snapshot(source)==(m,raw,files)and fs(JAVA)==JAVA_SHA and fs(MODULES)==MODULES_SHA and fs(helper)==AST_SHA,'E_PIN','Java/compiler/source closure changed')
 return x['ast'],m,raw,{'java_driver_sha256':JAVA_SHA,'jdk_module_image_sha256':MODULES_SHA,'javac_version':v,'actual_ast_helper_sha256':AST_SHA,'attribution':'one official JavacTask.parse/analyze Trees/Types/Elements over exact pinned source closure; annotation processing disabled, empty external classpath; input source not executed'}

def K(v):return {'op':'const','value':v}
def R(n):return {'op':'ref','id':n}
def P(n,*a):return {'op':'prim','name':n,'args':list(a)}
def B(n,v):return {'op':'bind','target':n,'value':v}
def ident(x):
 need(isinstance(x,str)and re.fullmatch('[A-Za-z_][A-Za-z_0-9]{0,62}',x),'E_JAVA_ID','ordinary identifier');return x
class Import:
 def __init__(self,source,ns,package,version,entry,descriptor):
  self.source=source;self.ns=ns;self.pkg=package;self.version=version;self.entry=entry;self.descriptor=descriptor
  need(re.fullmatch('[A-Za-z0-9_.-]{1,128}',ns)and re.fullmatch('[A-Za-z][A-Za-z0-9_.-]{0,127}',package)and re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.-]{0,63}',version)and version.lower()not in ('latest','head','stable'),'E_INPUT','explicit immutable target coordinate and namespace')
  self.roles={};self.fields={};self.funcs={};self.calls=[];self.library=[];self.packages={}
 def t(self,t):
  if t in ('i64','bool'):return t
  need(isinstance(t,dict)and len(t)==1,'E_JAVA_TYPE','exact attributed value type')
  if 'java_record'in t:
   need(t['java_record']in self.roles,'E_JAVA_TYPE','known exact record declaration');return {'role':self.roles[t['java_record']]['role_id']}
  need('list'in t,'E_JAVA_TYPE','exact immutable list type');return {'list':self.t(t['list'])}
 def expr(self,x,owner,env,depth=0):
  need(depth<=80,'E_RESOURCE','bounded expression');op=x['op'];t=self.t(x['type'])
  def rec(v):return self.expr(v,owner,env,depth+1)
  if op=='const':return {'op':'const','value':x['value']},t,False
  if op=='ref':need(x['id']in env and t==env[x['id']],'E_JAVA_ID','exact immutable lexical ref');return {'op':'ref','id':x['id']},t,False
  if op=='make_record':
   r=self.roles[x['record']];vs=[rec(v)for v in x['args']];need([v[1]for v in vs]==[f['type']for f in r['fields']],'E_JAVA_TYPE','exact constructor field types')
   # Java ordered field argument evaluation; canonical role map is unordered.
   # More than one potential trap must be placed in explicit ordered locals.
   need(sum(v[2]for v in vs)<=1,'E_JAVA_ORDER','multiple potentially trapping constructor args need ordered locals')
   return {'op':'make_role','role':r['role_id'],'fields':{f['field_id']:v[0]for f,v in zip(r['fields'],vs)}},t,any(v[2]for v in vs)
  if op=='get_record':
   r=self.roles[x['field']['owner']];f=self.fields[(x['field']['owner'],x['field']['name'])];v,vt,tr=rec(x['receiver']);need(vt=={'role':r['role_id']}and t==f['type'],'E_JAVA_TYPE','exact compiler record receiver/field');return {'op':'get_role','role':r['role_id'],'field':f['field_id'],'value':v},t,tr
  if op=='list':
   vs=[rec(v)for v in x['items']];need(1<=len(vs)<=10 and all(v[1]==t['list']for v in vs),'E_JAVA_TYPE','same actual exact immutable record element type')
   self.library.append({'definition_id':owner['DefID'],'provider':'java.util.List','operation':'of','actual_erased_signature':x['actual_jdk_erased_method'],'arity':x['actual_arity']})
   return {'op':'list','items':[v[0]for v in vs]},t,any(v[2]for v in vs)
  if op=='list_get':
   v,vt,tr=rec(x['receiver']);need(vt=={'list':t},'E_JAVA_TYPE','exact typed immutable list');self.library.append({'definition_id':owner['DefID'],'provider':'java.util.List','operation':'get','index_type':x['actual_index_type']})
   if 'index_expr'in x:
    i,it,_=rec(x['index_expr']);need(it=='i64'and i.get('op')=='ref'and any(p['id']==i['id']and p.get('index_item')for p in owner['locals']),'E_JAVA_SCOPE','exact proved indexed-for local')
    need(x['actual_erased_descriptor']=='(I)Ljava/lang/Object;','E_JAVA_TYPE','exact erased List.get descriptor');self.library[-1].update({'index_scope':'proved_indexed_for','descriptor':x['actual_erased_descriptor']});return P('get',v,i),t,True
   return {'op':'prim','name':'get','args':[v,{'op':'const','value':x['index']}]},t,True
  if op=='list_size':
   v,vt,tr=rec(x['receiver']);need(isinstance(vt,dict)and set(vt)=={'list'}and t=='i64'and x['descriptor']=='()I','E_JAVA_TYPE','exact JDK List.size widened to long')
   self.library.append({'definition_id':owner['DefID'],'provider':'java.util.List','operation':'size','descriptor':'()I','widened':'long'});return P('len',v),t,tr
  if op=='checked_compare':
   vs=[rec(v)for v in x['args']];need([v[1]for v in vs]==['i64','i64']and t=='bool'and x['name']in ('lt','eq'),'E_JAVA_TYPE','exact long value comparison')
   return P(x['name'],*(v[0]for v in vs)),t,any(v[2]for v in vs)
  if op=='checked_math':
   vs=[rec(v)for v in x['args']];need([v[1]for v in vs]==['i64','i64']and t=='i64'and x['descriptor']=='(JJ)J','E_JAVA_TYPE','exact Math long checked overload')
   self.library.append({'definition_id':owner['DefID'],'provider':'java.lang.Math','operation':x['name'],'descriptor':x['descriptor']})
   return {'op':'prim','name':{'addExact':'add','subtractExact':'sub','multiplyExact':'mul'}[x['name']],'args':[v[0]for v in vs]},t,True
  if op=='call':
   sy=x['selected'];f=self.funcs[(sy['owner'],sy['name'],sy['descriptor'])];vs=[rec(v)for v in x['args']];need([v[1]for v in vs]==[p['type']for p in f['ports']]and t==f['returns'],'E_JAVA_TYPE','exact selected static method signature')
   self.calls.append({'caller_DefID':owner['DefID'],'callee_DefID':f['DefID'],'actual_symbol':sy,'ordered_abi_names':[p['id']for p in f['ports']]})
   target=f['DefID']if f['symbol']['owner']==owner['symbol']['owner']else {'package':self.packages[f['symbol']['owner']],'version':self.version,'def':f['DefID']}
   return {'op':'call','target':target,'args':[{'port':p['id'],'value':v[0]}for p,v in zip(f['ports'],vs)]},t,True
  raise Refusal('E_JAVA_SCOPE','unadmitted official AST operation '+op)
 def run(self):
  a,manifest,raw,receipt=ast(self.source);need(a['schema']=='javac-immutable-record-project-ast-v1','E_AST','exact official cross-file AST profile');role_control=a.get('role_control') is True
  units=[{k:v for k,v in u.items()if k!='methods'}for u in a['units']];methods=[m for u in a['units']for m in u['methods']];root_unit=[u for u in units if u['relative']==manifest['primary']];need(len(root_unit)==1,'E_JAVA_ID','exact primary source owner')
  for u in units:
   owner=u['owner'];q=self.pkg+'.'+owner;need(re.fullmatch('[A-Za-z][A-Za-z0-9_.-]{0,127}',q)and owner not in self.packages,'E_JAVA_ID','unique bounded owner package coordinate');self.packages[owner]=q
  for i,r in enumerate(a['records'],1):
   self.roles[r['binary_name']]={'role_id':'R'+str(i),'binary_name':r['binary_name'],'display_name':ident(r['display_name']),'fields':[]}
  no=0
  for r in a['records']:
   role=self.roles[r['binary_name']]
   for f in r['fields']:
    no+=1;row={'field_id':'F'+str(no),'name':ident(f['name']),'type':self.t(f['type']),'accessor_descriptor':f['accessor_descriptor']};role['fields'].append(row);self.fields[(r['binary_name'],f['name'])]=row
  for m in methods:
   sy=m['symbol'];key=(sy['owner'],sy['name'],sy['descriptor']);did='java_record_'+h(can({'foreign_namespace':self.ns,'symbol':sy}))
   ps=[{**p,'type':self.t(p['type'])}for p in m['ports']];ls=[{**p,'type':self.t(p['type'])}for p in m['locals']]
   need(key not in self.funcs,'E_JAVA_ID','unique actual compiler method descriptor');self.funcs[key]={'DefID':did,'symbol':sy,'ports':ps,'locals':ls,'returns':self.t(sy['returns'])}
  ds={}
  for m in methods:
   sy=m['symbol'];f=self.funcs[(sy['owner'],sy['name'],sy['descriptor'])];env={p['id']:p['type']for p in f['ports']};body=[]
   if role_control:
    local={p['id']:p for p in f['locals']};ranges=[];indexed=[]
    def block(sts,en,depth=0):
     need(depth<=16 and isinstance(sts,list),'E_RESOURCE','bounded attributed control block');en=dict(en);out=[]
     for st in sts:
      op=st['op']
      if op in ('bind','rebind','end'):
       x,t,_=self.expr(st['value'],f,en)
       if op=='end':need(t==f['returns'],'E_JAVA_TYPE','exact return');out.append({'op':'end','value':x});continue
       p=local.get(st['target']);need(p and p['type']==t and not p.get('loop_item')and not p.get('index_item'),'E_JAVA_TYPE','exact original local type')
       if op=='bind':need(p['id']not in en,'E_JAVA_ID','exact new local declaration');en[p['id']]=t
       else:need(p.get('mutable')and p['id']in en and t in ('i64','bool'),'E_JAVA_SCOPE','exact mutable scalar local rebind')
       out.append(B(p['id'],x));continue
      if op=='conditional_return':
       need(depth==0 and st is sts[-1] and f['returns'] in ('i64','bool'),'E_JAVA_SCOPE','only exact final scalar conditional return')
       def lower_ret(q,d=0):
        need(d<=12,'E_RESOURCE','bounded conditional depth')
        if q['op']=='end':
         v,t,_=self.expr(q['value'],f,en);need(t==f['returns'],'E_JAVA_TYPE','exact scalar arm');return {'op':'end','value':v},False
        need(q['op']=='conditional_return','E_AST','exact attributed conditional node')
        c,t,_=self.expr(q['cond'],f,en);need(t=='bool','E_JAVA_TYPE','exact bool conditional test')
        y,ys=lower_ret(q['yes'],d+1);n,ns=lower_ret(q['no'],d+1)
        return {'op':'activate','mode':'once','cond':c,'body':[y],'else':[n]},[ys,ns]
       node,shape=lower_ret(st);f['conditional_return_shape']=shape;out.append(node);continue
      if op=='if':
       c,ct,_=self.expr(st['cond'],f,en);need(ct=='bool','E_JAVA_TYPE','exact bool control');out.append({'op':'activate','mode':'once','cond':c,'body':block(st['body'],en,depth+1),'else':block(st['else'],en,depth+1)});continue
      if op=='while':
       c,ct,_=self.expr(st['cond'],f,en);need(ct=='bool','E_JAVA_TYPE','exact bool while condition');body=block(st['body'],en,depth+1);need(body,'E_JAVA_SCOPE','nonempty while body');out.append({'op':'activate','mode':'keep','cond':c,'body':body,'else':[]});continue
      if op=='indexed_for':
       src,t,_=self.expr(st['source'],f,en);p=local.get(st['target']);need(src.get('op')=='ref'and isinstance(t,dict)and set(t)=={'list'}and p and p.get('index_item')and p['type']=='i64'and p['id']not in en,'E_JAVA_SCOPE','exact immutable indexed List source and lexical int index')
       idx=p['id'];statements=block(st['body'],en|{idx:'i64'},depth+1);need(statements,'E_JAVA_SCOPE','nonempty indexed loop body')
       indexed.append({'index':idx,'source':src['id'],'type':t})
       out.extend([B(idx,K(0)),{'op':'activate','mode':'keep','cond':P('lt',R(idx),P('len',src)),'body':[*statements,B(idx,P('add',R(idx),K(1)))],'else':[]}]);continue
      if op=='enhanced_for':
       src,t,_=self.expr(st['source'],f,en);p=local.get(st['target']);need(isinstance(t,dict)and set(t)=={'list'}and p and p.get('loop_item')and p['type']==t['list']and p['id']not in en,'E_JAVA_SCOPE','exact original immutable list of nominal records and loop item')
       snapshot='rangeSnapshot'+str(len(ranges));index='rangeIndex'+str(len(ranges));item=p['id'];ranges.append({'snapshot':snapshot,'index':index,'item':item,'type':t})
       statements=block(st['body'],en|{item:t['list']},depth+1);need(statements,'E_JAVA_SCOPE','nonempty for body')
       out.extend([B(snapshot,src),B(index,K(0)),{'op':'activate','mode':'keep','cond':P('lt',R(index),P('len',R(snapshot))),'body':[B(item,P('get',R(snapshot),R(index))),*statements,B(index,P('add',R(index),K(1)))],'else':[]}]);continue
      raise Refusal('E_JAVA_SCOPE','unsupported actual attributed control statement '+op)
     return out
    body=block(m['body'],env)
    if ranges:f['ranges']=ranges
    if indexed:f['indexed_ranges']=indexed
   else:
    for st in m['body']:
     x,t,_=self.expr(st['value'],f,env)
     if st['op']=='bind':
      p=next(p for p in f['locals']if p['id']==st['target']);need(p['type']==t and p['id']not in env,'E_JAVA_TYPE','exact immutable local identity');env[p['id']]=t;body.append({'op':'bind','target':p['id'],'value':x})
     else:need(st['op']=='end'and t==f['returns'],'E_JAVA_TYPE','exact final return');body.append({'op':'end','value':x})
   ds[f['DefID']]={'params':{p['id']:p['type']for p in f['ports']},'returns':f['returns'],'body':body}
  root=[f for f in self.funcs.values()if f['symbol']['owner']==root_unit[0]['owner']and f['symbol']['name']==self.entry and f['symbol']['descriptor']==self.descriptor]
  need(len(root)==1 and root[0]['returns']in ('i64','bool')and all(p['type']in ('i64','bool')for p in root[0]['ports']),'E_JAVA_SCOPE','explicit exact scalar public root; no record/list ABI claim')
  adj={d:set()for d in ds}
  for c in self.calls:adj[c['caller_DefID']].add(c['callee_DefID'])
  done=set();active=set()
  def walk(f):
   need(f not in active,'E_JAVA_SCOPE','recursive calls not admitted')
   if f in done:return
   active.add(f)
   for v in adj[f]:walk(v)
   active.remove(f);done.add(f)
  for f in ds:walk(f)
  types={r['role_id']:{'name':r['display_name'],'fields':{v['field_id']:{'name':v['name'],'type':v['type']}for v in r['fields']}}for r in self.roles.values()}
  packs=[]
  for u in units:
   owner=u['owner'];ids={f['DefID']for f in self.funcs.values()if f['symbol']['owner']==owner}
   if ids:packs.append({'id':self.packages[owner],'version':self.version,'exports':sorted(ids),'defs':{id:ds[id]for id in sorted(ids)}})
  wire={'schema':'bind-standard-bundle-v0.1','entry':{'package':self.packages[root[0]['symbol']['owner']],'version':self.version,'def':root[0]['DefID']},'packages':packs,'types':types,'role_scope':sorted(p['id']+'@'+p['version']+'::'+k for p in packs for k in p['defs'])}
  origin={'schema':'bind-java-record-project-origin-v1','foreign_namespace':self.ns,'source_dialect':'java21','source_abi':'jvm21','source_raw_sha256':h(raw),'source_manifest':manifest,'actual_javac':receipt,'units':units,'target_package_prefix':self.pkg,'owner_packages':self.packages,'entry_name':self.entry,'entry_descriptor':self.descriptor,'roles':list(self.roles.values()),'functions':list(self.funcs.values()),'calls':self.calls,'library_operations':self.library,'ordinary_compatibility_source_sha256':h(can(wire)),'scope':'closed multi-package immutable record/list values; exact cross-owner static calls; no arbitrary Java/JDK host or Android ABI'}

  if role_control:
   origin['role_control_scope']='standard-0.1-workbench-direct-role-control';origin['scope']=('closed multi-package immutable record/List.of values with proved indexed List for and exact enhanced-for, explicit role-control standard source; no arbitrary Java/JDK host or Android ABI' if any(f.get('indexed_ranges') for f in self.funcs.values()) else 'closed multi-package immutable record/List.of values with exact enhanced-for and mutable automatic scalar locals, explicit role-control standard source; no arbitrary Java/JDK host or Android ABI')
  def has_while(x):
   return (x.get('op')=='while' or any(has_while(v)for v in x.values())) if isinstance(x,dict) else any(has_while(v)for v in x)if isinstance(x,list)else False
  if role_control and (has_while(a) or not any(f.get('ranges')or f.get('indexed_ranges')for f in self.funcs.values())):
   origin['scope']='closed multi-package immutable record/List.of values with ordinary compound while/if and mutable automatic scalar locals, explicit role-control standard source; no arbitrary Java/JDK host or Android ABI'
  if any('conditional_return_shape'in f for f in self.funcs.values()):origin['scope']+='; exact final scalar lazy conditional return'
  return wire,origin
def emit(wire,origin):
 roles={r['role_id']:r for r in origin['roles']};defs={f['DefID']:f for f in origin['functions']}
 packages={p['id']:p for p in wire['packages']};expected={origin['owner_packages'][f['symbol']['owner']]for f in defs.values()}
 need(set(packages)==expected and len(packages)==len(wire['packages']),'E_JAVA_ID','exact prior owner package set')
 for p in packages.values():
  relevant={d for d,f in defs.items()if origin['owner_packages'][f['symbol']['owner']]==p['id']};need(set(p)=={'id','version','exports','defs'}and set(p['defs'])==relevant,'E_JAVA_ID','exact function identity set in original owner')
 need(wire['types']=={r['role_id']:{'name':r['display_name'],'fields':{f['field_id']:{'name':f['name'],'type':f['type']}for f in r['fields']}}for r in roles.values()},'E_JAVA_TYPE','exact record components; explicit new foreign mapping for type edits')
 def qualified(x):return '.'.join(ident(z)for z in x.replace('$','.').split('.'))
 def typename(t):
  if t=='i64':return 'long'
  if t=='bool':return 'boolean'
  if isinstance(t,dict)and set(t)=={'role'}and t['role']in roles:return qualified(roles[t['role']]['binary_name'])
  if isinstance(t,dict)and set(t)=={'list'}:return 'java.util.List<'+typename(t['list'])+'>'
  raise Refusal('E_JAVA_TYPE','unknown Java projection type')
 def expr(x,d,depth=0):
  need(depth<=80,'E_RESOURCE','bounded exact expression');op=x.get('op')
  def rec(z):return expr(z,d,depth+1)
  if op=='const':
   v=x['value'];need(type(v)is bool or type(v)is int and 0<=v<1<<63,'E_JAVA_SCOPE','exact nonnegative long/bool literal');return ('true'if v else'false')if type(v)is bool else str(v)+'L'
  if op=='ref':
   names={p['id']:p for p in d['ports']+d['locals']};need(x['id']in names,'E_JAVA_ID','exact local/port identity');p=names[x['id']];n=ident(p['name']);return '((long) '+n+')' if p.get('index_item')else n
  if op=='make_role':
   r=roles[x['role']];need(set(x['fields'])=={p['field_id']for p in r['fields']},'E_JAVA_TYPE','exact record components');return 'new '+qualified(r['binary_name'])+'('+', '.join(rec(x['fields'][f['field_id']])for f in r['fields'])+')'
  if op=='get_role':
   r=roles[x['role']];f=next(f for f in r['fields']if f['field_id']==x['field']);return '('+rec(x['value'])+').'+ident(f['name'])+'()'
  if op=='list':
   need(1<=len(x['items'])<=10,'E_JAVA_SCOPE','exact fixed arity List.of scope');return 'java.util.List.of('+', '.join(rec(v)for v in x['items'])+')'
  if op=='call':
   t=x['target'];f=defs[t if isinstance(t,str)else t['def']];owner=f['symbol']['owner'];pack=origin['owner_packages'][owner]
   need((isinstance(t,str)and owner==d['symbol']['owner'])or(isinstance(t,dict)and t=={'package':pack,'version':packages[pack]['version'],'def':f['DefID']}and owner!=d['symbol']['owner']),'E_JAVA_ID','exact original package owner coordinate')
   need([v['port']for v in x['args']]==[p['id']for p in f['ports']],'E_JAVA_ORDER','exact Java argument order');return qualified(owner)+'.'+ident(f['symbol']['name'])+'('+', '.join(rec(v['value'])for v in x['args'])+')'
  if op=='prim':
   n=x['name'];a=x['args']
   if n=='len':need(len(a)==1,'E_JAVA_SCOPE','exact List.size projection');return '((long) ('+rec(a[0])+').size())'
   need(len(a)==2,'E_JAVA_SCOPE','exact two-argument primitive')
   if n=='get':
    i=a[1]
    if i.get('op')=='ref':
     p=next((p for p in d['locals']if p['id']==i['id']and p.get('index_item')),None);need(p,'E_JAVA_SCOPE','exact proved indexed-for int local');idx=ident(p['name'])
    else:need(i.get('op')=='const'and type(i.get('value'))is int and 0<=i['value']<1<<31,'E_JAVA_SCOPE','exact nonnegative Java int index literal');idx=str(i['value'])
    return '('+rec(a[0])+').get('+idx+')'
   if n in ('lt','eq'):return '('+rec(a[0])+(' < 'if n=='lt'else' == ')+rec(a[1])+')'
   ops={'add':'addExact','sub':'subtractExact','mul':'multiplyExact'};need(n in ops,'E_JAVA_SCOPE','only checked Math operations');return 'java.lang.Math.'+ops[n]+'('+rec(a[0])+', '+rec(a[1])+')'
  raise Refusal('E_JAVA_SCOPE','unadmitted projection expression '+str(op))
 out={}
 for u in origin['units']:
  owner=u['owner'];lines=['// Derived from current Bind 0.1 canonical authority.']
  if u['package']:lines+=['package '+qualified(u['package'])+';']
  lines+=['public final class '+ident(u['class'])+' {']
  for r in origin['roles']:
   if r['binary_name'].rsplit('$',1)[0]==owner:
    lines+=['  public record '+ident(r['display_name'])+'('+', '.join(typename(v['type'])+' '+ident(v['name'])for v in r['fields'])+') {}']
  for d in origin['functions']:
   if d['symbol']['owner']!=owner:continue
   f=packages[origin['owner_packages'][owner]]['defs'][d['DefID']];need(f['params']=={p['id']:p['type']for p in d['ports']}and f['returns']==d['returns'],'E_JAVA_TYPE','exact original method signature')
   lines+=['  public static '+typename(d['returns'])+' '+ident(d['symbol']['name'])+'('+', '.join(typename(p['type'])+' '+ident(p['name'])for p in d['ports'])+') {']
   if origin.get('role_control_scope'):
    local={p['id']:p for p in d['locals']};ranges={z['snapshot']:z for z in d.get('ranges',[])};indexed={z['index']:z for z in d.get('indexed_ranges',[])}
    def block(sts,scope,depth=2):
     scope=set(scope);out=[];i=0;pre='  '*depth
     while i<len(sts):
      st=sts[i];i+=1;op=st.get('op')
      if op=='bind'and st['target']in indexed:
       z=indexed[st['target']];idx=z['index'];src=z['source'];p=local.get(idx);need(p and p.get('index_item')and st==B(idx,K(0))and i<len(sts),'E_JAVA_SCOPE','exact original indexed-for initialization')
       y=sts[i];i+=1;b=y.get('body',[]);need(y.get('op')=='activate'and y.get('mode')=='keep'and y.get('cond')==P('lt',R(idx),P('len',R(src)))and y.get('else')==[]and len(b)>=2 and b[-1]==B(idx,P('add',R(idx),K(1))),'E_JAVA_SCOPE','exact proved indexed-for condition and unit step; no edited mechanics')
       name=ident(p['name']);out.append(pre+'for (int '+name+' = 0; '+name+' < '+expr(R(src),d)+'.size(); '+name+'++) {');out+=block(b[:-1],scope|{idx},depth+1);out.append(pre+'}');continue
      if op=='bind'and st['target']in ranges:
       z=ranges[st['target']];sn=z['snapshot'];ix=z['index'];item=z['item'];t=z['type'];p=local.get(item);need(p and p.get('loop_item')and p['type']==t['list']and i+1<len(sts)and sts[i]==B(ix,K(0)),'E_JAVA_SCOPE','exact original enhanced-for list/item/index init')
       y=sts[i+1];i+=2;b=y.get('body',[])
       need(y.get('op')=='activate'and y.get('mode')=='keep'and y.get('cond')==P('lt',R(ix),P('len',R(sn)))and y.get('else')==[]and len(b)>=3 and b[0]==B(item,P('get',R(sn),R(ix)))and b[-1]==B(ix,P('add',R(ix),K(1))),'E_JAVA_SCOPE','exact original enhanced-for mechanics; no edited iterator projected')
       out.append(pre+'for ('+('final 'if p['loop_item_final']else'')+typename(p['type'])+' '+ident(p['name'])+' : '+expr(st['value'],d)+') {');out+=block(b[1:-1],scope|{item},depth+1);out.append(pre+'}');continue
      if op=='bind':
       p=local.get(st['target']);need(p and not p.get('loop_item')and not p.get('index_item'),'E_JAVA_ID','exact original local identity');v=expr(st['value'],d)
       if p['id']in scope:need(p.get('mutable')and p['type']in ('i64','bool'),'E_JAVA_SCOPE','only original mutable scalar rebind');out.append(pre+ident(p['name'])+' = '+v+';')
       else:out.append(pre+('final 'if p.get('source_final',not p.get('mutable'))else'')+typename(p['type'])+' '+ident(p['name'])+' = '+v+';');scope.add(p['id'])
      elif op=='end':out.append(pre+'return '+expr(st['value'],d)+';')
      elif op=='activate':
       need(st['mode'] in ('once','keep')and st['body'],'E_JAVA_SCOPE','exact ordinary compound if/while');need(st['mode']!='keep'or st['else']==[],'E_JAVA_SCOPE','while has no else');out.append(pre+('while'if st['mode']=='keep'else'if')+' ('+expr(st['cond'],d)+') {');out+=block(st['body'],scope,depth+1);out.append(pre+'}')
       if st['else']:out[-1]+=' else {';out+=block(st['else'],scope,depth+1);out.append(pre+'}')
      else:raise Refusal('E_JAVA_SCOPE','unsupported current role-control statement '+str(op))
     return out
    if 'conditional_return_shape'in d:
     need(f['body'],'E_JAVA_SCOPE','exact terminal conditional return')
     def conditional(st,shape,depth=0):
      need(depth<=12,'E_RESOURCE','bounded conditional depth')
      if shape is False:
       need(st.get('op')=='end'and set(st)=={'op','value'},'E_JAVA_SCOPE','exact terminal arm end')
       return expr(st['value'],d)
      need(isinstance(shape,list)and len(shape)==2 and set(st)=={'op','mode','cond','body','else'}and st['op']=='activate'and st['mode']=='once'and len(st['body'])==len(st['else'])==1,'E_JAVA_SCOPE','exact original lazy conditional shape')
      return '('+expr(st['cond'],d)+' ? '+conditional(st['body'][0],shape[0],depth+1)+' : '+conditional(st['else'][0],shape[1],depth+1)+')'
     lines+=block(f['body'][:-1],f['params'])+['    return '+conditional(f['body'][-1],d['conditional_return_shape'])+';','  }']
    else:
     lines+=block(f['body'],f['params'])+['  }']
   else:
    need(len(f['body'])==len(d['locals'])+1 and f['body'][-1]['op']=='end','E_JAVA_SCOPE','exact local identities then return')
    for p,st in zip(d['locals'],f['body'][:-1]):
     need(st.get('op')=='bind'and st['target']==p['id'],'E_JAVA_ID','exact local binding');lines+=['    final '+typename(p['type'])+' '+ident(p['name'])+' = '+expr(st['value'],d)+';']
    lines+=['    return '+expr(f['body'][-1]['value'],d)+';','  }']
  lines+=['}'];n=u['relative'];q=PurePosixPath(n);need(not q.is_absolute()and str(q)==n and all(re.fullmatch('[A-Za-z_][A-Za-z_0-9]*',v)for v in q.parts[:-1])and q.name==u['class']+'.java'and n not in out,'E_JAVA_SCOPE','safe original relative source member');out[n]=('\n'.join(lines)+'\n').encode()
 order=[row['path']for row in origin['source_manifest']['files']];need(set(order)==set(out)and len(order)==len(out),'E_JAVA_ID','exact original source closure');return {n:out[n]for n in order}
def derived_manifest(origin,files):return {'schema':'bind-java-source-set-v1','primary':origin['source_manifest']['primary'],'files':[{'path':n,'sha256':h(v)}for n,v in files.items()]}
def identity_contract(o):return {**{k:o[k]for k in ('units','target_package_prefix','owner_packages','roles','functions','entry_name','entry_descriptor')},**({'role_control_scope':o['role_control_scope']}if 'role_control_scope'in o else {})}
