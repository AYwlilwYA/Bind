"""Own synthetic expectations, independent of generated parser source.
Importing this file only declares fixtures; no Bind invocation or file I/O.
A future checked harness may use valid_cases(), invalid_cases(), medium_case().
"""
import csv, io
BOM=b'\xef\xbb\xbf'
def valid_cases():
 return [
 ('empty',b'',[]),
 ('bom_only',BOM,[]),
 ('one_blank',b'\n',[['']]),
 ('two_blank',b'\n\n',[[''],['']]),
 ('final_comma',b'a,',[['a','']]),
 ('only_comma',b',',[['','']]),
 ('empty_quote',b'""',[['']]),
 ('escaped_quote',b'""""',[['"']]),
 ('no_final_lf',b'a,b',[['a','b']]),
 ('crlf',b'a,b\r\nc,d\r\n',[['a','b'],['c','d']]),
 ('quoted_newline',b'"a\r\nb",c\n',[['a\r\nb','c']]),
 ('quoted_bare_cr',b'"a\rb"',[['a\rb']]),
 ('escaped_quote_and_crlf',b'"a""b",c\r\n',[['a"b','c']]),
 ('split_unicode',(BOM+'中文,"😀"\n'.encode()),[['中文','😀']]),
 ('later_bom',BOM+b'a\n'+BOM+b'b\n',[['a'],['\ufeffb']]),
 ('leading_bom_in_quote',b'"'+BOM+b'x"',[['\ufeffx']]),
 ('exact_columns',b','*1023,[['']*1024]),
 ('exact_row_field',b'a'*65536,[['a'*65536]]),
 ('exact_row_with_lf',b'a'*65535+b'\n',[['a'*65535]])]
def partitions(raw):
 # Every single split for small examples; never materialize large O(n^2) fixtures.
 if len(raw)<=32:
  for i in range(len(raw)+1):yield (f'split-{i}',[raw[:i],raw[i:]])
 for step in (1,2,3,7,127,4096):
  if len(raw)>2048 and step<127:continue
  yield (f'chunk-{step}',[raw[i:i+step] for i in range(0,len(raw),step)])
def assert_secondary_reference(raw,expected):
 if not raw or raw==BOM:return expected==[]
 # csv.reader treats blank physical line as [] instead of old Bind ['']; normalize
 # only that exact dialect difference; no malformed-input expectations derived here.
 text=raw.decode('utf-8-sig')
 got=[row if row else [''] for row in csv.reader(io.StringIO(text,newline=''),strict=True)]
 return got==expected
def invalid_cases():
 # Exact first failure by existing documented UTF8 event/CSV grammar order.
 # Error result of a call has no rows or successor. Prefix expectations explicitly separate.
 return [
 ('unexpected_quote',[b'abc"'], 'feed',('UnexpectedQuote',{'offset':3}),[]),
 ('after_quote',[b'"a"x'], 'feed',('AfterQuote',{'offset':3}),[]),
 ('bare_cr_next',[b'a\r',b'x'],'feed',('BareCR',{'offset':1}),[]),
 ('bare_cr_eof',[b'a\r'],'finish',('BareCR',{'offset':1}),[]),
 ('unterminated',[b'"a'],'finish',('UnterminatedQuote',{'offset':2,'opening':0}),[]),
 ('nul_unquoted',[b'a\x00'],'feed',('NulByte',{'offset':1}),[]),
 ('nul_quoted',[b'"a\x00'],'feed',('NulByte',{'offset':2}),[]),
 ('malformed_lead',[b'\xc0'],'feed',('Encoding',{'begin':0,'end':1,'offset':0,'kind':('InvalidUtf8','lead')}),[]),
 ('truncated_utf8',[b'a\xe2\x82'],'finish',('Encoding',{'begin':1,'end':3,'offset':1,'kind':('InvalidUtf8','truncated')}),[]),
 ('negative_byte',[[97,-1]],'feed',('Encoding',{'begin':1,'end':2,'offset':1,'kind':('ByteOutOfRange',-1)}),[]),
 ('byte_256',[[256]],'feed',('Encoding',{'begin':0,'end':1,'offset':0,'kind':('ByteOutOfRange',256)}),[]),
 ('syntax_before_bad_utf8',[b'a"\xc0'],'feed',('UnexpectedQuote',{'offset':1}),[]),
 ('earlier_successful_batch',[b'a\n',b'b"'],'feed',('UnexpectedQuote',{'offset':3}),[['a']]),
 ('same_call_atomic',[b'a\nb"'],'feed',('UnexpectedQuote',{'offset':3}),[]),
 ('column_over',[b','*1024],'feed',('ColumnLimit',{'offset':1023,'limit':1024}),[]),
 ('row_over',[b'a'*4096]*16+[b'a'],'feed',('RowLimit',{'offset':65536,'limit':65536}),[]),
 ('chunk_over',[b'a'*4097],'feed',('ChunkLimit',{'actual':4097,'limit':4096}),[])]
def medium_case():
 # Expected logical records are constructed directly, independently of CSV serialization.
 logical=[]
 subtotal=0
 for i in range(1,3073):
  quantity=1+i%7; cents=100+i%31
  logical.append([str(i),f'客户 {i} "A"\n第二行😀',str(quantity),str(cents)])
  subtotal+=quantity*cents
 # Independent serializer, not a model of the Bind scanner.
 sink=io.StringIO(newline='')
 writer=csv.writer(sink,lineterminator='\r\n')
 writer.writerows(logical)
 raw=BOM+sink.getvalue().encode('utf-8')
 assert len(raw)>65536
 return raw,logical,{'count':3072,'total_cents':subtotal}
# Extra type-correct state controls: (name, genuine prefix feed bytes, mutation, diagnostic).
# Empty prefix means genuine start; nonempty means use state from successful feed.
STATE_CONTROLS=[
 ('bad_mode',b'',{'mode':9},'state_bounds'),
 ('negative_scan',b'',{'scan_offset':-1},'offset'),
 ('bad_row_offset',b'',{'row_start':1},'row_bounds'),
 ('invalid_field',b'a',{'field':[-1]},'field_encoding'),
 ('forged_nul',b'a',{'field':[0]},'field_dialect'),
 ('opening_inactive',b'',{'opening':0},'opening_inactive'),
 ('cr_inactive',b'',{'cr':0},'cr_inactive'),
 ('pending_flag',b'',{'pending_row':True},'pending_row'),
]
