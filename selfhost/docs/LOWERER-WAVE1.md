# Bind 自产 IR 与首波整编译器固定点

## 权威来源
- compiler/checker.json：独立、真正以Bind实现的检查器；compiler/lowerer.json：实际将源图降为 describe(Program) schema1；compiler/codegen.json：真正以Bind实现的目标C++代码生成器。
- compiler/master.json 只是三者普通稳定DefID定义合并，唯一入口 compile(source:any)，真实依序 check(source)→lower(source)→codegen(ir)，任何结构错误透传。生成脚本只是机械写/合并 Bind AST，不读取目标并替代执行。
- 共享host通过通用容器/文本操作、JSON输入输出、Value/Heap/runtime、系统C++编译器提供基础能力。独立 load_selfhost_ir 验证的是已经产生的 IR，不替目标程序执行旧 native lower；旧stage0 checker/lower用作种子或显式独立对照。
- 单独调用 lowerer 是结构性检查后的转换组件，不替代完整的独立类型/控制流 checker。完整 master 先查后降再生成目标。任何原生执行自产 IR 使用独立 verifier；不得绕过任一层。

## 首波实际支持与边界
支持多定义、稳定端口ID、按源边求值顺序直接调用、定义/参数/record键确定性排序，变量bind/unbind，once/keep、短路and/or、const/ref/list/record、普通数值/文本/容器及通用辅助primitives。Unicode稳定ID的JSON pointer路径保留~0/~1；stage0路径截断规则对应。

首波明确拒绝非纯宿主效果/heap/资源/C callback/FFI imports/async/atomic、closure/invoke、非空泛型与多出口。已有stage0完整v1.1实现和标准库/本机接口兼容能力仍保留，不表示自举阶段首波已能编译所有这些语言功能。独立 linker ELF/组件流水线可链接包，但当前master固定点不是 bundle 内嵌linker/meter。

## 实际入口
1. 机械生成源：python3 compiler/build_lowerer.py；python3 compiler/build_master.py（输出规范源图，不生成目标IR）。
2. seed里执行真正Bind lowering：build/bind run compiler/lowerer.json --args-file JSON --budget 1000000000，JSON形如 {"source":<图对象>}。结果的 value 是真实describe IR。
3. 对自产 IR：build/bind run-ir IR.json --entry ID --args-file Args.json --budget 100000000; IR是上一步value对象，拒绝source graph或 malformed IR，不调用native lower。回执 loaded_ir_vm / verify_ir。compile-ir提供独立旧native emitter的对照基线，不是自举代码生成。
4. 整编译器自编译：python3 experiments/master_fixedpoint.py --output NEW_DIR（必须不存在）；实际 stage0 seed执行Bind master，然后Stage1/Stage2独立ELF编译同一母图，比较实际生成的C++、完整descriptor与ELF SHA；故意更改 int_add alias 编译映射，使新编译器自身固定点改变，新heldout在同输入下返回不同值。具有实际输出才算通过。
5. 通用目标构建：python3 experiments/build_generated.py DESCRIPTOR.json NEW_ELF；只消费成功的 codegen descriptor（或实际artifact transport的value），写确切generated C++，用固定local C++ compiler与json/heap/value_ops链接，不调用旧frontend/emitter/VM循环；不覆盖目标，不接受来自descriptor的编译flags。输出ELF/运行库/源码SHA。该工具不是恶意C++ sandbox，只用于受信任的本地编译链产生的descriptor。
6. 独立证据：python3 -B -m unittest discover -s stage2-tests -p test_lowerer.py -v，actual run-ir、整对象IR对照、源/IR拒绝和端口/控制流/Unicode用例。

实际首波证据位于 stage2-evidence/lower 及 master-proof；后者 result.json records complete/failure 等。独立contract heldout/错误图/跨包库测试由另一个测试组保留。当前源图在V2工作区，旧V1.1冻结目录完全不修改。

## 下一波 draft
compiler/wave2-drafts/lowerer.json 是独立非覆盖草稿：新增直接rank1 generics声明类型（仅保留已独立检查的符号类型）和任意声明exit index、多出口direct call。实际 lower 在 stage2-evidence/lower-wave2/fixture.json（identity text/i64 + true/false出口）产生与 stage0 整IR相等的证据。不能在 loader/独立checker/实际AOT端到端验收完成前称首波已支持这些能力，也不可把draft合入已冻结的master证明。
