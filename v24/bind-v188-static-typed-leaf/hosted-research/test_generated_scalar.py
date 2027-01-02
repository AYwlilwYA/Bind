"""Full 256-byte generated helper reference with explicit terminal normalization."""
import pathlib,sys,subprocess,json,os,concurrent.futures
P=pathlib.Path;kit,out,temp=map(P,sys.argv[1:4]);core=kit/'bind-v37-flow-fix/bind-core-flow-fix';env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
def oracle(n):
 if 48<=n<=57:return n-48
 if 65<=n<=70:return n-55
 if 97<=n<=102:return n-87
 return None
def bind(op,path,args,ok=True):
 q=subprocess.run([str(core),op,str(path),'--args',json.dumps(args,separators=(',',':'))],capture_output=True,timeout=15,env=env);z=json.loads(q.stdout)
 assert (q.returncode==0)==ok and z['ok']==ok and not q.stderr,z
 return z
def run(n):
 e=oracle(n)
 for m in ('gcc','ubsan'):
  q=subprocess.run([str(temp/m),str(n)],capture_output=True,timeout=15,env=env)
  if e is None:assert q.returncode==70 and q.stderr==b'E_TYPE\n'and not q.stdout,(n,m,q)
  else:assert q.returncode==0 and not q.stderr and q.stdout==str(e).encode()+b'\n',(n,m,q)
 a={'char_value':{'type':{'kind':'int','bits':8,'signed':True},'bits_hex':f'{n:02x}'}}
 results=[]
 for op,fn in [('run','graph.json'),('run-ir','ir.json')]:
  z=bind(op,out/fn,a);v=z['value'];assert z['effect_mask']==0 and v['ok']==(e is not None)and v['reason']==('value'if e is not None else'E_TYPE')and int(v['value']['bits_hex'],16)==(e if e is not None else 0),(n,z)
  results.append((v,z['steps']))
 assert results[0]==results[1]
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as ex:list(ex.map(run,range(256)))
for op,fn in [('run','graph.json'),('run-ir','ir.json')]:
 z=bind(op,out/fn,{'char_value':{'type':{'kind':'int','bits':8,'signed':False},'bits_hex':'31'}},False);assert z['code']=='E_TYPE'
print(json.dumps({'cases':256,'actual_C_gcc_ubsan_calls':512,'actual_Bind_source_ir_calls':512,'valid_nibble_cases':22,'error_label_cases':234,'actual_C_error_rc':70,'actual_C_error_stderr':'E_TYPE\\n','normalized_error_tag':'ok=false, reason=E_TYPE, value=0','source_ir_value_steps_exact':True,'actual_wrong_type_refusals':2},sort_keys=True))
