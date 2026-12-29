#!/usr/bin/env python3
"""Static AMD64 managed continuation code -> ELF64 relocatable object.
Extension: exact independently checked schema5 prepared Sum/Match/Prim sites.
Reuses existing x86 label/fixup encoding. Only the shared NativeFrame gates
appear as undefined function symbols; imported providers never do.
"""
import hashlib,json,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'bind-freestanding-i386-probe/src'))
from i386 import Code,need,align,u32
from x86_64 import u64

MAX_FUNCTIONS=64
MAX_OPS=4096
MAX_IR_BYTES=1024*1024
GATES=('pc','invalid','tick','load','bind','unbind','const_i64','const_bool',
       'dup','pop','primitive','jump','condition','call','foreign','end',
       'constant','list','record','closure','invoke')
V5_GATES=GATES+('variant_site','match_site','primitive_site','invalid_match')
ATOMIC_GATES=V5_GATES+('atomic_begin_site','atomic_end_site')
V5_ASYNC_GATES=V5_GATES+('emit_site','wait_site','spawn_site','join_site')
V5_ASYNC_ATOMIC_GATES=ATOMIC_GATES+('emit_site','wait_site','spawn_site','join_site')
# Add only for independently verified legacy async graph. Old synchronous
# schema1/5 emission keeps its previous exact symbol table and bytes.
SCHEDULE_GATES=GATES+('primitive_site','emit_site','wait_site','spawn_site','join_site')
# One orthogonal resource-bearing schema1 plan: managed values/heap and
# existing synchronous HostRegistry foreign pause. No named library opcode.
RESOURCE_GATES=GATES+('primitive_site','resource_foreign_site')
RESOURCE_PROVIDERS={('BindC','1'),('Bind.DB','1')}
def resource_type(t):
    return isinstance(t,dict) and set(t)=={'resource'} and isinstance(t['resource'],str) and bool(t['resource'])
def resource_ir(p):
    return p['schema']==1 and any(resource_type(i['returns']) or any(resource_type(v['type']) for v in i['ports']) for i in p['imports'])
# Exact existing shared enum indices (schema1 legacy transport). A pause-
# capable primitive is excluded here, not silently turned into a local call.
PRIMS=('add','sub','mul','div','mod','eq','ne','lt','le','gt','ge','and','or','not','select',
       'len','get','append','remove','concat','is_list','is_record','alloc','read','write','context_id',
       'group_new','group_close','group_cancel','now','cell_read','cell_write',
       'keys','has','put','drop_key','is_i64','is_bool','is_text','is_unit','is_ref','slice',
       'i64_text','text_i64','text_bytes','bytes_text','json_text','text_json','join_text')
ASYNC_PRIMS={'group_new','group_close','group_cancel','now'}
STATE_PRIMS={'cell_read','cell_write'}
SCHED_PRIMS=ASYNC_PRIMS|STATE_PRIMS
ASYNC_OPS={'emit','wait','spawn','join'}
ATOMIC_OPS={'atomic_begin','atomic_end'}
WIDTH_OPS={'const_int','int_binary','bit_binary','bit_unary','shift','int_compare','cast_int'}
OPS={'const','load','bind','unbind','list','record','dup','pop','prim','jump','jump_false',
     'call','closure','invoke','foreign_call','end'}
def snapshot_session_ir(p):
    imports=p.get('imports')
    if p.get('schema')!=5 or not isinstance(imports,list) or len(imports) not in (1,3,5):return False
    seen=set()
    for k,i in enumerate(imports):
        if not isinstance(i,dict) or not isinstance(i.get('id'),str) or i.get('index')!=k or i.get('version')!='1' or i.get('abi')!='bind-c-v1' or i.get('effect')!='external':return False
        coord=i.get('package'),i.get('operation'),i.get('ports'),i.get('returns')
        if coord==('Bind.HttpTransport.LoopbackSequence','receive',[{'id':'max','slot':0,'type':'i64'}],{'list':'i64'}):seen.add('receive')
        elif coord==('Bind.HttpTransport.LoopbackSequence','reply',[{'id':'bytes','slot':0,'type':{'list':'i64'}}],'i64'):seen.add('reply')
        elif i.get('package')=='Bind.DB.SnapshotSession' and i.get('operation') in ('execute','query','publish') and i.get('ports')==[{'id':'request','slot':0,'type':{'list':'i64'}}] and i.get('returns')=={'list':'i64'}:seen.add(i['operation'])
        else:return False
    return len(seen)==len(imports) and seen in ({'query'},{'query','receive','reply'},{'execute','query','publish'},{'execute','query','publish','receive','reply'})
def snapshot_http_ir(p):
    return snapshot_session_ir(p) and any(x['package']=='Bind.HttpTransport.LoopbackSequence' for x in p['imports'])
def session_ir(p):
    imports=p.get('imports')
    if p.get('schema')!=5 or not isinstance(imports,list) or len(imports) not in (2,4):return False
    seen=set()
    for k,i in enumerate(imports):
        if not isinstance(i,dict) or not isinstance(i.get('id'),str) or i.get('index')!=k or i.get('version')!='1' or i.get('abi')!='bind-c-v1' or i.get('effect')!='external':return False
        coord=i.get('package'),i.get('operation'),i.get('ports'),i.get('returns')
        if coord==('Bind.HttpTransport.LoopbackSequence','receive',[{'id':'max','slot':0,'type':'i64'}],{'list':'i64'}):seen.add('receive')
        elif coord==('Bind.HttpTransport.LoopbackSequence','reply',[{'id':'bytes','slot':0,'type':{'list':'i64'}}],'i64'):seen.add('reply')
        elif coord==('Bind.DB.MemorySession','execute',[{'id':'request','slot':0,'type':{'list':'i64'}}],{'list':'i64'}):seen.add('execute')
        elif coord==('Bind.DB.MemorySession','query',[{'id':'request','slot':0,'type':{'list':'i64'}}],{'list':'i64'}):seen.add('query')
        else:return False
    return seen==({'execute','query'} if len(imports)==2 else {'receive','reply','execute','query'})
def sequence_ir(p):
    imports=p.get('imports')
    if p.get('schema')!=5 or not isinstance(imports,list) or len(imports)!=2:return False
    seen=set()
    for k,i in enumerate(imports):
        if not isinstance(i,dict) or not isinstance(i.get('id'),str) or i.get('index')!=k or i.get('package')!='Bind.HttpTransport.LoopbackSequence' or i.get('version')!='1' or i.get('abi')!='bind-c-v1' or i.get('effect')!='external':return False
        coord=i.get('operation'),i.get('ports'),i.get('returns')
        if coord==('receive',[{'id':'max','slot':0,'type':'i64'}],{'list':'i64'}):seen.add('receive')
        elif coord==('reply',[{'id':'bytes','slot':0,'type':{'list':'i64'}}],'i64'):seen.add('reply')
        else:return False
    return seen=={'receive','reply'}
def server_ir(p):
    imports=p.get('imports')
    if p.get('schema')!=5 or not isinstance(imports,list) or len(imports)!=2:return False
    seen=set()
    for k,i in enumerate(imports):
        if not isinstance(i,dict) or not isinstance(i.get('id'),str) or i.get('index')!=k or i.get('package')!='Bind.HttpTransport.LoopbackServer' or i.get('version')!='1' or i.get('abi')!='bind-c-v1' or i.get('effect')!='external':return False
        coord=i.get('operation'),i.get('ports'),i.get('returns')
        if coord==('receive',[{'id':'max','slot':0,'type':'i64'}],{'list':'i64'}):seen.add('receive')
        elif coord==('reply',[{'id':'bytes','slot':0,'type':{'list':'i64'}}],'i64'):seen.add('reply')
        else:return False
    return seen=={'receive','reply'}
def loopback_ir(p):
    imports=p.get('imports')
    if p.get('schema')!=5 or not isinstance(imports,list) or len(imports)!=1:return False
    i=imports[0]
    return isinstance(i,dict) and isinstance(i.get('id'),str) and i.get('index')==0 and i.get('package')=='Bind.HttpTransport.Loopback' and i.get('version')=='1' and i.get('operation')=='exchange' and i.get('abi')=='bind-c-v1' and i.get('effect')=='external' and i.get('ports')==[{'id':'request','slot':0,'type':{'list':'i64'}}] and i.get('returns')=={'list':'i64'}
def readonly_input_ir(p):
    imports=p.get('imports')
    if p.get('schema')!=5 or not isinstance(imports,list) or len(imports)!=1:return False
    i=imports[0]
    return isinstance(i,dict) and isinstance(i.get('id'),str) and i.get('index')==0 and i.get('package')=='Bind.StdInput' and i.get('version')=='1' and i.get('operation')=='read_next' and i.get('abi')=='bind-c-v1' and i.get('effect')=='external' and i.get('ports')==[{'id':'max','slot':0,'type':'i64'}] and i.get('returns')=={'list':'i64'}
def output_cursor_ir(p):
    imports=p.get('imports')
    if p.get('schema')!=5 or not isinstance(imports,list) or not 1<=len(imports)<=2:return False
    kinds=[]
    for k,i in enumerate(imports):
        if not isinstance(i,dict) or not isinstance(i.get('id'),str) or i.get('index')!=k or i.get('version')!='1' or i.get('abi')!='bind-c-v1' or i.get('effect')!='external':return False
        coord=i.get('package'),i.get('operation'),i.get('ports'),i.get('returns')
        if coord==('Bind.StdInput','read_next',[{'id':'max','slot':0,'type':'i64'}],{'list':'i64'}):kinds.append('read')
        elif coord==('Bind.StdOutput','write_next',[{'id':'bytes','slot':0,'type':{'list':'i64'}}],'i64'):kinds.append('write')
        else:return False
    return sorted(kinds) in (['write'],['read','write'])
def scheduler_ir(p):
    # Capability partition of already independently checked metadata only;
    # no wire flag authorizes scheduler or host calls at runtime.
    return p['schema']==1 and any(f['effect_mask']&(2|4) or
        any(i['op'] in ASYNC_OPS or (i['op']=='prim' and i['primitive'] in ASYNC_PRIMS) for i in f['code'])
        for f in p['functions'])
def atomic_ir(p):
    # Only partitioning of an independently admitted Program; the stable
    # table/footprint/guard proofs remain the actual checked IR authority.
    return p['schema']==5 and bool(p.get('atomic_regions'))
def v5_async_ir(p):
    # Effect/provenance proof is the real independent loader's obligation.
    # ContextId is non-pausing but participates in this authority-safe
    # machine profile; explicit scheduler invocation is required.
    return p['schema']==5 and any(f['effect_mask']&(2|4|256) for f in p['functions'])
def v5_width_ir(p):
    if p['schema']!=5:return False
    width=v5_native_width_requirements(p['functions'])
    need(width is not None,'schema5 unsupported native type shape')
    return width
def gates_for(p):
    if p['schema']==5:
        base=(V5_ASYNC_ATOMIC_GATES if atomic_ir(p) else V5_ASYNC_GATES) if v5_async_ir(p) else (ATOMIC_GATES if atomic_ir(p) else V5_GATES)
        # Append one shared integer gate only for the new managed plan.
        # All historical objects have byte-identical gate ordinals/table.
        if snapshot_session_ir(p):return base+('snapshot_session_foreign_site',)
        if session_ir(p):return base+('session_foreign_site',)
        if sequence_ir(p):return base+('sequence_foreign_site',)
        if server_ir(p):return base+('server_foreign_site',)
        if loopback_ir(p):return base+('loopback_foreign_site',)
        if readonly_input_ir(p):return base+('readonly_foreign_site',)
        if output_cursor_ir(p):return base+('stream_foreign_site',)
        return base+('integer_site',) if v5_width_ir(p) else base
    return RESOURCE_GATES if resource_ir(p) else SCHEDULE_GATES if scheduler_ir(p) else GATES
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(j):return json.dumps(j,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def validate_legacy(p):
    # The separate shared independent loader is authority. This checks
    # only that its encoded operations all have a synchronous machine gate.
    # Managed type binding, dynamic Value witness and generic constraints
    # are NOT duplicated here.
    resources=resource_ir(p)
    def import_type(t):
        # Only top-level exact typed opaque handle ports add capability;
        # nested arbitrary pointers/arrays/layouts and unknown types remain denied.
        return (resources and resource_type(t)) or t in ('i64','bool','unit') or t=={'list':'i64'} or (
            isinstance(t,dict) and set(t)=={'record'} and
            isinstance(t['record'],dict) and
            all(v in ('i64','bool') for v in t['record'].values()))
    need(p['schema']==1,'only lossless checked schema1 managed regions')
    fs=p['functions'];imports=p['imports']
    need(0<len(fs)<=MAX_FUNCTIONS and len(imports)<=MAX_FUNCTIONS,'function/import bound')
    need(sum(len(f['code'])for f in fs)<=MAX_OPS,'machine continuation instruction bound')
    if resources:
        coords={(i['package'],i['version']) for i in imports}
        need(len(coords)==1 and coords<=RESOURCE_PROVIDERS and all(i['abi']=='bind-c-v1' for i in imports),
             'managed resource target requires one statically supported exact provider coordinate (BindC/1 or Bind.DB/1)')
    for imp in imports:
        need(imp['package']!='BindEvent' and imp['effect']=='external' and import_type(imp['returns']) and
             all(import_type(x['type']) for x in imp['ports']),
             'resource/unsupported foreign transport is not admitted by this managed target')
    for f in fs:
        # Existing exact heap/foreign/dynamic/context + ordinary activation
        # and virtual clock. Atomic/state/transaction remain excluded.
        need(not f['requires_atomic'] and not f['effect_mask']&~(1|2|4|64|128|256),
             'managed target excludes atomic/state/transaction')
        if resources:
            need(not f['requires_atomic'] and not f['effect_mask']&~(1|64),
                 'resource target requires synchronous direct ordinary external/heap effects')
        code=f['code']
        need(0<len(code)<=MAX_OPS,'function instruction bound')
        for i in code:
            o=i['op'];need(o in OPS|ASYNC_OPS,'unsupported machine region operation: '+o)
            if resources:
                need(o in OPS-{'closure','invoke'} and
                    (o!='prim' or i['primitive'] not in SCHED_PRIMS|{'context_id','alloc','read','write'}),
                    'resource target excludes scheduler, state, dynamic closure/invoke and addressable cell primitive')
            if o=='prim':need(0<=i['a']<len(PRIMS) and PRIMS[i['a']]==i['primitive'] and
                i['primitive'] not in STATE_PRIMS,'unsupported state primitive: '+i['primitive'])
            if o in {'emit','wait'}:
                need(not i['text'].startswith('@callback/'),'native scheduler callback capability is not admitted')

def v5_native_width_requirements(functions):
    # Capability projection only, after/requiring real independent checked
    # IR admission. None = shape not supported; False = old narrow profile;
    # True = explicit new managed-width plan, including signature-only.
    scalars={'i64','bool','text','unit','any'}
    width_ops={'const_int','int_binary','bit_binary','bit_unary','shift','int_compare','cast_int'}
    def exact_int(t):
        return (isinstance(t,dict) and set(t)=={'kind','bits','signed'} and t['kind']=='int' and
                type(t['bits']) is int and t['bits'] in (8,16,32,64) and type(t['signed']) is bool)
    if not isinstance(functions,list):return None
    width=False;visited=0
    for f in functions:
        if not isinstance(f,dict) or not isinstance(f.get('type_params'),list) or not isinstance(f.get('ports'),list) or not isinstance(f.get('code'),list):
            return None
        if not all(isinstance(v,str) for v in f['type_params']):return None
        vars=set(f['type_params'])
        ts=[f.get('returns')]
        for port in f['ports']:
            if not isinstance(port,dict):return None
            ts.append(port.get('type'))
        for row in f['code']:
            if not isinstance(row,dict) or not isinstance(row.get('op'),str):return None
            op=row['op']
            if op in width_ops:width=True
            # Only actual type positions. An arbitrary Const JSON record
            # with a type/bits_hex key never becomes a type descriptor.
            if op in ('record','variant','match') and 'type' in row:ts.append(row['type'])
            if op=='const_int':
                v=row.get('literal')
                if not isinstance(v,dict) or set(v)!={'type','bits_hex'} or not exact_int(v['type']):return None
                h=v['bits_hex']
                if not isinstance(h,str) or len(h)!=v['type']['bits']//4 or any(c not in '0123456789abcdef' for c in h):return None
                ts.append(v['type'])
            if op=='cast_int':
                if not exact_int(row.get('to')):return None
                ts.append(row['to'])
            if op=='prim' and 'attempt' in row:
                a=row['attempt']
                if not isinstance(a,dict) or not isinstance(a.get('operands'),list):return None
                ts.append(a.get('result'));ts.extend(a['operands'])
        todo=list(ts)
        while todo:
            t=todo.pop();visited+=1
            if visited>1000000:return None
            if isinstance(t,str):
                if t not in scalars and t not in vars:return None
                continue
            if exact_int(t):width=True;continue
            if not isinstance(t,dict) or len(t)!=1:return None
            key,val=next(iter(t.items()))
            if key in ('list','map'):todo.append(val)
            elif key in ('record','sum') and isinstance(val,dict):todo.extend(val.values())
            else:return None
    return width
def v5_native_value_shapes(functions):
    return v5_native_width_requirements(functions) is not None
def validate(p):
    if p['schema']==1:
        return validate_legacy(p)
    need(p['schema']==5 and p['source_schema']==1,'only checked schema1 or lossless schema5 managed regions')
    readonly=readonly_input_ir(p) or output_cursor_ir(p) or loopback_ir(p) or server_ir(p) or sequence_ir(p) or session_ir(p) or snapshot_session_ir(p)
    need((p['imports']==[] or readonly) and isinstance(p['constraints'],list) and isinstance(p['atomic_regions'],list),
         'schema5 native does not erase imported or malformed semantic tables')
    atomic=atomic_ir(p);activation=v5_async_ir(p)
    boundaries=('enter','return','commit') if atomic else ('enter','return')
    need(all(isinstance(c,dict) and c.get('boundary') in boundaries for c in p['constraints']),
         'schema5 native requires pure guards or independently checked explicit guarded state-only atomic')
    if atomic:
        need(all(isinstance(a,dict) and a.get('footprint_complete') is True for a in p['atomic_regions']),
             'schema5 native requires complete independently checked atomic footprint')
    # Exact checked descriptor embedded unchanged; guard predicates execute
    # actual generated ordinary entries through shared VM and Scheduler.
    fs=p['functions']
    width=v5_native_width_requirements(fs)
    need(width is not None,'schema5 native unsupported checked type shape')
    if readonly:need(not width and not atomic and not activation and not p['constraints'],'read-only input plan excludes width/state/scheduler/constraints')
    # Orthogonal checked gate families: the same static continuation may
    # compute an integer and later cross a real Scheduler boundary.
    # Both actual ELF plan markers are emitted for the combined Program.
    total_limit=8192 if snapshot_http_ir(p) or (session_ir(p) and len(p['imports'])==4) else MAX_OPS
    need(0<len(fs)<=MAX_FUNCTIONS and sum(len(f['code'])for f in fs)<=total_limit,
         'schema5 machine continuation instruction/function bound')
    pure_ops=OPS-{'closure','invoke','foreign_call'}|{'variant','match'}
    if readonly:pure_ops.add('foreign_call')
    supported_ops=pure_ops|(ATOMIC_OPS if atomic else set())|(ASYNC_OPS if activation else set())|(WIDTH_OPS if width else set())
    excluded={'alloc','read','write'}|(set() if atomic else STATE_PRIMS)|(
        set() if activation else ASYNC_PRIMS|{'context_id'})
    allowed_effects=((8|16|32) if atomic else 0)|((2|4|256) if activation else 0)|(64 if readonly else 0)
    for f in fs:
        need(not f['effect_mask']&~allowed_effects and
             (atomic or not f['requires_atomic']) and
             (atomic or activation or readonly or not f['may_pause']) and
             (f['exits']==['value'] or (not atomic and not activation and f['effect_mask']==0
              and len(f['exits'])>=2 and isinstance(f['returns'],dict)
              and set(f['returns'])=={'sum'} and sorted(f['returns']['sum'])==f['exits'])),
             'schema5 native requires value or exact typed pure exit table')
        code=f['code'];need(0<len(code)<=MAX_OPS,'function instruction bound')
        for i in code:
            op=i['op'];need(op in supported_ops,'unsupported schema5 machine region operation: '+op)
            if op=='foreign_call':need(readonly and 0<=i['a']<len(p['imports']) and i['b']==1 and i.get('edges')==[0],'read-only exact foreign site metadata')
            if op=='prim':
                need(0<=i['a']<len(PRIMS) and PRIMS[i['a']]==i['primitive'] and
                     i['primitive'] not in excluded,'unsupported schema5 primitive')
            if op in {'emit','wait'}:
                need(not i['text'].startswith('@callback/'),'native callback capability not admitted')
            if op=='spawn':
                need(0<=i['a']<len(fs) and fs[i['a']]['type_params']==[],
                     'native v5 generic spawn not independently admitted')
            if op=='match':
                # Full witness/binder semantics belong to the actual independent
                # loader and prepared Match helper; the machine only embeds
                # the already checked local target PC set.
                targets=[a['target_pc'] for a in i['arms']]
                need(bool(targets) and targets==sorted(set(targets)) and
                     all(i['pc']<n<i['a']<=len(code) for n in targets),
                     'invalid checked Match local static continuation table')

def encode(p):
    validate(p);c=Code();entries=[]
    v5=p['schema']==5;async_=scheduler_ir(p);resources=resource_ir(p);readonly=readonly_input_ir(p) or output_cursor_ir(p) or loopback_ir(p) or server_ir(p) or sequence_ir(p) or session_ir(p) or snapshot_session_ir(p);gates=gates_for(p)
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
                gate(('snapshot_session_foreign_site' if snapshot_session_ir(p) else 'session_foreign_site' if session_ir(p) else 'sequence_foreign_site' if sequence_ir(p) else 'server_foreign_site' if server_ir(p) else 'loopback_foreign_site' if loopback_ir(p) else 'stream_foreign_site' if output_cursor_ir(p) else 'readonly_foreign_site' if readonly else 'resource_foreign_site' if resources else 'foreign') if op=='foreign_call' else 'call',a,pc)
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

def elf(text,entries,relocs,raw,ir_sha,gates=GATES,async_plan=False,width_plan=False,resource_plan=False,readonly_plan=False,stream_plan=False,loopback_plan=False,server_plan=False,sequence_plan=False,session_plan=False,snapshot_session_plan=False):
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
    if async_plan:
        # Distinct optional plan identity symbol, emitted only for authority-
        # bearing v5 machine code. Old machine+new descriptor substitution
        # cannot reuse this gate by merely swapping IR/hash data. The
        # executor still trusts the exact generated native object, not
        # arbitrary hostile machine code.
        plan_at=len(ro);ro+=ir_sha.encode()+b'\0'
        symbol('bind_host_async_plan_ir_sha256',1,2,plan_at,len(ir_sha)+1)
    if width_plan:
        # New distinct weak data marker required by the fixed driver even
        # for a signature-only U64/Map/Sum plan with no integer-site calls.
        # Not an attestation of arbitrary third-party ELF machine code.
        plan_at=len(ro);ro+=ir_sha.encode()+b'\0'
        symbol('bind_host_width_plan_ir_sha256',1,2,plan_at,len(ir_sha)+1)
    if resource_plan:
        # Marker binds this trusted generated strict gate family to the
        # canonical independent schema1 descriptor, NOT a host grant.
        plan_at=len(ro);ro+=ir_sha.encode()+b'\0'
        symbol('bind_host_resource_plan_ir_sha256',1,2,plan_at,len(ir_sha)+1)
    if readonly_plan:
        plan_at=len(ro);ro+=ir_sha.encode()+b'\0'
        symbol('bind_host_readonly_plan_ir_sha256',1,2,plan_at,len(ir_sha)+1)
    if stream_plan:
        plan_at=len(ro);ro+=ir_sha.encode()+b'\0'
        symbol('bind_host_stream_plan_ir_sha256',1,2,plan_at,len(ir_sha)+1)
    if loopback_plan:
        plan_at=len(ro);ro+=ir_sha.encode()+b'\0'
        symbol('bind_host_loopback_plan_ir_sha256',1,2,plan_at,len(ir_sha)+1)
    if server_plan:
        plan_at=len(ro);ro+=ir_sha.encode()+b'\0'
        symbol('bind_host_server_plan_ir_sha256',1,2,plan_at,len(ir_sha)+1)
    if sequence_plan:
        plan_at=len(ro);ro+=ir_sha.encode()+b'\0'
        symbol('bind_host_sequence_plan_ir_sha256',1,2,plan_at,len(ir_sha)+1)
    if session_plan:
        plan_at=len(ro);ro+=ir_sha.encode()+b'\0'
        symbol('bind_host_session_plan_ir_sha256',1,2,plan_at,len(ir_sha)+1)
    if snapshot_session_plan:
        plan_at=len(ro);ro+=ir_sha.encode()+b'\0'
        symbol('bind_host_snapshot_session_plan_ir_sha256',1,2,plan_at,len(ir_sha)+1)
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

def generate(p):
    raw=canonical(p);need(len(raw)<=MAX_IR_BYTES,'checked IR byte bound')
    text,entries,relocs=encode(p);gates=gates_for(p)
    width=v5_width_ir(p)
    resources=resource_ir(p)
    artifact=elf(text,entries,relocs,raw,sha(raw),gates,async_plan=v5_async_ir(p),width_plan=width,resource_plan=resources,readonly_plan=readonly_input_ir(p),stream_plan=output_cursor_ir(p),loopback_plan=loopback_ir(p),server_plan=server_ir(p),sequence_plan=sequence_ir(p),session_plan=session_ir(p),snapshot_session_plan=snapshot_session_ir(p))
    return raw,artifact,{'checked_ir_sha256':sha(raw),'object_sha256':sha(artifact),
      'text_bytes':len(text),'relocations':len(relocs),'static_native_entries':len(entries)-1,
      'symbols':[{ 'symbol':n,'offset':o,'size':s}for n,o,s in entries],
      'gate_symbols':['bind_host_'+k for k in gates],
      'abi':'shared-activation-nativeframe-static-amd64-v1','primitive_implementation':'shared_native_value_kernel',
      **({'scheduler_required':True,'scheduler':'actual_shared_virtual_scheduler'} if scheduler_ir(p) or atomic_ir(p) or v5_async_ir(p) else {}),
      **({'guarded_atomic':'same_actual_scheduler_cellstore_commit_guard'} if atomic_ir(p) else {}),
      **({'schema5_scheduler':'actual_shared_scheduler_local_authority','native_async_plan_ir_sha256':sha(raw),
          'strict_prepared_site_consumption':True} if v5_async_ir(p) else {}),
      **({'schema1_managed_resources':'same_shared_hostregistry_opaque_resource_v1','native_resource_plan_ir_sha256':sha(raw),
          'strict_prepared_site_consumption':True,'provider_coordinate':[p['imports'][0]['package'],p['imports'][0]['version']],
          'runtime_host_grants_default':[]} if resources else {}),
      **({'schema5_sqlite_snapshot_session':'exact_schema5_snapshot_session_and_optional_sequential_v1','native_snapshot_session_plan_ir_sha256':sha(raw),'strict_prepared_site_consumption':True,'runtime_host_grants_default':[],'native_total_ops':sum(len(f['code'])for f in p['functions']),'native_total_ops_limit':8192 if snapshot_http_ir(p) else MAX_OPS,'native_function_ops_limit':MAX_OPS} if snapshot_session_ir(p) else {}),
      **({'schema5_sqlite_session':'exact_schema5_memory_session_and_optional_sequential_v1','native_session_plan_ir_sha256':sha(raw),'strict_prepared_site_consumption':True,'runtime_host_grants_default':[],'native_total_ops':sum(len(f['code'])for f in p['functions']),'native_total_ops_limit':8192 if len(p['imports'])==4 else MAX_OPS,'native_function_ops_limit':MAX_OPS} if session_ir(p) else {}),
      **({'schema5_loopback_sequence':'exact_schema5_bounded_sequential_loopback_v1','native_sequence_plan_ir_sha256':sha(raw),'strict_prepared_site_consumption':True,'runtime_host_grants_default':[]} if sequence_ir(p) else {}),
      **({'schema5_loopback_server':'exact_schema5_one_shot_loopback_server_v1','native_server_plan_ir_sha256':sha(raw),'strict_prepared_site_consumption':True,'runtime_host_grants_default':[]} if server_ir(p) else {}),
      **({'schema5_loopback':'exact_schema5_one_shot_loopback_v1','native_loopback_plan_ir_sha256':sha(raw),'strict_prepared_site_consumption':True,'runtime_host_grants_default':[]} if loopback_ir(p) else {}),
      **({'schema5_stream_output':'exact_schema5_atomic_output_cursor_v1','native_stream_plan_ir_sha256':sha(raw),'strict_prepared_site_consumption':True,'runtime_host_grants_default':[]} if output_cursor_ir(p) else {}),
      **({'schema5_readonly_input':'exact_schema5_host_owned_readonly_cursor_v1','native_readonly_plan_ir_sha256':sha(raw),'strict_prepared_site_consumption':True,'runtime_host_grants_default':[]} if readonly_input_ir(p) else {}),
      **({'schema5_managed_width':'shared_checked_integer_kernel_v1','native_width_plan_ir_sha256':sha(raw),
          'strict_prepared_site_consumption':True} if width else {})}
