"""Exact local evidence transport, no source execution or authority edits."""
from pathlib import Path
import hashlib,json,sqlite3,stat
from occurrence_graph import need,canon,sha
MAX=32*1024*1024
def rawsha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def parse(raw):
 def pair(xs):
  d={}
  for k,v in xs:need(k not in d,'duplicate evidence field');d[k]=v
  return d
 return json.loads(raw,object_pairs_hook=pair,parse_constant=lambda k:(_ for _ in ()).throw(ValueError('invalid JSON constant')))
def file(path,digest):
 p=Path(path);s=p.lstat();need(stat.S_ISREG(s.st_mode)and s.st_size<=MAX,'bounded regular evidence file required')
 raw=p.read_bytes();need(hashlib.sha256(raw).hexdigest()==digest,'exact evidence digest mismatch: '+p.name);return p,raw
def jfile(path,digest):
 p,raw=file(path,digest);return parse(raw)
def ref(x):
 need(type(x)is dict and set(x)=={'path','sha256'},'explicit evidence file and independent SHA required');p=Path(x['path']);need(p.is_absolute(),'use exact absolute evidence file locator');return p,x['sha256']
def get(x):
 p,h=ref(x);return jfile(p,h)
def ro(path,digest):
 p,_=file(path,digest);need(not Path(str(p)+'-wal').exists()and not Path(str(p)+'-shm').exists(),'use quiescent SQLite backup')
 d=sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);d.row_factory=sqlite3.Row
 d.execute('pragma query_only=on');d.execute('pragma trusted_schema=off');need(d.execute('pragma integrity_check').fetchone()[0]=='ok','invalid SQLite snapshot');return d
def rows(d,q,args=()):
 x=d.execute(q,args).fetchmany(16001);need(len(x)<=16000,'row bound');return [dict(y)for y in x]
def one(xs,why):
 need(len(xs)==1,why);return xs[0]
