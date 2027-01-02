"""Read-only proof locator for one exact upstream Linux 0.12 fcntl object/SSA capture.

No source/SSA/ELF copied or executed. This is not a C translator or lifetime proof.
"""
import collections,hashlib,json,pathlib,re,subprocess,sys
P=pathlib.Path
PINS={
 'fs/fcntl.c':'9b0b854ec67f45dda5aa36cb8d4fcb6a01d3a08708930d2b951cdc3da204b693',
 'include/linux/sched.h':'46aaa3f65541605c83be47bfcc0b5e3cd238e0c2db7b7fb7289c3f3fcb2169c6',
 'include/linux/fs.h':'38d47469b4eaecbeda411d0e4c7a942d1c88f778d152eb1be2850b41dd5b4e6d',
 'ssa':'c30a65f422115831ba03457ac425bd98385246234364b5eb793781caf5b4e8d1',
 'object':'1e833c9806537726fbc063acb58cb6120793b9da0b77209158272f4cd1ec2e13'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def read(p,kind):
 need(p.is_file()and not p.is_symlink()and p.stat().st_size<=128*1024,'regular bounded evidence required: '+kind)
 b=p.read_bytes();need(hashlib.sha256(b).hexdigest()==PINS[kind],'exact original evidence SHA differs: '+kind);return b
def run(*argv):
 q=subprocess.run(argv,capture_output=True,timeout=10);need(q.returncode==0 and not q.stderr,'read-only object inspection failed');return q.stdout.decode()
def section(s,start,end):
 need(s.count(start)==1,'one exact source section required');a=s.split(start,1)[1];return a.split(end,1)[0]if end in a else a
def inspect(root,ssap,obj):
 src,sh,fh=[read(root/n,n).decode()for n in tuple(PINS)[:3]];ss=read(ssap,'ssa').decode();read(obj,'object')
 need(re.search(r'\bstatic int dupfd\(unsigned int fd, unsigned int arg\)',src)and re.search(r'\bint sys_dup\(unsigned int fildes\)',src),'actual closed source signatures')
 task=section(sh,'struct task_struct {','};');file=section(fh,'struct file {','};')
 cap=int(re.search(r'^#define\s+NR_OPEN\s+(\d+)\b',fh,re.M).group(1));need(cap==20,'actual original capacity')
 need(re.search(r'unsigned long\s+close_on_exec\s*;',task)and re.search(r'struct file\s*\*\s*filp\[NR_OPEN\]\s*;',task),'actual task members')
 need(re.search(r'unsigned short\s+f_count\s*;',file)and re.search(r'extern struct task_struct\s*\*\s*current\s*;',sh),'actual global and file member declarations')
 ms=list(re.finditer(r'^;; Function (\w+) \(',ss,re.M));funcs={m.group(1):ss[m.end():n.start()if n else len(ss)]for m,n in zip(ms,ms[1:]+[None])}
 need(set(funcs)=={'dupfd','sys_dup2','sys_dup','sys_fcntl'},'exact captured original functions')
 d=funcs['dupfd'];u=funcs['sys_dup']
 need(re.findall(r'gimple_call <(\w+),',u)==['dupfd']and not re.findall(r'gimple_call <(\w+),',d),'actual reachable call closure')
 need(re.search(r'gimple_call <dupfd, (\w+), fildes_2\(D\), 0>',u),'actual call uses constant start zero')
 blocks={}
 bs=list(re.finditer(r'^  <bb (\d+)> :',d,re.M))
 for b,n in zip(bs,bs[1:]+[None]):
  blocks[int(b.group(1))]=d[b.end():n.start()if n else len(d)]
 need(set(blocks)==set(range(2,16)),'captured CFG block set')
 edges={str(k):[int(i)for i in re.findall(r'goto <bb (\d+)>',v)]for k,v in blocks.items()}
 implicit=[k for k,v in blocks.items()if not edges[str(k)]and 'gimple_return'not in v];need(implicit==[14],'exact natural fallthrough');edges['14']=[15]
 need(edges['11']==[8,12] and edges['9']==[11] and edges['8']==[9,10] and edges['2']==[4,3] and edges['3']==[4,5] and edges['5']==[6,7] and edges['12']==[13,14] and edges['13']==[15] and edges['14']==[15],'actual guard traversal and cycle edges')
 cond={str(b):re.findall(r'gimple_cond <(\w+), ([^,]+), ([^,]+),',v)for b,v in blocks.items()if 'gimple_cond' in v}
 need(cond=={'2':[('gt_expr','fd_22(D)','19')],'3':[('eq_expr','_2','0B')],'5':[('gt_expr','arg_24(D)','19')],'8':[('ne_expr','_4','0B')],'11':[('le_expr','arg_19','19')],'12':[('gt_expr','arg_19','19')]},'actual null/bounds/control conditions')
 loop_inc=re.findall(r'gimple_assign <([^>]+)>',blocks[9]);loop_phi=re.findall(r'gimple_phi <([^>]+)>',blocks[11]);need([q.split(', ')for q in loop_inc]==[['plus_expr','arg_25','arg_19','1','NULL']]and [q.split(', ')for q in loop_phi]==[['arg_19','arg_24(D)(7)','arg_25(9)']],'actual bounded index update')
 ops=collections.Counter(re.findall(r'gimple_assign <(\w+),',d));need(ops['var_decl']==6 and ops['array_ref']==4 and ops['component_ref']==2,'actual memory access shape')
 # Verify the exact dataflow connection, including reloaded nullable pointer and alias provenance.
 p=blocks[14]
 rows=[tuple(x.strip()for x in m.split(','))for m in re.findall(r'gimple_assign <([^>]+)>',p.replace('->','@'))]
 kinds=('var_decl','component_ref','lshift_expr','bit_not_expr','nop_expr','var_decl','bit_and_expr','ssa_name','var_decl','var_decl','array_ref','ssa_name','array_ref','component_ref','ssa_name','plus_expr','ssa_name','nop_expr')
 need(len(rows)==len(kinds)and all(len(r)==5 and r[0]==k for r,k in zip(rows,kinds)),'actual ordered state operation shapes')
 def dst(i):return rows[i][1]
 def arg(i):return rows[i][2]
 def arg2(i):return rows[i][3]
 def member(base,name):return base+'@'+name
 def index(base,key):return member(base,'filp['+key+']')
 need(all(arg(i)=='current'for i in (0,5,8,9))and arg(1)==member(dst(0),'close_on_exec')and arg(2)=='1'and arg2(2)=='arg_19'and arg(3)==dst(2)and arg(4)==dst(3)and arg(6)==dst(1)and arg2(6)==dst(4)and dst(7)==member(dst(5),'close_on_exec')and arg(7)==dst(6),'actual 32-bit mask dataflow')
 need(arg(10)==index(dst(8),'fd_22(D)')and dst(11)==index(dst(9),'arg_19')and arg(11)==dst(10)and arg(12)==dst(11),'actual pointer copy and same-slot reload dataflow')
 need(arg(13)==member(dst(12),'f_count')and arg(14)==dst(13)and arg(15)==dst(14)and arg2(15)=='1'and dst(16)==arg(13)and arg(16)==dst(15)and arg(17)=='arg_19','actual unsigned 16-bit member increment and return dataflow')
 need(all(re.search(r'short unsigned int '+v+r';',d)for v in ('_16','_17','_18'))and re.search(r'long unsigned int _6;',d),'actual SSA typed widths')
 errs={str(b):int(re.search(r'gimple_assign <integer_cst, \w+, (-\d+),',blocks[b]).group(1))for b in (4,6,13)}
 need(errs=={'4':-9,'6':-22,'13':-24}and [q.split(', ')for q in re.findall(r'gimple_phi <([^>]+)>',blocks[15])]==[['_20','_32(4)','_31(6)','_30(13)','_29(14)']]and re.findall(r'gimple_return <([^>]+)>',blocks[15])==['_20'],'actual merged normal/error return')
 hdr=run('/usr/bin/readelf','-h',str(obj));need(re.search(r'Class:\s+ELF32',hdr)and re.search(r'Machine:\s+Intel 80386',hdr),'actual ELF target')
 rel=run('/usr/bin/readelf','-r',str(obj));sy=run('/usr/bin/readelf','-s',str(obj));dis=run('/usr/bin/objdump','-dr','-Mintel',str(obj))
 rd=section(rel,"Relocation section '.rel.text.dupfd'","Relocation section '.rel.text.sys_dup2'")
 ru=section(rel,"Relocation section '.rel.text.sys_dup'","Relocation section '.rel.text.sys_fcntl'")
 need(re.findall(r'R_386_32\s+\w+\s+(\w+)',rd)==['current']*6 and re.findall(r'R_386_PC32\s+\w+\s+([^\s]+)',ru)==['.text.dupfd'],'actual object closure relocations')
 need(re.search(r'\b217\s+FUNC\s+LOCAL\s+DEFAULT\s+\d+\s+dupfd\b',sy)and re.search(r'\b18\s+FUNC\s+GLOBAL\s+DEFAULT\s+\d+\s+sys_dup\b',sy),'actual ELF local and public root symbols')
 m=section(dis,'Disassembly of section .text.dupfd:','Disassembly of section .text.sys_dup2:')
 bases=[int(x,16)for x in re.findall(r'add\s+e(?:dx|cx),0x([0-9a-f]+)',m)]
 slots=re.findall(r'DWORD PTR \[e(?:ax|dx)\+e(?:dx|cx)\*4\+0x([0-9a-f]+)\]',m)
 need(bases==[0xd0]*5+[1] and slots==['8']*5,'actual filp scaled addresses')
 off=4*bases[0]+int(slots[0],16)
 co=[int(x,16)for x in re.findall(r'DWORD PTR \[eax\+0x([0-9a-f]+)\]',m)]
 need(co==[0x344,0x344]and re.search(r'movzx\s+edx,WORD PTR \[eax\+0x4\]',m)and re.search(r'mov\s+WORD PTR \[eax\+0x4\],dx',m),'actual 32-bit RMW and 16-bit member load/store')
 need(re.search(r'add\s+edx,0x1',m),'actual native increment')
 return {'source_evidence_sha256':PINS,'actual_target':'i386 ELF32 relocatable','actual_closed_call_graph':{'sys_dup':['dupfd'],'dupfd':[]},'external_state_symbol':'current','current_relocations':6,'local_symbol_bytes':217,'entry_symbol_bytes':18,'cfg_edges':edges,'implicit_fallthrough':[14,15],'conditions':{str(k):{'kind':cond[str(k)][0][0]}for k in map(int,cond)},'guard_facts':{'capacity':cap,'invalid_fd_or_null':errs['4'],'invalid_start':errs['6'],'no_free_slot':errs['13'],'loop_increment':1,'max_iterations_given_stable_state':cap,'successful_return':'selected index','index_lt_20_before_read_and_shift':True},'actual_layout':{'filp':{'byte_offset':off,'count':cap,'element_bytes':4,'pointer_nullable':True},'close_on_exec':{'byte_offset':co[0],'bits':32,'reads':1,'writes':1},'f_count':{'byte_offset':4,'bits':16,'unsigned':True,'reads':1,'writes':1}},'actual_selected_memory_shape':{'current_global_loads':6,'filp_index_reads':4,'filp_index_writes':1,'selected_file_alias_copy_and_reload':True,'f_count_increment':1,'source_order':['mask RMW','pointer slot copy','same slot pointer reload','u16 count RMW'],'ssa_assignment_kinds':dict(ops)},'not_proven':['current unchanged between reloads','nonnull/liveness of borrowed file after alias copy','actual task/file object ownership and bounds beyond fixed fields','scheduler/interrupt/atomic synchronization','complete executable linkage or runtime','ordinary Bind graph semantics or translation'],'needs':['explicit GNU89 ILP32 source target admission','extern global state capability and exact i386 aggregate pointer layout','nullable pointer array reads and writes with stable object identities','cross-object alias/lifetime and global-state effects','u16 field arithmetic/conversion semantics and checked signed-shift domain','actual i386 execution and source/IR comparison'],'formal_binding_created':False}
if __name__=='__main__':
 try:
  need(len(sys.argv)==4,'usage: inspect_linux_dupfd.py SOURCE_ROOT ACTUAL_SSA ACTUAL_ELF_OBJECT')
  print(json.dumps(inspect(*map(P,sys.argv[1:])),sort_keys=True))
 except Exception as e:
  print(json.dumps({'ok':False,'scope':'exact read-only Linux evidence inspection; no translation','error':str(e)},sort_keys=True));sys.exit(1)
