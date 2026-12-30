"""Read-only exact earlier scalar SSA component dependency, no old code duplicated or altered."""
import pathlib,hashlib,importlib.util,sys
p=pathlib.Path(__file__).resolve().parent/'scalar-dependency/ssa_bridge.py'
if hashlib.sha256(p.read_bytes()).hexdigest()!='95a40d43e8f5c52e60b3ed1d807ebb28132ad43dc5744d5478da90057f3da053':raise RuntimeError('exact scalar SSA dependency differs')
spec=importlib.util.spec_from_file_location('_bind_exact_prior_scalar_ssa',p);m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
for k in ('need','Refuse','can','sha','ident','ref','v','bind','end','prim','cast','iff','loop','CMP','AR','BIT','SH','parse_linkage','TYPES','NAME','VALUE','typ','lit','cmp'):globals()[k]=getattr(m,k)
