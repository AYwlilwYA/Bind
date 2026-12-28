"""Separate wave2 synchronous draft, mechanically constructed Bind graph. No input compiler is
implemented here; every check and emitted-target decision executes in Bind.
Run only to regenerate the editable graph representation.
"""
import json
from pathlib import Path
D={}
def C(x):return {'op':'const','value':x}
def R(x):return {'op':'ref','id':x}
def P(n,*args):return {'op':'prim','name':n,'args':list(args)}
def F(target,**args):return {'op':'call','target':target,'args':[{'port':k,'value':v} for k,v in args.items()]}
def B(n,v):return {'op':'bind','target':n,'value':v}
def E(v):return {'op':'end','value':v}
def A(*v):return {'op':'list','items':list(v)}
def O(**v):return {'op':'record','fields':v}
def I(cond,*body,otherwise=()):return {'op':'activate','mode':'once','cond':cond,'body':list(body),'else':list(otherwise)}
def W(cond,*body):return {'op':'activate','mode':'keep','cond':cond,'body':list(body),'else':[]}
def fn(n,params,body,ret='any'):D[n]={'params':{p:'any' for p in params},'returns':ret,'body':body}
def get(x,k):return P('get',x,C(k) if isinstance(k,(str,int)) else k)
def has(x,k):return P('has',x,C(k) if isinstance(k,str) else k)
def eq(x,y):return P('eq',x,C(y) if not isinstance(y,dict) or 'op'not in y else y)
def ne(x,y):return P('ne',x,C(y) if not isinstance(y,dict) or 'op'not in y else y)
def p2(n,x,y):return P(n,x,C(y) if not isinstance(y,dict) or 'op'not in y else y)
def add(x,y):return p2('add',x,y)
def sub(x,y):return p2('sub',x,y)
def lt(x,y):return p2('lt',x,y)
def le(x,y):return p2('le',x,y)
def ge(x,y):return p2('ge',x,y)
def gt(x,y):return p2('gt',x,y)
def not_(x):return P('not',x)
def all_(*xs):
    if len(xs)==1:return xs[0]
    return P('and',xs[0],all_(*xs[1:]))
def any_(*xs):
    if len(xs)==1:return xs[0]
    return P('or',xs[0],any_(*xs[1:]))
def length(x):return P('len',x)
def cat(*parts):return P('join_text',A(*(C(p) if isinstance(p,str) else p for p in parts)),C(''))
def append(x,item):return P('append',x,item)
def put(x,k,v):return P('put',x,C(k) if isinstance(k,(str,int)) else k,v)
def is_(kind,x):return P('is_'+kind,x)
def num(x):return P('i64_text',x)
def transport(x):return P('json_text',P('json_text',x))
def parse_cpp(x):return cat('bind::parse(',transport(x),')')
def err(code,path,msg):return F('error',code=C(code),path=path if isinstance(path,dict) else C(path),msg=C(msg))
def guard(cond,code,path,msg):return I(not_(cond),E(err(code,path,msg)))
def inrange(x,n):return all_(is_('i64',x),ge(x,0),lt(x,n))
def isnum(x):return is_('i64',x)
def fieldset(x,names):return all_(is_('record',x),eq(P('keys',x),sorted(names)))
def inc(n):return B(n,add(R(n),1))
fn('error',['code','path','msg'],[E(O(ok=C(False),code=R('code'),path=R('path'),error=R('msg')))])
# The host merely decodes fixed JSON transport constants. The Bind algorithm
# double-serializes JSON text into a safe C++ string literal: no raw user text
# ever enters a C++ identifier, statement, or literal delimiter.
fn('cpp_json',['value'],[E(parse_cpp(R('value')))],'text')
fn('valid_names',['names'],[
    I(not_(is_('list',R('names'))),E(C(False))),B('seen',C({})),B('i',C(0)),
    W(lt(R('i'),length(R('names'))),B('name',get(R('names'),R('i'))),
      I(not_(all_(is_('text',R('name')),gt(length(R('name')),0))),E(C(False))),
      I(has(R('seen'),R('name')),E(C(False))),B('seen',put(R('seen'),R('name'),C(True))),inc('i')),E(C(True))],'bool')
fn('contains_name',['names','name'],[B('i',C(0)),W(lt(R('i'),length(R('names'))),I(eq(get(R('names'),R('i')),R('name')),E(C(True))),inc('i')),E(C(False))],'bool')
fn('valid_type',['type','vars'],[
    I(is_('text',R('type')),E(any_(has(C({'any':1,'unit':1,'i64':1,'bool':1,'text':1,'context':1,'task':1,'group':1}),R('type')),F('contains_name',names=R('vars'),name=R('type'))))),
    I(not_(all_(is_('record',R('type')),eq(length(R('type')),1))),E(C(False))),
    I(has(R('type'),'list'),E(F('valid_type',type=get(R('type'),'list'),vars=R('vars')))),
    I(has(R('type'),'cell'),E(F('valid_type',type=get(R('type'),'cell'),vars=R('vars')))),
    B('scope',R('vars')),
    I(has(R('type'),'closure'),
      B('sig',get(R('type'),'closure')),I(not_(all_(is_('record',R('sig')),has(R('sig'),'params'),has(R('sig'),'returns'))),E(C(False))),
      B('keys',P('keys',R('sig'))),B('i',C(0)),W(lt(R('i'),length(R('keys'))),I(not_(has(C({'params':1,'returns':1,'type_params':1,'target':1}),get(R('keys'),R('i')))),E(C(False))),inc('i')),
      I(has(R('sig'),'target'),I(not_(is_('text',get(R('sig'),'target'))),E(C(False)))),
      I(has(R('sig'),'type_params'),B('vars2',get(R('sig'),'type_params')),I(not_(F('valid_names',names=R('vars2'))),E(C(False))),B('i',C(0)),
         W(lt(R('i'),length(R('vars2'))),B('scope',append(R('scope'),get(R('vars2'),R('i')))),inc('i'))),
      I(not_(F('valid_type',type=get(R('sig'),'returns'),vars=R('scope'))),E(C(False))),B('fields',get(R('sig'),'params')),
      otherwise=(I(not_(has(R('type'),'record')),E(C(False))),B('fields',get(R('type'),'record')))),
    I(not_(is_('record',R('fields'))),E(C(False))),B('keys',P('keys',R('fields'))),B('i',C(0)),
    W(lt(R('i'),length(R('keys'))),B('key',get(R('keys'),R('i'))),
      I(any_(eq(length(R('key')),0),not_(F('valid_type',type=get(R('fields'),R('key')),vars=R('scope')))),E(C(False))),inc('i')),E(C(True))],'bool')
# Dense permutation is a checked binding, not a name lookup at runtime.
fn('valid_edges',['edges','n'],[
    I(not_(all_(is_('list',R('edges')),eq(length(R('edges')),R('n')))),E(C(False))),
    B('seen',C({})),B('i',C(0)),W(lt(R('i'),R('n')),B('edge',get(R('edges'),R('i'))),
        I(not_(inrange(R('edge'),R('n'))),E(C(False))),B('key',num(R('edge'))),
        I(has(R('seen'),R('key')),E(C(False))),B('seen',put(R('seen'),R('key'),C(True))),inc('i')),E(C(True))],'bool')
fn('valid_captures',['edges','refs','n','locals'],[
    I(not_(all_(is_('list',R('edges')),is_('list',R('refs')),eq(length(R('edges')),length(R('refs'))),le(length(R('edges')),R('n')))),E(C(False))),
    B('seen',C({})),B('i',C(0)),W(lt(R('i'),length(R('edges'))),B('edge',get(R('edges'),R('i'))),B('slot',get(R('refs'),R('i'))),
      I(not_(all_(inrange(R('edge'),R('n')),isnum(R('slot')),ge(R('slot'),-1),lt(R('slot'),R('locals')))),E(C(False))),B('key',num(R('edge'))),
      I(has(R('seen'),R('key')),E(C(False))),B('seen',put(R('seen'),R('key'),C(True))),inc('i')),E(C(True))],'bool')
fn('edge_cpp',['edges'],[B('parts',C([])),B('i',C(0)),W(lt(R('i'),length(R('edges'))),
    B('parts',append(R('parts'),num(get(R('edges'),R('i'))))),inc('i')),E(cat('{',P('join_text',R('parts'),C(',')),'}'))],'text')
# This fixed table describes selected safe runtime primitives, not input-specific
# translations. Their operation semantics live in the shared value runtime.
prim_specs=[('add','Add',2),('sub','Sub',2),('mul','Mul',2),('div','Div',2),('mod','Mod',2),('eq','Eq',2),('ne','Ne',2),('lt','Lt',2),('le','Le',2),('gt','Gt',2),('ge','Ge',2),('and','And',2),('or','Or',2),('not','Not',1),('select','Select',3),('len','Len',1),('get','Get',2),('append','Append',2),('remove','Remove',2),('concat','Concat',2),('is_list','IsList',1),('is_record','IsRecord',1),('alloc','Alloc',1),('read','Read',1),('write','Write',2),('context_id','ContextId',0),('group_new','GroupNew',2),('group_close','GroupClose',1),('group_cancel','GroupCancel',2),('now','Now',0),('cell_read','CellRead',1),('cell_write','CellWrite',2),('keys','Keys',1),('has','Has',2),('put','Put',3),('drop_key','DropKey',2),('is_i64','IsI64',1),('is_bool','IsBool',1),('is_text','IsText',1),('is_unit','IsUnit',1),('is_ref','IsRef',1),('slice','Slice',3),('i64_text','I64Text',1),('text_i64','TextI64',1),('text_bytes','TextBytes',1),('bytes_text','BytesText',1),('json_text','JsonText',1),('text_json','TextJson',1),('join_text','JoinText',2)]
binary={'add','sub','mul','div','mod','lt','le','gt','ge'}
prims={name:{'index':i,'enum':'bind::Prim::'+e,'argc':n,'allowed':not 26<=i<=31,'binary':name in binary}for i,(name,e,n)in enumerate(prim_specs)}
fn('shape',['text','need','pop','push','next'],[E(O(ok=C(True),text=R('text'),need=R('need'),pop=R('pop'),push=R('push'),next=R('next')))])
def shape(text,need,pop,push,edges=None):
    def e(x):return x if isinstance(x,dict) else C(x)
    return E(F('shape',text=e(text),need=e(need),pop=e(pop),push=e(push),next=A(R('nextpc')) if edges is None else edges))
row=R('row');a=R('a');b=R('b');loc=R('loc');f=R('fn');path=R('path');nextpc=R('nextpc');op=R('op')
# Every case emits a specific static CPU-code operation; unknown/scheduler/
# heap/closure operations are rejected even in an unreachable block.
base=['pc','op','a','b','path']
def exact(extra=()):return guard(fieldset(row,base+list(extra)),'E_IR',path,'invalid instruction fields')
def zero(x):return eq(x,0)
def statement(s):return cat(s,'goto L',num(nextpc),';\n')
body=[guard(all_(is_('record',row),has(row,'path'),is_('text',get(row,'path'))),'E_IR','$/ir','invalid instruction/path'),B('path',get(row,'path')),
      guard(all_(*(has(row,k) for k in ('pc','op','a','b'))),'E_IR',path,'missing instruction fields'),
      guard(all_(isnum(get(row,'pc')),is_('text',get(row,'op')),isnum(get(row,'a')),isnum(get(row,'b'))),'E_IR',path,'invalid scalar instruction operand'),
      B('a',get(row,'a')),B('b',get(row,'b')),B('op',get(row,'op')),B('nextpc',add(get(row,'pc'),1)),B('loc',length(get(f,'locals'))),B('count',length(get(f,'code'))),
      I(eq(op,'const'),exact(['literal']),guard(all_(zero(a),zero(b)),'E_IR',path,'invalid const operands'),
        shape(cat('static const auto v=bind::from_json(',parse_cpp(get(row,'literal')),');bind::selfhost::push(st,v);goto L',num(nextpc),';\n'),0,0,1)),
      I(any_(eq(op,'load'),eq(op,'bind'),eq(op,'unbind')),exact(),guard(all_(inrange(a,loc),zero(b)),'E_IR',path,'invalid local slot'),
        I(eq(op,'load'),shape(cat('bind::selfhost::push(st,frame.load(',num(a),'));goto L',num(nextpc),';\n'),0,0,1)),
        I(eq(op,'bind'),shape(cat('frame.bind(',num(a),',bind::selfhost::pop(st));goto L',num(nextpc),';\n'),1,1,0)),
        shape(cat('frame.unbind(',num(a),');goto L',num(nextpc),';\n'),0,0,0)),
      I(eq(op,'list'),exact(),guard(all_(ge(a,0),le(a,1_000_000),zero(b)),'E_IR',path,'invalid list arity'),
        shape(cat('bind::selfhost::push(st,bind::aot::list(bind::selfhost::take(st,',num(a),')));goto L',num(nextpc),';\n'),a,a,1)),
      I(eq(op,'record'),exact(['literal']),B('names',get(row,'literal')),guard(all_(F('valid_names',names=R('names')),eq(length(R('names')),a),zero(b)),'E_IR',path,'invalid record layout'),
        shape(cat('static const auto names=bind::selfhost::strings(',transport(R('names')),');bind::selfhost::push(st,bind::aot::record(names,bind::selfhost::take(st,',num(a),')));goto L',num(nextpc),';\n'),a,a,1)),
      I(eq(op,'prim'),exact(['primitive']),B('name',get(row,'primitive')),guard(all_(is_('text',R('name')),has(C(prims),R('name'))),'E_IR',path,'unknown primitive'),B('spec',get(C(prims),R('name'))),
        guard(all_(eq(a,get(R('spec'),'index')),eq(b,get(R('spec'),'argc'))),'E_IR',path,'primitive ordinal or arity mismatch'),
        guard(get(R('spec'),'allowed'),'E_UNSUPPORTED',path,'scheduler/shared-cell primitive is outside this synchronous codegen subset'),
        I(get(R('spec'),'binary'),shape(cat('auto right=bind::selfhost::pop(st);auto left=bind::selfhost::pop(st);bind::selfhost::push(st,bind::checked_binary(',get(R('spec'),'enum'),',left,right));goto L',num(nextpc),';\n'),2,2,1)),
        shape(cat('bind::selfhost::push(st,bind::apply_primitive(',get(R('spec'),'enum'),',bind::selfhost::take(st,',num(b),'),s.heap,frame.context));goto L',num(nextpc),';\n'),b,b,1)),
      I(eq(op,'call'),exact(['edges']),guard(inrange(a,length(R('functions'))),'E_IR',path,'invalid call target'),B('n',length(get(get(R('functions'),a),'ports'))),
        guard(all_(eq(b,R('n')),F('valid_edges',edges=get(row,'edges'),n=R('n'))),'E_IR',path,'invalid stable call edges'),
        shape(cat('bind::selfhost::push(st,bind_selfhost_fn_',num(a),'(s,bind::aot::permute(bind::selfhost::take(st,',num(b),'),',F('edge_cpp',edges=get(row,'edges')),'),{}));goto L',num(nextpc),';\n'),b,b,1)),
      I(eq(op,'closure'),
        I(has(row,'refs'),exact(['edges','refs']),B('refs',get(row,'refs')),otherwise=(exact(['edges']),B('refs',C([])))),
        guard(inrange(a,length(R('functions'))),'E_IR',path,'invalid closure target'),B('n',length(get(get(R('functions'),a),'ports'))),
        guard(all_(is_('list',get(row,'edges')),eq(b,length(get(row,'edges'))),F('valid_captures',edges=get(row,'edges'),refs=R('refs'),n=R('n'),locals=loc)),'E_IR',path,'invalid closure capture slot or edges'),
        shape(cat('bind::selfhost::push(st,bind::aot::make_closure(frame,',num(a),',',F('edge_cpp',edges=get(row,'edges')),',',F('edge_cpp',edges=R('refs')),',bind::selfhost::take(st,',num(b),')));goto L',num(nextpc),';\n'),b,b,1)),
      I(eq(op,'invoke'),exact(['literal']),B('names',get(row,'literal')),guard(all_(F('valid_names',names=R('names')),eq(length(R('names')),a),zero(b)),'E_IR',path,'invalid invoke stable ports'),
        shape(cat('auto values=bind::selfhost::take(st,',num(a),');auto closure=bind::selfhost::pop(st);static const auto names=bind::selfhost::strings(',transport(R('names')),');bind::selfhost::push(st,bind::aot::invoke(s,std::move(closure),names,std::move(values)));goto L',num(nextpc),';\n'),add(a,1),add(a,1),1)),
      I(any_(eq(op,'jump'),eq(op,'jump_false')),exact(),guard(all_(ge(a,0),le(a,R('count')),zero(b)),'E_IR',path,'invalid static branch target'),
        I(eq(op,'jump'),shape(cat('goto L',num(a),';\n'),0,0,0,A(a))),
        shape(cat('if(!bind::truth(bind::selfhost::pop(st)))goto L',num(a),';goto L',num(nextpc),';\n'),1,1,0,A(a,nextpc))),
      I(eq(op,'end'),exact(),guard(all_(inrange(a,length(get(f,'exits'))),zero(b)),'E_IR',path,'invalid exit port'),
        shape(cat('return frame.finish(',num(a),',bind::selfhost::pop(st));\n'),1,1,0,C([]))),
      I(eq(op,'dup'),exact(),guard(all_(zero(a),zero(b)),'E_IR',path,'invalid dup operands'),shape(statement('bind::selfhost::push(st,bind::selfhost::top(st));'),1,0,1)),
      I(eq(op,'pop'),exact(),guard(all_(zero(a),zero(b)),'E_IR',path,'invalid pop operands'),shape(statement('(void)bind::selfhost::pop(st);'),1,1,0)),
      I(has(C({k:1 for k in ['emit','wait','spawn','join','atomic_begin','atomic_end','foreign_call']}),op),E(err('E_UNSUPPORTED',path,'instruction is outside the synchronous native selfhost subset'))),
      E(err('E_IR',path,'unknown instruction'))]
fn('instruction',['row','fn','functions'],body)
# Explicit stack-height graph validation in Bind. The native operand helper
# still checks bounds at execution; codegen must reject malformed reachable
# underflow and inconsistent joins rather than emitting a silent fallback.
fn('flow',['shapes','code'],[
    B('n',length(R('shapes'))),B('height',C([])),B('i',C(0)),W(lt(R('i'),R('n')),B('height',append(R('height'),C(-1))),inc('i')),
    B('height',put(R('height'),0,C(0))),B('queue',C([0])),B('i',C(0)),
    W(lt(R('i'),length(R('queue'))),B('pc',get(R('queue'),R('i'))),B('h',get(R('height'),R('pc'))),B('shape',get(R('shapes'),R('pc'))),B('path',get(get(R('code'),R('pc')),'path')),
      guard(ge(R('h'),get(R('shape'),'need')),'E_IR',R('path'),'reachable operand stack underflow'),
      I(eq(get(get(R('code'),R('pc')),'op'),'end'),guard(eq(R('h'),1),'E_IR',R('path'),'end requires exactly one result on operand stack')),
      B('after',add(sub(R('h'),get(R('shape'),'pop')),get(R('shape'),'push'))),
      guard(all_(ge(R('after'),0),le(R('after'),1_000_000)),'E_IR',R('path'),'operand stack height exceeds range'),
      B('successors',get(R('shape'),'next')),B('j',C(0)),
      W(lt(R('j'),length(R('successors'))),B('next',get(R('successors'),R('j'))),
        guard(inrange(R('next'),R('n')),'E_IR',R('path'),'reachable fallthrough outside function'),B('old',get(R('height'),R('next'))),
        I(eq(R('old'),-1),B('height',put(R('height'),R('next'),R('after'))),B('queue',append(R('queue'),R('next'))),otherwise=(guard(eq(R('old'),R('after')),'E_IR',R('path'),'inconsistent stack height at join'),)),inc('j')),inc('i')),E(O(ok=C(True)))])
# Strongly ordered metadata admission, source checked graph semantics are
# not delegated to C++. No graph source/IR code included in target metadata.
metadata_fields=['id','index','ports','locals','returns','exits','type_params','effect_mask','requires_atomic','may_pause','code']
fn('function',['fn','functions','index'],[
    B('path',cat('$/ir/functions/',num(R('index')))),guard(fieldset(f,metadata_fields),'E_IR',R('path'),'invalid function metadata fields'),
    guard(all_(is_('text',get(f,'id')),gt(length(get(f,'id')),0),isnum(get(f,'index')),eq(get(f,'index'),R('index'))),'E_IR',R('path'),'invalid dense function identity'),
    guard(F('valid_names',names=get(f,'type_params')),'E_IR',R('path'),'invalid generic parameter names'),
    B('vars',get(f,'type_params')),B('i',C(0)),W(lt(R('i'),length(R('vars'))),guard(not_(has(C({'any':1,'unit':1,'i64':1,'bool':1,'text':1,'context':1,'task':1,'group':1}),get(R('vars'),R('i')))),'E_IR',R('path'),'generic shadows built-in type'),inc('i')),
    B('effects',get(f,'effect_mask')),guard(all_(isnum(R('effects')),any_(*(eq(R('effects'),m)for m in (0,1,128,129,256,257,384,385))),is_('bool',get(f,'requires_atomic')),eq(get(f,'requires_atomic'),False),is_('bool',get(f,'may_pause')),eq(get(f,'may_pause'),ge(P('mod',R('effects'),C(256)),128))),'E_UNSUPPORTED',R('path'),'scheduler, atomic or foreign effects outside synchronous codegen subset'),
    guard(F('valid_type',type=get(f,'returns'),vars=R('vars')),'E_UNSUPPORTED',R('path'),'unsupported return descriptor'),
    guard(all_(F('valid_names',names=get(f,'locals')),F('valid_names',names=get(f,'exits')),gt(length(get(f,'exits')),0),is_('list',get(f,'ports')),le(length(get(f,'ports')),length(get(f,'locals')))),'E_IR',R('path'),'invalid local, exit, or port layout'),
    B('ports',C([])),B('types',C([])),B('i',C(0)),W(lt(R('i'),length(get(f,'ports'))),B('port',get(get(f,'ports'),R('i'))),
        guard(fieldset(R('port'),['id','slot','type']),'E_IR',R('path'),'invalid port record'),
        guard(all_(is_('text',get(R('port'),'id')),eq(get(R('port'),'id'),get(get(f,'locals'),R('i'))),isnum(get(R('port'),'slot')),eq(get(R('port'),'slot'),R('i'))),'E_IR',R('path'),'stable parameter slot mismatch'),
        guard(F('valid_type',type=get(R('port'),'type'),vars=R('vars')),'E_UNSUPPORTED',R('path'),'unsupported parameter descriptor'),
        B('ports',append(R('ports'),get(R('port'),'id'))),B('types',append(R('types'),get(R('port'),'type'))),inc('i')),
    # The runtime named-port map requires dense parameters in stable sorted ID order.
    B('seen',C({})),B('i',C(0)),W(lt(R('i'),length(R('ports'))),B('seen',put(R('seen'),get(R('ports'),R('i')),C(True))),inc('i')),
    guard(eq(P('keys',R('seen')),R('ports')),'E_IR',R('path'),'noncanonical stable parameter order'),
    B('code',get(f,'code')),guard(all_(is_('list',R('code')),gt(length(R('code')),0),le(length(R('code')),20000)),'E_IR',R('path'),'invalid instruction count'),
    B('shapes',C([])),B('parts',C([])),B('i',C(0)),
    W(lt(R('i'),length(R('code'))),B('row',get(R('code'),R('i'))),guard(all_(is_('record',R('row')),has(R('row'),'pc'),isnum(get(R('row'),'pc')),eq(get(R('row'),'pc'),R('i'))),'E_IR',R('path'),'noncanonical program counter'),
      B('shape',F('instruction',row=R('row'),fn=f,functions=R('functions'))),I(not_(get(R('shape'),'ok')),E(R('shape'))),
      B('shapes',append(R('shapes'),R('shape'))),B('parts',append(R('parts'),cat('L',num(R('i')),': {static const auto source_path=',parse_cpp(get(R('row'),'path')),'.as_text();s.tick(source_path);',get(R('shape'),'text'),'}\n'))),inc('i')),
    B('checked',F('flow',shapes=R('shapes'),code=R('code'))),I(not_(get(R('checked'),'ok')),E(R('checked'))),
    B('meta',cat('{bind::Function f;f.id=',parse_cpp(get(f,'id')),'.as_text();f.ports=bind::selfhost::strings(',transport(R('ports')),');f.locals=bind::selfhost::strings(',transport(get(f,'locals')),');f.param_types=',parse_cpp(R('types')),'.as_array();f.returns=',parse_cpp(get(f,'returns')),';f.exits=bind::selfhost::strings(',transport(get(f,'exits')),');f.type_params=bind::selfhost::strings(',transport(R('vars')),');f.effect_mask=',num(R('effects')),';p->by_id.emplace(f.id,p->functions.size());p->functions.push_back(std::move(f));}\n')),
    B('native',cat('[[gnu::noinline]] static bind::Value bind_selfhost_fn_',num(R('index')),'(bind::aot::State& s,bind::aot::DenseArgs args,bind::aot::Captures captures){bind::aot::Frame frame(s,',num(R('index')),',std::move(args),std::move(captures));bind::selfhost::Stack st;goto L0;\n',P('join_text',R('parts'),C('')),'L',num(length(R('code'))),':throw bind::Error("E_END","reachable fallthrough");}\n')),
    E(O(ok=C(True),meta=R('meta'),native=R('native')))])
fn('codegen',['ir'],[
    guard(fieldset(R('ir'),['schema','entry','functions','imports']),'E_IR','$/ir','expected describe(Program) schema 1'),
    guard(all_(isnum(get(R('ir'),'schema')),eq(get(R('ir'),'schema'),1)),'E_IR','$/ir/schema','unsupported IR schema'),
    guard(all_(is_('list',get(R('ir'),'imports')),eq(length(get(R('ir'),'imports')),0)),'E_UNSUPPORTED','$/ir/imports','foreign imports outside synchronous codegen subset'),
    B('functions',get(R('ir'),'functions')),guard(all_(is_('list',R('functions')),gt(length(R('functions')),0),le(length(R('functions')),4096)),'E_IR','$/ir/functions','invalid function count'),
    guard(inrange(get(R('ir'),'entry'),length(R('functions'))),'E_IR','$/ir/entry','invalid dense entry'),
    # Validate declarations before validating call destinations of other functions.
    B('i',C(0)),B('seen',C({})),B('decls',C([])),B('targets',C([])),B('total',C(0)),
    W(lt(R('i'),length(R('functions'))),B('f',get(R('functions'),R('i'))),guard(fieldset(R('f'),metadata_fields),'E_IR','$/ir/functions','malformed definition'),
      guard(all_(is_('text',get(R('f'),'id')),gt(length(get(R('f'),'id')),0),is_('list',get(R('f'),'ports')),is_('list',get(R('f'),'code'))),'E_IR','$/ir/functions','malformed definition ID/ports/code'),
      guard(not_(has(R('seen'),get(R('f'),'id'))),'E_IR','$/ir/functions','duplicate function ID'),B('seen',put(R('seen'),get(R('f'),'id'),C(True))),B('total',add(R('total'),length(get(R('f'),'code')))),guard(le(R('total'),200000),'E_RESOURCE','$/ir/functions','total codegen instruction limit'),
      B('decls',append(R('decls'),cat('static bind::Value bind_selfhost_fn_',num(R('i')),'(bind::aot::State&,bind::aot::DenseArgs,bind::aot::Captures);\n'))),B('targets',append(R('targets'),cat('bind_selfhost_fn_',num(R('i'))))),inc('i')),
    B('i',C(0)),B('meta',C([])),B('native',C([])),W(lt(R('i'),length(R('functions'))),B('derived',F('function',fn=get(R('functions'),R('i')),functions=R('functions'),index=R('i'))),
      I(not_(get(R('derived'),'ok')),E(R('derived'))),B('meta',append(R('meta'),get(R('derived'),'meta'))),B('native',append(R('native'),get(R('derived'),'native'))),inc('i')),
    B('source',cat('// Generated by Bind selfhost codegen. Static native control; no instruction decoder.\n#include "selfhost_codegen_support.hpp"\n',P('join_text',R('decls'),C('')),
      'static std::shared_ptr<const bind::Program> metadata(){auto p=std::make_shared<bind::Program>();p->entry=',num(get(R('ir'),'entry')),';\n',P('join_text',R('meta'),C('')),'return p;}\nstatic std::vector<bind::Value> constants(){return {};}\n',P('join_text',R('native'),C('')),
      'int main(int argc,char** argv){return bind::selfhost::entry(argc,argv,metadata,constants,{',P('join_text',R('targets'),C(',')),'},256);}\n')),
    E(O(ok=C(True),kind=C('cpp'),runtime=C('bind-selfhost-cpp-v1'),source=R('source')))])

if __name__=='__main__':
    Path(__file__).with_name('codegen_sync_wave2.json').write_text(json.dumps({'schema':1,'entry':'codegen','defs':D},sort_keys=True,separators=(',',':'))+'\n')
