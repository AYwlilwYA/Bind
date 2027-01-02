#!/usr/bin/env python3
"""Explicit Date@1 + UTC@1 public source connection, actual original dual plan.
No installed catalogue, policy approval, Store, core or language profile change.
"""
import argparse,hashlib,importlib.util,json,os,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
MANIFEST='b0b2b0ab2f5fd9a0c04b3861d949ae92248fedc5c00f62fdc5a98a714827960e'
ORIGINAL='70b313f5994bca6ed2689a535b58dc9eff23193f82cf825f315a3ca87f986e13'
CLI_SHA={'0b8232e0cdb3ba50e059ce60429721252e59de98fb06538ccb25c820c4faf2cd','a680df673e565d88096972354b107337245e82ea9e074cb38e16d0b4f7d814d2'}
H=lambda b:hashlib.sha256(b).hexdigest()
os.environ['PYTHONDONTWRITEBYTECODE']='1'
def main():
 p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False);p.add_argument('--repo',required=True)
 q=p.add_subparsers(dest='action',required=True);f=q.add_parser('find');f.add_argument('query')
 a=q.add_parser('prepare')
 for k in ('bind','attestation','attestation-sha256','text-source','rules-text','output'):a.add_argument('--'+k,required=True)
 a.add_argument('--package',default='App.Invoice');a.add_argument('--entry',default='invoice')
 args=p.parse_args();repo=Path(args.repo).absolute();src=repo/'v24/bind-public-library-stage-research/public-libraries.py'
 if src.resolve()!=src or H(src.read_bytes())!=ORIGINAL:raise ValueError('exact original public candidate validator required')
 spec=importlib.util.spec_from_file_location('original_public_library',src);o=importlib.util.module_from_spec(spec);raw=src.read_bytes()
 if H(raw)!=ORIGINAL:raise ValueError('original validator changed')
 exec(compile(raw,str(src),'exec'),o.__dict__)
 manifest=HERE/'catalog-date.json';args.manifest=manifest;args.manifest_sha256=MANIFEST
 repo,m,mb,d,payload=o.catalog(args);o.need(set(payload)=={'Bind.Date@1','Bind.Time.UTC@1'},'E_PIN','exact two library candidates')
 if args.action=='find':
  ret={'ok':True,'matches':[r for r in d['rows']if args.query.lower()in ' '.join([r['coordinate'],*r['exports']]).lower()],'approval_granted':False,'workspace_created':False}
  print(json.dumps(ret,ensure_ascii=False));return
 cli=o.path(args.bind);att=o.path(args.attestation);out=o.path(args.output);cb=o.capture(cli,2*1024*1024);ab=o.capture(att,o.MAX_MANIFEST)
 o.need(H(cb)in CLI_SHA and os.access(cli,os.X_OK),'E_ENGINE','exact current real 521/522 original CLI required')
 o.need(o.SHA.fullmatch(args.attestation_sha256)and H(ab)==args.attestation_sha256 and att.name=='attestation.json','E_PIN','exact actual local Core attestation')
 t=o.path(args.text_source);r=o.path(args.rules_text);tb=o.capture(t,o.MAX_TEXT);rb=o.capture(r,o.MAX_TEXT);o.need(t!=r,'E_INPUT','distinct independently authored rules')
 forbidden={repo,cli.parent.parent,att.parent.parent}
 for z in (cli,att):
  for parent in z.parents:
   if (parent/'learning.json').exists()or(parent/'learning-current.json').exists():forbidden.add(parent)
 o.need(not any(out.is_relative_to(z)for z in forbidden)and not os.path.lexists(out)and out.parent.is_dir(),'E_OUTPUT','fresh external directory')
 out.mkdir(mode=0o700);lib=out/'libraries';lib.mkdir()
 protected={m:mb,cli:cb,att:ab,t:tb,r:rb}
 def put(q,b):o.put(q,b);protected[q]=b
 put(out/'main.bind',tb);put(out/'rules.bind',rb)
 for k,b in payload.items():put(lib/(k+'.json'),b)
 def watch():o.need(all(o.capture(p,max(len(b),1))==b for p,b in protected.items()),'E_STALE','public source or review input changed')
 def plan(tag,lock=None):
  watch();rev=out/('review.json'if lock else 'discovery-review.json');dest=out/('accepted'if lock else 'candidate-not-accepted')
  cmd=[str(cli),'project','source-local','plan','--text-source',str(out/'main.bind'),'--rules-text',str(out/'rules.bind'),'--library-dir',str(lib),'--attestation',str(att),'--attestation-sha256',args.attestation_sha256,'--review',str(rev),'--directory',str(dest),'--package',args.package,'--version','1','--entry',args.entry]
  if lock:cmd+=['--library-lock',str(lock)]
  z=subprocess.run(cmd,capture_output=True,env=os.environ,timeout=240)
  o.put(out/(tag+'.stdout'),z.stdout);o.put(out/(tag+'.stderr'),z.stderr)
  x=o.parse(z.stdout);o.need(z.returncode==0 and x.get('ok')is True,'E_PLAN','actual original plan refused: '+str(x.get('code'))+' '+str(x.get('error',x.get('message',''))))
  o.need(all(x.get(k)is False for k in ('approval_granted','workspace_created','business_accepted'))and H(o.capture(rev,o.MAX_PACKAGE))==x['review_sha256'],'E_PIN','actual original review identity differs')
  watch();return x,rev
 first,_=plan('discovery');lock=first['complete_lock'];by={x['coordinate']:x for x in d['rows']}
 selected=[z['id']+'@'+z['version']for z in lock['packages']]
 o.need(selected==['Bind.Date@1','Bind.Time.UTC@1']and all(z['sha256']==by[z['id']+'@'+z['version']]['canonical_sha256']for z in lock['packages']),'E_LIBRARY_LOCK','actual original complete dependency lock differs')
 lp=out/'lock.json';put(lp,o.C(lock))
 final,rev=plan('explicit',lp)
 keys=('source_sha256','policy_sha256','entry','checked','policy','complete_lock','locked_provenance_sha256','engine_pins_sha256','local_core_sha256','attestation_sha256','cli_sha256','independent_rules_readable')
 o.need(final['lock_source']=='explicit_existing'and all(first[k]==final[k]for k in keys),'E_PIN','original explicit plan differs from discovery')
 result={'ok':True,'selected_coordinates':selected,'complete_lock':lock,'review_file':str(rev),'review_sha256':final['review_sha256'],'destination':str(out/'accepted'),'checked_ir_sha256':final['checked']['checked_ir_sha256'],'actual_plan_comparison_fields':list(keys),'approval_granted':False,'business_accepted':False,'workspace_created':False,'runtime_execution':False,'host_granted':False,'official_install':False}
 o.put(out/'prepared.json',o.C(result));print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':
 try:main()
 except Exception as e:
  print(json.dumps({'ok':False,'code':getattr(e,'code','E_INPUT'),'error':str(e)},ensure_ascii=False));raise SystemExit(2)
