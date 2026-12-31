"""Detached LLVM CFG backend for independently checked closed u64/bool subset."""
import json,hashlib,pathlib,sys
H=lambda b:hashlib.sha256(b).hexdigest()
root=pathlib.Path(sys.argv[1]);raw=pathlib.Path('checked.json').read_bytes();sha=H(raw);assert sha==sys.argv[2];check=json.load(open('check-ir.json'));assert check['ok'] and check['independent_transport_verified'] and check['checked_ir_sha256']==check['checked_ir_raw_sha256']==sha
here=pathlib.Path(__file__).resolve().parent;abi=root/'bind-native-scalar-next/src/abi64.py'
assert H(abi.read_bytes())=='fffb9c49c142ecba5aa7650dc68ea01f7fd50b3931f66d9385673527aa3a9d3a';assert H((here/'freestanding_admission.py').read_bytes())=='31027413f3ea31142895457eddd780c9546bf49eba75794d63a7da7bf6c6500d'
sys.path.insert(0,str(abi.parent));sys.path.insert(0,str(here));from freestanding_admission import decode_checked_ir,typename,bitliteral
p,(allstates,peaks,bound)=decode_checked_ir(raw,'amd64');assert H(json.dumps(p,sort_keys=True,separators=(',',':')).encode())==sha and p['entry']==0 and len(p['functions'])==1
f=p['functions'][0];states=allstates[0];code=f['code'];assert len(code)<=256 and typename(f['returns'])=='u64' and len(f['ports'])==2 and all(typename(x['type'])=='u64' for x in f['ports']);assert set(states)==set(range(len(code))) and all(t in ('u64','bool',None) for stack,locals in states.values() for t in (*stack,*locals))
sym='bind_'+H(f['id'].encode())[:24]
L=['target triple = "x86_64-unknown-linux-gnu"',f'define i32 @{sym}(ptr %out, ptr %fuel, i64 %arg0, i64 %arg1) {{','entry:', ' %a = ptrtoint ptr %out to i64',' %b = ptrtoint ptr %fuel to i64',' %ao = and i64 %a, 7',' %bo = and i64 %b, 3',' %nulla = icmp eq i64 %a, 0',' %nullb = icmp eq i64 %b, 0',' %badaligna = icmp ne i64 %ao, 0',' %badalignb = icmp ne i64 %bo, 0',' %same = icmp eq i64 %a, %b',' %a4 = add i64 %a, 4',' %half = icmp eq i64 %a4, %b',' %q0 = or i1 %nulla, %nullb',' %q1 = or i1 %badaligna, %badalignb',' %q2 = or i1 %same, %half',' %q3 = or i1 %q0, %q1',' %bad = or i1 %q3, %q2']
for i in range(len(f['locals'])):L += [f' %l{i} = alloca i64, align 8']
for i in range(peaks[0]):L += [f' %s{i} = alloca i64, align 8']
L += [' br i1 %bad, label %badarg, label %setup','setup:',' store i64 %arg0, ptr %l0, align 8',' store i64 %arg1, ptr %l1, align 8',' br label %tick0','badarg:',' ret i32 3','budget:',' ret i32 2','overflow:',' ret i32 1']
proof=[]
for j,i in enumerate(code):
 types,loc=states[j];n=len(types);op=i['op'];a=i['a'];proof.append({'pc':j,'path':i['path'],'op':op,'stack_before':types,'tick':'volatile load/check/store'})
 L += [f'tick{j}:',f' %fuel{j} = load volatile i32, ptr %fuel, align 4',f' %zero{j} = icmp eq i32 %fuel{j}, 0',f' br i1 %zero{j}, label %budget, label %op{j}',f'op{j}:',f' %dec{j} = sub i32 %fuel{j}, 1',f' store volatile i32 %dec{j}, ptr %fuel, align 4']
 def load(k,suffix):v=f'%v{j}{suffix}';L.append(f' {v} = load i64, ptr %s{k}, align 8');return v
 def store(k,v):L.append(f' store i64 {v}, ptr %s{k}, align 8')
 if op=='const_int':t,v=bitliteral(i['literal']);assert t=='u64';store(n,str(v))
 elif op=='load':assert loc[a] in ('u64','bool');v=f'%v{j}';L.append(f' {v} = load i64, ptr %l{a}, align 8');store(n,v)
 elif op=='bind':v=load(n-1,'a');L.append(f' store i64 {v}, ptr %l{a}, align 8')
 elif op=='int_binary':
  assert types[-2:]==('u64','u64') and i['operator'] in ('add','sub','mul');left,right=load(n-2,'a'),load(n-1,'b');v=f'%w{j}';operator=i['operator']
  if i['overflow']=='wrap':L.append(f' {v} = {operator} i64 {left}, {right}')
  else:
   assert i['overflow']=='checked';L += [f' %wide{j}a = zext i64 {left} to i128',f' %wide{j}b = zext i64 {right} to i128',f' %wide{j} = {operator} i128 %wide{j}a, %wide{j}b',f' %over{j} = icmp ugt i128 %wide{j}, 18446744073709551615',f' br i1 %over{j}, label %overflow, label %safe{j}',f'safe{j}:',f' {v} = trunc i128 %wide{j} to i64']
  store(n-2,v)
 elif op=='bit_binary':assert types[-2:]==('u64','u64') and i['operator'] in ('and','or','xor');left,right=load(n-2,'a'),load(n-1,'b');v=f'%w{j}';L.append(f' {v} = {i["operator"]} i64 {left}, {right}');store(n-2,v)
 elif op=='int_compare':
  assert types[-2:]==('u64','u64');left,right=load(n-2,'a'),load(n-1,'b');operator={'eq':'eq','ne':'ne','lt':'ult','le':'ule','gt':'ugt','ge':'uge'}[i['operator']];L += [f' %cmp{j} = icmp {operator} i64 {left}, {right}',f' %w{j} = zext i1 %cmp{j} to i64'];store(n-2,f'%w{j}')
 elif op=='jump':assert a in states;L.append(f' br label %tick{a}');continue
 elif op=='jump_false':assert types[-1]=='bool' and a in states and j+1 in states;v=load(n-1,'a');L += [f' %cond{j} = icmp ne i64 {v}, 0',f' br i1 %cond{j}, label %tick{j+1}, label %tick{a}'];continue
 elif op=='end':assert types==('u64',);v=load(n-1,'a');L += [f' store i64 {v}, ptr %out, align 8',' ret i32 0'];continue
 else:raise ValueError('unsupported '+op)
 assert j+1 in states;L += [f' br label %tick{j+1}']
L+=['}'];pathlib.Path('input.ll').write_text('\n'.join(L)+'\n');pathlib.Path('lower-proof.json').write_text(json.dumps({'ir_sha256':sha,'symbol':sym,'ops':proof,'scope':'pure u64/bool one root exact original checked CFG, no calls, no host'},indent=2)+'\n')
