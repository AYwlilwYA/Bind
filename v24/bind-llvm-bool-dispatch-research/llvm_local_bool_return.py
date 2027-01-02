"""New source-only detached Boolean predicate ABI candidate; no formal route.
Requires the original actual independent schema4 checker and stack/ELF audit.
"""
from pathlib import Path
import hashlib
import ordinary_llvm_compile as original
from ordinary_llvm_compile import H,MiB,PY,LLVM_SHA,capture,child
LOWER='de8172c9a34d79861e4afa2b28df2aaea2c391d4eb8a767e02e73d9e5f6deff6'
BOOL={'kind':'bool'};I64={'kind':'int','bits':64,'signed':True}
SCOPE='closed_signed_i64_bool_predicate_schema4_call_dag_research'
PROOF='detached_pure_checked_bool_return_schema4_call_dag_research'
def select(ir,level,need):
 # This is called only after genuine original signed_transport and check-ir.
 need(type(ir)is dict and ir.get('schema')==4 and set(ir)=={'schema','entry','functions','imports'} and ir['imports']==[],'E_SCOPE','exact original closed schema4')
 fs=ir['functions'];need(type(fs)is list and all(type(f)is dict for f in fs),'E_SCOPE','actual original functions required')
 if not any(f.get('returns')==BOOL for f in fs):return False
 need(level=='O2' and 2<=len(fs)<=8 and type(ir['entry'])is int and 0<=ir['entry']<len(fs),'E_SCOPE','bool predicate research O2 closed 2-8 function DAG only')
 need(all(f['returns']==BOOL and 1<=len(f['ports'])<=(4 if f['index']==ir['entry'] else 3) and all(p['type']==I64 for p in f['ports']) and f['exits']==['value'] and f['type_params']==[] and f['effect_mask']==0 and f['requires_atomic'] is f['may_pause'] is False for f in fs),'E_SCOPE','all Bool returns, original signed i64 input carriers, no mixed/effectful signatures')
 need(sum(len(f['code'])for f in fs)<=1024 and all(r['op']in ('load','int_compare','call','end') and (r['op']!='int_compare' or r.get('operator')=='lt')for f in fs for r in f['code']),'E_TARGET_UNSUPPORTED','only original typed load/LT/call/end Boolean predicate operations')
 return True
def compile_bool(*,root,here,w,ir,ih,level,captured,parse,canon,need):
 need(select(ir,level,need),'E_SCOPE','exact explicit Boolean predicate branch')
 fs=ir['functions']
 # Re-read original canonical checked transport and real independent receipt
 # before any lowering. Existing original caller already ran check+translate
 # and check-ir, retained source/attestation captures, and will guard publish.
 raw,ci=capture(w/'checked.json',MiB,need,ih)
 x,xi=capture(w/'check-ir.json',MiB,need)
 ck=parse(x);need(raw==canon(ir) and ck['ok']is True and ck['independent_transport_verified']is True and ck['revision']==1 and ck['effect_mask']==0 and ck['may_pause']is ck['requires_atomic']is False and ck['checked_ir_sha256']==ck['checked_ir_raw_sha256']==ih,'E_PIN','actual independent original checked schema4')
 original.signed_check_ir(ck,ih,need)
 helper=Path(__file__).resolve().parent
 need(Path(original.__file__).resolve()==here/'ordinary_llvm_compile.py','E_ENGINE','exact original LLVM adapter')
 verifier='llvm_signed_i64_optimized_stack.py'
 component={helper/'llvm_lower_bool_return_schema4.py':LOWER,
 root/'bind-native-mixed-next/src/mixed_admission.py':'79cdfaad72f00de888b1988261c5e07437b34d3b2c6058a84f8cd70c8558c41b',
 here/'llvm_call_dag_elf.py':'8b2c60767990b0056f51c126f2626305149872e102387b45e54d552317494d4d',
 here/verifier:'6be422b227360219291a85d5ac52c9ed8fc5488af4229410636349068fd52d80',
 here/'machine_cfg.py':'47ae456df7c9307f3cc6e5f4c17f63c0b3fbe822e4306fdd39d043325030eeb8',
 here/'machine_facts.py':'7f9f3fce942e1a0ea20fe630ee9bf86ec860c3b61e4db29172f434a8d900fc75',
 Path('/usr/bin/x86_64-linux-gnu-objdump'):'96afb8521834982d0e711b5d6e9785252bf82129fb0106b93a6bd54d83fae11f'}
 for p,h in component.items():
  z=capture(p,16*MiB,need,h,keep=False)[1]
  need(p not in captured and z[0][:2] not in {v[0][:2]for v in captured.values()},'E_ENGINE','distinct exact Boolean optimizer component')
  captured[p]=z
 def command(argv,verification=False):
  rc,b,e=child(argv,w,need,verification=verification);need(rc==0 and not e,'E_TARGET_UNSUPPORTED','checked Boolean predicate lowering/object/stack refused: '+(e+b).decode(errors='replace')[-1024:]);return b
 command([PY,'-I','-S','-B',helper/'llvm_lower_bool_return_schema4.py',root,ih])
 command([PY,'-I','-S','-B',here/'llvm_build_one.py',level])
 target=w/(level+'.o');data=target.read_bytes();build=parse((w/'build.json').read_bytes());proof=parse((w/'lower-proof.json').read_bytes());n=build['builds'];sym='bind_'+H(fs[ir['entry']]['id'].encode())[:24]
 actual=[(r['function_index'],r['function_id'],r['pc'],r['path'],r['op'],r.get('target_index'),r.get('stable_port_edges'))for r in proof['ops']]
 expected=[(f['index'],f['id'],i['pc'],i['path'],i['op'],i['a'] if i['op']=='call'else None,i['edges']if i['op']=='call'else None)for f in fs for i in f['code']]
 need(build['version']==[19,1,7] and build['library_sha256']==LLVM_SHA and len(n)==1 and n[0]['level']==level and n[0]['pipeline']=='default<'+level+'>' and n[0]['verified_before_after'] is True and n[0]['object_sha256']==H(data) and proof['ir_sha256']==ih and proof['symbol']==sym and proof['entry']==ir['entry'] and proof['scope']==PROOF and actual==expected and all(r['tick']=='volatile load/check/store' for r in proof['ops']) and type(proof['static_max_depth'])is int and 1<=proof['static_max_depth']<=8 and type(proof['independent_original_static_stack_bound'])is int and proof['independent_original_static_stack_bound']>0,'E_PIN','actual checked whole Boolean DAG proof differs')
 obj=parse(command([PY,'-I','-S','-B',here/'llvm_call_dag_elf.py',target,sym]));need(obj['object_sha256']==H(data) and obj['root']==sym and obj['no_undefined'] is obj['nonexecutable_stack']is True,'E_ENGINE','actual Boolean DAG ELF identity')
 (w/'dag-elf.json').write_bytes(canon(obj));dis=command([Path('/usr/bin/x86_64-linux-gnu-objdump'),'-dw','--section=.text',target]);(w/'dag-disasm.txt').write_bytes(dis)
 stack=parse(command([PY,'-I','-S','-B',here/verifier,target,w/'dag-elf.json',w/'dag-disasm.txt'],verification=True))
 need(stack['object_sha256']==H(data)and stack['schema']=='bind-llvm-scalar-dag-stack-proof-v1'and type(stack['maximum_bytes_including_root_return'])is int and 0<stack['maximum_bytes_including_root_return']<=4096 and type(stack.get('signed_division_guards'))is list and type(stack.get('division_fact_proofs'))is dict,'E_ENGINE','actual Boolean DAG machine stack proof')
 # Changed detached scope explicitly declares canonical Bool, not signed i64
 # return value. Existing original carrier status and valid pointer contract
 # remain; no general C ABI, host grants, or accepted graph authority.
 obj.update({'artifact_kind':'ELF64_ET_REL','undefined_symbols':False,'symbol':sym,'machine_stack_proof':stack,'disassembly_sha256':H(dis),'checked_transport_schema':4,'machine_verifier':{'name':verifier,'sha256':component[here/verifier]},'signed_carrier_contract':{'output':'Bool_zero_extended_u64_canonical_0_or_1','fuel':'u32','status':{'success':0,'overflow':1,'budget':2,'invalid_carriers':3,'divide_zero':4},'valid_accessible_aligned_disjoint_pointers_required':True,'general_c_abi':False}})
 need(capture(w/'checked.json',MiB,need,ih)[1]==ci and capture(w/'check-ir.json',MiB,need,xi[1])[1]==xi,'E_STALE','original checked receipt changed')
 return SCOPE,data,build,proof,obj
