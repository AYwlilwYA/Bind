"""Research extension: exact signed-int32 field add/sub/mul, no promotions."""
import hashlib,pathlib,sys,json,types
P=pathlib.Path;HOST=P(__file__).resolve().parent
def need(ok,msg):
    if not ok:raise ValueError(msg)
def edit(s,a,b):
    need(s.count(a)==1,'exact public original source anchor differs');return s.replace(a,b)
def load():
    p=HOST/'c_mixed_record.py'
    need(p.is_file()and not p.is_symlink()and hashlib.sha256(p.read_bytes()).hexdigest()=='12f73766c2851fbf1dd6b2502d43f80b9998eeba78456468bf177d58a0ce4e20','exact original mixed-field candidate differs')
    s=p.read_text()
    s=edit(s,'  elif isinstance(n,A.BinaryOp):""")','''  elif isinstance(n,A.BinaryOp)and want=='int':
   ops={'+':'add','-':'sub','*':'mul'}
   need(n.op in ops,'E_SCOPE','closed signed int32 field add/sub/mul only')
   x,t={'op':'int_binary','operator':ops[n.op],'overflow':'checked','args':[self.expr(n.left,'int'),self.expr(n.right,'int')]},'int'
  elif isinstance(n,A.BinaryOp):""")''')
    s=edit(s,"'research_candidate':'mixed-signed-long-int-record'","'research_candidate':'mixed-signed-long-int-record-checked-arithmetic'")
    m=types.ModuleType('exact_mixed_arithmetic_candidate');m.__file__=str(p)
    exec(compile(s,str(p),'exec'),m.__dict__);return m
if __name__=='__main__':
    try:
        need(len(sys.argv)==6,'usage: KIT MANIFEST TARGET_PACKAGE TARGET_VERSION NEW_OUT')
        print(json.dumps(load().run(P(sys.argv[1]),P(sys.argv[2]),sys.argv[3],sys.argv[4],P(sys.argv[5])),sort_keys=True))
    except Exception as e:
        print(json.dumps({'ok':False,'error':str(e),'published':False,'scope':'research same-width int32 field add/sub/mul; no implicit promotion, reverse, or ABI'},sort_keys=True));sys.exit(1)
