# Bind → 真 C → 新 Bind：有限前缀列表更新循环（源码 addon）
承接 V139 已实际验证的无环聚合值双向转换，新增一个真实自然循环的
外围兼容路径；原 V139 和 Bind 0.1 核心不改。原普通 checked Bind
图经 V137 真 C value emitter 生成 C，实际手改其中唯一 checked u8
add→sub 调用（i64 索引增量未改），分别重新运行官方 GCC14 raw/SSA/
CFG 与 libclang19 语义/类型/布局检查，构造两个新的 Bind 图。
导入器不读原图、旧 IR、生成 map 或旧批准。新的 DefID/Port 身份
来自实际 C 函数/有序参数/声明，record 字段保留实际 C 声明名；
不恢复原字段名、旧 NodeID 或迁移 Store。

本范围是一个按值传入已初始化只读逻辑 byte list 表示（实际 C
struct 包含 n 与 item[16385]）、signed i64 count、u8 amount，
完整返回 record {更新列表, 已处理 signed i64 数量}。逻辑容量
明确 0≤n≤16385，真实 C 数据必须完整有效初始化。循环 i=0 起，
当 i<count：先检查 get(state,i)，再 checked u8 add 或 sub，
再 persistent put 更新状态，最后 checked i64 i+1；正常退出返回
当前完整状态。count<=0 正常返回未改列表和0，不把 count 裁剪至
n；当访问越界时先于该次算术报错。先前迭代的算术错误优先于
未来越界。业务 trap 不返回部分状态。已通过的 productive guard
证明 0≤i<n≤16385，下一 i+1 不超过16385；无隐含扩大语义域。

真实 GCC CFG 40 blocks/42 edges，单自然循环 preheader6→header7，
latch36→7。实际 scalar phi 初始零及 latch checked 递增值；
实际聚合值 l_3 是循环携带的 C memory storage，不伪称 scalar phi。
先初始化，逐次证明 current list/index、两个 signed-negative/
unsigned-length guard 的实际唯一前驱与 trap-only 分支，原
get→checked byte→put→checked i64 increment 顺序。两项新状态
先用独立临时值计算，随后按原普通 structured Activate keep
同一循环更新；完整 exit record/retval 与末尾 dead clobbers，
无别名/逃逸/未初始化读。实际官方 libclang完整字段声明、身份、
布局、designated initializer 和 helper definition；实际只允许
明确窄 AST/SSA 操作，无通用 C 任意 goto、指针/volatile/host、
任意 loops/多调用组合。该检查仅适用本研究形状，不声称整个 V137
大闭包可以重新导入，不是机器码原始 C ABI、原生 Bind、完整
Linux/SQLite 迁移或生产 Store/批准。不承诺超出 C 容量的行为。

## 真实验证结果
执行前冻结 independent model 149 输入/变体，覆盖空列表、负/零
count、逐步边界、signed 极端 count、0/255 等 byte 边界、
原/改语义与不应修改的 suffix；长度16385 的测试仅 count0/1/2，
不运行昂贵的全容量循环。真实 GCC14+UBSan 原/改 C、新图 actual
source VM 和 independent checked IR 各298次，完整值/异常完全
与独立模型一致。40 个实际可观察行为变化；原99成功/21 bounds/
29 overflow，改89成功/21 bounds/39 overflow。
每变体146原批＋3原单（按原1MiB typed input cap 预定），同一原
核心和15m budget；source/IR 每例步数相等（总19690/18056），
不声称与 C fuel 等价。真实 C 两个格式/容量负控/变体退出70、
stdout空，与语义 trap 区分。实际 compiler 报告保守栈帧总和
98816B，不是精确进程峰值。16 个 in-memory 静态 compiler
metadata/SSA 错误控制真实拒绝（错误 phi/guard/carry/字段身份等），
不是16个实际 C 执行错误。未发布保密实证或业务批准。

## 实际独立源码子集复现
需自行取得真实精确验证的 V130 Linux x86_64 kit（原安装核心与
独立工具，不是源码预览），本机可信 GCC14 driver/cc1/specs、
libclang19、实际精确系统头版本，见两份 HEADER-LOCK.json 与
DEPENDENCY-SCOPE.json。V139 是前代实现/源码来源；本 addon 自己
只改变独立兼容外围。实际运行依赖旧 V136 clang_meta.py、V137
typed_cfg.py/emit_c_value.py 三个确切已有源码。旧 acyclic 实现
和工具权限不变。未分发第三方系统头、工具链、生成 C/Bind/IR、
编译器 raw dump、binary、私有实证、数据库或批准。

ADDON 指向本目录（位于 v24 与旧依赖同级），KIT 指向已通过原
实际 scope verifier 的 V130 kit，WORK 是不存在的新独立目录，
不应在安装/源码根内。普通 Python，勿用 -O。不自动联网或安装
工具，输出新建不覆盖。真实完整 exact-source subset 的复现：

```sh
mkdir "$WORK"
cd "$WORK"
python3 -B "$ADDON/freeze_fixture.py"
python3 -B "$ADDON/generate_fixture_c.py" "$KIT" "$WORK"
for variant in original edited; do
  p="$WORK/$variant/program.c"
  python3 -B "$ADDON/run_static.py" "$p" \
    "$WORK/$variant/bind_checked_width.h" \
    bind_value_a0bfa89f6333e2f857c8075e \
    "$(sha256sum "$p" | cut -d' ' -f1)" \
    "$WORK/$variant-reimport"
done
python3 -B "$ADDON/check_fixture_imports.py" "$KIT" "$WORK" \
  "$WORK/reimport-checked"
```

独立模型与原图由 fixture 自己生成；生成 wrapper 真正调用原
check/translate/check-ir 和 V137 emitter、随后唯一确定 C 源修改，
不生成 map。run_static.py 使用当前 C/header 重新运行官方 GCC14
和 Clang19，产生未检查 detached candidate；不读取历史原 graph、
IR 或任何 map。最后 wrapper 核对本 fixture 两个精确候选并真实
执行原 ordinary direct inverse/check/translate/independent check-ir；
检查通过不是业务批准。未知形状明确拒绝，不承诺任意 C。
本次新独立源码子集实际重现两个 C、两份候选 graph/proof 字节
exact、每变体7个 canonical/registry/transport/IR/原检查收据字节
exact，无 map 文件。这是包装 clean-source 子集验证，不是完整
仓库/其它平台测试，未重跑298次实际运行；完整298矩阵是先前
单独实证。新增 wrapper 是自己的包装代码；实际 loop lower.py
和 run_static.py 不改测试时字节，metadata.py 仅改公开相对路径。

own_protocol.c 是自有可读测试 harness，不是导入器输入。
如需自行执行刚生成的真实 C：

```sh
cp "$ADDON/own_protocol.c" "$WORK/original/"
cd "$WORK/original"
gcc -std=gnu11 -O1 -Wall -Wextra -fstack-usage \
  -fsanitize=undefined -fno-sanitize-recover=undefined -c own_protocol.c -o own_protocol.o
gcc -fsanitize=undefined -fno-sanitize-recover=undefined own_protocol.o -o selected-c
printf 'OWN-AGGREGATE-LOOP-1 1 1 1 0\n' | ./selected-c
```

输入为前缀、amount、count、length、完整 bytes；正常输出为前缀、
processed、length、完整 bytes。该例原返回处理1个元素、byte1，
改后同输入 checked underflow。正常退出0；E_BOUNDS/E_OVERFLOW
语义 trap 退出70，独立传输/容量错误也退出70但报不同错误；输出
设备失败退出71。不声称原子输出流、任意 C ABI 或原生 Bind。
