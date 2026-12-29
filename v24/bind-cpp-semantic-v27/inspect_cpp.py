#!/usr/bin/env python3
"""Read GCC 14 semantic tree dumps for a closed C++ declaration subset.
No C++ grammar implementation, assembly execution, linking or FFI admission.
"""
from __future__ import annotations
import argparse,hashlib,json,os,pathlib,re,resource,signal,stat,subprocess,sys,tempfile
GPP=pathlib.Path('/usr/bin/g++')
MAX_SOURCE=128*1024;MAX_DUMP=16*1024*1024
class Refusal(Exception):
 def __init__(self,code,msg):self.code=code;super().__init__(msg)
def need(x,code,msg):
 if not x:raise Refusal(code,msg)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def hash_obj(x):return sha(canonical(x))
def bounded(p,cap):
 fd=os.open(p,os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC|os.O_NOFOLLOW)
 try:
  st=os.fstat(fd);need(stat.S_ISREG(st.st_mode) and st.st_size<=cap,'E_RESOURCE','bounded regular file required')
  with os.fdopen(fd,'rb',closefd=False) as f:data=f.read(cap+1)
  need(len(data)<=cap,'E_RESOURCE','file size exceeds limit');return data
 finally:os.close(fd)
def restricted():
 resource.setrlimit(resource.RLIMIT_AS,(768*1024*1024,768*1024*1024))
 resource.setrlimit(resource.RLIMIT_CPU,(20,21))
 resource.setrlimit(resource.RLIMIT_FSIZE,(MAX_DUMP,MAX_DUMP))
def command(argv,cwd,timeout=30):
 p=subprocess.Popen(argv,cwd=cwd,env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TMPDIR':'/tmp'},stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True,preexec_fn=restricted)
 try:o,e=p.communicate(timeout=timeout)
 except subprocess.TimeoutExpired:
  os.killpg(p.pid,signal.SIGKILL);p.communicate();raise Refusal('E_RESOURCE','GCC semantic compilation exceeded time budget')
 return p.returncode,o,e
class Tree:
 """Parser for GCC's *dump representation* only: typed nodes and @references."""
 def __init__(self,text):
  self.nodes={};key=None
  for line in text.splitlines():
   m=re.match(r'^@(\d+)\s+(\w+)\s+(.*)$',line)
   if not m:m=re.match(r'^@(\d+)\s+(\w+)\s*$',line)
   if m:
    key=int(m[1]);need(key not in self.nodes,'E_DUMP','duplicate GCC tree node')
    self.nodes[key]=[m[2],m[3] if len(m.groups())==3 else '']
   elif key is not None and line.startswith(' '):self.nodes[key][1]+=' '+line.strip()
  need(len(self.nodes)<=200000,'E_RESOURCE','GCC node count exceeds mapping bound')
 def node(self,i):
  need(i in self.nodes,'E_DUMP','missing GCC node reference '+str(i));return self.nodes[i]
 def ref(self,i,k,optional=False):
  raw=self.node(i)[1];xs=re.findall(r'(?<!\S)'+re.escape(k)+r'\s*:\s*@(\d+)(?!\d)',raw)
  if optional and not xs:return None
  need(len(xs)==1,'E_DUMP','missing/ambiguous '+k+' field of '+str(i));return int(xs[0])
 def word(self,i,k,optional=False):
  xs=re.findall(r'(?<!\S)'+re.escape(k)+r'\s*:\s*(\S+)',self.node(i)[1])
  if optional and not xs:return None
  need(len(xs)==1,'E_DUMP','missing/ambiguous '+k+' field of '+str(i));return xs[0]
 def ident(self,i):
  kind,raw=self.node(i);need(kind=='identifier_node','E_DUMP','expected compiler identifier node')
  m=re.search(r'\bstrg:\s*(.*?)\s+lngt:\s*(\d+)(?:\s|$)',raw)
  need(m is not None and len(m[1].encode())==int(m[2]),'E_UNSUPPORTED','nonliteral compiler identifier (operator/special name)')
  return m[1]
 def decl_name(self,i):return self.ident(self.ref(i,'name'))
 def source_line(self,i):
  x=self.word(i,'srcp',True)
  if x is None:return None
  m=re.fullmatch(r'unit\.ii:(\d+)',x)
  return int(m[1]) if m else None
 def chain(self,i,tag):
  seen=set()
  while i is not None:
   need(i not in seen and len(seen)<1024,'E_DUMP','cyclic/oversized compiler chain')
   seen.add(i);yield i;i=self.ref(i,tag,True)
 def scope(self,i):
  if self.node(i)[0]=='translation_unit_decl':return []
  need(self.node(i)[0]=='namespace_decl','E_UNSUPPORTED','classes, lambda, local/member functions outside free namespace declaration profile')
  k=self.decl_name(i);need(re.fullmatch('[A-Za-z_][A-Za-z_0-9]*',k),'E_UNSUPPORTED','anonymous/special namespace unsupported')
  return [*self.scope(self.ref(i,'scpe')),k]
 def fqn(self,i):
  n=self.decl_name(i);need(re.fullmatch('[A-Za-z_][A-Za-z_0-9]*',n),'E_UNSUPPORTED','operator/special function name')
  return '::'.join([*self.scope(self.ref(i,'scpe')),n])
 def typ(self,i,vars=None):
  vars=vars or {};kind,raw=self.node(i)
  if kind=='template_type_parm':
   need(i in vars,'E_UNSUPPORTED','unresolved/compound template type');return {'kind':'type_parameter','position':vars[i]}
  need(self.word(i,'qual',True) is None,'E_UNSUPPORTED','qualified type outside signature subset')
  if kind in ('integer_type','boolean_type','real_type','void_type'):
   u=self.ref(i,'unql',True)
   if u is not None:need(u!=i,'E_DUMP','recursive type alias');return self.typ(u,vars)
   ct=self.decl_name(self.ref(i,'name'))
   if kind=='void_type':need(ct=='void','E_DUMP','void type');return {'kind':'unit','cpp_type':'void','bind_value_type':'unit'}
   if kind=='boolean_type':need(ct=='bool','E_DUMP','bool type');return {'kind':'scalar','cpp_type':'bool','bind_value_type':'bool'}
   bits=int(self.word(i,'prec'));sign=self.word(i,'sign',True)
   if kind=='integer_type':
    need(bits in (8,16,32,64) and sign in ('signed','unsigned') and ct in ('char','signed char','unsigned char','short int','short unsigned int','int','unsigned int','long int','long unsigned int','long long int','long long unsigned int'),'E_UNSUPPORTED','nonstandard scalar integer type '+ct)
    return {'kind':'scalar','cpp_type':ct,'bits':bits,'signed':sign=='signed','bind_value_type':('i' if sign=='signed' else 'u')+str(bits)}
   need(ct in ('float','double') and bits in (32,64),'E_UNSUPPORTED','real type outside bounded declaration profile')
   return {'kind':'scalar','cpp_type':ct,'bits':bits,'bind_value_type':'f'+str(bits)}
  raise Refusal('E_UNSUPPORTED','type node not admitted: '+kind)
 def signature(self,i,vars=None):
  n=self.ref(i,'type');need(self.node(n)[0]=='function_type','E_UNSUPPORTED','non-free-function type')
  # GCC raw dump does not encode all function type variants (e.g. noexcept)
  # adequately for this profile; refuse variant rather than merge types.
  need(self.ref(n,'unql',True) is None and self.word(n,'qual',True) is None,'E_UNSUPPORTED','qualified/noexcept function type variant not mapped')
  p=self.ref(n,'prms',True);need(p is not None,'E_UNSUPPORTED','no complete prototype')
  ts=[];seen_end=False
  for j in self.chain(p,'chan'):
   need(self.node(j)[0]=='tree_list','E_DUMP','parameter type list')
   t=self.typ(self.ref(j,'valu'),vars)
   if t['kind']=='unit':
    need(self.ref(j,'chan',True) is None,'E_DUMP','void argument terminator not last');seen_end=True
   else:ts.append(t)
  need(seen_end,'E_UNSUPPORTED','variadic/incomplete parameter list')
  return {'kind':'cpp_free_function_signature','parameters':ts,'returns':self.typ(self.ref(n,'retn'),vars),'calling_convention':'cpp'}
 def arg_names(self,i,count):
  out=[]
  for j in self.chain(self.ref(i,'args',True),'chain'):
   need(self.node(j)[0]=='parm_decl','E_DUMP','parameter declaration chain')
   n=self.ref(j,'name',True);out.append(self.ident(n) if n else None)
  # Declarations and dead parameters can omit the args chain. Never guess name.
  need(len(out)<=count,'E_DUMP','parameter chain length exceeds signature')
  return [*out,*([None]*(count-len(out)))]
 def template_vars(self,i):
  plist=self.ref(i,'prms');need(self.node(plist)[0]=='tree_list' and self.ref(plist,'chan',True) is None,'E_UNSUPPORTED','multi-level template parameters')
  vec=self.ref(plist,'valu');need(self.node(vec)[0]=='tree_vec','E_DUMP','template parameter vector')
  count=int(self.word(vec,'lngt'));need(1<=count<=16,'E_RESOURCE','template parameter bound')
  result={};names=[]
  for k in range(count):
   j=self.ref(vec,str(k));need(self.node(j)[0]=='tree_list' and self.ref(j,'purp',True) is None,'E_UNSUPPORTED','template defaults/complex parameters not admitted')
   d=self.ref(j,'valu');need(self.node(d)[0]=='type_decl','E_UNSUPPORTED','non-type/template-template parameter not admitted')
   t=self.ref(d,'type');need(self.node(t)[0]=='template_type_parm','E_UNSUPPORTED','non-type parameter tree')
   need(t not in result,'E_DUMP','duplicate template type parameter');result[t]=k;names.append({'position':k,'display_name':self.decl_name(d)})
  return result,names
def display(t):
 return 'T'+str(t['position']) if t['kind']=='type_parameter' else t['bind_value_type']
def descriptor(ns,fqn,s,names,kind,identity):
 did='cpp::'+ns+'::'+kind+'::'+hash_obj(identity)
 ports=[{'PortID':did+'/port/'+str(i),'position':i,'display_name':names[i] or 'arg'+str(i),'type':t,'TypeID':'cpp-type:'+hash_obj(t)} for i,t in enumerate(s['parameters'])]
 return {'DefID':did,'qualified_name':fqn,'kind':kind,'signature':s,'TypeID':'cpp-type:'+hash_obj(s),'ports':ports,'returns':s['returns'],
         'bind_display':fqn+'('+', '.join(p['display_name']+': '+display(p['type']) for p in ports)+')->'+display(s['returns']),
         'runtime_admission':'not_admitted_declaration_only'}
def cgraph(text):
 m=re.search(r'^Initial Symbol table:\s*$(.*?)^Removing unused symbols:',text,re.M|re.S)
 need(m is not None,'E_DUMP','compiler initial symbol table absent')
 out={};calls={}
 rows=list(re.finditer(r'^([A-Za-z0-9_.$]+)/(?:\d+) \((.*)\)$',m[1],re.M))
 for j,x in enumerate(rows):
  sym,pretty=x.groups();out.setdefault(pretty,[]).append(sym)
  body=m[1][x.end():rows[j+1].start() if j+1<len(rows) else len(m[1])]
  edges=re.search(r'^  Calls:\s*(.*)$',body,re.M)
  if edges:calls[sym]=re.findall(r'([A-Za-z0-9_.$]+)/(?:\d+)',edges[1])
 return out,calls
def map_dumps(lang,original,cg,ns):
 tree=Tree(lang);decls={};groups={};templates={};unmapped=[];blocked=set()
 for i,(kind,raw) in tree.nodes.items():
  line=tree.source_line(i) if kind in ('function_decl','template_decl') else None
  if line is None or kind=='function_decl' and 'note: pseudo tmpl' in raw:continue
  try:
   if kind=='template_decl':
    n=tree.ref(i,'rslt');need(tree.node(n)[0]=='function_decl','E_UNSUPPORTED','only free function templates')
    fqn=tree.fqn(n);v,params=tree.template_vars(i);s=tree.signature(n,v)
    d=descriptor(ns,fqn,s,tree.arg_names(n,len(s['parameters'])),'template_primary',{'qualified_name':fqn,'signature':s,'type_parameter_count':len(params)})
    d.update({'template_parameters':params,'source_line':line,'compiler_tree_node':i,'instance_link':'not_inferred_from_names_or_shape','template_body_contract':'not mapped; constraints/defaults/selection semantics not proven by shape'})
    if d['DefID'] in templates:
     prior=templates.pop(d['DefID']);blocked.add(d['DefID'])
     unmapped.append({'source_line':prior['source_line'],'compiler_tree_node':prior['compiler_tree_node'],'kind':'template_decl','code':'E_UNSUPPORTED','reason':'ambiguous indistinguishable primary template signature'})
    need(d['DefID'] not in blocked,'E_UNSUPPORTED','ambiguous indistinguishable primary template signature')
    templates[d['DefID']]=d
   else:
    need(tree.word(i,'link',True)=='extern' and tree.word(i,'lang',True)!='C','E_UNSUPPORTED','non-external/C-linkage function')
    fqn=tree.fqn(i);s=tree.signature(i)
    d=descriptor(ns,fqn,s,tree.arg_names(i,len(s['parameters'])),'overload',{'qualified_name':fqn,'signature':s})
    mangled=tree.ref(i,'mngl',True)
    d.update({'source_line':line,'compiler_tree_node':i,'declared_symbol_if_available':tree.ident(mangled) if mangled else None,'definition_evidence':None})
    groups.setdefault(d['DefID'],[]).append(d)
  except Refusal as e:unmapped.append({'compiler_tree_node':i,'source_line':line,'kind':kind,'code':e.code,'reason':str(e)})
 symbols,call_symbols=cgraph(cg);instances={};observed=[];used_nodes=set();body_instances=[];sections=re.split(r'^;; Function (.*?) \(null\)\s*$',original,flags=re.M)
 for j in range(1,len(sections),2):
  pretty=sections[j];t=Tree(sections[j+1])
  try:
   # For return-valued functions GCC result_decl.scpe identifies the actual
   # function body, including specialization. Do not select arbitrary callee.
   roots={t.ref(k,'scpe') for k,(kind,_) in t.nodes.items() if kind=='result_decl' and t.ref(k,'scpe',True) is not None and t.node(t.ref(k,'scpe'))[0]=='function_decl'}
   need(len(roots)==1,'E_UNSUPPORTED','compiler body lacks unique result_decl owner (void/body profile not covered)')
   i=next(iter(roots));need(t.source_line(i) is not None,'E_UNSUPPORTED','body owner does not come from inspected source')
   fqn=t.fqn(i);s=t.signature(i);need(re.search(r'(?<![A-Za-z0-9_:])'+re.escape(fqn)+r'\s*\(',pretty) is not None,'E_DUMP','GCC body owner/name not exact header')
   choices=symbols.get(pretty,[]);need(len(choices)==1,'E_UNSUPPORTED','compiler body display does not uniquely match GCC cgraph symbol')
   symbol=choices[0];need(symbol.startswith('_Z'),'E_UNSUPPORTED','not an Itanium C++ mangled external symbol')
   evidence={'compiler_pretty_signature':pretty,'compiler_mangled_symbol':symbol,'compiler_tree_node':i,'source_line':t.source_line(i),'linkage_evidence':'exact gcc original-tree header to ipa-cgraph initial symbol table'}
   # Template instantiation evidence is compiler's own explicit marker;
   # no C++ grammar inference or template-body translation.
   if ' [with ' in pretty:
    d=descriptor(ns,fqn,s,t.arg_names(i,len(s['parameters'])),'template_instance',{'compiler_mangled_symbol':symbol,'signature':s})
    d.update({'definition_evidence':evidence,'primary_template_link':'unknown_not_inferred','instantiation_marker':'gcc_pretty_signature_explicit_with'})
    need(d['DefID'] not in instances,'E_UNSUPPORTED','duplicate compiler template instance')
    instances[d['DefID']]=d;body_instances.append((fqn,s,evidence))
   else:
    candidates=[d for group in groups.values() for d in group if d['qualified_name']==fqn and d['signature']==s]
    # Compiler's explicit declaration mngl wins; otherwise use exact same-source
    # location of this concrete body. Never choose by name/type alone when an
    # instance can share the ordinary overload signature.
    exact=[d for d in candidates if d['declared_symbol_if_available']==symbol]
    candidates=exact or [d for d in candidates if d['declared_symbol_if_available'] is None and d['source_line']==evidence['source_line']]
    need(len(candidates)==1,'E_UNSUPPORTED','body cannot be linked to unique semantic declaration')
    d=candidates[0];need(d['DefID'] not in decls,'E_UNSUPPORTED','duplicate ordinary body')
    d['definition_evidence']=evidence;decls[d['DefID']]=d;used_nodes.add(d['compiler_tree_node'])
   observed.append(symbol)
  except Refusal as e:unmapped.append({'compiler_pretty_signature':pretty,'kind':'body','code':e.code,'reason':str(e)})
 # GCC language dump can include both ordinary and instantiated decls of the
 # identical signature. Consume a raw instance declaration only with exact
 # compiler symbol or unique source-anchor evidence; never publish it again as
 # an ordinary overload. Standalone declarations without any template name
 # ambiguity are mapped signature-only, without a claimed emitted symbol.
 for fqn,s,e in body_instances:
  candidates=[d for group in groups.values() for d in group if d['compiler_tree_node'] not in used_nodes and d['qualified_name']==fqn and d['signature']==s]
  exact=[d for d in candidates if d['declared_symbol_if_available']==e['compiler_mangled_symbol']]
  candidates=exact or [d for d in candidates if d['declared_symbol_if_available'] is None and d['source_line']==e['source_line']]
  if len(candidates)==1:used_nodes.add(candidates[0]['compiler_tree_node'])
 template_names={d['qualified_name'] for d in templates.values()}|{d['qualified_name'] for d in instances.values()}
 for did,group in groups.items():
  remaining=[d for d in group if d['compiler_tree_node'] not in used_nodes]
  if len(remaining)==1 and did not in decls and remaining[0]['qualified_name'] not in template_names:
   decls[did]=remaining[0]
  else:
   for d in remaining:unmapped.append({'compiler_tree_node':d['compiler_tree_node'],'source_line':d['source_line'],'kind':'function_decl','code':'E_UNSUPPORTED','reason':'unresolved ordinary versus instantiated declaration identity'})
 need(decls or templates or instances,'E_UNSUPPORTED','no admitted C++ semantic declarations')
 bysym={d['definition_evidence']['compiler_mangled_symbol']:d['DefID'] for d in [*decls.values(),*instances.values()] if d.get('definition_evidence')}
 same_name={}
 for item in [*decls.values(),*templates.values(),*instances.values()]:same_name.setdefault(item['qualified_name'],[]).append({'DefID':item['DefID'],'kind':item['kind']})
 calls=[{'caller_symbol':a,'callee_symbol':b,'caller_DefID':bysym[a],'callee_DefID':bysym.get(b),'evidence':'gcc_ipa_cgraph_initial_observed_edge'} for a,bs in sorted(call_symbols.items()) if a in bysym for b in bs]
 return {'schema':'bind-cpp-semantic-declarations-v1','namespace':ns,'compiler_profile':'gcc14_x86_64_itanium_abi_cpp20_semantic_dumps','functions':decls,'template_primaries':templates,'template_instances':instances,'unmapped':unmapped,
         'coverage':'partial_with_explicit_unmapped' if unmapped else 'admitted_free_scalar_declarations_and_observed_instances_only',
         'same_name_members':{k:sorted(v,key=lambda x:x['DefID']) for k,v in same_name.items()},'same_name_scope':'presentation grouping, not an equivalent compiler overload candidate set','observed_compiler_symbols':sorted(observed),'observed_call_edges':calls,'call_coverage':'compiler initial call graph only, no full source call-site coverage','runtime_scope':'declaration_only_no_import_or_execution','identity_policy':'ordinary overload: fully-qualified name+canonical semantic signature, template primary: signature+type-param positions, observed instance: exact GCC compiler mangled symbol+concrete signature. Not portable across ABI/compiler or proof of template equivalence.'}
def inspect(source,ns):
 raw=bounded(source,MAX_SOURCE);need(b'#' not in raw,'E_UNSUPPORTED','closed preprocessed snippet only: preprocessor directives not admitted')
 # -S stops before assembler/linker; no source code is executed.
 with tempfile.TemporaryDirectory(prefix='bind-cpp-tree-') as td:
  root=pathlib.Path(td);f=root/'unit.ii';f.write_bytes(raw)
  rc,version,err=command([str(GPP),'--version'],root)
  v=version.decode('utf-8','replace').splitlines()[0];need(rc==0 and re.search(r'\b14\.2\.0',v),'E_ENGINE','GCC14.2.0 semantic dump profile required')
  rc,machine,err=command([str(GPP),'-dumpmachine'],root)
  need(rc==0 and machine.strip()==b'x86_64-linux-gnu','E_ENGINE','exact GCC x86_64-linux-gnu profile required')
  rc,out,err=command([str(GPP),'-std=c++20','-O0','-S','-fdiagnostics-color=never','-fno-diagnostics-show-caret','-fdump-lang-raw','-fdump-tree-original-raw','-fdump-ipa-cgraph','-x','c++-cpp-output','unit.ii','-o','out.s'],root)
  need(rc==0,'E_RESOURCE' if rc<0 else 'E_CPP_CHECK','actual GCC rejected: '+err.decode('utf-8','replace')[:2000])
  names=['out.ii.003l.raw','out.ii.005t.original','out.ii.000i.cgraph']
  # GCC dump basename can use original translation-unit name or -o basename.
  texts={};dumps={};dump_bytes={}
  for kind,suffix in [('lang','.003l.raw'),('original','.005t.original'),('cgraph','.000i.cgraph')]:
   xs=list(root.glob('*'+suffix));need(len(xs)==1,'E_DUMP','GCC semantic dump not present: '+kind)
   b=bounded(xs[0],MAX_DUMP);texts[kind]=b.decode('utf-8');dump_bytes[kind]=b;dumps[kind]={'sha256':sha(b),'bytes':len(b)}
  d=map_dumps(texts['lang'],texts['original'],texts['cgraph'],ns);d.update({'source_sha256':sha(raw),'gcc_version':v,'gcc_driver_sha256':sha(GPP.read_bytes()),'gcc_target':machine.decode().strip(),'dumps':dumps})
 need(sha(bounded(source,MAX_SOURCE))==d['source_sha256'],'E_PIN','source changed during mapping')
 return d,dump_bytes
def main():
 a=argparse.ArgumentParser();a.add_argument('--source',required=True,type=pathlib.Path);a.add_argument('--namespace',required=True);a.add_argument('--output',required=True,type=pathlib.Path);a.add_argument('--expect-input-sha256');a.add_argument('--evidence-dir',type=pathlib.Path,help='optional new directory of exact compiler dumps');p=a.parse_args()
 need(re.fullmatch(r'[A-Za-z0-9_.-]{1,128}',p.namespace),'E_INPUT','explicit stable external namespace')
 need(not os.path.lexists(p.output) and p.output.parent.is_dir(),'E_OUTPUT','new output file required')
 if p.evidence_dir:need(not os.path.lexists(p.evidence_dir) and p.evidence_dir.parent.is_dir() and p.evidence_dir.absolute()!=p.output.absolute(),'E_OUTPUT','new distinct evidence directory required')
 need(p.expect_input_sha256 is None or p.expect_input_sha256==sha(bounded(p.source,MAX_SOURCE)),'E_PIN','requested source digest differs')
 d,dump_bytes=inspect(p.source,p.namespace);need(p.expect_input_sha256 is None or p.expect_input_sha256==d['source_sha256'],'E_PIN','input digest changed');b=canonical(d)+b'\n';need(len(b)<=MAX_DUMP,'E_RESOURCE','descriptor output exceeds bound')
 if p.evidence_dir:
  p.evidence_dir.mkdir()
  for k,data in dump_bytes.items():
   with (p.evidence_dir/(k+'.txt')).open('xb') as w:w.write(data)
 with p.output.open('xb') as w:w.write(b)
 print(json.dumps({'ok':True,'functions':len(d['functions']),'template_primaries':len(d['template_primaries']),'template_instances':len(d['template_instances']),'unmapped':len(d['unmapped']),'descriptor_sha256':sha(b),'runtime_scope':d['runtime_scope']}))
if __name__=='__main__':
 try:main()
 except Refusal as e:print(json.dumps({'ok':False,'code':e.code,'error':str(e)}));sys.exit(1)
 except (ValueError,OSError,IndexError,KeyError,RecursionError,UnicodeError) as e:print(json.dumps({'ok':False,'code':'E_DUMP','error':str(e)}));sys.exit(1)
