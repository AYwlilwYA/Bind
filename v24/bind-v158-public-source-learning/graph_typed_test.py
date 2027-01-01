#!/usr/bin/env python3
"""Public source-learning synthetic-only regression after genuine local build.
Usage: python3 -I -S -B test.py /absolute/learning-root /absolute/new/evidence
No installed manifest, private binary or production approval. Program rules in
this test are independent literal synthetic expectations, authorized only for tests.
"""
from pathlib import Path
import hashlib,json,os,subprocess,sys,traceback,copy
assert len(sys.argv)==3
L=Path(sys.argv[1]).resolve(strict=True);E=Path(sys.argv[2]).absolute()
B=L/'source/bind-public-cli-release-v158-next/bind';A=L/'work/local-core/attestation.json';LIB=L/'work/libraries'
assert B.is_file() and os.access(B,os.X_OK) and A.is_file() and LIB.is_dir()
assert not (B.parent/'PACK-MANIFEST.json').exists() and not E.is_relative_to(L/'source') and not os.path.lexists(E) and E.parent.resolve()==E.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(B)=='ef7df469d4a1f0d8a971436be6314c09e3f9abc74b414296cd210adabc90ccc3'
assert sha(LIB/'Bind.Data.MapPatch@1.json')=='0b677499f68f45bd5860cacd927eaea0786d23917b674327895db2b337da5ab9'
AH=sha(A);ad=json.loads(A.read_bytes());assert ad['official_equivalence_claimed'] is False and ad['authority_granted'] is False and ad['native_target_admitted'] is False
E.mkdir(mode=0o700);seq=0
def cmd(w,label,*args,code=None):
 global seq;seq+=1;p=E/(f'{seq:03d}-{label}')
 z=subprocess.run([str(B),'project','source-local',*map(str,args)],cwd=w,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},capture_output=True,timeout=240)
 Path(str(p)+'.stdout.json').write_bytes(z.stdout);Path(str(p)+'.stderr').write_bytes(z.stderr);Path(str(p)+'.rc').write_text(str(z.returncode))
 j=json.loads(z.stdout)
 if code is None:assert z.returncode==0 and j['ok'] is True,(label,j)
 else:assert z.returncode!=0 and j['ok'] is False and j['code']==code,(label,j)
 return j
def write(p,text):
 with p.open('x',encoding='utf8')as f:f.write(text)
def save(p,v):write(p,json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False))
def create(name,source,rules):
 w=E/name;w.mkdir(mode=0o700);d=w/'accepted';s=w/'main.bind';r=w/'rules.bind';rv=w/'review.json'
 write(s,source);write(r,rules)
 p=cmd(w,name+'-plan','plan','--text-source',s,'--rules-text',r,'--library-dir',LIB,'--attestation',A,'--attestation-sha256',AH,'--review',rv,'--directory',d)
 assert p['review_sha256']==sha(rv) and p['approval_granted'] is False and p['business_accepted'] is False and not d.exists()
 x=cmd(w,name+'-start','start','--review',rv,'--review-sha256',p['review_sha256'],'--accept-reviewed-rules','--directory',d)
 assert x['program']==json.loads((d/'pin.json').read_bytes()) and x['program']['revision']==1 and x['official_equivalence_claimed'] is False
 return w,d,x
def req(w,d,label,q,pin=None,action='query',more=(),code=None):
 f=w/(label+'.request.json');save(f,q)
 return cmd(w,label,action,'--locator',d/'locator.json','--local-pin',pin or d/'pin.json','--request-file',f,*more,code=code)
def run(w,d,label,args,expected,pin=None,code=None):
 f=w/(label+'.args.json');save(f,args)
 x=cmd(w,label,'run','--locator',d/'locator.json','--local-pin',pin or d/'pin.json','--args-file',f,code=code)
 if code is None:assert x['core']['value']==expected,(label,x['core']['value'])
 return x
def rules(cases):
 return '\n'.join('case('+repr(n)+', '+', '.join(k+'='+repr(v)for k,v in args.items())+', expected='+repr(e)+')' for n,args,e in cases)+'\n'
try:
 w,d,s=create('graph','def main(a: i64, b: i64) -> i64:\n    if a < 0:\n        return b - 1\n    return a + b\n',rules([('neg',{'a':-2,'b':5},4),('one',{'a':1,'b':5},6)]))
 run(w,d,'before-zero',{'a':0,'b':5},5)
 defs=req(w,d,'defs',{'relation':'standard-definitions','max_bytes':8192})
 df=defs['entry'];ns=req(w,d,'nodes',{'relation':'node-list','definition_id':df,'max_bytes':8192})
 [node]=[n['node_id'] for n in ns['nodes']if n['kind']=='expr' and n['path']==['body',0,'cond']]
 o=req(w,d,'options',{'relation':'standard-edit-options','node_id':node})
 assert o['current_operator']=='lt' and 'le' in o['allowed_operators']
 edit={**o['request_template'],'new_operator':'le'}
 v=req(w,d,'preview',edit,action='preview');token=v['preview']['preview_token']
 nextpin=w/'pin2.json'
 c=req(w,d,'commit',edit,action='commit',more=('--preview-token',token,'--next-pin',nextpin))
 assert c['committed'] and c['program']['revision']==2 and json.loads(nextpin.read_bytes())==c['program']
 run(w,d,'after-zero',{'a':0,'b':5},4,nextpin)
 req(w,d,'stale',{'relation':'standard-definitions'},code='E_STALE')
 o2=req(w,d,'options2',{'relation':'standard-edit-options','node_id':node},nextpin)
 assert o2['node_id']==node and o2['current_operator']=='le'
 bad={**o2['request_template'],'new_operator':'gt'}
 v2=req(w,d,'bad-preview',bad,nextpin,'preview')
 pn=w/'rejected-pin.json'
 req(w,d,'bad-commit',bad,nextpin,'commit',('--preview-token',v2['preview']['preview_token'],'--next-pin',pn),code='E_VALIDATOR')
 assert not pn.exists()
 run(w,d,'after-rejected',{'a':0,'b':5},4,nextpin)
 # Existing publicly identified generic library, exact local package file.
 src='use("Bind.Data.MapPatch@1::apply", "patch", {"T":{"record":{"quantity":"i64","revision":"i64","status":"text"}}})\ndef main(base: Param("patch", "base"), changes: Param("patch", "changes")) -> Returns("patch"):\n    return patch(base=base, changes=changes)\n'
 def stock(q,r):return {'quantity':q,'revision':r,'status':'active'}
 def some(v):return {'case':'Some','value':v}
 none={'case':'None','value':None};base={'apple':stock(10,1),'beans':stock(8,4)}
 change={'key':'apple','before':some(base['apple']),'after':some(stock(9,2))}
 changed={'apple':stock(9,2),'beans':base['beans']}
 mt={'map':{'record':{'quantity':'i64','revision':'i64','status':'text'}}}
 cs=[('success',{'base':base,'changes':[change]},{'case':'Ok','value':{'entries':changed,'type':mt}}),
     ('missing',{'base':base,'changes':[change,{'key':'date','before':some(stock(99,0)),'after':none}]},{'case':'Error','value':{'kind':'Missing','index':1,'key':'date'}}),
     ('duplicate',{'base':base,'changes':[change,change]},{'case':'Error','value':{'kind':'Duplicate','index':1,'key':'apple'}})]
 w,d,s=create('typed-map',src,rules(cs))
 assert len(s['gate']['cases'])==3 and s['gate']['status']=='tested' and s['gate']['not_all_inputs_proved'] is True
 defs=req(w,d,'typed-definitions',{'relation':'standard-definitions','max_bytes':8192})
 assert any(r['definition_id']=='App.Local@1::patch' and r['app_owned'] for r in defs['definitions'])
 assert any(r['definition_id']=='Bind.Data.MapPatch@1::apply' and not r['app_owned'] for r in defs['definitions'])
 ns=req(w,d,'typed-adapter-nodes',{'relation':'node-list','definition_id':'App.Local@1::patch','max_bytes':8192})
 [n]=[r['node_id'] for r in ns['nodes']if r['kind']=='expr' and r['path']==['body',0,'value']]
 v=req(w,d,'typed-adapter-call',{'relation':'node','node_id':n})['node']['value']
 assert v['op']=='call' and v['target']=='Bind.Data.MapPatch@1::apply'
 for name,ar,expected in cs:run(w,d,'typed-'+name,ar,expected)
 save(E/'SUMMARY-GO.json',{'ok':True,'source_local_only':True,'commands':seq,'local_core_sha256':ad['core_sha256'],'graph_same_node_id':node,'graph_revision2':True,'uncovered_zero_before_after':[5,4],'invalid_edit_refused':True,'stale_pin_refused':True,'typed_library_cases':3,'typed_adapter_private_local':True,'no_partial_error_result':True,'native_or_installed_claim':False})
except BaseException:
 write(E/'SUMMARY-HOLD.txt',traceback.format_exc());raise
