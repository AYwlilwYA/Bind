# C→Bind 窄范围优化：CFG forest 与类型活跃性（研究源码）

这是现有 C→Bind 研究前端可以复用的两个内部算法，**不是独立 C 编译器、CLI、新语言原语、已安装 Bind 功能或任意图转换器**。Bind 0.1 和原许可、原14目标不变。旧 forward addon 原入口保留，未来在它内部经过真实编译器证据检查后选择这些优化，而不是再创一条独立用户命令。

## 接口

### `forest.py`

- `plan(ne, np, entry, phi) -> (inline, roots, owner, inside, boundary)`。`ne`/`np` 是已独立证明真实 CFG 节点、后继和前驱集合；整数 block ID，entry 属于完整且可达的 CFG；`phi` 为真实标量及虚拟内存 phi 全表（允许无 phi 节点空映射）。要求互反边、所有单前驱内联 target 无任何 phi、无单父链循环。多前驱及 entry 保留 dispatcher root。返回精确内联父、各 root、owner 和边分类。该函数不自行证明原 C 的可达性/类型/memory alias/支配或完整 compiler metadata，调用者必须先独立构造及验证；不能用缺失 phi 元数据骗过检查。
- `emit(ne,np,entry,phi,branch,go,trap) -> (rendered,proof)`。`branch[block]` 是已经按实际源 SSA 原样生成的有序 Bind statement 列表。`go(source,target)` 必须返回原 lowerer 的精确 `s_prev`/`s_pc` 两条合成转移，`trap()` 是原 lowerer 的精确终止项。它只移除真实单父边上的该对合成控制项，内联子块，保留原条件、真/假顺序、原其他语句和跨 root transfer，检查所有原块/所有边恰出现一次、终止分支完整、转移后无后续。`proof` 是结构性逐边归属报告，不是独立 C 语义正确性或业务接受证明。

### `cfg_compact.py`

- `chains(blocks,edges,pred,entry,phi,plain_exit)`：精确无 phi、单前驱且普通单出口的直线块划分；要求实际完整映射，保留每个可观察 exit 到 root。
- `allocation(blocks,edges,pred,entry,types,ops,phi)`：`types` 是由官方编译器独立核验的非 memory 非 dead 标量 SSA 类型（hashable exact type）；`ops[block]` 为实际语句顺序 `(uses,defs)` 集合，`phi[block][dst][pred]` 是实际标量来源或 `None` 表示已经独立证明的确切 literal。必须提供实际 CFG 与支配、定义/use/类型、phi 和存储所有权证明；本函数只计算固定点/live-interference、同类型存储颜色、逐块 phi scratch（不同于主 slots）、point_count/max_live，拒错类型/缺 pred/未知 use。Aggregate、memory/nontrapping effect 不因颜色重用被删除；不独立检查任意 C 语义。
- `balanced(keys,leaf,branch,selector_ref,lit,lt)`：精确已证明唯一 selector keys 排序、生成确定性平衡树；回调使用已有 emitter 的 AST 表达方式。输出适用于调用方已证明 selector 必然属于该有限集合的分派，不保证未知 key 的语义；不能拿它作任意整数 switch 替代。非叶树是单元素 branch 列表，leaf 回调提供相应 body。

这两个模块只用 Python 标准库；输入规模、递归/嵌套/类型预算与实际布局必须由原 frontend 限制。没有外部系统、DB、Pin、文件批准或执行授权，无任意源码读取、无编译器启动。真实 C→Bind 需要另验官方 GCC/Clang 原类型及 SSA/CFG、精确 helper、内存初始化/别名/范围、原真实 checker/independent IR 和成本边界。

## 自有无外部输入的离线控制

```
python3 -I -S -B test_synthetic.py
```

本小测试只构造自有 synthetic diamond/SSA/control tree，16 项实际离线组件通过：4 个正向结构/类型/确定性样例及12个明确拒绝（包括 branch transfer/phi 类型/未知引用/重复空 selector keys）。原模块字节没有改变。第一次测试 harness 将 `balanced` 的 branch-list 错读为 tuple，修正仅 synthetic reader 后通过；不称模块原来有 bug，不算实际 C 或 Bind runtime 测试。

## 真实边界

先前 C→Bind 研究中 52/104 样例属于旧独立 artifact，**不能算本 forest 新结果**。在加入这两个组件的窄 lowerer 中，截至本次独立核验：

- 原版（ORIGINAL）9/104：一个最大 4096 UTF-8 边界样例与另外首批8个，各自真实 source/独立 IR 完整结果一致。
- 编辑版（EDITED）9/104：同一最大 4096 UTF-8 边界样例与同样首批8个，各自真实 source/独立 IR 完整结果一致。两版这9个对应输入比较，001/002/003三项按事前期望由1变0，其余6项相同。
- 同一最大 UTF-8 边界样例，原版、编辑版各自独立执行的 source 与 IR 都返回确切 i32=1，各 14,666,233 步，峰值调用帧2。原预算仍为15,000,000步，不提高上限；先前旧转换产物超预算的真实失败仍保留。
- 同一 4096 ASCII 输入，两版新 forest 各实际 7,525,918 步；原版相对上一个转换 artifact 的实际步数由 11,591,999 降到 7,525,918，降低约35.08%。这是执行步数变化，不是运行时间、任意输入或通用语言速度优势。

`DEPENDENCY-SCOPE.json` 保留本组件源第一次冻结时的证据边界；上面是此 README 后续新增独立实测进度，不修改原冻结依赖、算法或 synthetic 测试。该完整实物研究的原始证据单独保存，本包不分发具体输入、编译器 dumps、旧图/IR、模型或二进制，不提供完整可重跑的 C 前端。无生产审批、完整 SQLite、Linux kernel、任意 ABI、原生二进制能力宣称。清洁 adapter 待真实官方 compiler capture、独立审查与实际复验；本包只有可调用纯内部算法和 synthetic 控制。
另见：[真实官方编译器 typed CFG 最小复现](TYPED-CFG-CAPTURE.zh-CN.md)（自有 tiny C 单命令示例；尚无 Bind 可执行证明）。

## 后续实际复验：有限 forest 矩阵已完成

上面的 9/104 是先前公开时的历史快照，不覆盖原记录。现同一窄 lowerer 的新 forest 两版均已完成限定 adapter-domain 的独立矩阵，并经独立复核：原版 104/104、编辑版 104/104，每个输入都实际执行源码和独立 checked IR 两路，共 208 对、416 次真实执行，完整结果与预先冻结的独立预期一致。原版 45 真/59 假，编辑版 42 真/62 假；仅 001/002/003 三个预先指定输入按预期由 1 变 0，其余 101 个对应输入不变。

原版和编辑版各自两路的最大实测步数均为 14,666,233，峰值调用帧均为 2；保持每次原 15,000,000 步限额和 120 秒超时，没有扩大限制。旧独立转换 artifact 的 52/104 仍是另一份历史实物，不合并进新 forest 总数；另外 7 个仅在 adapter 域外拒绝的输入不算 runtime 用例。

另有限定的 `valid_sql → utf8` 两函数真实编译器重导入复验，范围仅此实际闭合直接调用；不是原五函数完整往返、任意 C 转换、Linux 内核、通用 ABI 或 Bind 原生执行证明。这里公开的仍是原优化源码及其有限证据说明，不改变冻结算法、许可、依赖声明或已安装工具回执。

另见[固定宽度直线 SSA / 位向量证明纯组件](FIXED-WIDTH-LINEAR.zh-CN.md)：自有合成源码与私有实际范围说明，不是通用 C 接纳或正式安装。
