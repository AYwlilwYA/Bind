#!/usr/bin/env python3
"""Optional data-only readable draft -> exact existing Bind finite relation request.

No program/source execution, approval, Store access, network or runtime authority.
The actual bind project source-local relation command remains the validator.
"""
import argparse,ast,hashlib,io,json,keyword,math,os,re,stat,sys,tempfile,tokenize
from pathlib import Path
SCHEMA='bind.independent-finite-relation-v1'
MAX_INPUT=16*1024
MAX_EXPR=4096
I64_MIN=-(2**63)
I64_MAX=2**63-1
CAP=64
MAX_NODES=64
MAX_DEPTH=12
IDENT=re.compile(r'[A-Za-z_][A-Za-z0-9_]{0,63}\Z')
RELID=re.compile(r'[A-Za-z0-9_.-]{1,80}\Z')
INT=re.compile(r'-?(?:0|[1-9][0-9]{0,18})\Z')
AXIS=re.compile(r'([A-Za-z_][A-Za-z0-9_]{0,63})\s*=\s*(-?(?:0|[1-9][0-9]{0,18}))\s*\.\.\s*(-?(?:0|[1-9][0-9]{0,18}))\Z')
RESERVED={'result','true','false','and','or','not'}
class Refusal(ValueError):
 def __init__(self,code,msg):super().__init__(msg);self.code=code
def need(ok,code,msg):
 if not ok:raise Refusal(code,msg)
def i64(v):return type(v)is int and I64_MIN<=v<=I64_MAX
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def parse_domain(s):
 d={}
 for part in s.split(','):
  m=AXIS.fullmatch(part.strip());need(m is not None,'E_INPUT','domain axes like price=38..42, tier=1..2 (inclusive decimal signed i64)')
  n,lo,hi=m.groups();need(n not in RESERVED and not keyword.iskeyword(n)and n not in d,'E_INPUT','unique unreserved ASCII domain name: '+n)
  lo,hi=int(lo),int(hi);need(i64(lo)and i64(hi)and lo<=hi,'E_INPUT','domain must be a nonempty signed i64 inclusive range: '+n)
  d[n]={'min':lo,'max':hi}
 need(1<=len(d)<=4,'E_SCOPE','one to four explicit i64 port names required')
 return d
def op(n,*a):return {'op':n,'args':list(a)}
def lit(v):return {'op':'literal','value':v}
def check_tokens(expr):
 # AST alone normalizes some Unicode name spellings. Reject ambiguous tokens
 # before parsing, and every syntax outside decimal/ASCII identifiers/ops.
 need(0<len(expr.encode())<=MAX_EXPR and expr.isascii(),'E_INPUT','bounded ASCII expression required')
 try:tokens=list(tokenize.generate_tokens(io.StringIO(expr).readline))
 except (tokenize.TokenError,IndentationError)as e:raise Refusal('E_INPUT','invalid relation expression tokens')from e
 for t in tokens:
  if t.type in (tokenize.NEWLINE,tokenize.NL,tokenize.ENDMARKER):continue
  if t.type==tokenize.NAME:need(IDENT.fullmatch(t.string) is not None,'E_INPUT','ASCII identifier only');continue
  if t.type==tokenize.NUMBER:need(re.fullmatch(r'(?:0|[1-9][0-9]{0,18})',t.string)is not None,'E_INPUT','decimal integer literal only');continue
  need(t.type==tokenize.OP and t.string in ('(',')','+','-','*','==','!=','<','<=','>','>='),'E_INPUT','unsupported relation token: '+repr(t.string))
def parse_expr(expr,ports,allow_result):
 check_tokens(expr)
 try:tree=ast.parse(expr,mode='eval')
 except (SyntaxError,ValueError,RecursionError)as e:raise Refusal('E_INPUT','invalid restricted relation expression')from e
 # This parses expression syntax only. The AST is always data; never compiled,
 # evaluated as Python, used to import modules, or run through Bind.
 need(sum(1 for _ in ast.walk(tree))<=4*MAX_NODES,'E_RESOURCE','bounded expression AST')
 binary={ast.Add:'add',ast.Sub:'sub',ast.Mult:'mul'}
 compare={ast.Eq:'eq',ast.NotEq:'ne',ast.Lt:'lt',ast.LtE:'le',ast.Gt:'gt',ast.GtE:'ge'}
 result_used=False
 def conv(n,depth=0):
  nonlocal result_used
  need(depth<=MAX_DEPTH,'E_RESOURCE','bounded relation AST depth')
  if isinstance(n,ast.Name):
   if n.id=='true':return lit(True),'bool'
   if n.id=='false':return lit(False),'bool'
   if n.id=='result':
    need(allow_result,'E_INPUT','result is allowed only in must');result_used=True;return {'op':'result'},'int'
   need(n.id in ports,'E_INPUT','unknown or reserved relation input: '+n.id);return {'op':'input','port':n.id},'int'
  if isinstance(n,ast.Constant):
   need(i64(n.value),'E_INPUT','decimal signed i64 literal only; use lowercase true/false');return lit(n.value),'int'
  if isinstance(n,ast.UnaryOp):
   if isinstance(n.op,ast.USub)and isinstance(n.operand,ast.Constant)and type(n.operand.value)is int:
    v=-n.operand.value;need(i64(v),'E_INPUT','signed i64 literal out of range');return lit(v),'int'
   need(isinstance(n.op,ast.Not),'E_INPUT','not or a negative integer literal only')
   a,t=conv(n.operand,depth+1);need(t=='bool','E_TYPE','not requires bool');return op('not',a),'bool'
  if isinstance(n,ast.BinOp):
   need(type(n.op)in binary,'E_INPUT','only +, -, * arithmetic')
   a,t=conv(n.left,depth+1);b,u=conv(n.right,depth+1);need(t==u=='int','E_TYPE','arithmetic requires integers');return op(binary[type(n.op)],a,b),'int'
  if isinstance(n,ast.BoolOp):
   k='and'if isinstance(n.op,ast.And)else 'or'if isinstance(n.op,ast.Or)else None;need(k is not None,'E_INPUT','only and/or')
   vals=[conv(x,depth+1)for x in n.values];need(all(t=='bool'for x,t in vals),'E_TYPE','and/or require bool operands')
   a=vals[0][0]
   for b,t in vals[1:]:a=op(k,a,b)
   return a,'bool'
  if isinstance(n,ast.Compare):
   # Adjacent pair semantics; pure arithmetic operands have no side effects.
   vals=[conv(x,depth+1)for x in [n.left,*n.comparators]]
   need(all(t=='int'for x,t in vals)and all(type(k)in compare for k in n.ops),'E_TYPE','comparisons require integer operands')
   parts=[op(compare[type(k)],vals[j][0],vals[j+1][0])for j,k in enumerate(n.ops)]
   z=parts[0]
   for x in parts[1:]:z=op('and',z,x)
   return z,'bool'
  raise Refusal('E_INPUT','unsupported relation expression; no calls, indexing, attributes, strings, or arbitrary code')
 z,t=conv(tree.body)
 need(t=='bool','E_TYPE','when and must must be boolean expressions')
 return z,result_used
def parse_draft(data):
 need(type(data)is bytes and 0<len(data)<=MAX_INPUT,'E_RESOURCE','bounded readable relation draft')
 try:s=data.decode('utf-8')
 except UnicodeDecodeError as e:raise Refusal('E_INPUT','UTF-8 relation draft required')from e
 need(not s.startswith('\ufeff')and '\x00'not in s,'E_INPUT','no BOM/NUL in relation draft')
 lines=[l.strip()for l in s.split('\n')if l.strip()and not l.lstrip().startswith('#')]
 need(len(lines)==5,'E_INPUT','exact five noncomment lines: relation, reference, domain, when, must')
 fields={}
 for k,line in zip(('relation','reference','domain','when','must'),lines):
  m=re.fullmatch(k+r'\s+(.+)',line);need(m is not None,'E_INPUT','expected '+k+' line');fields[k]=m.group(1)
 need(RELID.fullmatch(fields['relation'])is not None,'E_INPUT','stable ASCII relation id')
 try:reference=json.loads(fields['reference'])
 except ValueError as e:raise Refusal('E_INPUT','reference must be a quoted JSON string')from e
 need(type(reference)is str and 1<=len(reference)<=256 and all(c.isprintable()for c in reference),'E_INPUT','meaningful printable independent reference 1..256 chars')
 d=parse_domain(fields['domain'])
 when,_=parse_expr(fields['when'],d,False);must,used=parse_expr(fields['must'],d,True)
 need(used,'E_TYPE','must must reference actual result')
 total=0
 def bound(x,depth=0):
  nonlocal total
  total+=1;need(total<=MAX_NODES and depth<=MAX_DEPTH,'E_RESOURCE','combined lowered relation tree exceeds actual relation limits (64 nodes, depth12)')
  for y in x.get('args',[]):bound(y,depth+1)
 bound(when);bound(must)
 req={'schema':SCHEMA,'relation_id':fields['relation'],'independent_reference':reference,'domain':d,'when':when,'must':must}
 return req,math.prod(v['max']-v['min']+1 for v in d.values())

def read_exact(p):
 p=p.absolute();need(p.resolve()==p,'E_INPUT','exact regular draft path, no symlink')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode)and 0<a.st_size<=MAX_INPUT,'E_RESOURCE','bounded regular draft file')
  with os.fdopen(fd,'rb',closefd=False)as f:b=f.read(MAX_INPUT+1)
  z=os.fstat(fd);t=p.lstat()
  identity=lambda x:(x.st_dev,x.st_ino,x.st_mode,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
  need(len(b)==a.st_size and identity(a)==identity(z)==identity(t),'E_STALE','draft bytes or identity changed')
  return b
 finally:os.close(fd)
def publish(dst,data):
 p=dst.absolute();need(p.parent.resolve()==p.parent and p.parent.is_dir()and not os.path.lexists(p),'E_OUTPUT','new output in an existing exact directory required')
 fd,tmp=tempfile.mkstemp(prefix='.bind-relation-draft-',dir=p.parent);t=Path(tmp)
 try:
  with os.fdopen(fd,'wb')as f:f.write(data);f.flush();os.fsync(f.fileno())
  os.link(t,p)
 finally:t.unlink()
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 try:
  raw=read_exact(a.input);req,product=parse_draft(raw);data=canon(req);need(read_exact(a.input)==raw,'E_STALE','draft changed before publish')
  publish(a.output,data)
  print(canon({'ok':True,'status':'DRAFT_CREATED_REQUIRES_INDEPENDENT_REVIEW','input_raw_sha256':sha(raw),'request_raw_sha256':sha(data),'request':str(a.output.absolute()),'domain_product_count':product,'domain_limit':CAP,'domain_within_probe_limit':product<=CAP,'approval_granted':False,'runtime_execution':False,'database_write':False,'scope':'data conversion only; original relation check is independent and authoritative'}).decode());return 0
 except (Refusal,OSError,ValueError,RecursionError)as e:
  print(canon({'ok':False,'code':getattr(e,'code','E_OUTPUT'if isinstance(e,OSError)else 'E_INPUT'),'error':str(e)}).decode());return 2
if __name__=='__main__':raise SystemExit(main())
