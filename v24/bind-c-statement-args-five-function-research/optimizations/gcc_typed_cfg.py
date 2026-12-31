"""First small official GCC details-blocks SSA + Clang type adapter.
Only exact bool/i64 copy, direct return, fixed bool branch and typed scalar
phi are admitted. This module parses selected bounded capture bytes, does not
forge compiler metadata, authenticate an external compiler or execute Bind.
"""
import hashlib,json,re
import typed_cfg_contract as contract
MAX_CAPTURE=262144
H=lambda b:hashlib.sha256(b).hexdigest()
ID=r'[A-Za-z][A-Za-z0-9_]*'
SSA=r'(?:_[0-9]+|[A-Za-z][A-Za-z0-9_]*_[0-9]+)'
PARAM=re.compile(r'('+ID+r')_([0-9]+)\(D\)')
TYPE_MAP={'long int':'i64','_Bool':'bool'}
CLANG_MAP={('long',8):'i64',('_Bool',1):'bool'}
class Refusal(ValueError):
 def __init__(self,code,message):super().__init__(message);self.code=code
def need(v,code,msg):
 if not v:raise Refusal(code,msg)
def typed(t):
 need(t in TYPE_MAP,'E_SCOPE','unadmitted actual GCC scalar type');return TYPE_MAP[t]
def ct(t):
 key=(t['spelling'],t['bytes']);need(key in CLANG_MAP,'E_SCOPE','unadmitted actual Clang type/width');return CLANG_MAP[key]
def record_types(ast):
 need(type(ast)is dict and ast.get('api')=='official libclang cursor traversal' and ast.get('diagnostics')==0,'E_INPUT','complete no-diagnostic official cursor inventory required')
 out={}
 for f in ast['main_file_ast']:
  need(f['kind']=='FunctionDecl' and f['definition'] is True and re.fullmatch(ID,f['spelling']) is not None and f['spelling'] not in out,'E_SCOPE','only unique actual defined main-file functions')
  children=f['children'];need(children and children[-1]['kind']=='CompoundStmt' and all(x['kind']=='ParmDecl' for x in children[:-1]),'E_SCOPE','exact actual formal declaration inventory')
  params=[(x['spelling'],ct(x['type'])) for x in children[:-1]];need(all(re.fullmatch(ID,n) for n,_ in params) and len({n for n,_ in params})==len(params),'E_INPUT','exact unique actual parameter names')
  out[f['spelling']]=(params,ct(f['result']))
 return out

def section_bodies(ssa):
 lines=re.split(r'^;; Function ('+ID+r') \(\1, funcdef_no=[0-9]+, decl_uid=[0-9]+, cgraph_uid=[0-9]+, symbol_order=[0-9]+\)\s*$',ssa,flags=re.M)
 need(not lines[0].strip() and len(lines)>1 and len(lines)%2==1,'E_INPUT','exact actual GCC function sections required')
 out={}
 for n,s in zip(lines[1::2],lines[2::2]):
  need(n not in out,'E_INPUT','duplicate actual GCC function');out[n]=s
 return out

def edge(line):
 m=re.fullmatch(r'(ENTRY|EXIT|[0-9]+)(?: \((FALLTHRU|TRUE_VALUE|FALSE_VALUE)\))?(?: ([^\s:]+):[0-9]+:[0-9]+)?',line.strip());need(m is not None,'E_SCOPE','unadmitted exact GCC edge annotation')
 target=m[1] if m[1] in ('ENTRY','EXIT') else int(m[1]);flag=m[2]
 need((target=='EXIT' and flag is None) or (target=='ENTRY' and flag=='FALLTHRU') or(type(target)is int and flag in ('FALLTHRU','TRUE_VALUE','FALSE_VALUE')),'E_SCOPE','unadmitted GCC edge flag')
 return target,flag

def parse_block(k,raw):
 rows=raw.splitlines();need(rows and re.fullmatch(r';;    prev block ([0-9]+), next block ([0-9]+), flags: \(NEW\)',rows[0]) is not None,'E_SCOPE','exact actual GCC block-order metadata')
 order=re.fullmatch(r';;    prev block ([0-9]+), next block ([0-9]+), flags: \(NEW\)',rows[0]);need(len(rows)>2 and rows[1].startswith(';;    pred:'),'E_INPUT','actual pred table missing')
 pre=[edge(rows[1].split(':',1)[1])];i=2
 while i<len(rows) and rows[i].startswith(';;                '):pre.append(edge(rows[i][2:]));i+=1
 ops=[]
 while i<len(rows) and not rows[i].startswith(';;    succ:'):
  need(not rows[i].startswith(';;'),'E_INPUT','unknown actual GCC block metadata');ops.append(rows[i].strip());i+=1
 need(i<len(rows),'E_INPUT','actual succ table missing');post=[edge(rows[i].split(':',1)[1])];i+=1
 while i<len(rows) and rows[i].startswith(';;                '):post.append(edge(rows[i][2:]));i+=1
 need(not any(z.strip()for z in rows[i:]),'E_INPUT','unconsumed actual block rows')
 need(len({x[0]for x in pre})==len(pre) and len({x[0]for x in post})==len(post),'E_REF','duplicate actual edge')
 return {'id':k,'prev':int(order[1]),'next':int(order[2]),'pred':pre,'succ':post,'ops':[z for z in ops if z]}

def derive_function(name,body,ast_types,origin):
 # Compiler diagnostics preceding the actual SSA body are not substituted for
 # the real block/phi inventory. Require a single exact actual declaration body.
 matches=list(re.finditer(r'^(long int|_Bool) '+re.escape(name)+r' \(([^\n]*)\)\n\{\n',body,re.M));need(len(matches)==1,'E_INPUT','exact actual SSA function body missing/duplicate')
 head=matches[0];prefix=body[:head.start()];need(all(not x.strip()or x.startswith(('Renaming block #','Renaming statement ','creating PHI node in block #')) for x in prefix.splitlines()),'E_SCOPE','unadmitted compiler analysis text')
 tail=body[head.end():];end=tail.rfind('\n}');need(end>=0 and not tail[end+2:].strip(),'E_INPUT','actual SSA body terminator')
 core=tail[:end];params,returns=ast_types;need(typed(head[1])==returns,'E_TYPE','actual GCC/Clang return type differs')
 gparams=[]
 for p in head[2].split(', ')if head[2]else []:
  m=re.fullmatch(r'(long int|_Bool) ('+ID+r')',p);need(m is not None,'E_SCOPE','unadmitted actual GCC formal');gparams.append((m[2],typed(m[1])))
 need(gparams==params,'E_TYPE','actual GCC/Clang formal declarations differ')
 pieces=re.split(r'^;;   basic block ([0-9]+), loop depth 0, maybe hot\n',core,flags=re.M);need(len(pieces)>1 and len(pieces)%2==1,'E_SCOPE','actual CFG blocks outside narrow official format')
 local={}
 for l in pieces[0].splitlines():
  if not l.strip():continue
  m=re.fullmatch(r'  (long int|_Bool) (D\.[0-9]+|'+SSA+r');',l);need(m is not None and m[2] not in local,'E_SCOPE','unadmitted actual SSA declaration');local[m[2]]=typed(m[1])
 rawblocks=[];seen=set()
 for k,v in zip(pieces[1::2],pieces[2::2]):k=int(k);need(k not in seen,'E_REF','duplicate actual block');seen.add(k);rawblocks.append(parse_block(k,v))
 by={b['id']:b for b in rawblocks};need(len(by)<=contract.MAX_BLOCKS,'E_RESOURCE','actual block limit')
 for i,b in enumerate(rawblocks):need(b['prev']==(0 if i==0 else rawblocks[i-1]['id']) and b['next']==(1 if i==len(rawblocks)-1 else rawblocks[i+1]['id']),'E_REF','actual block-order annotations differ')
 entries=[b['id']for b in rawblocks if any(t=='ENTRY'for t,f in b['pred'])];need(entries==[rawblocks[0]['id']],'E_REF','actual unique entry')
 for b in rawblocks:
  for n,f in b['succ']:
   if n=='EXIT':continue
   need(type(n)is int and n in by and (b['id'],f)in by[n]['pred'],'E_REF','actual GCC successor/flag reciprocity')
  for n,f in b['pred']:
   if n=='ENTRY':continue
   need(type(n)is int and n in by and (b['id'],f)in by[n]['succ'],'E_REF','actual GCC predecessor/flag reciprocity')
 # Only actual uses with (D) identify parameter SSA IDs. Unused or ambiguous
 # formal IDs are refused rather than invented.
 seen_param={};lookup=dict(params)
 for b in rawblocks:
  for l in b['ops']:
   for p in PARAM.finditer(l):
    base=p[1];ssa=base+'_'+p[2];need(base in lookup and (base not in seen_param or seen_param[base]==ssa),'E_REF','actual formal SSA ID ambiguous');seen_param[base]=ssa
 need(set(seen_param)==set(lookup),'E_SCOPE','unused or missing actual formal SSA declaration')
 types=dict(local);types.update({seen_param[n]:t for n,t in params})
 def sname(n):return 'ssa_'+n
 def source(raw):
  m=PARAM.fullmatch(raw);n=m[1]+'_'+m[2] if m else raw
  need(re.fullmatch(SSA,n)is not None and n in types and (not m or seen_param[m[1]]==n),'E_REF','unknown actual SSA value')
  return {'name':sname(n),'type':types[n]}
 allblocks=[]
 for b in rawblocks:
  k=b['id'];lines=b['ops'];ops=[];phi=[];term=None;i=0
  while i<len(lines):
   l=lines[i];need(term is None,'E_SCOPE','actual statement after terminal')
   if l=='// predicted unlikely by early return (on trees) predictor.' or re.fullmatch(r'<L[0-9]+>:',l):i+=1;continue
   if l.startswith('#'):
    m=re.fullmatch(r'# ('+SSA+r') = PHI <(.+)>',l);need(m is not None and not ops,'E_SCOPE','unadmitted actual phi/memory phi or phi order')
    dest=source(m[1]);incoming=[]
    for r in m[2].split(', '):
     a=re.fullmatch(r'('+SSA+r')(?:\(D\))?\(([0-9]+)\)',r);need(a is not None,'E_SCOPE','actual phi value shape')
     token=r[:r.rfind('(')];src=source(token);need(src['type']==dest['type'],'E_TYPE','actual phi type');incoming.append({'pred':int(a[2]),'src':{'ssa':src['name']}})
    phi.append({'dst':dest['name'],'type':dest['type'],'incoming':sorted(incoming,key=lambda z:z['pred'])});i+=1;continue
   m=re.fullmatch(r'if \((.+) != 0\)',l)
   if m:
    need(i+4==len(lines) and lines[i+2]=='else','E_SCOPE','exact actual ordered terminal branch syntax');true=re.fullmatch(r'goto <bb ([0-9]+)>; \[INV\]',lines[i+1]);false=re.fullmatch(r'goto <bb ([0-9]+)>; \[INV\]',lines[i+3]);need(true is not None and false is not None,'E_SCOPE','actual fixed branch targets');cond=source(m[1]);need(cond['type']=='bool','E_TYPE','actual bool condition !=0 only');yes,no=int(true[1]),int(false[1]);need(b['succ']==[(yes,'TRUE_VALUE'),(no,'FALSE_VALUE')],'E_REF','actual ordered branch edge annotations differ');term={'op':'branch','cond':cond['name'],'true':yes,'false':no};i+=4;continue
   m=re.fullmatch(r'goto <bb ([0-9]+)>; \[INV\]',l)
   if m:
    target=int(m[1]);need(b['succ']==[(target,'FALLTHRU')],'E_REF','actual explicit goto edge differs');term={'op':'goto','target':target};i+=1;continue
   m=re.fullmatch(r'return (.+);',l)
   if m:
    z=source(m[1]);need(z['type']==returns and b['succ']==[('EXIT',None)],'E_TYPE','actual return type/exit');term={'op':'return','value':z['name']};i+=1;continue
   m=re.fullmatch(r'('+SSA+r') = (.+);',l)
   need(m is not None,'E_SCOPE','unadmitted actual GCC instruction');dest=source(m[1]);rhs=m[2]
   need(re.fullmatch(SSA+r'(?:\(D\))?',rhs)is not None,'E_SCOPE','unsupported actual GCC arithmetic or non-copy expression');src=source(rhs);need(src['type']==dest['type'],'E_TYPE','actual copy type mismatch');ops.append({'op':'copy','dst':dest['name'],'type':dest['type'],'src':src['name']});i+=1
  if term is None:
   need(b['succ']==[(b['next'],'FALLTHRU')] and b['next']in by,'E_REF','actual implicit fallthrough edge differs');term={'op':'goto','target':b['next']}
  allblocks.append({'id':k,'predecessors':sorted(n for n,f in b['pred']if type(n)is int),'successors':sorted(n for n,f in b['succ']if type(n)is int),'phi':phi,'memory_phi':[],'ops':ops,'terminator':term})
 return {'schema':contract.SCHEMA,'origin':origin,'entry':entries[0],'params':[{'name':sname(seen_param[n]),'type':t}for n,t in params],'returns':returns,'blocks':sorted(allblocks,key=lambda z:z['id'])}

def derive(source,ssa_raw,ast_raw,receipt_raw,expected_receipt_sha):
 for x in (source,ssa_raw,ast_raw,receipt_raw):need(type(x)is bytes and 0<len(x)<=MAX_CAPTURE,'E_RESOURCE','bounded captured bytes')
 need(H(receipt_raw)==expected_receipt_sha,'E_STALE','externally selected capture receipt digest differs')
 def exact_json(raw):
  def pairs(z):
   d={}
   for k,v in z:need(k not in d,'E_INPUT','duplicate captured JSON key');d[k]=v
   return d
  return json.loads(raw,object_pairs_hook=pairs)
 receipt=exact_json(receipt_raw);a=exact_json(ast_raw)
 need(set(receipt)=={'schema','source_sha256','gcc_sha256','cc1_sha256','libclang_sha256','ssa_sha256','ast_sha256','actual_compile_argv_sha256','actual_native_argv_sha256','toolchain_ledger_sha256'} and receipt['schema']=='own-official-capture-v1','E_INPUT','exact explicit capture receipt fields')
 need(all(type(v)is str and re.fullmatch(r'[0-9a-f]{64}',v) is not None for k,v in receipt.items()if k!='schema'),'E_INPUT','exact raw capture digests')
 need(receipt['source_sha256']==H(source)==a['source_sha256'] and receipt['ssa_sha256']==H(ssa_raw) and receipt['ast_sha256']==H(ast_raw) and receipt['libclang_sha256']==a['library_sha256'],'E_STALE','actual captured raw inputs differ')
 types=record_types(a);bodies=section_bodies(ssa_raw.decode('utf-8'));need(set(types)==set(bodies),'E_REF','actual GCC/Clang function inventories differ')
 origin={'kind':'compiler_capture','source_sha256':H(source),'compiler_sha256':receipt['gcc_sha256'],'metadata_sha256':H(ssa_raw+ast_raw),'capture_receipt_sha256':expected_receipt_sha}
 return {n:(bodies[n],types[n],origin)for n in sorted(bodies)}
