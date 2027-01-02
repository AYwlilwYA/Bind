# Own-graph affected：设计候选，未注册或执行

## 真实缺口与安全边界

已接受 Mother r2（118 定义、五个自有包）的原 current-flow 实际 refs/ports/node 均返回同一 Pin：check 的两直接调用点 N11048/N19755，入参 source PortID port:39；下游 check.with_budget 的 N3528 又连接 port:188/189。原 `affected` 真正返回 E_SCOPE: bounded original own-graph queries only。此结果不是超预算或图不存在。

根因有三层：原 workspace 仅 `not own_graph` 加载 dependency；own adapter query 白名单不含 affected；普通 dependency 的 ownership 只取 library_lock_provenance.app。Own graph 初始化由原 Profile 产生已认证 local_graph_origin.owned_coordinates、entry 与原 source SHA，后续验 origin 与实际全部包/根严格一致，并由 workspace 验当前 head 及原 r1 anchored gate。不能伪造 app lock 或接入未经原认证的 source/Pin。

## 最小语义 patch（只做设计/语法检查）

复用原 source_local_dependency.query 的完整静态 walk/BFS，不创建第二套解析器或 Store。新 keyword only own_origin 仅由已真实验证的 own adapter 内部传入，不能由 request 提供；原 locked 分支默认仍按 app prefix 且返回同一旧语义。对 own 分支严格比较真实 origin 对象、全部源包坐标及 entry、真实定义集合，依据 exact package@version 归类所有权，使用显式 ownership_scope/owned_coordinates 标明旧 app_owned 字段在此是 all-owned package scope。原 `direct.compat` / `direct.up.state` 验稳定 registry，使用真实语义 expr walk 和原 Q.target_q，不扫描任意 JSON/显示名。每条 call 边由实际 caller/callee、NodeID、语义 fingerprint 标识；新增 own-only evaluation_edges 复用原 refs 的 ABI→PortID / arg-path→stable NodeID 映射，并与 canonical direct call 每一 PortID 和求值顺序交叉核对。

选择最多16真实 DefID/NodeID，逆向 BFS 记录最短 caller hop，递归/菱形不会重复扩展，同一 caller 的多个具体 call node 仍保留。原上限4096 definitions、100000 live nodes、512..65536字节完整输出；超出 E_RESOURCE/E_BUDGET 拒绝，不返回被截断的“已完成”闭包。任意 invoke/closure/host_call 或 callable-type unresolved，或原 scope/transport 不允许时保留实际 E_SCOPE 未知；不声明这些动态边“没有”。Gate roots 的静态可能影响只辅助阅读，gate_cases_to_skip 永远空，原完整 check/Gate/CAS 不变；此查询不运行程序，不批准，不写图，不证明任意输入正确。

原 own loader 将共享 helper 的 exact SHA 纳入 PINS、实际 loaded direct 身份验证和独立 engine component pin；原 workspace 对同一只读 Project 上 query_only=1、实际 captured helper 与 watch/head/anchored Gate 验证不放宽。**新的 own engine 身份必须走正规新学习根、新工程真实 graph-plan/start，禁止用旧 Mother Pin 或修改旧 descriptor/locator。** 本 patch 改三份核心源，内部 literal SHA 已精确重绑定、仅 compile(source) 语法通过。未修改真实源码树；不声称是完整安装补丁。正式投影还需重算 workspace SHA 在 bind、project_quickstart、ordinary_readable_run 中的引用，继续追踪变动 CLI 在 studio.py 及其他传递引用，重算整个公开库存、learning roots/descriptor、执行真实 source setup；与 wire 的共享认证版本在同一正规候选整合，不复制或重建当前旧项目。

## 下一轮必须真实执行的验证（本次未执行候选）

1. 以正式新引擎独立建立同一公开 Mother 图及原独立规则的新测试工程，以返回的新 Pin 查 refs/ports/node，再 affected 选 check、check.with_budget 及一个真实 NodeID；direct 边与实际 refs 的 NodeID/fingerprint/evaluation_edges 逐项相符，新图 ID从新查询取、不能硬编码旧 ID。要求至少见证 check.with_budget→check→lower/compile 的真实最短反向路径，另用独立原 refs 递归对照完整 closure；计数、所有自有坐标和 Gate roots 逐项核对。
2. 在正式新引擎另一个明确纯静态小图验证递归（若原允许）、菱形、重复调用点、同包/跨包、不相干定义、多个目标；invalid NodeID/DefID、重复/17目标、max_bytes=512预算不足、动态/closure/host在原允许边界下必须拒绝或 UNKNOWN，若初始化已经拒绝，保留原拒绝，不绕保护。
3. 原旧 own/normal Pin、错 locator/engine/historical Pin 或新提交后旧 Pin、篡改 origin/组件均真实拒绝；已接受新图 DB/WAL/policy/Pin SHA 不改。普通 locked affected 在原适配正常新项目中与旧合法工具同一独立公开源、规则的语义输出逐项对照（StoreID等真实身份不假作相同）。不跳过现有任何 Gate，不复用预览 token。最后实测同一正式新引擎一次完整有界请求，确认返回大小、实际时间、原后验身份；不把静态闭包当实际全部业务影响。

原依据：公开大型 Mother 维护例与其真实 r2 refs/ports/node/affected 只读证据；原 current-flow 精确源组件。当前状态为设计候选，非已实现的正式命令。

[后续纯布局测试](README-FIXTURE.zh-CN.md) 已在真实原布局函数生成的合成两包图上13项实测通过，仍不实例化正式引擎、Gate 或 Store；原真实大图及完整正规注册验收未做。
