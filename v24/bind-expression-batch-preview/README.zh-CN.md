# 同一张图的多处表达式修复（只读实验候选）

**状态：实际验证通过的实验源码，不是正式 CLI 新功能，不是发布版，也没有执行提交。** 现有正式 source-local 工具仍不接受多表达式原子批次；不要把下面的实验操作当成已安装命令。

## 为什么需要这项能力

一个错误有时由不同函数里的两处逻辑共同造成。逐个修虽然都能通过类型检查、甚至通过现有数值规则，但其中间状态可能依然违反业务目标。例如公开的 [六模块订单流程样例](../bind-g06-flow-collaboration/) 中：

- 缓存报价错误访问了旧缓存；目标明确禁止该依赖并要求当前缓存。
- 报价选择条件写反；目标要求实时订单调用权威来源，缓存订单调用当前缓存。
- 两个来源特意返回相同价格，单看订单金额无法分辨错误。

在原图上，两个表达式均可使用正式单节点预览。真实局部修复只纠正缓存来源，完整业务流程仍为 CONFLICT。原 CLI 请求多节点原子叶子批次、带两条表达式的结构批次均返回 E_SCOPE；已存在的原子叶子功能限于显式 i64 常量，同一旧工程未启用该范围；已有 typed structural batch 也限于另一种相应工程的类型化入口 guard/同类型引用，而非任意表达式组合。没有修改这些限制。

## 新实验如何工作

本目录仅提供 `expression-batch.py`，使用现有稳定对象图、接口及原编译器，未新增语言原语：

1. 只读打开一个已接受的真实 source-local 工程，用当前独立 ProgramPin 校验实际 head。
2. 由原 `project source-local query --locator L --local-pin P --request-file Q` 查询当前 `node`、`standard-development-options`、`standard-ports` 和调用关系。使用实际返回的表达式 `request_template`、旧节点指纹、DefID/PortID 及类型。源 AST 不是另一个权威工程，也不手写或覆盖整张图。
3. 所有请求必须基于同一个当前 Pin，明确指定 2–8 个 app-owned、互不重叠的表达式根。重复节点或祖先与后代同时选中拒绝。逐条使用原 `LocalExpressionPlanner.plan` 对真正原始快照进行原类型检查和单独合法性检查，不使用新造的中间已接受快照。
4. 只在内存中复用原 `ordinary_graph_development.derive` 变换形成候选，检查整体源码逆变换、稳定根、退役/新分配子节点、原定义与端口、锁和无关节点不变；最后用原引擎检查整个候选，并复验各选中根在真实独立 IR 中的类型。
5. 整个批次生成一张新预览报告与唯一新 token，绑定原 Pin、明确按序请求、最终候选、检查结果及实验实现 SHA。**不是拼接或重用两个单节点预览的 token。** 单项预览通过不代表复合目标通过。
6. 使用原 `Project.preview`、原 `require_ready` 及原 `validate` 重新审查同一个完整候选，运行整个原独立 Gate。不改变旧 policy、不降低原检查。再对所有明确独立目标逐项执行真实 Source/独立 IR，匹配稳定调用点、调用数量、同父作用域返回先于下次调用的顺序，以及明确的静态依赖规则。
7. 任何未知、类型不匹配、独立预期不符须拒绝或保留 UNKNOWN/CONFLICT；不能因为金额正确而认为修复完成。原工程必须保持原 Pin，不能调用 `commit`、修改 SQLite 或自行替用户批准。

## 可重复实验步骤（开发者用，不是日常入门操作）

先按仓库正常源码构建、源码学习工具说明取得受信任的原 source-local CLI 与实际已验证 Core/attestation，再按六模块样例说明建立自己的新、独立合成工程。用原 `project source-local check` 和查询取得当前真实的 `locator`、当前 `ProgramPin`、旧节点指纹及独立规则/流程目标。不要复制历史 Pin 或将文件里的记录当作授权。

用公开样例的同一独立意图定位两个错误根。在本次真实实验中，N8 是 `cached_price` 内调用旧来源的表达式；N90 是 `select_price` 中引用 `live_required` 的 Bool 条件。**你的工程实际 ID 可能不同，以查询为准。**

- 原查询显示当前缓存源定义、旧源定义的真实 ABI/类型/PortID 后，替换 N8 调用目标为当前缓存来源，供给与原实际表达式相同的、显式类型对应的参数。
- 当前 `select_price` 原查询显示条件是 Bool formal，真分支提前返回缓存来源，假分支后续返回实时来源。独立目标要求相反方向，因此使用原表达式 `{"op":"prim","name":"not","args":[原查询得到的引用表达式]}`。该 primitive 和闭合 Bool 类型来自原语言及原 checker；不是从金额猜测。
- 两个正式单表达式请求应先通过原 `project source-local preview`。其旧节点指纹分别来自当前同一 Pin。

实验模块输入的形状（这里的 Python 变量指上一步真实查询生成并核实的对象，不是字面占位 JSON）：

```python
batch_request = {
    "op": "standard_replace_expressions_v1",
    "program": current_program_pin,
    "edits": [cache_expression_request, condition_expression_request],
}
```

每一个子请求均须是原正式 `standard_replace_expression_v1`：

```python
cache_expression_request = {
    **queried_cache_options["replace_expression"]["request_template"],
    "value": explicit_typed_cache_call,
}
condition_expression_request = {
    **queried_condition_options["replace_expression"]["request_template"],
    "value": {
        "op": "prim",
        "name": "not",
        "args": [queried_condition_node["value"]],
    },
}
```

该实验没有注册为原 CLI 子命令。它是给已有原 Python 源码开发/验证上下文使用的小模块：在受信任、逐文件 SHA 已验证的原源码和实际 attested Core 上，先使用原 CLI 中的 `get_flat_project("standard-0.1-workbench-direct-large-locked")` 获取原 `Policy`、`Project` 和 `makepin` 等。

以原 `source_local_workspace` 相同方式检查 locator、policy approved SHA、Core/attestation、engine pins 和真实当前 Pin. 使用 `importlib.util.spec_from_file_location` 加载本实验模块；禁止从外部不受信任的路径加载可执行源码。开启环境 `PYTHONDONTWRITEBYTECODE=1` 或使用 `python3 -B`，以免改变原工具精确来源库存。

以下为连接原 API 的只读步骤示意（不是可脱离上述来源校验直接运行的脚本）：

```python
profile = experiment.Profile(original_policy, local_attestation_path,
                             expected_local_attestation_sha256)
# 再确认原 core SHA、engine pins、approved policy 和 locator 完全一致。
project = OriginalProject(database_path, original_policy, profile,
                          readonly=True, create=False)
try:
    assert project.readonly
    assert project.db.execute("PRAGMA query_only").fetchone() == (1,)
    original = project.head(current_program_pin["store_id"])
    assert original_makepin(original) == current_program_pin

    candidate, prepared, report = profile.plan(original, batch_request)
    replay = project.preview(current_program_pin["store_id"],
                             current_program_pin["revision"],
                             current_program_pin["snapshot_sha256"],
                             batch_request)
    assert replay == report
    profile.require_ready(report, report["preview_token"])
    gate, validated = profile.validate(original, candidate, prepared, report)
    assert gate["status"] == "tested"
    assert len(gate["cases"]) == len(original_policy.doc["cases"])
    # 独立检查候选 IR、实际运行所有目标案例，并与独立流程规则比较。
    # 不调用 commit；完整重新查 head，验证原证据和原 DB/Pin 均未改变。
finally:
    project.close()
```

真实实验还沿原受保护 flow/生命周期接口，对旧库范围、空 WAL、无恢复/无写权限、原批准 policy 和所有输入做全程身份复核。候选 `engine.lower`、`engine.prepare` 与原 Core `translate` 一致；再用原 Core `check-ir` 单独检查、分别 `run` 与 `run-ir`。同一个完整候选的全部结果、事件生命周期、checked IR 中的稳定调用锚点，与原独立预期逐项对照。只有旧 Pin 不变、完整 Gate、独立运行和静态约束都成功才报告本次有限目标 MATCH。原流程参考可从六模块公开样例的独立意图与原 `standard_locked_call_flow_reference` 查询构造；不要用候选输出反过来生成预期。

## 实际验证范围

同一个六模块真实工程、同一个旧 revision：

| 检查 | 此实验实际结果 |
|---|---|
| 原完整数值 Gate | 8/8 通过 |
| 原独立流程目标，Source + 独立 IR | 8/8 MATCH（16 次真实运行） |
| 稳定角色数量与顺序 | 64 项数量及 27 项顺序全部 MATCH |
| 独立静态依赖 | 3/3 MATCH |
| 缓存订单 | 结果 20，实际调用当前缓存来源 |
| 实时订单、实时零价订单 | 结果 21、0，实际调用权威来源，不调用缓存 |
| 其他 5 个拒绝/提前返回案例 | 原独立规则与流程一致 |
| 重复根、祖先/子孙重叠 | E_CONFLICT |
| 过期旧指纹、错误批次预览 token | E_STALE |
| 原真实 Project.preview | 同一请求再次计划，报告完全一致 |
| 稳定身份及旧权威 | 保留所选两个根，旧子节点按原规则退役、新子节点互不重用；旧 DB/WAL/locator/Pin/policy 逐项 SHA 不变 |

这证明了该**有限独立实验中的只读原子规划和候选审查**，不证明所有输入、所有业务规则、所有表达式形式或所有工程均能自动修复。没有对生产图执行提交，没有将实验 planner 接入正式 CLI，没有验证正式批次提交 CAS，也没有把此实验的候选当作用户批准。原本不支持该批次的 CLI 拒绝依然保留。

后续正式集成应审查 exact source identity、公开命令和能力发现、原 `Project.commit` 的真实重新 plan + token + 全 Gate + publication CAS、旧 Pin/并发对照，使用独立新测试工程验证。不能仅因为这次预览成功就声称已发布或已验收正式写入。
