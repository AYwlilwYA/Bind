"""Current Bind finite sum graph -> CPython readonly dataclass projection."""
from py_result_import import *
def identity(o):
 return {'definitions':{x['definition_id']:x for x in o['definitions']},'sums':o['sums'],'entry':o['entry'],'prefix':o['prefix'],'version':o['version']}
def emit(w,o):
 need(w['types']=={}and w['role_scope']==[],'ordinary exact finite sum source',code='E_PROJECTION')
 meta={x['definition_id']:x for x in o['definitions']};defs={}
 for p in w['packages']:
  need(set(p)=={'id','version','defs','exports'}and p['version']==o['version'],'exact original package scope',code='E_PROJECTION')
  for n,d in p['defs'].items():
   q=p['id']+'@'+p['version']+'::'+n;f=meta.get(q);need(f and q not in defs and f['exported']==(n in p['exports'])and set(d)=={'params','returns','body'}and d['params']=={z['name']:z['type']for z in f['params']}and d['returns']==f['returns'],'exact original definition signature/exposure',code='E_PROJECTION');defs[q]=d
 need(set(meta)==set(defs),'exact original definitions',code='E_PROJECTION')
 em,en=o['entry'].split('.');need(w['entry']=={'package':o['prefix']+'.'+em,'version':o['version'],'def':en},'exact original root',code='E_PROJECTION')
 classes={(v['module'],v['name']):v for s in o['sums']for v in s['variants']};tags={v['tag']:v for v in classes.values()};mods=sorted({x['module']for x in meta.values()}|{s['module']for s in o['sums']}|{c[0]for c in classes})
 out={}
 for mod in mods:
  funs=[(k,f)for k,f in meta.items()if f['module']==mod]
  used={f['name']for _,f in funs}|{n for _,f in funs for n in [*f['local_types'],*[p['name']for p in f['params']],*[c for p in f['patterns']for v in p['variants']for c in v['captures']]]}|{v['name']for v in classes.values()if v['module']==mod}|{s['name']for s in o['sums']if s['module']==mod}|{'bool','str'}
  used.update(c['item_name'] for _,f in funs for c in f.get('list_comprehensions',[]))
  imports={};body=[]
  def imp(m,n):
   if m==mod:return ident0(n)
   key=(m,n)
   if key not in imports:
    k='_bindImport'+str(len(imports)+1)
    while k in used:k+='_'
    used.add(k);imports[key]=k
   return imports[key]
  sdk=lambda n:imp('bind_checked_py',n)
  def ty(t):
   if t=='i64':return sdk('i64')
   if t=='bool':return 'bool'
   if t=='text':return 'str'
   if dict_item(t)is not None:return 'dict[str, '+ty(dict_item(t))+']'
   if isinstance(t,dict)and set(t)=={'list'} and t['list'] in ('i64','bool'):return 'list['+ty(t['list'])+']'
   q=[s for s in o['sums']if s['type']==t];need(len(q)==1,'exact declared original union type',code='E_PROJECTION');return imp(q[0]['module'],q[0]['name'])
  for (m,n),v in classes.items():
   if m!=mod:continue
   body.append('@'+imp('dataclasses','dataclass')+'(frozen=True, slots=True)\nclass '+ident0(n)+':\n'+'\n'.join('    '+f['name']+': '+ty(f['type'])+(' = '+repr(f['default'])if 'default'in f else '')for f in v['fields']))
  for s in o['sums']:
   if s['module']==mod:body.append(ident0(s['name'])+' = '+' | '.join(imp(v['module'],v['name'])for v in s['variants']))
  for q,f in funs:
   d=defs[q];types={**d['params'],**f['local_types']};comp_alias={};while_index=0;parallel_index=0;parallel_layout=f.get('parallel_assignments',[]);parallel_hidden={t for m in parallel_layout for t in m['snapshots']};while_layout=f.get('while_loops',[]);patterns={v['id']:v for p in f['patterns']for v in p['variants']}
   if parallel_hidden:
    def count_refs(q):
     if isinstance(q,dict):
      if q.get('op')=='ref' and q.get('id') in parallel_hidden:counts[q['id']]+=1
      for z in q.values():count_refs(z)
     elif isinstance(q,list):
      for z in q:count_refs(z)
    counts={z:0 for z in parallel_hidden};count_refs(d['body'])
    need(len(parallel_hidden)==sum(len(m['snapshots'])for m in parallel_layout) and all(v==1 for v in counts.values()),'exact one reference per hidden simultaneous snapshot; no escape',code='E_PROJECTION')
   conditional_paths=f.get('conditional_return_paths',[]);conditional_nodes=set();conditional_used=set()
   for path in conditional_paths:
    node=d['body']
    try:
     for part in path:node=node[part]
    except (KeyError,IndexError,TypeError):raise Refusal('E_PROJECTION','original conditional return occurrence missing')
    need(isinstance(node,dict)and set(node)=={'op','mode','cond','body','else'}and node['op']=='activate'and node['mode']=='once'and all(isinstance(node[k],list) and len(node[k])==1 and node[k][0].get('op')=='end'and set(node[k][0])=={'op','value'}for k in ('body','else')) and id(node)not in conditional_nodes,'exact original terminal conditional return shape',code='E_PROJECTION')
    conditional_nodes.add(id(node))
   assignment_nodes={};assignment_used=set()
   for m in f.get('conditional_assignment_paths',[]):
    need(isinstance(m,dict)and set(m)=={'path','target','initial'}and isinstance(m['path'],list)and m['path'] and all(type(k)is str or type(k)is int and k>=0 for k in m['path'])and type(m['initial'])is bool and isinstance(m['target'],str)and m['target'] in f['local_types']and types[m['target']]in ('i64','bool'),'exact original conditional assignment provenance',code='E_PROJECTION')
    node=d['body']
    try:
     for part in m['path']:node=node[part]
    except (KeyError,IndexError,TypeError):raise Refusal('E_PROJECTION','original conditional assignment occurrence missing')
    k=m['target']
    need(isinstance(node,dict)and set(node)=={'op','mode','cond','body','else'}and node['op']=='activate'and node['mode']=='once'and all(isinstance(node[a],list)and len(node[a])==1 and isinstance(node[a][0],dict)and set(node[a][0])=={'op','target','value'}and node[a][0]['op']=='bind'and node[a][0]['target']==k for a in ('body','else'))and id(node)not in conditional_nodes and id(node)not in assignment_nodes,'exact original lazy conditional local shape and target',code='E_PROJECTION')
    assignment_nodes[id(node)]=m
   def target(x):
    if isinstance(x,str):z=q.split('::')[0]+'::'+x
    else:
     need(isinstance(x,dict)and set(x)=={'package','version','def'},'exact original static function target',code='E_PROJECTION');z=x['package']+'@'+x['version']+'::'+x['def']
    need(z in meta,'exact original static definition identity',code='E_PROJECTION');return z
   def infer(x,expected=None):
    op=x.get('op')
    if op=='ref':
     if x['id']in patterns:return tags[patterns[x['id']]['tag']]['payload']
     need(x['id']in types,'original local type',code='E_PROJECTION');return types[x['id']]
    if op=='const':
     v=x['value'];need(type(v)in (int,bool,str),'exact scalar value',code='E_PROJECTION');return 'bool'if type(v)is bool else 'i64'if type(v)is int else 'text'
    if op=='list':
     if isinstance(expected,dict)and set(expected)=={'list'}:return expected
     need(x['items'],'typed list context required',code='E_PROJECTION');t=infer(x['items'][0]);need(t in ('i64','bool')and all(infer(v)==t for v in x['items']),'homogeneous list items',code='E_PROJECTION');return {'list':t}
    if op=='variant':return x['type']
    if op=='call':return defs[target(x['target'])]['returns']
    if op=='prim':
     n=x['name'];a=x['args']
     if n in ('add','sub','mul','div','mod'):return 'i64'
     if n in ('eq','ne','lt','le','gt','ge','not','and','or','has'):return 'bool'
     if n=='len':return 'i64'
     if n=='get':
      t=infer(a[0]);
      if isinstance(t,dict)and set(t)=={'list'}:return t['list']
      if isinstance(t,dict)and set(t)=={'map'}:return t['map']
      need(isinstance(t,dict)and 'record'in t and a[1].get('op')=='const'and a[1]['value']in t['record'],'exact original payload field',code='E_PROJECTION');return t['record'][a[1]['value']]
    raise Refusal('E_PROJECTION','unsupported current graph expression '+str(op))
   def expr(x,expected=None):
    t=infer(x,expected);need(expected is None or t==expected,'exact original expression type',code='E_PROJECTION');op=x['op']
    if op=='ref':
     need(x['id']not in patterns,'no direct payload binder escape',code='E_PROJECTION');return ident0(comp_alias.get(x['id'],x['id']))
    if op=='const':
     v=x['value'];return repr(v)
    if op=='list':return '['+', '.join(expr(v,t['list'])for v in x['items'])+']'
    if op=='variant':
     z=tags.get(x['case']);need(z and x['type']==t and x['value'].get('op')=='record'and set(x['value']['fields'])=={v['name']for v in z['fields']}and any(s['type']==t and any(v['tag']==z['tag']for v in s['variants'])for s in o['sums']),'exact original constructor tag/payload',code='E_PROJECTION')
     return imp(z['module'],z['name'])+'('+', '.join(expr(x['value']['fields'][v['name']],v['type'])for v in z['fields'])+')'
    if op=='call':
     z=target(x['target']);g=meta[z];a=x['args'];pt={p['name']:p['type']for p in g['params']};order=[v['port']for v in a];need(len(order)==len(pt)and set(order)==set(pt),'exact complete original declared arguments',code='E_PROJECTION');positional=order==list(pt)and not any(p.get('keyword_only')for p in g['params']);return imp(g['module'],g['name'])+'('+', '.join((''if positional else v['port']+'=')+expr(v['value'],pt[v['port']])for v in a)+')'
    n=x['name'];a=x['args']
    def dict_selector(x,field):
     need(x.get('op')=='prim'and x.get('name')=='get'and len(x.get('args',[]))==2 and x['args'][1]==const(field)and dict_item(infer(x['args'][0]))is not None,'exact ordered dictionary '+field+' projection',code='E_PROJECTION');return x['args'][0]
    if n=='len':
     need(len(a)==1,'exact collection length',code='E_PROJECTION');t0=infer(a[0])
     if isinstance(t0,dict)and set(t0)=={'map'}:return 'len('+expr(dict_selector(a[0],'data'))+')'
     need(isinstance(t0,dict)and set(t0)=={'list'},'exact list length',code='E_PROJECTION');return 'len('+expr(a[0])+')'
    if n=='has':
     need(len(a)==2 and a[1].get('op')in ('ref','const'),'inert membership key evaluation only',code='E_PROJECTION');v=dict_selector(a[0],'data');need(v.get('op')=='ref','inert membership dictionary reference only',code='E_PROJECTION');return '('+expr(a[1],'text')+' in '+expr(v)+')'
    if n=='get':
     t0=infer(a[0]);
     if isinstance(t0,dict)and set(t0)=={'map'}:return expr(dict_selector(a[0],'data'))+'['+expr(a[1],'text')+']'
     if isinstance(t0,dict)and set(t0)=={'list'}:
      norm=raw_list_index(x)
      if norm is not None:
       xs,i=norm;need(xs.get('op')=='ref' and i.get('op')=='ref','exact inert Python raw list index projection',code='E_PROJECTION')
       return expr(xs)+'['+expr(i,'i64')+']'
      return sdk('bind_get')+'('+expr(a[0])+', '+expr(a[1],'i64')+')'
     need(a[0].get('op')=='ref'and a[0]['id']in patterns and a[1].get('op')=='const','exact original pattern capture',code='E_PROJECTION');p=patterns[a[0]['id']];z=tags[p['tag']];i=next((i for i,v in enumerate(z['fields'])if v['name']==a[1]['value']),None);need(i is not None,'exact original payload capture',code='E_PROJECTION');return ident0(p['captures'][i])
    if n in ('add','sub','mul','div','mod'):return sdk('bind_'+n)+'('+', '.join(expr(v,'i64')for v in a)+')'
    if n=='not':
     if len(a)==1 and a[0].get('op')=='prim'and a[0].get('name')=='has':
      h=a[0]['args'];need(len(h)==2 and h[1].get('op')in ('ref','const'),'inert negative membership',code='E_PROJECTION');v=dict_selector(h[0],'data');need(v.get('op')=='ref','inert membership dictionary',code='E_PROJECTION');return '('+expr(h[1],'text')+' not in '+expr(v)+')'
     return '(not '+expr(a[0],'bool')+')'
    ops={'and':'and','or':'or','eq':'==','ne':'!=','lt':'<','le':'<=','gt':'>','ge':'>='}
    need(n in ops and len(a)==2,'exact supported logical or compare primitive',code='E_PROJECTION');return '('+expr(a[0])+' '+ops[n]+' '+expr(a[1])+')'
   def extract_loop(xs,i,q,capture,cond,step):
    ctx=q.get('exit_control')
    flag=None;advance=False
    if ctx is not None:
     need(type(ctx)is dict and set(ctx)=={'advance_before_body','normal_flag'}and type(ctx['advance_before_body'])is bool,
          'exact original structured loop exit metadata',code='E_PROJECTION')
     flag=ctx['normal_flag'];advance=ctx['advance_before_body']
     need(advance or flag is not None,'nonempty structured loop exit metadata',code='E_PROJECTION')
     if flag is not None:
      need(types.get(flag)=='bool' and i<len(xs) and xs[i]==bind(flag,const(True)),
           'exact loop normal-completion flag initialization',code='E_PROJECTION');i+=1
    need(i<len(xs),'exact current keep position',code='E_PROJECTION');y=xs[i];i+=1
    b=y.get('body',[]);n=len(capture)
    need(y.get('op')=='activate' and y.get('mode')=='keep' and y.get('cond')==cond and y.get('else')==[]
         and len(b)>=n+2 and b[:n]==capture,'exact loop capture and condition',code='E_PROJECTION')
    if advance:
     need(b[n]==step,'exact advance-before-body step',code='E_PROJECTION');user=b[n+1:]
    else:
     need(b[-1]==step,'exact original loop tail step',code='E_PROJECTION');user=b[n:-1]
    otherwise=None
    if flag is not None:
     need(i<len(xs),'exact loop else guard position',code='E_PROJECTION');z=xs[i];i+=1
     need(z.get('op')=='activate' and z.get('mode')=='once' and z.get('cond')==ref(flag) and z.get('else')==[] and z.get('body'),
          'exact normal-completion else guard',code='E_PROJECTION');otherwise=z['body']
    return user,otherwise,i,ctx
   def stmts(xs,scope,indent=1,exit_context=None):
    nonlocal while_index,parallel_index
    out=[];scope=set(scope);s='    '*indent
    i=0;compmap={v['snapshot']:v for v in f.get('list_comprehensions',[])};indexmap={v['list']:v for v in f.get('raw_list_indexes',[])};loopmap={v['snapshot']:v for v in f.get('loops',[])};rangemap={v['cursor']:v for v in f.get('range_loops',[])};dictmap={(v['pairs'][0][0]if v['pairs']else v['map']):v for v in f.get('dict_literals',[])}
    while i<len(xs):
     x=xs[i];i+=1;op=x.get('op')
     if op=='bind'and x['target'] in parallel_hidden:
      need(parallel_index<len(parallel_layout),'exact original simultaneous assignment occurrence',code='E_PROJECTION')
      m=parallel_layout[parallel_index];parallel_index+=1;ts=m['targets'];ss=m['snapshots'];n=len(ts)
      need(set(m)=={'targets','snapshots'}and 2<=n<=4 and len(ss)==n and len(set(ts+ss))==2*n and all(t in scope and types.get(t)in ('i64','bool') and types.get(t)==types.get(z)for t,z in zip(ts,ss)),'exact original simultaneous assignment local scope/types',code='E_PROJECTION')
      chunk=xs[i-1:i-1+2*n];need(len(chunk)==2*n and all(v.get('op')=='bind' and v.get('target')==z and set(v)=={'op','target','value'}for v,z in zip(chunk[:n],ss)) and chunk[n:]==[bind(t,ref(z))for t,z in zip(ts,ss)],'exact ordered snapshots and simultaneous publication',code='E_PROJECTION')
      rhs=[expr(v['value'],types[t])for v,t in zip(chunk[:n],ts)]
      out.append(s+', '.join(ident0(t)for t in ts)+' = '+', '.join(rhs));i+=2*n-1;continue
     if op=='bind'and x['target'] in compmap:
      m=compmap[x['target']];snap=m['snapshot'];idx=m['index'];res=m['result'];item=m['item'];name=ident0(m['item_name']);vt=m['input_type'];rt=m['result_type']
      # Snapshot in the outer lexical scope; exact graph scaffold must
      # persist for a valid source projection. Source expressions may change.
      v=expr(x['value'],vt)
      need(i+3<len(xs) and xs[i]==bind(idx,const(0)) and xs[i+1]==bind(res,{'op':'list','items':[]}),'exact comprehension index and empty result initialization',code='E_PROJECTION')
      y=xs[i+2];b=y.get('body',[]);need(y.get('op')=='activate' and y.get('mode')=='keep' and y.get('cond')==prim('lt',ref(idx),prim('len',ref(snap))) and y.get('else')==[] and len(b)==3 and b[0]==bind(item,prim('get',ref(snap),ref(idx))) and b[-1]==bind(idx,prim('add',ref(idx),const(1))),'exact current comprehension traversal mechanics',code='E_PROJECTION')
      i+=3;ys=[b[1]];filters=[];need(item not in comp_alias,'no nested comprehension alias',code='E_PROJECTION');comp_alias[item]=name
      try:
       for _ in range(m['filters']):
        need(len(ys)==1 and ys[0].get('op')=='activate' and ys[0].get('mode')=='once' and ys[0].get('else')==[],'exact ordered lazy filter scaffold',code='E_PROJECTION');a=ys[0];filters.append(expr(a['cond'],'bool'));ys=a['body']
       need(len(ys)==1 and ys[0].get('op')=='bind' and ys[0].get('target')==res,'exact comprehension result update',code='E_PROJECTION')
       a=ys[0]['value'];need(a.get('op')=='prim' and a.get('name')=='append' and len(a.get('args',[]))==2 and a['args'][0]==ref(res),'exact comprehension append, no changed hidden state',code='E_PROJECTION')
       elt=expr(a['args'][1],rt['list'])
      finally:comp_alias.pop(item,None)
      text='['+elt+' for '+name+' in '+v+''.join(' if '+c for c in filters)+']'
      z=xs[i];i+=1;need(z.get('value')==ref(res),'exact comprehension value consumption',code='E_PROJECTION')
      if z.get('op')=='bind':
       k=z['target'];need(k in f['local_types'] and types[k]==rt,'exact typed comprehension local',code='E_PROJECTION');out.append(s+k+(' = 'if k in scope else ': '+ty(types[k])+' = ')+text);scope.add(k)
      else:
       need(z.get('op')=='end' and d['returns']==rt,'exact typed comprehension return',code='E_PROJECTION');out.append(s+'return '+text)
      continue
     if op=='bind'and x['target'] in indexmap:
      m=indexmap[x['target']];a=m['list'];b=m['index'];vt=m['type'];need(i+1<len(xs) and xs[i].get('op')=='bind'and xs[i].get('target')==b,'exact ordered one-time list/index evaluation',code='E_PROJECTION')
      v=expr(x['value'],vt)+'['+expr(xs[i]['value'],'i64')+']';i+=1;y=xs[i];i+=1
      need(y.get('value')==raw_list_get(ref(a),ref(b)),'exact prior negative index normalization, not arbitrary edited mechanics',code='E_PROJECTION')
      if y.get('op')=='bind':
       k=y['target'];need(k in f['local_types']and types[k]==vt['list'],'exact raw indexed local type',code='E_PROJECTION');out.append(s+k+(' = 'if k in scope else ': '+ty(types[k])+' = ')+v);scope.add(k)
      else:
       need(y.get('op')=='end'and d['returns']==vt['list'],'exact raw indexed return type',code='E_PROJECTION');out.append(s+'return '+v)
      continue
     if op=='bind'and x['target'] in dictmap:
      m=dictmap[x['target']];mi=m['map'];li=m['order'];vt=dict_item(m['type']);pairs=m['pairs'];i-=1;args=[]
      for ki,vi in pairs:
       need(i+1<len(xs) and xs[i].get('op')=='bind'and xs[i].get('target')==ki and xs[i+1].get('op')=='bind'and xs[i+1].get('target')==vi,'exact ordered dictionary pair evaluation',code='E_PROJECTION')
       args.append(expr(xs[i]['value'],'text')+': '+expr(xs[i+1]['value'],vt));i+=2
      need(xs[i:i+2]==[bind(mi,dict_empty(vt)),bind(li,{'op':'list','items':[]})],'exact ordered dictionary empty construction',code='E_PROJECTION');i+=2
      for ki,vi in pairs:
       need(xs[i:i+2]==dict_put(mi,li,ki,vi),'exact ordered dictionary duplicate/first insertion machinery',code='E_PROJECTION');i+=2
      need(i<len(xs),'exact dictionary result consumption',code='E_PROJECTION');y=xs[i];i+=1;need(y.get('value')==dict_value(mi,li),'exact ordered dictionary product value',code='E_PROJECTION');v='{'+', '.join(args)+'}'
      if y.get('op')=='bind':
       k=y['target'];need(k in f['local_types'] and types[k]==m['type'],'exact dictionary local type',code='E_PROJECTION');out.append(s+k+(' = 'if k in scope else ': '+ty(types[k])+' = ')+v);scope.add(k)
      else:
       need(y.get('op')=='end'and d['returns']==m['type'],'exact dictionary return type',code='E_PROJECTION');out.append(s+'return '+v)
      continue
     if op=='bind' and x['target'] in rangemap:
      q=rangemap[x['target']];cursor=q['cursor'];limit=q['limit'];item=q['item'];arity=q['arity'];step=q['step']
      need(set(q) in ({'cursor','limit','item','arity','step'},{'cursor','limit','item','arity','step','exit_control'})and arity in (1,2,3)and step in (-1,1)and (arity==3 or step==1)and len({cursor,limit,item})==3 and all(types.get(k)=='i64'for k in (cursor,limit,item)) and i+1<len(xs) and xs[i].get('op')=='bind' and xs[i].get('target')==limit,'exact original range bounds and identity',code='E_PROJECTION')
      a=x['value'];z=xs[i]['value'];i+=1
      cond=prim('lt'if step==1 else'gt',ref(cursor),ref(limit))
      user,otherwise,i,ctx=extract_loop(xs,i,q,[bind(item,ref(cursor))],cond,bind(cursor,prim('add',ref(cursor),const(step))))
      if arity==1:
       need(a==const(0),'exact inert default range start',code='E_PROJECTION');args=expr(z,'i64')
      else:args=expr(a,'i64')+', '+expr(z,'i64')+(', '+str(step)if arity==3 else '')
      out.append(s+'for '+ident0(item)+' in range('+args+'):');out+=stmts(user,scope|{item},indent+1,ctx)
      if otherwise is not None:out.append(s+'else:');out+=stmts(otherwise,scope,indent+1)
      continue
     if op=='bind' and x['target'] in loopmap:
      q=loopmap[x['target']];snap=q['snapshot'];idx=q['index'];item=q['item'];vt=q['type']
      if 'zip_snapshot'in q:
       other=q['zip_snapshot'];paired=q['zip_item'];wt=q['zip_type']
       need(isinstance(vt,dict)and set(vt)=={'list'}and isinstance(wt,dict)and set(wt)=={'list'}and types.get(snap)==vt and types.get(other)==wt and types.get(idx)=='i64'and types.get(item)==vt['list']and types.get(paired)==wt['list']and len({snap,other,idx,item,paired})==5 and i+2<len(xs) and xs[i].get('op')=='bind'and xs[i].get('target')==other and xs[i+1]==bind(idx,const(0)),'exact ordered two-list zip snapshots and index initialization',code='E_PROJECTION')
       left=expr(x['value'],vt);right=expr(xs[i]['value'],wt);y=xs[i+2];i+=3;b=y.get('body',[]);cond=prim('and',prim('lt',ref(idx),prim('len',ref(snap))),prim('lt',ref(idx),prim('len',ref(other))))
       need(y.get('op')=='activate'and y.get('mode')=='keep'and y.get('cond')==cond and y.get('else')==[]and len(b)>=4 and b[0]==bind(item,prim('get',ref(snap),ref(idx)))and b[1]==bind(paired,prim('get',ref(other),ref(idx)))and b[-1]==bind(idx,prim('add',ref(idx),const(1))),'exact shortest-list zip traversal and ordered item binding; edited machinery not silently projected',code='E_PROJECTION')
       out.append(s+'for '+ident0(item)+', '+ident0(paired)+' in zip('+left+', '+right+'):');out+=stmts(b[2:-1],scope|{item,paired},indent+1);continue
      if 'dictionary_view'in q:
       view=q['dictionary_view'];key=q['key'];t=dict_item(vt)
       need(view in ('items','values')and t in ('i64','bool')and types.get(key)=='text'and types.get(item)==t and i+1<len(xs) and xs[i]==bind(idx,const(0)),'exact dictionary view identity and index initialization',code='E_PROJECTION')
       y=xs[i+1];i+=2;b=y.get('body',[]);order=dict_order(ref(snap));data=dict_data(ref(snap))
       need(y.get('op')=='activate'and y.get('mode')=='keep'and y.get('cond')==prim('lt',ref(idx),prim('len',order))and y.get('else')==[]and len(b)>=4 and b[0]==bind(key,prim('get',order,ref(idx)))and b[1]==bind(item,prim('get',data,ref(key)))and b[-1]==bind(idx,prim('add',ref(idx),const(1))),'exact captured dictionary order and paired value traversal; edited mechanics not silently projected',code='E_PROJECTION')
       source=expr(x['value'],vt);target=ident0(key)+', '+ident0(item) if view=='items'else ident0(item)
       out.append(s+'for '+target+' in ('+source+').'+view+'():');out+=stmts(b[2:-1],scope|({key,item}if view=='items'else {item}),indent+1);continue
      need(i+1<len(xs) and xs[i]==bind(idx,const(0)),'exact canonical for index init',code='E_PROJECTION');i+=1
      user,otherwise,i,ctx=extract_loop(xs,i,q,[bind(item,prim('get',ref(snap),ref(idx)))],
                                        prim('lt',ref(idx),prim('len',ref(snap))),bind(idx,prim('add',ref(idx),const(1))))
      if 'dictionary_type'in q:
       need(ctx is None,'no dictionary loop exit projection',code='E_PROJECTION')
       z=x['value'];need(z.get('op')=='prim'and z.get('name')=='get'and len(z.get('args',[]))==2 and z['args'][1]==const('order')and dict_item(q['dictionary_type'])is not None,'exact dictionary iteration order projection',code='E_PROJECTION');source=expr(z['args'][0],q['dictionary_type'])
      else:source=expr(x['value'],vt)
      out.append(s+'for '+ident0(item)+' in '+source+':');out+=stmts(user,scope|{item},indent+1,ctx)
      if otherwise is not None:out.append(s+'else:');out+=stmts(otherwise,scope,indent+1)
      continue
     if (op=='activate'and x.get('mode')=='keep') or (op=='bind'and while_index<len(while_layout)
               and while_layout[while_index].get('normal_flag') is not None and x.get('target')==while_layout[while_index]['normal_flag']):
      need(while_index<len(while_layout),'exact original ordinary while occurrence',code='E_PROJECTION')
      meta=while_layout[while_index];while_index+=1
      need(set(meta)=={'normal_flag'},'exact original while metadata',code='E_PROJECTION');flag=meta['normal_flag']
      if flag is not None:
       need(types.get(flag)=='bool'and x==bind(flag,const(True))and i<len(xs),'exact while normal flag initialization',code='E_PROJECTION')
       x=xs[i];i+=1
      need(x.get('op')=='activate'and x.get('mode')=='keep'and x.get('else')==[]and x.get('body'),'exact ordinary while keep',code='E_PROJECTION')
      out.append(s+'while '+expr(x['cond'],'bool')+':')
      out+=stmts(x['body'],scope,indent+1,{'direct_while':True,'normal_flag':flag})
      if flag is not None:
       need(i<len(xs),'exact while else guard position',code='E_PROJECTION');z=xs[i];i+=1
       need(z.get('op')=='activate'and z.get('mode')=='once'and z.get('cond')==ref(flag)and z.get('else')==[]and z.get('body'),
            'exact while normal-completion guard',code='E_PROJECTION')
       out.append(s+'else:');out+=stmts(z['body'],scope,indent+1)
      continue
     if exit_context is not None and exit_context['normal_flag'] is not None and x==bind(exit_context['normal_flag'],const(False)):
      need((exit_context.get('advance_before_body')or exit_context.get('direct_while')) and i<len(xs) and xs[i]=={'op':'break'},
           'exact nearest break flag update immediately before break',code='E_PROJECTION')
      i+=1;out.append(s+'break');continue
     if op in ('break','continue'):
      need(exit_context is not None and (exit_context.get('advance_before_body')or exit_context.get('direct_while')) and x=={'op':op}
           and (op=='continue' or exit_context['normal_flag'] is None),'exact nearest loop exit, no missing break flag',code='E_PROJECTION')
      out.append(s+op);continue
     if op=='bind':
      k=x['target'];need(k in f['local_types'],'exact original local binding',code='E_PROJECTION');v=expr(x['value'],types[k]);out.append(s+k+(' = 'if k in scope else ': '+ty(types[k])+' = ')+v);scope.add(k)
     elif op=='end':need(set(x)=={'op','value'},'ordinary explicit return',code='E_PROJECTION');out.append(s+'return '+expr(x['value'],d['returns']))
     elif op=='activate' and id(x)in assignment_nodes:
      m=assignment_nodes[id(x)];k=m['target'];need(id(x)not in assignment_used and ((k not in scope)==m['initial']),'exact one original conditional init/rebind and lexical scope',code='E_PROJECTION')
      assignment_used.add(id(x));text='('+expr(x['body'][0]['value'],types[k])+' if '+expr(x['cond'],'bool')+' else '+expr(x['else'][0]['value'],types[k])+')'
      out.append(s+ident0(k)+(': '+ty(types[k])+' = 'if m['initial']else' = ')+text);scope.add(k)
     elif op=='activate' and id(x)in conditional_nodes:
      need(id(x)not in conditional_used,'exact single terminal conditional occurrence',code='E_PROJECTION');conditional_used.add(id(x))
      out.append(s+'return ('+expr(x['body'][0]['value'],d['returns'])+' if '+expr(x['cond'],'bool')+' else '+expr(x['else'][0]['value'],d['returns'])+')')
     elif op=='activate':
      need(x['mode']=='once'and x['body'],'ordinary conditional only',code='E_PROJECTION');out.append(s+'if '+expr(x['cond'],'bool')+':');out+=stmts(x['body'],scope,indent+1,exit_context)
      if x['else']:out.append(s+'else:');out+=stmts(x['else'],scope,indent+1,exit_context)
     elif op=='match':
      need(x['value'].get('op')=='ref','exact original match selector',code='E_PROJECTION');sel=x['value']['id'];ps=[p for p in f['patterns']if p['selector']==sel and {v['tag']for v in p['variants']}==set(x['cases'])];need(len(ps)==1,'exact original exhaustive variant cases',code='E_PROJECTION')
      out.append(s+'match '+ident0(sel)+':')
      for p in ps[0]['variants']:
       b=x['cases'][p['tag']];need(b.get('bind')==p['id']and b['body']and b['body'][-1]['op']=='end','exact original pattern and explicit return arm',code='E_PROJECTION');out.append(s+'    case '+imp(p['class_module'],p['class'])+'('+', '.join(ident0(v)for v in p['captures'])+'):');out+=stmts(b['body'],scope,indent+2)
     else:raise Refusal('E_PROJECTION','unsupported current statement '+str(op))
    return out
   sigparts=[];kwonly=False
   for v in f['params']:
    if v.get('keyword_only')and not kwonly:sigparts.append('*');kwonly=True
    sigparts.append(v['name']+': '+ty(v['type'])+(' = '+repr(v['default'])if 'default'in v else ''))
   args=', '.join(sigparts);sig='def '+f['name']+'('+args+') -> '+ty(f['returns'])+':';body.append(('@'+sdk('bind_signature')+'\n'if f['decorated']else '')+sig+'\n'+'\n'.join(stmts(d['body'],d['params'])));need(while_index==len(while_layout),'complete original while occurrence coverage',code='E_PROJECTION');need(parallel_index==len(parallel_layout),'complete original simultaneous assignment occurrence coverage',code='E_PROJECTION');need(conditional_nodes==conditional_used,'complete original terminal conditional occurrence coverage',code='E_PROJECTION');need(set(assignment_nodes)==assignment_used,'complete original conditional assignment occurrence coverage',code='E_PROJECTION')
  lines=['from '+m+' import '+n+' as '+a for (m,n),a in sorted(imports.items())];out[mod+'.py']=('\n'.join(lines)+'\n\n'+'\n\n'.join(body)+'\n').encode()
 return out
