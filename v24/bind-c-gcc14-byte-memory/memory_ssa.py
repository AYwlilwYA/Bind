"""Explicit bounded byte-region memory profile, based on fresh official GCC14 SSA.
Ordinary persistent region values represent closed C byte objects; no numerical pointer addresses.
"""
import re,collections,json,pathlib,sys,hashlib
from dataclasses import dataclass
import scalar_base as S
from scalar_base import need,Refuse,can,sha,ident,ref,v,bind,end,prim,cast,iff,loop,CMP,AR,BIT,SH,parse_linkage
I64='i64';U8={'kind':'int','bits':8,'signed':False};U32={'kind':'int','bits':32,'signed':False};U64={'kind':'int','bits':64,'signed':False};BOOL='bool';UNIT='unit';PTR={'record':{'region':I64,'offset':I64}};REGION={'record':{'alive':BOOL,'bytes':{'list':U8},'init':{'list':BOOL}}};MEM={'list':REGION};RW='ptr_rw';RO='ptr_ro';VOID='void';MEM_P='C.ByteMemory';MEM_V='1';MEM_SLOT='memory_state';MEM_PORT='memory'
TYPES={**S.TYPES,'unsigned char':(8,False),'signed char':(8,True),'u8':(8,False),'const u8':(8,False),'size_t':(64,False),'sizetype':(64,False),'u8 *':RW,'unsigned char *':RW,'const u8 *':RO,'const unsigned char *':RO,'void':VOID};TYPEPAT='(?:'+'|'.join(sorted(map(re.escape,TYPES),key=len,reverse=True))+')';NAME=S.NAME;SCALAR_TOKEN=S.VALUE;MEM_TOKEN=r'(?:\*'+NAME+r'(?:\(D\))?|'+NAME+r'\['+SCALAR_TOKEN+r'\])';OPERAND=r'(?:'+MEM_TOKEN+r'|&'+NAME+r'|'+SCALAR_TOKEN+r')';MAX_REGION=1024;MAX_REGIONS=8;MAX_TOTAL=4096
isptr=lambda t:t in (RW,RO);isscalar=lambda t:isinstance(t,tuple);type_of=lambda t:PTR if isptr(t)else UNIT if t==VOID else S.typ(t)
def lit(t,x):return S.lit(t,x)
def record(**fields):return {'op':'record','fields':fields}
def get(a,k):return prim('get',a,v(k))
def lst(*xs):return {'op':'list','items':list(xs)}
def mcall(n,**args):return {'op':'call','target':{'package':MEM_P,'version':'1','def':n},'args':[{'port':k,'value':z}for k,z in args.items()]}
def pairptr(i,o):return record(region=i,offset=o)
def resulttype(t):return {'record':{'memory':MEM,'value':type_of(t)}}
def default(t):return pairptr(v(-1),v(0))if isptr(t)else v(None)if t==VOID else lit(t,0)
def fn(params,ret,body):return {'params':params,'returns':ret,'body':body}
def bad(t):return prim('get',lst(t),v(1))
def make_helpers():
 d={}
 d['add']=fn({'memory':MEM,'pointer':PTR,'delta':U64},PTR,[bind('r',prim('get',ref('memory'),get(ref('pointer'),'region'))),bind('o',get(ref('pointer'),'offset')),bind('n',prim('len',get(ref('r'),'bytes'))),iff(prim('or',prim('not',get(ref('r'),'alive')),prim('or',prim('lt',ref('o'),v(0)),prim('gt',ref('o'),ref('n')))),[bind('bad_bounds',mcall('bounds_failure')),end(pairptr(v(-1),v(0)))]),bind('left',prim('sub',ref('n'),ref('o'))),iff(S.cmp('gt',ref('delta'),cast(ref('left'),U64,'checked')),[bind('bad_bounds',mcall('bounds_failure')),end(pairptr(v(-1),v(0)))]),end(pairptr(get(ref('pointer'),'region'),prim('add',ref('o'),cast(ref('delta'),I64,'checked'))))])
 d['read']=fn({'memory':MEM,'pointer':PTR},U8,[bind('r',prim('get',ref('memory'),get(ref('pointer'),'region'))),bind('o',get(ref('pointer'),'offset')),iff(prim('not',get(ref('r'),'alive')),[end(bad(lit((8,False),0)))]),iff(prim('not',prim('get',get(ref('r'),'init'),ref('o'))),[end(mcall('uninitialized_read'))]),end(prim('get',get(ref('r'),'bytes'),ref('o')))])
 d['bounds_failure']=fn({},U8,[end(bad(lit((8,False),0)))])
 d['uninitialized_read']=fn({},U8,[end(bad(lit((8,False),0)))])
 d['require_extent']=fn({'memory':MEM,'pointer':PTR,'extent':U64},BOOL,[bind('p',mcall('add',memory=ref('memory'),pointer=ref('pointer'),delta=ref('extent'))),end(v(True))])
 d['write']=fn({'memory':MEM,'pointer':PTR,'value':U8},MEM,[bind('i',get(ref('pointer'),'region')),bind('r',prim('get',ref('memory'),ref('i'))),bind('o',get(ref('pointer'),'offset')),iff(prim('not',get(ref('r'),'alive')),[bind('bad_bounds',mcall('bounds_failure')),end(ref('memory'))]),bind('bytes',prim('put',get(ref('r'),'bytes'),ref('o'),ref('value'))),bind('init',prim('put',get(ref('r'),'init'),ref('o'),v(True))),end(prim('put',ref('memory'),ref('i'),record(alive=v(True),bytes=ref('bytes'),init=ref('init'))))])
 d['end_region']=fn({'memory':MEM,'region':I64},MEM,[bind('r',prim('get',ref('memory'),ref('region'))),iff(prim('not',get(ref('r'),'alive')),[bind('bad_bounds',mcall('bounds_failure')),end(ref('memory'))]),end(prim('put',ref('memory'),ref('region'),record(alive=v(False),bytes=get(ref('r'),'bytes'),init=get(ref('r'),'init'))))])
 return {'id':MEM_P,'version':'1','exports':sorted(d),'defs':d}
@dataclass
class Func:
 project:str;unit:str;name:str;link:str;returns:object;params:list;declared:dict;arrays:dict;blocks:dict;source:str;access:dict;raw_proof:dict
 @property
 def pkg(self):return 'C.'+self.project+'.'+self.unit
 @property
 def defid(self):return 'def_'+ident('C.|'+self.project+'|'+('external'if self.link=='extern'else self.unit)+'|'+self.link+'|'+self.name)
 def port(self,n):return 'p_'+ident(self.defid+'|port|'+n)
 def slot(self,n):return 'ssa_'+ident(self.defid+'|compiler-local|'+n)
 def typeof(self,n):
  q=n.removesuffix('(D)')
  if q in self.declared:return self.declared[q]
  m=re.fullmatch(r'(.+)_[0-9]+',q);need(m and m.group(1)in self.declared,'missing actual typed SSA declaration: '+self.name+' '+n);return self.declared[m.group(1)]
 def paramof(self,n):
  need(n.endswith('(D)'),'expected GCC default definition');q=n[:-3];m=re.fullmatch(r'(.+)_[0-9]+',q);need(m and m.group(1) in dict(self.params),'undefined nonparameter SSA default: '+n);return m.group(1)
 def scalar_type(self,n):return None if re.fullmatch(r'-?[0-9]+',n)else self.typeof(n)
 def array_index(self,n):
  m=re.fullmatch(r'('+NAME+r')\[('+SCALAR_TOKEN+r')\]',n);need(m and m.group(1)in self.arrays,'unadmitted direct array object/index '+n);return m.groups()
 def pointer_type(self,n):
  if n.startswith('&'):need(n[1:]in self.arrays,'address of non-stack-byte-array '+n);return RW
  t=self.typeof(n);need(isptr(t),'not actual typed byte pointer '+n);return t
 def value(self,n,t):
  if n.startswith('&'):
   need(isptr(t)and n[1:]in self.arrays,'array address used outside byte pointer profile '+n);return pairptr(v(list(self.arrays).index(n[1:])),v(0))
  if re.fullmatch(r'-?[0-9]+',n):need(isscalar(t),'integer literal for noninteger type');return lit(t,int(n))
  nt=self.typeof(n);need(nt==t or (t==RO and nt==RW),'actual SSA operand type differs '+self.name+' '+n+' '+str(nt)+' vs '+str(t));return ref(self.port(self.paramof(n))if n.endswith('(D)')else self.slot(n))
 def ptr_operand(self,n):
  if n.startswith('*'):return self.value(n[1:],self.pointer_type(n[1:]))
  a,i=self.array_index(n);it=self.scalar_type(i)or(64,False);need(isscalar(it),'noninteger direct stack array index');return mcall('add',memory=ref(MEM_SLOT),pointer=self.value('&'+a,RW),delta=cast(self.value(i,it),U64,'checked'))
 def memory_type(self,n):
  if n.startswith('*'):return self.pointer_type(n[1:])
  self.array_index(n);return RW

def official_type_proofs(raw):
 sections=re.split(r'(?m)^;; Function ([A-Za-z_][A-Za-z0-9_]*) \(null\)\s*$',raw)[1:];proof={}
 for name,part in zip(sections[0::2],sections[1::2]):
  nodes={m.group(1):(m.group(2),m.group(3))for m in re.finditer(r'(?m)^@(\d+)\s+(\w+)\s+(.*(?:\n[ \t]+[^\n]*)*)',part)}
  def field(id,k):
   if id not in nodes:return None
   m=re.search(r'(?<![A-Za-z0-9_])'+re.escape(k)+r'\s*:\s*@(\d+)',nodes[id][1]);return m.group(1)if m else None
  def integer_type(id):
   if id not in nodes or nodes[id][0]!='integer_type':return None
   q=re.search(r'\bprec:\s+(\d+)',nodes[id][1]);r=re.search(r'\bsign:\s+(signed|unsigned)',nodes[id][1]);return (int(q.group(1)),r.group(1)=='signed')if q and r else None
  def ident_name(id):
   if id not in nodes or nodes[id][0]!='identifier_node':return None
   q=re.search(r'\bstrg:\s+(.*?)\s+lngt:',nodes[id][1]);return q.group(1)if q else None
  aliases=collections.defaultdict(set);shifts=[]
  for id,(kind,body)in nodes.items():
   if kind=='type_decl':
    n=ident_name(field(id,'name'));t=integer_type(field(id,'type'))
    if n in ('u8','size_t','sizetype'):need(t is not None,'actual alias is not scalar integer '+n);aliases[n].add(t)
   if kind=='integer_type':
    n=ident_name(field(id,'name'))
    if n in ('u8','size_t','sizetype'):aliases[n].add(integer_type(id))
   if kind=='lshift_expr'and integer_type(field(id,'type'))==(8,True):
    l=field(id,'op 0');r=field(id,'op 1');a=field(l,'op 0');need(l in nodes and nodes[l][0]=='nop_expr'and integer_type(field(l,'type'))==(8,True)and integer_type(field(a,'type'))==(8,False)and r in nodes and nodes[r][0]=='integer_cst','actual GCC narrow signed-byte raw shift proof absent');q=re.search(r'\bint:\s+([1-7])\b',nodes[r][1]);need(q,'actual narrow raw literal count');shifts.append(int(q.group(1)))
  expected={'u8':(8,False),'size_t':(64,False),'sizetype':(64,False)}
  for n,vv in aliases.items():need(vv=={expected[n]},'actual GCC alias width/sign differs '+n+' '+str(vv))
  proof[name]={'aliases':{n:list(expected[n])for n in aliases},'actual_raw_narrow_shift_literal_counts':shifts}
 return proof
def parse_ssa(project,unit,raw,link,raw_proofs):
 sections=re.split(r'(?m)^;; Function ([A-Za-z_][A-Za-z0-9_]*) \([^\n]+\)\s*$',raw)[1:];out=[]
 for name,s in zip(sections[0::2],sections[1::2]):
  lines=[l.strip()for l in s.splitlines()if l.strip()and not l.strip().startswith('// predicted unlikely by early return (on trees) predictor.')];attrs=[]
  while lines and lines[0].startswith('__attribute__'):
   l=lines.pop(0);need(l in ('__attribute__((const))','__attribute__((always_inline))')or re.fullmatch(r'__attribute__\(\(access \("\^[0-9]+\[[0-9]+\]", \)\)\)',l),'unsupported GCC function attr '+l);attrs.append(l)
  m=re.fullmatch(r'('+TYPEPAT+r') '+re.escape(name)+r' \((.*)\)',lines.pop(0));need(m,'closed byte-memory typed signature '+name);ret=TYPES[m.group(1)];need(not isptr(ret),'pointer return/lifetime escape unsupported');params=[]
  for a in m.group(2).split(', ')if m.group(2)else[]:
   q=re.fullmatch(r'('+TYPEPAT+r') ('+NAME+r')',a);need(q and TYPES[q.group(1)]!=VOID,'actual scalar/byte pointer named parameter '+a);params.append((q.group(2),TYPES[q.group(1)]))
  need(lines.pop(0)=='{','GCC SSA body');decl=dict(params);arrays={};B={};bb=None
  while lines:
   l=lines.pop(0)
   if l=='}':need(not lines,'unexpected compiler tail');break
   if l.startswith('<bb '):
    q=re.fullmatch(r'<bb (\d+)> :',l);need(q and int(q.group(1))not in B,'unique compiler CFG block');bb=int(q.group(1));B[bb]=[];continue
   if bb is None:
    q=re.fullmatch(r'(?:u8|unsigned char) ('+NAME+r')\[([1-9][0-9]*)\];',l)
    if q:
     n,k=q.groups();need(n not in decl and n not in arrays and 1<=int(k)<=MAX_REGION,'bounded unique byte stack array');arrays[n]=int(k);continue
    q=re.fullmatch(r'('+TYPEPAT+r') ('+NAME+r');',l);need(q and q.group(2)not in decl and q.group(2)not in arrays and TYPES[q.group(1)]!=VOID,'unsupported actual typed local '+l);decl[q.group(2)]=TYPES[q.group(1)];continue
   need(not B[bb]or B[bb][-1][0]not in('branch','goto','return'),'statement after terminator '+l)
   if l.startswith('# gimple_phi <'):
    q=re.fullmatch(r'# gimple_phi <(.+)>',l);need(q,'malformed phi');p=q.group(1).split(', ');incoming=[]
    for x in p[1:]:
     m=re.fullmatch(r'('+SCALAR_TOKEN+r')\((\d+)\)',x);need(m,'malformed actual phi edge '+x);incoming.append((int(m.group(2)),m.group(1)))
    need(all(x[0]=='phi'for x in B[bb]),'noninitial phi');B[bb].append(('phi',p[0],incoming));continue
   if l.startswith('gimple_assign <'):
    q=re.fullmatch(r'gimple_assign <constructor, ('+NAME+r'), \{CLOBBER\(eos\)\}, NULL, NULL>',l)
    if q:need(q.group(1)in arrays,'clobber of non-stack-object');B[bb].append(('clobber',q.group(1)));continue
    q=re.fullmatch(r'gimple_assign <([^,]+), ('+MEM_TOKEN+r'|'+NAME+r'), ('+OPERAND+r'), ('+OPERAND+r'|NULL), NULL>',l);need(q,'unsupported actual memory gimple_assign '+l);op,d,a,b=q.groups();
    if re.fullmatch(MEM_TOKEN,d):B[bb].append(('store',op,d,a,b))
    else:B[bb].append(('assign',op,d,a,b))
    continue
   if l.startswith('gimple_call <'):
    q=re.fullmatch(r'gimple_call <('+NAME+r'), ('+NAME+r')(?:, (.*))?>',l);need(q,'direct known byte-memory call '+l);args=q.group(3).split(', ')if q.group(3)else[];need(all(re.fullmatch(OPERAND,x)for x in args),'unsupported call argument');B[bb].append(('call',q.group(1),q.group(2),args));continue
   if l.startswith('gimple_cond <'):
    q=re.fullmatch(r'gimple_cond <([^,]+), ('+SCALAR_TOKEN+r'), ('+SCALAR_TOKEN+r'), NULL, NULL>',l);need(q and q.group(1)in CMP,'unsupported scalar condition '+l);need(len(lines)>=3,'missing actual compiler conditional targets');a=lines.pop(0);e=lines.pop(0);b=lines.pop(0);m=re.fullmatch(r'goto <bb (\d+)>; \[INV\]',a);n=re.fullmatch(r'goto <bb (\d+)>; \[INV\]',b);need(m and n and e=='else','actual branch targets');B[bb].append(('branch',q.group(1),q.group(2),q.group(3),int(m.group(1)),int(n.group(1))));continue
   if l.startswith('goto <bb '):q=re.fullmatch(r'goto <bb (\d+)>; \[INV\]',l);need(q,'unsupported goto');B[bb].append(('goto',int(q.group(1))));continue
   if l.startswith('gimple_return <'):
    q=re.fullmatch(r'gimple_return <('+SCALAR_TOKEN+r'|NULL)>',l);need(q,'ordinary scalar/unit return');B[bb].append(('return',q.group(1)));continue
   if re.fullmatch(r'gimple_label <<L\d+>>',l):continue
   raise Refuse('unsupported actual GCC byte memory statement: '+l)
  need(name in link and B and min(B)==2,'actual compiler function/linkage/block entry');need(len(B)<=256 and sum(map(len,B.values()))<=8192 and len(decl)<=4096,'bounded compiler CFG');need(len(arrays)<=MAX_REGIONS and sum(arrays.values())<=MAX_TOTAL,'bounded stack byte objects');ks=list(B)
  for i,k in enumerate(ks):
   if not B[k]or B[k][-1][0]not in('branch','goto','return'):
    need(i+1<len(ks),'unterminated final block');B[k].append(('goto',ks[i+1]))
  l,loc=link[name];access={}
  for attr in attrs:
   q=re.fullmatch(r'__attribute__\(\(access \("\^([0-9]+)\[([0-9]+)\]", \)\)\)',attr)
   if q:
    i,k=map(int,q.groups());need(i<len(params)and isptr(params[i][1])and 1<=k<=MAX_REGION,'actual compiler access extent invalid');access[params[i][0]]=k
  need(name in raw_proofs,'actual raw compiler type evidence absent');pr=raw_proofs[name];original_section=s
  for alias in ('u8','size_t','sizetype'):
   if re.search(r'\b'+alias+r'\b',original_section):need(alias in pr['aliases'],'GCC SSA alias lacks original raw type evidence '+alias)
  out.append(Func(project,unit,name,l,ret,params,decl,arrays,B,loc,access,pr))
 need(len(out)==raw.count(';; Function ')and {x.name for x in out}==set(link),'actual compiler function set differs');return out

def analyze(f):
 B=f.blocks;pred={k:set()for k in B};succ={};d={};orig={}
 for bb,rows in B.items():
  for i,x in enumerate(rows):
   dst=x[1]if x[0]=='phi'else x[2]if x[0]in('assign','call')and x[2]!='NULL'else None
   if dst is not None:need(dst not in d and not dst.endswith('(D)'),'non-SSA destination '+dst);f.typeof(dst);d[dst]=(bb,i);orig[dst]=x
  z=rows[-1];ss={z[4],z[5]}if z[0]=='branch'else{z[1]}if z[0]=='goto'else set();need(ss<=set(B),'outside actual compiler CFG');succ[bb]=ss
  for k in ss:pred[k].add(bb)
 need(not pred[2],'unexpected entry backedge');seen={2};todo=[2]
 while todo:
  k=todo.pop();z=succ[k]-seen;seen|=z;todo+=list(z)
 need(seen==set(B),'unreachable compiler CFG outside profile');dom={k:({2}if k==2 else set(B))for k in B};changed=True
 while changed:
  changed=False
  for k in B:
   if k==2:continue
   need(pred[k],'nonentry block without predecessor');z={k}|set.intersection(*(dom[i]for i in pred[k]))
   if z!=dom[k]:dom[k]=z;changed=True
 def use(n,bb,i):
  if n=='NULL'or re.fullmatch(r'-?[0-9]+',n):return
  if n.startswith('&'):need(n[1:]in f.arrays,'address of undeclared stack byte array');return
  if n.startswith('*'):n=n[1:];need(isptr(f.typeof(n)),'dereference not typed byte pointer')
  elif '['in n:_,n=f.array_index(n)
  if re.fullmatch(r'-?[0-9]+',n):return
  if n.endswith('(D)'):f.paramof(n);f.typeof(n);return
  need(n in d,'SSA use without actual definition '+n);a,j=d[n];need(a in dom[bb]and(a!=bb or j<i),'actual SSA use not dominated '+f.name+' '+n)
 for bb,rows in B.items():
  for i,x in enumerate(rows):
   op=x[0]
   if op=='phi':
    p=x[2];need(len({k for k,vv in p})==len(p)and {k for k,vv in p}==pred[bb],'phi predecessor mismatch');t=f.typeof(x[1]);
    for k,n in p:use(n,k,len(B[k]));f.value(n,t)
   else:
    ns=x[3:5]if op=='assign'else x[2:5]if op=='store'else x[3]if op=='call'else x[2:4]if op=='branch'else[x[1]]if op=='return'else[]
    for n in ns:use(n,bb,i)
 return {'pred':pred,'succ':succ,'defs':d,'orig':orig,'dom':dom}

def lower(f,funcs,ext,is_entry):
 a=analyze(f);B=f.blocks;need(len({f.slot(n)for n in a['defs']})==len(a['defs'])and len({f.port(k)for k,t in f.params})==len(f.params),'stable ID hash collision');need(is_entry or not f.arrays,'stack byte arrays only within selected scalar root activation');need(not is_entry or all(isscalar(t)for k,t in f.params),'root pointer args forbidden: no external memory authority');need(f.returns!=VOID or not is_entry,'scalar root required');need(not is_entry or f.arrays,'finite byte memory root must own at least one stack byte object')
 # Admit root-lifetime arrays only. Each concrete GCC CLOBBER(eos) must be once,
 # dominate all returns, and have no memory-using continuation or control cycle.
 # Nested/repeated scope arrays are refused rather than reusing dead storage.
 def reach(k):
  seen=set();q=list(a['succ'][k])
  while q:
   n=q.pop()
   if n in seen:continue
   seen.add(n);q+=list(a['succ'][n])
  return seen
 for obj in f.arrays:
  hits=[(bb,i)for bb,rr in B.items()for i,x in enumerate(rr)if x[0]=='clobber'and x[1]==obj];need(len(hits)==1,'exact once terminal GCC stack lifetime required '+obj);bb,i=hits[0];tail=reach(bb);need(bb not in tail,'stack lifetime ends inside actual CFG cycle');need(all(bb in a['dom'][k]for k,rr in B.items()if rr[-1][0]=='return'),'stack clobber must dominate all returns');
  for x in B[bb][i+1:]+[z for k in tail for z in B[k]]:need(x[0]not in('store','call')and not(x[0]=='assign'and x[1]in('mem_ref','pointer_plus_expr')),'memory continuation after stack lifetime ends')
 if is_entry:
  state=lst(*(record(alive=v(True),bytes=lst(*(lit((8,False),0)for _ in range(n))),init=lst(*(v(False)for _ in range(n))))for n in f.arrays.values()))
 else:state=ref(MEM_PORT)
 body=[bind(MEM_SLOT,state),bind('state_pc',v(2)),bind('state_predecessor',v(0)),bind('state_selection',v(0))];phis=0;calls=[];narrow_shifts=[];remaining_raw_narrow=list(f.raw_proof['actual_raw_narrow_shift_literal_counts']);stores=0;loads=0;ptradds=0;clobbers=0
 for n,k in f.access.items():body.append(bind('required_extent_'+f.port(n),mcall('require_extent',memory=ref(MEM_SLOT),pointer=ref(f.port(n)),extent=lit((64,False),k))))
 for n in sorted(a['defs']):body.append(bind(f.slot(n),default(f.typeof(n))))
 for bb,rows in B.items():
  for x in rows:
   if x[0]=='phi':body.append(bind('phi_'+f.slot(x[1]),default(f.typeof(x[1]))))
 def qualify(n):
  local=[x for x in funcs if x.unit==f.unit and x.name==n];need(len(local)<=1,'ambiguous same-unit source symbol');g=local[0]if local else ext.get(n);need(g is not None,'unknown actual direct function symbol '+n);need(not g.arrays and g!=f,'call to root stack activation or recursive direct function outside bounded profile');return g
 # All intermediate returned memory is immediately rebound before extracting scalar value.
 for bb,rows in B.items():
  for i,x in enumerate(rows):
   if x[0]=='call':g=qualify(x[1]);body.append(bind(f'call_{bb}_{i}',record(memory=ref(MEM_SLOT),value=default(g.returns))))
 def assignment(op,d,x,y):
  nonlocal loads,ptradds
  t=f.typeof(d)
  if op=='mem_ref':
   need(t==(8,False) and y=='NULL'and re.fullmatch(MEM_TOKEN,x),'actual byte load required');loads+=1;return mcall('read',memory=ref(MEM_SLOT),pointer=f.ptr_operand(x))
  if op=='pointer_plus_expr':
   need(isptr(t)and y!='NULL','typed byte pointer add required');xt=f.pointer_type(x);need(not(t==RW and xt==RO),'cannot cast away pointer const');yt=f.scalar_type(y)or(64,False);need(isscalar(yt),'actual pointer delta integer');need(not re.fullmatch(r'-?[0-9]+',y)or 0<=int(y)<=MAX_REGION,'negative/excessive literal pointer delta outside forward byte region profile');ptradds+=1;return mcall('add',memory=ref(MEM_SLOT),pointer=f.value(x,xt),delta=cast(f.value(y,yt),U64,'checked'))
  if op in('ssa_name','integer_cst','var_decl','parm_decl'):
   need(y=='NULL','unexpected assignment third operand');return f.value(x,t)
  if op=='nop_expr':
   need(y=='NULL'and not x.startswith('&')and not re.fullmatch(r'-?[0-9]+',x),'explicit typed actual cast');xt=f.typeof(x)
   if isptr(t)or isptr(xt):need(isptr(t)and isptr(xt)and not(t==RW and xt==RO),'no address/integer cast or cast-away const');return f.value(x,xt)
   return cast(f.value(x,xt),type_of(t),'wrap')
  need(isscalar(t),'unsupported operation on pointer or unit '+op)
  if op=='negate_expr':need(y=='NULL','unexpected unary');return {'op':'int_binary','operator':'sub','overflow':'checked'if t[1]else'wrap','args':[lit(t,0),f.value(x,t)]}
  if op=='bit_not_expr':need(y=='NULL','unexpected unary');return {'op':'bit_unary','operator':'not','args':[f.value(x,t)]}
  if op in AR|BIT:
   need(y!='NULL','missing binary operand');vs=[f.value(x,t),f.value(y,t)];return {'op':'int_binary','operator':AR[op],'overflow':'checked'if t[1]else'wrap','args':vs}if op in AR else {'op':'bit_binary','operator':BIT[op],'args':vs}
  if op in SH:
   need(y!='NULL','missing shift count');yt=f.scalar_type(y);count=lit((32,False),int(y))if yt is None else cast(f.value(y,yt),U32,'checked')
   if op=='lshift_expr'and t[1]:
    # Explicit GCC narrow signed byte representation: only a bit-preserving conversion
    # of unsigned byte and literal count 1..7. Source C defined-input scope retained.
    z=a['orig'].get(x);need(t==(8,True)and z is not None and z[0]=='assign'and z[1]=='nop_expr'and f.scalar_type(z[3])==(8,False)and re.fullmatch('[1-7]',y)and int(y)in remaining_raw_narrow,'signed left shift outside exact GCC narrow unsigned-byte IR shape');remaining_raw_narrow.remove(int(y));narrow_shifts.append({'dest':d,'source':x,'actual_unsigned_byte':z[3],'literal_count':int(y)});return cast({'op':'shift','operator':'shl','count_policy':'checked','args':[cast(f.value(x,t),U8,'wrap'),count]},type_of(t),'wrap')
   return {'op':'shift','operator':'ashr'if op=='rshift_expr'and t[1]else SH[op],'count_policy':'checked','args':[f.value(x,t),count]}
  raise Refuse('unsupported actual typed GCC memory assignment '+op)
 def cond(op,x,y):
  t=f.scalar_type(x)or f.scalar_type(y);need(isscalar(t),'pointer comparisons not admitted');return S.cmp(CMP[op],f.value(x,t),f.value(y,t))
 def transfer(bb,n):return [bind('state_predecessor',v(bb)),bind('state_pc',v(n))]
 blocks=[]
 for bb,rows in B.items():
  b=[];ps=[x for x in rows if x[0]=='phi'];phis+=len(ps)
  if ps:
   for prior in sorted(a['pred'][bb]):b.append(iff(prim('eq',ref('state_predecessor'),v(prior)),[bind('phi_'+f.slot(x[1]),f.value(dict(x[2])[prior],f.typeof(x[1])))for x in ps]))
   b.extend(bind(f.slot(x[1]),ref('phi_'+f.slot(x[1])))for x in ps)
  for i,x in enumerate(rows):
   op=x[0]
   if op=='phi':continue
   if op=='assign':b.append(bind(f.slot(x[2]),assignment(*x[1:])))
   elif op=='store':
    _,aop,d,s,y=x;need(aop in('ssa_name','integer_cst','var_decl','parm_decl')and y=='NULL'and f.memory_type(d)==RW,'actual writable byte pointer store required');stores+=1;b.append(bind(MEM_SLOT,mcall('write',memory=ref(MEM_SLOT),pointer=f.ptr_operand(d),value=f.value(s,(8,False)))))
   elif op=='clobber':clobbers+=1;b.append(bind(MEM_SLOT,mcall('end_region',memory=ref(MEM_SLOT),region=v(list(f.arrays).index(x[1])))))
   elif op=='call':
    _,name,d,args=x;g=qualify(name);need(len(args)==len(g.params)and ((d=='NULL'and g.returns==VOID)or(d!='NULL'and f.typeof(d)==g.returns)),'exact actual direct-call result/arity');edges=[{'port':MEM_PORT,'value':ref(MEM_SLOT)}]
    for (k,t),arg in zip(g.params,args):
     if isptr(t):val=f.value(arg,t)
     else:
      xt=f.scalar_type(arg)
      if xt is not None and xt!=t:
       need(t in((8,False),(8,True))and xt==(32,True),'only actual GCC ABI-promoted byte arg');val=cast(f.value(arg,xt),type_of(t),'wrap')
      else:val=f.value(arg,t)
     edges.append({'port':g.port(k),'value':val})
    tmp=f'call_{bb}_{i}';b.append(bind(tmp,{'op':'call','target':{'package':g.pkg,'version':'1','def':g.defid},'args':edges}));b.append(bind(MEM_SLOT,get(ref(tmp),'memory')))
    if d!='NULL':b.append(bind(f.slot(d),get(ref(tmp),'value')))
    calls.append({'block':bb,'target':g.pkg+'@1::'+g.defid,'symbol':name,'owner_unit':g.unit,'one_shared_memory_state':True})
   elif op=='branch':b.append(iff(cond(*x[1:4]),transfer(bb,x[4]),transfer(bb,x[5])))
   elif op=='goto':b.extend(transfer(bb,x[1]))
   elif op=='return':
    value=v(None)if x[1]=='NULL'and f.returns==VOID else f.value(x[1],f.returns);b.append(end(value if is_entry else record(memory=ref(MEM_SLOT),value=value)))
  blocks.append(iff(prim('eq',ref('state_selection'),v(bb)),b))
 body.append(loop([bind('state_selection',ref('state_pc'))]+blocks));body.append(bind('invalid_cfg',mcall('bounds_failure')));body.append(end(default(f.returns)if is_entry else record(memory=ref(MEM_SLOT),value=default(f.returns))))
 ps={f.port(k):type_of(t)for k,t in f.params};ps=ps if is_entry else {MEM_PORT:MEM,**ps};d={'params':ps,'returns':type_of(f.returns)if is_entry else resulttype(f.returns),'body':body};proof={'DefID':f.pkg+'@1::'+f.defid,'symbol':f.name,'linkage':f.link,'source_location':f.source,'parameters':[{'name':k,'portID':f.port(k),'source_type':str(t),'type':type_of(t)}for k,t in f.params],'cfg_blocks':len(B),'cfg_edges':sum(len(s)for s in a['succ'].values()),'actual_phi_nodes':phis,'all_uses_dominated':True,'parallel_phi_copies':True,'actual_calls':calls,'actual_stack_regions':[{ 'name':k,'region_index':i,'extent':n}for i,(k,n)in enumerate(f.arrays.items())],'actual_compiler_access_extents':f.access,'official_raw_type_proof':f.raw_proof,'actual_byte_stores':stores,'actual_byte_loads':loads,'actual_pointer_additions':ptradds,'actual_lifetime_ends':clobbers,'terminal_root_lifetime_proven':bool(f.arrays),'narrow_signed_byte_bit_shifts':narrow_shifts,'compiler_slots':[{'ssa':n,'id':f.slot(n),'type':type_of(f.typeof(n))}for n in sorted(a['defs'])]};return d,proof

def build(project,unitdata,entry):
 funcs=[]
 for unit,raw,ssa in unitdata:funcs.extend(parse_ssa(project,unit,ssa,parse_linkage(raw),official_type_proofs(raw)))
 need(1<=len(funcs)<=128,'bounded actual function set');ext={};packs={};rows=[]
 for f in funcs:
  if f.link=='extern':need(f.name not in ext,'duplicate external C symbol');ext[f.name]=f
 need(entry in ext,'actual external scalar root absent');root=ext[entry]
 for f in funcs:
  d,p=lower(f,funcs,ext,f is root);rows.append(p);q=packs.setdefault(f.pkg,{'id':f.pkg,'version':'1','exports':[],'defs':{}});need(f.defid not in q['defs'],'duplicate actual stable definition');q['defs'][f.defid]=d
  if f.link=='extern':q['exports'].append(f.defid)
 # Root stack only; no cycles anywhere in admitted direct function closure.
 ed={x['DefID']:[y['target']for y in x['actual_calls']]for x in rows};seen=set();active=set()
 def visit(k):
  need(k not in active,'recursive call outside bounded stack-byte profile');
  if k in seen:return
  active.add(k)
  for t in ed[k]:visit(t)
  active.remove(k);seen.add(k)
 for k in ed:visit(k)
 g={'schema':'bind-bundle-v1','entry':{'package':root.pkg,'version':'1','def':root.defid},'packages':list(packs.values())+[make_helpers()]};return g,{'schema':'gcc14-closed-byte-memory-ssa-map-v1','actual_functions':rows,'source_sha256':sha(can(g)),'entry_symbol':entry,'scope':'fixed finite root-lifetime stack byte regions, borrowed pointer identity/offset, nonnegative pointer additions, alive and initialized state, no raw address/escape/recursion/host','max_region':MAX_REGION,'max_regions':MAX_REGIONS,'max_total_bytes':MAX_TOTAL,'signed_narrow_bit_shift_defined_c_inputs_only':True}
