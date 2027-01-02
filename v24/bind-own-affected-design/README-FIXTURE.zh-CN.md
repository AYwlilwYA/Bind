# Own-graph affected：纯布局测试（不是正式引擎验收）

在真实已验证 current-flow 学习根的 **只读精确原源码** 中核对原 dependency、direct graph、node registry、flat profile 身份，从本设计目录的完整固定 patch 在内存严格应用第一文件 hunks、核对新 dependency SHA。其余两份设计变更尚未运行。没有用真实项目 Pin，也没有实例化 Project、Engine、Policy/Gate 或 Store。

本脚本使用真实原 direct_from_wire / wire_from_direct / up.initial / up.state 生成并校验一个**纯合成**五定义、两自有包图，复用原真实 direct.query refs 对照稳定 NodeID、PortID 及求值序。只模拟 origin/Pin/Gate roots 的数据布局，不表示真实认证、接受或运行。测试固定输入设计与原函数的导航结果，不能代替原完整认证链测试。

在真实且已经验证过的 current-flow 学习根上：

```sh
export PYTHONDONTWRITEBYTECODE=1
python3 -B test-own-affected.py --source-root /absolute/learning/tool/source --patch "$PWD/own-affected-design.patch"
```

真实本次最终 rc0 执行13个合成控制：
- 菱形跨包，target→left/right→run 最短 caller hops 0,1,1,2，left 两处重复调用分别保留；5条具体边与原 refs 的稳定身份、指纹、端口、参数节点及求值顺序逐项相符。故意 b 先于 a 的调用仍保留其 PortID port:2/port:1。完整结果 2822B。
- 实际从合成图生成的 NodeID 选择、无关定义、多目标；重复、未知定义/节点、17目标、512B输出预算不足均原样拒绝；错误 origin 对象/坐标 E_PIN，真正含 closure 的原布局可构建、候选完整静态索引 E_SCOPE（非伪造动态返回）。
- 同一普通模拟布局下真实原 dependency 与新 query 默认路径输出 canonical 逐字相同（2108B，SHA532ad37f6b6f417f08a2921861e325585c05f47e67e8878dd593e178a1e46cf6）。此普通模拟 provenance 不属于真实图，不能据此声称旧工程迁移兼容。
- 每个成功及拒绝对照均验证该合成快照未改变，成功返回无批准/数据库写/全输入证明、无跳过原 Gate。

初次自造 fixture 比较 pre-normalized wire 时失败；真实原兼容逆变换会将同包限定调用规范化为本地名。此后按原真实 inverse 得到的 canonical wire 建稳定 registry、验证 direct 反向字节及 port registry，不改原模块或新算法。原失败保留，不追认为通过。

正式接入、真实新工程全 Gate、readonly/watcher、旧新 Pin/引擎身份交叉拒绝及真实大图 affected 仍 HOLD。这里唯一实证的是**精确设计 dependency 算法在真实原图布局函数支持的合成图上**通过上述有限控制。
