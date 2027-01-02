#!/usr/bin/env python3
"""Expand fresh direct-return variant(tag,payload) into the existing explicit
three-argument Bind draft syntax. No accepted graph read/edit, checker result,
approval, or execution. Original file bytes/comments are never rewritten.
"""
import argparse,ast,hashlib,io,json,os,stat,tokenize
from pathlib import Path
LIMIT=1024*1024
MAX_DESCRIPTOR=65536
class Refusal(ValueError):
 def __init__(self,code,error):self.code=code;super().__init__(error)
def need(ok,code,error):
 if not ok:raise Refusal(code,error)
def H(b):return hashlib.sha256(b).hexdigest()
def C(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()

def closed_type(node,depth=0):
 need(depth<=32,'E_RESOURCE','bounded closed type nesting')
 if isinstance(node,ast.Constant):
  need(type(node.value)is str and node.value in ('i64','bool','text','unit'),'E_SCOPE','closed ordinary scalar type required, not Any or a type variable')
  return node.value
 need(isinstance(node,ast.Dict)and len(node.keys)==1,'E_SCOPE','exact explicit closed descriptor required')
 k,v=node.keys[0],node.values[0]
 need(isinstance(k,ast.Constant)and type(k.value)is str,'E_SCOPE','literal type constructor required')
 name=k.value
 if name in ('list','map'):return {name:closed_type(v,depth+1)}
 need(name in ('record','sum') and isinstance(v,ast.Dict) and 1<=len(v.keys)<=128,'E_SCOPE','bounded closed record/sum type descriptor')
 out={}
 for key,item in zip(v.keys,v.values):
  need(isinstance(key,ast.Constant)and type(key.value)is str and 0<len(key.value)<=128 and key.value not in out,'E_TYPE','distinct explicit record field / Sum tag required')
  out[key.value]=closed_type(item,depth+1)
 return {name:out}

def normalize(raw):
 need(type(raw)is bytes and 0<len(raw)<=LIMIT,'E_RESOURCE','bounded nonempty fresh draft')
 try:
  text=raw.decode('utf-8');tree=ast.parse(text)
  toks=list(tokenize.tokenize(io.BytesIO(raw).readline))
 except (UnicodeError,SyntaxError,RecursionError,tokenize.TokenError,IndentationError)as e:raise Refusal('E_TEXT','invalid fresh UTF-8 draft: '+str(e))from e
 need(toks and toks[0].type==tokenize.ENCODING and toks[0].string in ('utf-8','utf8')and not raw.startswith(b'\xef\xbb\xbf'),'E_TEXT','explicit ordinary UTF-8 draft required')
 need(sum(1 for _ in ast.walk(tree))<=20000,'E_RESOURCE','bounded draft AST')
 need(any(isinstance(n,ast.FunctionDef)for n in tree.body) and all(isinstance(n,ast.FunctionDef)or (isinstance(n,ast.Expr)and isinstance(n.value,ast.Call)and isinstance(n.value.func,ast.Name)and n.value.func.id=='use')for n in tree.body),'E_SCOPE','ordinary fresh def and explicit use declarations only')

 # Python AST columns are UTF-8 bytes, tokenize columns are Unicode characters.
 # Cross-pin both coordinates; preserve original CRLF/newlines/comments/spacing.
 lines=raw.splitlines(keepends=True);starts=[];i=0
 for line in lines:starts.append(i);i+=len(line)
 def off(r,col,char_column=False):
  need(1<=r<=len(lines),'E_TEXT','unmapped source line')
  if char_column:col=len(lines[r-1].decode('utf-8')[:col].encode('utf-8'))
  return starts[r-1]+col
 def named(n,name):
  return isinstance(n,ast.Name)and n.id==name and n.lineno==n.end_lineno and raw[off(n.lineno,n.col_offset):off(n.end_lineno,n.end_col_offset)]==name.encode()
 tokindex={}
 for k,t in enumerate(toks):
  if t.type==tokenize.NAME:
   tokindex[off(*t.start,char_column=True)]=k
 # Only actual ordinary top-level functions and their directly returned
 # expression are eligible, including returns beneath ordinary if/while/match.
 # Nested functions or classes are not fresh-draft scope.
 direct={}
 for fn in tree.body:
  if not isinstance(fn,ast.FunctionDef):continue
  for n in ast.walk(fn):
   if n is not fn and isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef,ast.Lambda)):
    raise Refusal('E_SCOPE','no nested function/class/lambda in this fresh draft adapter')
  for n in ast.walk(fn):
   if isinstance(n,ast.Return)and isinstance(n.value,ast.Call):
    v=n.value
    if isinstance(v.func,ast.Name)and v.func.id=='variant'and len(v.args)==2:
     direct[id(v)]=(fn,v)
 # Reject *all* two-argument variant uses not in those direct returns. Do not
 # silently let an unsupported shorthand through because of its nesting.
 calls=[n for n in ast.walk(tree)if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='variant'and len(n.args)==2]
 need(len(calls)==len(direct)and all(id(v)in direct for v in calls),'E_SCOPE','two-argument variant only allowed in direct ordinary return')
 insertions=[];total=0
 for fn,v in direct.values():
  need(named(v.func,'variant') and not v.keywords and not any(isinstance(q,ast.Starred)for q in v.args),'E_TEXT','exact ASCII variant(tag,payload) without keywords/starred arguments required')
  a=fn.returns
  need(isinstance(a,ast.Call)and named(a.func,'Type')and len(a.args)==1 and not a.keywords,'E_SCOPE','shorthand requires the same function explicitly declares Type(closed Sum descriptor); no inferred or foreign alias type')
  t=closed_type(a.args[0]);need(type(t)is dict and set(t)=={'sum'},'E_SCOPE','exact closed Sum return declaration required')
  tag=v.args[0];need(isinstance(tag,ast.Constant)and type(tag.value)is str and tag.value in t['sum'],'E_TYPE','explicit declared Sum tag required')
  descriptor=repr(t).encode('utf-8')
  need(len(C(t))<=MAX_DESCRIPTOR and len(descriptor)<=MAX_DESCRIPTOR,'E_RESOURCE','bounded declared type descriptor')
  # Insert just after the real opening parenthesis, not at the AST arg start
  # (parenthesized argument, preceding comment and multiline forms matter).
  k=tokindex.get(off(v.func.lineno,v.func.col_offset))
  need(k is not None and toks[k].string=='variant' and k+1<len(toks) and toks[k+1].type==tokenize.OP and toks[k+1].string=='(','E_TEXT','cannot identify exact direct variant opening delimiter; use explicit three-argument syntax')
  pos=off(*toks[k+1].end,char_column=True);ins=descriptor+b', '
  need(raw[pos-1:pos]==b'(','E_TEXT','exact insertion delimiter')
  total+=len(ins);need(total<=LIMIT and len(raw)+total<=LIMIT,'E_RESOURCE','bounded fresh draft expansion')
  insertions.append((pos,ins,fn.name,H(C(t)),tag.value,a.lineno,a.col_offset))
  # Independent expected AST: mechanical one-argument insertion, then compare
  # with reparsed expanded original text. No evaluation or payload rewrite.
  v.args.insert(0,ast.parse(descriptor.decode('utf-8'),mode='eval').body)
 positions=[r[0]for r in insertions];need(len(positions)==len(set(positions)),'E_TEXT','ambiguous variant insertion positions')
 chunks=[];q=0;spans=[];extra=0
 for pos,ins,fn,h,tag,line,col in sorted(insertions):
  chunks += [raw[q:pos],ins]
  spans.append({'input_byte_offset':pos,'output_byte_offset':pos+extra,'inserted_bytes':len(ins),'function':fn,'declared_type_sha256':h,'type_origin':'same_function_explicit_return_Type','declaration_line':line,'declaration_utf8_column':col,'tag':tag})
  q=pos;extra+=len(ins)
 chunks.append(raw[q:]);expanded=b''.join(chunks)
 try:actual=ast.parse(expanded.decode('utf-8'))
 except (UnicodeError,SyntaxError,RecursionError)as e:raise Refusal('E_TEXT','expanded draft did not reparse')from e
 need(ast.dump(actual,include_attributes=False)==ast.dump(tree,include_attributes=False),'E_DIFF','normalization changed AST outside exact declared type argument insertion')
 # All non-inserted bytes are exactly original, including every comment.
 restored=expanded
 for span in reversed(spans):
  q=span['output_byte_offset'];n=span['inserted_bytes'];restored=restored[:q]+restored[q+n:]
 need(restored==raw,'E_DIFF','original source bytes not fully recoverable')
 return expanded,spans

def capture(p):
 st=p.lstat();need(p.resolve()==p and stat.S_ISREG(st.st_mode)and st.st_nlink==1 and 0<st.st_size<=LIMIT,'E_INPUT','exact bounded regular fresh input, no symlink or hard link')
 b=p.read_bytes();t=p.lstat();key=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mode,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink)
 need(key(st)==key(t)and len(b)==st.st_size,'E_STALE','draft changed during capture')
 return b,key(st)

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
 try:
  src=a.input.absolute();dst=a.output.absolute()
  need(src!=dst and dst.parent.resolve()==dst.parent and dst.parent.is_dir() and not os.path.lexists(dst),'E_OUTPUT','new exact output path required; never replace input or existing file')
  raw,ident=capture(src);expanded,spans=normalize(raw)
  need(capture(src)==(raw,ident),'E_STALE','original fresh draft changed before write')
  with dst.open('xb')as f:f.write(expanded)
  need(capture(src)==(raw,ident) and capture(dst)[0]==expanded,'E_STALE','fresh source/output changed; do not use unconfirmed output')
  print(json.dumps({'ok':True,'scope':'fresh_draft_normalization_only','input_sha256':H(raw),'output_sha256':H(expanded),'original_source_bytes':len(raw),'expanded_source_bytes':len(expanded),'direct_return_insertions':spans,'all_original_bytes_preserved':True,'original_graph_accessed':False,'approval_granted':False,'checker_executed':False,'output':str(dst)},ensure_ascii=False))
  return 0
 except (Refusal,OSError,ValueError,RecursionError)as e:
  print(json.dumps({'ok':False,'code':getattr(e,'code','E_INPUT'),'error':str(e),'approval_granted':False,'checker_executed':False},ensure_ascii=False))
  return 2
if __name__=='__main__':raise SystemExit(main())
