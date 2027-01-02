"""Self-authored finite regression oracle. Never executes original C le beyond n<=8."""
import concurrent.futures,json,pathlib,random,subprocess,sys
P=pathlib.Path
core,out,temp=sys.argv[1],P(sys.argv[2]),P(sys.argv[3])
r=random.Random(186);xs=[b'',b'\0',b'\x7f',b'\x80',b'\xff',b'\xff'*8,b'\0'*8,b'\xff'*9]
for n in range(9):
    for _ in range(40):xs.append(r.randbytes(n))
for cp in [0,127,128,2047,2048,0xd7ff,0xe000,0xffff,0x10000,0x10ffff]:
    b=chr(cp).encode();xs.extend([b,b[:-1],b'\x00'+b,b+b'\xff'])
xs.extend([b'\xc0\x80',b'\xe0\x80\x80',b'\xed\xa0\x80',b'\xf4\x90\x80\x80',b'\xc2\x20',b'x'*64,'你好'.encode()*10])
for n in range(9,65):xs.extend([r.randbytes(n),b'a'*n])
def valid(b):
    try:b.decode('utf-8',errors='strict');return 1
    except UnicodeDecodeError:return 0
inp=''.join(' '.join(map(str,[len(x),*x]))+'\n' for x in xs).encode()
exp=''.join(f'{valid(x)} {int.from_bytes(x,"little") if len(x)<=8 else "-"}\n'for x in xs).encode()
for mode in ('gcc','ubsan'):
    q=subprocess.run([str(temp/(mode+'.elf'))],input=inp,capture_output=True,timeout=20)
    assert q.returncode==0 and q.stdout==exp and not q.stderr
def write_new(file,x):
    with file.open('x')as h:json.dump(x,h,sort_keys=True,separators=(',',':'))
def call(args,ok=True):
    q=subprocess.run([core,*args],capture_output=True,timeout=20);z=json.loads(q.stdout)
    assert (q.returncode==0)==ok and z['ok']==ok and not q.stderr,z
    return z
summary={}
for entry in ('utf8','le'):
    p=out/(entry+'.translate.json');ir=json.loads(p.read_text());assert ir['ok']
    ip=out/(entry+'.ir.json');write_new(ip,ir['ir']);ck=call(['check-ir',str(ip)])
    assert ck['checked_ir_sha256']==ir['checked_ir_sha256']
    cases=[(b,valid(b) if entry=='utf8'else int.from_bytes(b,'little'))for b in xs if entry=='utf8' or len(b)<=8]
    def run(case):
        b,e=case
        args=json.dumps({'bytes':[{'type':{'kind':'int','bits':8,'signed':False},'bits_hex':f'{z:02x}'}for z in b],'initialized':[True]*len(b)},separators=(',',':'))
        rows=[]
        for op,path in [('run',out/(entry+'.json')),('run-ir',ip)]:
            z=call([op,str(path),'--args',args]);assert int(z['value']['bits_hex'],16)==e and z['effect_mask']==0
            rows.append((z['value']['bits_hex'],z['steps']))
        assert rows[0]==rows[1];return rows[0]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4)as ex:results=list(ex.map(run,cases))
    summary[entry]={'cases':len(cases),'actual_bind_executions':2*len(cases),'value_steps_exact':True,'checked_ir_sha256':ir['checked_ir_sha256']}
    # Real core runtime refusal controls, no original C undefined inputs.
    cap=64 if entry=='utf8'else 8;byte={'type':{'kind':'int','bits':8,'signed':False},'bits_hex':'ff'}
    negatives=[('over-cap',[byte]*(cap+1),[True]*(cap+1),'E_BOUNDS'),('length-mismatch',[byte],[],'E_BOUNDS'),('uninitialized',[byte],[False],'E_BOUNDS'),('wrong-element-type',[{'type':{'kind':'int','bits':64,'signed':False},'bits_hex':'00000000000000ff'}],[True],'E_TYPE')]
    for label,bs,init,code in negatives:
        a=json.dumps({'bytes':bs,'initialized':init},separators=(',',':'))
        for op,path in [('run',out/(entry+'.json')),('run-ir',ip)]:
            z=call([op,str(path),'--args',a],False);assert z['code']==code,(label,z)
    summary[entry]['actual_runtime_refusals']=2*len(negatives)
summary['original_gcc_and_ubsan_calls']=2*(summary['utf8']['cases']+summary['le']['cases'])
write_new(out/'execution-summary.json',summary);print(json.dumps(summary,sort_keys=True))
