# 显式可移植 UTF-8 / 流式 CSV 库（研究源码）

两个新增自有普通包：Bind.UTF8.Portable@1、Bind.CSV.Stream.Portable@1。不是新底层标准、语言 profile 或核心；原 Bind.UTF8@1、旧 CSV.Stream@1、原批准与已安装目录不修改、不自动迁移。原 UTF8 feed 使用当前原 V37 不接受的 list_concat，先前真实 E_REF 保留；新包仅在自有 UTF8 的两处连接表达式改用本地纯 typed append 循环，保留原状态/校验，CSV 的三处依赖调用改指向新 UTF8 坐标。此转换增加工作及调用，不能认为耗时/资源完全等同旧程序。

## 使用范围

两个 JSON 是普通包源，不是已编译对象。使用显式新坐标，不替换旧包或将它加入当前正式自动目录。需要原工具支持的显式 library placement / lock 与精确依赖；使用者先实际 check/translate/independent check-ir 并独立审查业务规则。原依赖 Bind.Std@9 canonical SHA256 为 0e2c2add94c217565bd6d29af1b2d7380b558c4f107f7fb78ae292b960a161d9；CSV 另依赖 Bind.UTF8.Portable@1 canonical SHA256 为 974c0a376ec1694fc109f9e5f9a46da3e369e1796cd0849cc9aee7df4f31d437。这里不重复打包原 Std9；实际生成项目的 lock 应包含其真实需求的精确包，不能拿旧批准或猜测的版本代替。

- CSV start()：返回初始状态记录；feed(bytes, state)：显式命名参数，bytes 是 list<i64>，每项为0–255的字节；返回类型化 Ok{rows:list<list<text>>,state} 或 Error。每次只把实际 Ok 返回的 state 交给下一次 feed，并收集当次新完成 rows，不能任意修改状态、假造缺失数据或把错误当作成功。
- finish(state)：返回同形 Ok 或 Error；正常结束时收集最后未结束的合法行。有状态错误、UTF8 编码错误、引号/CR、边界/字节等独立 Error 变体；不隐式访问文件、宿主/网络，实际外部读入由现有显式调用方式负责。
- UTF8 包另外公开 start/feed/finish/collect；feed/finish 返回事件与状态，而非 CSV 的 rows，不能混用两个状态/结果类型。本轮实际 CSV 路径不证明 UTF8 collect 的独立运行。源码保留4096字节块、1024列、65536字段/原始行字节等限制；这里只说明已写的限制，不宣布全部边界实测。

## 实际证据与未验证范围

在原不变 V37 真实工具上，CSV start/feed/finish 已分别实际 source check、translate 和独立 check-ir。随后两份不同的自有合成有限输入经独立复核：

- 最小单块：start、feed、finish，实际完整状态逐次传递，最终单字段单行；原 source 与独立 IR 各3次真实调用，完整值一致，每路1,499步，峰值4帧。
- 12字节的三块输入（5/6/1）：含引号内逗号和换行、多字节 UTF-8 汉字跨块、CRLF 跨块；start、3次feed、finish，原 source 和独立 IR 各5次真实调用，逐步完整状态一致，独立预期最终一行两列（第一列含逗号/换行/汉字，第二列为普通文本），finish 没有多余行。每路4,952步，峰值4帧。

这是两份有限输入，共16次实际调用；不是独立案例全集、任意 CSV/Unicode 或资源上限/错误路径均通过，未完成全部冻结 fixtures。步数不是速度基准；没有新 native、Gate、Store、业务批准、用户文件处理授权、正式目录或新安装。此处只公开自己的两个包源码与用法说明，不发布测试原始输入、旧私有 fixtures、执行回执、权威或第三方派生内容。沿用原 MITNC 许可及冻结 Bind 0.1。

### 后续：同一字节输入的另一种分块

经独立复核的实际验证将上文同一12字节输入改为一次 feed。原 source 与独立 IR 各实际执行 start/feed/finish 共3次，累计 rows 与最终完整 state 和原三块（5/6/1）结果逐字段一致。单块每路3,211步、三块每路4,952步；仅是解释执行步数，不是实际耗时或速度结论。三种工作流合计22次真实调用，仍仅两份不同字节输入，未验证该输入的全部分块或一般分块不变性。

依赖 resolve 成功不等于精确原 core check 成功，也不等于实际 run；三者分别验证。单次 feed 返回 Error 不意味此前成功 feed 已交付的 rows 被撤销，更不代表整份文件或整个业务会自动回滚；需要调用方独立控制完整验证及输出发布。

### 后续实际：错误输入与跨块未完成编码

两份新增的独立预设错误输入已实际经独立复核：

- 同一4字节错误输入使用既有已核实初始状态，分别拆成两块或一次 feed。原 source 与独立 IR 各实际执行3次 feed：拆块首块交付一条已完成记录，后块返回类型化 UnexpectedQuote、全局 offset=3，没有 rows/state；一次 feed 返回相同错误及偏移，同样没有 rows/state。此前已交付记录不自动撤销，不保证整份文件或业务回滚。
- 一份1字节截断 UTF-8 输入使用既有已核实初始状态，原 source 与独立 IR 各实际 feed、finish：feed 保留待完成编码，输入 offset=1、CSV scan offset=0；finish 返回类型化 Encoding 错误，begin=0、end=1、offset=0，InvalidUtf8(truncated)，没有 rows、成功后继 state 或成功关闭。两路实际完整值一致；feed/finish 分别544/467步，不是耗时。

至此三条成功完整流程22次真实调用、错误输入6次 feed、截断输入4次 feed/finish，合计32次原 source/独立 IR 实际调用、4份不同字节输入。复用此前真实初始状态不另计 start；错误调用不算完整成功流程。仅证明这些有限输入/分块/错误及状态传播，不代表所有 CSV/UTF-8、完整 fixtures、整份文件/宿主效果回滚、新 native/Gate/Store、正式目录或新安装。原包、依赖、核心、冻结标准与许可不变。

### 后续：完整冻结有限测试矩阵与中型流式数据

新增一轮真原 V37 source / 独立 checked IR 对照：冻结的19个合法输入、17个错误输入、8个状态控制均取得符合独立预期的实际返回值。16个短合法输入分别进行单块、全部单切点（含空块）及适用逐字节输入，共127种流程；另3个合法容量用例以及3个越界用例，覆盖1024列、65536原始行字节/字段边界、4096字节块限制。剩余14个错误输入涵盖引号、CR、NUL、UTF-8截断/非法起始字节/越界字节、错误优先级与单次 feed 原子性。另测成功关闭后的 feed/finish 拒绝、偏移溢出和无效 UTF8 pending 协议状态。字段上限被原始行上限包含，不能据此声称独立 FieldLimit 分支被触发。透明状态控制只是数据检查，不是流历史真实性证明。

中型独立合成输入实际139101字节、3072条逻辑记录，分别按4096/1024字节块输入。两路原 source/独立 IR 均产生全部精确预期行、相同最终状态及独立整数汇总1413218分；没有整份输入一次性传入旧64KiB解析器，也没有实际文件/网络权限。每路实际累计25938598/26103826步，单次最高779291/197956步；整个新矩阵单次最大7803594步、峰值4帧。步数不是吞吐或真实内存测量。

本轮683对真实原 source/独立 IR 调用，共1366次；未发现上述有限测试的语义差异。短分块/容量/中型批次的原安装树外层审计因与测试并行的同一 CLI 目录时间元数据变化而保留 HOLD（全部9121文件内容与身份及其他目录身份核对一致），不能把这些批次重标为历史完整外层通过。其他批次原有或明确更新后的完整基线验证通过。此处为作者实际记录，独立全量复核另行报告；不是任意长度所有分块的数学证明，也不是完整 UTF8/CSV 标准实现、native、Gate、Store、正式目录或新安装。

附加 `fixtures.py` 与 `verify_matrix.py` 为自己的合成数据与可复现源码测试路径；后者按精确原 V37 core SHA、公开包与 Std9 canonical identity 重建同一三个入口，执行原 check/translate/check-ir 并逐步传递真实状态。此便携脚本是从本轮实际测试驱动整理的源码候选；其 bootstrap 已实际用精确原 core 与两个已公开包的相同字节、Std9 验证三入口原检查/翻译/独立 IR，再执行 source/IR 各一次真实 start，完整初始状态、元数据、23步、峰值3一致。此额外2次 bootstrap 调用独立于上面的1366次矩阵。未宣称另一次公开树冷构建或便携脚本全量重跑。示例（Linux，已有精确原 V37 core 与本仓库 Std9 源文件；选择新空输出目录、保证磁盘空间）：

```sh
export PYTHONDONTWRITEBYTECODE=1
python3 -I -S -B verify_matrix.py --core /path/to/exact/bind-core-flow-fix --stdlib ../v15-standard-library/stdlib/Bind.Std@9.json --stage small --output /path/to/new-empty-dir
```

可选阶段 bootstrap（仅入口检查及真实 start）、small、negative、state、bounds、extra、medium；每次另计两路 startup 调用，每阶段用独立新目录。若原 core/包 SHA 不匹配或真实检查拒绝则停止，不能用不同解释器/提高预算来声称同一结果。无需原批准、项目数据库或宿主权限；测试源码与既有普通包仍属研究范围。
