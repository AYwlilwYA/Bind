"""Read-only crosswalk from exact C AST identity to an existing reviewed typed
library binding. No provider loading, call, grant, or synthesized ownership.
"""
from pathlib import Path
from types import SimpleNamespace
import hashlib,json,re,tempfile

NAMESPACE='zlib.1.3.1'
ABI='lp64-signed-char'
DECL_CLI_SHA='1a4b4c3330d419a0ef599744c639ffbe75ad1dd672708d136e770b3526fd808f'
DECL_COMPONENT_SHA='753cbacb1e3166f0ba269f26031f28fdecc9861ff06c7295954aa387a66159c1'
REVIEWED={'crc32'}
C_TYPES={'unsigned long','unsigned int','const unsigned char *'}

def h(b):return hashlib.sha256(b).hexdigest()
def type_id(t,canon):return 'c-type:'+h(canon(t))

def reject(n,reason,code='E_SCOPE'):
    return {'ok':False,'status':'NOT_ADMITTED','code':code,'symbol':n,
            'reason':reason,'connections':[],'default_grants':[],
            'permission_granted':False,'foreign_execution':False},1

def validate_request(a,need):
    need(a.library=='zlib' and len(a.symbol)==1,'E_SCOPE','first read-only connection scope requires one explicit zlib symbol')
    need(a.connection_namespace in (None,NAMESPACE)and a.connection_abi in (None,ABI),'E_PIN','exact reviewed external namespace and ABI')
    need(bool(a.connection_source)==bool(a.expect_connection_source_sha256),'E_INPUT','supplied declaration source requires exact raw SHA; neither required for actual-header view')
    if a.expect_connection_source_sha256 is not None:need(bool(re.fullmatch('[0-9a-f]{64}',a.expect_connection_source_sha256)),'E_PIN','exact raw SHA256')

def declaration(row,need):
    a=row['actual_declaration'];n=a['symbol']
    need(n in REVIEWED and a['name']==n and a['calling_convention']==1 and not a['variadic'],'E_PIN','exact reviewed C symbol and convention')
    ret=a['result']['canonical'];ps=a['params'];need(ret=='unsigned long' and len(ps)==3,'E_PIN','exact reviewed physical arity/return')
    # This is not a parser: source text comes from mature libclang's already
    # attributed canonical type strings and exact approved bounded spellings.
    need(all(p['canonical']in C_TYPES and re.fullmatch('[A-Za-z_][A-Za-z0-9_]*',p['name'])for p in ps),'E_PIN','bounded official canonical C carriers')
    return ('extern '+ret+' '+n+'('+', '.join(p['canonical']+' '+p['name'] for p in ps)+');\n').encode()

def strict_parse(txt,need):
    def unique(pairs):
        d={}
        for k,v in pairs:
            need(k not in d,'E_INPUT','duplicate JSON key')
            d[k]=v
        return d
    def bad(v):need(False,'E_INPUT','nonfinite JSON')
    return json.loads(txt,object_pairs_hook=unique,parse_constant=bad)

def describe(path,expect,here,canon,publish_files,need):
    import c_declaration_cli as c
    need(Path(c.__file__).resolve()==here/'c_declaration_cli.py' and h(Path(c.__file__).read_bytes())==DECL_CLI_SHA,'E_ENGINE','exact V129 declaration inspector')
    need(c.COMPONENT_SHA==DECL_COMPONENT_SHA,'E_ENGINE','exact V129 declaration component pin')
    a=SimpleNamespace(source=path,namespace=NAMESPACE,abi=ABI,expect_input_sha256=expect,output=None)
    x,rc=c.invoke(a,parse=lambda t:strict_parse(t,need),canon=canon,publish_files=publish_files,need=need)
    need(rc==0 and x['ok'] and not x['published']and x['execution_authority']=='none',x.get('code','E_SCOPE'),'exact declaration-only AST inspection: '+x.get('error','refused'))
    return x

def carrier(t,need):
    if t['kind']=='scalar' and t['c_type'] in ('unsigned long','unsigned int'):
        return {'category':'integer','bits':t['bits'],'signed':t['signed']}
    if t['kind']=='foreign_data_ref' and t['pointee_qualifiers']==['const'] and t['pointee']['c_type']=='unsigned char'and t['pointee']['kind']=='scalar' and t['pointer_bits']==64:
        return {'category':'const_bytes','bits':64}
    need(False,'E_TYPE','exact existing reviewed physical carrier required')

def exact_function(desc,n,canon,need):
    need(desc['namespace']==NAMESPACE and desc['abi']['id']==ABI and set(desc['functions'])=={n} and desc['function_pointer_objects']=={} and desc['runtime_scope']=='declaration_only_never_load_call_or_register_callback','E_SCOPE','exact single declaration namespace/ABI/symbol, not an object or execution authority')
    f=desc['functions'][n];ident='c::'+NAMESPACE+'::'+n;params=f['signature']['parameters'];ps=f['ports']
    need(f['DefID']==ident and f['symbol']==n and f['TypeID']==type_id(f['signature'],canon)and f['return_TypeID']==type_id(f['returns'],canon)and f['signature']['returns']==f['returns']and f['signature']['prototype'] is True and f['signature']['calling_convention']=='c' and len(ps)==len(params)==3,'E_PIN','exact external callable identity/arity')
    for i,p in enumerate(ps):
        need(p['PortID']==ident+'/port/'+str(i)and p['position']==i and p['type']==params[i]and p['TypeID']==type_id(p['type'],canon),'E_PIN','exact external positional PortID/TypeID')
    return f

def bounded_range(r,c,need):
    need(c['category']=='integer'and set(r)=={'min','max'}and type(r['min'])is int and type(r['max'])is int,'E_PIN','exact reviewed integer interval')
    low=-(1<<(c['bits']-1))if c['signed']else 0; high=(1<<(c['bits']-int(c['signed'])))-1
    need(max(low,-(1<<63))<=r['min']<=r['max']<=min(high,(1<<63)-1),'E_PIN','reviewed interval must fit actual C and Bind i64 carriers')

def map_row(ins,row,actual,selected,canon,need):
    n=row['actual_declaration']['symbol'];d=row['actual_declaration'];b=row['reviewed_static_binding'];t=b['typed_callable']
    need(n in REVIEWED and b['symbol']==n==b['operation']==t['operation']and t['package']=='Bind.Zlib'and t['version']=='1.3.1'and t['abi']=='bind-c-v1'and t['returns']=='i64'and b['resources']==[]and b['effect']=='external','E_PIN','exact existing reviewed package/operation/effect, no resource inference')
    f=exact_function(selected['descriptor'],n,canon,need);g=exact_function(actual['descriptor'],n,canon,need)
    need(f['signature']==g['signature']and f['TypeID']==g['TypeID'],'E_TYPE','supplied declaration signature differs from actual attributed header')
    cs=[carrier(p['type'],need)for p in f['ports']];ret=carrier(f['returns'],need)
    need(cs==[p.get('reviewable_carrier')for p in d['params']]==[p['abi']for p in b['physical_declaration']['params']]and ret==d['result']['reviewable_carrier']==b['physical_declaration']['return_abi'],'E_PIN','exact physical attributed and reviewed carrier identity')
    need(all(p['canonical']in C_TYPES for p in d['params']),'E_PIN','exact known canonical C carrier spellings')
    used=set();names=set();relations=[]
    def port(i):
        p=f['ports'][i]
        return {'external_PortID':p['PortID'],'external_TypeID':p['TypeID'],'display_name':p['display_name'],'actual_header_parameter':d['params'][i]['name'],'position':i,'type':p['type']}
    for p in b['ports']:
        i=p['c_parameter'];name=p['port'];need(type(i)is int and 0<=i<len(cs)and i not in used and name in t['params'] and name not in names and p['c_type']==cs[i]and p['c_name']==d['params'][i]['name'],'E_PIN','exact distinct reviewed mapping from C position to named Bind port')
        used.add(i);names.add(name)
        q={'bind_named_port':name,'bind_type':t['params'][name],'physical_parameter':port(i)}
        if cs[i]['category']=='integer':
            need(t['params'][name]=='i64' and 'derived_length_parameter' not in p,'E_PIN','exact reviewed scalar port')
            bounded_range(p['range'],cs[i],need);q.update({'relation':'explicit_checked_scalar','range':p['range']})
        else:
            z=p['derived_length_parameter']
            need(t['params'][name]=={'list':'i64'}and type(z)is int and 0<=z<len(cs)and z not in used and cs[z]=={'category':'integer','bits':32,'signed':False}and p['borrow']=='readonly_call_duration'and p['empty_pointer']=='nonnull'and type(p['max_bytes'])is int and 0<=p['max_bytes']<=(1<<32)-1,'E_PIN','exact reviewed byte borrow and derived length; never infer from const pointer')
            used.add(z);q.update({'relation':'explicit_reviewed_readonly_byte_span','derived_length_parameter':port(z),'max_bytes':p['max_bytes'],'borrow':p['borrow'],'empty_pointer':p['empty_pointer']})
        relations.append(q)
    need(used==set(range(len(cs)))and names==set(t['params']),'E_PIN','every physical C parameter and every reviewed named Bind port accounted exactly once')
    bounded_range(b['result_range'],ret,need)
    need(ins['permission_granted'] is False and ins['foreign_execution']is False and ins['default_grants']==[],'E_SCOPE','read-only reviewed library inspection required')
    return {'schema':'bind-reviewed-c-library-connection-map-v1','status':'reviewed_connection_metadata_only','library':'zlib','version':'1.3.1',
            'external_namespace':NAMESPACE,'abi':ABI,'external_DefID':f['DefID'],'external_signature_TypeID':f['TypeID'],'external_declaration_sha256':selected['descriptor_sha256'],'actual_header_declaration_sha256':actual['descriptor_sha256'],'actual_header_usr':d['usr'],'actual_header_signature':d['declaration_type']['canonical'],'external_display':f['bind_display'],
            'reviewed_bind_callable':t,'reviewed_bind_port_identity':'legacy named package ports only; not direct ProgramPin/PortID or accepted workspace',
            'relations':relations,'result':{'external_TypeID':f['return_TypeID'],'external_type':f['returns'],'bind_type':t['returns'],'reviewed_range':b['result_range']},
            'reviewed_binding_sha256':h(canon(b)),'actual_header_include_lock_sha256':h(canon(ins['actual_header_include_lock'])),'actual_static_core_link':{k:ins['actual_static_core_link'][k]for k in ('core_sha256','kit_sha256','provider_sha256','archive_sha256')},'reviewed_archive_members':row['actual_archive_members'],
            'reviewed_grant_required':b['grant'],'effect':b['effect'],'resources':b['resources'],'default_grants':[],'permission_granted':False,'foreign_execution':False,'business_accepted':False,'runtime_scope':'declaration and existing reviewed binding cross-reference only; execution requires separate existing runtime workflow and explicit grant; no dynamic loader or inferred ownership'}

def reviewed_origin(root,row,canon,need):
    # Exact existing backend already verified physical header/archive/core. Join
    # its row back to its original pinned files; never create an approval.
    import c_library_zlib_v87 as z
    need(h(Path(z.__file__).read_bytes())=='417b92ea9b79f4c8508dd229160fc56c7d3a29333ab585c80e47c81d563ebc63','E_ENGINE','exact original reviewed zlib backend')
    keys=('generated-final/binding.json','generated-final/Bind.Zlib@1.3.1.json','examples/zlib.host-policy.json')
    docs=[]
    for n in keys:
        p=root/z.COMP/n;raw=p.read_bytes();need(h(raw)==z.PINS[n],'E_PIN','exact original reviewed binding/package/policy bytes');docs.append(strict_parse(raw,need))
    binding,pkg,policy=docs;b=row['reviewed_static_binding'];n=row['actual_declaration']['symbol']
    bs=[x for x in binding['operations']if x['symbol']==n];pols=[x for x in policy['operations']if x['symbol']==n]
    need(bs==[b]and len(pols)==1,'E_PIN','actual inspected row equals exact original reviewed physical binding')
    pol=pols[0];t=b['typed_callable'];native=pkg['modules']['native'];fn=native['defs'][n]
    need(pkg['id']==t['package']and pkg['version']==t['version']and n in pkg['exports']and native['imports']['native.'+n]==t and fn['params']==t['params']and fn['returns']==t['returns'],'E_PIN','exact original reviewed package export/import identity')
    need(pol['id']==n and pol['effect']==b['effect']and pol['grant']==b['grant']and pol['resources']==b['resources']and pol['result']==b['result_range'],'E_PIN','exact existing policy operation authority and result interval')
    need([x['id']for x in pol['ports']]==[x['port']for x in b['ports']],'E_PIN','exact original reviewed named port order')
    for x,y in zip(pol['ports'],b['ports']):
        need(x['param']==y['c_parameter'],'E_PIN','exact original reviewed physical parameter position')
        if x['kind']=='integer':need(x['range']==y['range'],'E_PIN','exact existing scalar range')
        else:need(x['kind']=='bytes'and x['length_param']==y['derived_length_parameter']and x['empty']==y['empty_pointer']and x['max_bytes']==y['max_bytes'],'E_PIN','exact original byte span length/empty/range policy')
    return {'binding_manifest_raw_sha256':z.PINS[keys[0]],'typed_package_raw_sha256':z.PINS[keys[1]],'host_policy_raw_sha256':z.PINS[keys[2]],'reviewed_policy_operation_sha256':h(canon(pol))}
def invoke(a,receipt,*,root,here,canon,publish_files,need):
    validate_request(a,need);n=a.symbol[0]
    need(receipt['ok'] and receipt['status']=='reviewed_library_metadata_only','E_SCOPE','exact actual existing reviewed library inspection')
    ins=receipt['inspection'];rows=ins['actual_reviewed_symbol_rows'];need(ins['library']=='zlib'and ins['version']=='1.3.1'and ins['target']=='linux-x86_64-sysv-lp64-signed-char'and len(rows)==1 and rows[0]['actual_declaration']['symbol']==n,'E_PIN','exact selected actual library/header row')
    row=rows[0]
    if row['reviewed_static_binding'] is None:return reject(n,'actual header symbol is declared but has no existing reviewed typed capability')
    if n not in REVIEWED:return reject(n,'existing reviewed capability is outside this first crc32-only connection-view scope')
    provenance=reviewed_origin(root,row,canon,need)
    text=declaration(row,need)
    with tempfile.TemporaryDirectory(prefix='bind-c-connection-')as td:
        src=Path(td)/'actual-decl.c';src.write_bytes(text)
        actual=describe(src,h(text),here,canon,publish_files,need)
        selected=describe(a.connection_source,a.expect_connection_source_sha256,here,canon,publish_files,need)if a.connection_source else actual
        m=map_row(ins,row,actual,selected,canon,need)
    need(reviewed_origin(root,row,canon,need)==provenance,'E_PIN','reviewed original source relation changed');m['reviewed_original_source_pins']=provenance
    return {'ok':True,'status':m['status'],'connection_map':m,'default_grants':[],'permission_granted':False,'foreign_execution':False},0
