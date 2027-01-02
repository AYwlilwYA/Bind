"""Research-only typed CFG reconstruction of authenticated generated C value-list functions.
No old graph input. Uses actual compiler record types and restricted generated checked helpers.
"""
import sys,pathlib,json,re,hashlib,gzip,subprocess,os,tempfile
P=pathlib.Path; CAN=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
H=lambda x:hashlib.sha256(x).hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
def sec(raw,n):return next(x for x in re.split(r'(?m)(?=^;; Function )',raw) if re.match(r';; Function '+re.escape(n)+r'\s*\(',x))
def nodes(raw):return {int(m[1]):(m[2],m[3])for m in re.finditer(r'(?m)^@(\d+)\s+(\w+)\s+([^\n]*(?:\n[ \t]+[^\n]*)*)',raw)}
def attr(n,k):
 m=re.search(r'(?<!\w)'+re.escape(k)+r'\s*:\s*(\S+)',n[1]);return m[1]if m else None
def ed(n,k):return int(attr(n,k)[1:])
def ident(n):
 m=re.search(r'\bstrg:\s+(.*?)\s+lngt:',n[1]);return m[1]if m else None
SC={'int64_t':(64,True),'uint64_t':(64,False),'uint32_t':(32,False),'uint8_t':(8,False),'int':(32,True),'unsigned int':(32,False),'long unsigned int':(64,False),'long int':(64,True),'unsigned char':(8,False),'signed char':(8,True),'_Bool':'bool','bool':'bool'}
def fields_in_ast(raw):
 ns=nodes(raw);rec={};cap={}
 named={}
 for i,n in ns.items():
  if n[0]=='record_type'and attr(n,'name'):
   q=ns[ed(n,'name')]
   if q[0]=='type_decl':
    name=ident(ns[ed(q,'name')]);u=ed(n,'unql')if attr(n,'unql')else i
    if name and name.startswith('bm_t_'):named[u]=name;named[i]=name
 def ty(i):
  n=ns[i]
  if n[0]=='integer_type':
   w=int(attr(n,'prec'));s=attr(n,'sign');need(w in(8,32,64)and s in('signed','unsigned'),'unsupported actual scalar field');return (w,s=='signed')
  if n[0]=='boolean_type':return 'bool'
  if n[0]=='record_type':
   u=ed(n,'unql')if attr(n,'unql')else i;need(i in named or u in named,'unknown actual record');return named.get(i,named.get(u))
  if n[0]=='array_type':
   el=ty(ed(n,'elts'));dom=ns[ed(n,'domn')];lo=int(attr(ns[ed(dom,'min')],'int'));hi=int(attr(ns[ed(dom,'max')],'int'));need(lo==0 and hi+1 in(8,1024),'unsupported actual fixed array capacity')
   return ('array',el,hi+1)
  raise ValueError('unsupported actual field type '+n[0])
 for i,n in ns.items():
  if n[0]!='record_type'or i not in named:continue
  u=ed(n,'unql')if attr(n,'unql')else i;name=named[i]
  fields=[]
  for j,f in ns.items():
   if f[0]=='field_decl'and attr(f,'scpe')and ed(f,'scpe')==u:
    fields.append((int(attr(ns[ed(f,'bpos')],'int')),ident(ns[ed(f,'name')]),ty(ed(f,'type'))))
  if not fields:continue
  fields.sort();m={k:t for _,k,t in fields}
  rec[name]=m
 return rec
def types(raws):
 allfields={};rec={};cap={}
 for raw in raws:
  for n,fields in fields_in_ast(raw).items():
   m=allfields.setdefault(n,{})
   for k,v in fields.items():need(k not in m or m[k]==v,'actual field type conflict');m[k]=v
 for name,m in allfields.items():
  if set(m)=={'len','data'}:
   need(m['len']==(64,True)and m['data'][0]=='array','actual bounded list layout');rec[name]=('list',m['data'][1]);cap[name]=m['data'][2]
  else:rec[name]=('record',m)
 need(len(rec)==6 and sorted(cap.values())==[8,1024,1024],'actual generated value struct closure '+str(rec))
 return rec,cap
def desc(t,rec):
 if isinstance(t,tuple):return {'kind':'int','bits':t[0],'signed':t[1]}
 if t=='bool':return 'bool'
 a,b=rec[t];return {'list':desc(b,rec)}if a=='list'else{'record':{n:desc(x,rec)for n,x in b.items()}}
def lit(t,n):
 if t=='bool':need(n in(0,1),'boolean constant domain');return {'op':'const','value':bool(n)}
 need(isinstance(t,tuple),'constant typed scalar');w,s=t;need(-(1<<(w-1))<=n<(1<<(w-1))if s else 0<=n<(1<<w),'constant outside actual scalar');return {'op':'const_int','type':desc(t,{}),'bits_hex':format(n%(1<<w),f'0{w//4}x')}
def val(x):return {'op':'const','value':x}
def ref(n):return {'op':'ref','id':n}
def prim(n,*a):return {'op':'prim','name':n,'args':list(a)}
def bind(n,x):return {'op':'bind','target':n,'value':x}
def end(x):return {'op':'end','value':x}
def iff(c,a,b=None):
 x={'op':'activate','mode':'once','cond':c,'body':a}
 if b is not None:x['else']=b
 return x
def cmp(n,a,b):return {'op':'int_compare','operator':n,'args':[a,b]}
def cast(t,x,mode='wrap'):return {'op':'cast_int','to':desc(t,{}),'mode':mode,'value':x}
def default(t,rec):
 if isinstance(t,tuple)or t=='bool':return lit(t,0)
 k,v=rec[t]
 if k=='list':return {'op':'list','items':[default(v,rec)]}
 return {'op':'record','fields':{n:default(z,rec)for n,z in v.items()}}
NAME=r'[A-Za-z_][A-Za-z0-9_.]*|<retval>';DEC=r'(?:'+NAME+r')'
CMP={'eq_expr':'eq','ne_expr':'ne','lt_expr':'lt','le_expr':'le','gt_expr':'gt','ge_expr':'ge'}
class Fn:
 def __init__(self,n,s,rec,cap):
  self.n=n;self.rec=rec;self.cap=cap
  pat='(?:'+'|'.join(sorted(map(re.escape,[*SC,*('struct '+k for k in rec)]),key=len,reverse=True))+')'
  ls=[l.strip()for l in s.splitlines()if l.strip()and l.strip()!='// predicted unlikely by early return (on trees) predictor.'and not re.fullmatch(r'No longer having address taken: '+DEC,l.strip())]
  sig=re.fullmatch(r'('+pat+r') '+re.escape(n)+r' \((.*)\)',ls[1]);need(sig,'actual generated signature '+n)
  def dt(x):return SC[x]if x in SC else x.removeprefix('struct ')
  self.ret=dt(sig[1]);self.params={}
  if sig[2]and sig[2]!='void':
   for v in sig[2].split(', '):
    q=re.fullmatch(r'('+pat+r') ('+DEC+r')',v);need(q,'actual parameter '+v);self.params[q[2]]=dt(q[1])
  self.dec=dict(self.params);self.dec['<retval>']=self.ret;self.B={};bb=None
  need(ls[2]=='{','actual function body')
  lines=ls[3:]
  while lines:
   l=lines.pop(0)
   if l=='}':need(not lines,'actual body tail');break
   q=re.fullmatch(r'<bb (\d+)> :',l)
   if q:bb=int(q[1]);need(bb not in self.B,'duplicate block');self.B[bb]=[];continue
   if bb is None:
    q=re.fullmatch(r'('+pat+r') ('+DEC+r');',l);need(q,'actual local '+l);self.dec[q[2]]=dt(q[1]);continue
   rows=self.B[bb]
   q=re.fullmatch(r'gimple_assign <([^,]+), ([^,]+), ([^,]+), ([^,]+), NULL>',l)
   if q:rows.append(('assign',*q.groups()));continue
   q=re.fullmatch(r'gimple_call <([^,>]+), ([^,>]+)(?:, (.*?))?> ?(?:\[return slot optimization\])?',l)
   if q:
    args=q[3].split(', ')if q[3]else[]
    if q[1]=='bw_trap':need(args==['"E_BOUNDS"'],'unknown actual effect terminal');rows.append(('trap',));continue
    rows.append(('call',q[1],q[2],args));continue
   q=re.fullmatch(r'# gimple_phi <([^,]+), (.*)>',l)
   if q:
    pairs=[]
    for a in q[2].split(', '):
     m=re.fullmatch(r'(.+)\((\d+)\)',a);need(m,'actual phi');pairs.append((int(m[2]),m[1]))
    rows.append(('phi',q[1],pairs));continue
   q=re.fullmatch(r'gimple_cond <([^,]+), ([^,]+), ([^,]+), NULL, NULL>',l)
   if q:
    a=re.fullmatch(r'goto <bb (\d+)>; \[INV\]',lines.pop(0));need(lines.pop(0)=='else','actual else');b=re.fullmatch(r'goto <bb (\d+)>; \[INV\]',lines.pop(0));need(a and b,'actual targets');rows.append(('branch',*q.groups(),int(a[1]),int(b[1])));continue
   q=re.fullmatch(r'goto <bb (\d+)>; \[INV\]',l)
   if q:rows.append(('goto',int(q[1])));continue
   q=re.fullmatch(r'gimple_return <(.+)>',l)
   if q:rows.append(('return',q[1]));continue
   raise ValueError('unsupported actual state/struct statement '+l)
  keys=list(self.B)
  for i,k in enumerate(keys):
   rows=self.B[k]
   if not rows or rows[-1][0]not in('branch','goto','return','trap'):need(i+1<len(keys),'unterminated CFG');rows.append(('goto',keys[i+1]))
  self.normalize()
 def typ(self,x):
  if x in self.dec:return self.dec[x]
  m=re.fullmatch(r'(.+)_\d+(?:\(D\))?',x);need(m and m[1]in self.dec,'unknown actual typed name '+x);return self.dec[m[1]]
 def field(self,x):
  m=re.fullmatch(r'(.+)\.([A-Za-z_][A-Za-z0-9_]*)',x);need(m,'actual component '+x);t=self.typ(m[1]);need(t in self.rec,'actual struct component');kind,fields=self.rec[t]
  if kind=='list':need(m[2]=='len','actual list len field');return m[1],m[2],(64,True)
  need(m[2]in fields,'actual named field');return m[1],m[2],fields[m[2]]
 def normalize(self):
  # All observed aggregate construction is complete contiguous initialization.
  for bb,rows in self.B.items():
   out=[];i=0
   while i<len(rows):
    x=rows[i]
    if x[0]=='assign'and x[1]=='constructor'and x[3]=='{}':
     dst=x[2];t=self.typ(dst);need(t in self.rec and self.rec[t][0]=='list','actual list constructor')
     need(i+2<len(rows),'complete list initialization');a,b=rows[i+1:i+3]
     need(a[:3]==('assign','integer_cst',dst+'.len')and a[3]=='1'and b[0]=='assign'and b[2]==dst+'.data[0]'and b[1]in('var_decl','ssa_name'),'exact one-element list construction')
     out.append(('list',dst,b[3]));i+=3;continue
    if x[0]=='assign'and x[1]=='constructor'and x[3]=='{CLOBBER(eos)}':out.append(('clobber',x[2]));i+=1;continue
    if x[0]=='assign' and re.search(r'\.f_[0-9a-f]+$',x[2]):
     base=x[2].rsplit('.',1)[0];t=self.typ(base);k,fields=self.rec[t];need(k=='record','actual record field construction');vv={}
     while i<len(rows)and rows[i][0]=='assign'and rows[i][2].startswith(base+'.f_'):
      z=rows[i];nm=z[2].rsplit('.',1)[1];need(nm in fields and nm not in vv and z[1]in('ssa_name','var_decl','parm_decl'),'actual complete field init');vv[nm]=z[3];i+=1
     need(set(vv)==set(fields),'partial record construction');out.append(('record',base,vv));continue
    out.append(x);i+=1
   self.B[bb]=out
def checked_helper(S,name):
 try:raw=sec(S,name)
 except StopIteration:raise ValueError('unknown actual generated helper '+name)
 # Check actual compiled helper's primitive identity/width flags, using pinned helper header contract.
 q=re.fullmatch(r'bindw_([iu])(8|32|64)_const',name)
 if q:
  t=(int(q[2]),q[1]=='i');need(re.search(r'gimple_call <bw_math, [^,]+, [^,]+, '+str(t[0])+r', '+str(int(t[1]))+r'>',raw)and 'gimple_call <bw_trap, NULL, "E_TYPE">' in raw,'actual const helper');return ('const',t)
 q=re.fullmatch(r'bindw_([iu])(8|32|64)_(add|sub)_(wrap|checked)',name)
 if q:
  t=(int(q[2]),q[1]=='i');flags=f'{t[0]}, {int(t[1])}, {0 if q[3]=="add"else 1}, {int(q[4]=="wrap")}'
  need(re.search(r'gimple_call <bw_arith, [^,]+, [^,]+, [^,]+, '+re.escape(flags)+r'>',raw),'actual arith helper flags');return ('arith',t,q[3],q[4])
 q=re.fullmatch(r'bindw_([iu])(8|32|64)_(eq|ne|lt|le|gt|ge)',name)
 if q:
  t=(int(q[2]),q[1]=='i');op=['eq','ne','lt','le','gt','ge'].index(q[3]);need(re.search(r'gimple_call <bw_cmp, [^,]+, [^,]+, [^,]+, '+f'{t[0]}, {int(t[1])}, {op}'+r'>',raw),'actual comparison helper flags');return ('cmp',t,q[3])
 q=re.fullmatch(r'bindw_([iu])(8|32|64)_to_([iu])(8|32|64)_(wrap|checked)',name)
 if q:
  a=(int(q[2]),q[1]=='i');b=(int(q[4]),q[3]=='i')
  need(re.search(r'gimple_call <bw_math, [^,]+, [^,]+, '+f'{a[0]}, {int(a[1])}'+r'>',raw)and re.search(r'gimple_call <bw_narrow, [^,]+, [^,]+, '+f'{b[0]}, {int(b[1])}, {int(q[5]=="wrap")}'+r'>',raw),'actual cast helper flags');return ('cast',a,b,q[5])
 if name=='bindw_bool_ne':need('gimple_assign <ne_expr' in raw,'actual Bool-ne helper');return ('boolne',)
 raise ValueError('unknown generated checked helper '+name)
def lower(f,funcs,S):
 rec=f.rec;B=f.B;pred={k:set()for k in B};succ={}
 for k,rr in B.items():
  z=rr[-1];ss=set(z[-2:])if z[0]=='branch'else{z[1]}if z[0]=='goto'else set();need(ss<=B.keys(),'actual CFG edges');succ[k]=ss
  for j in ss:pred[j].add(k)
 reach={2};q=[2]
 while q:
  k=q.pop()
  for j in succ[k]-reach:reach.add(j);q.append(j)
 need(reach==set(B)and not pred[2],'actual CFG reachable')
 def num(x):return re.fullmatch(r'-?\d+',x)is not None
 def root(x):
  if x.endswith('(D)'):
   m=re.fullmatch(r'(.+)_\d+\(D\)',x);need(m and m[1]in f.params,'actual default parameter');return m[1]
  return x
 def arr(x):
  m=re.fullmatch(r'(.+)\.data\[(.+)\]',x);need(m,'actual array ref '+x);t=f.typ(m[1]);need(t in rec and rec[t][0]=='list','array list type');return m[1],m[2],rec[t][1]
 def refs(x):
  if num(x)or x=='NULL':return set()
  if '.data['in x:
   a,i,_=arr(x);return refs(a)|refs(i)
  if re.search(r'\.(?:f_[0-9a-f]+|len)$',x):
   a,_,_=f.field(x);return refs(a)
  return {root(x)}
 def dest(x):
  if x[0]=='assign':return x[2]
  if x[0]=='call':return x[2]
  if x[0]in('phi','record','list'):return x[1]
  return None
 def uses(x):
  op=x[0]
  if op=='assign':return refs(x[3])|refs(x[4])
  if op=='call':return set().union(*(refs(i)for i in x[3]))
  if op=='record':return set().union(*(refs(i)for i in x[2].values()))
  if op=='list':return refs(x[2])
  if op=='branch':return refs(x[2])|refs(x[3])
  if op=='return':return refs(x[1])
  return set()
 scalar_defs=[dest(x)for rr in B.values()for x in rr if dest(x)and (isinstance(f.typ(dest(x)),tuple)or f.typ(dest(x))=='bool')]
 need(len(scalar_defs)==len(set(scalar_defs)),'actual scalar SSA definitions not unique')
 allnames=set(f.params)|{dest(x)for rr in B.values()for x in rr if dest(x)}
 initial=set(f.params);IN={k:(set(initial)if k==2 else set(allnames))for k in B};OUT={k:set(allnames)for k in B}
 def trans(k,m):
  m=set(m)
  for x in B[k]:
   d=dest(x)
   if d:m.add(d)
   elif x[0]=='clobber':m.discard(x[1])
  return m
 change=True
 while change:
  change=False
  for k in B:
   z=set(initial)if k==2 else set.intersection(*(OUT[j]for j in pred[k]))
   w=trans(k,z)
   if z!=IN[k]or w!=OUT[k]:IN[k]=z;OUT[k]=w;change=True
 for k,rr in B.items():
  m=set(IN[k])
  for x in rr:
   if x[0]=='phi':
    need(len(x[2])==len(dict(x[2]))and set(dict(x[2]))==pred[k],'actual phi predecessor set')
    for pr,v in x[2]:need(refs(v)<=OUT[pr],'actual phi operand defined on predecessor')
   else:need(uses(x)<=m,'read before definition/clobber '+str((k,x,uses(x)-m)))
   d=dest(x)
   if d:m.add(d)
   elif x[0]=='clobber':m.discard(x[1])
 # Each actual physical array reference must follow explicit negative and upper bound check on same index and list.
 dom={k:({2}if k==2 else set(B))for k in B};change=True
 while change:
  change=False
  for k in B:
   if k==2:continue
   z={k}|set.intersection(*(dom[p]for p in pred[k]))
   if z!=dom[k]:dom[k]=z;change=True
 reads=0
 for bb,rr in B.items():
  for x in rr:
   if x[0]=='assign'and x[1]=='array_ref':
    a,i,t=arr(x[3]);reads+=1;neg=False;upper=False
    for g,z in B.items():
     c=z[-1]
     if c[0]!='branch' or c[5]not in dom[bb] or pred[c[5]]!={g}:continue
     if c[1:4]==('lt_expr',i,'0'):neg=True
     if c[1]=='ge_expr'and c[2]==i and any(y[:4]==('assign','component_ref',c[3],a+'.len')for y in z):upper=True
    need(neg and upper,'actual array read lacks negative/upper dominating guard')
    need(sum(dest(y)==a for rs in B.values()for y in rs)<=1,'array base reassignment not proven')
 def slot(x):return 's_'+H(x.encode())[:24]
 def vt(x,t=None):
  if num(x):need(t is not None,'typed literal');return lit(t,int(x))
  x=root(x);need(t is None or f.typ(x)==t,'actual value type '+str((f.n,x,f.typ(x),t)));return ref('p_'+slot(x))if x in f.params else ref(slot(x))
 def cv(a,t,u):
  if t==u:return a
  if t=='bool':return prim('select',a,lit(u,1),lit(u,0))
  if u=='bool':return cmp('ne',a,lit(t,0))
  return cast(u,a)
 def cnd(op,a,b):
  t=f.typ(root(a))if not num(a)else f.typ(root(b))
  if t=='bool':need(op in ('eq_expr','ne_expr'),'bool condition');return prim(CMP[op],vt(a,t),vt(b,t))
  return cmp(CMP[op],vt(a,t),vt(b,t))
 usedhelpers=set()
 origins={x[2]:x for rr in B.values()for x in rr if x[0]=='assign'}
 def av(a,t):
  if num(a)or f.typ(root(a))==t:return vt(a,t)
  z=origins.get(a);need(z and z[1]=='nop_expr'and f.typ(root(a))==(32,True)and f.typ(root(z[3]))==t and (t=='bool'or isinstance(t,tuple)and t[0]==8),'actual ABI-promoted byte/Bool argument only')
  return cv(vt(a),f.typ(root(a)),t)
 def helper(n,args,d):
  if n in funcs:
   h=funcs[n];need(len(args)==len(h.params)and f.typ(d)==h.ret,'actual internal call type')
   return {'op':'call','target':n,'args':[{'port':'p_'+slot(k),'value':av(v,t)}for (k,t),v in zip(h.params.items(),args)]}
  h=checked_helper(S,n);usedhelpers.add(n);kind=h[0]
  if kind=='const':
   t=h[1];need(len(args)==1 and num(args[0])and f.typ(d)==t,'actual checked const operand');x=int(args[0]);w,s=t;need(0<=x<1<<w,'actual bits domain');return lit(t,x-(1<<w)if s and x>=1<<(w-1)else x)
  if kind=='arith':
   _,t,op,mode=h;need(len(args)==2 and f.typ(d)==t,'actual checked arithmetic result');return {'op':'int_binary','operator':op,'overflow':mode,'args':[av(v,t)for v in args]}
  if kind=='cmp':
   _,t,op=h;need(len(args)==2 and f.typ(d)=='bool','actual checked comparison result');return cmp(op,*(av(v,t)for v in args))
  if kind=='cast':
   _,a,b,mode=h;need(len(args)==1 and f.typ(d)==b,'actual checked cast result');return cast(b,av(args[0],a),mode)
  need(kind=='boolne'and len(args)==2 and f.typ(d)=='bool','actual bool comparison');return prim('ne',*(av(v,'bool')for v in args))
 body=[bind('pc',val(2)),bind('prev',val(0)),bind('sel',val(0))]
 ds=sorted(allnames-set(f.params));need(len({slot(x)for x in ds})==len(ds),'stable local collision')
 for n in ds:body.append(bind(slot(n),default(f.typ(n),rec)))
 for rr in B.values():
  for x in rr:
   if x[0]=='phi':body.append(bind('phi_'+slot(x[1]),default(f.typ(x[1]),rec)))
 def transfer(bb,n):return [bind('prev',val(bb)),bind('pc',val(n))]
 code=[]
 for bb,rr in B.items():
  b=[];phis=[x for x in rr if x[0]=='phi']
  if phis:
   for p in sorted(pred[bb]):b.append(iff(prim('eq',ref('prev'),val(p)),[bind('phi_'+slot(x[1]),vt(dict(x[2])[p],f.typ(x[1])))for x in phis]))
   b.extend(bind(slot(x[1]),ref('phi_'+slot(x[1])))for x in phis)
  for x in rr:
   op=x[0]
   if op in ('phi','clobber'):continue
   if op=='assign':
    _,a,d,y,z=x;t=f.typ(d)
    if a in ('ssa_name','var_decl','parm_decl','integer_cst'):v=vt(y,t)
    elif a=='nop_expr':v=cv(vt(y),f.typ(root(y)),t)
    elif a=='bit_not_expr':need(t=='bool','only actual bool not');v=prim('not',vt(y,t))
    elif a in CMP:v=cnd(a,y,z);need(t=='bool','comparison result')
    elif a=='component_ref':
     o,k,ft=f.field(y);need(ft==t,'actual component result type');v=prim('len',vt(o))if rec[f.typ(o)][0]=='list'else prim('get',vt(o),val(k))
    elif a=='array_ref':
     o,i,ft=arr(y);need(ft==t,'actual array result type');v=prim('get',vt(o),vt(i,(64,True)))
    else:raise ValueError('unknown actual generated assign '+a)
    b.append(bind(slot(d),v))
   elif op=='record':
    _,d,fields=x;_,ft=rec[f.typ(d)];b.append(bind(slot(d),{'op':'record','fields':{k:vt(v,ft[k])for k,v in fields.items()}}))
   elif op=='list':
    _,d,v=x;_,ft=rec[f.typ(d)];b.append(bind(slot(d),{'op':'list','items':[vt(v,ft)]}))
   elif op=='call':b.append(bind(slot(x[2]),helper(x[1],x[3],x[2])))
   elif op=='branch':b.append(iff(cnd(*x[1:4]),transfer(bb,x[4]),transfer(bb,x[5])))
   elif op=='goto':b.extend(transfer(bb,x[1]))
   elif op=='return':b.append(end(vt(x[1],f.ret)))
   elif op=='trap':
    # Actual pinned generated E_BOUNDS terminal; safe core bound check, no host call.
    b.extend([bind('trap_'+str(bb),prim('get',{'op':'list','items':[lit((8,False),0)]},val(1))),end(default(f.ret,rec))])
   else:raise ValueError('unknown normalized operation '+op)
  code.append(iff(prim('eq',ref('sel'),val(bb)),b))
 body.append({'op':'activate','mode':'keep','cond':val(True),'body':[bind('sel',ref('pc')),*code]})
 body.extend([bind('bad_pc',prim('get',{'op':'list','items':[lit((8,False),0)]},val(1))),end(default(f.ret,rec))])
 return {'params':{'p_'+slot(k):desc(t,rec)for k,t in f.params.items()},'returns':desc(f.ret,rec),'body':body},{'actual_blocks':len(B),'actual_phi':sum(x[0]=='phi'for rr in B.values()for x in rr),'actual_array_reads_with_proved_guards':reads,'actual_checked_helpers':sorted(usedhelpers),'definition_and_phi_edges_verified':True}
def actual_provenance(kit,capture,proof_file):
 # Fixed research fixtures from the already executed compiler-owned fresh replay.
 # No arbitrary raw compiler evidence is admitted as origin authority.
 capture=capture.resolve()
 need(H(proof_file.read_bytes()) in('a621b9db30f47e7aab1d74444da104f53472660d606e3064fa4764b69bff2ca3','a923d81e4fc7e24430628e5458cb00edf3072fdeb0701827ac6ee80a41646eea'),'only actually validated generated fixture capture proof admitted')
 pr=json.loads(proof_file.read_text())
 need((proof_file.parent/'local-capture-path.txt').read_text().strip()==str(capture),'actual retained capture locator differs')
 A=gzip.decompress((capture/'actual.ast.gz').read_bytes());S=(capture/'actual.ssa').read_bytes()
 need(H(A)==pr['fresh_actual_ast_sha256']and H(S)==pr['fresh_actual_ssa_sha256']and pr['actual_dependency_exact_count']==49 and pr['actual_dependency_exact_contents']is True,'actual captured compiler evidence differs')
 origin=json.loads((capture/'regen.stdout').read_text())
 need(origin['actual_standard_source_sha256']==pr['source_provenance_current_standard_sha256'] and origin['actual_checked_ir_sha256']==pr['source_provenance_current_ir_sha256'] and origin['artifact_sha256']==pr['source_provenance_artifact_sha256'],'actual accepted-generated provenance differs')
 need(H((capture/'program.c').read_bytes())==origin['artifact_sha256'] and H((capture/'bind_checked_width.h').read_bytes())=='2fa94fa78cbd341fdffeb09f49e61e7499808a05023dea3ae7386b74c23d35fc','exact generated C and checked header')
 lock=P(__file__).resolve().parent/'generated-header-lock.json';need(H(lock.read_bytes())=='d8409c65ac18893a09f6d8e5b4ba9c855ed90eb2b96d1c1bae32761bc98c2452','exact generated system head lock');headers=json.loads(lock.read_text())['headers']
 deps={str(capture/'program.c'):origin['artifact_sha256'],str(capture/'bind_checked_width.h'):'2fa94fa78cbd341fdffeb09f49e61e7499808a05023dea3ae7386b74c23d35fc'}
 for row in headers:deps[str(capture/str(row['include_root'])/row['relative'])]=row['sha256']
 seen=(capture/'actual.d').read_text().replace('\\\n',' ').split(':',1)[1].split()
 need(len(seen)==len(deps)==49 and set(seen)==set(deps)and all(H(P(x).read_bytes())==deps[x]for x in seen),'actual exact dependency closure changed')
 av=json.loads((capture/'compiler-argv.json').read_text());expect=['/usr/bin/x86_64-linux-gnu-gcc-14','-std=c11','-m64','-fsigned-char','-O1','-fkeep-static-functions','-nostdinc']
 for i in range(3):expect+=['-isystem',str(capture/str(i))]
 expect+=['-S','-MD','-MF',str(capture/'actual.d'),'-fdump-tree-original-raw='+str(capture/'actual.ast'),'-fdump-tree-ssa-raw='+str(capture/'actual.ssa'),str(capture/'program.c'),'-o',str(capture/'actual.s')]
 need(av==expect and not (capture/'compiler.stderr').read_bytes(),'actual fixed compiler invocation differs')
 need(H(P(expect[0]).read_bytes())=='a23ecab8ff08f09ad8c80602c2c5df7f49e09c25905cb8975902e101bf72635f'and H(P('/usr/libexec/gcc/x86_64-linux-gnu/14/cc1').read_bytes())=='02675980109a4a5496cddf67d5286de57942759edc830deaa525e36f9a2a0291','actual pinned compiler differs')
 return A.decode(),S.decode(),origin,pr
def source_type_crosscheck(src,rec,cap):
 # Actual authenticated generated C declarations corroborate complete compiler AST fields;
 # only type declarations are read here, never function bodies or old graph.
 types={}
 for m in re.finditer(r'(?m)^typedef struct \{ (.*?) \} (bm_t_[0-9a-f]+);$',src):
  fields={}
  for field in m[1].split('; '):
   q=re.fullmatch(r'([A-Za-z_][A-Za-z0-9_]*) ([A-Za-z_][A-Za-z0-9_]*)(?:\[(\d+)\])?;?',field.strip())
   need(q,'actual generated type field literal');t=SC[q[1]] if q[1]in SC else q[1];fields[q[2]]=('array',t,int(q[3]))if q[3]else t
  if set(fields)=={'len','data'}:
   need(fields['len']==(64,True) and fields['data'][0]=='array' and cap[m[2]]==fields['data'][2],'actual AST/source array length crosscheck')
   types[m[2]]=('list',fields['data'][1])
  else:types[m[2]]=('record',fields)
 need(types==rec,'actual compiler AST/source complete type fields differ')
def reconstruct(kit,capture,proof_file,out):
 from hosted_leaf import safe_output
 out=safe_output(proof_file.resolve(),kit.resolve(),out)
 A,S,origin,originproof=actual_provenance(kit,capture,proof_file)
 need(capture.resolve()not in out.resolve().parents and out.resolve()!=capture.resolve(),'new external reconstruction output only')
 names=re.findall(r'(?m)^;; Function (bm_fn_[0-9a-f]+) \(',S);need(len(names)==6,'actual generated six internal functions')
 root=next(n for n in names if re.search(r'(?m)^uint64_t '+n+r' \(struct bm_t_',sec(S,n)))
 # Exact toolchain real static declaration and actual trap behavior.
 import sys
 sys.path.insert(0,str(kit/'bind-c-gcc14-byte-memory'));import scalar_base as original_scalar
 from generated_scalar_intake import trap_proof
 for n in names:need(original_scalar.parse_linkage(sec(A,n))[n][0]=='static','actual generated private declaration')
 trap=trap_proof(sec(A,'bw_trap'),sec(S,'bw_trap'));trap['error_label']='E_BOUNDS';trap['normalization']='actual business call sites accept only literal E_BOUNDS; checked out-of-bounds list read yields Bind E_BOUNDS, no host stderr/exit grant'
 rec,cap=types([sec(A,n)for n in names]);source_type_crosscheck((capture/'program.c').read_text(),rec,cap);fs={n:Fn(n,sec(S,n),rec,cap)for n in names}
 defs={};proof={}
 for n,f in fs.items():defs[n],proof[n]=lower(f,fs,S)
 f=fs[root];pt=list(defs[root]['params'].items());need(len(pt)==2 and {CAN(t)for _,t in pt}=={CAN({'list':desc((8,False),{})}),CAN({'list':'bool'})},'actual two value-list root')
 args=[{'port':k,'value':ref('bytes'if t=={'list':desc((8,False),{})}else'initialized')}for k,t in pt]
 defs['value_root']={'params':{'bytes':{'list':desc((8,False),{})},'initialized':{'list':'bool'}},'returns':defs[root]['returns'],'body':[end({'op':'call','target':root,'args':args})]}
 g={'schema':1,'entry':'value_root','defs':defs}
 # Core admission precedes publication. Preserve actual failed checker files locally.
 core=kit/'bind-v37-flow-fix/bind-core-flow-fix';need(H(core.read_bytes())=='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8','exact original core pin')
 t=P(tempfile.mkdtemp(prefix='bind-business-check-',dir='/tmp'));w=t/'graph.json';w.write_bytes(CAN(g))
 def check(args,label):
  q=subprocess.run([str(core),*map(str,args)],capture_output=True,timeout=90,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
  (t/(label+'.stdout')).write_bytes(q.stdout);(t/(label+'.stderr')).write_bytes(q.stderr);(t/(label+'.rc')).write_text(str(q.returncode)+'\n')
  z=json.loads(q.stdout);need(q.returncode==0 and z.get('ok')is True and not q.stderr,'actual core checker failed; retained '+str(t));return z
 ck=check(['check',w],'check');tr=check(['translate',w],'translate');ip=t/'ir.json';ip.write_bytes(CAN(tr['ir']));ic=check(['check-ir',ip],'check-ir')
 need(ck['effect_mask']==0 and tr['independent_transport_verified']is True and H(CAN(tr['ir']))==tr['checked_ir_sha256']==ic['checked_ir_sha256'],'actual independent IR/effect proof')
 pr={'actual_ast_sha256':H(A.encode()),'actual_ssa_sha256':H(S.encode()),'actual_root':root,'actual_types':rec,'capacity':cap,'actual_functions':proof,'new_graph_sha256':H(CAN(g)),'new_checked_ir_sha256':tr['checked_ir_sha256'],'effect_mask':0,'actual_origin_artifact_sha256':origin['artifact_sha256'],'actual_origin_standard_sha256':origin['actual_standard_source_sha256'],'actual_dependency_exact_count':49,'actual_terminal_proof':trap}
 out.mkdir(mode=0o700)
 for name,obj in [('graph.json',g),('ir.json',tr['ir']),('proof.json',pr),('core-check.json',ck)]:
  with (out/name).open('xb')as f:f.write(CAN(obj))
 (out/'local-check-evidence-path.txt').write_text(str(t)+'\n')
 print(json.dumps({'functions':proof,'graph_sha256':H(CAN(g)),'checked_ir_sha256':tr['checked_ir_sha256'],'effect_mask':0},sort_keys=True))
if __name__=='__main__':
 try:reconstruct(*map(P,sys.argv[1:]))
 except Exception as e:print(json.dumps({'ok':False,'error':str(e)}));sys.exit(1)
