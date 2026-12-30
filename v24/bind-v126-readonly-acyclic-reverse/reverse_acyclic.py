"""Detached proof-first acyclic target for exact ordinary readonly two-span graph.
Requires real current check/translate/independent IR. Not a Gate or native target.
"""
import argparse,hashlib,json,os,pathlib,re,stat,sys,types
from dataclasses import dataclass
P=pathlib.Path
BASE_SHA='bd77c765d2e4e8339ba0abfecc42dc0b6cf86f5d38d57be59b81b21e3198d2d2'
CLI_SHA='5e40b9e4f93ef6ba10f4f685d9e5c8a3321e8842a9fe69403b06d372f0446bc7'
DIRECT_SHA='1378c7c0149a4f1781533c9b468ab185611653cff2f4728b3a9b7745dd8dc769'
NORMALIZE_SHA='b3f3f75e4a2f5e8dbadacc9f0335735098c647c2abf20fc6efaa1ed014c28dd9'
DIRECT_PINS={'standard_direct_large.py':'2cd8e8ccbeb450fc5507bad493c531cadbbaacde67ecbd85c42b8db574bb0d08','standard_large_project.py':'8313dd3fe0b03535e23ed60cfecf8d9e7e023bb624f6d8be8a1fe4fd667644ae','standard_bundle_nodes.py':'64d4dac83c8a11438666f7174a74e1655f1946e088c3319b3ccf0e2e06dde9f9','standard_semantic_nodes.py':'4fb2c2ad4e7f5f5d18c95469705245e2a4f24524fd0f3b2fb4e96d2c5098e4c8'}
sha=lambda b:hashlib.sha256(b).hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def exact(x,keys):need(type(x)is dict and set(x)==set(keys),'unexpected graph/contract shape')
U32={'kind':'int','bits':32,'signed':False};U64={'kind':'int','bits':64,'signed':False};I64={'kind':'int','bits':64,'signed':True};SPAN={'list':{'kind':'int','bits':8,'signed':False}}
WIDTH={32:2**32-1,64:2**64-1,0:2**63-1}
C_TYPE={32:'unsigned int',64:'unsigned long',0:'unsigned long'}
KEYWORDS=set('auto break case char const continue default do double else enum extern float for goto if inline int long register restrict return short signed sizeof static struct switch typedef union unsigned void volatile while alignas alignof bool false true nullptr static_assert typeof typeof_unqual'.split())
def name(x):return type(x)is str and re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*',x) and x not in KEYWORDS
def ref(n):return {'op':'ref','id':n}
def ident(s):return sha(s.encode())[:32]
@dataclass(frozen=True)
class V:
 typ:int
 lo:int
 hi:int
 c:str
 # If non-null, the mathematical value is exactly current data length + a.
 a:int|None=None
 def __post_init__(self):
  need(self.typ in WIDTH and 0<=self.lo<=self.hi<=WIDTH[self.typ],'unproved scalar defined range')
 def withc(self,c):return V(self.typ,self.lo,self.hi,c,self.a)
 def refine(self,L):
  if self.a is None:return self
  return V(self.typ,max(self.lo,L[0]+self.a),min(self.hi,L[1]+self.a),self.c,self.a)
 def report(self):return {'type':self.typ,'lo':self.lo,'hi':self.hi,'length_plus':self.a}
def typ(t):return next((n for n,k in ((32,U32),(64,U64),(0,I64)) if can(t)==can(k)),None)
def const(t,n):return V(t,n,n,str(n)+('u' if t==32 else 'ul'))
def fit(t,lo,hi,c,a=None):return V(t,lo,hi,c,a)
def full(t,c):return V(t,0,WIDTH[t],c)
def stable_contract(g,m):
 exact(m,('schema','project_id','unit_id','symbol','table','data','length','seed','table_extent','max_data_length','port_ids','memory_precondition'))
 need(m['schema']=='bind-c-acyclic-readonly-contract-v1' and all(name(m[k]) for k in ('project_id','unit_id','symbol','table','data','length','seed')),'explicit C identifiers')
 names=[m[k]for k in ('table','data','length','seed')]
 need(len(set(names+[m['symbol']]))==5 and m['symbol']!='main','distinct ordinary C identifiers')
 need(type(m['table_extent'])is int and m['table_extent']==256 and type(m['max_data_length'])is int and m['max_data_length']==4096 and m['memory_precondition']=='initialized readable unchanged during call; readonly alias allowed','explicit finite C domain')
 exact(g,('entry','invoke_encoding','next_port_serial','packages','port_encoding','retired_fields','retired_ports','role_scope','schema','types'))
 need(g['schema']=='bind-standard-bundle-v0.1' and g['port_encoding']=='direct-static-v1' and g['invoke_encoding']=='named-callable-compat-v1' and g['types']==g['retired_fields']==g['retired_ports']=={} and g['role_scope']==[],'ordinary checked pure root')
 pkg='C.'+m['project_id']+'.'+m['unit_id'];fid='def_'+ident('C.|'+m['project_id']+'|external|extern|'+m['symbol'])
 need(can(g['entry'])==can({'package':pkg,'version':'1','def':fid}) and len(g['packages'])==1,'actual C-compatible identity')
 p=g['packages'][0];exact(p,('id','version','defs','exports'));need(p['id']==pkg and p['version']=='1' and set(p['defs'])=={fid} and p['exports']==[fid],'one checked exported root')
 f=p['defs'][fid];exact(f,('body','ports','returns','port_display_order'))
 q=m['port_ids'];exact(q,('table','data','seed'))
 need(all(type(x)is str and re.fullmatch(r'port:[1-9][0-9]*',x) for x in q.values())and len(set(q.values()))==3 and set(f['ports'])==set(q.values()) and can(f['returns'])==can(U32),'exact stable checked C port signature')
 for k,pid in q.items():
  r=f['ports'][pid];exact(r,('name','abi_name','type'))
  need(r['abi_name']=='p_'+ident(fid+'|port|'+m[k]) and can(r['type'])==can(U32 if k=='seed'else SPAN),'checked C Port ABI identity')
 return f,pkg+'@1::'+fid

def prove(g,m,base):
 f,fid=stable_contract(g,m)
 class Codec(base.Projection):
  # Only reuse old exact block/terminator/phi structural decoding.
  # Do NOT use old origin-dependent constructor, parse, val or renderer.
  pass
 c=object.__new__(Codec);c.locals={};c.blocks={}
 body=f['body'];need(type(body)is list and 8<=len(body)<=128,'bounded dispatcher')
 v=base.v;bind=base.bind;prim=base.prim;act=base.act;lit=base.lit
 need(can(body[:4])==can([bind('state_pc',v(2)),bind('state_predecessor',v(0)),bind('state_selection',v(0)),bind('bounds_reject',lit(U32,0))]),'exact dispatch initializers')
 ports=m['port_ids']
 for i,k,n,op in ((4,'table',256,'ne'),(5,'data',4096,'gt')):
  pid=ports[k];need(can(body[i])==can(act(prim(op,prim('len',ref(pid)),v(n)),[c.bad(pid)])),'exact checked contract guard')
 prefix='bindv'
 while any(m[k].startswith(prefix)for k in ('table','data','length','seed','symbol')):prefix+='x'
 var={}
 for row in body[6:-2]:
  exact(row,('op','target','value'));n=row['target'];need(row['op']=='bind' and type(n)is str and re.fullmatch(r'(?:phi_)?ssa_[0-9a-f]{32}',n) and n not in c.locals,'exact local slot')
  if can(row['value'])==can(v(0)):t=0
  else:t,z=base.typed_literal(row['value']);need(z==0,'exact zero scaffolding')
  c.locals[n]=t;var[n]=prefix+str(len(var))
 loop=body[-2];exact(loop,('op','mode','cond','body'))
 need(loop['op']=='activate'and loop['mode']=='keep'and can(loop['cond'])==can(v(True))and can(loop['body'][0])==can(bind('state_selection',ref('state_pc')))and can(body[-1])==can({'op':'end','value':lit(U32,0)}),'exact state dispatcher')
 for row in loop['body'][1:]:
  exact(row,('op','mode','cond','body'));need(row['op']=='activate' and row['mode']=='once','exact dispatcher block')
  k=c.compare_pattern(row['cond'],'state_selection');need(k not in c.blocks,'unique dispatch block')
  c.blocks[k]=c.block(k,row['body'])
 B=c.blocks;need(2 in B and len(B)<=32,'bounded actual CFG')
 pred={k:set()for k in B}
 for k,b in B.items():
  for t in b['targets']:need(t in B,'closed actual CFG');pred[t].add(k)
 need(not pred[2],'entry has predecessor')
 for k,b in B.items():
  if b['phi']:need(set(b['phi'])==pred[k] and k!=2,'exact phi predecessor coverage')
 seen=set()
 def graph(k,path):
  need(k not in path,'cycle outside acyclic scope')
  if k in seen:return
  for t in B[k]['targets']:graph(t,path|{k})
  seen.add(k)
 graph(2,set());need(seen==set(B) and sum(b['term'][0]=='branch'for b in B.values())<=1,'all blocks reachable; at most one conditional')
 ledger=[{'contract_guard':'table length exactly256','proved':True},{'contract_guard':'data length <=4096','proved':True}]
 def length(z,L):
  for k,pid in ports.items():
   if k!='seed' and can(z)==can(prim('len',ref(pid))):
    return V(0,*L,m['length'],0)if k=='data'else const(0,256)
  raise ValueError('exact known span length required')
 def value(z,E,L,path,depth=0):
  need(depth<=20 and type(z)is dict,'bounded expression')
  op=z.get('op')
  def child(x):return value(x,E,L,path,depth+1)
  if op=='const_int':
   t,n=base.typed_literal(z);return const(t,n)
  if op=='const':
   return const(0,base.number(z))
  if op=='ref':
   exact(z,('op','id'));n=z['id']
   if n==ports['seed']:return full(32,m['seed'])
   need(n in E and not n.startswith('phi_'),'local not definitely assigned on every reached path: '+str(n))
   return E[n].refine(L)
  if op=='prim':
   if z.get('name')=='len':return length(z,L)
   exact(z,('op','name','args'));need(z['name']=='add'and len(z['args'])==2,'only checked nonnegative logical offset addition')
   a,b=map(child,z['args']);need(a.typ==b.typ==0 and a.hi+b.hi<=WIDTH[0],'checked offset arithmetic may overflow')
   rel=a.a+b.lo if a.a is not None and b.lo==b.hi else b.a+a.lo if b.a is not None and a.lo==a.hi else None
   return fit(0,a.lo+b.lo,a.hi+b.hi,'('+a.c+' + '+b.c+')',rel)
  if op=='cast_int':
   exact(z,('op','to','mode','value'));t=typ(z['to']);need(t in WIDTH,'unsigned/nonnegative offset cast only')
   x=z['value']
   if type(x)is dict and x.get('op')=='prim' and x.get('name')=='get':
    exact(x,('op','name','args'));need(len(x['args'])==2 and t==32 and z['mode']=='checked','exact widened byte load')
    p,i=x['args'];idx=child(i);need(idx.typ==0,'exact checked logical i64 offset')
    k=next((k for k in ('table','data')if can(p)==can(ref(ports[k]))),None);need(k is not None,'exact stable readonly span input')
    good=idx.hi<=255 if k=='table'else idx.hi<L[0] or(idx.a is not None and idx.a<0)
    need(good,'unproved strict byte index bound: '+str(path)+' '+str(k))
    ledger.append({'path':path,'index_port':ports[k],'index':idx.report(),'length_domain':list(L),'strict_bound':True})
    return V(32,0,255,'(unsigned int)'+m[k]+'['+idx.c+']')
   a=child(x);cc='('+C_TYPE[t]+')('+a.c+')'
   if z['mode']=='checked':
    need(a.hi<=WIDTH[t],'checked cast may overflow');return fit(t,a.lo,a.hi,cc,a.a)
   need(z['mode']=='wrap' and a.typ in (32,64) and t in (32,64),'no signed/wrapping offset cast')
   return fit(t,a.lo,a.hi,cc,a.a)if a.hi<=WIDTH[t]else full(t,cc)
  if op in ('int_binary','bit_binary'):
   exact(z,('op','operator','args')+(('overflow',)if op=='int_binary'else ()));need(len(z['args'])==2,'binary arity')
   a,b=map(child,z['args']);t=a.typ;k=z['operator'];need(t==b.typ and t in (32,64),'same unsigned type')
   signs={'add':'+','sub':'-','mul':'*','div':'/','mod':'%','and':'&','or':'|','xor':'^'}
   need(k in signs,'unsupported operator');cc='('+a.c+' '+signs[k]+' '+b.c+')';rel=None
   if op=='bit_binary':
    need(k in ('and','or','xor'),'bit operator')
    return fit(t,0,min(a.hi,b.hi),cc)if k=='and'else full(t,cc)
   need(k in ('add','sub','mul','div','mod')and z['overflow']in ('wrap','checked'),'typed unsigned arithmetic')
   if k=='add':
    lo,hi=a.lo+b.lo,a.hi+b.hi
    if a.a is not None and b.lo==b.hi:rel=a.a+b.lo
    elif b.a is not None and a.lo==a.hi:rel=b.a+a.lo
   elif k=='sub':
    lo,hi=a.lo-b.hi,a.hi-b.lo
    if a.a is not None and b.lo==b.hi:rel=a.a-b.lo
   elif k=='mul':lo,hi=a.lo*b.lo,a.hi*b.hi
   else:
    need(b.lo>0,'unproved nonzero divisor')
    lo,hi=(a.lo//b.hi,a.hi//b.lo)if k=='div'else(0,min(a.hi,b.hi-1))
   if lo>=0 and hi<=WIDTH[t]:return fit(t,lo,hi,cc,rel)
   need(z['overflow']=='wrap','checked arithmetic may overflow')
   # A wholly single-wrapped interval has an exact mathematical image.
   # This is NOT valid for an interval crossing the wrap boundary.
   modulus=WIDTH[t]+1
   if modulus<=lo<=hi<2*modulus:
    return fit(t,lo-modulus,hi-modulus,cc,None if rel is None else rel-modulus)
   return full(t,cc)
  raise ValueError('unsupported or unproved scalar expression '+str(op))
 def branch(z,E,L,path):
  exact(z,('op','operator','args'));need(z['op']=='int_compare'and len(z['args'])==2,'exact typed comparison')
  a,b=[value(x,E,L,path)for x in z['args']];k=z['operator'];sy={'eq':'==','ne':'!=','lt':'<','le':'<=','gt':'>','ge':'>='}
  need(k in sy and a.typ==b.typ and a.typ in (32,64),'exact unsigned comparison')
  # Refine only the exact affine L+c versus constant. No guessed predicate.
  if b.a is not None and a.lo==a.hi and a.a is None:
   a,b=b,a;k={'eq':'eq','ne':'ne','lt':'gt','le':'ge','gt':'lt','ge':'le'}[k]
  def refine(truth):
   q=k if truth else {'eq':'ne','ne':'eq','lt':'ge','le':'gt','gt':'le','ge':'lt'}[k]
   lo,hi=L
   if a.a is not None and b.a is None and b.lo==b.hi:
    n=b.lo-a.a
    if q=='eq':lo,hi=max(lo,n),min(hi,n)
    elif q=='ne':
     if n==lo:lo+=1
     elif n==hi:hi-=1
    elif q=='lt':hi=min(hi,n-1)
    elif q=='le':hi=min(hi,n)
    elif q=='gt':lo=max(lo,n+1)
    elif q=='ge':lo=max(lo,n)
   # Deny vacuous proof/rendering: both arms must have a nonempty domain.
   need(lo<=hi,'unreachable branch outside initial scope');return lo,hi
  return a.c+' '+sy[k]+' '+b.c,refine(True),refine(False)
 def walk(k,prior,E,L,path):
  b=B[k];path=path+[k];E=dict(E);code=[]
  def assign(n,z,location):
   need(n in c.locals and not n.startswith('phi_'),'exact ordinary business local')
   a=value(z,E,L,location);need(a.typ==c.locals[n],'local checked type mismatch')
   code.append(var[n]+' = '+a.c+';');E[n]=a.withc(var[n])
   ledger.append({'path':location,'assigned':n,'range':a.report(),'length_domain':list(L)})
  if b['phi']:
   need(prior in b['phi'],'actual incoming phi predecessor')
   staged=[]
   for n,z in b['phi'][prior]:
    a=value(z,E,L,path+['phi',n]);need(a.typ==c.locals[n],'exact phi type')
    staged.append((n,a));code.append(var[n]+' = '+a.c+';')
   for (n,a),(d,t) in zip(staged,b['copies']):
    need(n==t,'exact phi parallel commit')
    code.append(var[d]+' = '+var[n]+';');E[d]=a.withc(var[d])
    ledger.append({'path':path,'phi_predecessor':prior,'assigned':d,'range':a.report(),'length_domain':list(L)})
  for i,z in enumerate(b['ops']):
   location=path+[i]
   if z.get('op')=='bind':
    exact(z,('op','target','value'));assign(z['target'],z['value'],location)
   else:
    # Only actual compiler offset guard whose exact trap is proved unreachable.
    exact(z,('op','mode','cond','body'));q=z['cond'];exact(q,('op','name','args'))
    need(z['op']=='activate'and z['mode']=='once'and q['op']=='prim'and q['name']=='gt'and len(q['args'])==2,'unproved statement/guard')
    idx=value(q['args'][0],E,L,location);n=length(q['args'][1],L)
    pid=next((pid for key,pid in ports.items()if key!='seed'and can(q['args'][1])==can(prim('len',ref(pid)))),None)
    need(pid is not None and can(z['body'])==can([c.bad(pid)])and idx.typ==0 and (idx.hi<=n.lo or(n.a==0 and idx.a is not None and idx.a<=0)),'unproved one-past offset guard')
    ledger.append({'path':location,'guard_port':pid,'index':idx.report(),'length_domain':list(L),'one_past_proved':True})
  term=b['term']
  if term[0]=='goto':return code+walk(term[1],k,E,L,path)
  if term[0]=='return':
   a=value(term[1],E,L,path+['return']);need(a.typ==32,'exact unsigned32 return');return code+['return '+a.c+';']
  test,yes,no=branch(term[1],E,L,path+['branch'])
  return code+['if ('+test+') {']+['    '+x for x in walk(term[2],k,E,yes,path)]+['} else {']+['    '+x for x in walk(term[3],k,E,no,path)]+['}']
 # Empty assigned set deliberately refuses reliance on synthetic zero slots:
 # each path must assign before use, including common join paths separately.
 code=walk(2,None,{},(0,4096),[])
 decl=[C_TYPE[t]+' '+var[n]+';'for n,t in c.locals.items()]
 sig='unsigned int '+m['symbol']+'(const unsigned char '+m['table']+'[256], const unsigned char *'+m['data']+', unsigned long '+m['length']+', unsigned int '+m['seed']+')'
 text='\n'.join(['/* Bind current graph defined-domain C projection. LP64 unsigned32/64.',' * table 256 readable initialized bytes; data length <=4096 readable bytes.',' * Readonly stable during call, may alias; caller supplies valid memory.',' */',sig,'{']+['    '+z for z in decl+code]+['}',''])
 return text.encode(),{'function_id':fid,'ports':ports,'cfg_sha256':sha(can(B)),'blocks':len(B),'paths_proved_independently':1+sum(b['term'][0]=='branch'for b in B.values()),'proof':ledger,'ordinary_source_not_business_accepted':True}

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for k in ('kit','cli','base','borrowed5','source','contract','output'):p.add_argument('--'+k,type=P,required=True)
 for k in ('expect-source-sha','expect-contract-sha'):p.add_argument('--'+k,required=True)
 a=p.parse_args()
 try:
  # Source-only generic target is tied to the same exact reviewed V116
  # original checker/toolchain, not arbitrary caller executable.
  root,cli,basepath,h,src,con,out=[getattr(a,k).absolute() for k in ('kit','cli','base','borrowed5','source','contract','output')]
  need(root.resolve()==root and cli.parent.parent==root and cli.name=='bind' and out.parent.resolve()==out.parent and out.parent.is_dir() and not os.path.lexists(out) and not out.is_relative_to(root),'exact local toolchain and fresh detached output')
  # Capture bounded regular bytes ourselves BEFORE importing the old codec.
  # Execute only the exact captured source bytes, not a second path open or
  # a potentially unrelated bytecode cache. No import on unverified bytes.
  need(basepath.resolve()==basepath and basepath.name=='reverse_readonly.py','exact old structural codec path')
  fd=os.open(basepath,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
  try:
   st=os.fstat(fd);cap=1024*1024
   identity=lambda x:(x.st_dev,x.st_ino,x.st_mode,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
   need(stat.S_ISREG(st.st_mode)and 0<=st.st_size<=cap,'bounded regular old structural codec')
   with os.fdopen(fd,'rb',closefd=False)as f:raw=f.read(cap+1)
   need(len(raw)==st.st_size and identity(st)==identity(os.fstat(fd))==identity(basepath.lstat())and basepath.resolve()==basepath and sha(raw)==BASE_SHA,'exact old codec bytes/identity')
  finally:os.close(fd)
  sys.dont_write_bytecode=True
  base=types.ModuleType('v154_exact_codec');base.__file__=str(basepath)
  exec(compile(raw,str(basepath),'exec'),base.__dict__)
  watched={basepath:(raw,identity(st))}
  def lock(q,digest,cap):
   r=base.capture(q,cap);need(sha(r[0])==digest,'exact input/component SHA mismatch: '+q.name);watched[q]=r;return r[0]
  need(base.capture(basepath,1024*1024)==watched[basepath],'old codec changed after exact captured import')
  lock(cli,CLI_SHA,8*1024*1024);lock(root/'bind-v37-flow-fix/bind-core-flow-fix',base.CORE,8*1024*1024)
  lock(cli.parent/'direct_translation_candidate.py',DIRECT_SHA,1024*1024)
  lock(cli.parent/'normalize_translation_candidate.py',NORMALIZE_SHA,1024*1024)
  for n,v in DIRECT_PINS.items():lock(cli.parent/n,v,1024*1024)
  for n,v in base.BORROWED5.items():lock(h/n,v,1024*1024)
  for n,v in {"bind-v93-freestanding-width-object/freestanding_admission.py":"286d5dc1a060a715063eed297c270114f581f0801db396882333ff59aa99ca80","bind-native-scalar-next/src/abi64.py":"fffb9c49c142ecba5aa7650dc68ea01f7fd50b3931f66d9385673527aa3a9d3a"}.items():lock(root/n,v,1024*1024)
  s=lock(src,a.expect_source_sha,1024*1024);m=lock(con,a.expect_contract_sha,64*1024)
  g=json.loads(s,object_pairs_hook=base.unique);contract=json.loads(m,object_pairs_hook=base.unique)
  need(can(g)==s and can(contract)==m,'exact canonical source/contract')
  f,fid=stable_contract(g,contract)
  sys.path.insert(0,str(h));import borrowed5_source_admission as admission,borrowed5_admission as inner
  need(P(admission.__file__).absolute()==h/'borrowed5_source_admission.py'and P(inner.__file__).absolute()==h/'borrowed5_admission.py','exact actual helper modules')
  ir,r=admission.prepare(root,cli,src,a.expect_source_sha)
  need(r['ok'] is True and r['current_preflight_business_accepted'] is False and r['native_artifact_created'] is False and r['source_sha256']==a.expect_source_sha and r['function_id']==fid and r['checked_ir_sha256']==sha(ir),'actual current whole checked independent IR')
  checked=r['ports_by_stable_id'];need(len(checked)==3 and {x['port_id']for x in checked}==set(f['ports']) and all(x['abi_name']==f['ports'][x['port_id']]['abi_name']and can(x['type'])==can(f['ports'][x['port_id']]['type'])for x in checked),'actual checked PortID bijection')
  text,proof=prove(g,contract,base)
  need(all(base.capture(q,len(v[0]))==v for q,v in watched.items()),'input/checker identity changed')
  proof.update(source_sha256=sha(s),contract_sha256=sha(m),checked_ir_sha256=sha(ir),c_source_sha256=sha(text),source_authority_modified=False,original_c_body_read=False,ok=True)
  # Proof assembled before any exclusive output publication.
  receipt=can(proof)
  with out.open('xb') as f:f.write(text);f.flush();os.fsync(f.fileno())
  print(receipt.decode())
 except Exception as e:
  print(can({'ok':False,'error':str(e),'source_authority_modified':False}).decode());raise SystemExit(1)
if __name__=='__main__':main()
