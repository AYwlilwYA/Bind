"""Actual compiler entrance refusal cases; generated test sources never execute."""
from pathlib import Path
import sys,subprocess,json,os
d=Path(__file__).resolve().parent;b,t=map(Path,sys.argv[1:]);(t/'sources').mkdir()
s=(d/'second.c').read_text();env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
cases={
'unknown-header':s.replace('#include <stddef.h>','#include <stdio.h>'),
'user-macro':s.replace('#include <stddef.h>','#include <stddef.h>\n#define LIMIT 64'),
'unknown-call':s.replace('static uint64_t tally','uint64_t foreign(unsigned);\nstatic uint64_t tally').replace('sum+=x;','sum+=foreign(x);'),
'write-pointer':s.replace('const uint8_t *p','uint8_t *p').replace('unsigned x=p[i];','unsigned x=p[i];p[i]=1;'),
'overread-induction':s.replace('unsigned x=p[i];','unsigned x=p[i+1];'),
'exported-root':s.replace('static uint64_t tally','uint64_t tally'),
'unsafe-shift':s.replace('sum+=x;','sum+=((uint64_t)x<<x);'),
'other-loop':s.replace('for(size_t i=0;i<n;i++)','for(size_t i=0;i<n;i+=2)'),
'static-state':s.replace('uint64_t sum=0;','static uint64_t sum=0;')
}
rows=[]
for name,txt in cases.items():
 p=t/'sources'/(name+'.c');p.write_text(txt);out=t/(name+'.out')
 x=subprocess.run([sys.executable,'-B',str(d/'hosted_leaf.py'),str(b),str(p),'tally','64',str(out)],capture_output=True,timeout=30,env=env)
 q=json.loads(x.stdout);assert x.returncode and not out.exists() and q.get('ok')is False and q.get('published')is False,(name,q,x.stderr)
 rows.append({'case':name,'rc':x.returncode,'reason':q['error'],'no_output':True})
print(json.dumps(rows,sort_keys=True))
