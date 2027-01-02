# 整数标识符：两个真实库的双向规范化

普通 Bind 语言项目同时选择两个明确库版本：
- Bind.Int.Radix@1（format）
- Bind.Int.ParseRadix@1（parse）

文本入口先解析再格式化；数值入口先格式化、解析、再格式化。成功返回 {number,canonical}，失败返回 {kind,index}。独立业务规则明确写出具体预期，不能只靠互转相等来判断。示例 +00FF/16 返回255与"ff"；i64最小负数/16返回原数和"-8000000000000000"；f中/16返回 InvalidDigit(index=1)；8000000000000000/16 返回 Overflow(index=15)。

将两个公开的库JSON原样放入自己的新库目录，并使用本例 lock.json；用已准备好的真实current521上下文，普通统一入口：

    bindlang --context "$CTX" plan --text-source "$EXAMPLE/main.bind" \
      --rules-text "$EXAMPLE/rules.bind" --directory "$DEMO" --review "$REVIEW" \
      --package App.NormalizeIdentifier --entry codec --library-dir "$LIB" \
      --library-lock "$EXAMPLE/lock.json"

阅读实际独立规则和review后，建立新合成项目：

    bindlang --context "$CTX" start --review "$REVIEW" \
      --review-sha256 "$(sha256sum "$REVIEW" | cut -d' ' -f1)" \
      --accept-reviewed-rules --directory "$DEMO"

    printf '%s\n' '{"text":"+00FF","value":0,"radix":16,"from_text":true}' > "$DEMO/input.json"
    bindlang --context "$CTX" --locator "$DEMO/locator.json" --pin "$DEMO/pin.json" \
      run --args-file "$DEMO/input.json"

这不是传统文本文件的长期修改方式；新图接受后，应通过稳定节点、版本Pin、小提交与原Gate操作。无宿主授权。

真实公开127ee716的两库精确字节，普通auto/explicit plan 12字段一致，原start独立Gate7通过。实际从保存图独立运行7条，另用原Core独立check-ir和run-ir执行同7条，全部与具体预期一致、步数一致、effect0；checkedIR SHA7e89a982b10513fbe2f3b45a959d69f7adc6727424b55fdf65a6b9fe35fe5c38。原验证脚本在最后一组业务比较成功后因持久空间保护退出；保留该失败。后来只移除可由真实压缩translate回执逐字节重建的重复checkedIR副本，独立复核完整32项归档和真实HEAD与初始Pin相等，未重跑start或另批准。没有保存原各次运行前的数据库字节哈希，不能据此声称跨整个验证过程字节未变；只读最终核验前后实际数据库、Pin、策略、locator字节相等。本例并非所有输入证明或默认目录注册。
