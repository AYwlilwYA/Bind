"""Strict detached LLVM scalar-call DAG ELF64 ET_REL verifier; no linking or execution."""
import struct,sys,pathlib,json,hashlib,re
def need(x,m):
 if not x:raise ValueError(m)
def verify(b,root_symbol):
 need(type(b)is bytes and 64<=len(b)<=1024*1024 and b[:16]==b'\x7fELF\x02\x01\x01'+bytes(9),'ELF64 little-endian System V')
 typ,mach,version,entry,phoff,off,flags,ehsize,phsize,phnum,shsize,n,names=struct.unpack_from('<HHIQQQIHHHHHH',b,16)
 need((typ,mach,version,entry,phoff,flags,ehsize,phsize,phnum,shsize)==(1,62,1,0,0,0,64,0,0,64) and 5<=n<=8 and 0<names<n and off+64*n==len(b),'strict AMD64 relocatable header')
 rows=[struct.unpack_from('<IIQQQQIIQQ',b,off+64*i)for i in range(n)]
 need(rows[0]==(0,)*10,'zero null section')
 def data(i):r=rows[i];need(64<=r[4]<=off and r[4]+r[5]<=off,'bounded section data');return b[r[4]:r[4]+r[5]]
 spans=[]
 for i,r in enumerate(rows[1:],1):
  need(r[3]==0 and r[8]>0 and r[8]&(r[8]-1)==0 and r[4]%r[8]==0,'section alignment/address')
  data(i)
  if r[5]:spans.append((r[4],r[4]+r[5]))
 spans.sort();need(all(a[1]<=z[0]for a,z in zip(spans,spans[1:])),'nonoverlapping sections')
 def string(buf,i):
  need(0<=i<len(buf) and buf.find(b'\0',i)>=i,'bounded string');return buf[i:buf.index(b'\0',i)].decode('ascii')
 stn=data(names);by={string(stn,r[0]):i for i,r in enumerate(rows)}
 need(len(by)==n and set(by)<= {'','.strtab','.shstrtab','.text','.note.GNU-stack','.symtab','.eh_frame','.rela.eh_frame','.rela.text'} and {'.text','.note.GNU-stack','.symtab','.strtab',''}<=set(by),'exact allowed sections')
 for nm in ('.strtab','.shstrtab'):
  if nm in by:need(rows[by[nm]][1:3]==(3,0),'string table type')
 t=by['.text'];tx=data(t);need(rows[t][1:3]==(1,6) and len(tx)>0,'executable text')
 g=by['.note.GNU-stack'];need(rows[g][1:3]==(1,0)and not data(g),'nonexecutable stack')
 sym=by['.symtab'];sr=rows[sym];need(sr[1:3]==(2,0)and sr[6]==by['.strtab'] and sr[9]==24 and sr[5]%24==0 and 2<=sr[5]//24<=32,'bounded symtab')
 sb=data(sym);strings=data(sr[6]);need(sb[:24]==bytes(24),'null symbol')
 sy=[];func=[];root=[]
 for i,(name,info,other,idx,val,size)in enumerate(struct.iter_unpack('<IBBHQQ',sb)):
  label=string(strings,name);sy.append((label,info,idx,val,size));bind=info>>4;kind=info&15
  if not i:continue
  need(other==0 and idx!=0 and (i<sr[7])==(bind==0),'no undefined or noncanonical binding')
  if kind==2:
   need(idx==t and 0<size<=len(tx)and val+size<=len(tx),'function inside text')
   if bind==1:need(label==root_symbol,'only one global user function');root.append(label)
   else:need(bind==0 and re.fullmatch(r'closed_[0-7](?:\.[A-Za-z0-9_]+)*',label)is not None,'only private closed function symbols')
   func.append((label,val,size))
  elif kind==3:need(bind==0 and idx==t and val==size==0,'local text section symbol only')
  elif kind==4:need(bind==0 and idx==0xfff1 and val==size==0,'local source file symbol only')
  else:raise ValueError('unexpected symbol '+label)
 need(root==[root_symbol] and 1<=len(func)<=6,'one root and only bounded private functions')
 intervals=sorted((v,v+s)for _,v,s in func);need(all(a[1]<=z[0]for a,z in zip(intervals,intervals[1:])),'nonoverlapping function ranges')
 starts={v for _,v,_ in func}
 reloc=[];seen=set()
 for relname in ('.rela.text','.rela.eh_frame'):
  if relname not in by:continue
  target=relname[5:];need(target in by,'relocation target exists');j=by[relname];rr=rows[j]
  need(rr[1]==4 and rr[2]in (0,64) and rr[6]==sym and rr[7]==by[target] and rr[9]==24 and rr[5]%24==0 and rr[5]//24<=32,'bounded RELA only')
  for pos,no,add in struct.iter_unpack('<QQq',data(j)):
   si,kind=no>>32,no&0xffffffff
   need(0<si<len(sy) and pos+4<=len(data(by[target])) and (target,pos)not in seen,'exact relocation location');seen.add((target,pos))
   label,info,idx,val,size=sy[si]
   need(info>>4==0 and info&15 in (2,3) and idx==t,'only local defined text relocation')
   if target=='.text':
    need(kind in (2,4) and pos>=1 and tx[pos-1] in (0xe8,0xe9) and val+add+4 in starts and any(v<=pos-1 and pos+4<=v+s for _,v,s in func),'direct local rel32 call/branch only')
   else:need(kind==2 and val+add in starts,'unwind PC32 to local function start')
   reloc.append({'target':target,'offset':pos,'symbol':label,'type':kind,'addend':add})
 if '.eh_frame'in by:need(rows[by['.eh_frame']][1:3] in ((1,2),(0x70000001,2)),'read-only unwind section')
 return {'object_sha256':hashlib.sha256(b).hexdigest(),'text_bytes':len(tx),'root':root_symbol,'functions':[{'name':k,'offset':v,'bytes':s}for k,v,s in func],'relocations':reloc,'no_undefined':True,'nonexecutable_stack':True,'scope':'exact scalar call DAG ELF subset; static only'}
if __name__=='__main__':
 need(len(sys.argv)==3,'object and exact root');print(json.dumps(verify(pathlib.Path(sys.argv[1]).read_bytes(),sys.argv[2]),sort_keys=True,separators=(',',':')))
