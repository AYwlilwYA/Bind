"""Narrow independent checked schema5 linear u8 backend lowering. Not an installed profile."""
import json,hashlib,pathlib,sys
P=pathlib.Path(sys.argv[1]);raw=P.read_bytes();sha=hashlib.sha256(raw).hexdigest();assert sha==sys.argv[2]
p=json.loads(raw);assert json.dumps(p,sort_keys=True,separators=(',',':')).encode()==raw
T={'bits':8,'kind':'int','signed':False};assert p['schema']==5 and p['source_schema']==1 and p['imports']==p['constraints']==p['atomic_regions']==[] and p['entry']==0 and len(p['functions'])==1
f=p['functions'][0];assert f['index']==0 and f['effect_mask']==0 and f['may_pause'] is False and f['requires_atomic'] is False and f['type_params']==[] and f['exits']==['value'] and f['returns']==T
assert len(f['ports'])==1 and f['ports'][0]['slot']==0 and f['ports'][0]['type']==T and f['locals']==[f['ports'][0]['id']]
code=f['code'];assert 0<len(code)<=64 and all(i['pc']==j for j,i in enumerate(code)) and code[-1]['op']=='end'
sym='bind_'+hashlib.sha256(f['id'].encode()).hexdigest()[:24]
L=['target triple = "x86_64-unknown-linux-gnu"',f'define i32 @{sym}(ptr %out, ptr %fuel, i64 %x) {{','entry:', ' %a = ptrtoint ptr %out to i64',' %b = ptrtoint ptr %fuel to i64',' %ao = and i64 %a, 7',' %bo = and i64 %b, 3',' %nulla = icmp eq i64 %a, 0',' %nullb = icmp eq i64 %b, 0',' %badaligna = icmp ne i64 %ao, 0',' %badalignb = icmp ne i64 %bo, 0',' %same = icmp eq i64 %a, %b',' %a4 = add i64 %a, 4',' %half = icmp eq i64 %a4, %b',' %badx = icmp ugt i64 %x, 255',' %q0 = or i1 %nulla, %nullb',' %q1 = or i1 %badaligna, %badalignb',' %q2 = or i1 %same, %half',' %q3 = or i1 %q0, %q1',' %q4 = or i1 %q2, %badx',' %bad = or i1 %q3, %q4',' br i1 %bad, label %badarg, label %tick0','badarg:',' ret i32 3','budget:',' ret i32 2','overflow:',' ret i32 1']
stack=[];proof=[]
for j,i in enumerate(code):
 assert i['pc']==j and isinstance(i['path'],str) and isinstance(i['a'],int) and isinstance(i['b'],int)
 L += [f'tick{j}:',f' %fuel{j} = load volatile i32, ptr %fuel, align 4',f' %zero{j} = icmp eq i32 %fuel{j}, 0',f' br i1 %zero{j}, label %budget, label %op{j}',f'op{j}:',f' %dec{j} = sub i32 %fuel{j}, 1',f' store volatile i32 %dec{j}, ptr %fuel, align 4']
 op=i['op'];proof.append({'pc':j,'path':i['path'],'op':op,'tick':'volatile load/guard/store before op'})
 if op=='load':assert i['a']==0;v=f'%v{j}';L += [f' {v} = trunc i64 %x to i8'];stack.append(v)
 elif op=='const_int':
  l=i['literal'];assert set(l)=={'type','bits_hex'} and l['type']==T and len(l['bits_hex'])==2 and all(c in '0123456789abcdef' for c in l['bits_hex']);stack.append(str(int(l['bits_hex'],16)))
 elif op=='int_binary':
  assert i['operator'] in ('add','sub','mul') and i['overflow'] in ('wrap','checked') and len(stack)>=2
  b,a=stack.pop(),stack.pop();v=f'%v{j}';operator=i['operator']
  if i['overflow']=='wrap':L += [f' {v} = {operator} i8 {a}, {b}']
  else:
   # Widen exactly; unsigned subtraction underflow maps to high u16;
   # max product 65025 fits u16. No poison/no overflow flags.
   L += [f' %w{j}a = zext i8 {a} to i16',f' %w{j}b = zext i8 {b} to i16',f' %w{j} = {operator} i16 %w{j}a, %w{j}b',f' %over{j} = icmp ugt i16 %w{j}, 255',f' br i1 %over{j}, label %overflow, label %safe{j}',f'safe{j}:',f' {v} = trunc i16 %w{j} to i8']
  stack.append(v)
 elif op=='end':assert j==len(code)-1 and len(stack)==1;L += [f' %result = zext i8 {stack.pop()} to i64',' store i64 %result, ptr %out, align 8',' ret i32 0'];continue
 else:raise ValueError('unsupported checked opcode '+op)
 L += [f' br label %tick{j+1}']
assert not stack;L+=['}'];pathlib.Path('input.ll').write_text('\n'.join(L)+'\n');pathlib.Path('lower-proof.json').write_text(json.dumps({'ir_sha256':sha,'symbol':sym,'ops':proof,'scope':'closed straight-line one-u8-port scalar, exact admitted checked input; original authority untouched'},indent=2)+'\n')
