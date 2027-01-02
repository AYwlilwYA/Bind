# 原子表达式编辑的正规工具接入候选（525 源文件）

**当前状态：精确源码接入候选，尚未正式安装、注册学习入口或对新工程执行 CLI 批次提交。** 不属于 [已有只读复合修复实验](../bind-expression-batch-preview/) 的写入验收结论。

## 变更及边界

基于独立核验的统一 524 源码候选（已有图导航、语义索引及 LLVM 路径），加一个新 `source_local_expression_batch.py`；仅两个现有文件有实质代码变更，其余 12 个文件只精确更新受影响的 SHA 引用：

- 原 `source_local_locked.LocalEngine` 将真实批次源码与原单表达式 planner 追加为其完整组件身份。新工程必须由真实原初始化流程从新引擎产生 Pin。旧工具/旧 locator 不允许伪造或重绑定这项能力。
- 原 `source_local_workspace` 通过现有图操作能力查询列出批次，通过既有 preview/commit 路径派发新增 planner；没有增加第二套 CLI、Store、通用 compiler、业务 approval 或 CAS。
- 新批次以同一个当前 ProgramPin 为基准，显式接受 2–8 个不重叠的原表达式请求，从原 planner 真检查后使用原纯派生算法，最终重新检查整体候选。新整批 token 不复用个别预览令牌。
- 原单节点编辑等其他请求仍走原逻辑。源身份变更导致旧/新 engine locator 互不兼容，现阶段不迁移任何旧工程或旧 Pin。该限制不改变 Bind 0.1 语言标准。
- 现有原 `Project.commit` 仍必须重新计划、检查完整预览 token、运行全部原 Gate、经过原 CAS；实际正式批次提交还需在独立新工程上验证。独立流程目标仍通过原 flow 单独提供/观察，不会自动从批次预览或数值 Gate 推断业务保证。

之前只读实验的真实六模块订单例中，联合修复两个根后原 Gate 8/8、独立 Source/IR 流程 8/8、64 项数量/27 项顺序和静态 3/3 全 MATCH；旧图及旧 Pin 完全未变。该证据不等同于本次 525 正式接入验收。

## 精确源码复建

利用原统一 524 构建步骤先得到独立的精确基树，再在本目录执行：

```sh
python3 -B verify-registration-source.py \
  --base /absolute/path/to/unified524/source \
  --source-map "$PWD/source-map.json" \
  --registration-patch "$PWD/registration.patch" \
  --new-module "$PWD/source_local_expression_batch.py"
```

此验证器只读核对输入源码完整库存、路径/模式/字节摘要、固定材料，严格应用两处补丁、检查 14 文件摘要闭包、语法及最终 525 源码身份。不创建源码树或 Store，不执行安装、注册或授权。它提供独立的纯函数 `construct_data(original,patch_bytes,map_bytes,editor_bytes)` 供正式学习入口组合统一源码时复用；如果已经独立生成 525 源码树，可额外传 `--compare-existing` 全部逐字验证。基树无写入。

固定结果：

- 524 基树：`e8879082a398f007f0be470ea8dfdef9200741cc8c35b0452e9495557430f87a`
- 525 新树：`a1a700ab563a0c1117526ccc43a3c34aed0bfde1eb11f4eba42c9a706db7d36a`
- 最终 CLI：`36809a1e9f712ed7765913b433d71201b677cf2124c80be04a81e16ff7f1d92f`

## 待真实正规接入完成后的使用方式

通过正常可信学习入口、真正新建工程获得当前 locator/Pin，再按现有图操作方式查询 `standard-development-capabilities`。只有实际能力列表包含 `standard_replace_expressions_v1` 时，才可使用该项目的真实选中根、节点指纹与表达式模板：

```python
request = {
    "op": "standard_replace_expressions_v1",
    "program": exact_current_program_pin,
    "edits": [original_expression_request_1, original_expression_request_2],
}
```

各子请求为真正原 `standard_replace_expression_v1`，使用现有 `project source-local preview --locator ... --local-pin ... --request-file ...`，取得整批预览 token，再按正常独立业务检查审查候选。若已由正规测试证明写入路线可用，明确接受时仍须传原 `commit` 的 `--preview-token` 与新的 `--next-pin` 目标。旧 CLI/旧引擎、旧 Pin、重叠根和错误 token 不能容忍或绕过。

本阶段已实际以原 524 真实 attested LocalEngine 对新能力进行身份控制，返回 E_PIN；基树完整源码校验及内存构造 525 成功。没有创建新 525 Store，没有执行新 CLI commit，也没有生成新 setup receipt/descriptor。下一阶段须从真实学习入口独立建立新工程，实测旧/新身份双向拒绝、受信任组件身份失败、批次 Gate/IR/独立流程、显式接受与失败拒绝以及原 Pin 并发 CAS。
