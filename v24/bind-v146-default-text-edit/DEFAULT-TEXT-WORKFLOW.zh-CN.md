# 不必选错编辑器就删库重建
现有实际问题：早期 node-edit-v1 工程支持稳定节点编辑，却被文本 preview 的旧入口硬拒，只允许 semantic-edit-v1；当前普通 Bind 0.1 默认 direct/locked 工程又只提供结构化文本只读与 guided 节点编辑。并不是底层语言不支持已有节点编辑。
本版实现不创建任何新语言版本或编辑器 profile，不更改已有引擎/Store/批准/库锁。
- 旧 node-edit-v1：继续使用原 text view 生成的精确当前定义文本。修改一个原有表达式，text preview 的原始 Projection.delta 必须恰好一个表达式；桥接到原已认证 registry 的同一真实 NodeID+旧指纹，复用原 replace_node，原候选源码必须与原文本解码完全相同。原身份/退役/新增分配语义、完整 Gate/CAS 一律不变。多表达式原 semantic_batch 不能假装由旧单节点 profile 原子支持。
- 新普通 Bind 0.1：普通 --source 或 --package/--package-entry/--library-lock/--library-dir 本来就默认选择已有 direct/locked 工程，不需要选 --edit-profile。原有库安装办法不变。text view --workspace WORKSPACE --pin PIN --definition DEF --output VIEW，然后在 VIEW 中改一个同类型的 i64/bool/text 字面值；其他所有文本（函数名、签名、稳定 PortID、控制流、调用顺序、注释、当前 Pin 标头）必须字节对应原投影。text preview --workspace WORKSPACE --pin PIN --definition DEF --text-file VIEW，原 preview token；text commit 同参数加 --preview-token TOKEN。只将精确一处叶变化转成原 standard_replace_leaf_v1；完整原 Gate/CAS 成功才产生新 Pin。用同一工程的原节点查询、guided preview、原 signature draft/绑定操作；不为文本修改克隆工程。锁依赖不允许修改，原 lock 证明不变。
- 原文本仍是投影，不是任意可执行源码。可编辑的是明确一项原图变化；不承诺任意文本 parser、从空白任意写完整语言、自动猜值、改动多个节点、变更签名/控制结构的自由文本映射。标准专门型/高阶/宿主/多根等未证组合不扩大。现有原语义编辑器文本多改范围保持原样。
后续可将多 delta 映射到原 atomic batch 或 typed structural planner，但必须严格按具体已核验作用域以及同一原子门禁；不能串行部分提交、猜业务、静默改旧引擎。
补充：文本冷启动的新鲜本地工程若原实际采用精确 graph-move 默认实现，该既有类亦适用同一个单叶文本编辑桥；不是自动切换其他旧工程的编辑器。新桥接路径使用确切普通 UTF-8 文件身份、原始摘要及预览前后/提交前后核对。若原 CAS 实际成功但之后草案变化或回读/回执核验异常，明确报告已核验接受的新 Pin（不建议重复提交），或提交状态未确认；不能把已提交写作回滚。旧 semantic-edit 路径原始行为保持。

实际独立合成复验：五种已有工程（旧节点、默认普通、graph-move、默认两库锁定、旧semantic）原Gate5各通过且在同一Store进入r2，不重建。实际两库在同工程文本修改、guided节点预览及原签名添加完整Gate5到r3，原库锁和旧稳定身份保留。错误类型、多叶变化、业务期望、依赖编辑、旧Pin和旧token实际拒绝。另两类草案提交前变化拒绝、CAS后变化实际返回已验证接受新Pin。详见实际边界，不宣称通用任意文本或所有profile组合。
