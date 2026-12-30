"""Narrow actual GCC14 selected structured-state lowering using original SSA
grammar, dominance/phi checker, and existing readonly leaf lowering.
No C text parser, arbitrary address, host effects or new core primitive.
"""
import pathlib,re,sys,json,hashlib,argparse,collections
P=pathlib.Path
D=P(__file__).resolve().parent.parent
sys.path[:0]=[str(D/'c-structured-state-next'),str(D/'translate')]
import gcc_structured_layout as L
import readonly_codec_calls_v2 as R
U8=R.U8;U32=R.U32;U64=R.U64;I32=R.I32
ARG='struct_arg_ro';STATE='struct_params_rw';CELL='struct_cell_rw';BOOL='bool'
SUPPORTED={U8,U32,U64,I32}
def need(q,m):
 if not q:raise ValueError(m)
def projection(M,raw,ssa,layout,project,unit):
 # Only explicit annotated structured operations normalized to the exact
 # previous parser's scalar/byte syntax. Preserve every actual CFG op,
 # destination and actual use. Field names encoded from raw identity proof;
 # projected analysis uses object pointer on each field access.
 field_by_line={x['actual']:x for x in layout['actual_ssa_field_operations']}
 seen=collections.Counter();lines=[]
 for line in ssa.splitlines():
  x=line.strip();op=field_by_line.get(x)
  if op:
   seen[x]+=1;k=op['kind'];f=op['field'].replace('.','__')
   if k=='read':line=f"  gimple_assign <field_read__{f}, {op['dest']}, {op['object']}, NULL, NULL>"
   elif k=='write':line=f"  gimple_assign <field_write__{f}, *{op['object']}, {op['value']}, NULL, NULL>"
   elif k=='alias':
    index=layout['actual_aliases'][op['object']]['index_ssa']
    line=f"  gimple_assign <field_address__{f}, {op['object']}, {index}, NULL, NULL>"
   else:raise ValueError('unknown structured op')
  elif x=='gimple_call <memcmp, _6, _5, "BDB1", 4>':
   line='  gimple_call <memcmp, _6, _5, 4>'
  elif x=='gimple_cond <eq_expr, _2, 0B, NULL, NULL>':
   line='  gimple_cond <eq_expr, _2, 0, NULL, NULL>'
  elif x=='// predicted unlikely by continue predictor.':continue
  else:need('->'not in x and '0B'not in x and '"BDB1"'not in x,'unrecognized structured/pointer/literal SSA use')
  lines.append(line)
 need(set(seen)==set(field_by_line)and all(v==1 for v in seen.values()),'each actual field occurrence mapped exactly once')
 projected='\n'.join(lines)+'\n'
 oldtypes,oldpat,oldisptr=M.TYPES,M.TYPEPAT,M.isptr
 try:
  M.TYPES={**oldtypes,'uint8_t':U8,'uint64_t':U64,'const uint8_t *':M.RO,
           'const struct BindCArg *':ARG,'struct Params *':STATE,'struct Cell *':CELL,'_Bool':BOOL}
  M.TYPEPAT='(?:'+'|'.join(sorted(map(re.escape,M.TYPES),key=len,reverse=True))+')'
  M.isptr=lambda t:oldisptr(t)or t in (ARG,STATE,CELL)
  f=M.parse_ssa(project,unit,projected,M.parse_linkage(raw),M.official_type_proofs(raw))
  need(len(f)==1 and f[0].name=='params_decode','exact selected compiler function');f=f[0]
  a=M.analyze(f)
 finally:M.TYPES,M.TYPEPAT,M.isptr=oldtypes,oldpat,oldisptr
 need(f.returns==I32 and f.params==[('a',ARG),('x',STATE)] and not f.arrays and not f.access,'exact admitted structured root signature')
 return f,a,projected
def raw_memcmp_proof(raw):
 r=L.Raw(raw);decls=[i for i,(k,_)in r.nodes.items()if k=='function_decl'and r.named(i)=='memcmp']
 need(len(decls)==1,'actual unique raw memcmp declaration');dec=decls[0];b=r.nodes[dec][1]
 need(re.search(r'\bsrcp:\s+string\.h:',b)and re.search(r'\bbody:\s+undefined\b',b)and re.search(r'\blink:\s+extern\b',b),'actual system memcmp external declaration only')
 calls=[]
 for i,(k,_)in r.nodes.items():
  if k!='call_expr':continue
  f=r.field(i,'fn')
  if r.kind(f)=='addr_expr'and r.field(f,'op 0')==dec:calls.append(i)
 need(len(calls)==1,'actual único declared memcmp call')
 c=calls[0];a0=r.field(c,'0');a1=r.field(c,'1');a2=r.field(c,'2')
 need(r.kind(a0)=='nop_expr'and r.kind(r.field(a0,'op 0'))=='component_ref','actual input member argument')
 need(r.kind(a1)=='nop_expr','actual literal pointer conversion');z=r.field(a1,'op 0');need(r.kind(z)=='addr_expr','actual literal address');lit=r.field(z,'op 0')
 need(r.kind(lit)=='string_cst'and re.search(r'\bstrg:\s+BDB1\s+lngt:\s+5\b',r.nodes[lit][1]) and r.integer(a2)==4,'actual four-byte literal argument, no NUL included')
 return {'raw_external_decl':dec,'raw_call':c,'raw_literal':lit,'literal_bytes':4,'raw_system_header':'string.h','no_host_call':True}

def loop_invariants(f,a):
 # Selected proof obligations over the actual compiler CFG; not a second
 # implementation or an optimizer. Every checked guard below is a real
 # actual SSA edge and every phi predecessor is already independently
 # proven by original analysis. If code generation changes, refuse until
 # an updated proof is supplied, not silently infer unrestricted C.
 B=f.blocks
 def has(b,*xs):need(all(x in B[b]for x in xs),'actual invariant required SSA witness block '+str(b))
 def branch(b,op,x,y,t,z):need(B[b][-1]==('branch',op,x,y,t,z),'actual invariant branch edge '+str(b))
 branch(2,'ne_expr','_1','3',7,3);branch(3,'eq_expr','_2','0',7,4)
 branch(4,'le_expr','_3','5',7,5);branch(5,'gt_expr','_4','16384',7,6)
 need({2,3,4,5}<=a['dom'][6],'actual memcmp dominated by nonnull and 6<=size<=16384')
 has(8,('call','le','n_46',['_8','2']),('assign','integer_cst','p_47','6','NULL'))
 branch(8,'gt_expr','n_46','32',9,10)
 has(10,('assign','integer_cst','i_50','0','NULL'))
 has(29,('phi','p_37',[(10,'p_47'),(28,'p_36')]),('phi','i_38',[(10,'i_50'),(28,'i_69')]))
 branch(29,'lt_expr','i_38','n_46',11,30)
 branch(11,'ge_expr','p_37','_9',12,13)
 has(13,('assign','ssa_name','p.47_11','p_37','NULL'),('assign','plus_expr','p_53','p.47_11','1'),('assign','field_address__Params__values','v_52','i_38','NULL'))
 branch(16,'le_expr','_17','7',17,18)
 has(16,('assign','minus_expr','_17','_16','p_53'))
 has(18,('call','le','_20',['_19','8']),('assign','plus_expr','p_67','p_53','8'))
 branch(21,'le_expr','_24','3',22,23)
 has(21,('assign','minus_expr','_24','_23','p_53'))
 has(23,('call','le','len_56',['_26','4']),('assign','plus_expr','p_57','p_53','4'),('assign','minus_expr','_28','_27','p_57'))
 branch(23,'gt_expr','len_56','_28',24,25)
 has(25,('assign','pointer_plus_expr','_30','_29','p_57'),('store','field_write__Cell__bytes','*v_52','_30','NULL'),('store','field_write__Cell__size','*v_52','len_56','NULL'),('assign','plus_expr','p_60','p_57','len_56'))
 has(28,('phi','p_36',[(14,'p_53'),(18,'p_67'),(25,'p_60'),(26,'p_60')]),('assign','plus_expr','i_69','i_38','1'))
 need(a['pred'][29]=={10,28} and a['pred'][28]=={14,18,25,26},'actual complete loop predecessor proof')
 for b in (4,5,11,16,21,23):
  for x in B[b]:
   if x[0]=='assign' and x[1]=='field_read__BindCArg__size':need(x[3]=='a_44(D)','same readonly size formal on actual proof')
 need({10,29,11}<=a['dom'][13] and 13 in a['dom'][16] and 13 in a['dom'][21]and 21 in a['dom'][23]and 23 in a['dom'][25],'actual guarded index/read/update dominance')
 return {'entry_header':'nonnull, 6<=size<=16384 on decoding path','loop_base':'p=6<=size, i=0, n<=32','loop_header':'p<=size, 0<=i<=n<=32; body i<n','tag_read':'p<size then p+1<=size, i<32','integer_branch':'size-p53>=8 then p67<=size','payload_branch':'size-p53>=4 then p57<=size; len<=size-p57 then p60<=size','backedge':'all four p predecessors <=size; i+1<=n<=32','one_past_pointer':'p57==size only if len==0; empty slice not dereference','original_unsigned_subtraction_nonwrap':True,'actual_witnesses_verified':True,'runtime_invalid_domain_guards_retained':True}

def emit(M,f,a,layout,callees):
 ref,v,bind,end,prim,cast,iff,loop=M.ref,M.v,M.bind,M.end,M.prim,M.cast,M.iff,M.loop
 rec=lambda **x:{'op':'record','fields':x}
 gt=lambda x,k:prim('get',x,v(k))
 T=M.S.typ;lit=M.lit;INT=M.I64
 ptrtype={'record':{'region':INT,'offset':INT}}
 celltype={'record':{'tag':T(U8),'bits':T(U64),'bytes':ptrtype,'size':T(U64)}}
 stype={'record':{'n':T(U64),'values':{'list':celltype}}}
 rtype={'record':{'status':T(I32),'state':stype}}
 xport=f.port('x');aport=f.port('a')
 atype={'record':{'kind':T(U32),'present':'bool','size':T(U64),'data':{'list':T(U8)}}}
 data=gt(ref(aport),'data');lens=prim('len',data)
 def bad():return bind('state_reject',prim('get',data,lens))
 def slot(n):return f.slot(n)
 need(len({slot(n)for n in a['defs']})==len(a['defs']),'stable local identity collision')
 def scalar(n,t):
  need(t in SUPPORTED,'exact fixed scalar type')
  if re.fullmatch(r'-?[0-9]+',n):return lit(t,int(n))
  need(f.typeof(n)==t and not n.endswith('(D)'),'actual typed scalar SSA')
  return ref(slot(n))
 def offset(n):
  need(f.typeof(n)==M.RO and not n.endswith('(D)'),'exact admitted readonly byte SSA pointer')
  return ref(slot(n))
 def ptr(n):return v(-1)if n=='0'else offset(n)
 def idx(n):need(f.typeof(n)==CELL,'actual selected local Cell array index alias');return ref(slot(n))
 def cell(n):return prim('get',ref('state_cells'),idx(n))
 def value(n,t):return scalar(n,t)if t in SUPPORTED else offset(n)if t==M.RO else ref(slot(n))if t in (CELL,BOOL)else (_ for _ in ()).throw(ValueError('unsupported phi type'))
 # No arbitrary address/escape: all byte pointer definitions must be a
 # proved input member/forward offset, or selected field load dominated
 # by its exact current typed write to the same local alias. Cell pointers
 # only arise by exact selected array-member address, never copied/stored.
 pointer_defs={n:x for n,x in a['orig'].items()if f.typeof(n)==M.RO}
 alias_defs={n:x for n,x in a['orig'].items()if f.typeof(n)==CELL}
 need(len(alias_defs)==len(layout['actual_aliases'])==1,'exact selected finite cell alias')
 for n,x in alias_defs.items():need(x[0]=='assign'and x[1]=='field_address__Params__values'and n in layout['actual_aliases'],'actual scoped local cell alias origin')
 writes=[];reads=[]
 for bb,rr in f.blocks.items():
  for i,x in enumerate(rr):
   if x[0]=='store'and x[1]=='field_write__Cell__bytes':writes.append((bb,i,x))
   if x[0]=='assign'and x[1]=='field_read__Cell__bytes':reads.append((bb,i,x))
 need(len(writes)==len(reads)==1,'one actual bytes field store/read scoped witness')
 wb,wi,w=writes[0];rb,ri,r=reads[0]
 need(w[2]=='*'+r[3]and wb in a['dom'][rb]and (wb!=rb or wi<ri),'same actual indexed alias and dominating pointer store')
 # Strong narrow control: sole read block has sole predecessor store block;
 # no intervening write/escape or rebind. Input pointer origins are acyclic.
 need(a['pred'][rb]=={wb},'exact no-intervening path to readonly pointer field load')
 need(all(x[0]!='store' or (x[1]=='field_write__Cell__size' and x[2]==w[2]) for x in f.blocks[wb][wi+1:]+f.blocks[rb][:ri]),'only nonaliasing typed size field write before byte field load')
 pending=dict(pointer_defs);origins={}
 while pending:
  moved=False
  for n,x in list(pending.items()):
   op=x[1];u=x[3]
   if op=='field_read__BindCArg__data':need(u.endswith('(D)')and f.paramof(u)=='a','actual readonly input root');origins[n]='input-or-null'
   elif op=='pointer_plus_expr':
    if u not in origins:continue
    origins[n]='input-offset'
   elif op=='field_read__Cell__bytes':
    if w[3] not in origins:continue
    need(origins[w[3]]=='input-offset','actual dominating stored input span origin');origins[n]='input-offset'
   else:raise ValueError('unsupported actual pointer origin '+op)
   pending.pop(n);moved=True
  need(moved,'unresolved actual pointer origin')
 # Every actual use of memcmp result must be exact zero/nonzero branch,
 # since normalized scalar result is 0 or 1, not original sign/magnitude.
 mc=[(b,i,x)for b,rr in f.blocks.items()for i,x in enumerate(rr)if x[0]=='call'and x[1]=='memcmp'];need(len(mc)==1,'one exact literal comparator')
 dst=mc[0][2][2];uses=[]
 for b,rr in f.blocks.items():
  for i,x in enumerate(rr):
   if x is mc[0][2]:continue
   if dst in x[1:] or (x[0]=='phi'and any(n==dst for _,n in x[2]))or(x[0]=='call'and dst in x[3]):uses.append(x)
 need(len(uses)==1 and uses[0][:4] in (('branch','eq_expr',dst,'0'),('branch','ne_expr',dst,'0')),'memcmp result only observable as zero/nonzero')
 body=[bind('state_pc',v(2)),bind('state_predecessor',v(0)),bind('state_selection',v(0)),
       bind('state_reject',lit(U8,0)),bind('state_n',gt(ref(xport),'n')),bind('state_cells',gt(ref(xport),'values')),
       iff(prim('ne',prim('len',ref('state_cells')),v(32)),[bad()]),
       iff(prim('and',gt(ref(aport),'present'),prim('ne',gt(ref(aport),'size'),cast(lens,T(U64),'checked'))),[bad()])]
 for n in sorted(a['defs']):
  t=f.typeof(n);init=lit(t,0)if t in SUPPORTED else v(False)if t==BOOL else v(-1)
  need(t in SUPPORTED|{BOOL,M.RO,CELL},'admitted typed SSA locals only')
  body.append(bind(slot(n),init))
  if a['orig'][n][0]=='phi':body.append(bind('phi_'+slot(n),init))
 def transfer(k,b):return [bind('state_predecessor',v(k)),bind('state_pc',v(b))]
 def result(x):return rec(status=x,state=rec(n=ref('state_n'),values=ref('state_cells')))
 write_proof=[];read_proof=[];call_proof=[]
 def assign(op,d,x,y):
  t=f.typeof(d)
  if op.startswith('field_read__'):
   name=op.removeprefix('field_read__').replace('__','.');owner,k=name.split('.');read_proof.append(name)
   if owner=='BindCArg':
    need(f.typeof(x)==ARG and f.paramof(x)=='a','exact input record formal')
    q=prim('select',gt(ref(aport),'present'),v(0),v(-1))if k=='data'else gt(ref(aport),k)
   elif owner=='Cell':
    c=cell(x)
    if k=='bytes':
     p=gt(c,'bytes');return [iff(prim('ne',gt(p,'region'),v(1)),[bad()]),bind(slot(d),gt(p,'offset'))]
    q=gt(c,k)
   else:raise ValueError('unsupported field read '+name)
  elif op=='field_address__Params__values':
   need(d in layout['actual_aliases']and x==layout['actual_aliases'][d]['index_ssa'] and t==CELL,'exact local indexed field address')
   q=cast(scalar(x,U64),INT,'checked')
   return [bind(slot(d),q),iff(prim('or',prim('lt',ref(slot(d)),v(0)),prim('ge',ref(slot(d)),prim('len',ref('state_cells')))),[bad()])]
  elif op=='pointer_plus_expr':
   need(t==M.RO and d in origins,'actual proved input pointer add')
   q=prim('add',offset(x),cast(scalar(y,U64),INT,'checked'))
   return [iff(prim('lt',offset(x),v(0)),[bad()]),bind(slot(d),q),iff(prim('gt',ref(slot(d)),lens),[bad()])]
  elif op=='mem_ref':
   need(t==U8 and x.startswith('*')and x[1:]in origins and y=='NULL','actual checked byte load')
   q=prim('get',data,offset(x[1:]))
  elif op=='nop_expr':
   need(y=='NULL','actual cast')
   xt=f.typeof(x)
   if xt==BOOL:need(t==I32,'actual boolean-to-i32 only');q=prim('select',ref(slot(x)),lit(I32,1),lit(I32,0))
   else:need(t in SUPPORTED and xt in SUPPORTED,'exact integer cast');q=cast(scalar(x,xt),T(t),'wrap'if not t[1]else'checked')
  elif op in ('ssa_name','integer_cst','var_decl','parm_decl'):
   need(y=='NULL','actual scalar copy');q=scalar(x,t)
  elif op in M.AR:
   need(t in (U32,U64,I32),'typed scalar arithmetic')
   q={'op':'int_binary','operator':M.AR[op],'overflow':'checked'if t[1]else'wrap','args':[scalar(x,t),scalar(y,t)]}
   if t==U64 and op=='minus_expr':
    return [iff(M.S.cmp('lt',scalar(x,t),scalar(y,t)),[bad()]),bind(slot(d),q)]
   if t==U64 and op=='plus_expr':
    return [bind(slot(d),q),iff(M.S.cmp('lt',ref(slot(d)),scalar(x,t)),[bad()])]
  elif op in M.CMP:
   need(t==BOOL,'typed actual relational SSA')
   tt=f.scalar_type(x)or f.scalar_type(y);q=M.S.cmp(M.CMP[op],scalar(x,tt),scalar(y,tt))
  else:raise ValueError('unsupported structured scalar assignment '+op)
  return [bind(slot(d),q)]
 def condition(op,x,y):
  t=f.scalar_type(x)or f.scalar_type(y)
  if t==M.RO:
   need(op in ('eq_expr','ne_expr') and y=='0','actual pointer null test only');return prim('eq'if op=='eq_expr'else'ne',ptr(x),ptr(y))
  return M.S.cmp(M.CMP[op],scalar(x,t),scalar(y,t))
 def store(op,d,x,y):
  need(y=='NULL'and d.startswith('*')and op.startswith('field_write__'),'actual structured write only')
  name=op.removeprefix('field_write__').replace('__','.');owner,k=name.split('.');ob=d[1:];write_proof.append(name)
  if owner=='Params':
   need(k=='n'and f.typeof(ob)==STATE and f.paramof(ob)=='x','exact output record n write')
   return [bind('state_n',scalar(x,U64))]
  need(owner=='Cell'and f.typeof(ob)==CELL and k in celltype['record'],'exact indexed output cell field')
  old=cell(ob);desc={'tag':U8,'bits':U64,'size':U64}
  val=rec(region=v(1),offset=offset(x))if k=='bytes'else scalar(x,desc[k])
  return [bind('state_cells',prim('put',ref('state_cells'),idx(ob),rec(**{f0:val if f0==k else gt(old,f0)for f0 in celltype['record']})))]
 def call(name,d,args):
  if name=='memcmp':
   need(len(args)==2 and args[1]=='4'and f.typeof(d)==I32,'actual fixed comparator literal call')
   o=offset(args[0]);conds=[prim('eq',prim('get',data,prim('add',o,v(i))),lit(U8,c)) for i,c in enumerate(b'BDB1')]
   truth=conds[0]
   for q in conds[1:]:truth=prim('and',truth,q)
   call_proof.append({'name':name,'only_zero_test':True,'literal_raw_node':layout['actual_raw_literal_node']})
   return [bind(slot(d),prim('select',truth,lit(I32,0),lit(I32,1)))]
  need(name in callees and len(args)==2,'exact existing selected readonly callee')
  target=callees[name];need(f.typeof(d)==target.returns and len(target.params)==2 and target.params[0][1]==M.RO and target.params[1][1]==U64 and target.pkg==f.pkg,'actual exact closed scalar/readonly signature')
  lo=offset(args[0]);sz=cast(scalar(args[1],U64),INT,'checked')
  q={'op':'call','target':target.defid,'args':[{'port':target.port(target.params[0][0]),'value':prim('slice',data,lo,prim('add',lo,sz))}]}
  call_proof.append({'name':name,'def_id':target.defid,'actual_args':args,'actual_result':d})
  return [bind(slot(d),q)]
 blocks=[]
 for b,rr in f.blocks.items():
  stm=[];phis=[x for x in rr if x[0]=='phi']
  if phis:
   for prior in sorted(a['pred'][b]):stm.append(iff(prim('eq',ref('state_predecessor'),v(prior)),[bind('phi_'+slot(x[1]),value(dict(x[2])[prior],f.typeof(x[1])))for x in phis]))
   stm.extend(bind(slot(x[1]),ref('phi_'+slot(x[1])))for x in phis)
  for x in rr:
   op=x[0]
   if op=='phi':continue
   if op=='assign':stm.extend(assign(*x[1:]))
   elif op=='store':stm.extend(store(*x[1:]))
   elif op=='branch':stm.append(iff(condition(*x[1:4]),transfer(b,x[4]),transfer(b,x[5])))
   elif op=='goto':stm.extend(transfer(b,x[1]))
   elif op=='call':stm.extend(call(*x[1:]))
   elif op=='return':stm.append(end(result(scalar(x[1],I32))))
   else:raise ValueError('unsupported actual structured CFG operation '+op)
  blocks.append(iff(prim('eq',ref('state_selection'),v(b)),stm))
 need(write_proof==[x['field']for x in layout['actual_ssa_field_operations']if x['kind']=='write'],'all exact original field writes emitted')
 need(read_proof==[x['field']for x in layout['actual_ssa_field_operations']if x['kind']=='read'],'all exact original field reads emitted')
 body.append(loop([bind('state_selection',ref('state_pc'))]+blocks));body.append(end(result(lit(I32,0))))
 return {'params':{aport:atype,xport:stype},'returns':rtype,'body':body},dict(actual_cfg_blocks=len(f.blocks),actual_cfg_edges=sum(map(len,a['succ'].values())),actual_ssa_defs=len(a['defs']),all_uses_dominated=True,parallel_phi=True,field_writes=write_proof,field_reads=read_proof,actual_call_map=call_proof,origins=origins,local_cell_alias=layout['actual_aliases'],actual_bytes_store_read_dominance={'store_block':wb,'read_block':rb,'same_alias':w[2][1:]},complete_state_every_return=True,untested_source_candidate=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('--public',type=P,required=True);p.add_argument('--raw',type=P,required=True);p.add_argument('--ssa',type=P,required=True);p.add_argument('--layout',type=P,required=True);p.add_argument('--output',type=P,required=True);a=p.parse_args()
 raw=a.raw.read_text();ssa=a.ssa.read_text();layout=json.loads(a.layout.read_bytes());need(L.sha(a.raw.read_bytes())==layout['raw_sha256'] and L.sha(a.ssa.read_bytes())==layout['ssa_sha256'],'actual same official compiler dumps')
 actual=L.audit(L.sections(raw,'params_decode',True),L.sections(ssa,'params_decode',False))
 need(actual=={k:v for k,v in layout.items()if k not in ('raw_sha256','ssa_sha256')},'exact actual layout rederive')
 M,O=R.load_helpers(a.public);rs=R.compiler_sections(raw,True)['params_decode'];ss=R.compiler_sections(ssa,False)['params_decode']
 f,analysis,projected=projection(M,rs,ss,layout,'BindProvider','SqliteCodec')
 rawp=raw_memcmp_proof(rs);inv=loop_invariants(f,analysis)
 leaves,lp=R.selected_funcs(M,raw,ssa,'BindProvider','SqliteCodec',['le','utf8'])
 defs={};proof={}
 for n,bound in [('le',8),('utf8',16384)]:
  g=leaves[n];fn,d=R.lower(M,O,g,bound);defs[g.defid]=fn;proof[n]=d
 fn,d=emit(M,f,analysis,layout,leaves);d.update(raw_memcmp_proof=rawp,loop_invariants=inv);defs[f.defid]=fn;proof['params_decode']=d
 wire={'schema':'bind-standard-bundle-v0.1','entry':{'package':f.pkg,'version':'1','def':f.defid},'packages':[{'id':f.pkg,'version':'1','exports':[f.defid],'defs':defs}],'types':{},'role_scope':[]}
 a.output.mkdir();(a.output/'wire.json').write_bytes(L.can(wire));(a.output/'proof.json').write_bytes(L.can(proof));(a.output/'analysis-projection.ssa').write_text(projected)
if __name__=='__main__':main()
