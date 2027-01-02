# 用普通 Bind 项目开发整数标识符格式化

使用公开根 bindlang 和已准备的真实 current521 学习环境。可先发现明确的库版本：

    bindlang --context "$CTX" libraries --catalog radix-25 find Bind.Int.Radix

将 `EXAMPLE` 设为本目录下的 `radix-plan-example` 绝对路径。

本例只依赖 Bind.Int.Radix@1，所以无需复制25项候选目录。main.bind 是新项目草案，rules.bind 是另一个独立业务预期文件；下列目录/文件应事先不存在，独立规则应由你阅读确认：

    bindlang --context "$CTX" plan --text-source "$EXAMPLE/main.bind" \
      --rules-text "$EXAMPLE/rules.bind" --directory "$DEMO" --review "$REVIEW" \
      --package App.Identifier --entry identifier \
      --library-dir "$REPO/v24/bind-int-radix-library" --library-lock "$EXAMPLE/radix.lock.json"

锁唯一选择已公开 Bind.Int.Radix@1，SHA ea49ee1cce2a8d9cc7e9e016a7fa6efcdd4ee011f4c89be50dd9c3223f198e19；没有隐式外部依赖、宿主授权、原生授权。可以不传 --library-lock 先发现完整闭包，审阅之后用同一精确锁重新plan，不是接受。确认独立规则及实际review后，在同一新目标启动：

    bindlang --context "$CTX" start --review "$REVIEW" \
      --review-sha256 "$(sha256sum "$REVIEW" | cut -d' ' -f1)" \
      --accept-reviewed-rules --directory "$DEMO"

实际运行已接受程序图（草案不是持续修改的源码）：

    printf '%s\n' '{"value":255,"radix":16}' > "$DEMO/input.json"
    bindlang --context "$CTX" --locator "$DEMO/locator.json" --pin "$DEMO/pin.json" \
      run --args-file "$DEMO/input.json"

真实新项目在公开79b219c根执行普通start，独立Gate三条全部通过。随后通过公开根从已保存图运行三条输入，再用原真实core独立translate/check-ir/各run-ir执行同三条输入，输出和步数与独立预期一致：

- 255/16 → Ok("ff")。
- i64 最小负数/16 → Ok("-8000000000000000")。
- 12/37 → Error({max:36,min:2,radix:37})。

所有执行effect0、无宿主授权、原独立checked IR SHA dbdbace4f89fc9acb0c0cea3fb3d33ab3d523daefd1df50a58c65ba3f032d8b2。新工程r1实际已接受，其数据库、Pin、策略、locator经过现场执行后逐字节不变。这里只验证这个新合成工程的三条规则，不意味着所有输入证明，也未使用完整25目录的prepare或新核心。

整数反向解析另见[原创 Bind.Int.ParseRadix@1](../bind-int-parse-radix-library/README.zh-CN.md)，已实际验证 30组 Source/IR，尚未纳入本项目库锁。
