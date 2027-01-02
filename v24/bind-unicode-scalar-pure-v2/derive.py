#!/usr/bin/env python3
"""Rebuild exact derived Unicode v2 source on stdout; no file writes."""
import argparse,copy,hashlib,json,pathlib,subprocess,sys
COMMIT='401da1b00f09f21f789875e1c3caff0dc2ec19f9'
C=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
H=lambda b:hashlib.sha256(b).hexdigest()
def need(ok,message):
 if not ok:raise ValueError(message)
def main():
 p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False);p.add_argument('--repo',required=True);a=p.parse_args();repo=pathlib.Path(a.repo).absolute();need(repo.resolve()==repo and repo.is_dir(),'exact repository required')
 proof=json.loads((pathlib.Path(__file__).resolve().parent/'dependency-proof.json').read_bytes());objects={}
 for path,sha in proof['old'].items():
  raw=subprocess.check_output(['/usr/bin/git','-C',str(repo),'show',COMMIT+':'+path],timeout=30);need(H(raw)==sha,'exact original public source differs');objects[path]=json.loads(raw)
 old=objects['v24/bind-v102-unicode-scalar/library/Bind.Unicode.Scalar@1.json'];small=objects['v24/bind-csv-pure-local-research/Bind.Bytes.Pure@1.json'];std=objects['v24/v15-standard-library/stdlib/Bind.Std@9.json']
 a=std['modules']['typed_daily']['defs']['bytes.decode_utf8'];b=small['modules']['bytes']['defs']['bytes.decode_utf8'];need(a==b and H(C(a))==proof['exact_decoder_equal_sha256'],'strict decoder definition differs')
 def calls(obj):
  if isinstance(obj,dict):
   if obj.get('op')=='call':yield obj['target']
   for v in obj.values():yield from calls(v)
  elif isinstance(obj,list):
   for v in obj:yield from calls(v)
 need(not list(calls(a)) and [t for t in calls(old)if isinstance(t,dict)]==[{'def':'bytes.decode_utf8','package':'Bind.Std','version':'9'}],'external callable closure differs')
 new=copy.deepcopy(old);new['version']='2';new['modules']['scalar']['defs']['decode']['body'][1]['value']['target'].update(package='Bind.Bytes.Pure',version='1')
 raw=C(new);need(H(raw)==proof['new_sha256'],'derived source differs');sys.stdout.buffer.write(raw)
if __name__=='__main__':main()
