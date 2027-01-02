"""Research mixed i32/i64 record inverse; exact one i32 constant field update."""
import hashlib,json,pathlib,sys,types,re
P=pathlib.Path;HOST=P(__file__).resolve().parent
I32={'kind':'int','bits':32,'signed':True}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def pin(p,sha):
    need(p.is_file()and not p.is_symlink()and hashlib.sha256(p.read_bytes()).hexdigest()==sha,'exact original source differs: '+p.name)
def edit(s,a,b):
    need(s.count(a)==1,'exact original source anchor differs');return s.replace(a,b)
def valid32(v):
    if not isinstance(v,dict)or set(v)!={'op','type','bits_hex'}or v['op']!='const_int'or v['type']!=I32:return False
    if not isinstance(v['bits_hex'],str)or not re.fullmatch('[0-9a-f]{8}',v['bits_hex']):return False
    # Decimal literal -2147483648 has a C long token; original mixed forward refuses it.
    return v['bits_hex']!='80000000'
def install_emitter(E,k):
    p=k/'bind-c-embedded-array-v167/embedded_c_reverse.py'
    pin(p,'01f890da6745814eba8128e976fee6c976614543485bc311a8fdf9be20b37669')
    s=p.read_text()
    s=edit(s,"class Emit:",'''def literal32(x):
 need(valid32(x),'E_TYPE','exact signed int32 decimal projection range')
 v=int(x['bits_hex'],16);return str(v if v<(1<<31)else v-(1<<32))
class Emit:''')
    s=edit(s,"  if x.get('op')=='const':return literal(x)",'''  if x.get('op')=='const':return literal(x)
  if x.get('op')=='const_int':return literal32(x)
  if x.get('op')=='cast_int':
   need(set(x)=={'op','to','mode','value'}and x['to']=='i64'and x['mode']=='checked','E_TYPE','exact explicit checked signed int field widening')
   f=self.field(x['value']);need(f and f[1]['scalar']=='int'and f[2]is None,'E_TYPE','only actual signed int field read may widen')
   return '(long)'+self.expr(x['value'])''')
    s=edit(s,"for f in self.st['fields']:lines.append('    long '+f['name']+('['+str(f['extent'])+']'if f['extent']else '')+';')","for f in self.st['fields']:lines.append('    '+f['scalar']+' '+f['name']+';')")
    s=edit(s,"else:vals.append(literal(x))","else:vals.append(literal32(x)if fld['scalar']=='int'else literal(x))")
    m=types.ModuleType('exact_mixed_reverse_emitter');m.__file__=str(p);m.valid32=valid32
    exec(compile(s,str(p),'exec'),m.__dict__);E.Emit=m.Emit
def load():
    p=HOST/'reverse_pure_record_manifest.py';pin(p,'06e834e19f1f8fec1e5a5f26350d9b5df36e6276557eb89f1cd414955d403b3f')
    s=p.read_text()
    s=edit(s,"p=root/'c_pure_record.py';pin(p,'7237dd67a8f7c4b7286f7651439d9b29d9f1fc0d14823ec38db03d3b7c05919f')","p=root/'c_mixed_record.py';pin(p,'12f73766c2851fbf1dd6b2502d43f80b9998eeba78456468bf177d58a0ce4e20')")
    s=edit(s,"fields=o['struct']['fields'];need(fields and all(f['extent']==0 for f in fields),'only pure signed-long fields')","fields=o['struct']['fields'];need(fields and all(f['extent']==0 for f in fields)and set(f['scalar']for f in fields)=={'long','int'},'only scalar signed-long/signed-int mixed fields')")
    s=edit(s,"def select_delta(old,new,field_ids):","def select_delta(old,new,field_ids,int_fields):")
    s=edit(s,"if new_expr==get(old,path)or not scalar(new_expr,field_ids):continue","if path[-1]not in int_fields or new_expr==get(old,path)or not valid32(get(old,path))or not valid32(new_expr):continue")
    s=edit(s,"only one existing scalar named-field assignment expression may change; all other graph bytes must match","only one existing signed int32 named-field assignment literal may change; all other graph bytes must match")
    s=edit(s,"delta=select_delta(bw,w,{f['id']for f in fields})","delta=select_delta(bw,w,{f['id']for f in fields},{f['id']for f in fields if f['scalar']=='int'})")
    s=edit(s,"files,generated_manifest=E.Emit(w,o).emit()","install_emitter(E,k);files,generated_manifest=E.Emit(w,o).emit()")
    s=edit(s,"research pure signed-long record explicit manifest revalidation and one existing scalar field expression edit","research mixed signed-long/signed-int record explicit manifest revalidation and one existing signed int32 field constant edit")
    m=types.ModuleType('exact_mixed_revision');m.__file__=str(p);m.install_emitter=install_emitter;m.valid32=valid32
    exec(compile(s,str(p),'exec'),m.__dict__);return m
if __name__=='__main__':
    try:
        need(len(sys.argv)==8,'usage: KIT MANIFEST PREFIX VERSION CHECKED_BASE DETACHED_NEW NEW_EXTERNAL_C_DIR')
        print(json.dumps(load().run(P(sys.argv[1]),P(sys.argv[2]),sys.argv[3],sys.argv[4],P(sys.argv[5]),P(sys.argv[6]),P(sys.argv[7])),sort_keys=True))
    except Exception as e:
        print(json.dumps({'ok':False,'error':str(e),'published':False,'scope':'research explicit mixed record inverse only; failed local artifacts retained'},sort_keys=True));sys.exit(1)
