"""Finite independent COFF/PE unwind audit; supports only this output family.
Rejects unknown instructions, stack operations and unwind encodings.
Not a Windows unwinder, runtime, general binary checker or formal admission."""
import hashlib,json,pathlib,re,struct,subprocess,sys
H=lambda b:hashlib.sha256(b).hexdigest()
def need(x,msg):
 if not x:raise ValueError(msg)
def u16(b,p):return struct.unpack_from('<H',b,p)[0]
def u32(b,p):return struct.unpack_from('<I',b,p)[0]
def s32(b,p):return struct.unpack_from('<i',b,p)[0]
def name(b):return b.split(b'\0',1)[0].decode('ascii')
def coff(data):
 need(20<len(data)<1<<20,'E_COFF bounded')
 machine,n,_,sympos,nsym,opt,flags=struct.unpack_from('<HHIIIHH',data)
 need(machine==0x8664 and opt==0 and 1<=n<=8 and sympos+nsym*18+4<=len(data),'E_COFF header')
 sec={};idx={}
 for j in range(n):
  z=struct.unpack_from('<8sIIIIIIHHI',data,20+40*j);k=name(z[0]);size,pos,rel,nrel=z[3],z[4],z[5],z[7]
  need(k not in sec and pos+size<=len(data) and rel+10*nrel<=len(data),'E_COFF section')
  sec[k]={'data':data[pos:pos+size],'pos':pos,'relocs':[struct.unpack_from('<IIH',data,rel+10*i)for i in range(nrel)]};idx[j+1]=k
 need(set(sec)=={'.text','.data','.bss','.xdata','.pdata'},'E_COFF sections')
 strings=data[sympos+18*nsym:];need(u32(strings,0)==len(strings),'E_COFF strings')
 syms={};j=0
 while j<nsym:
  raw,val,section,typ,cls,aux=struct.unpack_from('<8sIhHBB',data,sympos+18*j)
  if raw[:4]==b'\0'*4:
   pos=u32(raw,4);need(4<=pos<len(strings)and b'\0'in strings[pos:],'E_COFF string')
   k=name(strings[pos:])
  else:k=name(raw)
  need(section!=0 and j+aux<nsym,'E_COFF undefined/bad symbol')
  syms[j]={'name':k,'value':val,'section':idx.get(section,section),'type':typ,'class':cls};j+=aux+1
 need(j==nsym,'E_COFF aux')
 funcs=sorted((s['value'],s['name'])for s in syms.values()if s['section']=='.text'and s['type']==0x20)
 need(funcs and funcs[0][0]==0 and len({x[0]for x in funcs})==len(funcs),'E_COFF functions')
 return sec,syms,funcs
def pe(data):
 need(len(data)<1<<20 and data[:2]==b'MZ','E_PE bounded')
 off=u32(data,60);need(data[off:off+4]==b'PE\0\0'and u16(data,off+4)==0x8664,'E_PE header')
 n=u16(data,off+6);osz=u16(data,off+20);o=off+24
 need(u16(data,o)==0x20b and osz>=112+16*8 and n<=12 and u32(data,o+16)==0,'E_PE no entry')
 base=struct.unpack_from('<Q',data,o+24)[0];dr,ds=struct.unpack_from('<II',data,o+112+8*3)
 sec={}
 for j in range(n):
  k,vs,va,rs,pos,_,_,_,_,fl=struct.unpack_from('<8sIIIIIIHHI',data,o+osz+j*40)
  k=name(k);need(k not in sec and pos+rs<=len(data)and vs<=rs,'E_PE sections')
  sec[k]={'rva':va,'data':data[pos:pos+vs],'pos':pos}
 need('.text'in sec and '.xdata'in sec and '.pdata'in sec,'E_COVERAGE missing section')
 need(dr==sec['.pdata']['rva']and ds==len(sec['.pdata']['data'])and ds>0 and ds%12==0,'E_COVERAGE directory')
 return sec,base
def decode_unwind(x,off):
 need(off%4==0 and 0<=off<=len(x)-4,'E_UNWIND align/range')
 b,pro,n,frame=struct.unpack_from('<BBBB',x,off)
 need(b==1 and frame==0 and pro>0 and 0<n<=8,'E_UNWIND flags/frame/version')
 size=4+2*((n+1)//2*2);need(off+size<=len(x),'E_UNWIND extent')
 codes=[];i=0
 while i<n:
  co,k=struct.unpack_from('<BB',x,off+4+2*i);op=k&15;info=k>>4;i+=1
  need(0<co<=pro,'E_UNWIND prologue offset')
  if op==0:
   regs={3:'rbx',5:'rbp',6:'rsi',7:'rdi',12:'r12',13:'r13',14:'r14',15:'r15'}
   need(info in regs,'E_UNWIND nonvolatile push');v=('push',regs[info])
  elif op==2:v=('alloc',8*(info+1))
  elif op==1 and info==0:
   need(i<n,'E_UNWIND large slot');v=('alloc',8*u16(x,off+4+2*i));i+=1
   need(v[1]>128,'E_UNWIND large amount')
  else:raise ValueError('E_UNWIND unsupported code')
  codes.append((co,*v))
 need(all(a[0]>b[0]for a,b in zip(codes,codes[1:]))and codes[0][0]==pro,'E_UNWIND code order')
 if n%2:need(x[off+4+2*n:off+size]==b'\0\0','E_UNWIND pad')
 return pro,codes,size
def disas(dll,base,text_rva,text,log):
 p=subprocess.run(['/usr/bin/objdump','-d','--insn-width=16',str(dll)],capture_output=True,timeout=30)
 need(p.returncode==0 and not p.stderr,'E_DISASM tool')
 log.write_bytes(p.stdout);rows={}
 for line in p.stdout.decode().splitlines():
  m=re.match(r'^\s*([0-9a-f]+):\s*((?:[0-9a-f]{2}\s+)+)\s*(.*?)\s*$',line)
  if not m:continue
  addr=int(m[1],16)-base-text_rva;raw=bytes.fromhex(m[2]);instr=m[3]
  if not 0<=addr<len(text):continue
  need(addr+len(raw)<=len(text)and raw==text[addr:addr+len(raw)]and addr not in rows,'E_DISASM bytes')
  rows[addr]=(raw,instr)
 return rows
NV={'rbx','ebx','bx','bl','bh','rbp','ebp','bp','bpl','rsi','esi','si','sil','rdi','edi','di','dil',*(f'r{i}{s}'for i in range(12,16)for s in ('','d','w','b'))}
def nonvol(reg):
 for q,ls in {'rbx':('rbx','ebx','bx','bl','bh'),'rbp':('rbp','ebp','bp','bpl'),'rsi':('rsi','esi','si','sil'),'rdi':('rdi','edi','di','dil')}.items():
  if reg in ls:return q
 return reg.rstrip('dwb') if reg in NV else None
def stackop(raw):
 if raw in (b'\x56',b'\x57'):return ('push','rsi'if raw==b'\x56'else'rdi')
 if raw in (b'\x5e',b'\x5f'):return ('pop','rsi'if raw==b'\x5e'else'rdi')
 if raw[:3]in (b'\x48\x83\xec',b'\x48\x83\xc4') and len(raw)==4:
  return ('alloc'if raw[2]==0xec else'free',raw[3])
 if raw[:3]in (b'\x48\x81\xec',b'\x48\x81\xc4') and len(raw)==7:
  return ('alloc'if raw[2]==0xec else'free',u32(raw,3))
 return None
def branch(a,raw):
 if raw[0]in range(0x70,0x80)or raw[0]==0xeb:return a+len(raw)+struct.unpack('b',raw[-1:])[0]
 if raw[0]in (0xe8,0xe9)or raw[:1]==b'\x0f' and raw[1]in range(0x80,0x90):return a+len(raw)+s32(raw,len(raw)-4)
 raise ValueError('E_CFG branch encoding')
def padding(raw,ins):
 return ins.split()[0] in ('nop','nopl','nopw','cs','data16') or raw==b'\x66\x90' and ins=='xchg   %ax,%ax'
def audit_frame(rows,begin,end,unwind,func_starts):
 code={k:(v[0],v[1])for k,v in rows.items()if begin<=k<end}
 need(begin in code,'E_CFG entry')
 cursor=begin
 while cursor<end:
  need(cursor in code,'E_CFG disassembly gap');cursor+=len(code[cursor][0])
 need(cursor==end,'E_CFG length')
 if unwind:
  pro,codes,_=unwind;expected=[];k=begin;alloc=0;saved=[]
  while k<begin+pro:
   raw,_=code[k];op=stackop(raw);need(op and op[0]in ('push','alloc'),'E_UNWIND machine prologue')
   k+=len(raw);expected.append((k-begin,*op))
   if op[0]=='alloc':alloc+=op[1]
   else:saved.append(op[1])
  need(k==begin+pro and list(reversed(expected))==codes,'E_UNWIND exact machine/code correspondence')
 else:pro=0;alloc=0;saved=[]
 fixed=alloc+8*len(saved);full=(fixed,tuple(saved));start=(0,());work=[(begin,start,False)];seen={};ret=0;calls=0;direct_frame_writes=0
 allowed={'mov','movabs','lea','cmp','cmpq','test','and','or','xor','dec','imul','adc','sbb','sete','setg','setl','setne','movzbl','add','sub','push','pop','ret','call','jmp','je','jne','jle','nop','nopl','nopw','cs','data16'}
 while work:
  pc,state,ep=work.pop();need(pc in code,'E_CFG branch out of function')
  if pc in seen:need(seen[pc]==(state,ep),'E_CFG join state');continue
  seen[pc]=(state,ep);raw,ins=code[pc];mnem=ins.split()[0];need(mnem in allowed,'E_CFG unsupported instruction '+mnem)
  delta,regs=state;op=stackop(raw);nextpc=pc+len(raw)
  if pc>=begin+pro and not ep:need((delta,regs)==full,'E_UNWIND body stack state')
  if op:
   k,v=op
   if k in ('alloc','push'):
    need(pc<begin+pro and not ep,'E_UNWIND stack change outside prologue');delta+=v if k=='alloc'else 8
    if k=='push':regs+= (v,)
   elif k=='free':
    need(pc>=begin+pro and v==alloc and delta==fixed and alloc>0,'E_UNWIND epilogue allocation');delta-=v;ep=True
   else:
    need(pc>=begin+pro and regs and regs[-1]==v and delta==8*len(regs),'E_UNWIND epilogue pop');regs=regs[:-1];delta-=8;ep=True
  else:
   need(not ep or mnem=='ret','E_UNWIND epilogue non-restore instruction')
   dest=re.search(r'(?:,|\s)%([a-z0-9]+)$',ins)
   if dest:
    reg=dest[1];need(reg not in ('rsp','esp','sp','spl'),'E_UNWIND untracked RSP write')
    nv=nonvol(reg)
    if nv and mnem not in ('cmp','cmpq','test'):need(nv in regs,'E_UNWIND unsaved nonvolatile write')
   if saved and mnem not in ('cmp','cmpq','test'):
    # The only direct RSP-relative stores in this saved-register fixture
    # must lie in the local allocation, not in saved-register/return slots.
    # This does not prove arbitrary pointer alias safety.
    d=re.search(r',\s*((?:0x[0-9a-f]+|[0-9]+)?)\(%rsp\)$',ins)
    if d:
     v=re.match(r'^mov\s+%(r(?:[0-9]+|ax|bx|cx|dx|si|di|bp)),',ins)
     need(v is not None,'E_UNWIND unknown direct frame store width')
     offset=int(d[1],0)if d[1]else 0
     need(offset+8<=alloc,'E_UNWIND direct store overlaps saved/return slot');direct_frame_writes+=1
    elif ',%rsp' not in ins and re.search(r',\s*[^,]*\(%rsp',ins) and mnem!='lea':
     raise ValueError('E_UNWIND unknown direct frame address')
   need(mnem not in ('push','pop'),'E_UNWIND untracked push/pop')
  if mnem=='ret':
   need(raw==b'\xc3'and delta==0 and not regs,'E_UNWIND return restoration');ret+=1;continue
  if mnem=='call':
   need(raw[0]==0xe8 and len(raw)==5 and unwind is not None and alloc>=32 and delta>=32 and (8-delta)%16==0,'E_UNWIND call alignment/shadow')
   need(branch(pc,raw)in func_starts,'E_CFG call target');calls+=1
  if mnem.startswith('j'):
   need(pc>=begin+pro and not ep,'E_CFG branch in prologue/epilogue');t=branch(pc,raw);need(t>=begin+pro and t<end,'E_CFG branch outside body')
   work.append((t,(delta,regs),ep))
   if mnem=='jmp':continue
  work.append((nextpc,(delta,regs),ep))
 need(ret>0,'E_CFG missing return')
 for pc,(raw,ins)in code.items():
  if pc not in seen:need(padding(raw,ins),'E_CFG unreachable nonpadding')
 return {'begin':begin,'end':end,'prologue_bytes':pro,'unwind_codes':unwind[1]if unwind else [],'frame_allocation':alloc,'saved_registers':saved,'covered_nonleaf_or_stack':bool(unwind),'actual_reachable_instructions':len(seen),'returns':ret,'calls':calls,'direct_saved_frame_stack_writes':direct_frame_writes}
def verify(obj,dll,rows):
 cs,sy,funcs=coff(obj);ps,base=pe(dll)
 ctext=cs['.text']['data'];ptext=ps['.text']['data'][:len(ctext)]
 need(len(ptext)==len(ctext),'E_LINK text size')
 changed=set()
 for off,sym,kind in cs['.text']['relocs']:
  need(kind==4 and 1<=off<=len(ctext)-4 and ctext[off-1]==0xe8 and sy[sym]['section']=='.text'and sy[sym]['type']==0x20,'E_LINK call relocation')
  need(s32(ctext,off)+sy[sym]['value']-off-4==s32(ptext,off),'E_LINK call displacement')
  changed.update(range(off,off+4))
 need(all(a==b or i in changed for i,(a,b)in enumerate(zip(ctext,ptext))),'E_LINK text mismatch')
 need(cs['.xdata']['data']==ps['.xdata']['data']and not cs['.xdata']['relocs'],'E_LINK xdata')
 cp=cs['.pdata']['data'];pp=ps['.pdata']['data']
 need(len(cp)==len(pp)and len(cp)%12==0,'E_LINK pdata extent')
 rel=cs['.pdata']['relocs'];need(len(rel)==len(cp)//4,'E_LINK pdata relocation coverage')
 for i,(off,sym,kind)in enumerate(rel):
  needed='.xdata'if i%3==2 else'.text'
  need(off==4*i and kind==3 and sy[sym]['section']==needed and sy[sym]['value']==0,'E_LINK pdata relocation')
  need(u32(pp,off)==u32(cp,off)+ps[needed]['rva'],'E_LINK pdata relocation addend')
 tr=ps['.text']['rva'];xr=ps['.xdata']['rva']
 rows_p=[(a-tr,b-tr,c-xr)for a,b,c in struct.iter_unpack('<III',pp)]
 need(all(0<=a<b<=len(ctext)for a,b,c in rows_p)and rows_p==sorted(rows_p)and all(a[1]<=b[0]for a,b in zip(rows_p,rows_p[1:])),'E_COVERAGE table ranges')
 starts={a for a,_ in funcs};need(all(a in starts for a,b,c in rows_p),'E_COVERAGE table entry not function')
 xdata=cs['.xdata']['data'];used=[];by={}
 for a,b,c in rows_p:
  unwind=decode_unwind(xdata,c);used.extend(range(c,c+unwind[2]));by[a]=(b,unwind)
 need(sorted(used)==list(range(len(xdata))),'E_UNWIND xdata no hidden/overlap')
 results=[]
 for j,(start,n)in enumerate(funcs):
  upper=funcs[j+1][0]if j+1<len(funcs)else len(ctext)
  end,unwind=by.get(start,(upper,None));need(start<end<=upper,'E_COVERAGE exact function bounds')
  for k,(raw,ins)in rows.items():
   if end<=k<upper:need(padding(raw,ins),'E_COVERAGE non-padding outside table')
  q=audit_frame(rows,start,end,unwind,starts);q['function']=n
  need((q['frame_allocation']>0 or q['saved_registers']or q['calls']>0)==q['covered_nonleaf_or_stack'],'E_COVERAGE nonleaf/frame missing entry')
  results.append(q)
 return results
if __name__=='__main__':
 source=pathlib.Path(sys.argv[1]).resolve();out=pathlib.Path(__file__).resolve().parent;results=[];controls=[]
 for level in ('O0','O2'):
  r=source/('objects-'+level);obj=(r/'windows-x64.obj').read_bytes();dll=(r/'settlement.dll').read_bytes()
  ps,base=pe(dll);cs,_,_=coff(obj)
  rows=disas(r/'settlement.dll',base,ps['.text']['rva'],ps['.text']['data'],out/(level+'-linked-disasm.txt'))
  result=verify(obj,dll,rows);results.append({'level':level,'object_sha256':H(obj),'PE_sha256':H(dll),'functions':result})
  # Linked COFF and PE xdata both modified in memory to preserve relocation
  # equivalence, so the independent machine/unwind correspondence is tested.
  for label,offset,delta in [('bad-code-offset',4,1),('bad-allocation',5,0x10)]:
   a,b=bytearray(obj),bytearray(dll);a[cs['.xdata']['pos']+offset]^=delta;b[ps['.xdata']['pos']+offset]^=delta
   try:verify(bytes(a),bytes(b),rows)
   except ValueError as e:need(str(e).startswith('E_UNWIND'),str(e));controls.append([level,label,str(e)])
   else:raise ValueError('bad unwind accepted')
  # Test an entry that no longer begins at a real function, while
  # preserving exact COFF->PE ADDR32NB addend correspondence.
  a,b=bytearray(obj),bytearray(dll)
  for raw,tab in ((a,cs),(b,ps)):
   pos=tab['.pdata']['pos'];struct.pack_into('<I',raw,pos,u32(raw,pos)+1)
  try:verify(bytes(a),bytes(b),rows)
  except ValueError as e:need(str(e).startswith('E_COVERAGE'),str(e));controls.append([level,'entry-not-function-start',str(e)])
  else:raise ValueError('bad entry accepted')
  # Actual pre-fix linked PE lacks any exception directory (separate baseline).
  z=bytearray(dll);off=u32(z,60)+24+112+8*3;struct.pack_into('<II',z,off,0,0)
  try:verify(obj,bytes(z),rows)
  except ValueError as e:need(str(e).startswith('E_COVERAGE'),str(e));controls.append([level,'missing-directory',str(e)])
  else:raise ValueError('missing directory accepted')
 baseline=pathlib.Path(sys.argv[2]).resolve()
 try:coff((baseline/'windows-x64.obj').read_bytes())
 except ValueError as e:need(str(e)=='E_COFF sections',str(e));controls.append(['V181 actual','missing-COFF-unwind-sections',str(e)])
 else:raise ValueError('old no-unwind object accepted')
 try:pe((baseline/'settlement.dll').read_bytes())
 except ValueError as e:need(str(e).startswith('E_COVERAGE'),str(e));controls.append(['V181 actual','missing-PE-unwind-sections',str(e)])
 else:raise ValueError('old no-unwind PE accepted')
 (out/'SUMMARY-GO.json').write_text(json.dumps({'ok':True,'scope':'finite structural machine/unwind verification only; no Windows execution or general ABI admission','results':results,'refusals':controls},indent=2)+'\n')
 print(json.dumps(results,indent=2))
