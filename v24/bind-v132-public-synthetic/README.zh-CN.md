# 原 C 库实际使用：CRC32 双向兼容的独立运行证据

这次不是重写 CRC32。原 C 程序直接调用已有 zlib CRC32；Bind 导入后，仍通过原已审核的 Bind.Zlib@1.3.1 能力调用同一既有静态机器码。导入/反投命令只做静态检查，不运行库，也不自动授予权限。实际运行必须使用原已审核的解释执行能力接口和明确、单次的已有 zlib-crc32 权限；库锁本身不授予任何权限。

实例：原版先计算左段缓冲区，再计算右段；编辑 Bind 图后，第二次改为再次计算左段。原 C 有 seed、两个指针、两个长度，共五个物理声明端口；Bind 包使用原有三个有名参数 seed、left_bytes、right_bytes，长度由已审核的字节适配器从真实输入列表派生，不能随意独立指定。

## 实际结果

- 15 种有效的合成缓冲区场景 × 4 个 seed，原始/修改版本各60个用例，共120个成对执行结果。43个结果确实变化。
- 真实 GCC 编译的原 C 函数与独立修改后的 C 函数链接精确既有 zlib 静态库；C 原程序、Python binascii、预先计算的纯整数 CRC32 模型、实际 Bind 普通包解释执行、独立 checked IR 执行全部一致。Bind 两路每个正例均16步。
- 10个拒绝对照（原始/修改各5）：不提供已有明确权限时 E_FFI_DENIED，0步；负 seed 或超过 UINT32_MAX 时 E_FFI_CALL；字节小于0或超过255时 E_FFI_BOUNDS，输入错误两路6步。没有添加新的提供器、运行授权、外部数据或文件/网络端点。
- 真实 C 调用测试了有效稳定的同一底层缓冲区、重叠/相同/不相交只读子段及非空指针的零长度。Bind 侧是已审核字节值列表，不声称原始物理地址安全、零拷贝互操作、任意指针或所有权推断。实际最长测试缓冲区1024字节；原已审核策略上限1MiB，本轮不声称完成该极限压力测试。
- 独立 C 参考程序是 GCC 真正编译的独立可执行程序，验证了原 libz.a 的静态符号且不依赖 libz DSO；并没有把它冒称为 Bind 原生代码。Bind 侧仍使用原普通解释执行 host capability 路径，未验证纯标准 workspace 或直接原生 host ABI。

## 使用方式

先用现有 c-library import-source 静态导入（显式源文件及调用契约哈希）。输出包含 ordinary module package、exact origin、已审核的原库接口包及 lock。其 package 是导入后的可编辑权威；原 C 代码可由 c-library export-source 按当前图、原 base、原 contract 和 origin 哈希检查后重新生成。

若你确认要在自己的合成数据上运行这个已审核能力，使用导入结果提供的实际 core 路径及该 core 的准确 SHA256，单独通过普通运行命令明确允许原有 zlib-crc32 权限：

    bind run --package imported/app.package.json --package-entry frame_crc \
      --library-dir imported/library --library-lock imported/library.lock.json \
      --core REVIEWED_CORE_PATH --core-sha256 REVIEWED_CORE_SHA256 \
      --allow-host zlib-crc32 \
      --args '{"seed":0,"left_bytes":[1,2],"right_bytes":[3]}'

不带 --allow-host zlib-crc32 的默认调用会被拒绝。不要把指针声明或库锁理解为运行许可，也不要向该命令提供真实用户敏感数据用于示例测试。

## 独立原 C 验证（随附原创合成代码，仅源码）

gen.py 生成确定性的有效合成输入和纯整数预期值；fixtures/original.c、edited.c 是分别编写的原始/修改程序；Runner.c 是独立调用者。实际验证时使用自己已获得并核验的原 zlib 静态库归档，确认匹配已审核版本。未附第三方库、编译产物、实际授权记录、私有日志或真实用户数据。

    python3 gen.py
    gcc -std=c11 -O2 -c fixtures/original.c -o original.o
    gcc -std=c11 -O2 -Dframe_crc=frame_crc_edited -c fixtures/edited.c -o edited.o
    gcc -std=c11 -O2 fixtures/Runner.c original.o edited.o "$LIBZ_A" -o oracle
    ./oracle < oracle-input.txt

LIBZ_A 由运行者显式指定自己已经核验的原 zlib 静态归档。不要随意替换为其他 ABI 或未知 DSO。每行两个整数，分别对应原始和修改后源程序的 CRC32 结果；与 gen.py 生成的 cases.json 对照。本次没有发布、增加或永久保存任何运行权限。
