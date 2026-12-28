"""Real CLI round trip, GCC execution, Bind VM and independent negative tests."""
import sys,json,pathlib,tempfile,subprocess,os,copy,time,statistics,re
from bridge import *
O=H/'evidence';O.mkdir(exist_ok=True)
addsrc='''#include <stdint.h>
/* add two signed integers; user note retained as metadata */
int64_t add(int64_t left,int64_t right){return left + right;}
'''
cli=[sys.executable,str(H/'bridge.py')]
def run(args,ok=True):
 r=subprocess.run(list(map(str,args)),cwd=ROOT,text=True,capture_output=True,timeout=60);o=json.loads(r.stdout);assert o.get('ok')==ok,(args,o,r.stderr);return o

def native_build(c,m,folder):
 cpath=folder/'projection.c';cpath.write_text(c);driver=folder/'driver.c';lines=['#include <stdio.h>','#include <stdlib.h>','#include <string.h>','#include "projection.c"','int main(int argc,char **argv) {','    if(argc<2)return 3;']
 for name,e in m['functions'].items():
  ps=e['ports'];args=[]
  for i,p in enumerate(ps): args.append(('(bool)strtoll' if p['type']=='bool' else '(int64_t)strtoll')+'(argv['+str(2+i)+'],NULL,10)')
  lines.append('    if(!strcmp(argv[1],'+json.dumps(name)+') && argc=='+str(len(ps)+2)+') {');f=name+'('+','.join(args)+')';lines.append('        printf("%lld\\n",(long long)'+f+');return 0; }')
 lines+=['    return 3;','}'];driver.write_text('\n'.join(lines)+'\n');elf=folder/'test.elf';r=subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-I'+str(H),str(driver),'-o',str(elf)],capture_output=True,text=True,timeout=60,env={**os.environ,'TMPDIR':str(folder)});assert r.returncode==0,r.stderr;return elf

def vm(g,entry,args,folder):
 p=folder/'vm.json';write(p,g);r=subprocess.run([str(BIN),'run',str(p),'--entry',entry,'--args',canon(args).decode()],capture_output=True,text=True,timeout=20);o=json.loads(r.stdout);return o['value'] if o.get('ok') else o['code']
def actual(g,fn,args,m,elf,folder):
 name,meta=next((k,x) for k,x in m['functions'].items() if x['id']==fn);r=subprocess.run([str(elf),name,*[str(int(args[p['id']])) for p in meta['ports']]],capture_output=True,text=True,timeout=10);val=bool(int(r.stdout)) if meta['returns']=='bool' and r.returncode==0 else int(r.stdout) if r.returncode==0 else r.stderr.strip();ref=vm(g,fn,args,folder);assert val==ref,(fn,args,val,ref);return val

def projection_fixture(label,g,tests,folder,result):
 gp=folder/'source.json';write(gp,g);cpath=folder/'translated.c';mp=folder/'map.json';back=folder/'back.json';notes=folder/'notes.json';run([*cli,'to-c',gp,'--out',cpath,'--map',mp]);run([*cli,'from-c',cpath,'--map',mp,'--out',back,'--notes-out',notes]);g1=load(back);assert g1==g,(label,g1,g)
 c=cpath.read_text();m=load(mp);elf=native_build(c,m,folder);obs=[]
 for fn,args,expected in tests:
  val=actual(g,fn,args,m,elf,folder);req(val==expected,'E_TEST','independent expected mismatch');obs.append({'fn':fn,'args':args,'value':val})
 # Parse+formatter metric independent of native check time; report full API xlate
 # timings incl checker overhead, not ambiguous raw/model billed tokens.
 ts=[];us=[]
 for _ in range(4):
  before=time.perf_counter();c_,m_=export_c(g);ts.append(time.perf_counter()-before);before=time.perf_counter();g_,_=import_c(c_,m_);us.append(time.perf_counter()-before);assert g_==g
 lex=lambda s:len(re.findall(r'[A-Za-z_][A-Za-z_0-9]*|\d+|[^\s]',s)) # same simple lexical proxy, not model tokens
 result[label]={'exact_roundtrip':True,'source_sha256':digest(g),'c_sha256':sha(cpath),'elf_sha256':sha(elf),'checks':obs,'metrics':{'compact_graph_utf8_bytes':len(canon(g)),'c_utf8_bytes':len(c.encode()),'map_utf8_bytes':len(canon(m)),'graph_lexical_proxy':lex(canon(g).decode()),'c_lexical_proxy':lex(c),'median_to_c_ms':statistics.median(ts)*1000,'median_from_c_ms':statistics.median(us)*1000}}
 (O/(label+'.c')).write_text(c);write(O/(label+'.map.json'),m);write(O/(label+'.graph.json'),g)
 return g,c,m

def main():
 result={};negative=[]
 with tempfile.TemporaryDirectory(dir=H,prefix='bridge-test-') as temp:
  t=pathlib.Path(temp)
  # Actual user's familiar ordinary C, independently compiled on defined domain.
  source=t/'input.c';source.write_text(addsrc);gp=t/'from-add.json';np=t/'notes.json';run([*cli,'from-c',source,'--out',gp,'--notes-out',np]);g=load(gp);notes=load(np);assert 'user note' in notes['comments'][0]['text'];write(O/'source-notes.json',notes)
  f=t/'add';f.mkdir();g,c,m=projection_fixture('add',g,[('add',{'left':7,'right':3},10),('add',{'left':-8,'right':-2},-10),('add',{'left':I64_MAX,'right':1},'E_OVERFLOW')],f,result)
  note_c,note_map=export_c(g,notes);_,round_notes=import_c(note_c,note_map);assert round_notes['stable_notes']==notes;result['notes_roundtrip']=True
  # Also genuinely compile original plain C on defined values, not UB cases.
  orig=f/'original';orig.mkdir();elf=native_build(addsrc,m,orig);r=subprocess.run([str(elf),'add','7','3'],capture_output=True,text=True,check=True);assert int(r.stdout)==10
  # Text edit routed into sole authoritative object with exact old-parent digest.
  edited=f/'edited.c';edited.write_text(c.replace('bind_add(left, right)','bind_sub(left, right)'));authority=f/'authority.json';write(authority,g);mp=f/'map.json';write(mp,m)
  # A forged map with copied parent hash cannot rename stable parameter identity.
  forged=copy.deepcopy(m);forged['functions']['add']['ports'][0]['id']='forged';forged['functions']['add']['locals']['left']['id']='forged';fm=f/'forged-map.json';write(fm,forged)
  o=run([*cli,'apply',authority,edited,'--map',fm,'--expect',digest(g)],False);assert o['code']=='E_MAP' and load(authority)==g;negative.append(('forged_stable_port_map',o))
  dup=copy.deepcopy(m);dup['functions']['add']['ports'][1]['id']=dup['functions']['add']['ports'][0]['id'];dp=f/'duplicate-map.json';write(dp,dup)
  o=run([*cli,'from-c',edited,'--map',dp,'--out',f/'duplicate.json'],False);assert o['code']=='E_MAP';negative.append(('duplicate_stable_port_map',o))
  run([*cli,'apply',authority,edited,'--map',mp,'--expect',digest(g)]);changed=load(authority);assert vm(changed,'add',{'left':7,'right':3},f)==4
  stale=run([*cli,'apply',authority,edited,'--map',mp,'--expect',digest(g)],False);assert stale['code']=='E_STALE';result['text_edit']={'before':10,'after':4,'stale':stale['code'],'old_sha':digest(g),'new_sha':digest(changed)}
  # Genuine bootstrap frozen graph has dynamic any; do NOT silently guess it.
  raw=load(ROOT/'examples/bootstrap_sample.json')
  try:export_c(raw);raise AssertionError('dynamic bootstrap silently converted')
  except BridgeError as e:assert e.code=='E_UNSUPPORTED';negative.append(('original_bootstrap_dynamic',e.data()))
  # Explicit specialization, preserved entire original body/empty optional else.
  boot=copy.deepcopy(raw);boot['defs']['main']['params']['source']='i64';boot['defs']['main']['returns']='i64';f=t/'bootstrap';f.mkdir();projection_fixture('bootstrap_scalar_specialization',boot,[('main',{'source':-3},0),('main',{'source':0},0),('main',{'source':10},55),('main',{'source':100},5050)],f,result)
  # Actual held-out compiler fixture contains container/any business logic.
  held=load(ROOT/'stage2-tests/contract-heldout.json')
  try:export_c(held);raise AssertionError('unsupported heldout silently converted')
  except BridgeError as e:assert e.code=='E_UNSUPPORTED';negative.append(('full_heldout_container',e.data()))
  # Extract original four scalar function definitions unchanged + wrapper with
  # stable ports deliberately out of alphabetical order. Symbolic IDs stay exact.
  selected={k:copy.deepcopy(held['defs'][k]) for k in ('arith.affine','arith.bounded','audit.divide','audit.overflow')}
  selected['audit.wrapper']={'params':{'n':'i64','cap':'i64'},'returns':'i64','body':[{'op':'end','value':call('arith.bounded',[('n',ref('n')),('ceiling',ref('cap'))])}]}
  partial={'schema':1,'entry':'audit.wrapper','defs':selected};f=t/'multi';f.mkdir();projection_fixture('heldout_scalar_functions',partial,[('arith.affine',{'offset':2,'sample':9,'weight':3},25),('arith.bounded',{'ceiling':7,'n':12},7),('arith.bounded',{'ceiling':7,'n':-4},0),('audit.wrapper',{'n':5,'cap':9},5),('audit.divide',{},'E_DIV_ZERO'),('audit.overflow',{},'E_OVERFLOW')],f,result)
  # Actual compiler source: any and record inputs cannot be projected via scalar C.
  try:export_c(load(ROOT/'compiler/master.json'));raise AssertionError('compiler any silently converted')
  except BridgeError as e:assert e.code=='E_UNSUPPORTED';negative.append(('compiler_boundary',e.data()))
  # Direct legitimate C parser negative cases, not Python approximations of C.
  neg={
   'unknown_function':('int64_t f(void){return missing(1);}','E_REF'),
   'illegal_syntax':('int64_t f(void){return 1','E_SYNTAX'),
   'type_wrong':('int64_t f(void){return true;}','E_TYPE'),
   'duplicate_parameter':('int64_t f(int64_t x,int64_t x){return x;}','E_PORT'),
   'wrong_argc':('int64_t add(int64_t x,int64_t y){return x+y;} int64_t f(void){return add(1);}','E_PORT'),
   'unknown_local':('int64_t f(void){return x;}','E_REF'),
   'unsafe_order':('int64_t f(void){return (1/0)+(9223372036854775807LL+1LL);}','E_ORDER'),
   'unsafe_call_order':('int64_t add(int64_t x,int64_t y){return x+y;} int64_t f(void){return add(1/0,2/0);}','E_ORDER'),
   'pointer':('int64_t f(int64_t *p){return *p;}','E_UNSUPPORTED'),
   'preprocessor':('#include <stdlib.h>\nint64_t f(void){return 1;}','E_UNSUPPORTED'),
   'uninitialized':('int64_t f(void){int64_t x;return x;}','E_REF'),
   'truthy_int':('int64_t f(int64_t n){if(n){return 1;}return 0;}','E_TYPE'),
  }
  for name,(text,code) in neg.items():
   p=t/'bad.c';p.write_text(text);o=run([*cli,'from-c',p,'--entry','f','--out',t/'bad.json'],False);assert o['code']==code,(name,o,code);negative.append((name,o))
  # Prove ordered temporaries solve unspecified C sibling-trap order.
  text='int64_t f(void){int64_t x=1/0;int64_t y=9223372036854775807LL+1LL;return x+y;}'
  gg,_=import_c(text);f=t/'explicit';f.mkdir();projection_fixture('explicit_order',gg,[('f',{},'E_DIV_ZERO')],f,result)
  # Boolean control and short-circuit right side trap are legal and preserved.
  text='bool f(int64_t n){return (n < 0) && ((1/n) > 0);}'
  gg,_=import_c(text);f=t/'bool';f.mkdir();projection_fixture('bool_short_circuit',gg,[('f',{'n':0},False),('f',{'n':-1},False),('f',{'n':1},False)],f,result)
  # Readability/collision proof for stable IDs that flatten to the same C name,
 # and a local whose source ID would shadow the target function in C.
 with tempfile.TemporaryDirectory(dir=H,prefix='collision-') as td:
  f=pathlib.Path(td);base={'schema':1,'entry':'audit.entry','defs':{
   'audit.entry':{'params':{},'returns':'i64','body':[{'op':'bind','target':'a_b','value':const(9)},{'op':'end','value':call('a.b',[('port',ref('a_b'))])}]},
   'a.b':{'params':{'port':'i64'},'returns':'i64','body':[{'op':'end','value':ref('port')}]},
   'a_b':{'params':{},'returns':'i64','body':[{'op':'end','value':const(2)}]}}}
  projection_fixture('stable_name_collision',base,[('audit.entry',{},9)],f,result)
 result['negative']=negative;result['pass']=True;write(O/'receipt.json',result)
 print('exact fixtures',sum(isinstance(x,dict) and x.get('exact_roundtrip',False) for x in result.values()),'native comparisons',sum(len(x.get('checks',[])) for x in result.values() if isinstance(x,dict)),'negative',len(negative))
 for k,v in result.items():
  if isinstance(v,dict) and v.get('exact_roundtrip'):print(k,v['metrics'])
if __name__=='__main__':main()
