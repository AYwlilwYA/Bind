#!/usr/bin/env python3
"""Read-only tests. No projection, no evidence generation, no build."""
import argparse,ast,copy,pathlib,subprocess,sys,types
P=pathlib.Path
p=argparse.ArgumentParser();p.add_argument('--checkout',type=P,required=True);p.add_argument('--legacy-learning',type=P);p.add_argument('--v181-receipt',type=P);p.add_argument('--v183-receipt',type=P);p.add_argument('--combined-receipt',type=P);a=p.parse_args()
src=P(__file__).resolve().parent/'learn-current.py';raw=src.read_bytes();ast.parse(raw)
m=types.ModuleType('candidate');m.__file__=str(src);exec(compile(raw,str(src),'exec'),m.__dict__)
old,data=m.public(a.checkout.resolve());assert len(data)==19
print('Public exact Git/source/graph-guide/source-local Studio: 19 members plus original 12 projectors')
# Metadata comparison is not projection acceptance; actual receipts supplied
# separately must come from original runs. Never write a synthetic receipt.
for s,path in zip(m.STAGES,(a.v181_receipt,a.v183_receipt,a.combined_receipt)):
 z=m.receipt_identity(old,data,s)
 assert z['source_files']==s[4] and z['cli_sha256']==s[7] and not z['authority_granted']
 if path:
  b=old.cap(path.absolute(),65536);assert m.verify_receipt(old,data,s,b)==old.H(b)
  print('Observed original receipt matches:',s[0],old.H(b))
  # Tampered copies are never written to disk or accepted as evidence.
  for k,v in [('source_files',999),('core_builder_inputs_unchanged',96),('authority_granted',True),('official_equivalence_claimed',True),('cli_sha256','0'*64)]:
   bad=copy.deepcopy(z);bad[k]=v
   try:m.verify_receipt(old,data,s,old.C(bad)+b'\n')
   except ValueError:pass
   else:raise AssertionError('tampered receipt accepted: '+k)
  try:m.verify_receipt(old,data,s,b+b' ')
  except ValueError:pass
  else:raise AssertionError('noncanonical receipt accepted')
if a.legacy_learning:
 info,core=m.old_info(old,data,a.checkout.resolve(),a.legacy_learning.resolve())
 assert not info['official_install'] and not info['authority_granted'] and info['source_aggregate']==old.FINAL_AGG
 print('Observed original tool-info and 97-input/attested core path passed')
 # Existing V180 cannot be loaded under candidate current descriptor.
 r=subprocess.run([sys.executable,'-I','-S','-B',str(src),'--directory',str(a.legacy_learning),'tool-info'],capture_output=True)
 assert r.returncode!=0 and not old.parse(r.stdout)['ok']
# Existing root setup fails before projection.
r=subprocess.run([sys.executable,'-I','-S','-B',str(src),'--directory',str(src.parent),'setup','--checkout',str(a.checkout)],capture_output=True)
assert r.returncode!=0 and not old.parse(r.stdout)['ok']
print('No projection/build/receipt generation; light checks passed')
