# 真实 C 五函数参数帧验证 → Bind（有界研究）
这是 Bind 自有的 C SQLite provider 内部纯验证路径，不调用 SQLite。原文件已公开，引用其现有路径，遵守项目 MITNC-1.0 许可；这里不重复打包其源码、系统头、工具链、原 compiler dump、生成图、IR、可执行文件、批准、业务数据或任何私有证据。
## 实际发生了什么
真实原 C 中 statement_args 先校验调用帧，再调用 valid_sql；仅成功后才调用 params_decode。后两者共享原 utf8，params_decode 还调用原 le。共五个原定义。真实记录布局由 GCC14 raw/SSA 与官方 libclang19 AST/类型/字段交叉核验；旧 SSA helper 重新从真实 compiler 数据构造代码，不从旧图恢复。唯一共享 utf8 定义保留，字节读取/PGC 分支和状态更新使用既有 Bind 0.1 语义；memchr 的指针结果只观察 NULL，转换为有界的零字节检测，不是宿主调用。
已实际完成的独立合成样例165个：原 GCC14 正常与 UBSan C、原 Bind VM、独立 checked IR 四路完整状态一致。44成功、121正常失败，其中75失败已发生部分字段写入；全部32 Cell 的字段、逻辑区域/偏移及状态保留。原 C caller 的输入 backing、参数/结果元数据不变。实际 C 动态依赖仅 libc（UBSan版另有 libubsan），未连接/调用 SQLite。源与IR步数逐例相等，总6,576,888，最大1,996,603；这不是 C 燃料或性能等价。5个另行测试的域外请求分别拒绝：每个 span 超4096、present 长度不符、非3参数记录、非32个状态 Cell -> E_BOUNDS；额外 raw address -> E_TYPE。没有执行非法 C 指针。
范围：仅这个已审核的源/工具链/结构形状，稳定有效、互不重叠的 caller-owned backing，固定3参数记录，Params32 独立状态，两个只读 span 各≤4096，指针仅保留 presence 和经过证明的逻辑 region/offset。原 C 的更大合法输入没有被偷偷映射为 false，域外拒绝。非通用 C 指针/ABI/别名、SQLite执行、Bind直接原生机器码、反向 C↔Bind、完整 Linux 皆未声称。
## 怎么复现（高级，可选）
公开源码需要原有确切依赖。这里的 independent_model.py、clang_probe.py、original_reference.c 和实际 research 源完全同字节。lower.py 的转译函数体与实际通过的修正版逐字节相同；main 的本地依赖绑定、portable_inputs.py、prepare_inputs.py 的运输验证为独立新源码包装，静态检查通过、**尚未实际运行这份 portable 包装**。历史实际效果不冒称这份源包装的 clean replay。若任一 SHA 或编译器 shape 不合，不放宽/替换。
请先独立取得合法的公开项目源码目录 PUBLIC 的准确版本。从本目录的 DEPENDENCY-SCOPE.json 核对原路径/SHA，SYSTEM-DEPENDENCIES.json 只列133个系统头的实际哈希、大小及本机 GCC14、cc1、libclang19 文件哈希，不包含这些系统文件。按源许可使用。需要相同本机 Linux AMD64 LP64 编译器环境、普通未优化 Python。
在自己全新目录（非源码仓库、非已接受工程）中，设 ADDON 为本目录的绝对路径，PUBLIC 为准确源码根的绝对路径：
    PYTHONDONTWRITEBYTECODE=1 python3 -I "$ADDON/portable_inputs.py" "$PUBLIC" "$PWD/compiler-phase"
    PYTHONDONTWRITEBYTECODE=1 python3 -I "$ADDON/lower.py" "$PWD/compiler-phase" "$PUBLIC" "$PUBLIC/v24/bind-v135-fixed-structured-state" "$PWD/detached-wire"
前一个步骤只做真实 compiler metadata，不链接/执行 provider；第二个步骤从本地得到未检查的候选图，检查历史 wire SHA（不同即保留草案并拒绝），不创建权威、不导入旧图或旧数据。公开包装未执行。
独立测试输入模型（可单独生成，不给 importer）：
    mkdir own-model
    (cd own-model && python3 -I "$ADDON/independent_model.py")
    python3 -I "$ADDON/prepare_inputs.py" "$PWD/own-model/FROZEN-EXPECTED.json" "$PWD/detached-wire/proof.json" "$PWD/detached-wire/wire.json" "$PWD/own-cases"
实际原 C 参考 harness 可用相同 GCC14、原合法 provider 及其两个头目录，以 -ffunction-sections -fdata-sections -Wl,--gc-sections 编译，另建 UBSan 版本；必须先核对完整 link/undefined closure 不含 SQLite/dlopen/provider runtime、有效 backing 条件，才运行自有 inputs.txt。具体旧真实 compiler 命令为 GCC14 -std=gnu11 -O0 -fno-builtin -ffreestanding -S -fdump-tree-original-raw -fdump-tree-ssa-raw -MD；历史原 dump SHA 单独在依赖表（非分发 raw 数据）。
未检查 wire 仍需原完整安装工具链的普通 canonical inverse、原 check、translate、独立 check-ir 后才允许按原预算运行源 VM 与独立 checked IR。原 V37 核心实际 SHA 在依赖表。当前无独立完整可执行 installer 或通用自动化的 portable full-matrix runner 在此附件；切勿用手工补图或跳过原 checker。精确的历史实际证据私有保存，本目录只提供自己原创代码和准确的范围说明。
另见：[CFG forest 与类型活跃性内部优化研究](optimizations/README.zh-CN.md)（源码和自有合成控制，尚未接入本入口）。
