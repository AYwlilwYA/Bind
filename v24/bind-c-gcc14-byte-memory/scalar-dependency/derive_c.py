"""Explicit pure closed bundle -> exact scalar-flat checked projection -> existing C target.
Never silently flatten other schemas, grants, imports, constraints, resources, or changed effects.
"""
import pathlib,json,sys,copy,hashlib,subprocess,tempfile
from ssa_bridge import need,can,sha,Refuse

def convert(g):
 need(set(g)=={'schema','entry','packages'}and g['schema']=='bind-bundle-v1','only exact ordinary scalar bundle with no other authority fields')
 def coord(x):
  need(set(x)=={'package','version','def'}and all(isinstance(v,str)for v in x.values()),'exact actual stable bundle target');return x['package']+'@'+x['version']+'::'+x['def']
 ds={};owners={}
 for p in g['packages']:
  need(set(p)=={'id','version','exports','defs'},'no imports, constraints, resource or package metadata dropped');owner=p['id']+'@'+p['version'];need(owner not in owners,'duplicate package coordinate');owners[owner]=set(p['exports'])
  for k,d in p['defs'].items():
   id=owner+'::'+k;need(id not in ds and set(d)=={'params','returns','body'},'only exact ordinary scalar function fields');ds[id]=copy.deepcopy(d)
 def walk(x,owner):
  if isinstance(x,dict):
   if x.get('op')=='call':
    target=coord(x['target']);need(target in ds,'unknown actual bundle target');o,k=target.split('::',1);need(o==owner or k in owners[o],'cross-package target not exported');x['target']=target
   for v in x.values():walk(v,owner)
  elif isinstance(x,list):
   for a in x:walk(a,owner)
 for k,d in ds.items():walk(d,k.split('::',1)[0])
 e=coord(g['entry']);need(e in ds,'actual entry absent');return {'schema':1,'entry':e,'defs':ds}
def checked(core,p):
 r=subprocess.run([str(core),'translate',str(p),'--expect-source-sha',sha(p.read_bytes())],capture_output=True,timeout=60);j=json.loads(r.stdout);need(r.returncode==0 and j['ok'] and j['independent_transport_verified']and j['checked_ir_serializable'],'actual independent checked source required');wire=can(j['ir']);need(sha(wire)==j['checked_ir_sha256'],'actual canonical checked wire digest differs');return wire,j
if __name__=='__main__':
 source,flat,core=map(pathlib.Path,sys.argv[1:]);need(not flat.exists()and not flat.is_symlink()and flat.parent.is_dir(),'new derived projection file required');raw=source.read_bytes();g=json.loads(raw);need(raw==can(g),'canonical checked source snapshot required');f=convert(g);fb=can(f)
 with tempfile.TemporaryDirectory(prefix='bind-c-gcc14-scalar-projection-',dir='/tmp')as td:
  temp=pathlib.Path(td)/'projection.json';temp.write_bytes(fb);a,ja=checked(core,source);b,jb=checked(core,temp);need(a==b,'independently checked bundle-to-scalar-flat wire differs');need(source.read_bytes()==raw,'source changed before derived projection publication')
 with flat.open('xb')as out:out.write(fb)
 print(json.dumps({'exact_independently_checked_ir_equal':True,'original_source_sha256':sha(raw),'flat_source_sha256':sha(fb),'checked_ir_sha256':sha(a)}))
