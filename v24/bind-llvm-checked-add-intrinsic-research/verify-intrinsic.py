#!/usr/bin/env python3
"""Actual original signed DAG admission; independent checked i64 add intrinsic; unchanged full original and SHLD machine audits."""
import argparse, ctypes as c, hashlib,json,runpy,sys,struct,tempfile,os
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
SRC='f798b656fb4e86977b1ec3e6743af1b0ab7a1b3fda3af8356ee7e9d36e56a0d9'
IR='6f28e8cc7ac674b6a4fc7bf82f827258804c162e2513c10a10e7b389df682265'
EXPECTED='1dc99ec4b4af412d0b334960a752315a9efa5373cc01267e608103dc4757e37b'
PINS={'machine_cfg.py':'2abf7009bcd0e4051cf3e70ae7f385c4cba8c11905f74b0e67df46c16ba6014c','machine_facts.py':'9526eb6360e55dd62c1efbbc4cccf6c637471bb2ec0bc21a67f96e994c6152d0','llvm_signed_i64_optimized_stack.py':'0e53a20b6e4d17485ce4dca5bf4306ee5f7c8dc49846593faf7a5c0b9829bbdc'}
LO,HI=-(1<<63),(1<<63)-1;MASK=(1<<64)-1;SENT=0x1122334455667788
def model(a,b):
 z=a+b
 if not LO<=z<=HI:return 10,1,0
 d=z*2
 if not LO<=d<=HI:return 24,1,0
 r=d+5
 if not LO<=r<=HI:return 29,1,0
 return 31,0,r
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('root','audit-dir','source','attestation','work','candidate-lower','original-lower-proof'):p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--attestation-sha256',required=True)
 p.add_argument('--compact-reference',type=Path,help='explicit old actual check/translate/check-ir in retained diagnostic; compare fresh results, keep separate new level output and retain all on failure')
 p.add_argument('--levels',nargs='+',choices=('O2',),required=True)
 a=p.parse_args();root=a.root.resolve();here=root/'bind-public-cli-release-v169-next';w=a.work.resolve()
 assert a.work==w and not w.exists() and not w.is_relative_to(root) and len(set(a.levels))==len(a.levels)
 src=a.source.resolve();att=a.attestation.resolve()
 assert H(src.read_bytes())==SRC and H(att.read_bytes())==a.attestation_sha256
 sys.path.insert(0,str(here));cli=runpy.run_path(str(here/'bind'),run_name='bind_research')
 cli['get_flat_project']('standard-0.1-workbench-direct-large-locked')
 import source_local_locked,ordinary_llvm_compile as old
 assert Path(old.__file__)==here/'ordinary_llvm_compile.py' and Path(source_local_locked.__file__)==here/'source_local_locked.py'
 verified=source_local_locked.load_attestation(att,a.attestation_sha256)
 p0,core,compat,vm,doc=verified
 assert verified[:4]==(att,att.parent/'bind-core',att.parent/'compatibility.json',att.parent/'vm.cpp')
 pins={root/old.ABI_REL:old.ABI_SHA,old.PY:old.PY_SHA,old.LLVM:old.LLVM_SHA,**{here/k:v for k,v in old.PINS.items()},here/'ordinary_llvm_compile.py':'8e40363da3c837532b31482c9e2c4a6ecc6da9931086fcf86d9f4395c011ab07',here/'source_local_locked.py':'962470ca8a6547ef9cab7d0fac8e527f96fa854d6263100f1d2fc41fc013445e',here/'source_core_build.py':'79d783401d9fefd4dca8d6dda2c3e823edb119bc0b2e598a0365ccd82d7cbfa6',here/'SOURCE-CORE-INPUTS.json':'374457c92d398ad8accf878bcebd2e0ad9c4c4e7f6ce3e3e36815e2e20f36ef5',here/'llvm_lower_signed_i64_schema4.py':'b8b8309474756a3541674e284c684d4a09c329f93d966fa4e2851bf024c29d23',root/'bind-native-mixed-next/src/mixed_admission.py':'79cdfaad72f00de888b1988261c5e07437b34d3b2c6058a84f8cd70c8558c41b',here/'llvm_call_dag_elf.py':'8b2c60767990b0056f51c126f2626305149872e102387b45e54d552317494d4d',Path('/usr/bin/x86_64-linux-gnu-objdump'):'96afb8521834982d0e711b5d6e9785252bf82129fb0106b93a6bd54d83fae11f',**{a.audit_dir.resolve()/k:v for k,v in PINS.items()},att:a.attestation_sha256,core:doc['core_sha256'],compat:None,vm:None,src:SRC,here/'bind':None,a.candidate_lower.resolve():'1debc8f2b76a8cd868c5930e1b139b71649eea737a2b8900d3e4edfd6ec2f4c4',here/'llvm_signed_i64_optimized_stack.py':'6be422b227360219291a85d5ac52c9ed8fc5488af4229410636349068fd52d80',here/'machine_cfg.py':'47ae456df7c9307f3cc6e5f4c17f63c0b3fbe822e4306fdd39d043325030eeb8',here/'machine_facts.py':'7f9f3fce942e1a0ea20fe630ee9bf86ec860c3b61e4db29172f434a8d900fc75'}
 def need(ok,code,message):
  if not ok:raise ValueError(code+': '+message)
 captures={q:old.capture(q,160*old.MiB,need,h,keep=False)[1]for q,h in pins.items()}
 assert len({v[0][:2]for v in captures.values()})==len(captures)
 def guard():
  assert all(old.capture(q,160*old.MiB,need,v[1],keep=False)[1]==v for q,v in captures.items())
  assert source_local_locked.load_attestation(att,a.attestation_sha256)==verified
 guard();w.mkdir()
 def put(name,data):
  path=w/name
  with path.open('xb')as f:f.write(data)
  return path
 def command(argv,verification=False):
  rc,b,e=old.child(argv,w,need,verification=verification)
  if rc or e:raise RuntimeError(str(rc)+': '+(e+b).decode(errors='replace'))
  return b
 canon=lambda x:(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False)+'\n').encode()
 # The original canonical IR transport is exact bytes, independent of JSON line terminator.
 canon=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
 evidence={}
 for op in ('check','translate'):
  x=json.loads(command([core,op,src,'--expect-source-sha',SRC,'--revision','1']))
  assert x['ok'] and x['source_sha256']==SRC and x['independent_transport_verified'] is True
  if op=='check':assert x['effect_mask']==0 and x['may_pause'] is False and x['requires_atomic'] is False
  evidence[op]=x
  if a.compact_reference is not None:assert json.loads((a.compact_reference/(op+'.json')).read_bytes())==x
  else:put(op+'.json',canon(x))
 tr=evidence['translate'];ir=tr['ir'];ibr=canon(ir)
 # Canonical transport from core may include newline only if original identity says so.
 if H(ibr)!=IR:ibr+=b'\n'
 assert H(ibr)==IR and old.signed_transport(ir,tr,evidence,ibr,IR,SRC,need)
 checked=put('checked.json',ibr)
 x=json.loads(command([core,'check-ir',checked,'--expect-ir-sha',IR,'--revision','1']))
 assert x['ok'] and x['independent_transport_verified'] is True and x['checked_ir_sha256']==x['checked_ir_raw_sha256']==IR and x['revision']==1 and x['effect_mask']==0 and x['may_pause'] is False and x['requires_atomic'] is False
 old.signed_check_ir(x,IR,need)
 if a.compact_reference is not None:
  assert json.loads((a.compact_reference/'check-ir.json').read_bytes())==x
  put('check-ir.json',canon(x)+b'\n')
 else:put('check-ir.json',canon(x))
 command([old.PY,'-I','-S','-B',a.candidate_lower.resolve(),root,IR])
 proof=json.loads((w/'lower-proof.json').read_bytes());fs=ir['functions'];sym='bind_'+H(fs[ir['entry']]['id'].encode())[:24]
 expected=[(f['index'],f['id'],i['pc'],i['path'],i['op'],i['a']if i['op']=='call'else None,i['edges']if i['op']=='call'else None)for f in fs for i in f['code']]
 actual=[(r['function_index'],r['function_id'],r['pc'],r['path'],r['op'],r.get('target_index'),r.get('stable_port_edges'))for r in proof['ops']]
 assert actual==expected and all(r['tick']=='volatile load/check/store'for r in proof['ops'])and proof['ir_sha256']==IR and proof['symbol']==sym and proof['entry']==ir['entry'] and proof['scope']=='detached_pure_checked_signed_i64_schema4_call_dag' and 1<=proof['static_max_depth']<=8 and proof['independent_original_static_stack_bound']>0
 assert (w/'lower-proof.json').read_bytes()==a.original_lower_proof.read_bytes()
 assert (w/'input.ll').read_text().count('call {i64, i1} @llvm.sadd.with.overflow.i64')==5
 assert (w/'input.ll').read_text().count('load volatile i32')==35 and (w/'input.ll').read_text().count('store volatile i32')==35
 for level in a.levels:
  guard()
  try:
   command([old.PY,'-I','-S','-B',here/'llvm_build_one.py',level])
   (w/'build.json').rename(w/(level+'-build.json'));b=json.loads((w/(level+'-build.json')).read_bytes());n=b['builds'];target=w/(level+'.o');objsha=H(target.read_bytes())
   assert b['version']==[19,1,7]and b['library_sha256']==old.LLVM_SHA and H((w/'input.ll').read_bytes())==b['input_sha256'] and len(n)==1 and n[0]['level']==level and n[0]['pipeline']=='default<'+level+'>'and n[0]['verified_before_after'] is True and n[0]['object_sha256']==objsha and n[0]['llvm_ir_sha256']==H((w/(level+'.ll')).read_bytes())
   obj=json.loads(command([old.PY,'-I','-S','-B',here/'llvm_call_dag_elf.py',target,sym]));assert obj['object_sha256']==objsha and obj['root']==sym and obj['no_undefined']is obj['nonexecutable_stack']is True
   elf=put(level+'-elf.json',canon(obj));dis=put(level+'-disasm.txt',command([Path('/usr/bin/x86_64-linux-gnu-objdump'),'-dw','--section=.text',target]))
   original_stack=json.loads(command([old.PY,'-I','-S','-B',here/'llvm_signed_i64_optimized_stack.py',target,elf,dis],verification=True))
   assert original_stack['object_sha256']==objsha and original_stack['schema']=='bind-llvm-scalar-dag-stack-proof-v1' and 0<original_stack['maximum_bytes_including_root_return']<=4096
   put(level+'-original-audit.json',canon(original_stack))
   stack=json.loads(command([old.PY,'-I','-S','-B',a.audit_dir.resolve()/'llvm_signed_i64_optimized_stack.py',target,elf,dis],verification=True))
   assert {k:v for k,v in stack.items()if k!='shld_complete_flag_overwrite_proof'}==original_stack
   assert stack['object_sha256']==objsha and stack['schema']=='bind-llvm-scalar-dag-stack-proof-v1' and type(stack['maximum_bytes_including_root_return'])is int and 0<stack['maximum_bytes_including_root_return']<=4096 and type(stack['signed_division_guards'])is list and type(stack['division_fact_proofs'])is dict and type(stack['shld_complete_flag_overwrite_proof'])is dict
   put(level+'-audit.json',canon(stack));guard()
  except Exception as e:
   put(level+'-HOLD.txt',str(e).encode());print(level,'HOLD',str(e),flush=True);continue
  # Object must have passed actual exact new checker above; recheck identity before linking.
  assert H(target.read_bytes())==objsha
  inputs=[(0,0),(1,2),(-1,0),(-2,-3),(LO,HI),(LO,-1),(HI,1),(HI,0),(LO,0),(HI//2,0),(LO//2,0),(LO//2-1,0),(42,-41),(HI,-HI),(LO,1)]
  rows=bytearray();counts={0:0,1:0,2:0}
  with tempfile.TemporaryDirectory(dir=w,prefix='audited-native-link-')as t:
   lib=Path(t)/'native.so';command(['/usr/bin/gcc','-shared','-Wl,-z,noexecstack','-o',lib,target]);f=getattr(c.CDLL(str(lib)),sym);f.argtypes=[c.POINTER(c.c_uint64),c.POINTER(c.c_uint32),c.c_uint64,c.c_uint64];f.restype=c.c_uint32
   for i,(x,y)in enumerate(inputs):
    ticks,status,value=model(x,y)
    for budget in sorted({0,1,7,8,9,max(0,ticks-2),ticks-1,ticks,ticks+1,40}):
     rc=2 if budget<ticks else status;left=budget-min(budget,ticks);out=value&MASK if rc==0 else SENT
     aa=(c.c_uint64*3)(0xAA11,SENT,0xBB22);bb=(c.c_uint32*3)(0xCC33,budget,0xDD44)
     z=f(c.cast(c.byref(aa,8),c.POINTER(c.c_uint64)),c.cast(c.byref(bb,4),c.POINTER(c.c_uint32)),x&MASK,y&MASK)
     got=(i,budget,z,bb[1],aa[1]);assert got==(i,budget,rc,left,out)and(aa[0],aa[2],bb[0],bb[2])==(0xAA11,0xBB22,0xCC33,0xDD44)
     counts[rc]+=1;rows.extend(struct.pack('<IIIIQ',*got))
   assert H(rows)==EXPECTED
   buf=(c.c_uint64*4)(SENT,SENT,SENT,SENT);qout=c.cast(c.byref(buf,8),c.POINTER(c.c_uint64));qfuel=c.cast(c.byref(buf,0),c.POINTER(c.c_uint32));before=bytes(buf)
   bad=[(None,qfuel),(qout,None),(qout,c.cast(qout,c.POINTER(c.c_uint32))),(qout,c.cast(c.byref(buf,12),c.POINTER(c.c_uint32))),(c.cast(c.byref(buf,1),c.POINTER(c.c_uint64)),qfuel)]
   for x,y in bad:assert f(x,y,1,2)==3 and bytes(buf)==before
   result={'level':level,'object_sha256':objsha,'rows':sum(counts.values()),'invalid_carrier_controls':len(bad),'counts':counts,'oracle_sha256':H(rows),'link_sha256':H(lib.read_bytes()),'machine_audit_sha256':H((w/(level+'-audit.json')).read_bytes()),'stack':stack['maximum_bytes_including_root_return'],'instructions':sum(f['instruction_count']for f in stack['functions']),'shld':stack['shld_complete_flag_overwrite_proof'],'elf':obj}
   put(level+'-GO.json',canon(result));print(json.dumps(result),flush=True)
  guard()
 # These four newly generated ephemeral inputs are saved only on a failed run
 # or if exact retained bytes differ. No prior result or unique object removed.
 if a.compact_reference is not None and all((w/(level+'-GO.json')).is_file()for level in a.levels):
  refs=['checked.json','check-ir.json','input.ll','lower-proof.json']; pairs=[(w/n,a.compact_reference/n)for n in refs]
  assert all(q.read_bytes()==r.read_bytes()for q,r in pairs)
  for q,r in pairs:q.unlink()
if __name__=='__main__':main()
