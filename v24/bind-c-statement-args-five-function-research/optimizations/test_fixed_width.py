"""Own synthetic only, no original C/compiler metadata or Bind core."""
import copy,json
import fixed_width_cfg_contract as V
import fixed_width_linear_lower as L
import fixed_width_equivalence as E
import fixed_width_gcc_linear as G
origin={'kind':'synthetic','fixture_sha256':'0'*64}
def lit(n,t):return {'literal':n,'lexeme':str(n),'type':t}
def ref(n):return{'ssa':n}
def fixture():
 return {'schema':V.SCHEMA,'origin':origin,'symbol':'_own','params':[{'source_name':'v','ssa':'v_1','type':'u8'}],'returns':'u32','entry':2,
 'declarations':[{'id':'_2','type':'i32','kind':'ssa','const':False,'ssa':'_2'},{'id':'_3','type':'i32','kind':'ssa','const':False,'ssa':'_3'},{'id':'_4','type':'u32','kind':'ssa','const':False,'ssa':'_4'}],
 'blocks':[{'id':2,'predecessors':[],'successors':[],'ops':[{'op':'cast','dst':'_2','type':'i32','src':ref('v_1'),'from':'u8','raw':'synthetic cast'},{'op':'binary','dst':'_3','type':'i32','operator':'mul','lhs':ref('_2'),'rhs':lit(3,'i32'),'raw':'synthetic multiply'},{'op':'cast','dst':'_4','type':'u32','src':ref('_3'),'from':'i32','raw':'synthetic cast return'}],'terminator':{'op':'return','value':ref('_4'),'raw':'synthetic return'}}]}
def verify(x,orig=origin):
 raw=V.canon(x);return V.verify(raw,expected_raw_sha256=V.digest(raw),expected_origin=orig)
x=fixture();v=verify(x);assert [p['interval']for p in v['interval_proof']]==[[0,255],[0,765],[0,765]]
raw=V.canon(x);z=L.lower_synthetic(raw,expected_raw_sha256=V.digest(raw),expected_origin=origin,package_id='Example.Own')
body=z['wire']['packages'][0]['defs'][z['proof']['bind_definition']]['body'];assert [y['value']['op']for y in body]==['cast_int','int_binary','cast_int','ref']
assert body[1]['value']['overflow']=='checked' and body[1]['value']['args'][1]['bits_hex']=='00000003'
# Independent width normalization controls: AST source-like full-width compute
# vs compiler-like narrowed computation. No BCD body or oracle is read.
positive=[]
p=E.parameter('u8',0);q=E.cast(p,'i32');a=E.shift(q,'i32','lshr',3);b=E.cast(E.shift(p,'u8','lshr',3),'i32');n=E.Normalizer();assert n.low(32,a.bits)==n.low(32,b.bits);positive.append('zero_extend_then_right_shift')
p=E.parameter('u32',0);q=E.parameter('u32',1);a=E.cast(E.binary(p,q,'u32','mul'),'u8');b=E.binary(E.cast(p,'u8'),E.cast(q,'u8'),'u8','mul');n=E.Normalizer();assert n.low(8,a.bits)==n.low(8,b.bits);positive.append('low_bits_mul_congruence')
a=E.cast(E.shift(p,'u32','lshr',7),'u8');b=E.shift(E.cast(p,'u8'),'u8','lshr',7);n=E.Normalizer();assert n.low(8,a.bits)!=n.low(8,b.bits);positive.append('right_shift_not_blind_truncate')
a=E.cast(E.shift(p,'u32','shl',10),'u8');n=E.Normalizer();assert n.low(8,a.bits)==('const',8,0);positive.append('left_shift_low_zero')
# Independent source AST tree with real positions into our own synthetic token.
# These are mock structural nodes only, not claimed compiler capture.
def node(kind,t,children=(),span=(0,1),**kw):
 p={'offset':span[0]};q={'offset':span[1]};return {'kind':kind,'type':{'spelling':t,'bytes':1 if t=='unsigned char'else 4},'children':list(children),'source_positions':{'extent_start':{'expansion':p},'extent_end':{'expansion':q}},**kw}
refnode=node('DeclRefExpr','unsigned char',spelling='v')
prom=node('UnexposedExpr','int',[refnode]);literal=node('IntegerLiteral','int',span=(2,3),kind_number=106)
mul=node('BinaryOperator','int',[prom,literal],span=(0,3),operator='*');ret=node('UnexposedExpr','unsigned int',[mul],span=(0,3));fun={'children':[{'kind':'CompoundStmt','children':[{'kind':'ReturnStmt','children':[ret]}]}]}
p=E.compare(fun,b'v*3',v);assert p['source_interval']==p['ssa_interval']==[0,765] and p['universal_for_admitted_full_typed_parameter_domains'];positive.append('independent_mock_source_ssa_equivalence')
# Own synthetic GCC-shaped text, direct parser with independently supplied synthetic ABI.
text="""\nRenaming block #0\n__attribute__((const))\nunsigned int _own (unsigned char v)\n{\n  unsigned int _2;\n\n;;   basic block 2, loop depth 0, maybe hot\n;;    prev block 0, next block 1, flags: (NEW)\n;;    pred:       ENTRY (FALLTHRU)\n  _2 = (unsigned int) v_1(D);\n  return _2;\n;;    succ:       EXIT\n\n}\n"""
synthetic=G.derive_function('_own',text,{'params':[('v','u8')],'returns':'u32','locals':{}},origin,b'v')
assert verify(synthetic)['interval_proof'][0]['interval']==[0,255];positive.append('synthetic_exact_linear_parser')
controls=[]
def bad(name,fn,code=None):
 try:fn()
 except V.Refusal as e:
  assert code is None or e.code==code,(name,e.code,code);controls.append((name,e.code))
 else:raise AssertionError(name)
x=fixture();x['blocks'][0]['ops'][1]['rhs']=lit(2**31-1,'i32');bad('signed overflow',lambda:verify(x),'E_SCOPE')
x=fixture();x['blocks'][0]['ops'][1]['rhs']=lit(256,'u8');bad('wrong literal width',lambda:verify(x),'E_TYPE')
x=fixture();x['blocks'][0]['ops'][1]['lhs']=ref('_9');bad('undefined SSA',lambda:verify(x),'E_REF')
x=fixture();x['blocks'][0]['ops'][1]['dst']='_2';bad('duplicate SSA',lambda:verify(x),'E_REF')
x=fixture();x['blocks'][0]['ops'][1]['operator']='div';bad('unsupported op',lambda:verify(x),'E_SCOPE')
x=fixture();x['blocks'][0]['successors']=[2];bad('cycle or wrong edge',lambda:verify(x),'E_REF')
x=fixture();x['blocks'][0]['phi']=[];bad('unexpected phi inventory',lambda:verify(x),'E_INPUT')
x=fixture();x['returns']='u8';bad('wrong return width',lambda:verify(x),'E_TYPE')
x=fixture();x['blocks'][0]['ops'][1]['raw']='x'*257;bad('oversize raw instruction',lambda:verify(x),'E_INPUT')
x=fixture();x['origin']={'kind':'synthetic','fixture_sha256':'1'*64};bad('changed origin',lambda:verify(x),'E_STALE')
bad('digest change',lambda:V.verify(raw,expected_raw_sha256='f'*64,expected_origin=origin),'E_STALE')
bad('negative/same-width signed conversion unknown',lambda:E.cast(E.parameter('u32',0),'i32'),'E_SCOPE')
bad('shift count equal width',lambda:E.shift(E.parameter('u8',0),'u8','lshr',8),'E_SCOPE')
bad('shift negative count',lambda:E.shift(E.parameter('u8',0),'u8','lshr',-1),'E_SCOPE')
bad('source pointer or call',lambda:E.ast_expr({'children':[{'kind':'CompoundStmt','children':[{'kind':'ReturnStmt','children':[node('CallExpr','int')]}]}]},b'x',[], 'i32'),'E_SCOPE')
bad('actual SSA unadmitted dynamic shift',lambda:G.derive_function('_own',text.replace('(unsigned int) v_1(D)','v_1(D) >> v_1(D)'),{'params':[('v','u8')],'returns':'u32','locals':{}},origin,b'v'),'E_SCOPE')
bad('actual SSA unknown literal suffix',lambda:G.derive_function('_own',text.replace('(unsigned int) v_1(D)','v_1(D) * 1U'),{'params':[('v','u8')],'returns':'u32','locals':{}},origin,b'v'))
bad('actual source unknown arithmetic mismatch',lambda:E.compare(fun,b'v*4',v),'E_SCOPE')
bad('compiler origin direct emit',lambda:L.lower_synthetic(raw,expected_raw_sha256=V.digest(raw),expected_origin={'kind':'compiler_capture'},package_id='Example.Own'),'E_SCOPE')
bad('compiler origin internal emit',lambda:L._lower_verified(raw,expected_raw_sha256=V.digest(raw),expected_origin={'kind':'compiler_capture'},package_id='Example.Own'),'E_SCOPE')
print(json.dumps({'synthetic_positive':positive,'synthetic_controls':controls,'original_compiler_or_bind_executed':False},sort_keys=True))
