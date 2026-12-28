"""Independent wave2 async Bind compiler graph construction.

This emits generated continuations in Bind, not via the C++ AOT emitter.
The shared runtime provides frame/pause/transaction/host execution only.
"""
import json
from pathlib import Path
from build_codegen_sync_wave2 import (D,C,R,P,F,B,E,A,O,I,W,fn,get,has,eq,ne,add,sub,lt,le,ge,gt,not_,all_,any_,length,cat,append,put,is_,num,transport,parse_cpp,err,guard,inrange,isnum,fieldset,inc,prims,shape,metadata_fields)
# Additional resource-signature metadata is transport only; actual authority
# must be granted and checked by the common scheduler/registered provider.
D['valid_type']['body'].insert(2,I(has(R('type'),'resource'),E(all_(is_('text',get(R('type'),'resource')),gt(length(get(R('type'),'resource')),0)))))
row=R('row');a=R('a');b=R('b');f=R('fn');op=R('op');path=R('path');loc=R('loc');nextpc=R('nextpc');count=R('count')
base=['pc','op','a','b','path']
def exact(extra=()):return guard(fieldset(row,base+list(extra)),'E_IR',path,'invalid instruction fields')
def zero(x):return eq(x,0)
def go(s):return cat(s,'goto L',num(nextpc),';\n')
def truth_flag(x):return P('select',eq(x,1),C('true'),C('false'))
body=[guard(all_(is_('record',row),has(row,'path'),is_('text',get(row,'path'))),'E_IR','$/ir','invalid instruction/path'),B('path',get(row,'path')),
 guard(all_(*(has(row,k)for k in ('pc','op','a','b'))),'E_IR',path,'missing instruction fields'),
 guard(all_(isnum(get(row,'pc')),is_('text',get(row,'op')),isnum(get(row,'a')),isnum(get(row,'b'))),'E_IR',path,'invalid scalar operand'),
 B('a',get(row,'a')),B('b',get(row,'b')),B('op',get(row,'op')),B('nextpc',add(get(row,'pc'),1)),B('loc',length(get(f,'locals'))),B('count',length(get(f,'code'))),
 I(eq(op,'const'),exact(['literal']),guard(all_(zero(a),zero(b)),'E_IR',path,'invalid const operands'),shape(cat('static const auto v=bind::from_json(',parse_cpp(get(row,'literal')),');f.push(v);goto L',num(nextpc),';\n'),0,0,1)),
 I(any_(eq(op,'load'),eq(op,'bind'),eq(op,'unbind')),exact(),guard(all_(inrange(a,loc),zero(b)),'E_IR',path,'invalid local slot'),
   I(eq(op,'load'),shape(cat('f.push(f.load(',num(a),'));goto L',num(nextpc),';\n'),0,0,1)),
   I(eq(op,'bind'),shape(cat('f.bind(',num(a),',f.pop());goto L',num(nextpc),';\n'),1,1,0)),shape(cat('f.unbind(',num(a),');goto L',num(nextpc),';\n'),0,0,0)),
 I(eq(op,'list'),exact(),guard(all_(ge(a,0),le(a,1_000_000),zero(b)),'E_IR',path,'invalid list arity'),shape(cat('f.push(bind::async_aot::list(f.pop_values(',num(a),')));goto L',num(nextpc),';\n'),a,a,1)),
 I(eq(op,'record'),exact(['literal']),B('names',get(row,'literal')),guard(all_(F('valid_names',names=R('names')),eq(length(R('names')),a),zero(b)),'E_IR',path,'invalid record layout'),
   shape(cat('static const auto names=bind::selfhost::strings(',transport(R('names')),');f.push(bind::async_aot::record(names,f.pop_values(',num(a),')));goto L',num(nextpc),';\n'),a,a,1)),
 I(eq(op,'prim'),exact(['primitive']),B('name',get(row,'primitive')),guard(all_(is_('text',R('name')),has(C(prims),R('name'))),'E_IR',path,'unknown primitive'),B('spec',get(C(prims),R('name'))),
   guard(all_(eq(a,get(R('spec'),'index')),eq(b,get(R('spec'),'argc'))),'E_IR',path,'primitive ordinal/arity mismatch'),
   I(get(R('spec'),'binary'),shape(cat('auto right=f.pop();auto left=f.pop();f.push(bind::checked_binary(',get(R('spec'),'enum'),',left,right));goto L',num(nextpc),';\n'),2,2,1)),
   shape(cat('if(f.primitive(',get(R('spec'),'enum'),',',num(b),'))return;goto L',num(nextpc),';\n'),b,b,1)),
 I(eq(op,'call'),exact(['edges']),guard(inrange(a,length(R('functions'))),'E_IR',path,'invalid call target'),B('n',length(get(get(R('functions'),a),'ports'))),guard(all_(eq(b,R('n')),F('valid_edges',edges=get(row,'edges'),n=R('n'))),'E_IR',path,'invalid stable call edges'),
   shape(cat('f.call(',num(a),',',F('edge_cpp',edges=get(row,'edges')),');return;\n'),b,b,1)),
 I(eq(op,'closure'),I(has(row,'refs'),exact(['edges','refs']),B('refs',get(row,'refs')),otherwise=(exact(['edges']),B('refs',C([])))),
   guard(inrange(a,length(R('functions'))),'E_IR',path,'invalid closure target'),B('n',length(get(get(R('functions'),a),'ports'))),
   guard(all_(is_('list',get(row,'edges')),eq(length(get(row,'edges')),b),F('valid_captures',edges=get(row,'edges'),refs=R('refs'),n=R('n'),locals=loc)),'E_IR',path,'invalid captured port/slot'),
   shape(cat('f.closure(',num(a),',',F('edge_cpp',edges=get(row,'edges')),',',F('edge_cpp',edges=R('refs')),');goto L',num(nextpc),';\n'),b,b,1)),
 I(eq(op,'invoke'),exact(['literal']),B('names',get(row,'literal')),guard(all_(F('valid_names',names=R('names')),eq(length(R('names')),a),zero(b)),'E_IR',path,'invalid invoke ports'),
   shape(cat('static const auto names=bind::selfhost::strings(',transport(R('names')),');f.invoke(names);return;\n'),add(a,1),add(a,1),1)),
 I(any_(eq(op,'jump'),eq(op,'jump_false')),exact(),guard(all_(ge(a,0),le(a,count),zero(b)),'E_IR',path,'invalid native jump target'),
   I(eq(op,'jump'),shape(cat('f.jump(',num(a),');goto L',num(a),';\n'),0,0,0,A(a))),shape(cat('if(!bind::truth(f.pop())){f.jump(',num(a),');goto L',num(a),';}goto L',num(nextpc),';\n'),1,1,0,A(a,nextpc))),
 I(eq(op,'end'),exact(),guard(all_(inrange(a,length(get(f,'exits'))),zero(b)),'E_IR',path,'invalid exit port'),shape(cat('f.end(',num(a),');return;\n'),1,1,0,C([]))),
 I(eq(op,'dup'),exact(),guard(all_(zero(a),zero(b)),'E_IR',path,'invalid dup operands'),shape(go('f.dup();'),1,0,1)),
 I(eq(op,'pop'),exact(),guard(all_(zero(a),zero(b)),'E_IR',path,'invalid pop operands'),shape(go('(void)f.pop();'),1,1,0)),
 I(eq(op,'emit'),exact(['text']),guard(all_(any_(eq(a,0),eq(a,1)),zero(b),is_('text',get(row,'text')),gt(length(get(row,'text')),0)),'E_IR',path,'invalid event emission'),
   shape(cat('static const auto event=',parse_cpp(get(row,'text')),'.as_text();f.emit(',truth_flag(a),',event);return;\n'),add(a,1),add(a,1),0)),
 I(eq(op,'wait'),exact(['text']),guard(all_(inrange(a,loc),any_(eq(b,0),eq(b,1)),is_('text',get(row,'text')),gt(length(get(row,'text')),0)),'E_IR',path,'invalid wait boundary'),
   shape(cat('static const auto event=',parse_cpp(get(row,'text')),'.as_text();f.wait(',num(a),',',truth_flag(b),',event);return;\n'),b,b,0)),
 I(eq(op,'spawn'),exact(['edges']),guard(all_(inrange(a,length(R('functions'))),any_(eq(b,-1),inrange(b,loc))),'E_IR',path,'invalid spawn definition/destination'),B('n',length(get(get(R('functions'),a),'ports'))),guard(F('valid_edges',edges=get(row,'edges'),n=R('n')),'E_IR',path,'invalid spawn stable edges'),
   shape(cat('f.spawn(',num(a),',',num(b),',',F('edge_cpp',edges=get(row,'edges')),');return;\n'),add(R('n'),1),add(R('n'),1),0)),
 I(eq(op,'join'),exact(),guard(all_(inrange(a,loc),zero(b)),'E_IR',path,'invalid join destination'),shape(cat('f.join(',num(a),');return;\n'),1,1,0)),
 I(any_(eq(op,'atomic_begin'),eq(op,'atomic_end')),exact(),guard(all_(inrange(a,count),zero(b)),'E_IR',path,'invalid atomic pair'),B('partner',get(get(f,'code'),a)),
   guard(all_(eq(get(R('partner'),'a'),get(row,'pc')),P('select',eq(op,'atomic_begin'),eq(get(R('partner'),'op'),'atomic_end'),eq(get(R('partner'),'op'),'atomic_begin'))),'E_IR',path,'nonreciprocal atomic pair'),
   I(eq(op,'atomic_begin'),shape(C('f.atomic_begin();return;\n'),0,0,0)),shape(C('f.atomic_end();return;\n'),0,0,0)),
 I(eq(op,'foreign_call'),exact(['edges']),guard(inrange(a,length(R('imports'))),'E_IR',path,'invalid import target'),B('n',length(get(get(R('imports'),a),'ports'))),guard(all_(eq(b,R('n')),F('valid_edges',edges=get(row,'edges'),n=R('n'))),'E_IR',path,'invalid foreign stable edges'),shape(cat('f.foreign_call(',num(a),',',F('edge_cpp',edges=get(row,'edges')),');return;\n'),b,b,1)),
 E(err('E_UNSUPPORTED',path,'unknown asynchronous native instruction'))]
fn('instruction',['row','fn','functions','imports'],body)
# Generate only signatures/stable ports and type metadata--never embed code.
fn('ports',['ports','locals','vars','path'],[
 guard(is_('list',R('ports')),'E_IR',R('path'),'invalid ports'),B('names',C([])),B('types',C([])),B('seen',C({})),B('i',C(0)),
 W(lt(R('i'),length(R('ports'))),B('port',get(R('ports'),R('i'))),guard(fieldset(R('port'),['id','slot','type']),'E_IR',R('path'),'invalid port descriptor'),
   B('id',get(R('port'),'id')),guard(all_(is_('text',R('id')),gt(length(R('id')),0),eq(get(R('port'),'slot'),R('i')),not_(has(R('seen'),R('id')))),'E_IR',R('path'),'invalid stable port ID/layout'),
   I(not_(is_('unit',R('locals'))),guard(all_(inrange(R('i'),length(R('locals'))),eq(R('id'),get(R('locals'),R('i')))),'E_IR',R('path'),'port/local layout mismatch')),
   guard(F('valid_type',type=get(R('port'),'type'),vars=R('vars')),'E_UNSUPPORTED',R('path'),'unsupported parameter type'),B('names',append(R('names'),R('id'))),B('types',append(R('types'),get(R('port'),'type'))),B('seen',put(R('seen'),R('id'),C(True))),inc('i')),
 guard(eq(P('keys',R('seen')),R('names')),'E_IR',R('path'),'noncanonical parameter ordering'),E(O(ok=C(True),names=R('names'),types=R('types')))])
fn('function',['fn','functions','imports','index'],[
 B('path',cat('$/ir/functions/',num(R('index')))),guard(fieldset(f,metadata_fields),'E_IR',R('path'),'invalid function fields'),
 guard(all_(is_('text',get(f,'id')),gt(length(get(f,'id')),0),eq(get(f,'index'),R('index')),isnum(get(f,'effect_mask')),ge(get(f,'effect_mask'),0),le(get(f,'effect_mask'),511),is_('bool',get(f,'requires_atomic')),is_('bool',get(f,'may_pause'))),'E_IR',R('path'),'invalid function metadata'),
 guard(F('valid_names',names=get(f,'type_params')),'E_IR',R('path'),'invalid generic parameters'),B('vars',get(f,'type_params')),guard(F('valid_type',type=get(f,'returns'),vars=R('vars')),'E_UNSUPPORTED',R('path'),'unsupported return type'),
 guard(all_(F('valid_names',names=get(f,'locals')),F('valid_names',names=get(f,'exits')),gt(length(get(f,'exits')),0)),'E_IR',R('path'),'invalid locals/exits'),
 B('ports',F('ports',ports=get(f,'ports'),locals=get(f,'locals'),vars=R('vars'),path=R('path'))),I(not_(get(R('ports'),'ok')),E(R('ports'))),
 B('code',get(f,'code')),guard(all_(is_('list',R('code')),gt(length(R('code')),0),le(length(R('code')),20000)),'E_IR',R('path'),'invalid code size'),B('i',C(0)),B('parts',C([])),B('cases',C([])),B('shapes',C([])),
 W(lt(R('i'),length(R('code'))),B('row',get(R('code'),R('i'))),guard(all_(is_('record',R('row')),has(R('row'),'pc'),eq(get(R('row'),'pc'),R('i'))),'E_IR',R('path'),'noncanonical PC'),
   B('shape',F('instruction',row=R('row'),fn=f,functions=R('functions'),imports=R('imports'))),I(not_(get(R('shape'),'ok')),E(R('shape'))),B('shapes',append(R('shapes'),R('shape'))),B('cases',append(R('cases'),cat('case ',num(R('i')),':goto L',num(R('i')),';\n'))),
   B('parts',append(R('parts'),cat('L',num(R('i')),':{static const auto source_path=',parse_cpp(get(R('row'),'path')),'.as_text();if(!f.tick(',num(add(R('i'),1)),',source_path))return;region.tick();',get(R('shape'),'text'),'}\n'))),inc('i')),
 B('checked',F('flow',shapes=R('shapes'),code=R('code'))),I(not_(get(R('checked'),'ok')),E(R('checked'))),
 B('meta',cat('{bind::Function f;f.id=',parse_cpp(get(f,'id')),'.as_text();f.ports=bind::selfhost::strings(',transport(get(R('ports'),'names')),');f.locals=bind::selfhost::strings(',transport(get(f,'locals')),');f.param_types=',parse_cpp(get(R('ports'),'types')),'.as_array();f.returns=',parse_cpp(get(f,'returns')),';f.exits=bind::selfhost::strings(',transport(get(f,'exits')),');f.type_params=bind::selfhost::strings(',transport(R('vars')),');f.effect_mask=',num(get(f,'effect_mask')),';f.requires_atomic=',P('select',get(f,'requires_atomic'),C('true'),C('false')),';p->by_id.emplace(f.id,p->functions.size());p->functions.push_back(std::move(f));}\n')),
 B('native',cat('[[gnu::noinline]] static void bind_selfhost_resume_',num(R('index')),'(bind::NativeFrame& f){bind::async_aot::Region region;switch(f.pc()){\n',P('join_text',R('cases'),C('')),'default:throw bind::Error("E_IR","invalid continuation PC");}\n',P('join_text',R('parts'),C('')),'L',num(length(R('code'))),':throw bind::Error("E_END","reachable fallthrough");}\n')),
 E(O(ok=C(True),meta=R('meta'),native=R('native')))])
fn('import_meta',['import','index'],[
 B('i',R('import')),B('path',cat('$/ir/imports/',num(R('index')))),guard(fieldset(R('i'),['id','index','package','version','operation','abi','ports','returns','effect']),'E_IR',R('path'),'invalid foreign descriptor'),
 guard(all_(eq(get(R('i'),'index'),R('index')),is_('text',get(R('i'),'id')),gt(length(get(R('i'),'id')),0),is_('text',get(R('i'),'operation')),gt(length(get(R('i'),'operation')),0)),'E_IR',R('path'),'invalid stable import ID/operation'),
 guard(all_(any_(eq(get(R('i'),'package'),'BindC'),eq(get(R('i'),'package'),'BindEvent')),eq(get(R('i'),'version'),'1'),eq(get(R('i'),'abi'),'bind-c-v1'),eq(get(R('i'),'effect'),'external')),'E_UNSUPPORTED',R('path'),'provider outside explicit native adapter subset'),
 guard(F('valid_type',type=get(R('i'),'returns'),vars=C([])),'E_UNSUPPORTED',R('path'),'unsupported foreign result type'),B('ports',F('ports',ports=get(R('i'),'ports'),locals=C(None),vars=C([]),path=R('path'))),I(not_(get(R('ports'),'ok')),E(R('ports'))),
 E(O(ok=C(True),meta=cat('{bind::Import i;i.id=',parse_cpp(get(R('i'),'id')),'.as_text();i.package=',parse_cpp(get(R('i'),'package')),'.as_text();i.version=',parse_cpp(get(R('i'),'version')),'.as_text();i.operation=',parse_cpp(get(R('i'),'operation')),'.as_text();i.abi=',parse_cpp(get(R('i'),'abi')),'.as_text();i.ports=bind::selfhost::strings(',transport(get(R('ports'),'names')),');i.param_types=',parse_cpp(get(R('ports'),'types')),'.as_array();i.returns=',parse_cpp(get(R('i'),'returns')),';p->by_import.emplace(i.id,p->imports.size());p->imports.push_back(std::move(i));}\n')))])
fn('codegen',['ir'],[
 guard(fieldset(R('ir'),['schema','entry','functions','imports']),'E_IR','$/ir','expected describe schema1'),guard(eq(get(R('ir'),'schema'),1),'E_IR','$/ir/schema','unsupported schema'),
 B('functions',get(R('ir'),'functions')),B('imports',get(R('ir'),'imports')),guard(all_(is_('list',R('functions')),gt(length(R('functions')),0),le(length(R('functions')),4096),is_('list',R('imports')),le(length(R('imports')),4096),inrange(get(R('ir'),'entry'),length(R('functions')))),'E_IR','$/ir','invalid entry/table limits'),
 B('i',C(0)),B('seen',C({})),B('decls',C([])),B('targets',C([])),B('total',C(0)),W(lt(R('i'),length(R('functions'))),B('f',get(R('functions'),R('i'))),guard(fieldset(R('f'),metadata_fields),'E_IR','$/ir/functions','invalid definition fields'),guard(all_(is_('text',get(R('f'),'id')),gt(length(get(R('f'),'id')),0),is_('list',get(R('f'),'ports')),is_('list',get(R('f'),'code'))),'E_IR','$/ir/functions','invalid definition ID/ports/code'),guard(not_(has(R('seen'),get(R('f'),'id'))),'E_IR','$/ir/functions','duplicate definition ID'),B('seen',put(R('seen'),get(R('f'),'id'),C(True))),B('total',add(R('total'),length(get(R('f'),'code')))),guard(le(R('total'),200000),'E_RESOURCE','$/ir/functions','native compiler instruction limit'),
   B('decls',append(R('decls'),cat('static void bind_selfhost_resume_',num(R('i')),'(bind::NativeFrame&);\n'))),B('targets',append(R('targets'),cat('bind_selfhost_resume_',num(R('i'))))),inc('i')),
 B('i',C(0)),B('meta',C([])),B('native',C([])),W(lt(R('i'),length(R('imports'))),B('imp',get(R('imports'),R('i'))),B('derived',F('import_meta',**{'import':R('imp'),'index':R('i')})),I(not_(get(R('derived'),'ok')),E(R('derived'))),guard(not_(has(R('seen'),get(R('imp'),'id'))),'E_IR','$/ir/imports','duplicate imported ID'),B('seen',put(R('seen'),get(R('imp'),'id'),C(True))),B('meta',append(R('meta'),get(R('derived'),'meta'))),inc('i')),
 B('i',C(0)),W(lt(R('i'),length(R('functions'))),B('derived',F('function',fn=get(R('functions'),R('i')),functions=R('functions'),imports=R('imports'),index=R('i'))),I(not_(get(R('derived'),'ok')),E(R('derived'))),B('meta',append(R('meta'),get(R('derived'),'meta'))),B('native',append(R('native'),get(R('derived'),'native'))),inc('i')),
 B('source',cat('// Generated by Bind native async codegen; one resume switch, static regions, no bytecode decoder.\n#include "aot_async_support.hpp"\n#include "selfhost_codegen_support.hpp"\n',P('join_text',R('decls'),C('')),'static std::shared_ptr<const bind::Program> metadata(){auto p=std::make_shared<bind::Program>();p->entry=',num(get(R('ir'),'entry')),';\n',P('join_text',R('meta'),C('')),'return p;}\nstatic const std::vector<bind::Value>& constants(){static const std::vector<bind::Value> values;return values;}\n',P('join_text',R('native'),C('')),'int main(int argc,char** argv){return bind::async_aot::entry(argc,argv,metadata,constants,{',P('join_text',R('targets'),C(',')),'},256);}\n')),
 E(O(ok=C(True),kind=C('cpp'),runtime=C('bind-selfhost-async-cpp-v1'),source=R('source')))])

if __name__=='__main__':Path(__file__).with_name('codegen_async_wave2.json').write_text(json.dumps({'schema':1,'entry':'codegen','defs':D},sort_keys=True,separators=(',',':'))+'\n')
