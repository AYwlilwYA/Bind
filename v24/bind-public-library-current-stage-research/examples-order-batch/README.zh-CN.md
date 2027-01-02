# 订单批次重复统计：普通 Bind 项目

整理一批订单ID时，需要去重、出现次数、原位置和重复项总数，而不是排序后丢失位置。此普通项目明确用一个公开库 Bind.Sequence.UniqueI64@1::group_stable，并在业务图中计算 duplicate_count。示例：

输入 [3,1,3,2,1,3]，返回 values=[3,1,2]、counts=[3,2,1]、first_indices=[0,1,3]、inverse=[0,1,0,2,1,0]、duplicate_count=3。

使用现有真实 current521 学习环境，用公开根创建新工程。先阅读 rules.bind 的独立预期，工程和review路径应为新路径：

    bindlang --context "$CTX" plan --text-source "$EXAMPLE/main.bind" \
      --rules-text "$EXAMPLE/rules.bind" --directory "$DEMO" --review "$REVIEW" \
      --package App.OrderBatch --entry reconcile \
      --library-dir "$REPO/v24/bind-sequence-unique-i64-library" \
      --library-lock "$EXAMPLE/lock.json"

确认实际独立规则和review后：

    bindlang --context "$CTX" start --review "$REVIEW" \
      --review-sha256 "$(sha256sum "$REVIEW" | cut -d' ' -f1)" \
      --accept-reviewed-rules --directory "$DEMO"

    printf '%s\n' '{"ids":[3,1,3,2,1,3]}' > "$DEMO/input.json"
    bindlang --context "$CTX" --locator "$DEMO/locator.json" --pin "$DEMO/pin.json" \
      run --args-file "$DEMO/input.json"

草案仅用于新建项目，接受后操作稳定程序图、版本Pin、独立门禁，不是继续修改文本文件。

公开85480b1精确源码，普通auto/explicit双plan 12字段一致，真实start原独立Gate6/6；保存图Source与另独立checked IR各运行6次，空、交错重复、全唯一、signed min/max、128重复、129超限均与独立预期逐项一致。原checkedIR SHA9eb9585dd6414118b69cd487562addf4b2ecb721590ec36bf83b73666703dd52，effect0，无宿主授权。真实现场前后数据库/Pin/策略/locator SHA相同，原验证脚本实际rc0；仅释放逐字节可重建的成功临时IR和传输源，完整压缩原回执保留。此例不是默认目录注册或通用无限规模去重证明。

[独立结构化关系观察候选](../../bind-structured-relation-research/README.zh-CN.md) 对本工程原6对真实记录重核跨字段、计数、逆向映射和首次位置等型化关系；另3个合成冲突与6个未知边界。未重新执行或加入正式 Gate。
