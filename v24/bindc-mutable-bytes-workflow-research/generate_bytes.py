"""One reviewed mutable byte-span shape, existing bind-c-v1 transport.
Ordinary C receives private mutable copy and exact derived input length.
Return updated prefix as a new Bind list; no raw address or escaping pointer."""
import json,re,hashlib
def need(x,m):
    if not x:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def can(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def pairs(rows):
    d={}
    for k,v in rows:need(k not in d,'duplicate metadata');d[k]=v
    return d
def ident(x):return type(x)is str and re.fullmatch('[A-Za-z_][A-Za-z0-9_]{0,63}',x) is not None
def generate(raw,header,source,expected):
    need(len(raw)<=16384 and sha(raw)==expected,'exact reviewed descriptor')
    d=json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
    need(type(d)is dict and set(d)=={'schema','package','version','abi','effect','c_abi','header_sha256','provider_source_sha256','operations'},'descriptor fields')
    need(d['schema']=='bindc-static-provider-research-v2' and d['abi']=='bind-c-v1'and d['effect']=='external'and d['c_abi']=='sysv-amd64-lp64-c11','existing external ABI')
    need(type(d['package'])is str and re.fullmatch('[A-Za-z][A-Za-z0-9_.]{0,63}',d['package']) and type(d['version'])is str and re.fullmatch('[1-9][0-9]{0,8}',d['version']),'exact coordinates')
    need(len(header)<=65536 and len(source)<=65536 and sha(header)==d['header_sha256']and sha(source)==d['provider_source_sha256'],'exact reviewed ordinary header/source')
    ops=d['operations'];need(type(ops)is list and len(ops)==1,'one bounded mutable span operation')
    o=ops[0];need(type(o)is dict and set(o)=={'id','symbol','ports','returns','physical_parameters','length_source','return_protocol','bound','memory_contract'},'operation fields')
    need(ident(o['id'])and ident(o['symbol'])and o['returns']=='size_t'and o['physical_parameters']==['uint8_t*','size_t']and o['length_source']=='input_byte_length'and o['return_protocol']=='updated_prefix_bytes','exact ordinary physical shape')
    need(o['memory_contract']=={'private_mutable_copy':True,'no_escape':True,'no_read_write_beyond_input_length':True,'result_length_at_most_input':True,'input_value_unchanged':True},'explicit review contract')
    ps=o['ports'];need(type(ps)is list and len(ps)==1 and type(ps[0])is dict and set(ps[0])=={'id','c_type'}and ident(ps[0]['id'])and ps[0]['c_type']=='uint8_t*','one stable mutable span')
    cap=o['bound'];need(type(cap)is int and 1<=cap<=4096,'bounded bytes capacity')
    name=o['id'];sym=o['symbol'];port=ps[0]['id']
    lines=['#include "bind_c_abi.h"','#include "scalars.h"','#include <limits.h>',
        '_Static_assert(CHAR_BIT==8 && sizeof(uint8_t)==1 && sizeof(void*)==8 && sizeof(size_t)==8,"C ABI widths");',
        f'_Static_assert(_Generic(&{sym}, size_t (*)(uint8_t*,size_t):1, default:0),"exact C mutable span signature");',
        'static int invoke_0(const BindCArg* a,size_t n,BindCResult* r) {',
        f'    if(!a || !r || n!=1 || a[0].kind!=BC_BYTES || r->kind!=BC_BYTES || a[0].size>{cap} || r->capacity<a[0].size || r->capacity>{cap} || (a[0].size && (!a[0].data || !r->data))) return BC_BAD_ARGUMENT;',
        f'    uint8_t scratch[{cap}];',
        '    /* Nonnull private span even when zero; no uninitialized byte is given as valid input. */',
        '    for(size_t i=0;i<a[0].size;++i)scratch[i]=a[0].data[i];',
        f'    size_t used={sym}(scratch,a[0].size);',
        '    if(used>a[0].size || used>r->capacity) return BC_BAD_ARGUMENT;',
        '    for(size_t i=0;i<used;++i)r->data[i]=scratch[i];',
        '    r->size=used;',
        '    return BC_OK;','}',
        f'static const BindCPort ports_0[]={{ {{"{port}",{{BC_BYTES,NULL,{cap}}}}} }};',
        f'static const BindCOperation operations[]={{ {{"{name}",1,ports_0,{{BC_BYTES,NULL,{cap}}},0,invoke_0}} }};',
        'const BindCManifest own_scalar_manifest={',
        ' BIND_C_MAGIC,BIND_C_ABI_VERSION,UINT32_C(0x01020304),sizeof(BindCManifest),sizeof(BindCArg),sizeof(BindCResult),sizeof(void*),sizeof(size_t),sizeof(int64_t),',
        f' "{d["package"]}","{d["version"]}",0,NULL,0,NULL,1,operations','};']
    imps={name:{'package':d['package'],'version':d['version'],'operation':name,'abi':'bind-c-v1','params':{port:{'list':'i64'}},'returns':{'list':'i64'}}}
    return ('\n'.join(lines)+'\n').encode(),can(imps)
