"""Actual capture-derived synthetic negative controls, never executed as C or graph."""
import pathlib,sys,json,re
from generated_business_intake import actual_provenance,sec,types,source_type_crosscheck,Fn,lower,need
P=pathlib.Path;kit,cap,p=map(P,sys.argv[1:]);A,S,o,pr=actual_provenance(kit,cap,p)
names=re.findall(r'(?m)^;; Function (bm_fn_[0-9a-f]+) \(',S);root=next(n for n in names if re.search(r'(?m)^uint64_t '+n+r' \(struct bm_t_',sec(S,n)))
rec,caps=types([sec(A,n)for n in names]);src=(cap/'program.c').read_text()
business=next(n for n in names if len(sec(S,n))>10000)
read=next(n for n in names if sec(S,n).count('gimple_assign <array_ref')==4)
def validate(ss):
 fs={n:Fn(n,sec(ss,n),rec,caps)for n in names}
 for f in fs.values():lower(f,fs,ss)
rows=[]
def mutate(label,fn,old,new,want):
 raw=sec(S,fn);need(raw.count(old)==1,'exact negative fixture shape '+label)
 try:validate(S.replace(raw,raw.replace(old,new),1))
 except ValueError as e:
  need(want in str(e),'wrong diagnostic '+label+': '+str(e));rows.append({'synthetic_only':label,'refused':True,'reason':str(e)})
 else:raise ValueError('synthetic unsupported generated evidence admitted '+label)
b=sec(S,business);r=sec(S,read);h=sec(S,'bindw_u32_add_wrap')
line=next(x for x in h.splitlines()if 'gimple_call <bw_arith' in x)
mutate('checked-helper-width-or-mode', 'bindw_u32_add_wrap',line,line.replace('32, 0, 0, 1','32, 0, 0, 0'),'actual arith helper flags')
line=next(x for x in b.splitlines()if '.f_c697d2981bf416569a16cfbc,' in x and 'gimple_assign' in x)
mutate('partial-record-init',business,line+'\n','','partial record construction')
line=next(x for x in r.splitlines()if 'bt_7.len, 1,' in x)
mutate('wrong-list-aggregate-length',read,line,line.replace('bt_7.len, 1','bt_7.len, 2'),'exact one-element list construction')
line=next(x for x in b.splitlines()if 'gimple_phi' in x and '(29)' in x)
mutate('wrong-phi-predecessor',business,line,line.replace('(29)','(999)',1),'actual phi predecessor set')
line=next(x for x in r.splitlines()if 'gimple_cond <lt_expr, bt_1_16, 0' in x)
mutate('missing-array-negative-guard',read,line,line.replace('lt_expr','gt_expr'),'actual array read lacks negative/upper dominating guard')
line=next(x for x in b.splitlines()if 'gimple_call <bm_fn_1fe9066d20150b6c47faaeca' in x)
mutate('use-after-clobber',business,line,'  gimple_assign <constructor, bl_d8ed60ecbf788103b6122d42, {CLOBBER(eos)}, NULL, NULL>\n'+line,'read before definition/clobber')
line=next(x for x in b.splitlines()if 'gimple_call <bindw_u32_add_wrap' in x)
mutate('unknown-checked-call',business,line,line.replace('bindw_u32_add_wrap','unknown_generated_call'),'unknown actual generated helper')
line=next(x for x in b.splitlines()if 'gimple_cond' in x)
# One actual branch edge in the exact first branch target line.
following=b.split(line+'\n',1)[1].splitlines()[0];piece=line+'\n'+following
mutate('foreign-CFG-edge',business,piece,line+'\n    goto <bb 999>; [INV]','actual CFG edges')
try:source_type_crosscheck(src.replace('uint8_t data[1024]','uint8_t data[1023]',1),rec,caps)
except ValueError as e:need('AST/source array length' in str(e),'wrong capacity refusal');rows.append({'synthetic_only':'aggregate-capacity-conflict','refused':True,'reason':str(e)})
else:raise ValueError('unsafe aggregate layout admitted')
print(json.dumps(rows,sort_keys=True))
