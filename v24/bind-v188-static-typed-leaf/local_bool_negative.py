"""Synthetic in-memory refusal diagnostics, no artificial SSA admitted as evidence."""
import json,sys,pathlib
from local_bool_candidate import load_candidate,aliases,install_aliases,section,need,trusted_fixture_inputs
P=pathlib.Path
root,ast,ssa,name= P(sys.argv[1]),P(sys.argv[2]),P(sys.argv[3]),sys.argv[4]
trusted_fixture_inputs(ast,ssa)
old,M=load_candidate(root);raw=section(ast.read_text(),name);ss=section(ssa.read_text(),name)
lk=old.parse_linkage(raw);tp=old.official_type_proofs(raw);install_aliases(M,aliases(raw,ss,M))
def mutation(label,oldtext,replacement,expected):
    need(ss.count(oldtext)==1,'exact negative shape unavailable '+label)
    fake=ss.replace(oldtext,replacement)
    try:
        fs=M.parse_ssa('Negative','source',fake,lk,tp)
        M.lower(fs[0],fs,{},False)
    except M.Refuse as e:
        need(expected in str(e),'wrong refusal for '+label+': '+str(e))
        return {'case':label,'refused':True,'reason':str(e)}
    raise RuntimeError('unproved synthetic SSA admitted: '+label)
# Source-selected GCC shapes in this fixed actual utf8 case. Tests never executed.
rows=[
 mutation('bool-literal-outside-domain','gimple_assign <eq_expr, _14, more_25, 2, NULL>','gimple_assign <integer_cst, _14, 2, NULL, NULL>','exact GCC _Bool literal domain'),
 mutation('bool-mixed-integer-operand','gimple_assign <bit_and_expr, _16, _14, _15, NULL>','gimple_assign <bit_and_expr, _16, _14, more_25, NULL>','GCC local Bool logical operands required'),
 mutation('bool-relational-condition','gimple_cond <ne_expr, _16, 0, NULL, NULL>','gimple_cond <gt_expr, _16, 0, NULL, NULL>','GCC local Bool only eq/ne condition'),
 mutation('bool-external-return','int '+name+' (const uint8_t * b, size_t n)','_Bool '+name+' (const uint8_t * b, size_t n)','GCC _Bool ABI unsupported'),
 mutation('bool-as-parameter','int '+name+' (const uint8_t * b, size_t n)','int '+name+' (const uint8_t * b, _Bool n)','actual scalar/byte pointer named parameter'),
 mutation('nonbool-unknown-op','gimple_assign <plus_expr, j_47, j_26, 1, NULL>','gimple_assign <unknown_expr, j_47, j_26, 1, NULL>','unsupported actual typed GCC memory assignment'),
 mutation('unknown-comment','// predicted unlikely by continue predictor.','// arbitrary ignored semantic marker.','unsupported actual GCC byte memory statement')
]
print(json.dumps(rows,sort_keys=True))
