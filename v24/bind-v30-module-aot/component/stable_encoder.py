"""V34 exact frozen region encoder with restricted real PC-relative index loads."""
import struct
from module_build import need,sha

def region_symbol(id):return 'bind_stable_region_'+sha(id)
def index_symbol(id):return 'bind_stable_index_'+sha(id)

def emit_relocated(rc,p,f,gates,symbolic):
    # Copied from the exact prior encode loop (no new opcode semantics).
    old=rc.old;Code=rc.Code;u32=rc.u32;WIDTH_OPS=rc.WIDTH_OPS;ASYNC_OPS=rc.ASYNC_OPS;ATOMIC_OPS=rc.ATOMIC_OPS;ASYNC_PRIMS=rc.ASYNC_PRIMS
    c=Code();v5=p['schema']==5;async_=old.scheduler_ir(p);resources=old.resource_ir(p);index_relocs=[]
    def gate(name,*args):
        c.out('4c89e7') # mov rdi,r12 (Region*)
        for index,value in enumerate(args):
            if name=='call' and index==0 and symbolic:
                # mov esi,DWORD PTR [rip+disp32], exactly the same zero
                # extension as immediate mov esi,imm32, no flag effects.
                need(type(value)is int and 0<=value<len(p['functions']),'E_PIN','invalid exact checked index')
                c.out('8b35');index_relocs.append((len(c.b),index_symbol(p['functions'][value]['id']),2));c.out(bytes(4))
            else:c.out(('be','ba')[index],u32(value)) # frozen gate operands
        c.call(gates.index(name))
    index=f['index'];L=lambda pc:f'f{index}:{pc}'
    c.label(L('entry'))
    # SysV rsp aligned before C call; preserve r12 across gates.
    c.out('4154','4989fc')
    gate('pc')
    for i in f['code']:
        c.out('4881f8',u32(i['pc']));c.cond('84',L(i['pc']))
    c.jmp(L('invalid'))
    def success_to_next(name,*args):
        gate(name,*args);c.out('85c0');c.cond('85',L('exit'))
    for i in f['code']:
        pc=i['pc'];a=i['a'];b=i['b'];op=i['op'];c.label(L(pc))
        gate('tick',pc);c.out('85c0');c.cond('84',L('exit'))
        if op in ('const','const_int'):success_to_next('constant',pc)
        elif op in WIDTH_OPS:
            # Actual exact type/operator/policy live in the prepared
            # Program. Machine control emits only static site PC.
            success_to_next('integer_site',pc)
        elif op=='list':success_to_next('list',pc)
        elif op=='record':success_to_next('record',pc)
        elif op in ('load','bind','unbind'):success_to_next(op,a)
        elif op in ('dup','pop'):success_to_next(op)
        elif op=='prim':
            if v5 or resources or (async_ and i['primitive'] in ASYNC_PRIMS):
                # 0 continue; 1 exception/2 real Scheduler pause both
                # return immediately to the common activation driver.
                success_to_next('primitive_site',pc)
            else:success_to_next('primitive',a,b)
        elif op in ASYNC_OPS|ATOMIC_OPS:
            # Actual typed prepared site will suspend the current frame;
            # no locally fabricated result, event or child activation.
            gate(op+'_site',pc);c.jmp(L('exit'));continue
        elif op=='variant':success_to_next('variant_site',pc)
        elif op=='match':
            gate('match_site',pc)
            # UINT32_MAX is a caught-terminal-exception sentinel,
            # never a checked target. A real match already set f.pc
            # and bound the actual payload in the common kernel.
            c.out('83f8ff');c.cond('84',L('exit'))
            for arm in i['arms']:
                target=arm['target_pc'];c.out('3d',u32(target));c.cond('84',L(target))
            gate('invalid_match');c.jmp(L('exit'));continue
        elif op=='jump':
            success_to_next('jump',a);c.jmp(L(a));continue
        elif op=='jump_false':
            gate('condition');c.out('83f802');c.cond('83',L('exit')) # >=2 = caught failure
            c.out('85c0');c.cond('85',L(pc+1))
            success_to_next('jump',a);c.jmp(L(a));continue
        elif op=='closure':
            success_to_next('closure',a,pc)
        elif op=='invoke':
            gate('invoke',pc);c.jmp(L('exit'));continue
        elif op in ('call','foreign_call'):
            gate(('resource_foreign_site' if resources else 'foreign') if op=='foreign_call' else 'call',a,pc)
            c.jmp(L('exit'));continue # actual activation/pause boundary
        elif op=='end':
            gate('end',a);c.jmp(L('exit'));continue
        else:raise AssertionError(op)
    # Verifier allows one-past dead jumps. A reachable invalid state
    # fails, not success/fallback.
    c.label(L(len(f['code'])));c.label(L('invalid'));gate('invalid')
    c.label(L('exit'));c.out('415c','c3')
    return c.finish(),tuple(c.reloc),tuple(index_relocs)


def elf_part(text,defs,relocs,ro=b'',rodefs=()):
    """ELF64 ET_REL, same AMD64 PLT32 gate relocation as frozen emitter.
    A module contains only region code, undefined fixed gates and a GNU-stack
    note. The single dispatcher object holds complete checked Program and
    relocations to global region symbols; no duplicate Program authority.
    """
    strings=bytearray(b'\0');symbols=bytearray(24);indices={}
    def sym(name,typ,section,at,size):
        need(name not in indices,'E_PIN','duplicate object symbol')
        offset=len(strings);strings.extend(name.encode()+b'\0')
        symbols.extend(struct.pack('<IBBHQQ',offset,0x10|typ,0,section,at,size))
        indices[name]=len(symbols)//24-1
    for n,at,size in defs:sym(n,2,1,at,size)
    for n,at,size in rodefs:sym(n,1,2,at,size)
    undefined={}
    for _,n,k in relocs:
        need(k in (2,4),'E_PIN','only PC32 or PLT32 relocation')
        need(n not in undefined or undefined[n]==k,'E_PIN','symbol relocation kind mismatch')
        undefined[n]=k
    for n,k in sorted(undefined.items()):sym(n,2 if k==4 else 1,0,0,0)
    text=bytearray(text)
    need(all(type(at)is int and 0<=at<=len(text)-4 for at,_,_ in relocs) and len({at for at,_,_ in relocs})==len(relocs),'E_PIN','invalid object relocations')
    for at,_,_ in relocs:text[at:at+4]=bytes(4)
    rel=b''.join(struct.pack('<QQq',at,(indices[n]<<32)|k,-4) for at,n,k in relocs)
    names=b'\0.text\0.rodata\0.rela.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0'
    sections=[('',0,0,b'',0,0,0,0),('.text',1,6,text,0,0,16,0),
      ('.rodata',1,2,ro,0,0,16,0),('.rela.text',4,0,rel,4,1,8,24),
      ('.symtab',2,0,symbols,5,1,8,24),('.strtab',3,0,strings,0,0,1,0),
      ('.shstrtab',3,0,names,0,0,1,0),('.note.GNU-stack',1,0,b'',0,0,1,0)]
    align=lambda n,a:(n+a-1)//a*a
    body=bytearray(64);headers=[]
    for name,typ,flags,data,li,info,al,ent in sections:
        if not typ:headers.append(bytes(64));continue
        at=align(len(body),al);body.extend(bytes(at-len(body)));body.extend(data)
        headers.append(struct.pack('<IIQQQQIIQQ',names.index(name.encode()+b'\0'),typ,flags,0,at,len(data),li,info,al,ent))
    shoff=align(len(body),8);body.extend(bytes(shoff-len(body)));body.extend(b''.join(headers))
    ident=b'\x7fELF'+bytes([2,1,1,0])+bytes(8)
    body[:64]=struct.pack('<16sHHIQQQIHHHHHH',ident,1,62,1,0,0,shoff,0,64,0,0,64,len(sections),6)
    return bytes(body)

