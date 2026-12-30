#!/usr/bin/env python3
"""One genuine homogeneous wire4 ET_EXEC with exact checked business object.
Reuse current independent IR verifier, original mixed scalar emitter and fixed
carrier shims, only new explicit root selector. No interpreter or libc.
"""
from __future__ import annotations
from pathlib import Path
import argparse,hashlib,json,os,re,struct,subprocess,sys
HERE=Path(__file__).resolve().parent
COMMON_SHA='fdedd0a1208af3092ecbde4d392176c39b94f8d762f2a1a5351cfd94c17f0f58'
CORE_SHA='72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8'
LINK_SHA='944ee9d0428889cecb7113aaab033edd8aeb2f7043a89e9623b1ef535f71f2f1'
STABLE_DESCRIPTOR_SHA='42c68590048a4825495215fa41c6bd541935a6403b88e70f1a67699f57d4f332'
PRODUCERS={'bind-freestanding-i386-probe/src/i386.py':'ffcccc3fc779c729c2b44d8ceef1d0eb38bed7f0937ad5858883b92a2ac0fd36','bind-freestanding-i386-probe/src/x86_64.py':'6af03c903554228d817ad7d3786aef247036f3a6e537dc4b852b426d8283f2ec','bind-machine-core-probe/src/typed32.py':'e3d8ec6bb8be68d019ad63a8c61dd63402fe4e6b70059b6bed120a97f03e078d','bind-machine-core-probe/src/x86_operands.py':'cc96121bc70eb8f06240171fa992c355c42fa83c7321d79043ac7fb8e630df65','bind-native-mixed-next/src/direct_mixed.py':'c59d7e6005f911de9f44c97945a7a5244ca5e2464238064887eea305fa7e9d81','bind-native-mixed-next/src/mixed_admission.py':'79cdfaad72f00de888b1988261c5e07437b34d3b2c6058a84f8cd70c8558c41b','bind-native-mixed-next/src/mixed_numeric.py':'2dcd4a0f0f0fd932dfc39a6d63100c157950aacfcf8cb25e2e28fc189007afa2','bind-native-scalar-next/src/abi64.py':'fffb9c49c142ecba5aa7650dc68ea01f7fd50b3931f66d9385673527aa3a9d3a','bind-native-scalar-next/src/direct_typed.py':'63236e0aabc3b3eee78b541b00a8744dd4ca941be7b64b7524567a96be000581','bind-native-scalar-next/src/typed_admission.py':'3115520015d2a3645f603b60ebb25515cb535f3cf34dd1fb7e56e0cf8d8f67bb'}
def raw(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def need(ok,msg):
 if not ok:raise ValueError(msg)
need(raw(HERE/'standard_multi_image_linker.py')==COMMON_SHA,'E_ENGINE exact verified stable union component differs')
import standard_multi_image_linker as U
canonical=U.canonical;sha=U.sha
def run_command(argv,env=None):
 q=subprocess.run(list(map(str,argv)),capture_output=True,timeout=120,env=env or {'PATH':'/usr/bin:/bin','LC_ALL':'C','LANG':'C'})
 need(q.returncode==0,'E_LINK exact compiler/tool rejected: '+(q.stderr or q.stdout).decode(errors='replace')[-1000:]);return q.stdout
class Elf:
 def __init__(self,b,ty):
  self.b=b;need(len(b)>=64 and b[:7]==b'\x7fELF\x02\x01\x01','E_LINK exact ELF64 required')
  h=struct.unpack_from('<16sHHIQQQIHHHHHH',b);need(h[1]==ty and h[2]==62 and h[11]==64 and 0<h[12]<=4096 and h[6]+64*h[12]<=len(b),'E_LINK exact ELF section bounds')
  self.entry=h[4];self.sec=[struct.unpack_from('<IIQQQQIIQQ',b,h[6]+64*i)for i in range(h[12])]
  def data(s):need(s[4]+s[5]<=len(b),'E_LINK malformed ELF section');return b[s[4]:s[4]+s[5]]
  self.data=data;strings=data(self.sec[h[13]])
  def name(t,n):end=t.find(b'\0',n);need(0<=n<=end,'E_LINK malformed symbol string');return t[n:end].decode()
  self.sections={name(strings,s[0]):i for i,s in enumerate(self.sec)}
  sy=[s for s in self.sec if s[1]==2];need(len(sy)==1 and sy[0][9]==24 and sy[0][7]>=1,'E_LINK one exact symbol table');sy=sy[0];st=data(self.sec[sy[6]]);rs=data(sy);need(len(rs)%24==0,'E_LINK malformed symbol table')
  self.symbols=[];self.by={}
  for at in range(0,len(rs),24):
   n,info,other,sh,val,size=struct.unpack_from('<IBBHQQ',rs,at);key=name(st,n);v={'name':key,'info':info,'section':sh,'value':val,'size':size};self.symbols.append(v)
   if key and info>>4 in (1,2)and sh!=0:need(key not in self.by,'E_LINK duplicate linked symbol '+key);self.by[key]=v
  self.loads=[]
  if ty==2:
   need(h[9]==56 and h[5]+h[10]*56<=len(b),'E_LINK bad load headers')
   for i in range(h[10]):
    t,fl,off,va,_,filesz,_,_=struct.unpack_from('<IIQQQQQQ',b,h[5]+i*56)
    if t==1:self.loads.append((fl,off,va,va+filesz))
 def bytes_at(self,va,n,kind):
  hit=[(fl,off+va-start)for fl,off,start,end in self.loads if start<=va and va+n<=end];need(len(hit)==1,'E_LINK expected one mapped output region');fl,off=hit[0]
  need(fl&4 and not fl&2 and bool(fl&1)==(kind=='code'),'E_LINK output code/data not readonly expected segment');need(off+n<=len(self.b),'E_LINK output segment bound');return self.b[off:off+n]
def audit_obj(obj,exe,anchors):
 o=Elf(obj,1);bases={};text=o.sections['.text']
 for a in anchors:
  need(a in o.by and a in exe.by,'E_LINK missing exact link anchor '+a);x=o.by[a];y=exe.by[a];base=y['value']-x['value'];need(x['section']not in bases or bases[x['section']]==base,'E_LINK inconsistent link anchor');bases[x['section']]=base
 need(text in bases,'E_LINK no original text anchor');data=bytearray(o.data(o.sec[text]));rel=[]
 for s in o.sec:
  if s[1]!=4:continue
  need(s[7]==text and s[9]==24,'E_LINK unexpected non-text relocation');rs=o.data(s)
  for j in range(0,len(rs),24):
   off,info,add=struct.unpack_from('<QQq',rs,j);typ=info&0xffffffff;idx=info>>32
   need(typ in (2,4)and idx<len(o.symbols) and off+4<=len(data),'E_LINK unsupported exact PC32 relocation');x=o.symbols[idx]
   if x['section']==0:need(x['name']in exe.by,'E_LINK unresolved declared relocation');target=exe.by[x['name']]['value']
   else:need(x['section']in bases,'E_LINK undeclared relocation section');target=bases[x['section']]+x['value']
   displacement=target+add-(bases[text]+off);need(-(1<<31)<=displacement<(1<<31),'E_LINK relocation range');struct.pack_into('<i',data,off,displacement);rel.append({'offset':off,'target_symbol':x['name'],'type':typ,'addend':add,'displacement':displacement})
 need(exe.bytes_at(bases[text],len(data),'code')==bytes(data),'E_LINK actual linked machine text differs after exact PC32 relocation')
 readonly={}
 for name in ('.rodata',):
  if name in o.sections:
   i=o.sections[name];d=o.data(o.sec[i])
   if d:need(i in bases and exe.bytes_at(bases[i],len(d),'data')==d,'E_LINK exact readonly input data differs');readonly[name]=hashlib.sha256(d).hexdigest()
 return {'relocations':rel,'linked_code_sha256':hashlib.sha256(data).hexdigest(),'linked_code_size':len(data),'linked_text_base':bases[text],'readonly_data_sha256':readonly}
def bytesline(b):return '.byte '+','.join(str(x)for x in b+b'\0')
def selector(roots,names):
 out=['.text','.globl _start','.type _start,@function','.p2align 4','_start:','    cmpq $3,(%rsp)','    jb .Lbad','    mov 16(%rsp),%rsi','    lea .Lflag(%rip),%rdi','    call .Lequal','    test %eax,%eax','    jz .Lbad']
 for j,f in enumerate(roots):out+=['    mov 24(%rsp),%rsi',f'    lea .Lroot{j}(%rip),%rdi','    call .Lequal','    test %eax,%eax',f'    jnz .Lchoose{j}']
 out+=['    jmp .Lbad']
 for j,f in enumerate(roots):out += [f'.Lchoose{j}:','    mov (%rsp),%rax','    sub $2,%rax','    add $16,%rsp','    mov %rax,(%rsp)',f'    jmp {names[f]}']
 out += ['.Lbad:','    mov $1,%eax','    mov $2,%edi','    lea .Lerr(%rip),%rsi','    mov $8,%edx','    syscall','    mov $60,%eax','    mov $8,%edi','    syscall','    ud2','.Lequal:','    movzbl (%rsi),%eax','    cmpb (%rdi),%al','    jne .Lnot_equal','    test %al,%al','    je .Lyes','    inc %rsi','    inc %rdi','    jmp .Lequal','.Lyes:','    mov $1,%eax','    ret','.Lnot_equal:','    xor %eax,%eax','    ret','.size _start,.-_start','.section .rodata','.globl bind_root_selector_rodata_start','bind_root_selector_rodata_start:','.Lflag:',bytesline(b'--entry'),'.Lerr:','.ascii "E_SCOPE\\n"']
 for j,f in enumerate(roots):out += [f'.Lroot{j}:',bytesline(f.encode())]
 return '\n'.join(out+['.section .note.GNU-stack,"",@progbits'])+'\n'
def run(root,req,out):
 comp=root/'bind-v41-typed-project-native/component';need(raw(comp/'stable_module_build.py')==STABLE_DESCRIPTOR_SHA,'E_ENGINE exact stable descriptor component differs');sys.path.insert(0,str(comp));import stable_module_build as S
 mixed=root/'bind-native-mixed-next/src';sys.path.insert(0,str(mixed));need(raw(mixed/'link_executable.py')==LINK_SHA,'E_ENGINE exact scalar carrier linker differs');import link_executable as L
 for f,h in PRODUCERS.items():need(raw(root/f)==h,'E_ENGINE exact original checked scalar emitter dependency differs')
 core=root/'bind-v37-flow-fix/bind-core-flow-fix';need(raw(core)==CORE_SHA,'E_ENGINE exact current source checker differs')
 need(set(req)=={'schema','source','source_sha256','revision','primary','entries'}and req['schema']=='bind-fresh-multi-entry-image-request-v1','E_INPUT exact fresh original root request')
 source=req['source'];need(sha(source)==req['source_sha256'] and set(source)=={'schema','entry','packages'}and source['schema']=='bind-bundle-v1','E_PIN exact ordinary derived source')
 primary=req['primary'];entries=req['entries'];roots=sorted(entries);rev=req['revision'];need(type(rev)is int and rev>0 and 2<=len(roots)<=32 and primary in roots and source['entry']==U.original_root(source,primary),'E_SCOPE explicit original approved exports')
 irs={};proof={}
 for j,f in enumerate(roots):
  coord=U.original_root(source,f);trp={**source,'entry':coord};e=entries[f];need(set(e)=={'transport_source_sha256','checked_ir_sha256','resolved_graph_sha256'}and e['transport_source_sha256']==sha(trp),'E_PIN exact original entry-only transport')
  p=out/f'root-{j}.json';p.write_bytes(canonical(trp));x=json.loads(run_command([core,'translate',p,'--expect-source-sha',sha(trp),'--revision',str(rev)]))
  need(x['ok']and x['independent_transport_verified'] is True and x['checked_ir_serializable']is True and x['source_sha256']==sha(trp)and x['entry']==f and x['revision']==rev and x['checked_ir_sha256']==e['checked_ir_sha256']==sha(x['ir'])and x['resolved_graph_sha256']==e['resolved_graph_sha256']and x['ir']['schema']==4,'E_PIN actual fresh independently verified wire4 root differs')
  irs[f]=x['ir'];proof[f]={'actual_translate_receipt_sha256':sha(x),'transport_source_sha256':sha(trp),'source_checked_ir_sha256':x['checked_ir_sha256'],'function_count':len(x['ir']['functions'])}
 union,ds=U.merge(S,irs,primary);need(union['schema']==4 and union['imports']==[]and len(union['functions'])<=64,'E_SCOPE exact existing mixed scalar carrier bound');h=sha(union);ip=out/'union-ir.json';ip.write_bytes(canonical(union));checks={}
 for f in roots:
  x=json.loads(run_command([core,'check-ir',ip,'--expect-ir-sha',h,'--entry',f,'--revision',str(rev)]));need(x['ok']and x['checked_ir_sha256']==h==x['checked_ir_raw_sha256']and x['entry']==f and x['independent_transport_verified'] is True and x['effect_mask']==0 and x['requires_atomic']is False and x['may_pause']is False,'E_PIN actual independent wire4 union root check differs');checks[f]=x
 business=out/'business.o';mp=out/'object-manifest.json';env={'PATH':'/usr/bin:/bin','LC_ALL':'C','LANG':'C','PYTHONPATH':str(root/'bind-freestanding-i386-probe/src')+':'+str(root/'bind-machine-core-probe/src'),'PYTHONNOUSERSITE':'1'};emit=json.loads(run_command([sys.executable,'-B','-s',mixed/'direct_mixed.py','x86_64',ip,business,mp],env));m=U.read(mp)
 need(emit.pop('ok')is True and emit==m and m['producer_sources_sha256']==PRODUCERS and m['ir_raw_sha256']==h and m['object_sha256']==raw(business),'E_PIN actual exact scalar machine object differs')
 primary_abi=L.checked_entry(ip.read_bytes(),business.read_bytes(),m);need(primary_abi['id']==primary,'E_PIN exact original primary ABI')
 fdefs={f['id']:f for f in union['functions']};abi={};names={};objects=[];anchors={};assembler=Path('/usr/bin/as').resolve();ld=Path('/usr/bin/ld').resolve();tools={str(t):raw(t)for t in (assembler,ld)}
 for j,f in enumerate(roots):
  d=fdefs[f];entry={'id':f,'symbol':m['symbols'][f]['symbol'],'ports':[{'id':x['id'],'type':L.type_name(x['type'],4)}for x in d['ports']],'returns':L.type_name(d['returns'],4),'abi':m['abi'],'schema':4};abi[f]=entry;name='bind_process_root_'+hashlib.sha256(f.encode()).hexdigest()[:24];names[f]=name
  asm=L.shim_source(entry,L.DEFAULT_FUEL).replace('_start',name);ra=name+'_rodata';ba=name+'_bss';need(asm.count('.section .rodata\n')==1 and asm.count('.bss\n')==1,'E_ENGINE exact original startup carrier template changed');asm=asm.replace('.section .rodata\n','.section .rodata\n.globl '+ra+'\n'+ra+':\n').replace('.bss\n','.bss\n.globl '+ba+'\n'+ba+':\n')
  a=out/f'root-shim-{j}.s';o=out/f'root-shim-{j}.o';a.write_text(asm);run_command([assembler,'--64','-o',o,a]);objects.append(o);anchors[o.name]=[name,ra,ba]
 a=out/'selector.s';sel=out/'selector.o';a.write_text(selector(roots,names));run_command([assembler,'--64','-o',sel,a]);exe=out/'program.elf'
 trace=run_command([ld,'--trace','-m','elf_x86_64','-static','-nostdlib','-z','noexecstack','--build-id=none','-e','_start','-o',exe,sel,*objects,business]).decode().splitlines()
 need([Path(x).resolve()for x in trace]==[x.resolve()for x in [sel,*objects,business]],'E_LINK exact actual static object input order differs')
 binary=exe.read_bytes();L.validate_executable(binary);linked=Elf(binary,2);need(linked.entry==linked.by['_start']['value'],'E_LINK actual ELF startup selector differs')
 ba=m['symbols'][primary]['symbol'];aud={'business':audit_obj(business.read_bytes(),linked,[ba]),'selector':audit_obj(sel.read_bytes(),linked,['_start','bind_root_selector_rodata_start']),'root_shims':{}}
 need(len(aud['business']['relocations'])==m['relocations'],'E_LINK original direct call relocation count differs')
 for o in objects:aud['root_shims'][o.name]=audit_obj(o.read_bytes(),linked,anchors[o.name])
 for f,sym in m['symbols'].items():
  v=linked.by[sym['symbol']];need(v['value']==aud['business']['linked_text_base']+sym['offset']and v['size']==sym['size'],'E_LINK exact emitted stable function identity/size differs')
 need(all(raw(p)==v for p,v in tools.items())and all(raw(root/f)==h0 for f,h0 in PRODUCERS.items())and raw(core)==CORE_SHA and raw(ip)==h and raw(business)==m['object_sha256'],'E_PIN verified compiler/object/ABI inputs changed')
 receipt={'ok':True,'schema':'bind-single-verified-multi-entry-image-build-v1','wire_schema':4,'primary_transport_sha256':sha(source),'primary':primary,'roots':roots,'roots_sha256':sha(roots),'original_root_source_proofs':proof,'union_ir_sha256':h,'union_check_receipts':checks,'union_stable_descriptor_sha256':ds,'core_sha256':CORE_SHA,'actual_link_input_trace':trace,'linked_image_audit':aud,'function_count':len(union['functions']),'native_image_sha256':raw(exe),'single_linked_image':True,'no_interpreted_native_fallback':True,'native_scalar_abi_by_root':abi,'native_scalar_fuel':L.DEFAULT_FUEL,'step_equality_available':False,'emitted_machine_object':m,'toolchain_sha256':tools,'original_carrier_linker_sha256':LINK_SHA,'native_entry_cli':'--entry qualified-root positional-checked-scalar-argv','native_unknown_entry_status':8,'native_unknown_entry_stderr':'E_SCOPE\n'}
 (out/'receipt.json').write_bytes(canonical(receipt));return receipt
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--request',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 try:a.output.mkdir();x=run(a.root.resolve(),U.read(a.request),a.output.resolve());print(json.dumps(x,sort_keys=True,separators=(',',':')))
 except Exception as e:print(json.dumps({'ok':False,'code':'E_MULTI_IMAGE_WIRE4_LINK','error':str(e)}));sys.exit(1)
