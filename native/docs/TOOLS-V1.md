# Native v1 本地工具入口
以下命令在源码目录执行。需要 C11/C++20 编译器、Linux 与本地 SQLite 运行库（持久化通过确定 ABI）。不调用外部网络/支付服务。

## 使用
    make -j3 all build/native-durability-worker build/native-composite build/bind-mini-run
    build/bind check examples/native_core.json
    build/bind translate examples/native_core.json
    build/bind run examples/native_core.json
    build/bind compile examples/bootstrap_sample.json build/my-sum
    build/my-sum '{"source":100000}'

静态同步AOT输出ELF，新输出路径不可覆盖已有文件。解释器必先 lower；同步AOT不接受foreign或调度边界。显式使用异步原生编译：

    build/bind compile examples/native_scale.json build/scale-aot --scheduler
    build/scale-aot --args '{"n":1000}' --quantum 1 --revision 1
    build/bind run examples/native_scale.json --scheduler --args '{"n":1000}' --quantum 1

async artifact 链接真实生成continuation和共享runtime调度层，不含解释指令step循环；每个已编译region内执行实际CPU代码。quantum=1才是精细相同调度选项，扩大quantum会改变任务交织，必须单列。显式取消事件、host事件、共享cells支持与VM对照；未授权C能力默认拒绝。AOT artifact 是不可变源图的派生产物；原生CLI compile回执中的source_revision/snapshot hash是实际输入证据，artifact运行时 --revision 是当前运行标签，不能用手填该值倒推另一源已编译。

## 最小包/语言兼容规则的实际入口
    python3 experiments/foreign_call.py examples/foreign_call.c.txt       --bundle examples/foreign_sdk_bundle.json       --sdk examples/foreign_sdk_rules.json       --variables '{"a":"i64","c":"i64"}' --output build/foreign-app.json
    build/bind link build/foreign-app.json
    build/bind run build/foreign-app.json --args '{"a":9,"c":5}' --allow-host builtin-c
    build/bind compile build/foreign-app.json build/foreign-app-aot --scheduler
    build/foreign-app-aot --args '{"a":9,"c":5}' --allow-host builtin-c

结果58。app三个输入通过规则连接真实stable DefID/ports；内部Bind表达乘减与C add能力适配，native VM与AOT调用同一个可信C provider物理对象。无运行时grant则拒绝。bundle中不重复业务定义：link提取应用入口依赖闭包，精确包/版本引用、私有/缺失检查；raw bundle不允许snapshot/bind拍平编辑，需改原package对象再link。当前仅最小本地传输，不是完整包管理器。

foreign_stream.cpp.txt 示例把 cout 风格有序插入转为现实可验证的**模拟缓冲** [a,b]，不是完整std::ostream。只支持声明纯mini i64变量/字面量；副作用/运算符/重载猜测拒绝，C参数不擅自决定未定义/未指定求值次序。

## 不可变本地版本快照
    build/bind snapshot examples/native_scale.json
    build/bind bind examples/native_scale.json --path '["defs","Hot.add","body",0,"value","args",1,"value"]' --value 2 --expect 1

输出中的 snapshot 对象可保存为新JSON文件；真实版本库检查 transport/content hash，重建base/overlay后lower。run、translate、check、compile可直接接受合法snapshot；对snapshot使用与其不同的 --revision 拒绝。null解除本地override而非写一个null常量。snapshot只是单版本可移植精确包络，不等于序列化所有历史/活栈/运行中对象，不直接提供多进程数据库CAS。

## 持久化、回归与测量
    make -j3 test
    python3 experiments/native_composite.py --tasks 10000 --workers 8 --output build/composite-proof
    python3 experiments/benchmark.py --output build/benchmark-pure.json --repeats 3 --sizes 1000 10000 100000
    python3 experiments/benchmark_async.py --output build/benchmark-wave.json --repeats 3 --sizes 100 1000 10000
    python3 experiments/bootstrap.py --output build/bootstrap-proof --try-aot

composite-proof 保存完整逐任务/提交/版本、native version包络、两个独立SQLite数据库、真实故障退出/SIGKILL/恢复结果以及0/1/100/10k/100k与5k+5k版本测试。全为本地模拟服务。Python参考冻结目录通过 BIND_VR_REFERENCE 环境变量可指向另一个绝对路径； native 执行不调用Python语义。三端同源/同输入、独立结果校验、真实编译/翻译/执行阶段单列。纯同步和cooperative异步基准不混算。mini 自举只证明已支持的单函数mini子集，非全语言自举。

逐项映射见 VR95-MATRIX.csv / VR95-GAPS.md；本轮限制明确保留。
