# Native v0 工具入口

编译只依赖 C++20 / g++，不以 Python 作为原生运行时。

    make -j4
    build/bind check examples/native_core.json
    build/bind translate examples/native_core.json
    build/bind run examples/native_core.json
    build/bind compile examples/native_core.json /tmp/bind-core
    /tmp/bind-core '{}'

check 使用同一 frontend 验证并 lower。translate 输出内部 IR 的实际 opcode、槽索引、调用和控制边等，不生成机器码。run 抛弃源码 AST 后只执行 lowered bytecode。compile 使用同一 checked Program 生成直接函数/控制流代码并调用系统 C++ 编译器，输出独立 ELF，拒绝覆盖。生成物不链接主 VM dispatcher 或 Python，不需要原图再执行。

run 的参数是稳定端口 ID JSON对象：--args '{...}'，大输入可 --args-file path。--entry ID选择函数；--budget N；--max-frames N。VM帧上限默认65536，AOT C++调用栈默认256并保留明确限制；需要精确对照此边界时使用相同 --max-frames 256。IR/字节码步数与 Python 参考调度步数不同，不把二者当同一单位。

纯计算默认直接 VM，不经事件队列。显式 --scheduler（或 --cells/--post）进入原生 native_scheduler，同一个 lowered VM 在 Pause 边界交给原生调度器。--cells JSON创建此次运行的共享数据格；--post JSON为根上下文的外部事件列表，[{event,value,delay?,priority?,allow_expired?}]；--until 虚拟毫秒；--max-turns 上限。实际状态、事件、迟到事件、事务回执返回；未完成不冒称成功。这是进程内运行，不是通用持久支付服务，也不等同OS线程worker API。AOT当前拒绝异步和外部调度边界。

JSON输入严格读取，文件上限64 MiB；CLI保留实际trap code/path/steps。value只返回可运输值；引用符号只可检查，不能从JSON重获运行时所有权。

    python3 -m unittest discover -s tests -p 'test_cli_differential.py' -v
    python3 -m unittest discover -s tests -p 'test_scheduler_cli.py' -v
    python3 experiments/benchmark.py --output build/bench-new.json

差分与性能测试需要冻结Python参考目录；默认同级 bind-vr-frozen-1241，可设 BIND_VR_REFERENCE。测试使用完全同图同输入并避免改动参考源码。构建和运行原生二进制不依赖该Python参考。
