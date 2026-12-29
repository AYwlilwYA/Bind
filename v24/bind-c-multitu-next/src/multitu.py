"""Closed multi-TU C11 fixed32 linkage/identity projection over the existing converter.
No new executable semantics, preprocessor execution, or duplicated code authority.
"""
from __future__ import annotations
import argparse,copy,hashlib,importlib.util,json,os,re,stat,sys,uuid,tempfile
from pathlib import Path,PurePosixPath
from pycparser import c_ast,c_parser,c_generator
H=Path(__file__).resolve().parents[1];ROOT=H.parent
BRIDGE=ROOT/'bind-selfhost-v2/experiments/c-bidir-typed32/bridge.py'
BRIDGE_SHA='f292800ea7f819ff93ec35f51f637d3472c3295afa184d213a9f9fd5450787ee'
HEADER=BRIDGE.with_name('bind_checked32.h');HEADER_SHA='55d0aec794ae864c14f50724a52f962e3024739a4f99354940b4e0f41a3d16ad'
def rawsha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if rawsha(BRIDGE)!=BRIDGE_SHA or rawsha(HEADER)!=HEADER_SHA:raise ImportError('exact fixed32 bridge/header required')
spec=importlib.util.spec_from_file_location('_bind_multi_c32',BRIDGE);b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
Error=b.BridgeError;need=b.req;canon=b.canon;sha=b.digest
SCHEMA='bind-c-project-fixed32-v1';MAP='bind-c-multitu-identity-v1';PROFILE='c-fixed32-multi'
MAX=4*1024*1024;GEN=c_generator.CGenerator()
ID=re.compile(r'[A-Za-z][A-Za-z0-9_.-]{0,95}\Z')
def exact(x,keys):return isinstance(x,dict) and set(x)==set(keys)
def uuidid(prefix):return prefix+'-'+uuid.uuid4().hex
def parse(raw):
 def unique(pairs):
  d={}
  for k,v in pairs:
   need(k not in d,'E_SCHEMA','duplicate JSON key '+k);d[k]=v
  return d
 def bad(x):raise Error('E_SCHEMA','nonfinite JSON')
 return json.loads(raw,object_pairs_hook=unique,parse_constant=bad)
def safe_rel(s):
 need(isinstance(s,str) and 0<len(s)<=240 and '\\' not in s and '\0' not in s,'E_INPUT','invalid relative project path')
 p=PurePosixPath(s)
 need(not p.is_absolute() and str(p)==s and all(x not in ('','.','..') and re.fullmatch(r'[A-Za-z0-9_.-]+',x) for x in p.parts),'E_INPUT','path outside explicit project root')
 return p
def read_regular(root,rel):
 p=root
 for k in safe_rel(rel).parts:
  p=p/k;need(not p.is_symlink(),'E_INPUT','symlink project input denied: '+rel)
 fd=os.open(p,os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK|os.O_NOFOLLOW)
 try:
  st=os.fstat(fd);need(stat.S_ISREG(st.st_mode) and st.st_size<=MAX,'E_RESOURCE','bounded regular source file required')
  with os.fdopen(fd,'rb',closefd=False)as f:data=f.read(MAX+1)
  need(len(data)<=MAX,'E_RESOURCE','source file too large')
  return data
 finally:os.close(fd)
def read_project(path):
 path=Path(path).absolute();root=path.parent.resolve();doc=parse(read_regular(root,path.name))
 need(exact(doc,['schema','project_id','units','headers','entry']) and doc['schema']==SCHEMA and isinstance(doc['project_id'],str) and ID.fullmatch(doc['project_id']),'E_SCHEMA','exact project manifest')
 all_paths={};all_ids=set()
 for kind,suffix in [('units','.c'),('headers','.h')]:
  rows=doc[kind];need(isinstance(rows,list) and len(rows)<=128,'E_RESOURCE','bounded explicit C project components')
  for row in rows:
   need(exact(row,['id','path']) and isinstance(row['id'],str) and ID.fullmatch(row['id']) and row['id']not in all_ids,'E_SCHEMA','unique stable unit/header ID')
   rel=str(safe_rel(row['path']));need(rel.endswith(suffix) and rel not in all_paths and PurePosixPath(rel).name!='bind_checked32.h','E_INPUT','unique declared source/header path (adapter name reserved)')
   all_ids.add(row['id']);all_paths[rel]=row
 need(bool(doc['units']),'E_SCHEMA','at least one translation unit')
 ent=doc['entry'];need(exact(ent,['linkage','symbol','unit']) and ent['linkage']in ('external','internal') and isinstance(ent['symbol'],str) and (ent['unit'] is None if ent['linkage']=='external' else ent['unit'] in {x['id']for x in doc['units']}),'E_SCHEMA','explicit entry linkage/symbol/unit')
 raw={k:read_regular(root,k)for k in all_paths};need(sum(map(len,raw.values()))<=MAX,'E_RESOURCE','whole project transport exceeds limit')
 # A local checked ABI header, if present beside a source, must be exact.
 for rel in all_paths:
  adjacent=root.joinpath(*PurePosixPath(rel).parent.parts)/HEADER.name
  if os.path.lexists(adjacent):need(adjacent.is_file() and not adjacent.is_symlink() and rawsha(adjacent)==HEADER_SHA,'E_PIN','checked adapter shadowing denied')
 return doc,raw,root
def strip(text,path):
 need(not any(ord(c)<32 and c not in '\t\r\n' for c in text),'E_UNSUPPORTED','unsupported C control character',path)
 need(not re.search(r'\\(?:\r?\n|u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8})|\?\?[=/\'()!<>-]',text),'E_UNSUPPORTED','line splicing/trigraph/universal identifiers unsupported',path)
 def sub(m):
  raw=m.group()
  return ''.join('\n' if z=='\n' else ' 'for z in raw) if raw.startswith(('//','/*')) else raw
 return b.base.comment_pattern.sub(sub,text).splitlines()
def head_guard(lines,path):
 non=[i for i,x in enumerate(lines)if x.strip()]
 if not non:return None,lines
 a,z=non[0],non[-1];m=re.fullmatch(r'\s*#\s*ifndef\s+([A-Za-z][A-Za-z0-9_]*)\s*',lines[a])
 if not m:return None,lines
 need(len(non)>=3 and re.fullmatch(r'\s*#\s*define\s+'+re.escape(m[1])+r'\s*',lines[non[1]]) and re.fullmatch(r'\s*#\s*endif\s*',lines[z]),'E_UNSUPPORTED','only exact outer conventional include guard',path)
 out=list(lines);out[a]=out[non[1]]=out[z]='';need(not any(re.search(r'\b'+re.escape(m[1])+r'\b',x)for x in out),'E_UNSUPPORTED','include-guard macro used in semantic source',path)
 return m[1],out
def key(unit,symbol,linkage):return 'external:'+symbol if linkage=='external' else 'internal:'+unit+':'+symbol
def get_entry(doc):
 e=doc['entry'];return key(e['unit'],e['symbol'],e['linkage'])
class Project:
 def __init__(self,manifest):
  self.doc,self.raw,self.root=read_project(manifest)
  self.headers={x['path']:x['id']for x in self.doc['headers']}
  self.units={x['id']:x['path']for x in self.doc['units']}
  self.lines={p:strip(r.decode('utf8'),p)for p,r in self.raw.items()}
  self.guards={};seen={}
  for p in self.headers:
   g,l=head_guard(self.lines[p],p);self.lines[p]=l;self.guards[p]=g
   if g:need(g not in seen,'E_UNSUPPORTED','duplicate include guard across headers',p);seen[g]=p
  # The guard macro is exclusively structural in the whole project,
  # including other headers and TUs (reject instead of widening macro support).
  for p,l in self.lines.items():
   for g in seen:need(not any(re.search(r'\b'+re.escape(g)+r'\b',x)for x in l),'E_UNSUPPORTED','project references include guard macro as a value or directive',p)
  self.functions={};self.declarations=[];self.calls=[];self.includes=[];self.origins={}
  self.parse_all()
 def expand(self,unit):
  standard=set();seen=set();stack=[];helpers=False;orig=[]
  def file(p):
   nonlocal helpers
   need(len(stack)<32 and p not in stack,'E_UNSUPPORTED','cyclic or too-deep local include',p)
   if p in self.headers and self.guards[p] and p in seen:return []
   if p in self.headers:seen.add(p)
   stack.append(p);out=[]
   for i,line in enumerate(self.lines[p],1):
    if line.lstrip().startswith(('#','%:')):
     m=re.fullmatch(r'\s*#\s*include\s*(<stdint\.h>|<stdbool\.h>|"[^"\r\n]+")\s*',line)
     need(m is not None,'E_UNSUPPORTED','no arbitrary macro/preprocessing/directive admitted',f'{p}:{i}')
     tok=m[1]
     if tok.startswith('<'):standard.add(tok)
     elif tok=='"bind_checked32.h"':helpers=True
     else:
      rel=str(safe_rel(tok[1:-1]));local=str(PurePosixPath(p).parent/rel)
      # Match normal quoted lookup (current file then explicit project root),
      # but only files declared by manifest are allowed.
      choices=[q for q in (local,rel)if q in self.headers]
      # The real C compiler would search the including file's directory
      # first. Do not silently ignore an undeclared shadow at that location.
      for candidate in dict.fromkeys((local,rel)):
       if candidate not in self.headers and os.path.lexists(self.root/candidate):
        raise Error('E_REF','undeclared file shadows header lookup: '+candidate,f'{p}:{i}')
       if candidate in self.headers:break
      need(bool(choices),'E_REF','include not declared by project manifest: '+rel,f'{p}:{i}')
      q=choices[0];self.includes.append({'unit_id':unit,'from':p,'to_header_id':self.headers[q],'to':q,'line':i})
      out.extend(file(q))
     out.append(('',p,i))
    else:out.append((line,p,i))
   stack.pop();return out
  rows=file(self.units[unit]);need(helpers or standard=={'<stdint.h>','<stdbool.h>'},'E_UNSUPPORTED','unit requires actual fixed32 type headers or checked ABI adapter',unit)
  need(sum(len(x[0])for x in rows)<=MAX and len(rows)<=200000,'E_RESOURCE','expanded project unit too large',unit)
  orig=[(p,i)for _,p,i in rows];self.origins[unit]=orig
  text='typedef int int32_t; typedef unsigned int uint32_t; typedef _Bool bool;\n'+'\n'.join(x[0]for x in rows)
  try:tree=c_parser.CParser().parse(text,filename=unit)
  except Exception as e:raise Error('E_SYNTAX',str(e),unit)from e
  return tree.ext[3:],helpers
 def site(self,unit,node):
  c=node.coord
  if c is None or not 0<=c.line-2<len(self.origins[unit]):return {'unit_id':unit,'path':self.units[unit],'line':0,'column':0}
  p,i=self.origins[unit][c.line-2];return {'unit_id':unit,'path':p,'line':i,'column':c.column}
 def parse_all(self):
  self.helper_units={}
  for unit in sorted(self.units):
   ext,has_helpers=self.expand(unit);self.helper_units[unit]=has_helpers;visible={}
   for node in ext:
    isdef=isinstance(node,c_ast.FuncDef);d=node.decl if isdef else node
    need(isinstance(d,c_ast.Decl) and isinstance(d.type,c_ast.FuncDecl) and d.name and not b.reserved_c_name(d.name) and d.name!='main','E_UNSUPPORTED','closed scalar functions/prototypes only, no global/static data',str(self.site(unit,node)))
    loc=self.site(unit,d);need(not(isdef and loc['path'] in self.headers),'E_UNSUPPORTED','headers contain prototypes only',str(loc))
    need(d.storage in ([],['extern'],['static']),'E_UNSUPPORTED','only ordinary extern/internal function linkage',str(loc))
    link='internal'if d.storage==['static']else'external';k=key(unit,d.name,link)
    need(d.name not in visible or visible[d.name]==k,'E_UNSUPPORTED','mixed internal/external declarations in one TU rejected',str(loc))
    dc=copy.deepcopy(d);dc.storage=[];params,ret=b.signature(dc)
    sig={'params':[b.TYPES[t]for _,t in params],'returns':b.TYPES[ret]}
    rr=self.functions.setdefault(k,{'linkage':link,'symbol':d.name,'signature':sig,'definitions':[],'declarations':[]})
    need(rr['signature']==sig,'E_ABI','declaration and definition ordered scalar types differ: '+k,str(loc))
    rr['declarations'].append({**loc,'role':'definition'if isdef else 'declaration','parameter_names':[n for n,_ in params]})
    visible[d.name]=k
    if isdef:
     need(not rr['definitions'],'E_REF','multiple definitions of '+k,str(loc))
     rr['definitions'].append({'unit':unit,'fn':node,'visible':dict(visible),'params':params,'returns':ret,'site':loc})
  need(len(self.functions)<=2048,'E_RESOURCE','function limit')
  for k,r in self.functions.items():need(len(r['definitions'])==1,'E_REF','prototype has no closed project definition: '+k)
  need(get_entry(self.doc)in self.functions,'E_REF','entry not defined')
 def locals(self,k):
  d=self.functions[k]['definitions'][0];fn=d['fn'];visible=d['visible'];out={}
  # Exact old fixed32 scope: only scalar outer-block locals, no storage/effect.
  for name,t in d['params']:need(name not in visible,'E_SCOPE','parameter shadows function symbol',name);out[name]=b.TYPES[t]
  for st in fn.body.block_items or []:
   if isinstance(st,c_ast.Decl):
    need(st.name and st.name not in out and st.name not in visible and not st.storage and not st.quals and not st.align and st.bitsize is None,'E_UNSUPPORTED','unique nonstatic scalar local required',str(self.site(d['unit'],st)))
    out[st.name]=b.TYPES[b.ast_type(st.type)]
  return out
 def identities(self,prior=None):
  unit_ids=sorted(self.units);keys=set(self.functions)
  if prior is not None:
   need(exact(prior,['schema','profile','project_id','unit_ids','entry','functions','graph_sha256','annotations']) and prior['schema']==MAP and prior['profile']==PROFILE and prior['project_id']==self.doc['project_id']and prior['unit_ids']==unit_ids and set(prior['functions'])==keys and prior['entry']==get_entry(self.doc),'E_MAP','project/entry/function/ModuleID identity differs; explicit migration required')
  rows={}
  for k,r in sorted(self.functions.items()):
   d=r['definitions'][0];locals_=self.locals(k)
   initial={'linkage':r['linkage'],'symbol':r['symbol'],'unit_id':d['unit'],'def_id':uuidid('def'),'ports':[{'name':n,'id':uuidid('port'),'type':b.TYPES[t]}for n,t in d['params']],
            'locals':{},'returns':b.TYPES[d['returns']]}
   initial['locals']={n:{'id':next((x['id']for x in initial['ports']if x['name']==n),uuidid('local')),'type':t}for n,t in locals_.items()}
   if prior:
    old=prior['functions'][k]
    need(exact(old,initial.keys()) and all(old[z]==initial[z]for z in ('linkage','symbol','unit_id','returns')) and [(p['name'],p['type'])for p in old['ports']]==[(p['name'],p['type'])for p in initial['ports']] and {n:x['type']for n,x in old['locals'].items()}==locals_,'E_MAP','stable declaration/local identity changed; no implicit rename/migration: '+k)
    need(all(p['id']==old['locals'][p['name']]['id']for p in old['ports']),'E_MAP','stable parameter/local ID mismatch')
    initial=copy.deepcopy(old)
   ids=[v['id']for v in initial['locals'].values()]
   need(len(ids)==len(set(ids)) and all(isinstance(i,str)and i and len(i)<=128 for i in ids),'E_MAP','duplicate/invalid local stable ID')
   rows[k]=initial
  defs=[r['def_id']for r in rows.values()];need(len(defs)==len(set(defs)) and all(isinstance(i,str)and i and len(i)<=128 for i in defs),'E_MAP','duplicate/invalid stable DefID')
  return {'schema':MAP,'profile':PROFILE,'project_id':self.doc['project_id'],'unit_ids':unit_ids,'entry':get_entry(self.doc),'functions':rows,'graph_sha256':(prior or {}).get('graph_sha256'),'annotations':copy.deepcopy((prior or {}).get('annotations',[]))}
 @staticmethod
 def rename_decl(d,name):
  d.name=name;t=d.type
  while hasattr(t,'type') and not isinstance(t,c_ast.TypeDecl):t=t.type
  need(isinstance(t,c_ast.TypeDecl),'E_UNSUPPORTED','unsupported declaration type')
  t.declname=name
 def convert(self,prior=None):
  ids=self.identities(prior)
  # Unique normalized AST names, never used as authority IDs.
  used={n for k in self.functions for n in self.locals(k)}
  names={}
  for i,k in enumerate(sorted(self.functions)):
   n=f'bx_fn_{i}'
   while n in used:n='b'+n
   names[k]=n;used.add(n)
  fns={};defs=[];protos=[];self.calls=[]
  for k,r in sorted(self.functions.items()):
   d=r['definitions'][0];fn=copy.deepcopy(d['fn']);self.rename_decl(fn.decl,names[k]);fn.decl.storage=[]
   p=self;visible=d['visible'];unit=d['unit'];local=set(self.locals(k))
   class Calls(c_ast.NodeVisitor):
    def visit_FuncCall(self,node):
     need(isinstance(node.name,c_ast.ID) and node.name.name not in local,'E_UNSUPPORTED','indirect or shadowed function call',str(p.site(unit,node)))
     sym=node.name.name
     if sym in b.HELPER:
      need(p.helper_units[unit],'E_REF','checked helper without exact adapter include')
     else:
      need(sym in visible,'E_REF','function not declared before call in actual TU: '+sym,str(p.site(unit,node)))
      target=visible[sym];p.calls.append({**p.site(unit,node),'owner_def_id':ids['functions'][k]['def_id'],'target_def_id':ids['functions'][target]['def_id'],'linkage_key':target,'ordered_ports':[x['id']for x in ids['functions'][target]['ports']]})
      node.name.name=names[target]
     if node.args:self.visit(node.args)
   Calls().visit(fn.body)
   protos.append(GEN.visit(fn.decl)+';');defs.append(GEN.visit(fn))
   x=ids['functions'][k];fns[names[k]]={z:copy.deepcopy(x[z])for z in ('ports','locals','returns')};fns[names[k]]['id']=x['def_id']
  text='#include <stdint.h>\n#include <stdbool.h>\n#include "bind_checked32.h"\n'+'\n'.join(protos+defs)
  single={'schema':b.MAP_SCHEMA,'profile':b.PROFILE,'abi':b.ABI,'source_sha256':ids['graph_sha256'],'entry':ids['functions'][ids['entry']]['def_id'],'functions':fns,'annotations':ids['annotations'],'notes':{}}
  graph,notes=b.import_c(text,single,None)
  ids['graph_sha256']=sha(graph)
  # Regenerate authoritative projection annotations from actual admitted graph,
  # not hand-curated copies. These are non-executable ordering/default evidence.
  _,m=b.export_c(graph,{'parameter_order':{r['def_id']:[p['id']for p in r['ports']]for r in ids['functions'].values()}})
  ids['annotations']=m['annotations']
  # Original C domain note coordinates from normalized source are not original
  # TU locations. Preserve explicitly labelled mapping and exact raw pins.
  receipt={'schema':'bind-c-multitu-import-evidence-v1','program_sha256':sha(graph),'project_manifest_sha256':sha(self.doc),'source_files':{p:hashlib.sha256(raw).hexdigest()for p,raw in sorted(self.raw.items())},'units':self.units,'include_edges':self.includes,
            'definitions':[{ 'linkage_key':k,'def_id':ids['functions'][k]['def_id'],'definition':r['definitions'][0]['site'],'declarations':r['declarations']}for k,r in sorted(self.functions.items())],
            'actual_calls':self.calls,'defined_domain_obligations_normalized_C':notes['c_defined_domain_obligations'],'domain_proved':False,'authority_scope':'one existing schema2 graph; module/provenance identity map is derived metadata; not workspace publication'}
  return graph,ids,receipt
def import_project(path,prior=None):return Project(path).convert(prior)

def adopt_single_projection(graph,projection,*,project_id,owners):
 """Explicit first partition of an EXISTING exact old scalar projection.
    Not a rename heuristic; stable DefIDs/ports/locals are old authoritative IDs.
 """
 need(b.digest(graph)==projection.get('source_sha256'),'E_PIN','old scalar projection source pin differs')
 _,actual=b.export_c(graph,projection.get('notes'))
 need(canon(actual)==canon(projection),'E_MAP','old scalar projection map does not rederive from graph')
 need(set(owners)==set(graph['defs']) and all(ID.fullmatch(v)for v in owners.values()),'E_MAP','explicit owner unit per stable DefID required')
 rows={}
 for symbol,f in projection['functions'].items():
  rows[key(None,symbol,'external')]={'linkage':'external','symbol':symbol,'unit_id':owners[f['id']],'def_id':f['id'],'ports':copy.deepcopy(f['ports']),'locals':copy.deepcopy(f['locals']),'returns':copy.deepcopy(f['returns'])}
 entry=next(k for k,v in rows.items()if v['def_id']==graph['entry'])
 return {'schema':MAP,'profile':PROFILE,'project_id':project_id,'unit_ids':sorted(set(owners.values())),'entry':entry,'functions':rows,'graph_sha256':sha(graph),'annotations':copy.deepcopy(projection['annotations'])}

def export_project(graph,identity,out):
 """Actual graph -> editable multi-TU legal C, no duplicate body.
    Each external C ABI symbol remains original name; internal prototypes and
    definitions remain private in the same unit. Regenerated header is derived.
 """
 need(identity.get('schema')==MAP and identity.get('profile')==PROFILE and identity.get('graph_sha256')==sha(graph),'E_STALE','exact current graph/identity map required')
 rows=identity['functions'];byid={r['def_id']:r for r in rows.values()}
 need(set(byid)==set(graph['defs']) and byid[graph['entry']]==rows[identity['entry']],'E_MAP','graph identity map differs')
 text,m=b.export_c(graph,{'parameter_order':{id:[p['id']for p in r['ports']]for id,r in byid.items()}})
 tree=c_parser.CParser().parse(b.preprocess(text)[0]);fnmeta=m['functions'];byname={n:byid[r['id']]for n,r in fnmeta.items()}
 protos=[];private={u:[]for u in identity['unit_ids']};bodies={u:[]for u in identity['unit_ids']}
 for node in tree.ext[3:]:
  if not isinstance(node,c_ast.FuncDef):continue
  row=byname[node.decl.name];unit=row['unit_id'];fm=fnmeta[node.decl.name]
  need(unit in bodies and row['linkage'] in ('internal','external') and not b.reserved_c_name(row['symbol']),'E_MAP','origin symbol/unit invalid')
  need(graph['defs'][row['def_id']]['params']=={p['id']:p['type']for p in row['ports']} and graph['defs'][row['def_id']]['returns']==row['returns'],'E_MAP','signature changed')
  oldlocals={v['id']:n for n,v in row['locals'].items()}
  need(len(oldlocals)==len(row['locals']),'E_MAP','duplicate local IDs')
  lm={}
  for n,v in fm['locals'].items():
   need(v['id']in oldlocals and row['locals'][oldlocals[v['id']]]['type']==v['type'],'E_MAP','new/missing local identity; explicit migration required')
   lm[n]=oldlocals[v['id']]
  need(set(lm.values())==set(row['locals']),'E_MAP','local identity changed')
  Project.rename_decl(node.decl,row['symbol']);node.decl.storage=['static']if row['linkage']=='internal'else[]
  class Names(c_ast.NodeVisitor):
   def visit_Decl(self,d):
    if d.name in lm:Project.rename_decl(d,lm[d.name])
    self.generic_visit(d)
   def visit_ID(self,n):
    if n.name in lm:n.name=lm[n.name]
   def visit_FuncCall(self,n):
    need(isinstance(n.name,c_ast.ID),'E_UNSUPPORTED','indirect projected call')
    if n.name.name in byname:
     target=byname[n.name.name]
     need(target['linkage']=='external' or target['unit_id']==unit,'E_REF','canonical graph attempts cross-unit private function reference')
     n.name.name=target['symbol']
    else:need(n.name.name in b.HELPER,'E_REF','unknown projected call')
    if n.args:self.visit(n.args)
  Names().visit(node)
  proto=GEN.visit(node.decl)+';'
  (private[unit]if row['linkage']=='internal'else protos).append(proto)
  bodies[unit].append(GEN.visit(node))
 guard='BIND_MULTI_'+sha(graph)[:20].upper()+'_H'
 header='#ifndef '+guard+'\n#define '+guard+'\n#include <stdint.h>\n#include <stdbool.h>\n'+'\n'.join(protos)+'\n#endif\n'
 erow=rows[identity['entry']]
 doc={'schema':SCHEMA,'project_id':identity['project_id'],'units':[{'id':u,'path':u+'.c'}for u in identity['unit_ids']],'headers':[{'id':'projection-api','path':'bind_api.h'}],
      'entry':{'linkage':erow['linkage'],'symbol':erow['symbol'],'unit':erow['unit_id'] if erow['linkage']=='internal'else None}}
 files={'project.json':canon(doc)+b'\n','bind_api.h':header.encode(),'bind_checked32.h':HEADER.read_bytes()}
 for u in identity['unit_ids']:
  need(ID.fullmatch(u) and u+'.c'not in files,'E_MAP','invalid unique unit identity')
  files[u+'.c']=('#include "bind_api.h"\n#include "bind_checked32.h"\n'+'\n'.join(private[u]+bodies[u])+'\n').encode()
 out=Path(out);need(not os.path.lexists(out) and out.parent.is_dir(),'E_OUTPUT','new output directory required')
 # Admission occurs in a private staging directory before any final output
 # path is created. Per-file writes are exclusive, not a multi-file CAS.
 with tempfile.TemporaryDirectory(prefix='.bind-multitu-',dir=out.parent)as work:
  staging=Path(work)
  for name,v in files.items():(staging/name).write_bytes(v)
  candidate,newmap,receipt=import_project(staging/'project.json',identity)
 need(canon(candidate)==canon(graph),'E_MAP','actual exported multi-TU reimport differs from canonical graph')
 out.mkdir(mode=0o700);created=[]
 try:
  for name,v in {**files,'identity.map.json':canon(newmap)+b'\n'}.items():
   f=(out/name).open('xb')
   try:
    st=os.fstat(f.fileno());created.append((out/name,st.st_dev,st.st_ino));f.write(v);f.flush();os.fsync(f.fileno())
   finally:f.close()
 except BaseException:
  for path,dev,ino in created:
   try:
    st=path.lstat()
    if (st.st_dev,st.st_ino)==(dev,ino):path.unlink()
   except FileNotFoundError:pass
  try:out.rmdir()
  except OSError:pass
  raise
 return {'schema':'bind-c-multitu-export-v1','graph_sha256':sha(graph),'identity_sha256':sha(newmap),'sources':{k:hashlib.sha256(v).hexdigest()for k,v in sorted(files.items())},'actual_roundtrip_exact':True,'actual_reimport':receipt,'authority_scope':'derived multi-TU C view, not source replacement'}

def main():
 p=argparse.ArgumentParser(description='Explicit closed fixed32 multi-TU C projection, ordinary schema2 authority')
 sub=p.add_subparsers(dest='command',required=True)
 i=sub.add_parser('import');i.add_argument('manifest',type=Path);i.add_argument('--map',type=Path);i.add_argument('--output',type=Path,required=True)
 e=sub.add_parser('export');e.add_argument('graph',type=Path);e.add_argument('--map',type=Path,required=True);e.add_argument('--output',type=Path,required=True)
 a=p.parse_args()
 try:
  if a.command=='import':
   g,m,r=import_project(a.manifest,parse(a.map.read_bytes()) if a.map else None)
   out=a.output;paths=[out,Path(str(out)+'.map.json'),Path(str(out)+'.notes.json')]
   need(all(not os.path.lexists(x)for x in paths),'E_OUTPUT','new checked source and metadata output only')
   for path,obj in zip(paths,(g,m,r)):
    with path.open('xb')as f:f.write(canon(obj)+b'\n')
   print(json.dumps({'ok':True,'program_sha256':sha(g),'identity_sha256':sha(m),'definitions':len(g['defs']),'calls':len(r['actual_calls'])}));return 0
  r=export_project(parse(a.graph.read_bytes()),parse(a.map.read_bytes()),a.output);print(json.dumps({'ok':True,**r},ensure_ascii=False));return 0
 except Error as e:print(json.dumps(e.data(),ensure_ascii=False));return 1
 except (OSError,ValueError,TypeError,KeyError,RecursionError) as e:print(json.dumps({'ok':False,'code':'E_SCHEMA','error':str(e)}));return 1
if __name__=='__main__':sys.exit(main())
