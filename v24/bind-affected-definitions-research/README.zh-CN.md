# Bind 局部影响规划候选

借鉴 [Blood 的编译器增量查询](https://github.com/anomalyco/blood/blob/dev/docs/compiler-workflow.md) 与 [AI 导航](https://github.com/anomalyco/blood/blob/dev/skills/blood/SKILL.md)，不照搬语言与文件编辑方式，不运行 Blood 的外部脚本。

## 怎样用

此候选基于真实已公开的累计 V180 源码（公开投影提交 61bbfedbc34303156fb592cf34b28336afa37c0c），不是当前默认工具已内置功能。将 V180 的完整真实源码按其投影器另建新目录，先根据 [candidate-manifest.json](candidate-manifest.json) 核实待改文件 old_sha256，在该新目录的 bind-public-cli-release-v169-next 下对 [candidate.patch](candidate.patch) 执行 patch --dry-run --batch --forward --fuzz=0 -p1，确认实际候选后才应用相同参数，并核对每个 new_sha256。不得覆盖已安装或较新的源码，不通过其他身份守卫，GUI和正式安装未核验。公开 examples/ 为独立三模块合成草案，仅在新项目中按原工具 plan/start 使用，并亲自核对独立数值规则。


现有 source-local query 新增 relation：standard-affected-definitions。请求：

    {"relation":"standard-affected-definitions","targets":[{"definition_id":"App.Local@1::leaf"}],"max_bytes":8192}

    "$BIND" project source-local query --locator "$LOCATOR" --local-pin "$PIN" --request-file affected.json

BIND 必须是真实工具路径，locator 和 Pin 必须为正常当前接受图。也可传明确的 {"node_id":"N6"}，或至多 16 个目标。返回稳定节点及 DefID，沿所有静态调用反向取闭包，给出最短调用者跳数、确切调用 NodeID 及 hash、潜在受影响的原有规则入口。

旧 standard-refs 每次查询一个目标都扫描稳定注册表及类型引用。此次从经过原 direct.compat/state 验证的图一次建立完整反向调用索引、一次 BFS，避免逐层重复查整图。原 flow 有实际独立 checked IR 及真实生命周期比对，不用这个静态规划替代。

该查询只做当前图的导航及影响规划。静态可达不是实际执行或业务影响证明。超预算时整体拒绝，不返回不完整闭包；未知动态/闭包/宿主/ callable 类型依赖拒绝，own-graph、role 图不在范围，锁库标为非 APP owned。无新批准、无 Store 编辑、无 checker cache verdict，原完整静态检查、独立 Gate、额外独立流程目标验证及 CAS 全部保留。potential_gate_case_ids 只表示旧图可达入口，gate_cases_to_skip 永远空。新增调用可能改变可达性，更不能根据旧图跳过新图的任何业务测试。

这是一次请求的一次性索引，不是已实现跨 revision 的增量编译器、不是普遍 0.2 秒。

## 跨 revision 优化的下一步（计划，不当成已实现）

1. 仅缓存可重建派生索引，可信键包含 StoreID、完整 Pin、检查器组件、语言标准、编译选项、锁依赖和缓存 schema。外部缓存结论不可获得批准权；源码、接受图、Gate 和旧证据不进入缓存垃圾清理。
2. 基于前后图真实 stable NodeID/DefID/PortID 与语义摘要变化，处理调用边增删与重绑；区分签名/函数体、导入、类型、效果；SCC 中任意节点受影响，保守重新计算相关组。
3. 求前后图反向闭包并集。全局类型、泛型专门化、运行环境、效果、目标业务规则、库锁和引擎变化，以及所有未知关系导致全量失效。保留整个原 Gate；不能因为依赖闭包之外就减少规则。
4. 随后若要缓存 checker 查询，只在同一受信检查器中验证所有语义依赖及版本；每种变更用独立原全量 checker 对比完整结果。出现差异回退全量。缓存命中不得替代原业务结果、审批和 CAS。
5. 缓存按独立目录白名单和空间上限回收；支持 dry-run，不清理当前源码/Store、正式安装或不可复现证据。

## 同题 Blood / Bind / C 可复现对照基准计划

固定同一 Linux x86-64 主机，同一 CPU 集合、CPU/内存/磁盘记录、真实工具版本和提交号、锁定依赖、优化选项、独立参考结果、禁用网络，公开每份源码/测试/运行命令。Blood v0.0.30 与 Bind 实际发布 SHA，GCC/Clang 版本明确。分别测 check、全量构建、完整独立业务 Gate、原生执行，不能用 Blood 自报单行热检查对比 Bind 的完整 Gate。

工作负载：
- 5/50/200/1000 个实际使用定义的跨模块调用链、菱形、多个入口、独立组件；单常量修改、函数签名调整、调用目标重绑、库版本变化、非法类型和过期 Pin。
- 真实订单库存系统：1/256/4096 行，边界输入、缺失商品、库存不足、折扣，以及权限/审计/库存顺序。独立规则与过程 Oracle 写在三种实现外。相同结果、错误、溢出及 IO 语义；C 需实现等价溢出条件，不能用 UB 换性能。
- 原生计算：相同数据布局、输入、整数/分支运算及异常语义，逐结果核验，编译与运行分开；所有优化级别分列。

指标：
- 首次安装、全量编译：端到端墙钟、CPU、RSS、下载字节、磁盘峰值；预装和源码构建分开。
- 冷检查、无修改热检查、单节点热修改检查：墙钟/CPU/RSS、实际重算结点和函数数，明确预热/缓存清空证据。
- 签名和边变更、错误修改：业务规则全部重跑，记录遗漏调用点、错误提交数、旧 Pin 拒绝、缓存正确失效与恢复。
- 业务及因果：与独立结果和流程 Oracle 匹配分别计数；不能把不同内置诊断当作等价。
- 原生运行：代码段及二进制字节、冷/热运行 P50/P95、CPU/RSS；不混入启动、编译和 IO。
- AI 维护：同模型版本、任务、提示和干净初始状态，至少 3–10 个独立重复；工具调用数、真实 token、编辑量、完整业务/流程规则通过率、错误提交率、完成时间；字节数不冒充 token。

时间实验每种至少 20 次交错运行，报告中位数/P95/IQR、失败率、原始测量 JSON，拒绝无共同语义或未覆盖能力的假公平比较。

## 实际合成小例

当前独立三模块、真实 Bind.Data.Index 锁，原 plan/start + 3 条独立规则实际得到 8/20/0。19 条检查全部 PASS。新 diamond 闭包四个定义、四个稳定调用位置与旧原 CLI 逐项相同，双目标 5 个定义/5 个位置，未触达独立定义的潜在规则为空但不能跳过 3 条原规则；NodeID、预算、重复目标、不存在目标、陈旧 Pin 均测试。原完整 checker、9→44、静态合法而违反业务规则的 2→3 更新由原 Gate 拒绝。实测原始回执与 timing 已独立核验；公开此处仅保留原创差分、精确清单和自造合成草案。候选CLI自身的另四项检查完整checker、错误候选预览、原Gate拒绝及拒绝后检查也与未改工具结果相同。

单次观测新查询 2.91 秒、1915B，旧逐层 4 次 refs 合计 9.51 秒、2786B。此为单次极小图、不是性能基准，不是编译器提速，不适用于其他工程。源路线与旧正式版本互不覆盖，候选独立供审查。
