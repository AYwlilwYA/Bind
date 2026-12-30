#!/usr/bin/env python3
"""Exact concrete closed Float AMD64 managed region emitter.
Source-only candidate. Uses actual independent C check-ir before emitting;
not an alternate type checker or a general raw native authority.
"""
import hashlib,importlib.util,json,struct,subprocess,tempfile
from pathlib import Path
MAX_IR_BYTES=1024*1024
MAX_FUNCTIONS=64
MAX_OPS=4096
CORE_SHA='e264308532870509c1dca45812665499ff6454ca5164017105428b3ddef65a5d'
ENCODER_SHA='ffcccc3fc779c729c2b44d8ceef1d0eb38bed7f0937ad5858883b92a2ac0fd36'
GATES=('pc','invalid','tick','load','bind','unbind','dup','pop','jump','condition','call','end',
       'constant','list','record','primitive_site','float_site','closed_closure','closed_invoke')
FLOAT_OPS={'const_float','float_binary','float_unary','float_compare','cast_numeric'}
WIDTH_OPS={'const_int','int_binary','bit_binary','bit_unary','shift','int_compare','cast_int'}
OPS={'const','load','bind','unbind','list','record','dup','pop','prim','jump','jump_false','call','closure','invoke','end'}|FLOAT_OPS|WIDTH_OPS
PRIMS={'add','sub','mul','div','mod','eq','ne','lt','le','gt','ge','and','or','not','get','len','append','slice'}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def require(b,m):
    if not b:raise ValueError(m)
def _tools(root):
    path=Path(root)/'bind-freestanding-i386-probe/src/i386.py'
    require(path.is_file() and sha(path.read_bytes())==ENCODER_SHA,'exact existing low-level encoder required')
    spec=importlib.util.spec_from_file_location('_exact_closed_float_i386_encoder',path)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    global Code,align,u32
    Code,align,u32=mod.Code,mod.align,mod.u32
def _scope(p):
    require(set(p)=={'schema','source_schema','functions','imports','constraints','atomic_regions','entry'} and p['schema']==5 and p['source_schema']==1 and
            p['imports']==p['constraints']==p['atomic_regions']==[],'exact independently checked concrete closed Float schema5 only')
    fs=p['functions'];require(0<len(fs)<=MAX_FUNCTIONS and sum(len(x['code'])for x in fs)<=MAX_OPS,'closed native bounds')
    require(fs[p['entry']]['effect_mask']==129,'exact closed native root effects')
    width=False;floating=False
    work=[]
    for f in fs:
        vs=frozenset(f['type_params'])
        higher=bool(vs) and f['effect_mask']==128
        require(len(vs)==len(f['type_params']) and (not vs or (f['index']!=p['entry'] and f['effect_mask'] in (0,128))),'generic closed helper only')
        require(f['exits']==['value'] and not f['requires_atomic'] and not f['effect_mask']&~129,'concrete closure function scope')
        work.extend((t,vs,higher) for t in [f['returns'],*[p['type']for p in f['ports']]])
        for i in f['code']:
            op=i['op'];require(not vs or (op in ('load','invoke','end') if higher else op not in ('call','closure','invoke')),'generic helper exact scope');require(op in OPS,'unsupported closed native gate '+op)
            if op=='prim':require(i['primitive']in PRIMS and 'attempt'not in i,'closed native primitive scope')
            if op in WIDTH_OPS:width=True
            if op in FLOAT_OPS:floating=True
            if op=='cast_numeric':work.append((i['to'],vs,higher))
    while work:
        t,vs,higher=work.pop()
        if isinstance(t,str):
            require(t in ('i64','bool','text','unit') or t in vs,'concrete native type')
        elif isinstance(t,dict)and set(t)=={'kind','bits'}and t['kind']=='float'and t['bits']in (32,64):floating=True
        elif isinstance(t,dict)and set(t)=={'kind','bits','signed'}and t['kind']=='int'and t['bits']in(8,16,32,64):
            width|=not(t['bits']==64 and t['signed'])
        elif isinstance(t,dict)and set(t)=={'list'}:work.append((t['list'],vs,False))
        elif isinstance(t,dict)and set(t)=={'record'}:work.extend((v,vs,False) for v in t['record'].values())
        elif isinstance(t,dict)and set(t)=={'closure'}and set(t['closure'])=={'params','returns'}:
            require(not vs or higher,'generic callable signature unsupported');work.extend((v,vs,False) for v in t['closure']['params'].values());work.append((t['closure']['returns'],vs,False))
        else:raise ValueError('unsupported closed Float native concrete type')
    require(floating,'actual Float required')
    return width

def _encode(p,gates):
    c=Code();entries=[]
    # One entry dispatch by exact dense DefID from fixed C++ adapter.
    for f in p['functions']:
        c.out('4881fe',u32(f['index']));c.cond('84',f"f{f['index']}:entry")
    # Unknown dense target never becomes interpreted dispatch.
    c.out('4154','4989fc','4c89e7');c.call(gates.index('invalid'));c.out('415c','c3')
    dispatch_size=len(c.b)
    def gate(name,*args):
        c.out('4c89e7') # mov rdi,r12 (Region*)
        for index,value in enumerate(args):
            c.out(('be','ba')[index],u32(value)) # esi,edx static operands
        c.call(gates.index(name))
    for f in p['functions']:
        index=f['index'];L=lambda pc:f'f{index}:{pc}'
        while len(c.b)%16:c.out('90')
        start=len(c.b);c.label(L('entry'))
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
            if op in ('const','const_int','const_float'):success_to_next('constant',pc)
            elif op in FLOAT_OPS:success_to_next('float_site',pc)
            elif op in WIDTH_OPS:
                # Actual exact type/operator/policy live in the prepared
                # Program. Machine control emits only static site PC.
                success_to_next('integer_site',pc)
            elif op=='list':success_to_next('list',pc)
            elif op=='record':success_to_next('record',pc)
            elif op in ('load','bind','unbind'):success_to_next(op,a)
            elif op in ('dup','pop'):success_to_next(op)
            elif op=='prim':success_to_next('primitive_site',pc)
            elif op=='jump':
                success_to_next('jump',a);c.jmp(L(a));continue
            elif op=='jump_false':
                gate('condition');c.out('83f802');c.cond('83',L('exit')) # >=2 = caught failure
                c.out('85c0');c.cond('85',L(pc+1))
                success_to_next('jump',a);c.jmp(L(a));continue
            elif op=='closure':
                success_to_next('closed_closure',pc)
            elif op=='invoke':
                gate('closed_invoke',pc);c.jmp(L('exit'));continue
            elif op=='call':
                gate('call',a,pc)
                c.jmp(L('exit'));continue # actual activation/pause boundary
            elif op=='end':
                gate('end',a);c.jmp(L('exit'));continue
            else:raise AssertionError(op)
        # Verifier allows one-past dead jumps. A reachable invalid state
        # fails, not success/fallback.
        c.label(L(len(f['code'])));c.label(L('invalid'));gate('invalid')
        c.label(L('exit'));c.out('415c','c3')
        entries.append((f'bind_host_region_{index}',start,len(c.b)-start))
    return c.finish(),[('bind_host_dispatch',0,dispatch_size)]+entries,c.reloc

def _elf(text,entries,relocs,raw,ir_sha,gates,width):
    """Minimal extension of existing x86_64.elf: undefined fixed gate
    symbols and readonly embedded checked IR/hash data. No raw pointers."""
    strings=bytearray(b'\0');symbols=bytearray(24)
    def symbol(name,typ,section,at,size):
        offset=len(strings);strings.extend(name.encode()+b'\0')
        symbols.extend(struct.pack('<IBBHQQ',offset,0x10|typ,0,section,at,size))
        return len(symbols)//24-1
    for name,start,size in entries:symbol(name,2,1,start,size)
    ro=raw+b'\0'+ir_sha.encode()+b'\0'
    symbol('bind_host_ir',1,2,0,len(raw)+1)
    symbol('bind_host_ir_sha256',1,2,len(raw)+1,len(ir_sha)+1)
    # Explicit same checked Program identity for all required gate families.
    markers=['bind_host_large_typed_plan_ir_sha256','bind_host_float_plan_ir_sha256','bind_host_closed_float_plan_ir_sha256']
    if width:markers.append('bind_host_width_plan_ir_sha256')
    for name in markers:
        at=len(ro);ro+=ir_sha.encode()+b'\0'
        symbol(name,1,2,at,65)
    gate_indices=[symbol('bind_host_'+g,2,0,0,0)for g in gates]
    text=bytearray(text)
    for at,_ in relocs:text[at:at+4]=bytes(4)
    rel=b''.join(struct.pack('<QQq',at,(gate_indices[idx]<<32)|4,-4) for at,idx in relocs) # PLT32
    names=b'\0.text\0.rodata\0.rela.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0'
    sections=[('',0,0,b'',0,0,0,0),('.text',1,6,text,0,0,16,0),
      ('.rodata',1,2,ro,0,0,16,0),('.rela.text',4,0,rel,4,1,8,24),
      ('.symtab',2,0,symbols,5,1,8,24),('.strtab',3,0,strings,0,0,1,0),
      ('.shstrtab',3,0,names,0,0,1,0),('.note.GNU-stack',1,0,b'',0,0,1,0)]
    body=bytearray(64);headers=[]
    for name,typ,flags,data,link,info,al,ent in sections:
        if not typ:headers.append(bytes(64));continue
        at=align(len(body),al);body.extend(bytes(at-len(body)));body.extend(data)
        headers.append(struct.pack('<IIQQQQIIQQ',names.index(name.encode()+b'\0'),typ,flags,0,at,len(data),link,info,al,ent))
    shoff=align(len(body),8);body.extend(bytes(shoff-len(body)));body.extend(b''.join(headers))
    ident=b'\x7fELF'+bytes([2,1,1,0])+bytes(8)
    body[:64]=struct.pack('<16sHHIQQQIHHHHHH',ident,1,62,1,0,0,shoff,0,64,0,0,64,len(sections),6)
    return bytes(body)

def generate(p,source,core,root):
    """Exact source->wire translation and independent wire load before
    generation. Scope inspection only chooses supported machine gates;
    the actual C checker/loader and linked driver own semantic proof.
    """
    core=Path(core);require(core.is_file()and sha(core.read_bytes())==CORE_SHA,'exact actual sealed C core required')
    raw=canonical(p);require(len(raw)<=MAX_IR_BYTES,'bounded checked IR')
    with tempfile.TemporaryDirectory(prefix='bind-native-closed-float-verify-')as d:
        d=Path(d);sp=d/'source.json';ip=d/'ir.json';sp.write_bytes(canonical(source));ip.write_bytes(raw)
        def call(args):
            z=subprocess.run([str(core),*map(str,args)],capture_output=True,timeout=60)
            require(len(z.stdout)<=8*MAX_IR_BYTES,'actual checker output bound')
            x=json.loads(z.stdout);require(z.returncode==0 and x.get('ok')is True and x.get('independent_transport_verified')is True,'actual independent core refused')
            require(sha(core.read_bytes())==CORE_SHA,'exact core changed');return x
        tr=call(['translate',sp,'--expect-source-sha',sha(sp.read_bytes())])
        require(tr['source_sha256']==sha(sp.read_bytes()) and tr['checked_ir_sha256']==sha(raw) and canonical(tr['ir'])==raw,'source-to-wire identity differs')
        ck=call(['check-ir',ip,'--expect-ir-sha',sha(raw)])
        require(ck['checked_ir_sha256']==ck['checked_ir_raw_sha256']==sha(raw) and ck['effect_mask']==129 and ck['requires_atomic']is False,'independent closed IR proof differs')
    width=_scope(p);_tools(root);gates=GATES+(('integer_site',)if width else ())
    text,entries,relocs=_encode(p,gates);artifact=_elf(text,entries,relocs,raw,sha(raw),gates,width)
    return raw,artifact,{'checked_ir_sha256':sha(raw),'object_sha256':sha(artifact),'source_sha256':tr['source_sha256'],
        'independent_core_sha256':CORE_SHA,'independent_check':ck,'text_bytes':len(text),'relocations':len(relocs),
        'static_native_entries':len(entries)-1,'symbols':[{'symbol':n,'offset':o,'size':z}for n,o,z in entries],
        'gate_symbols':['bind_host_'+k for k in gates],'native_closed_float_plan_ir_sha256':sha(raw),
        'native_float_plan_ir_sha256':sha(raw),'native_width_plan_ir_sha256':sha(raw)if width else None,
        'abi':'sealed-closed-float-prepared-regions-amd64-v1','strict_prepared_site_consumption':True}
