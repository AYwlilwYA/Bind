"""Selected GCC14 raw tree semantic field inventory and actual GIMPLE use proof.
This reads official compiler dumps; it does not parse C text or execute C.
"""
import hashlib,json,pathlib,re,collections,argparse
P=pathlib.Path
def need(q,m):
 if not q:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sections(raw,name,is_raw):
 patt=r'(?m)^;; Function ([A-Za-z_][A-Za-z0-9_]*) \([^\n]+\)\s*$'
 chunks=re.split(patt,raw);matches=[b for n,b in zip(chunks[1::2],chunks[2::2])if n==name]
 need(len(matches)==1,'exact selected compiler function section')
 return matches[0]
class Raw:
 def __init__(self,raw):
  self.nodes={m[1]:(m[2],m[3])for m in re.finditer(r'(?m)^@(\d+)\s+(\w+)\s+(.*(?:\n[ \t]+[^\n]*)*)',raw)}
  need(self.nodes,'actual raw nodes')
 def kind(self,i):return self.nodes[i][0]
 def field(self,i,k):
  b=self.nodes[i][1];m=re.search(r'(?<![A-Za-z0-9_])'+re.escape(k)+r'\s*:\s*@(\d+)',b);need(m,'missing compiler field '+str(i)+' '+k);return m[1]
 def integer(self,i):
  need(self.kind(i)=='integer_cst','actual integer constant node');m=re.search(r'\bint:\s+(-?[0-9]+)',self.nodes[i][1]);need(m,'actual integer payload');return int(m[1])
 def scalar(self,i):
  need(self.kind(i)=='integer_type','actual integer type');b=self.nodes[i][1];m=re.search(r'\bprec:\s+(\d+)',b);s=re.search(r'\bsign:\s+(unsigned|signed)',b);need(m and s,'compiler scalar width/sign');return {'bits':int(m[1]),'signed':s[1]=='signed','kind':'int'}
 def ident(self,i):
  need(self.kind(i)=='identifier_node','compiler identifier');m=re.search(r'\bstrg:\s+(.*?)\s+lngt:',self.nodes[i][1]);need(m,'actual identifier');return m[1]
 def named(self,i):
  n=self.field(i,'name');return self.ident(self.field(n,'name')if self.kind(n)=='type_decl' else n)
 def type(self,i):
  k=self.kind(i)
  if k=='integer_type':return self.scalar(i)
  if k=='pointer_type':
   t=self.field(i,'ptd');target=self.type(t);q=self.nodes[t][1];return {'pointer_to':target,'const_target':bool(re.search(r'\bqual:\s+c\b',q)),'bits':self.integer(self.field(i,'size'))}
  if k=='record_type':
   return {'record_name':self.named(i),'bits':self.integer(self.field(i,'size'))}
  if k=='array_type':
   t=self.field(i,'elts');ti=self.type(t);d=self.field(i,'domn');lo=self.integer(self.field(d,'min'));hi=self.integer(self.field(d,'max'));size=self.integer(self.field(i,'size'))
   need(lo==0 and hi>=0 and size==(hi+1)*ti['bits'],'exact finite array extent and layout')
   return {'array':ti,'count':hi+1,'bits':size}
  raise ValueError('unsupported compiler field type '+k)
def inventory(raw):
 r=Raw(raw);out={}
 for id,(kind,b)in r.nodes.items():
  if kind!='field_decl':continue
  owner=r.field(id,'scpe');need(r.kind(owner)=='record_type','actual field owner record')
  name=r.named(id);rt=r.type(owner);t=r.type(r.field(id,'type'));pos=r.integer(r.field(id,'bpos'));size=r.integer(r.field(id,'size'));align=re.search(r'\balgn:\s+(\d+)',b)
  need(align and 0<=pos and size==t['bits'] and pos+size<=rt['bits'],'actual bounded field layout')
  key=rt['record_name']+'.'+name;need(key not in out,'ambiguous compiler field identity '+key)
  out[key]={'raw_field_node':id,'raw_owner_node':owner,'owner':rt,'field':name,'type':t,'bit_offset':pos,'bits':size,'alignment_bits':int(align[1])}
 return out,r
def audit(raw,ssa):
 fields,r=inventory(raw)
 # Semantic owner/fields, not guessed by source spellings: required selected
 # explicit contract roles. Unreferenced C fields are deliberately not claimed.
 expected={'BindCArg.kind':(0,32),'BindCArg.data':(128,64),'BindCArg.size':(192,64),'Params.n':(0,64),'Params.values':(64,8192),'Cell.tag':(0,8),'Cell.bits':(64,64),'Cell.bytes':(128,64),'Cell.size':(192,64)}
 need(set(fields)==set(expected),'selected actual field identity set differs')
 for k,(o,s)in expected.items():need((fields[k]['bit_offset'],fields[k]['bits'])==(o,s),'actual ABI field layout differs '+k)
 need(fields['Params.values']['type']['count']==32 and fields['Params.values']['type']['array']['record_name']=='Cell','exact actual indexed record array')
 for k in ('Cell.bytes','BindCArg.data'):
  t=fields[k]['type'];need(t['const_target'] is True and t['pointer_to']=={'bits':8,'signed':False,'kind':'int'},'actual const byte pointee')
 # Actual raw component_ref nodes bind to field_decl even when same name
 # (e.g. size) occurs in distinct records; no textual field-name collision.
 refs=collections.Counter()
 for i,(k,b)in r.nodes.items():
  if k=='component_ref':
   field=r.field(i,'op 1');need(r.kind(field)=='field_decl','actual component field identity');refs[field]+=1
 need(all(refs[v['raw_field_node']]>0 for v in fields.values()),'every selected field actual component occurrence')
 for v in fields.values():v['actual_raw_component_occurrences']=refs[v['raw_field_node']]
 bb=None;ops=[];blocks=set()
 objects={'a_44(D)':'BindCArg','x_48(D)':'Params'}
 # The concrete selected root has one local Cell* address. Record exact
 # semantic alias, no arbitrary pointer formation or reassignment.
 addresses={}
 for line in ssa.splitlines():
  line=line.strip()
  m=re.fullmatch(r'<bb (\d+)> :',line)
  if m:bb=int(m[1]);blocks.add(bb);continue
  m=re.fullmatch(r'gimple_assign <addr_expr, ([^,]+), &([^,]+)->([^\[]+)\[([^\]]+)\], NULL, NULL>',line)
  if m:
   d,base,k,index=m.groups();need(base in objects and objects[base]+'.'+k=='Params.values' and d not in objects,'actual one typed local array-member address only')
   addresses[d]={'base':base,'field':'Params.values','index_ssa':index,'block':bb}
   objects[d]='Cell';ops.append({'block':bb,'kind':'alias','actual':line,'object':d,'field':'Params.values'});continue
  m=re.fullmatch(r'gimple_assign <component_ref, ([^,]+), ([^,]+)->([^,]+), NULL, NULL>',line)
  if m:
   d,o,k=m.groups();need(o in objects and objects[o]+'.'+k in fields,'actual component read identity')
   ops.append({'block':bb,'kind':'read','actual':line,'object':o,'field':objects[o]+'.'+k,'dest':d});continue
  m=re.fullmatch(r'gimple_assign <ssa_name, ([^,]+)->([^,]+), ([^,]+), NULL, NULL>',line)
  if m:
   o,k,x=m.groups();need(o in objects and objects[o]+'.'+k in fields and objects[o] in ('Params','Cell'),'actual state field write only')
   ops.append({'block':bb,'kind':'write','actual':line,'object':o,'field':objects[o]+'.'+k,'value':x});continue
  need('->'not in line,'unsupported unanalyzed structured SSA field use '+line)
 writes=[x for x in ops if x['kind']=='write'];need([x['field']for x in writes]==['Params.n','Cell.tag','Cell.bits','Cell.bytes','Cell.size'],'actual selected state stores exact order in CFG stream')
 need(len(addresses)==1 and len(blocks)==30,'actual bounded selected closure')
 # Raw memcmp literal is four-byte compare on actual known read-only input
 # only; this audit alone does not prove a replacement call or dominance.
 calls=[x.strip()for x in ssa.splitlines()if x.strip().startswith('gimple_call')]
 need(len(calls)==5 and calls[0]=='gimple_call <memcmp, _6, _5, "BDB1", 4>','actual closed call inventory')
 strings=[(i,b)for i,(k,b)in r.nodes.items()if k=='string_cst' and re.search(r'\bstrg:\s+BDB1\s+lngt:\s+5\b',b)];need(len(strings)==1,'actual exact raw literal')
 return dict(fields=fields,actual_ssa_field_operations=ops,actual_aliases=addresses,cfg_blocks=len(blocks),actual_calls=calls,actual_raw_literal_node=strings[0][0],dominance_checked=False,graph_emitted=False,raw_layout_is_not_abi_authorization=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=P,required=True);p.add_argument('--ssa',type=P,required=True);p.add_argument('--output',type=P,required=True);a=p.parse_args()
 raw=a.raw.read_bytes();ssa=a.ssa.read_bytes();x=audit(sections(raw.decode(),'params_decode',True),sections(ssa.decode(),'params_decode',False));x.update(raw_sha256=sha(raw),ssa_sha256=sha(ssa));a.output.open('xb').write(can(x))
if __name__=='__main__':main()
