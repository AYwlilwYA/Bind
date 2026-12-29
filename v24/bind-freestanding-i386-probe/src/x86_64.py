#!/usr/bin/env python3
"""x86-64 direct scalar encoder sharing i386 checked-IR validation.
SysV AMD64 ABI, no generated C or assembly text, direct ELF64 ET_REL.
"""
import argparse,json,struct,subprocess,tempfile
from pathlib import Path
from i386 import ROOT,VERIFY,Code,Reject,need,analyze,align,u32,sym,canon,rawsha
def u64(n):return struct.pack('<Q',n&0xffffffffffffffff)
def emit(c,f,fs,states,peak):
 prefix=str(f['index'])+':';L=lambda pc:prefix+str(pc)
 n=len(f['locals']);slot=lambda k:-8*(k+1);stk=lambda k:slot(n+k)
 scratch=stk(peak);outp=stk(peak+1);fuelp=stk(peak+2)
 frame=align(8*(n+peak+3),16)
 def mem(op,d):c.out(op,u32(d))
 def load(d):mem('488b85',d)
 def store(d):mem('488985',d)
 def imm(v):c.out('48b8',u64(v))
 c.out('55','4889e5','4881ec',u32(frame))
 mem('4889bd',outp);mem('4889b5',fuelp) # rdi/rsi
 regstore=['488995','48898d','4c8985','4c898d']
 regload=['488b95','488b8d','4c8b85','4c8b8d']
 for k,p in enumerate(f['ports']):
  mem(regstore[k],slot(k))
  if p['type']=='bool':load(slot(k));c.out('4883f801');c.cond('87',prefix+'badarg')
 for ins in f['code']:
  pc=ins['pc']
  if pc not in states:continue
  types,_=states[pc];h=len(types);op=ins['op'];a=ins['a'];b=ins['b']
  c.label(L(pc));mem('488b8d',fuelp);c.out('833900');c.cond('84',prefix+'budget');c.out('ff09')
  if op=='const':imm(int(ins['literal']));store(stk(h))
  elif op=='load':load(slot(a));store(stk(h))
  elif op=='bind':load(stk(h-1));store(slot(a))
  elif op in ('unbind','pop'):pass
  elif op=='dup':load(stk(h-1));store(stk(h))
  elif op=='prim':
   k=ins['primitive']
   if k=='not':load(stk(h-1));c.out('4883f001');store(stk(h-1))
   else:
    left,right=stk(h-2),stk(h-1);load(left)
    if k in ('add','sub'):
     mem('480385' if k=='add' else '482b85',right);c.cond('80',prefix+'overflow')
    elif k in ('and','or'):mem('482385' if k=='and' else '480b85',right)
    else:
     mem('483b85',right);c.out('0f'+{'eq':'94','ne':'95','lt':'9c','le':'9e','gt':'9f','ge':'9d'}[k]+'c0','0fb6c0')
    store(left)
  elif op=='jump':c.jmp(L(a))
  elif op=='jump_false':load(stk(h-1));c.out('4885c0');c.cond('84',L(a))
  elif op=='call':
   by_port={port:k for k,port in enumerate(ins['edges'])}
   for port in range(b):mem(regload[port],stk(h-b+by_port[port]))
   mem('488dbd',scratch);mem('488bb5',fuelp);c.call(a)
   c.out('85c0');c.cond('85',prefix+'propagate');load(scratch);store(stk(h-b))
  elif op=='end':
   load(stk(h-1));mem('488b8d',outp);c.out('488901','31c0','c9c3')
 c.label(prefix+'overflow');c.out('b801000000','c9c3')
 c.label(prefix+'budget');c.out('b802000000','c9c3')
 c.label(prefix+'badarg');c.out('b803000000','c9c3')
 c.label(prefix+'propagate');c.out('c9c3')

def elf(text,entries,relocs):
 text=bytearray(text)
 for off,_ in relocs:text[off:off+4]=bytes(4)
 strings=bytearray(b'\0');symbols=bytearray(24)
 for name,start,size in entries:
  offset=len(strings);strings.extend(name.encode()+b'\0')
  symbols.extend(struct.pack('<IBBHQQ',offset,0x12,0,1,start,size))
 rel=b''.join(struct.pack('<QQq',off,((idx+1)<<32)|2,-4) for off,idx in relocs)
 names=b'\0.text\0.rela.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0'
 sections=[('',0,0,b'',0,0,0,0),('.text',1,6,text,0,0,16,0),('.rela.text',4,0,rel,3,1,8,24),
  ('.symtab',2,0,symbols,4,1,8,24),('.strtab',3,0,strings,0,0,1,0),
  ('.shstrtab',3,0,names,0,0,1,0),('.note.GNU-stack',1,0,b'',0,0,1,0)]
 body=bytearray(64);headers=[]
 for name,typ,flags,data,link,info,al,ent in sections:
  if not typ:headers.append(bytes(64));continue
  at=align(len(body),al);body.extend(bytes(at-len(body)));body.extend(data)
  headers.append(struct.pack('<IIQQQQIIQQ',names.index(name.encode()+b'\0'),typ,flags,0,at,len(data),link,info,al,ent))
 shoff=align(len(body),8);body.extend(bytes(shoff-len(body)));body.extend(b''.join(headers))
 ident=b'\x7fELF'+bytes([2,1,1,0])+bytes(8)
 body[:64]=struct.pack('<16sHHIQQQIHHHHHH',ident,1,62,1,0,0,shoff,0,64,0,0,64,len(sections),5)
 return bytes(body)

def build(raw):
 need(len(raw)<=4*1024*1024,'IR transport size bound')
 with tempfile.NamedTemporaryFile(prefix='exact-ir-',suffix='.json',dir=ROOT/'bind-freestanding-i386-probe') as f:
  f.write(raw);f.flush();r=subprocess.run([VERIFY,'check-ir',f.name],capture_output=True,timeout=30)
 need(r.returncode==0,'independent IR rejected: '+r.stdout.decode(errors='replace')[:500])
 p=json.loads(raw);fs=p['functions'];states,peaks,_=analyze(p)
 need(all(len(f['ports'])<=4 for f in fs),'x86_64 first ABI profile max four scalar value ports')
 # Include saved out/fuel, rbp, return address and frame alignment.
 bounds={}
 def measure(j):
  if j not in bounds:
   f=fs[j];frame=align(8*(len(f['locals'])+peaks[j]+3),16)+16
   bounds[j]=frame+max((measure(x['a']) for x in f['code'] if x['op']=='call'),default=0)
  return bounds[j]
 bound=max(measure(j) for j in range(len(fs)));need(bound<=4096,'native stack bound')
 c=Code();entries=[]
 for f,s,k in zip(fs,states,peaks):
  while len(c.b)%16:c.out('90')
  start=len(c.b);emit(c,f,fs,s,k);entries.append((sym(f['id']),start,len(c.b)-start))
 text=c.finish();artifact=elf(text,entries,c.reloc)
 return artifact,{'schema':1,'target':'x86_64-elf64-direct','abi':'bind-amd64-sysv-checked-v1',
  'ir_raw_sha256':rawsha(raw),'independent_verifier_sha256':rawsha(VERIFY.read_bytes()),'object_sha256':rawsha(artifact),'text_bytes':len(text),'relocations':len(c.reloc),
  'static_max_internal_stack_bytes':bound,'symbols':{f['id']:{'symbol':name,'ports':[p['id'] for p in f['ports']],'types':[p['type'] for p in f['ports']],'returns':f['returns'],'offset':start,'size':size}
      for f,(name,start,size) in zip(fs,entries)},'entry':fs[p['entry']]['id']}
def main():
 a=argparse.ArgumentParser();a.add_argument('ir',type=Path);a.add_argument('object',type=Path);a.add_argument('manifest',type=Path);x=a.parse_args()
 try:
  need(not x.object.exists() and not x.manifest.exists(),'refuse overwrite')
  ob,m=build(x.ir.read_bytes())
  with x.object.open('xb') as f:f.write(ob)
  with x.manifest.open('x') as f:f.write(canon(m)+'\n')
  print(canon({'ok':True,**m}))
 except (Reject,KeyError,TypeError,ValueError,subprocess.TimeoutExpired) as e:
  print(canon({'ok':False,'code':'E_TARGET_AMD64','message':str(e)}));raise SystemExit(1)
if __name__=='__main__':main()
