"""Independent named layout verifier for the schema3 i386 read-only profile.

Type identity lives on stable LayoutIDs; byte offsets are a derived target ABI
projection, never another source of truth. No source parsing or pointer grants.
"""
import re
from typed32 import need, num, valid_id, typename

ABI='i386-sysv-freestanding-v1'
MAX_LAYOUTS=256
MAX_LAYOUT_BYTES=1024*1024
MAX_FIELDS=256
MAX_DEPTH=64
MAX_DATA_BYTES=4*1024*1024

def aligned(n,a):
    need(num(n) and n>=0 and num(a) and a>0 and a&(a-1)==0,'invalid ABI alignment')
    return (n+a-1)&-a

def derive_layouts(decls,abi=ABI):
    need(abi==ABI,'unsupported layout ABI')
    need(isinstance(decls,dict) and 0<len(decls)<=MAX_LAYOUTS and all(valid_id(x) for x in decls),'invalid named layout table')
    done={};heights={};active=set()
    def visit(lid,depth=0):
        need(valid_id(lid) and lid in decls,'unknown LayoutID')
        need(depth<MAX_DEPTH and lid not in active,'recursive/deep by-value layout unsupported')
        if lid in done:
            need(depth+heights[lid]<=MAX_DEPTH,'recursive/deep by-value layout unsupported')
            return done[lid]
        d=decls[lid]
        need(isinstance(d,dict),'invalid layout declaration')
        kind=d.get('kind')
        row={'id':lid,'kind':kind,'abi':abi,'endian':'little'}
        active.add(lid);height=1
        if kind=='scalar':
            need(set(d)=={'kind','type'},'invalid scalar layout fields')
            t=typename(d['type'])
            size=align=1 if t=='bool' else 4
            row['type']=d['type']
        elif kind=='struct':
            need(set(d)=={'kind','fields'},'invalid struct layout fields')
            fields=d['fields']
            need(isinstance(fields,list) and 0<len(fields)<=MAX_FIELDS,'invalid ordered struct fields')
            seen=set();off=0;align=1;rows=[]
            for f in fields:
                need(isinstance(f,dict) and set(f)=={'id','layout'} and valid_id(f['id']) and f['id'] not in seen,'invalid/duplicate stable FieldID')
                seen.add(f['id']);child=visit(f['layout'],depth+1);height=max(height,1+heights[f['layout']])
                off=aligned(off,child['align_bytes'])
                rows.append({'id':f['id'],'layout_id':f['layout'],'offset_bytes':off})
                off+=child['size_bytes'];align=max(align,child['align_bytes'])
                need(off<=MAX_LAYOUT_BYTES,'layout byte bound')
            size=aligned(off,align);row['fields']=rows
        elif kind=='array':
            need(set(d)=={'kind','element','length'} and num(d['length']) and d['length']>0,'invalid fixed array length')
            child=visit(d['element'],depth+1);align=child['align_bytes'];height=1+heights[d['element']]
            stride=aligned(child['size_bytes'],align);size=d['length']*stride
            row.update(element_layout=d['element'],length=d['length'],stride_bytes=stride)
        else:need(False,'unknown layout kind')
        need(0<size<=MAX_LAYOUT_BYTES,'layout byte bound')
        need(depth+height<=MAX_DEPTH,'recursive/deep by-value layout unsupported')
        row.update(size_bytes=size,align_bytes=align);active.remove(lid);done[lid]=row;heights[lid]=height
        return row
    return [visit(lid) for lid in sorted(decls)]

def verify_layouts(rows,abi=ABI):
    need(isinstance(rows,list) and 0<len(rows)<=MAX_LAYOUTS,'invalid checked layout table')
    decls={}
    common={'id','kind','abi','size_bytes','align_bytes','endian'}
    for r in rows:
        need(isinstance(r,dict) and valid_id(r.get('id')) and r['id'] not in decls,'invalid/duplicate checked LayoutID')
        need(r.get('abi')==abi and abi==ABI and r.get('endian')=='little' and num(r.get('size_bytes')) and num(r.get('align_bytes')),'invalid layout ABI fields')
        lid=r['id'];kind=r.get('kind')
        if kind=='scalar':
            need(set(r)==common|{'type'},'invalid checked scalar layout fields')
            decls[lid]={'kind':kind,'type':r['type']}
        elif kind=='struct':
            need(set(r)==common|{'fields'} and isinstance(r['fields'],list),'invalid checked struct layout fields')
            fields=[]
            for f in r['fields']:
                need(isinstance(f,dict) and set(f)=={'id','layout_id','offset_bytes'} and num(f['offset_bytes']),'invalid checked FieldID/offset')
                fields.append({'id':f['id'],'layout':f['layout_id']})
            decls[lid]={'kind':kind,'fields':fields}
        elif kind=='array':
            need(set(r)==common|{'element_layout','length','stride_bytes'} and num(r['stride_bytes']),'invalid checked array layout fields')
            decls[lid]={'kind':kind,'element':r['element_layout'],'length':r['length']}
        else:need(False,'unknown checked layout kind')
    expected=derive_layouts(decls,abi)
    need(rows==expected,'checked layout table differs from independent ABI calculation')
    return {r['id']:r for r in expected}

def verify_data(rows,layouts):
    need(isinstance(rows,list) and len(rows)<=MAX_LAYOUTS,'invalid static data table')
    ids=[];total=0
    for r in rows:
        need(isinstance(r,dict) and set(r)=={'id','layout_id','storage','bytes_hex'} and valid_id(r['id']) and valid_id(r['layout_id']) and r['layout_id'] in layouts and r['storage']=='readonly','invalid static data region')
        ids.append(r['id']);l=layouts[r['layout_id']];s=r['bytes_hex']
        need(isinstance(s,str) and len(s)==2*l['size_bytes'] and re.fullmatch('[0-9a-f]*',s) is not None,'invalid static data bytes/layout')
        total+=l['size_bytes'];need(total<=MAX_DATA_BYTES,'static data byte bound')
        # This source profile initializes only scalar or flat scalar
        # arrays. Reject compound data before traversing or allocating an
        # attacker-controlled expanded array of subobjects.
        scalar=l if l['kind']=='scalar' else layouts[l['element_layout']] if l['kind']=='array' else None
        need(scalar is not None and scalar['kind']=='scalar','unsupported static initializer representation')
        if typename(scalar['type'])=='bool':
            need(all(x in (0,1) for x in bytes.fromhex(s)),'invalid static Bool representation')
    need(ids==sorted(set(ids)),'duplicate/noncanonical static region ID order')
    return rows
