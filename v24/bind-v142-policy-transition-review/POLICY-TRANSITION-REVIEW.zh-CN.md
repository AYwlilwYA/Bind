# 改业务规则之前先读懂原规则与新草稿的差异

原 Bind 0.1 普通工作区保存独立批准的固定规则。更改实现和更改独立业务预期，是两种不同的事情；不能因为旧检查不通过就修改旧批准，更不能自动把旧批准迁到新规则。

当你已拥有原当前工作区与明确 ProgramPin，可以做纯只读规则对照：

```sh
bind project rules --policy <新的独立规则草稿.json> \
  --previous-workspace <原workspace.json> --previous-pin <原当前Pin.json>
```

原来的单份规则检查方式仍然是 bind project rules --policy <规则.json>。新扩展只对原已接受、可读的普通有限独立执行用例进行比较（不包含宿主或独立约束政策变更）。不运行程序，不批准，不创建 Store，不修改原规则或源图。

报告包含原已批准的精确规则 SHA、新草稿精确 SHA、用例重叠和差异；比较键是完全一致的 entry 与 args（只显示输入摘要与用例身份/期望摘要），若同一输入有多份用例无法唯一比较，会明确拒绝。分类：
- exact_retained_case：原来整条用例完全相同。
- same_expectation_different_case_identity：输入及期望相同，但用例身份变了；不是原批准迁移。
- changed_expectation：相同输入、独立预期已更改。
- added_input / removed_input：新增或移除输入用例。

默认仅返回32条有界差异，变化优先排列。可使用 --transition-offset 和 --transition-limit（1..128）进一步查看；同时传上一页的 --expected-transition-sha256 可拒绝比较上下文变化。摘要显示全量分类计数，不能只凭一页推断完整规则。

新草稿即使结构合法或相同输入预期未变，也仍未批准。原同一 Store 的政策是固定的；当前没有自动同 Store 更新规则入口。若确实要采用新独立规则，必须明确另建独立权威，并通过原完整独立 Gate；原历史保持原批准不动。此工具只帮你审核独立规则差异，不判断业务意图、正确性或所有输入等价。

这是规则对照候选产品说明，真实当前入口复验待正式集成。旧规则、真实例子和任何私人测试批准都不在此公开示例内。
