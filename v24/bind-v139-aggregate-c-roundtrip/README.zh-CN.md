# Bind → 真 C → 新 Bind 图（受限值语义双向 addon）
此次验证的不是把历史 Bind 图或映射文件恢复回来。由原普通已检查
Bind 图派生真实 GNU C11，再在真实 C 源中把唯一 checked add 调用改为
checked sub。旧/改后一律重新运行官方 GCC14 AST(raw)/SSA/CFG 与
libclang19 实际类型和字段布局，重新构造两个新图。导入器不读原图、
原 IR、原生成 map 或旧批准；其输入只有当前 C 源、精确受审核 header、
显式选定 C 函数与新输出路径。两份新图同一新 DefID/Port 身份、原
canonical inverse 精确；唯一业务语义差异为 add→sub。返回 record 字段
使用实际 C 声明名（由原生成器散列命名），不声称恢复原字段名或迁移
旧 NodeID/Store。

当前仅支持这类有明确定义域的单个闭合纯 C 函数：一个按值传入、
初始化的 u8 list 表示（真实 struct 里 n 和固定 item[16385]），
i64 索引和 u8 算术参数；完整 record 返回列表和一个 u8 字段。
逻辑长度 0≤n≤16385，所有实际读取元素已初始化，按值拷贝、无引用
逃逸、外部状态或任意指针。只允许有界无环 CFG 中已证明的两个
signed-negative+unsigned-length guard、同一有效 list/index 访问、
现有 header 中真实 checked u8 add/sub、完整持久 put、精确全部结果
字段初始化/retval 和终端 dead clobber。get 错误必须先于算术错误。
现有 GCC raw 缺第二结果字段的部分描述，由官方 libclang Cursor 的
实际完整 FieldDecl/USR、offset、type、extent 和 designated-init
引用补全；不按名字猜布局。真实 GCC raw/SSA 与官方 libclang
调用声明/定义相互核对；原 GCC scalar SSA checker 没有被放宽。
当前实现是狭义的外围研究适配器，不是通用 C/任意 goto/指针
转换器，不含外部库、未验证任意机器码 ABI 或原生 Bind、完整 V137
闭包的反向导入、SQLite 或 Linux 内核。原标准未改。未承诺超出
固定 C 容量的值与 Bind 对任意 list 的行为相等。

## 实际证据
独立 Python 模型在执行前冻结 77 个输入/变体。
真实 GCC14+UBSan 原/改 C、各新图 Bind source VM 以及独立 IR 共
各154 次，同独立模型的完整 record/list/错误完全一致。21 个输入
实际改变行为：原25成功、43 E_BOUNDS、9 E_OVERFLOW；改后19成功、
43 E_BOUNDS、15 E_OVERFLOW。所有未改元素完整比较，负索引/空列表/
一越界错误保持优先于算术错误。每变体74原批执行+3原单例（由原
1MiB批输入上限预先决定），原 source/IR 每例步数一致；不与 C
声称 fuel 等价。C 另有两种每变体真实格式/容量拒绝，退出70且
无 stdout，和语义错误区分。C 编译器报告的保守栈帧总和98720B，
不是进程精确峰值。11 个静态元数据/SSA 组件故障控制确实拒绝，
不是11个实际 C 可执行负例。无生产权威、业务规则批准或 Store。

## 独立复现（实际做过精确公开源码子集，不是全仓库或全平台测试）
需要自己取得可信、精确已验证 V130 Linux x86_64 工具包（原安装
核心与独立检查工具，不是源码预览）。同时需要本机锁定的
GCC14 driver/cc1/specs、libclang19 与原实际系统头文件版本，见
两个 HEADER-LOCK.json 和 DEPENDENCY-SCOPE.json。此 addon 不
分发编译器、第三方系统头字节、生成 C/Bind/IR、编译器 dump、
二进制、实际私有收据、批准或数据库。
仓库中只须三个确切旧源码文件，详见依赖清单；不要手写替代解析器。
本地工作目录使用普通私有路径、可信工具链环境、无需网络或安装
额外工具。两个新工作路径不能位于仓库/kit 中，不能覆盖已有输出。

令 ADDON 指向本 addon 目录（保留与 v24 旧依赖目录的相对位置），
KIT 指向真实 V130 kit，WORK 指向尚不存在的独立可写目录。
先按原工具包说明运行其实际 scope verifier。以下为真实验证过的
流程（Python 请勿用 -O；所有输出均新建）。

```sh
mkdir "$WORK"
cd "$WORK"
python3 -B "$ADDON/freeze_fixture.py"
python3 -B "$ADDON/generate_fixture_c.py" "$KIT" "$WORK"
for variant in original edited; do
  p="$WORK/$variant/program.c"
  python3 -B "$ADDON/run_static.py" "$p" \
    "$WORK/$variant/bind_checked_width.h" \
    bind_value_24c5cddbe53b73e2086d1d47 \
    "$(sha256sum "$p" | cut -d' ' -f1)" \
    "$WORK/$variant-reimport"
done
python3 -B "$ADDON/check_fixture_imports.py" "$KIT" "$WORK" \
  "$WORK/reimport-checked"
```

freeze_fixture.py 仅生成自己数学模型和 original wire；生成
wrapper 使用原普通 check/translate/独立 check-ir，调用已公开 V137
真实 C value emitter，然后做唯一显式 add→sub 改动产生第二 C 源，
不生成 map 文件。之后 run_static.py 对每份实际公开生成 C
重跑真实编译器：原正式 header、固定 GCC -S + raw/SSA、真实
libclang19 AST/类型和完整 include 锁，既不 link 也不运行 C。
它产生 detached 未检查候选，检查 wrapper 再使用原普通 inverse、
check/translate/check-ir。不能将静态候选或检查通过称为业务批准。
仅固定本研究 fixture 的 canonical、IR 和候选 source 可由最后
wrapper 以明确历史 hash 核对。未知 C 或其它函数拒绝，不做自动迁移。
生成器和检查 wrapper 是本次新包装源码；旧测试 importer 仅调整
metadata.py 一行公开相对目录，lower.py/run_static.py 原字节保留。

本次实际独立新精确源码子集（3个旧源依赖、不用旧 C、graph、map、
dump 或 IR）确实重新生成原/改 C，两次真实编译器导入，两个
candidate-wire.json 和 proof.json 均与以前实证逐字节相同，
最后又实际检查并 independently translate/check-ir：每变体
7个完整 canonical/registry/transport/IR/检查收据逐字节相同。
此包装回归没有重跑154全矩阵；先前完整154实际证据与本次包装
实证分开计算。原生成器内部仅支持这类确定布局，在本地不同工具链
或者 include bytes/类型/SSA 不同会拒绝；不放宽身份。

own_protocol.c 是自有可读 C 测试 harness（不是导入器输入）。
如需自行调用刚生成的真实 C，可在每个独立 original 或 edited
目录复制该文件后使用普通 GCC14/UBSan：
```sh
cp "$ADDON/own_protocol.c" "$WORK/original/"
cd "$WORK/original"
gcc -std=gnu11 -O1 -Wall -Wextra -fstack-usage \
  -fsanitize=undefined -fno-sanitize-recover=undefined -c own_protocol.c -o own_protocol.o
gcc -fsanitize=undefined -fno-sanitize-recover=undefined own_protocol.o -o selected-c
printf 'OWN-AGGREGATE-1 1 0 1 0\n' | ./selected-c
```
输入前缀、amount、index、length、完整 bytes；正常输出前缀、
changed、length、完整 bytes。选择的示例原结果是 modified byte 1，
改后同输入 checked underflow。E_BOUNDS/E_OVERFLOW 正常语义失败
退出70并 stderr；格式/容量错误区分报错，输出设备失败退出71。
这只是值协议，不是原始 C ABI；完整154矩阵验证不作为源码附件。
