"""Independent bounded AMD64 function-index dispatcher research.
No installation, source conversion, source authority, runtime or linker here.
Pass explicit checked contiguous definition IDs and the original Code helpers.
The verifier decodes the machine bytes separately from the generation tree.
Require assertions enabled: it is an independent research verifier.
"""
import struct, sys
if sys.flags.optimize:
    raise RuntimeError("dispatcher research proof requires assertions enabled")
def validate_ids(ids,region_symbol):
    # Only finite checked contiguous ID sequences; caller retains checked IR
    # and its identity. Callback names must be unambiguous across the table.
    assert type(ids) in (list,tuple) and 1<=len(ids)<=256
    assert all(type(x) is str and x for x in ids) and len(set(ids))==len(ids)
    names=[region_symbol(x) for x in ids]
    assert all(type(x) is str and x and x!='bind_host_invalid' for x in names)
    assert len(set(names))==len(names)
    return names
def binary_dispatch(ids,Code,u32,region_symbol):
 names=validate_ids(ids,region_symbol)
 c=Code();rel=[]
 def emit(lo,hi):
  if lo>hi:c.jmp('invalid');return
  mid=(lo+hi)//2
  c.out('4881fe',u32(mid),'0f84')
  rel.append((len(c.b),names[mid],4));c.out(bytes(4))
  label=c.gensym()
  if lo<mid:c.cond('82',label)
  emit(mid+1,hi)
  if lo<mid:c.label(label);emit(lo,mid-1)
 emit(0,len(ids)-1)
 c.label('invalid');c.out('41544989fc4c89e7e8');rel.append((len(c.b),'bind_host_invalid',4));c.out('00000000415cc3')
 return c.finish(),tuple(rel)
def prove(code,rel,ids,region_symbol):
 names=validate_ids(ids,region_symbol)
 n=len(ids);offsets={x[0]:(x[1],x[2])for x in rel};assert len(offsets)==len(rel)
 valid_names={f:i for i,f in enumerate(names)}
 nodes={};used=set();off=0;tail=bytes.fromhex('41544989fc4c89e7e800000000415cc3')
 while off<len(code):
  if code[off:off+16]==tail:
   assert off+16==len(code)and offsets[off+9]==('bind_host_invalid',4);used.add(off+9);nodes[off]=('invalid',);off+=16;continue
  if code[off:off+3]==b'\x48\x81\xfe':
   assert off+7<=len(code);v=struct.unpack_from('<I',code,off+3)[0];assert v<n;nodes[off]=('cmp',v,off+7);off+=7;continue
  if code[off:off+2] in (b'\x0f\x84',b'\x0f\x82'):
   assert off+6<=len(code);d=struct.unpack_from('<i',code,off+2)[0]
   if off+2 in offsets:
    name,kind=offsets[off+2];assert code[off:off+2]==b'\x0f\x84' and d==0 and kind==4 and name in valid_names;used.add(off+2);nodes[off]=('equal_external',valid_names[name],off+6)
   else:
    assert code[off:off+2]==b'\x0f\x82';nodes[off]=('unsigned_below',off+6+d,off+6)
   off+=6;continue
  if code[off:off+1]==b'\xe9':
   assert off+5<=len(code);d=struct.unpack_from('<i',code,off+1)[0];nodes[off]=('jmp',off+5+d);off+=5;continue
  raise AssertionError(('unknown machine opcode',off))
 assert off==len(code) and used==set(offsets)
 for a in nodes.values():
  for target in (a[2:]if a[0]in ('cmp','equal_external')else a[1:]if a[0]in ('jmp','unsigned_below')else ()):
   assert target in nodes
 out=[];invalid=[];visited=set();steps={}
 def walk(pc,lo,hi,cmp,seen,cost):
  if lo>hi:return
  assert pc not in seen;seen=seen|{pc};visited.add(pc);a=nodes[pc];tag=a[0]
  if tag=='cmp':walk(a[2],lo,hi,a[1],seen,cost+1)
  elif tag=='equal_external':
   assert cmp is not None
   if lo<=cmp<=hi:assert a[1]==cmp;out.append((cmp,cost));steps[cmp]=cost
   walk(a[2],lo,min(hi,cmp-1),cmp,seen,cost)
   walk(a[2],max(lo,cmp+1),hi,cmp,seen,cost)
  elif tag=='unsigned_below':
   assert cmp is not None;walk(a[1],lo,min(hi,cmp-1),cmp,seen,cost);walk(a[2],max(lo,cmp),hi,cmp,seen,cost)
  elif tag=='jmp':walk(a[1],lo,hi,cmp,seen,cost)
  else:
   assert lo>=n;invalid.append((lo,hi,cost))
 walk(0,0,2**64-1,None,set(),0)
 assert sorted(x[0]for x in out)==list(range(n))
 invalid.sort();assert invalid[0][0]==n and invalid[-1][1]==2**64-1 and all(a[1]+1==b[0]for a,b in zip(invalid,invalid[1:]))
 return {'valid_steps':steps,'invalid_intervals':invalid,'decoded_instructions':len(nodes),'reachable_instruction_offsets':len(visited),'relocations_verified':len(rel),'whole_u64_domain_verified':True}
