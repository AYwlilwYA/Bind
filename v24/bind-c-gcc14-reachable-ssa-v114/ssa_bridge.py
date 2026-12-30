"""Strict scalar GCC14 SSA/CFG -> ordinary Bind. No compiler dump is a user authority.
This prototype consumes fresh trusted compiler output, not arbitrary supplied IR.
"""
import re,hashlib,json,pathlib,sys,collections
from dataclasses import dataclass
class Refuse(ValueError):pass
def need(ok,msg):
 if not ok:raise Refuse(msg)
TYPES={'unsigned int':(32,False),'int':(32,True),'signed int':(32,True),'long unsigned int':(64,False),'unsigned long':(64,False),'unsigned long int':(64,False),'long int':(64,True),'long':(64,True),'signed long':(64,True),'signed long int':(64,True)}
I64='i64';U32={'kind':'int','bits':32,'signed':False};TYPEPAT='(?:'+ '|'.join(sorted(map(re.escape,TYPES),key=len,reverse=True))+')';NAME=r'[A-Za-z_][A-Za-z0-9_.]*';VALUE=r'(?:-?[0-9]+|'+NAME+r'(?:\(D\))?)';typ=lambda t:'Bool' if t==(1,False) else {'kind':'int','bits':t[0],'signed':t[1]};can=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode();sha=lambda x:hashlib.sha256(x).hexdigest();ident=lambda s:sha(s.encode())[:32]
def ref(n):return {'op':'ref','id':n}
def v(x):return {'op':'const','value':x}
def lit(t,x):
 if t==(1,False):
  need(x in (0,1),'boolean SSA literal');return v(bool(x))
 b,s=t;need((-(1<<(b-1))<=x<(1<<(b-1)))if s else (0<=x<(1<<b)),f'constant outside actual GCC scalar type {t}: {x}');return {'op':'const_int','type':typ(t),'bits_hex':format(x%(1<<b),f'0{b//4}x')}
def bind(n,x):return {'op':'bind','target':n,'value':x}
def end(x):return {'op':'end','value':x}
def prim(n,*a):return {'op':'prim','name':n,'args':list(a)}
def cast(x,t,mode='wrap'):return {'op':'cast_int','to':t,'mode':mode,'value':x}
def iff(c,body,other=None):
 q={'op':'activate','mode':'once','cond':c,'body':body}
 if other is not None:q['else']=other
 return q
def loop(body):return {'op':'activate','mode':'keep','cond':v(True),'body':body}
def cmp(n,a,b):return {'op':'int_compare','operator':n,'args':[a,b]}
CMP={'eq_expr':'eq','ne_expr':'ne','lt_expr':'lt','le_expr':'le','gt_expr':'gt','ge_expr':'ge'};AR={'plus_expr':'add','minus_expr':'sub','mult_expr':'mul','trunc_div_expr':'div','trunc_mod_expr':'mod'};BIT={'bit_ior_expr':'or','bit_and_expr':'and','bit_xor_expr':'xor'};SH={'lshift_expr':'shl','rshift_expr':'lshr'}
@dataclass
class Func:
 project:str; unit:str; name:str; link:str; returns:tuple; params:list; declared:dict; blocks:dict; source:str
 @property
 def pkg(self):return 'C.'+self.project+'.'+self.unit
 @property
 def defid(self):return 'def_'+ident('C.|'+self.project+'|'+('external' if self.link=='extern'else self.unit)+'|'+self.link+'|'+self.name)
 def port(self,n):return 'p_'+ident(self.defid+'|port|'+n)
 def slot(self,n):return 'ssa_'+ident(self.defid+'|compiler-local|'+n)
 def typeof(self,n):
  q=n.removesuffix('(D)')
  if q in self.declared:return self.declared[q]
  m=re.fullmatch(r'(.+)_[0-9]+',q);need(m and m.group(1)in self.declared,'missing actual typed SSA declaration: '+self.name+' '+n)
  return self.declared[m.group(1)]
 def paramof(self,n):
  need(n.endswith('(D)'),'expected GCC default definition');q=n[:-3];m=re.fullmatch(r'(.+)_[0-9]+',q);need(m and m.group(1) in dict(self.params),'undefined nonparameter SSA default: '+n);return m.group(1)
 def val(self,n,t):
  need(re.fullmatch(VALUE,n),'unsupported SSA operand '+n)
  if re.fullmatch(r'-?[0-9]+',n):return lit(t,int(n))
  need(self.typeof(n)==t,f'SSA operand type mismatch {self.name} {n}: {self.typeof(n)} != {t}')
  return ref(self.port(self.paramof(n))if n.endswith('(D)')else self.slot(n))
 def ssa_type(self,n):return None if re.fullmatch(r'-?[0-9]+',n)else self.typeof(n)
def parse_linkage(raw):
 # Official GCC original-raw declarations supply actual function linkage/source origin.
 chunks=re.split(r'(?m)^;; Function ([A-Za-z_][A-Za-z0-9_]*) \(null\)\s*$',raw)[1:];out={}
 for name,part in zip(chunks[0::2],chunks[1::2]):
  nodes={}
  for m in re.finditer(r'(?m)^@(\d+)\s+(\w+)\s+(.*(?:\n[ \t]+[^\n]*)*)',part):nodes[m.group(1)]=(m.group(2),m.group(3))
  own=[]
  for nid,(kind,a)in nodes.items():
   if kind!='function_decl':continue
   nm=re.search(r'\bname:\s+@(\d+)',a);ln=re.search(r'\blink:\s+(extern|static)\b',a);loc=re.search(r'\bsrcp:\s+(\S+)',a)
   if not nm or not ln or not loc:continue
   ni=nodes.get(nm.group(1),('', ''))
   if ni[0]=='identifier_node'and re.search(r'\bstrg:\s+'+re.escape(name)+r'\s+lngt:',ni[1]):own.append((ln.group(1),loc.group(1)))
  need(len(own)==1,'unique official function_decl source/linkage required '+name+' '+str(own));out[name]=own[0]
 need(len(out)==raw.count(';; Function '),'unrecognized/dropped raw GCC function');return out
def parse_ssa(project,unit,raw,link,actual_types=None):
 sections=re.split(r'(?m)^;; Function ([A-Za-z_][A-Za-z0-9_]*) \([^\n]+\)\s*$',raw)[1:];out=[]
 for name,s in zip(sections[0::2],sections[1::2]):
  types=actual_types[name] if actual_types is not None else TYPES
  pattern='(?:'+ '|'.join(sorted(map(re.escape,types),key=len,reverse=True))+')'
  lines=[l.strip()for l in s.splitlines()if l.strip() and not l.strip().startswith('// predicted unlikely by early return (on trees) predictor.')];attrs=[]
  while lines and lines[0].startswith('__attribute__'):
   need(lines[0] in ('__attribute__((const))','__attribute__((always_inline))'),'unsupported GCC function attribute '+lines[0]);attrs.append(lines.pop(0))
  m=re.fullmatch(r'('+pattern+r') '+re.escape(name)+r' \((.*)\)',lines.pop(0));need(m,'ordinary scalar signature required '+name);ret=types[m.group(1)];params=[]
  for a in m.group(2).split(', ') if m.group(2) else []:
   p=re.fullmatch(r'('+pattern+r') ('+NAME+r')',a);need(p,'typed scalar named parameter required '+a);params.append((p.group(2),types[p.group(1)]))
  need(lines.pop(0)=='{','GCC SSA body');decl=dict(params);blocks={};bb=None;branch=None
  while lines:
   l=lines.pop(0)
   if l=='}':need(not lines,'unexpected tail after GCC function');break
   if l.startswith('<bb '):
    z=re.fullmatch(r'<bb (\d+)> :',l);need(z and int(z.group(1))not in blocks,'unique GCC CFG block');bb=int(z.group(1));blocks[bb]=[];continue
   if bb is None:
    z=re.fullmatch(r'('+pattern+r') ('+NAME+r');',l);need(z and z.group(2)not in decl,'unsupported/multiply declared SSA typed local '+l);decl[z.group(2)]=types[z.group(1)];continue
   need(not blocks[bb] or blocks[bb][-1][0] not in ('branch','goto','return'),'statement follows CFG terminator '+l)
   if l.startswith('# gimple_phi <'):
    z=re.fullmatch(r'# gimple_phi <(.+)>',l);need(z,'invalid phi');p=z.group(1).split(', ');incoming=[]
    for x in p[1:]:
     q=re.fullmatch(r'('+VALUE+r')\((\d+)\)',x);need(q,'malformed phi edge '+x);incoming.append((int(q.group(2)),q.group(1)))
    need(all(y[0]=='phi'for y in blocks[bb]),'phi not at basic block start');blocks[bb].append(('phi',p[0],incoming));continue
   if l.startswith('gimple_assign <'):
    z=re.fullmatch(r'gimple_assign <([^,]+), ('+NAME+r'), ('+VALUE+r'), ('+VALUE+r'|NULL), NULL>',l);need(z,'unsupported scalar gimple_assign '+l);op,d,a,b=z.groups();blocks[bb].append(('assign',op,d,a,b));continue
   if l.startswith('gimple_call <'):
    z=re.fullmatch(r'gimple_call <('+NAME+r'), ('+NAME+r')(?:, (.*))?>',l);need(z,'direct scalar call required '+l);args=z.group(3).split(', ')if z.group(3)else[];need(all(re.fullmatch(VALUE,x)for x in args),'non-scalar call args');blocks[bb].append(('call',z.group(1),z.group(2),args));continue
   if l.startswith('gimple_cond <'):
    z=re.fullmatch(r'gimple_cond <([^,]+), ('+VALUE+r'), ('+VALUE+r'), NULL, NULL>',l);need(z and z.group(1)in CMP,'unsupported typed gimple conditional '+l);need(len(lines)>=3,'GCC condition edges');a=lines.pop(0);e=lines.pop(0);b=lines.pop(0);m=re.fullmatch(r'goto <bb (\d+)>; \[INV\]',a);n=re.fullmatch(r'goto <bb (\d+)>; \[INV\]',b);need(m and n and e=='else','explicit compiler CFG branch target required');blocks[bb].append(('branch',z.group(1),z.group(2),z.group(3),int(m.group(1)),int(n.group(1))));continue
   if l.startswith('goto <bb '):
    z=re.fullmatch(r'goto <bb (\d+)>; \[INV\]',l);need(z,'unsupported goto '+l);blocks[bb].append(('goto',int(z.group(1))));continue
   if l.startswith('gimple_return <'):
    z=re.fullmatch(r'gimple_return <('+VALUE+r')>',l);need(z,'ordinary scalar return required '+l);blocks[bb].append(('return',z.group(1)));continue
   if re.fullmatch(r'gimple_label <<L\d+>>',l):continue
   raise Refuse('unsupported actual GCC SSA statement: '+l)
  need(name in link,'missing actual raw linkage '+name);l,loc=link[name];need(blocks and min(blocks)==2,'actual GCC CFG entry bb2');need(len(blocks)<=256 and sum(map(len,blocks.values()))<=8192 and len(decl)<=4096,'bounded actual GCC scalar CFG');ks=list(blocks)
  for i,k in enumerate(ks):
   if not blocks[k] or blocks[k][-1][0]not in ('branch','goto','return'):
    need(i+1<len(ks),'unterminated final block');blocks[k].append(('goto',ks[i+1]))
  f=Func(project,unit,name,l,ret,params,decl,blocks,loc);out.append(f)
 need(len(out)==raw.count(';; Function ') and {f.name for f in out}==set(link),'missing/extra actual GCC SSA function');return out

def analyze(f):
 B=f.blocks;pred={k:set()for k in B};succ={};d={}
 for bb,rows in B.items():
  for i,x in enumerate(rows):
   dest=x[1]if x[0]=='phi'else x[2]if x[0]in ('assign','call')else None
   if dest is not None:need(dest not in d and not dest.endswith('(D)'),'non-SSA destination '+dest);f.typeof(dest);d[dest]=(bb,i)
  x=rows[-1];s={x[4],x[5]}if x[0]=='branch'else{x[1]}if x[0]=='goto'else set();need(s<=set(B),'CFG outside verified function');succ[bb]=s
  for k in s:pred[k].add(bb)
 need(not pred[2],'CFG entry has unexpected backedge');seen={2};q=[2]
 while q:
  x=q.pop();z=succ[x]-seen;seen|=z;q+=list(z)
 need(seen==set(B),'unreachable compiler CFG block not representable in this profile')
 dom={k:({2}if k==2 else set(B))for k in B};changed=True
 while changed:
  changed=False
  for k in B:
   if k==2:continue
   need(pred[k],'non-entry CFG without predecessor');z={k}|set.intersection(*(dom[i]for i in pred[k]))
   if z!=dom[k]:dom[k]=z;changed=True
 def use(n,bb,i):
  if re.fullmatch(r'-?[0-9]+',n):return
  if n.endswith('(D)'):f.paramof(n);f.typeof(n);return
  need(n in d,'SSA use has no actual def '+n);a,j=d[n];need(a in dom[bb]and(a!=bb or j<i),'SSA use not dominated by actual definition '+f.name+' '+n+' at '+str(bb)+':'+str(i))
 for bb,rows in B.items():
  for i,x in enumerate(rows):
   op=x[0]
   if op=='phi':
    p=x[2];need(len({k for k,vv in p})==len(p)and{ k for k,vv in p}==pred[bb],'actual phi predecessor set differs');t=f.typeof(x[1]);
    for k,n in p:use(n,k,len(B[k]));f.val(n,t)
   else:
    ns=x[3:5]if op=='assign'else x[3]if op=='call'else x[2:4]if op=='branch'else [x[1]]if op=='return'else[]
    for n in ns:
     if n!='NULL':use(n,bb,i)
 return {'pred':pred,'succ':succ,'dominators':dom,'defs':d}
def lower(f,funcs,external,builtins=()):
 a=analyze(f);B=f.blocks;need(len({f.slot(n)for n in a['defs']})==len(a['defs'])and len({f.port(k)for k,t in f.params})==len(f.params),'stable ID hash collision');body=[bind('state_pc',v(2)),bind('state_predecessor',v(0)),bind('state_selection',v(0))];phis=0;calls=[]
 # All slots are internal initialized storage so ordinary Bind control merges have exact types.
 # Every actual read above was proven dominated (or exact predecessor phi edge); no invented source initialization.
 for bb,rows in B.items():
  for x in rows:
   if x[0]=='call' and x[1] in builtins:
    body.append(bind('bits_'+f.slot(x[2]),lit((64,False),0)))
 for n in sorted(a['defs']):body.append(bind(f.slot(n),lit(f.typeof(n),0)))
 for bb,rows in B.items():
  for x in rows:
   if x[0]=='phi':body.append(bind('phi_'+f.slot(x[1]),lit(f.typeof(x[1]),0)))
 def qualify(n):
  local=[x for x in funcs if x.unit==f.unit and x.name==n];need(len(local)<=1,'ambiguous same-unit symbol '+n)
  if local:return local[0]
  need(n in external,'unresolved actual inter-TU external call '+n);return external[n]
 def assignment(op,d,x,y):
  t=f.typeof(d)
  if op in ('ssa_name','integer_cst','var_decl','parm_decl'):
   need(y=='NULL','unexpected third operand');return f.val(x,t)
  if op=='nop_expr':
   if t==(1,False):
    xt=f.typeof(x);need(y=='NULL' and xt!=(1,False),'explicit integer to C boolean')
    return cmp('ne',f.val(x,xt),lit(xt,0))
   need(f.typeof(x)!=(1,False),'C boolean scalar cast outside supported scope')
   need(y=='NULL' and f.ssa_type(x)is not None,'explicit known cast operand');return cast(f.val(x,f.typeof(x)),typ(t),'wrap')
  need(t!=(1,False),'unsupported boolean GIMPLE operation')
  if op=='negate_expr':
   need(y=='NULL','unexpected unary');return {'op':'int_binary','operator':'sub','overflow':'checked'if t[1]else'wrap','args':[lit(t,0),f.val(x,t)]}
  if op=='bit_not_expr':
   need(y=='NULL','unexpected unary');return {'op':'bit_unary','operator':'not','args':[f.val(x,t)]}
  if op in AR|BIT:
   need(y!='NULL','binary missing operand');vs=[f.val(x,t),f.val(y,t)];return {'op':'int_binary','operator':AR[op],'overflow':'checked'if t[1]else'wrap','args':vs} if op in AR else {'op':'bit_binary','operator':BIT[op],'args':vs}
  if op in SH:
   need(y!='NULL','shift missing count');need(not(op=='lshift_expr'and t[1]),'signed C left shift outside defined-domain profile');yt=f.ssa_type(y);count=lit((32,False),int(y))if yt is None else cast(f.val(y,yt),U32,'checked');return {'op':'shift','operator':'ashr'if op=='rshift_expr'and t[1]else SH[op],'count_policy':'checked','args':[f.val(x,t),count]}
  raise Refuse('unsupported actual typed GIMPLE assignment '+op)
 def branch(op,x,y):
  t=f.ssa_type(x)or f.ssa_type(y);need(t,'no actual declared comparison operand type')
  if t==(1,False):
   need(op in ('eq_expr','ne_expr'),'unsupported boolean order comparison')
   q=prim('eq',f.val(x,t),f.val(y,t));return q if op=='eq_expr' else prim('not',q)
  return cmp(CMP[op],f.val(x,t),f.val(y,t))
 def transfer(bb,next):return [bind('state_predecessor',v(bb)),bind('state_pc',v(next))]
 blocks=[]
 for bb,rows in B.items():
  b=[];ps=[x for x in rows if x[0]=='phi'];phis+=len(ps)
  if ps:
   for prior in sorted(a['pred'][bb]):
    b.append(iff(prim('eq',ref('state_predecessor'),v(prior)),[bind('phi_'+f.slot(x[1]),f.val(dict(x[2])[prior],f.typeof(x[1])))for x in ps]))
   b.extend(bind(f.slot(x[1]),ref('phi_'+f.slot(x[1])))for x in ps)
  for x in rows:
   op=x[0]
   if op=='phi':continue
   if op=='assign':b.append(bind(f.slot(x[2]),assignment(*x[1:])))
   elif op=='call':
    _,name,d,args=x
    if name in builtins:
     need(len(args)==1 and f.typeof(d)==(32,True) and f.ssa_type(args[0])==(64,False),'exact builtin scalar call signature differs')
     t=(64,False); it=(32,True); scratch='bits_'+f.slot(d);dst=f.slot(d)
     zero=lit(t,0);one=lit(t,1);mask=lit(t,1<<63) if name=='__builtin_clzll' else one
     trap={'op':'int_binary','operator':'div','overflow':'checked','args':[lit(it,1),lit(it,0)]}
     b.extend([bind(scratch,f.val(args[0],t)),iff(cmp('eq',ref(scratch),zero),[bind(dst,trap)]),bind(dst,lit(it,0)),
      {'op':'activate','mode':'keep','cond':cmp('eq',{'op':'bit_binary','operator':'and','args':[ref(scratch),mask]},zero),'body':[
       bind(scratch,{'op':'shift','operator':'shl' if name=='__builtin_clzll' else 'lshr','count_policy':'checked','args':[ref(scratch),lit((32,False),1)]}),
       bind(dst,{'op':'int_binary','operator':'add','overflow':'checked','args':[ref(dst),lit(it,1)]})]}])
     calls.append({'block':bb,'builtin':name,'semantics':'defined nonzero u64; zero checked div-by-zero'})
     continue
    g=qualify(name);need(len(args)==len(g.params)and f.typeof(d)==g.returns,'exact actual scalar call signature differs '+name);edges=[{'port':g.port(k),'value':f.val(arg,t)}for (k,t),arg in zip(g.params,args)];b.append(bind(f.slot(d),{'op':'call','target':{'package':g.pkg,'version':'1','def':g.defid},'args':edges}));calls.append({'block':bb,'target':g.pkg+'@1::'+g.defid,'symbol':name,'owner_unit':g.unit})
   elif op=='branch':b.append(iff(branch(*x[1:4]),transfer(bb,x[4]),transfer(bb,x[5])))
   elif op=='goto':b.extend(transfer(bb,x[1]))
   elif op=='return':b.append(end(f.val(x[1],f.returns)))
  blocks.append(iff(prim('eq',ref('state_selection'),v(bb)),b))
 body.append(loop([bind('state_selection',ref('state_pc'))]+blocks))
 # Unreachable under verified closed CFG. Keep ordinary fall-through sentinel fail-closed.
 body.append(end({'op':'int_binary','operator':'div','overflow':'checked'if f.returns[1]else'wrap','args':[lit(f.returns,0),lit(f.returns,0)]}))
 d={'params':{f.port(k):typ(t)for k,t in f.params},'returns':typ(f.returns),'body':body};proof={'DefID':f.pkg+'@1::'+f.defid,'symbol':f.name,'linkage':f.link,'source_location':f.source,'parameters':[{'name':k,'portID':f.port(k),'type':typ(t)}for k,t in f.params],'cfg_blocks':len(B),'cfg_edges':sum(len(s)for s in a['succ'].values()),'actual_phi_nodes':phis,'parallel_phi_copies':True,'all_uses_dominated':True,'all_blocks_reachable':True,'actual_calls':calls,'compiler_local_slots':[{ 'ssa':n,'slot':f.slot(n),'type':typ(f.typeof(n)),'defined_at':a['defs'][n]}for n in sorted(a['defs'])]}
 return d,proof
def build(project,unitdata,entry):
 funcs=[]
 for unit,raw,ssa in unitdata:funcs.extend(parse_ssa(project,unit,ssa,parse_linkage(raw)))
 need(1<=len(funcs)<=128,'bounded actual scalar definition set');external={};packs={};rows=[]
 for f in funcs:
  if f.link=='extern':need(f.name not in external,'duplicate external symbol '+f.name);external[f.name]=f
 for f in funcs:
  d,p=lower(f,funcs,external);rows.append(p);q=packs.setdefault(f.pkg,{'id':f.pkg,'version':'1','exports':[],'defs':{}});need(f.defid not in q['defs'],'duplicate stable DefID');q['defs'][f.defid]=d
  if f.link=='extern':q['exports'].append(f.defid)
 need(entry in external,'entry not actual externally visible function');f=external[entry];g={'schema':'bind-bundle-v1','entry':{'package':f.pkg,'version':'1','def':f.defid},'packages':list(packs.values())};return g,{'schema':'gcc14-closed-scalar-ssa-source-map-v1','actual_functions':rows,'source_sha256':sha(can(g)),'program':project,'entry_symbol':entry,'scope':'explicit closed scalar LP64 GCC SSA/CFG; compiler temporaries and block IDs are not source stable, stable DefID/port IDs only'}

def split_sections(raw,pattern):
 parts=re.split(pattern,raw)
 need(not parts[0].strip() and len(parts)%2==1,'actual compiler section boundary')
 out={}
 for name,body in zip(parts[1::2],parts[2::2]):
  need(name not in out,'duplicate actual compiler function '+name);out[name]=body
 return out

def raw_semantics(part):
 nodes={}
 for m in re.finditer(r'(?m)^@(\d+)\s+(\w+)\s+(.*(?:\n[ \t]+[^\n]*)*)',part):
  need(m[1] not in nodes,'duplicate raw GCC node');nodes[m[1]]=(m[2],m[3])
 def get(n,k):
  m=re.search(r'\b'+re.escape(k)+r'\s*:\s*@(\d+)',nodes[n][1]);need(m,'actual GCC field '+k);return m[1]
 def name(n):
  need(nodes[n][0]=='identifier_node','actual GCC identifier')
  m=re.search(r'\bstrg:\s+(.+?)\s+lngt:',nodes[n][1]);need(m,'actual GCC identifier spelling');return m[1]
 def scalar(n):
  kind,a=nodes[n]
  if kind=='boolean_type':return (1,False)
  if kind!='integer_type':return None
  p=re.search(r'\bprec:\s+(\d+)',a);q=re.search(r'\bsign:\s+(signed|unsigned)\b',a)
  if not p or not q:return None
  t=(int(p[1]),q[1]=='signed')
  if t[0] not in (32,64):return None
  z=nodes[get(n,'size')];need(z[0]=='integer_cst' and re.search(r'\bint:\s*'+str(t[0])+r'\b',z[1]),'GCC integer storage width differs')
  return t
 types={}; non_scalars=set(); intrinsics=set()
 for n,(kind,a) in nodes.items():
  if kind=='type_decl':
   t=scalar(get(n,'type'));k=name(get(n,'name'))
   if t is None:non_scalars.add(k);continue
   need(k not in types or types[k]==t,'ambiguous actual scalar spelling '+k);types[k]=t
 need(not (set(types)&non_scalars),'ambiguous scalar and non-scalar raw type spelling')
 for n,(kind,a) in nodes.items():
  if kind!='function_decl':continue
  k=name(get(n,'name'))
  if k not in ('__builtin_clzll','__builtin_ctzll'):continue
  need(re.search(r'\bsrcp:\s+<built-in>:0\b',a) and 'body: undefined' in a,'not actual GCC builtin '+k)
  ft=get(n,'type');need(nodes[ft][0]=='function_type' and scalar(get(ft,'retn'))==(32,True),'actual GCC builtin return')
  pr=get(ft,'prms');need(nodes[pr][0]=='tree_list' and scalar(get(pr,'valu'))==(64,False),'actual GCC builtin arg')
  last=get(pr,'chan');need(nodes[last][0]=='tree_list' and nodes[get(last,'valu')][0]=='void_type' and 'chan:' not in nodes[last][1],'actual exact builtin arity')
  intrinsics.add(k)
 return types,intrinsics

def build_reachable(project,unitdata,entry):
 # Select functions by actual GCC function sections and direct selected call targets.
 # An unselected function never enters lowering, is not executed, and cannot supply an implicit host call.
 units={}; external={}; proof=[]
 for uid,raw,ssa in unitdata:
  link=parse_linkage(raw)
  rs=split_sections(raw,r'(?m)^;; Function ([A-Za-z_][A-Za-z_0-9]*) \(null\)\s*$')
  ss=split_sections(ssa,r'(?m)^;; Function ([A-Za-z_][A-Za-z_0-9]*) \([^\n]+\)\s*$')
  need(set(link)==set(rs)==set(ss),'actual AST and SSA declaration sets differ')
  units[uid]=(link,rs,ss)
  for k,(l,_) in link.items():
   if l=='extern':
    need(k not in external,'duplicate actual external symbol '+k); external[k]=(uid,k)
 need(entry in external,'entry not actual external symbol')
 todo=[external[entry]]; selected={}; builtin_map={}; type_maps={}
 while todo:
  uid,k=todo.pop()
  if (uid,k) in selected:continue
  link,rs,ss=units[uid]
  types,builtins=raw_semantics(rs[k])
  # GCC may omit type spellings of compiler-generated temporaries from original trees.
  # LP64 primitive names not aliases retain the existing pinned ABI contract.
  for n,t in TYPES.items():need(n not in types or types[n]==t,'official scalar ABI mismatch '+n)
  merged=dict(TYPES);merged.update(types)
  f,=parse_ssa(project,uid,';; Function '+k+' (selected)\n'+ss[k],{k:link[k]},{k:merged})
  need(f.returns!=(1,False) and all(t!=(1,False) for _,t in f.params),'boolean ABI outside selected scope')
  selected[uid,k]=f;builtin_map[uid,k]=builtins;type_maps[uid,k]=types
  for rows in f.blocks.values():
   for x in rows:
    if x[0]!='call':continue
    n=x[1]
    if n in builtins:
     need(not any(n in data[0] for data in units.values()),'builtin name is also an actual source definition '+n);continue
    if n in link:todo.append((uid,n))
    else:
     need(n in external,'unresolved actual selected call '+n);todo.append(external[n])
 funcs=list(selected.values());need(1<=len(funcs)<=128,'bounded reachable scalar definition set')
 ext={f.name:f for f in funcs if f.link=='extern'};packs={}
 for f in funcs:
  d,p=lower(f,funcs,ext,builtin_map[f.unit,f.name]);p['official_scalar_spellings']={k:typ(t)for k,t in sorted(type_maps[f.unit,f.name].items())};proof.append(p)
  q=packs.setdefault(f.pkg,{'id':f.pkg,'version':'1','exports':[],'defs':{}});q['defs'][f.defid]=d
  if f.link=='extern':q['exports'].append(f.defid)
 f=ext[entry];g={'schema':'bind-bundle-v1','entry':{'package':f.pkg,'version':'1','def':f.defid},'packages':list(packs.values())}
 return g,{'schema':'gcc14-reachable-scalar-ssa-source-map-v1','actual_functions':proof,'source_sha256':sha(can(g)),'program':project,'entry_symbol':entry,'unselected':[uid+'::'+k for uid,(link,_,_) in units.items() for k in link if (uid,k) not in selected],'scope':'explicit selected closed scalar LP64 GCC SSA/CFG; stable DefID and port IDs only'}
