# Bind → 真 C → 新 Bind：带自然循环的闭合聚合函数调用（研究源码 addon）

## 先读这个例子

不是把 C 当成 Bind 的权威源码，也不是把旧图藏在转换工具里。这条研究路径从自有的普通 Bind 0.1 程序开始，经原独立检查后的 IR 输出普通静态 C 函数。修改 C 的一处运算，再用真实 GCC14 raw/SSA/CFG 和 libclang19 声明、类型、布局检查重新构造**新的** Bind 图。导入器只读取这次 C、精确原 checked helper 头、两个实际 C 函数名和该次输入摘要；不读取旧图、IR、map、参考答案、业务批准或数据库。

原程序：
- 一个 `UpdatePrefix(bytes,count,amount)` 循环，先 checked get，再 checked u8 加法，再 put，再 checked i64 递增，返回完整 {bytes,processed}。
- 一个 `ApplyTwo` 调用它两次。第一次以当前列表和第一组参数运行；把第一次返回的实际列表字段作为第二次输入，再完整返回第二次的 record。若第一次出错，不运行第二次。
- 将输出 C 中唯一一个 `bindw_u8_add_checked` 改成 `bindw_u8_sub_checked`，两个调用都得到新行为；索引递增保持不变。不是在 caller 复制/内联 callee 算法。

实际 C 中 callee 40 个 CFG 块、一个自然循环，真实 scalar phi 和循环携带的聚合内存值。caller 是 16 个 CFG 块的无分支链，两个直接静态 user-to-user call（第一个实际 GCC return-slot optimization，第二个普通返回槽），聚合按值返回、复制，按实际字段声明身份读取列表，并完整返回第二个结果。单个无用的投影字符串地址仅分配 SSA 定义且证明未被引用；没有任意指针读写或逃逸支持。新的 DefID、PortID 与字段身份来自本次官方编译器解析的有序参数和声明，不恢复旧 NodeID 或 Store。

### 有效范围

仅已初始化的固定上限逻辑 byte list 0≤n≤16385（实际 C struct n 与 item[16385]），两个 signed i64 count、两个 u8 amount。两个循环均使用 checked 语义；负或零 count 对该轮不作修改，不裁剪 count 到长度；访问越界先于该次算术，较早 trap 先于较晚 trap。成功返回完整列表与第二次处理数量，未更新的后缀保持。有限外部数据域不是任意指针内存安全保证。测试最大长度只用每轮 count≤2；不承诺满容量循环的资源时间。

原 V140 单自然循环 proof 源码原样复用，外层只 admit 明确的按值两调用结构、已初始化聚合存储、实际 Port 参数顺序、真实字段声明、完整 retval 和终末 dead clobber。同类型参数交换、额外调用、递归、其他指针、额外控制/地址/写入等不在本研究契约内，拒绝而不是猜业务含义。不是任意 C、通用 FFI/ABI、机器码直接 Bind native、完整 V137 重新导入、全 Linux/kernel/SQLite、Android/Windows 兼容、业务批准或当前正式物理 kit 集成。无核心语义修改。

## 真实、独立审计通过的先前结果

真实官方 GCC/Clang fresh 导入 original/edited 均通过实际原普通 inverse/check/translate/independent check-ir，新 canonical/IR 仅 callee 的 checked u8 add→sub 一处差异、两个新 DefID 和全部新 port registry 保持。一共123个不同的独立测试输入，在实际运行之前冻结模型，两版本各123。普通 GCC14 C、GCC14+UBSan、Bind source VM、独立 checked IR 各246次完整一致（总984次路由执行，不是984个不同输入）。原77成功/29 E_BOUNDS/17 E_OVERFLOW，改73成功/30 E_BOUNDS/20 E_OVERFLOW；39个实际可观察结果改变。错误 C 退出70且 stdout 为空；验证每个成功完整列表和 processed。独立 source/IR 每例步数相同，总38230/37596；每变体120例既有批＋3例原有单条传输，受既有1MiB typed input cap，15m预算，不扩大原核心。GCC保守编译器栈帧合计 normal214544B、UBSan214848B，不是进程峰值，不能与 C fuel 等价。模型记录“首轮/次轮”和失败 index 仅是诊断，运行报告未单独证明该阶段 trace；可观察错误码比较。没有运行时间优越性结论。

实际另外5个 C 编译-only 负例：4个有效 C 经过真实 Clang/GCC metadata 后，被本研究结构 proof 拒绝（同类型 count 交换、额外直接调用、增加指针比较并调用 trap、递归 callee）；指针比较例实际拒绝原因是额外调用，不冒称独立通用别名证明。1个错误 C 把 i64 字段赋给 list，官方 Clang 实际类型诊断。均无候选或 SUCCESS，未执行这些无效 C。另16个 in-memory 编译器记录变化负例实际拒绝，不充当16个真实 C 执行负例。先前实际全部原始证据由独立审查通过。本公开相对路径包装是新 source-only proposal，**尚未独立重新运行整个公开源码包装**；实际结果属于此前精确独立研究，不能把源文件路径调整冒称新的实际结果。

## 初学者：复现实际程序

需自行拥有真实、已通过原 scope verifier 的精确 V130 Linux x86_64 kit，不是 source preview。此处仅源码，既不分发工具链/系统头/生成的 C 或 IR/二进制/私有执行记录，也不自动下载安装。真实环境为 GCC14（精确 driver/cc1/specs）、libclang19、Python3.13 及锁定的系统头；见 DEPENDENCY-SCOPE.json、V140 的两份 HEADER-LOCK。另一工具链明确拒绝，不承诺兼容。可信本地一次性测试环境，不是恶意代码 sandbox；所有源文件从一致原 repo 取得并核对 SHA。不要对未经审查的外部 C 使用此研究工具；不使用 -O。

设定 ADDON 为实际本目录绝对路径（位于 v24/ 下），KIT 为实际精确安装根，WORK 为新隔离绝对路径（不要位于源码或安装根内，不用 symlink）。下列命令生成真实 own 示例（不是从过去结果还原）：

```sh
mkdir "$WORK"
mkdir "$WORK/predecessor" "$WORK/fixture" "$WORK/reimport"
(cd "$WORK/predecessor" && python3 -B "$ADDON/../bind-v140-aggregate-loop-c-roundtrip/freeze_fixture.py")
(cd "$WORK/fixture" && python3 -B "$ADDON/freeze_model.py" &&
 python3 -B "$ADDON/author_graph.py" "$WORK/predecessor/wire.json")
python3 -B "$ADDON/generate_fixture_c.py" "$KIT" "$WORK/fixture"
```

前代 fixture 生成自有循环原图，仅供新样例作者复用其已知 source；重新导入命令绝不读它。当前独立123例模型先冻结，然后编写自有图、经真实原 checker + V137 emitter 新生成 C，包装只做唯一 checked add→sub 编辑，不生成 map。请先打开 newly generated `fixture/original/program.c` 和 `fixture/edited/program.c` 查看这处不同。

## 进阶：实际 C→新的 Bind 图→独立检查/完整矩阵

以下使用新输出草稿。严格锚定输入/父路径 regular-file身份，no symlink、inode/mode/ctime/mtime/nlink/raw exact，精确依赖原源码 bytes 而非 pyc，拒预先模块 alias，Python 必须按命令使用隔离非优化模式。原 C 在 trusted local 工具链通过 actual fresh libclang19 与 GCC14 -S 生成编译 metadata（不执行 C）；只读分析，候选尚未 approved。若任何拒绝，保留 DRAFT 和错误，不覆盖、不重试旧目录。没有 SUCCESS.json 就没有成功的候选。SUCCESS 也不是业务批准或生产 durable transaction。不要把它当恶意同 owner 竞态或 OS 入侵防护。

```sh
for variant in original edited; do
  p="$WORK/fixture/$variant/program.c"
  env -i PATH=/usr/bin:/bin LANG=C LC_ALL=C \
    /usr/bin/python3.13 -I -S -B "$ADDON/fresh_import.py" \
    "$p" "$WORK/fixture/$variant/bind_checked_width.h" \
    bind_value_7075f9ba9866dc6b81d7eb85 \
    bind_value_a0bfa89f6333e2f857c8075e \
    "$(sha256sum "$p" | cut -d' ' -f1)" \
    "$WORK/reimport/$variant-reimport" || exit 1
done
python3 -B "$ADDON/check_fixture_imports.py" "$KIT" \
  "$WORK/reimport" "$WORK/reimport-checked"
```

原 checked core 对两个新的候选真实 ordinary direct inverse/check/translate/independent check-ir。比较哈希不是用过去结果代替当前运行；若不同则拒绝。本包装明确限定 self-owned exact fixture，而不是对自定义 C 承诺支持。

下面是独立研究用完整矩阵源码配方（公开包装未新跑；原精确研究全部已审查通过）。仅在自己新隔离目录，真实运行原/改生成的 C 和独立 Bind source/IR，不能换输入或把当前输出当答案：
```sh
python3 -B "$ADDON/prepare_execution.py" "$WORK/fixture" \
  "$WORK/reimport-checked" "$WORK/run"
python3 -B "$ADDON/replay_fixture.py" "$KIT" \
  "$WORK/fixture" "$WORK/reimport" "$WORK/run"
```
`own_protocol.c` 是可读测试 transport，不是导入器输入。先只看一个样例（原 C 的 amount1=1/count1=1，amount2=1/count2=1，length=1，byte=0）：
```sh
printf 'OWN-AGGREGATE-CALL-1 1 1 1 1 1 0\n' | "$WORK/run/original/selected-c"
```
预期原版 `OWN-AGGREGATE-CALL-1 1 1 2`，减法版首轮 checked underflow。不运行非法 C，格式/容量拒绝与业务 trap 区分，输出设备失败退出71；无原子输出流保证。完整运行建议额外保留至少1.5GiB /tmp，源包装不下载不自动清理，不能覆写现有工程。
