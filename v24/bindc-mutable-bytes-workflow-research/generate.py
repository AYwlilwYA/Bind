"""Bounded reviewed descriptor to ordinary bind-c-v1 static adapter. This does not grant anything."""
import argparse,hashlib,json,pathlib,re,sys
P=pathlib.Path
def require(x,msg):
    if not x:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def pairs(rows):
    o={}
    for k,v in rows:
        require(k not in o,'duplicate descriptor key');o[k]=v
    return o
def ident(x):return type(x)is str and re.fullmatch('[A-Za-z_][A-Za-z0-9_]{0,63}',x) is not None
T={'int64_t':('i64','BC_I64'),'_Bool':('bool','BC_BOOL')}
def generate(raw,header,source,expected):
    require(len(raw)<=16384 and sha(raw)==expected,'descriptor exact approved identity')
    d=json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
    require(type(d)is dict and set(d)=={'schema','package','version','abi','effect','c_abi','header_sha256','provider_source_sha256','operations'},'descriptor fields')
    require(d['schema']=='bindc-scalar-static-provider-research-v1'and d['abi']=='bind-c-v1'and d['effect']=='external'and d['c_abi']=='sysv-amd64-lp64-c11','actual external legacy ABI only')
    require(type(d['package'])is str and re.fullmatch('[A-Za-z][A-Za-z0-9_.]{0,63}',d['package']) and type(d['version'])is str and re.fullmatch('[1-9][0-9]{0,8}',d['version']),'exact package/version')
    require(len(header)<=65536 and len(source)<=65536 and sha(header)==d['header_sha256'] and sha(source)==d['provider_source_sha256'],'exact independently reviewed C source and header')
    ops=d['operations'];require(type(ops)is list and 1<=len(ops)<=4,'bounded operations')
    lines=['#include "bind_c_abi.h"','#include "scalars.h"','#include <limits.h>','_Static_assert(CHAR_BIT==8 && sizeof(int64_t)==8 && sizeof(_Bool)==1 && sizeof(void*)==8 && sizeof(size_t)==8,"C ABI widths");']
    imps={};symbols=set();entries=[]
    for j,o in enumerate(ops):
        require(type(o)is dict and set(o)=={'id','symbol','ports','returns'} and ident(o['id'])and ident(o['symbol'])and o['id']not in imps and o['symbol']not in symbols and type(o['returns'])is str and o['returns']in T,'operation shape')
        symbols.add(o['symbol']);ps=o['ports'];require(type(ps)is list and 1<=len(ps)<=8,'bounded ports')
        ids=set()
        for p in ps:
            require(type(p)is dict and set(p)=={'id','c_type'}and ident(p['id'])and p['id']not in ids and type(p['c_type'])is str and p['c_type']in T,'physical ordered typed ports')
            ids.add(p['id'])
        ret=o['returns'];porttypes=','.join(p['c_type']for p in ps);sym=o['symbol']
        lines.append(f'_Static_assert(_Generic(&{sym}, {ret} (*)({porttypes}):1, default:0),"exact C function signature");')
        cond=['!a','!r',f'n!={len(ps)}',f'r->kind!={T[ret][1]}']
        for i,p in enumerate(ps):
            cond.append(f'a[{i}].kind!={T[p["c_type"]][1]}')
            if p['c_type']=='_Bool':cond.append(f'(a[{i}].number!=0 && a[{i}].number!=1)')
        args=','.join(f'({p["c_type"]})a[{i}].number'for i,p in enumerate(ps))
        lines += [f'static int invoke_{j}(const BindCArg* a,size_t n,BindCResult* r) {{',f'    if ({" || ".join(cond)}) return BC_BAD_ARGUMENT;',f'    {ret} value={sym}({args});','    r->number=(int64_t)value;','    return BC_OK;','}']
        ports=','.join('{"'+p['id']+'",{'+T[p['c_type']][1]+',NULL,0}}'for p in ps)
        lines.append(f'static const BindCPort ports_{j}[]={{ {ports} }};')
        entries.append('{"'+o['id']+'",'+str(len(ps))+',ports_'+str(j)+',{'+T[ret][1]+',NULL,0},0,invoke_'+str(j)+'}')
        imps[o['id']]={'package':d['package'],'version':d['version'],'operation':o['id'],'abi':'bind-c-v1','params':{p['id']:T[p['c_type']][0]for p in ps},'returns':T[ret][0]}
    lines += ['static const BindCOperation operations[]={'+','.join(entries)+'};','const BindCManifest own_scalar_manifest={',' BIND_C_MAGIC,BIND_C_ABI_VERSION,UINT32_C(0x01020304),sizeof(BindCManifest),sizeof(BindCArg),sizeof(BindCResult),sizeof(void*),sizeof(size_t),sizeof(int64_t),',' "'+d['package']+'","'+d['version']+'",0,NULL,0,NULL,'+str(len(ops))+',operations','};']
    return ('\n'.join(lines)+'\n').encode(),canonical(imps)
if __name__=='__main__':
    require(sys.flags.isolated and not sys.flags.optimize and sys.dont_write_bytecode,'trusted isolated runtime')
    a=argparse.ArgumentParser();a.add_argument('--descriptor',type=P,required=True);a.add_argument('--expected',required=True);a.add_argument('--header',type=P,required=True);a.add_argument('--source',type=P,required=True);a.add_argument('--output',type=P,required=True);x=a.parse_args()
    adapter,imports=generate(x.descriptor.read_bytes(),x.header.read_bytes(),x.source.read_bytes(),x.expected)
    x.output.mkdir(mode=0o700)
    for name,raw in [('adapter.c',adapter),('imports.json',imports)]:
        with (x.output/name).open('xb')as f:f.write(raw)
