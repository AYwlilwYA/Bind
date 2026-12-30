# 普通高阶闭包：自动选择缺失分支的有限见证

同一当前已接受的普通 local-closed scalar/signature editor 工程，使用原固定核心、原闭包证明和原独立批准的完整业务输入/期望结果。开发者只明确一个 seed case 和一个有上限的已批准目录，不手填分支 NodeID、正确动态目标或预测路线：

    bind standard-local-closed-catalog-coverage --workspace workspace.json --pin pin.json --request selected.json --request-sha256 <原始请求SHA256> --output evidence

请求示例：

    {"schema":"bind.standard-local-closed-catalog-coverage-v1","original_policy_sha256":"<原独立批准摘要>","entry":"Example.InvoiceReport@1::main","seed_case_id":"one","catalog_case_ids":["empty","one","mixed","unicode","zero-fee"]}

这是受限、可证核的普通 map/fold/step/sum 结构：根据实际独立 checked IR 的完整操作序列、局部 slots、调用 PortID 与精确可调用声明/不可变捕获和转发证据识别，不由名字或有限目标集合猜测实际选择。对显式 approved list 输入长度预测正常返回条件下的实际局部分支与动态 target 顺序，区分两个不同的 mapper caller context，交叉检查原批准结果中对应 list 的长度。独立完整业务期望永远来自原批准，不来自候选预测。

冻结完整预测与最少补充 case 计划后，真实运行 seed 及选中见证的 source 和 independent checked IR，核对完整结构化结果与保留轨迹。实际目标必须来自实际 activation，不能只从静态允许集合声称观察到。若实际顺序偏离，在稳定 NodeID 与 context 上标第一处不同；这不是授权修改源程序的业务缺陷证明。

默认目录最多8例，--max-rows 8（最高32），--max-witnesses 2（最高4），--trace-limit 16384（最高16384）。预算不足、动态形状不被证明、轨迹截断，明确 UNKNOWN，不能猜。最小 case 数只在显式候选完整有限目录中计算；相同数量按实际输入行总量、case ID 的明确规则打破平局，不表示唯一全域最优。所有结构可能 branch true/false 都有独立的实际观察状态：真实已核 witness 是 OBSERVED_REACHABLE_ON_SELECTED_INPUT；没有观察到是 UNKNOWN_NOT_OBSERVED。即便 exact 当前 map_step 正常返回的 stop 恒 false，也不声称通用 fold 局部之外不可达或业务错误。

现有合成发票工程代表案例：one 单条实际仅调用直接 mapper；工具选 empty 与 unicode（两条）补齐空路径、折叠循环和两种实际转发 mapper 等缺口。此方案只是原批准目录里三组最少见证中的一个；未选 case 不重验，原 Gate 收据不等于本轮全 Gate 运行。动态 runtime closure 对象→invoke 关系及未读 alias value 仍 UNKNOWN；原独立 policy 未批准控制路径，故目标路径始终 UNKNOWN_NOT_INDEPENDENTLY_APPROVED。

仅本地新 evidence 输出；原已接受 DB、独立 policy 与权限不改，无新业务审批、自动编辑、提交、发布、原生编译或外部访问。

额外 exact retirement-capable editor 兼容范围：仅原闭包形状、尚无任何 capture retirement history 的实际当前工程（如普通标量叶修改）；原 scalar/signature editor 路径保持。已退休捕获的历史工程不进入该有限诊断。签名/退休自身不是此次证明的操作，即便运行语义相同也不默认为支持。
