// Independent IR transport and ordinary primitive tests. This executable
// deliberately has no C++ source lowering dependency; build it with only
// json/selfhost_ir/vm/value_ops/heap/ffi + C provider.
#include "selfhost_ir.hpp"
#include "vm.hpp"
#include <iostream>
using namespace bind;
using J=Json;using O=Json::Object;using A=Json::Array;
namespace {
unsigned checks=0;
void expect(bool ok,const std::string& message){++checks;if(!ok)throw std::runtime_error(message);}
template<class F>void reject(F fn,const std::string& code){
    try{fn();throw std::runtime_error("expected "+code);}
    catch(const Error& e){expect(e.code==code,"expected "+code+", received "+e.code+": "+e.what());}
}
J op(int pc,std::string name,int a=0,int b=0,O extra={}){
    O row{{"pc",pc},{"op",std::move(name)},{"a",a},{"b",b},{"path","$/fixture/"+std::to_string(pc)}};
    row.insert(extra.begin(),extra.end());return row;
}
J constant(int pc,J value){return op(pc,"const",0,0,{{"literal",std::move(value)}});}
J primitive(int pc,Prim prim,std::string name,int argc){return op(pc,"prim",int(prim),argc,{{"primitive",std::move(name)}});}
J fn(std::string id,int index,A ports,A locals,J returns,A code,A exits=A{"value"}){
    return O{{"id",std::move(id)},{"index",index},{"ports",std::move(ports)},{"locals",std::move(locals)},
             {"returns",std::move(returns)},{"exits",std::move(exits)},{"type_params",A{}},
             {"effect_mask",0},{"requires_atomic",false},{"may_pause",false},{"code",std::move(code)}};
}
J port(std::string id,int slot,J type){return O{{"id",std::move(id)},{"slot",slot},{"type",std::move(type)}};}
J fixture(){
    // Stable slot IDs are canonical a,b, but authored argument evaluation
    // order is b then a. No AST or source lowerer creates this IR.
    auto diff=fn("diff",0,{port("a",0,"i64"),port("b",1,"i64")},{"a","b"},"i64",{
        op(0,"load",0),op(1,"load",1),primitive(2,Prim::Sub,"sub",2),op(3,"end")
    });
    auto main=fn("main",1,{},{},"i64",{
        constant(0,2),constant(1,7),op(2,"call",0,2,{{"edges",A{1,0}}}),op(3,"end")
    });
    auto sum=fn("sum",2,{port("n",0,"i64")},{"n","i","s"},"i64",{
        constant(0,0),op(1,"bind",1),constant(2,0),op(3,"bind",2),
        op(4,"load",1),op(5,"load",0),primitive(6,Prim::Lt,"lt",2),op(7,"jump_false",17),
        op(8,"load",2),op(9,"load",1),primitive(10,Prim::Add,"add",2),op(11,"bind",2),
        op(12,"load",1),constant(13,1),primitive(14,Prim::Add,"add",2),op(15,"bind",1),
        op(16,"jump",4),op(17,"load",2),op(18,"end")
    });
    return O{{"schema",1},{"entry",1},{"imports",A{}},{"functions",A{diff,main,sum}}};
}
J& code(J& graph,size_t fid,size_t pc){return graph.at("functions").as_array().at(fid).at("code").as_array().at(pc);}
void ir_tests(){
    auto source=fixture();
    auto validated=std::make_shared<const Program>(load_selfhost_ir(source));
    VM vm(validated);
    expect(vm.call().as_i64()==5,"stable call edges wrong");
    expect(vm.call("sum",{{"n",Value::i64(5)}}).as_i64()==10,"loop execution wrong");
    expect(vm.call("sum",{{"n",Value::i64(0)}}).as_i64()==0,"empty loop wrong");
    VM limited(validated,Limits{30,100});reject([&]{limited.call("sum",{{"n",Value::i64(100)}});},"E_BUDGET");
    auto invalid=[&](auto mutate,std::string code_name="E_IR"){
        auto graph=fixture();mutate(graph);reject([&]{(void)load_selfhost_ir(graph);},code_name);
    };
    invalid([](J& j){code(j,1,2).at("edges")=A{0,0};});
    invalid([](J& j){code(j,1,2).at("edges")=A{0,2};});
    invalid([](J& j){code(j,1,2).at("a")=3;});
    invalid([](J& j){code(j,0,2).at("primitive")="add";});
    invalid([](J& j){code(j,0,2).at("b")=3;});
    invalid([](J& j){code(j,0,2).at("a")=int(Prim::Write);code(j,0,2).at("primitive")="write";},"E_UNSUPPORTED");
    invalid([](J& j){code(j,0,0).at("op")="emit";},"E_UNSUPPORTED");
    invalid([](J& j){code(j,2,7).at("a")=19;});
    invalid([](J& j){code(j,2,7).at("a")=999999;});
    invalid([](J& j){code(j,2,1).at("op")="pop";code(j,2,1).at("a")=0;});
    invalid([](J& j){code(j,2,4).at("a")=99;});
    invalid([](J& j){code(j,2,0)=op(0,"load",1);});
    invalid([](J& j){code(j,2,7).at("a")=9;}); // stack mismatch at merge
    invalid([](J& j){code(j,2,18).at("a")=1;});
    invalid([](J& j){code(j,1,0).at("literal")=true;});
    invalid([](J& j){j.at("functions").as_array()[1].at("returns")="text";});
    invalid([](J& j){j.at("functions").as_array()[1].at("returns")=O{{"cell","i64"}};},"E_UNSUPPORTED");
    invalid([](J& j){j.at("functions").as_array()[1].at("effect_mask")=1;},"E_UNSUPPORTED");
    invalid([](J& j){j.at("functions").as_array()[1].at("may_pause")=true;},"E_UNSUPPORTED");
    invalid([](J& j){j.at("functions").as_array()[1].at("type_params")=A{"T"};},"E_UNSUPPORTED");
    invalid([](J& j){j.at("imports")=A{O{}};},"E_UNSUPPORTED");
    invalid([](J& j){j.at("functions").as_array()[1].at("index")=0;});
    invalid([](J& j){j.at("functions").as_array()[0].at("locals")=A{"b","a"};});
    invalid([](J& j){code(j,1,0).as_object()["hidden"]="bad";});
    // Multi-exit wraps an explicit reason; admitted as pure data.
    auto multi=O{{"schema",1},{"entry",0},{"imports",A{}},{"functions",A{fn("main",0,{},{},"i64",
        {constant(0,9),op(1,"end",1)},A{"ok","error"})}}};
    VM exits(std::make_shared<const Program>(load_selfhost_ir(multi)));
    expect(to_json(exits.call())==J(O{{"reason","error"},{"value",9}}),"explicit multi-exit wrapper wrong");
}
void primitive_tests(){
    Heap heap;
    auto run=[&](Prim op,std::vector<Value> values){return apply_primitive(op,values,heap);};
    auto record=from_json(O{{"z",1},{"a",2}});
    expect(to_json(run(Prim::Keys,{record}))==J(A{"a","z"}),"canonical sorted keys");
    expect(run(Prim::Has,{record,Value::text("a")}).as_bool(),"has present");
    expect(!run(Prim::Has,{record,Value::text("none")}).as_bool(),"has absent");
    auto changed=run(Prim::Put,{record,Value::text("a"),Value::i64(3)});
    expect(to_json(changed)==J(O{{"z",1},{"a",3}})&&to_json(record)==J(O{{"z",1},{"a",2}}),"record put mutated source");
    auto added=run(Prim::Put,{changed,Value::text("b"),Value::text("new")});
    expect(to_json(added)==J(O{{"a",3},{"b","new"},{"z",1}}),"record insert");
    expect(run(Prim::DropKey,{record,Value::text("nothing")})==record,"drop absent key");
    expect(to_json(run(Prim::DropKey,{added,Value::text("b")}))==to_json(changed),"drop present key");
    auto list=from_json(A{1,2,3});
    expect(to_json(run(Prim::Put,{list,Value::i64(1),Value::i64(4)}))==J(A{1,4,3})&&to_json(list)==J(A{1,2,3}),"list put copied");
    reject([&]{run(Prim::Put,{list,Value::i64(-1),Value::i64(1)});},"E_BOUNDS");
    expect(to_json(run(Prim::Slice,{list,Value::i64(1),Value::i64(2)}))==J(A{2}),"half-open list slice");
    auto unicode=Value::text("中🐉a");
    expect(run(Prim::Slice,{unicode,Value::i64(1),Value::i64(2)}).as_text()=="🐉","Unicode scalar slice");
    expect(run(Prim::Slice,{unicode,Value::i64(3),Value::i64(3)}).as_text().empty(),"empty text at end");
    reject([&]{run(Prim::Slice,{unicode,Value::i64(0),Value::i64(4)});},"E_BOUNDS");
    auto bytes=run(Prim::TextBytes,{unicode});
    expect(bytes.as_list().size()==8&&run(Prim::BytesText,{bytes})==unicode,"UTF8 byte roundtrip");
    reject([&]{run(Prim::BytesText,{from_json(A{256})});},"E_BOUNDS");
    reject([&]{run(Prim::BytesText,{from_json(A{0xed,0xa0,0x80})});},"E_TYPE");
    expect(run(Prim::I64Text,{Value::i64(INT64_MIN)}).as_text()=="-9223372036854775808","signed i64 text");
    expect(run(Prim::TextI64,{Value::text("-9223372036854775808")}).as_i64()==INT64_MIN,"decimal min roundtrip");
    reject([&]{run(Prim::TextI64,{Value::text("9223372036854775808")});},"E_OVERFLOW");
    reject([&]{run(Prim::TextI64,{Value::text("1 ")});},"E_TYPE");
    expect(!run(Prim::IsI64,{Value::boolean(true)}).as_bool()&&run(Prim::IsBool,{Value::boolean(true)}).as_bool(),"boolean is not integer");
    expect(run(Prim::IsText,{unicode}).as_bool()&&run(Prim::IsUnit,{Value{}}).as_bool(),"text/unit predicates");
    auto ref=Value::ref(heap.allocate("cell",Value::i64(1)));
    expect(run(Prim::IsRef,{ref}).as_bool(),"reference predicate");
    reject([&]{run(Prim::JsonText,{ref});},"E_TYPE");
    auto value=from_json(O{{"z","a\n\t\r\"\\🐉"},{"a",A{true,nullptr,7}}});
    auto json=run(Prim::JsonText,{value});
    expect(json.as_text()==dump(to_json(value))&&run(Prim::TextJson,{json})==value,"generic canonical JSON");
    reject([&]{run(Prim::TextJson,{Value::text("{\"a\":1,\"a\":2}")});},"E_SCHEMA");
    expect(run(Prim::JoinText,{from_json(A{"a","","🐉"}),Value::text("/")}).as_text()=="a//🐉","linear text join");
    expect(run(Prim::JoinText,{from_json(A{}),Value::text("/")}).as_text().empty(),"empty join");
    reject([&]{run(Prim::JoinText,{from_json(A{"a",1}),Value::text("/")});},"E_TYPE");
    Value dag=Value::i64(0);
    for(int i=0;i<25;++i)dag=Value::list({dag,dag});
    reject([&]{run(Prim::JsonText,{dag});},"E_RESOURCE");
    reject([&]{run(Prim::TextBytes,{Value::text(std::string(MAX_VALUE_NODES,'a'))});},"E_RESOURCE");
}
}
int main(){
    try{ir_tests();primitive_tests();std::cout<<"SELFHOST_IR_TRANSPORT_PASS checks="<<checks<<" no source lower linked\n";return 0;}
    catch(const Error& e){std::cerr<<e.code<<" "<<e.path<<" "<<e.what()<<"\n";}
    catch(const std::exception& e){std::cerr<<e.what()<<"\n";}
    return 1;
}
