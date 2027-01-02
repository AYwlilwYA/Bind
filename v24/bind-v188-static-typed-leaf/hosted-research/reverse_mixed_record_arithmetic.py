"""Research inverse of one existing checked i32 field arithmetic literal operand."""
import hashlib,json,pathlib,sys,types
P=pathlib.Path;HOST=P(__file__).resolve().parent
def need(ok,msg):
    if not ok:raise ValueError(msg)
def edit(s,a,b):
    need(s.count(a)==1,'exact public original source anchor differs');return s.replace(a,b)
def is_i32_binary(x):
    return isinstance(x,dict)and set(x)=={'op','operator','overflow','args'}and x['op']=='int_binary'and x['operator']in('add','sub','mul')and x['overflow']=='checked'and isinstance(x['args'],list)and len(x['args'])==2
def load():
    p=HOST/'reverse_mixed_record.py'
    need(p.is_file()and not p.is_symlink()and hashlib.sha256(p.read_bytes()).hexdigest()=='d8c201913436e948365c0d0ce8a603964a19b5a0ef5cbe9f14980866d9a1cb05','exact original mixed inverse differs')
    s=p.read_text()
    s=edit(s,"  if x.get('op')=='cast_int':",'''  if x.get('op')=='int_binary':
   def is_i32_expr(a):
    if valid32(a):return True
    f=self.field(a)
    if f:return f[1]['scalar']=='int'and f[2]is None
    return is_i32_binary(a)and all(is_i32_expr(b)for b in a['args'])
   need(is_i32_binary(x)and is_i32_expr(x),'E_TYPE','exact checked signed int32 field arithmetic operands')
   syms={'add':'+','sub':'-','mul':'*'}
   return '('+self.expr(x['args'][0])+' '+syms[x['operator']]+' '+self.expr(x['args'][1])+')'
  if x.get('op')=='cast_int':''')
    s=edit(s,"m.valid32=valid32\n    exec(compile(s,str(p),'exec'),m.__dict__);E.Emit=m.Emit","m.valid32=valid32;m.is_i32_binary=is_i32_binary\n    exec(compile(s,str(p),'exec'),m.__dict__);E.Emit=m.Emit")
    s=edit(s,"p=root/'c_mixed_record.py';pin(p,'12f73766c2851fbf1dd6b2502d43f80b9998eeba78456468bf177d58a0ce4e20')","p=root/'c_mixed_record_arithmetic.py';pin(p,'5920783b01f47726eb48eedc60678681822f7453fc298f90ee35f120dfe46721')")
    s=edit(s,"    s=edit(s,\"fields=o['struct']['fields'];","    s=edit(s,\";E=m.load(k)\",\";E=m.load().load(k)\")\n    s=edit(s,\"fields=o['struct']['fields'];")
    s=edit(s,"    s=edit(s,\"if new_expr==get(old,path)or not scalar(new_expr,field_ids):continue\",\"if path[-1]not in int_fields or new_expr==get(old,path)or not valid32(get(old,path))or not valid32(new_expr):continue\")",'''    s=edit(s,"for path in slots(f['body'],['packages',i,'defs',n,'body']):","for path in (p0+['args',j]for p0 in slots(f['body'],['packages',i,'defs',n,'body'])if p0[-1]in int_fields and is_i32_binary(get(old,p0))for j in (0,1)if valid32(get(old,p0)['args'][j])):")
    s=edit(s,"if new_expr==get(old,path)or not scalar(new_expr,field_ids):continue","if new_expr==get(old,path)or not valid32(new_expr):continue")
    s=edit(s,"'field_id':path[-1]","'field_id':path[-3]")''')
    s=edit(s,"only one existing signed int32 named-field assignment literal may change; all other graph bytes must match","only one existing checked signed int32 field arithmetic literal operand may change; all other graph bytes must match")
    s=edit(s,"research mixed signed-long/signed-int record explicit manifest revalidation and one existing signed int32 field constant edit","research mixed signed-long/signed-int record explicit manifest revalidation and one existing checked signed int32 field arithmetic literal operand edit")
    s=edit(s,"m.install_emitter=install_emitter;m.valid32=valid32","m.install_emitter=install_emitter;m.valid32=valid32;m.is_i32_binary=is_i32_binary")
    m=types.ModuleType('exact_mixed_arithmetic_reverse');m.__file__=str(p);m.is_i32_binary=is_i32_binary
    exec(compile(s,str(p),'exec'),m.__dict__);return m
if __name__=='__main__':
    try:
        need(len(sys.argv)==8,'usage: KIT MANIFEST PREFIX VERSION CHECKED_BASE DETACHED_NEW NEW_EXTERNAL_C_DIR')
        print(json.dumps(load().load().run(P(sys.argv[1]),P(sys.argv[2]),sys.argv[3],sys.argv[4],P(sys.argv[5]),P(sys.argv[6]),P(sys.argv[7])),sort_keys=True))
    except Exception as e:
        print(json.dumps({'ok':False,'error':str(e),'published':False,'scope':'research exact i32 arithmetic literal inverse only; failed local artifacts retained'},sort_keys=True));sys.exit(1)
