# 从真实局部修复自动推导目标流程对齐

在普通纯同步锁库工程中，沿用原 standard-locked-dual-guard-repair 的确切 ProgramPin、独立业务目标、实际 source/checked IR 检查、局部必要约束求解及原 Gate。该命令先重新实际运行原修复检查，不是让使用者提供一张历史图或任意伪造的运行报告。

- 目标列：明确独立批准的每处有限分支观察序列、完整 typed 最终返回的独立字段期望。目标不是实际运行路径；条件对应 checked PC 仅是条件下的静态映射。
- 修前与修复列：真实同一 activation 的 direct child 调用、完整 scalar return、检查后的 Ok match binder slot、局部 branch 条件和实际 successor PC。来自同一 checked/source/IR 已核证证据。稳定 DefID、PortID、NodeID 和事件序号可定位。红色真实控制边标示与独立目标冲突；目标 [] 但实际进入是多余实际分支，而实际完整轨迹也不进入才标明匹配。点线只表示目标对齐比较，不是因果或控制边。
- 预测：求解所得的局部阈值与依据实际 operand 的条件预测，单独区别于实际候选。不能凭局部预测断言整个根路径、未进入分支或新业务规则。
- 无唯一解、证据不足或者没有核证候选执行时，修复列 UNKNOWN / 未执行，而不会伪造候选执行。实际最终结果与局部控制流程是否匹配是不同事实。

    bind standard-locked-dual-guard-alignment --workspace workspace.json --pin pin.json --request request.json --request-sha256 <确切请求摘要> --output <新私有证据目录>

请求完全沿用原 dual guard repair 请求格式和独立批准。可附 --case-input-sha256 <精确独立输入散列> 和 --branch-node-id <稳定分支 NodeID>，只过滤显示的局部子图，原完整独立目录执行/校验并不缩水。stdout 中 view 为结构化 AI 可读完整对齐记录；在新证据目录的 alignment-view/ 下同时保留 alignment-view.json、每个选定用例的 .dot / .svg 和确切文件散列。SVG 仅本地静态文本与几何元素，移除外部 DTD 并拒绝脚本、外链图像和主动对象。系统需能使用已有 Graphviz dot 渲染。

不是整套应用流图、不声称无关路径的数据因果关系，不改原 Gate、独立目标或原源码，不提交候选或批准规则。
