"""Detached reviewed link composition, NOT an original checked external Bind operation."""
import argparse,hashlib,json,pathlib,struct,sys
P=pathlib.Path
a=argparse.ArgumentParser();a.add_argument('--kit',type=P,required=True);a.add_argument('--checked-ir',type=P,required=True);a.add_argument('--bind-object',type=P,required=True);a.add_argument('--output',type=P,required=True);args=a.parse_args()
K=args.kit.resolve(strict=True);D=args.output.resolve()
if D.exists():raise ValueError('new output directory required')
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def need(x,m):
    if not x:raise ValueError(m)
need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'trusted launch')
need(h(args.checked_ir)=='e998981e27a10799be24819b71c4f25bf1b7b775594e0d8672b3d38144eebb49','old checked IR')
need(h(args.bind_object)=='7ee46b6232431a12b48a3fc162b73cf62b1269f84646cfc36798b09ae1c98083','old genuine direct Bind object')
pins={K/'bind-freestanding-i386-probe/src/i386.py':'ffcccc3fc779c729c2b44d8ceef1d0eb38bed7f0937ad5858883b92a2ac0fd36',K/'bind-machine-core-probe/src/x86_operands.py':'cc96121bc70eb8f06240171fa992c355c42fa83c7321d79043ac7fb8e630df65'}
need(all(h(p)==v for p,v in pins.items()),'old encoder bytes')
sys.path[:0]=[str(p.parent)for p in pins]
import i386 as I,x86_operands as X
need(P(I.__file__)in pins and P(X.__file__)in pins,'encoder origin')
c=I.Code();x=X.X86(64);bp=X.R(5,64);sp=X.R(4,64);ax=X.R(0,64)
registers=(7,6,2,1,8,9)
def slot(i):return X.Mem(64,bp,disp=-8*(i+1))
def out(*seq):
    for s in seq:need(not s.fixups,'unexpected fixup');c.out(s.data)
c.out('55','4889e5','4881ec',I.u32(80))
for i,r in enumerate(registers):out(x.mov(slot(i),X.R(r,64)))
for i in (6,7):out(x.mov(ax,X.Mem(64,bp,disp=16+8*(i-6))),x.mov(slot(i),ax))
for target in (0,1,0):
    for i,r in enumerate(registers):out(x.mov(X.R(r,64),slot(i)))
    for i in (6,7):out(x.mov(ax,slot(i)),x.mov(X.Mem(64,sp,disp=8*(i-6)),ax))
    c.call(target)
    out(x.mov(slot(0),ax))
c.out('c9c3')
text=bytearray(c.finish());need(len(c.reloc)==3 and [i for _,i in c.reloc]==[0,1,0] and not c.fix,'exact link order')
# Independent narrow extension of existing x86_64.elf layout: one defined function,
# exactly two undefined named function symbols, three PLT32 -4 relocations.
strings=bytearray(b'\0');symbols=bytearray(24)
for name,section,size in [('bind_link_composed8',1,len(text)),('bind_sysv_mix8',0,0),('own_c_mix8',0,0)]:
    offset=len(strings);strings.extend(name.encode('ascii')+b'\0')
    symbols.extend(struct.pack('<IBBHQQ',offset,0x12,0,section,0,size))
rels=[]
for offset,target in c.reloc:
    need(text[offset-1]==0xe8,'relocation must be direct CALL')
    text[offset:offset+4]=bytes(4)
    rels.append(struct.pack('<QQq',offset,((target+2)<<32)|4,-4))
names=b'\0.text\0.rela.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0'
sections=[('',0,0,b'',0,0,0,0),('.text',1,6,text,0,0,16,0),('.rela.text',4,0,b''.join(rels),3,1,8,24),('.symtab',2,0,symbols,4,1,8,24),('.strtab',3,0,strings,0,0,1,0),('.shstrtab',3,0,names,0,0,1,0),('.note.GNU-stack',1,0,b'',0,0,1,0)]
body=bytearray(64);headers=[]
for name,typ,flags,data,link,info,al,ent in sections:
    if not typ:headers.append(bytes(64));continue
    at=I.align(len(body),al);body.extend(bytes(at-len(body)));body.extend(data)
    headers.append(struct.pack('<IIQQQQIIQQ',names.index(name.encode()+b'\0'),typ,flags,0,at,len(data),link,info,al,ent))
shoff=I.align(len(body),8);body.extend(bytes(shoff-len(body)));body.extend(b''.join(headers))
ident=b'\x7fELF'+bytes([2,1,1,0])+bytes(8)
body[:64]=struct.pack('<16sHHIQQQIHHHHHH',ident,1,62,1,0,0,shoff,0,64,0,0,64,len(sections),5)
D.mkdir(mode=0o700)
with (D/'composition.o').open('xb')as f:f.write(body)
print(json.dumps({'target':'detached-explicit-link-composition','original_checked_external_operator':False,'external_boundary_present':True,'text_bytes':len(text),'frame_bytes':80,'argument_order':list('abcdefgh'),'calls':['bind_sysv_mix8','own_c_mix8','bind_sysv_mix8'],'relocations':c.reloc,'object_sha256':hashlib.sha256(body).hexdigest()},sort_keys=True))
