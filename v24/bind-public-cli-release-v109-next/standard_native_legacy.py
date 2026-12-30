"""Actual pure schema1/4 workspace native routing, no invented checked IR fields.
Schema4 legacy scalar ABI has a single fixed entry and fuel; no step counter or
native shared scheduler is claimed. A failure refuses publication.
"""
from __future__ import annotations
import re,subprocess,tempfile,json
from pathlib import Path
from workspace_native import proc_json,raw
from experiments.object_view import need,Error,canon,sha

def scalar_type(t):
    need(t in ('i32','u32','i64','bool'),'E_TARGET_UNSUPPORTED','existing checked scalar carrier type required')
    return (32,t=='i32') if t!='i64' else (64,True)
def decode(v,t):
    if t=='bool':
        need(type(v)is bool,'E_TYPE','exact boolean carrier value');return 'true' if v else 'false'
    bits,signed=scalar_type(t)
    if t=='i64':
        need(type(v)is int and -(1<<63)<=v<(1<<63),'E_TYPE','exact i64 carrier value');return str(v)
    typ={'kind':'int','bits':bits,'signed':signed}
    need(isinstance(v,dict)and set(v)=={'type','bits_hex'}and v['type']==typ and isinstance(v['bits_hex'],str)and re.fullmatch(r'[0-9a-f]{8}',v['bits_hex']),'E_TYPE','exact typed fixed-width carrier input')
    i=int(v['bits_hex'],16)
    return str(i-(1<<bits)if signed and i>=1<<(bits-1)else i)
def encode(line,t):
    if t=='bool':
        need(line in (b'true\n',b'false\n'),'E_ENGINE','exact boolean carrier stdout');return line==b'true\n'
    bits,signed=scalar_type(t)
    need(re.fullmatch(rb'(?:0|-?[1-9][0-9]*)\n',line)and len(line)<=24,'E_ENGINE','exact canonical carrier stdout')
    i=int(line);need((-(1<<(bits-1))<=i<(1<<(bits-1)))if signed else(0<=i<(1<<bits)),'E_ENGINE','native carrier result outside declared type')
    if t=='i64':return i
    return {'type':{'kind':'int','bits':bits,'signed':signed},'bits_hex':format(i&((1<<bits)-1),'08x')}
def build(args,ws,pin,gate,transport,trans,cli,w,read_json,*,selected_entry=None):
    eng=ws.impl.profile.engine;schema=trans['ir']['schema'];doc=ws.impl.policy.doc
    if selected_entry is None:
        checked=gate['checked'];approved_cases=doc['cases']
    else:
        # Exact full accepted original multi-entry Gate, not an alternate
        # workspace/policy or fictional isolated approval.
        need(gate.get('status')=='tested' and gate.get('program_sha')==pin['source_sha256'] and gate.get('spec_sha')==ws.impl.policy.hash and gate.get('pins')==eng.pins and selected_entry in gate.get('multi_entry',{}).get('entries',{}),'E_GATE','actual original all-entry Gate required')
        item=gate['multi_entry']['entries'][selected_entry];checked=item['checked']
        need(item['transport_source_sha256']==sha(transport)==checked['source_sha256'] and checked['entry']==selected_entry,'E_PIN','exact original selected entry transport receipt')
        approved_cases=[c for c in doc['cases']if c['entry']==selected_entry]
        need(approved_cases and len(gate['cases'])==len(doc['cases']),'E_GATE','exact original selected case subset from all-entry approval')
    ir=checked['checked_ir_sha256'];resolved=checked['resolved_graph_sha256'];ch=eng.core_sha
    need(schema in (1,4) and not args.cache,'E_TARGET_UNSUPPORTED','this exact schema native backend has no admitted persistent machine cache; explicitly omit --cache')
    root=checked['entry']
    if schema==4:need(all(c['entry']==root for c in approved_cases),'E_TARGET_UNSUPPORTED','schema4 direct scalar process has fixed entry, not multiple approved entrypoints')
    src=w/'bundle.json';src.write_bytes(canon(transport));elf=w/'native.elf';mf=w/'native.manifest.json'
    clih=raw(cli);source_sha=sha(transport)
    emit='shared-native-executable'if schema==1 else 'executable'
    x=proc_json([cli,'compile','--source',src,'--core',eng.core,'--core-sha256',ch,'--target','x86_64','--emit',emit,'--output',elf,'--manifest',mf],timeout=300)
    m=read_json(mf);eh=raw(elf);link=m['executable_link'];cr=m['core_receipt']
    need(raw(cli)==clih and raw(src)==source_sha and m['program']['source_sha256']==source_sha and m['core_sha256']==ch and m['checked_ir_raw_sha256']==ir==m['checked_ir_sha256']==x['checked_ir_sha256'] and eh==m['target_file_sha256']==link['executable_sha256']==x['executable_sha256'] and cr['independent_transport_verified']is True and cr['checked_ir_sha256']==ir and cr['resolved_graph_sha256']==resolved and cr['source_sha256']==source_sha and cr['entry']==root and m['standalone_executable']is True,'E_PIN','actual exactly checked legacy native transport differed')
    if schema==1:
        ic=link['actual_independent_check'];need(m['mode']=='native_direct_shared_activation' and link['checked_wire_schema']==1 and ic['independent_transport_verified']is True and ic['checked_ir_sha256']==ir and link['embedded_checked_ir_sha256']==ir and link['actual_link_input_trace'],'E_PIN','actual schema1 independent loader/link receipt')
    else:
        ne=link['native_entry'];order=link['argv_order'];need(m['schema']=='bind-public-direct-executable-v1'and m['mode']=='direct_scalar_elf_executable'and link['native_only']is True and link['fuel_limit_u32']==1000000 and ne['id']==root and ne['schema']==4 and [p['id']for p in ne['ports']]==order and len(order)==len(set(order)),'E_PIN','actual schema4 fixed scalar ABI')
    old={r['id']:r for r in gate['cases']};cases=[]
    for j,c in enumerate(approved_cases):
        v=old[c['id']]
        if schema==1:
            a=w/f'args-{j}.json';a.write_bytes(canon(c['args']));n=proc_json([elf,'--entry',c['entry'],'--args-file',a,'--budget','15000000','--revision',pin['revision']],timeout=60)
            need(raw(a)==sha(c['args']) and n.get('mode')=='native_direct_shared_activation'and n.get('requested_mode')=='native-required' and type(n.get('native_regions'))is int and n['native_regions']>0 and n['checked_ir_sha256']==ir==n['checked_ir_raw_sha256'] and n['revision']==pin['revision']and n['entry']==c['entry'] and n['status']=='returned'and n['independent_transport_verified']is True and n['effect_mask']==0 and n['requires_atomic']is False and n['host_admission']['profiles']==[] and n['steps']==v['actual']['steps'],'E_GATE','actual schema1 native case differs from checked VM')
            value=n['value']
        else:
            by={p['id']:p['type'] for p in ne['ports']}
            need(set(c['args'])==set(order),'E_TYPE','exact approved scalar carrier argument map')
            argv=[decode(c['args'][k],by[k])for k in order]
            try:z=subprocess.run([str(elf),*argv],capture_output=True,timeout=60)
            except subprocess.TimeoutExpired as e:raise Error('E_TIMEOUT','actual native scalar process timeout')from e
            need(z.returncode==0 and not z.stderr,'E_GATE','actual native fixed fuel/status failed: '+str(z.returncode))
            value=encode(z.stdout,ne['returns']);n={'mode':'direct_scalar_elf_executable','entry':root,'actual_process_exit':z.returncode,'actual_stdout':z.stdout.decode(),'argv':argv,'checked_ir_sha256':ir,'value':value,'steps':None,'fuel_limit_u32':link['fuel_limit_u32'],'step_equality_available':False}
        need(raw(elf)==eh and canon(value)==canon(c['expected']) and sha(value)==v['actual_sha256'] and v['expected_sha256']==sha(c['expected']),'E_VALIDATOR','actual native old case differs: '+c['id'])
        cases.append({'id':c['id'],'entry':c['entry'],'args_sha256':sha(c['args']),'expected_sha256':sha(c['expected']),'actual_sha256':sha(value),'actual':n})
    return elf,m,cases
