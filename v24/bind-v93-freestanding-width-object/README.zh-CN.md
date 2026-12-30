# Bind 0.1 独立 AMD64 裸机器对象（有限标量子集）

这是现有 Bind checked IR 的真实直接机器码后端。不生成 C/汇编作为
程序权威，不链接 C++ VM、libc、异常运行时，不使用 syscall、浮点/
SIMD 或 red-zone。旧用户态解释/编译器、旧 schema4 对象后端不变。

## 实际范围

输入必须是原 core 已独立验证的**原样 canonical schema5 checked IR**，
本后端另做严格的独立标量控制流/类型/栈证明。不把 schema5 改名为
schema4，不把源码改写为另一门语言。纯同步、无 imports、constraints、
atomic_regions、泛型、状态、资源、回调、暂停、递归。仅 i64、u64、
u32、Bool，整数/位运算、checked/wrap、比较、移位、显式转换、
Bool 逻辑、选择、局部、条件/循环、有限无递归直接调用。最多64
函数、每函数8192指令、总200000指令、操作数栈64、内部机器栈
经独立分析不超过4096字节；每实际指令扣一单位 caller fuel。

示例中有独立 Python 数学预期，与真实原 source VM、原 independent
run-ir、生成的 ET_REL 以及 no-libc static caller 一致。例子均为
自有合成源码，不包含第三方内核或其转换结果。

## 构建

在完整当前 Bind kit，使用已有原编译器/对应 core 的实际 translate
取得 canonical checked IR。保留原 graph 为唯一权威。

    python3 -I -B freestanding_emit.py --kit "$KIT" \
      --ir checked.json --expect-ir-sha "$(sha256sum checked.json | cut -d' ' -f1)" \
      --output app.o --manifest app.o.manifest.json

对象是 AMD64 ELF64 ET_REL；manifest 列出稳定 DefID→实际符号和
PortID/类型顺序、checked IR SHA、每个原组件 pin、真实独立 core
检查、内部栈上限、仅已定义内部 PC32 call relocation 等。无未定义
符号；无动态装载需求。当前是单独明确的 checked-object构建入口，
未宣称全部语言或现行普通项目 compile 已自动支持这个新裸对象目标。

## 调用 ABI（不是 Linux 内核原生函数签名）

    uint32_t bind_SYMBOL(uint64_t *out, uint32_t *fuel, uint64_t ...);

SysV AMD64：前两个参数是 caller 提供有效、可写、正确对齐、互不
重叠的内存（out 8B，fuel 4B）；其余按 manifest 的稳定端口顺序，
使用完整64位 carrier，u32/Bool高位必须零且Bool仅0/1。内部最多
16个值端口，固定栈空间直接显式分配，callee 保留 rbp。参数指针
非空、对齐、重叠有基本检查，但任意无效地址不是可被机器对象
安全探测的内存；调用者须确保有效性、有效生命周期、无并发修改。
成功 status0 才写 out；失败不写 out，fuel 可能已扣除。status1
overflow、2 fuel exhausted、3 badarg、4 divide zero、5 shift bounds。
调用者不能忽略状态而把未初始化 out 当结果。文件发布不覆盖旧
目标，普通异常回滚自己已发布文件，不承诺崩溃原子多文件事务。

在真正 Linux kernel 使用还需要明确 C/kernel ABI wrapper、构建系统、
运行环境、栈预算、内核模块/内核链路及实际 kernel/QEMU 测试。
这里的 no-libc static caller 是 Linux **用户态**进程测试，与实际
内核执行不同；不声称整 Linux 已翻译或内核已启动，不声称该用户态
测试等价于内核可用。
