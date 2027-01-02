# 相同数值、相同外层分支，不代表相同错误来源

在同一已接受的原六模块采购图，锁定库 text.parse_i64 返回带嵌套错误类型的结果。原根函数只处理外层 Error，将多种错误都映射成 -40。单看程序输出或根 match 分支会丢失真实错误来源。

这个有限因果见证入口复用既有真实、完整的原 flow 目录与独立 Source/IR。用户明确提供有限新根参数、期望根数值和期望嵌套错误标签；工具挑选尚未列入原 Gate、预计根数值相同但错误来源不同的一个新输入（按明确参数编码长度排序），再通过当前真实原 check、精确原已 checked 来源及独立 IR、本地 attested Core、原完整生命周期验证器实际解释运行。只读；不扩充原规则、不提交。这不是通用符号求解器，也不会自动推断业务真值。

    PYTHONDONTWRITEBYTECODE=1 python3 -B causal-error.py \
      --bind /absolute/trusted/bind --bind-sha256 <verified-cli-sha> \
      --core /absolute/attested/bind-core --core-sha256 <verified-core-sha> \
      --locator /absolute/project/locator.json --pin /absolute/current-pin.json \
      --previous-flow /absolute/previous-original-flow-output \
      --previous-flow-sha256 <verified-call-flow-reference-json-raw-sha> \
      --intent /absolute/example-causal-intent.json --intent-sha256 <raw-sha> \
      --output /absolute/new-test-evidence

示例明确两种新输入：空字符串预期 MissingDigits，超出 i64 的十进制预期 Overflow，根都应 -40。既有批准案例 bad_quantity 输入 'x'，真实 parser 内部返回 InvalidDigit，源 return PC74、路径 body/10/body/1/body/0；根 match Error PC29，输出-40。

本次自动选择尚未批准的空字符串，实际 Source/独立 IR 完整轨迹一致：parser 返回 MissingDigits，源 return PC13、路径 body/2/body/0；根 match 仍是 Error PC29、数值仍为-40；稳定源调用节点 N83 在原 checked PC28。两个错误来源的标签不同，且实际源返回先于根 match。反事实独立目标如果错误地要求空字符串 InvalidDigit，数值检查仍 MATCH、错误来源明确 CONFLICT；这只是同一实际轨迹的错误独立期望控制，不是说原程序有这个错误。

超范围数字候选未执行，仍 UNKNOWN；实际 trace 的嵌套标签可见，但外层 payload_complete=false，不能宣称完整错误内容证明。原 flow 对新 case_id 实际拒绝 E_INPUT（exact original root Gate case ID）；新有限 test-only 观察不冒充原 flow 或新的批准规则。原 DB/WAL/locator/Pin/policy 不变。
