"""Synthetic in-memory negative controls only; never execute or publish mutated raw SSA."""
import pathlib,sys,gzip,json
from generated_scalar_intake import analyze,section
q,B=map(pathlib.Path,sys.argv[1:]);A=gzip.decompress((q/'actual.ast.gz').read_bytes()).decode();S=(q/'actual.ssa').read_text();sel=section(S,'bm_hex_nibble')
rows=[]
for label,old,new,want in [
('wrong-trap-label','gimple_call <bw_trap, NULL, "E_TYPE">','gimple_call <bw_trap, NULL, "E_BOUNDS">','unsupported actual scalar generated helper operation'),
('unknown-host-call','gimple_call <bw_trap, NULL, "E_TYPE">','gimple_call <puts, NULL, "E_TYPE">','unsupported actual scalar generated helper operation'),
('signed-ub-not-proved','gimple_assign <plus_expr, _4, _3, -48, NULL>','gimple_assign <plus_expr, _4, _3, 2147483647, NULL>','signed arithmetic UB domain not range-proved'),
('wrong-phi-edge','# gimple_phi <_11, _17(3), _16(5), _15(7)>','# gimple_phi <_11, _17(2), _16(5), _15(7)>','exact phi predecessor set')]:
 assert sel.count(old)==1,(label,old)
 try:analyze(B,A,S.replace(sel,sel.replace(old,new),1),'bm_hex_nibble')
 except ValueError as e:
  assert want in str(e),(label,e);rows.append({'synthetic_only':label,'reason':str(e),'refused':True})
 else:raise AssertionError('synthetic false proof admitted '+label)
print(json.dumps(rows,sort_keys=True))
