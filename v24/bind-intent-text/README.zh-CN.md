# Bind 独立业务意图：直接写人能读的流程规则

程序图是实际实现；独立业务目标是另一份输入，不能从当前实现反推出正确答案。这个小工具把明确的人类规则文本转成已有 G06 流程/来源验证和 G07 有限自动路径搜索的输入，不修改图或规则、不凭空猜正确值、不批准新提交。

## 写流程目标

```text
flow
goal "库存检查完才能做账户检查；拒绝必须停止报价"

role stock app App.Local@1::main -> eligibility App.Local@1::check_stock APP
role account app App.Local@1::main -> eligibility App.Local@1::check_account APP
role quote app App.Local@1::main -> calculation App.Local@1::compute_total APP

requires app App.Local@1::main -> eligibility App.Local@1::check_stock APP

case stock_denied
  once stock account
  never quote
  before stock account
end
```

上例是格式片段，实际 DefinitionID、模块和 case_id 必须属于真实项目。 `role` 声明要观察的调用； `requires/forbids` 声明存在/禁止的静态调用边。每个 case 中每项已声明 role 必须显式 once、never 或 count N；不把遗漏误认为 0。 `before stock account audit` 显式表示两个相邻同父调用的返回先于后者激活。多个 case 有完全相同的预期，可以写 `case live_order live_zero_price`，共享这一组明确约束。

完整六模块采购报价例子在 `example/fulfillment.intent`。执行：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B intent-text.py /absolute/example/fulfillment.intent /absolute/new-flow-intent.json
```

下一步直接用已有的 G06 `make-reference.py`（当前真实只读 flow catalogue JSON、生成的独立 intent JSON、新参考和新静态报告），它把角色绑定到当前 checked 图真实稳定 NodeID、指纹、源路径。缺少或歧义的角色拒绝，不猜 ID。然后运行现有原工具：

```sh
/absolute/trusted/bind project source-local flow \
  --locator /absolute/project/locator.json \
  --local-pin /absolute/project/pin.json \
  --request-file /absolute/new-flow-reference.json \
  --request-sha256 <raw-sha256> --output /absolute/new-flow-evidence
```

原完整 Source / 独立 IR 运行仍是判断依据。只读 flow 必须遵守原 Gate case 名、effect 和 WAL 限制；不完整观察 UNKNOWN，不会因为这份文字就变成已批准业务目标。

## 写有限路径搜索目标

`example/path-search.intent` 使用同一个入口，首行 `search`。用 `root account_level i64 1 2` 定义明确有限根域，`local price i64 0 1 2 ...` 定义局部域（实际逐值列出，语法不承认省略号）。根轴固定值如 `root quantity_text text "2"` 已明确给定，case 可省略重写这些固定轴；其他轴必须逐项写。 `map price unit_price` 是用户显式的映射假设，实际工具会验证旧完整根→局部轨迹，不承诺任何未观察输入必然可达。 `priority account_level`、`branch-port live_required` 明确搜索组合；`prior` 列出已认可的先前局部观察元组，必须与供给的实际报告完全一致。

每个根候选必须明确 `expect-root`、`expect-local`、`expect-branch`、`expect-callee`、`expect-return`。只支持现有 i64 根及局部 i64 返回的安全子域。工具不会计算、推断或生成独立业务期望。

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B intent-text.py /absolute/example/path-search.intent /absolute/new-search-intent.json
```

把生成文件作为已有 G07 `path-search.py --intent` 参数，并使用其 raw SHA，其他真实 checked IR、旧报告、精确 closure/model、当前 Pin 和 attested Core 仍按 G07 指南传入。它只选一个根输入，实际 test-only 路线复验；不是任意根空间符号求解，不授权、提交或改写程序。

## 实际验证

同一原 G06 六模块 source r1，原业务目标和独立搜索意图的 JSON 值分别与以前完整人工 JSON 完全相同；最终文本转换及原稳定 ID 参考精确字节与真实验证输入一致。完整八个 flow 案例实际 Source/IR 全一致、五个拒绝路径 MATCH、三个报价来源 CONFLICT，静态依赖亦 CONFLICT。搜索八候选自动选 search_04，实际 root Source/IR 证实来源冲突；截断 trace-limit 1 返回 UNKNOWN。删除一次明确 never 约束及将 Bool 改为 maybe，均行号拒绝且无输出。原 DB/WAL/locator/Pin/policy 五项内容不变；没有新 Store。

文档与文本是表达输入而非验证证据；独立真实 Gate、执行和原有 authority 才能决定提交。

[一键业务目标观察](README-GOAL.zh-CN.md) 复用同一真实当前521项目context，自动完成可读意图、原稳定ID查询、真实flow或有限search，不改根launcher/原权限。

### 指定深层错误原因（有限 cause 模式）

参见 [overflow.intent](example/overflow.intent) 与[原因见证](../bind-causal-error-witness/README.zh-CN.md)。明确写出独立根参数、expect-root 和 expect-cause（MissingDigits、InvalidDigit 或 Overflow），生成有限意图，再进行实际 Source/IR 观察，而不是从程序输出反推应有业务结果。实际超范围十进制输入返回 Error.Overflow，根仍返回 -40；与 InvalidDigit、MissingDigits 的来源不同。外层错误载荷未完整观察；不增添原 Gate 或自动批准。
