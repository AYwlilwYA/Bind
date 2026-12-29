#!/usr/bin/env python3
"""Exercise the optional locally available pinned Java tools and ordinary Bind JAR producer."""
from pathlib import Path
import argparse, hashlib, json, os, shutil, subprocess, sys
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--bind',type=Path,required=True);p.add_argument('--fixtures',type=Path,required=True);p.add_argument('--directory',type=Path,required=True)
a=p.parse_args();out=a.directory.absolute();out.mkdir();bind=a.bind.resolve();tests=a.fixtures.resolve()
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
def call(*args,input=None):return subprocess.check_output([str(x)for x in args],input=input,env=env,text=True)
j=shutil.which('java');assert j is not None,'E_ENGINE: exact local Java tools unavailable'
jdk=Path(j).resolve().parent.parent
for n,h in {'bin/java':'4b384afb65f3d79edb5b8d0a089e7d50073c954e7a0b2775fc4c47ca50355d70','lib/modules':'04c6a3549da9ce4b86d5c84c786709531dec5cb1f28389b719ec64bd75e023ac','release':'7c62f38a96da5ad023e5884844cf1b64b05d01b346065ae234d3b330995a7a11'}.items():assert sha(jdk/n)==h,('E_ENGINE: exact JDK module pin differs',n)
jar=out/'settlement.jar';args=[bind,'compile-target','--target','java','--standard','bind-0.1','--source',tests/'source.json','--java-package','demo.bind','--java-class','Settlement']
for x in ('report=Biz.Report@1::report','quote=Biz.Price@1::quote','eligible=Biz.Policy@1::eligible','triangle=Biz.Math@1::triangle','risk=Biz.Policy@1::risk','checkDivide=Biz.Policy@1::check_div_if'):args+=['--java-export',x]
receipt=json.loads(call(*args,'--output',jar));assert receipt['ok'] and receipt['target']=='java' and receipt['business_accepted'] is False
assert sha(jar)=='11b6248acd6fb265ce913c65ba9299927f4eac884037f51b3aa6f1218fde1ad4'
c=out/'consumer';c.mkdir();call(j,'-m','jdk.compiler/com.sun.tools.javac.Main','-cp',jar,'-d',c,tests/'Consumer.java')
actual=call(j,'-cp',str(c)+os.pathsep+str(jar),'Consumer',input=(tests/'consumer-input.txt').read_text()).splitlines()
expected=[]
for r in json.loads(call(sys.executable,tests/'oracle.py')):
 expected.append('OK '+(str(r['value']).lower() if type(r['value']) is bool else str(r['value'])) if r['ok']else 'ERR '+r['code'])
assert len(expected)==166 and actual==expected
m=json.loads((out/'settlement.jar.manifest.json').read_text());assert m['target_classfile_major']==52 and not m['javac_api_baseline_verified'] and not m['business_accepted']
result={'ok':True,'jar_sha256':sha(jar),'independent_consumer_cases':len(actual),'normal':sum(x.startswith('OK ')for x in actual),'traps':sum(x.startswith('ERR ')for x in actual),'target_classfile_major':52,'actual_JDK':'21.0.13.1 exact modules','business_accepted':False,'no_Java8_API_runtime_Android_claim':True,'source_checked_only':True}
(out/'verification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
