# 不用手写 JSON：可读的独立业务关系草案

你已经有一个 Bind 程序，想表达“折扣后不能比原价贵”，或“剩余库存 + 已请求库存 = 初始库存”。不必手写长 JSON，也不必让 AI 从实现猜测正确业务规则。

这个可选小工具只把你独立写的五行**关系草案**转换为现有 Bind 的同一 JSON 请求格式。它不运行程序、不批准业务规则、不接触工作区、不修改现有 Gate 或 Pin。原公开 V179 的关系观察工具仍是唯一实际验证入口。运行转换器只需 Python 3 标准库，不能把它当作编译器或另一个业务验证器。

## 1. 创建一个独立规则草案

`quote.rule`：

```text
relation quote-no-markup
reference "Independent fictional business rule: discounted quote is nonnegative and must not exceed original listed price."
domain price=38..42, tier=1..2
when true
must result >= 0 and result <= price
```

含义：原价 38 到 42、等级 1 到 2，共 10 种输入。每种适用输入都要求实际返回的折后价介于 0 和原价之间。这是人类明示规则，不是程序自己推导出的答案。参考说明可以是你独立写的中文，用双引号包住即可；如果要在说明中放双引号，请按 JSON 字符串规则转义。

下列两种比较写法也接受：

```text
must 0 <= result and result <= price
must 0 <= result <= price
```

两者产生相同的替代关系 JSON；与第一种 `result >= 0` 写法的表达树散列可能不同，但实际验证了同样的业务结果。

库存示例见 `stock.rule`：

```text
relation stock-conservation
reference "Independent fictional inventory rule: when request is nonnegative and at most available, returned remaining plus request equals original available."
domain available=1..5, requested=1..3
when requested <= available
must result + requested == available
```

这里的 when 是独立的适用条件，不符合条件的组合被明确排除，不当成通过。

## 2. 只做转换，不产生审批记录

在新建的工作目录（不要覆盖原项目文件）运行：

```sh
python3 /path/to/relation-draft.py --input quote.rule --output quote.relation.json
```

转换器只读原草案并创建一个新的 JSON 文件。不覆盖已有文件、不接受符号链接输入。返回实际 `request_raw_sha256`、明示域组合数量、是否在原 64 组合观察预算内、`approval_granted: false` 和 `runtime_execution: false`。检查完整关系、适用域、引用说明并核对这个精确摘要，再决定是否观察程序。这里的 SHA 不是签名，也不等于业务批准。

## 3. 用现有实际 Bind 关系工具

需要是真正包含 `project source-local relation` 的公开 V179 源码投影或相容的后续工具，且具有你独立构建并核对过的本机 Core。完整真实背景见公开 V179 关系入门文档。不要把普通规则文件或新的关系 JSON 混成一个已接受 Gate。

```sh
LOCAL=/absolute/path/to/source-tool/bind-public-cli-release-v169-next/bind
# 先阅读并核对独立规则；把转换器返回的精确原始摘要填入：
RULE_SHA=EXACT_REQUEST_RAW_SHA256
"$LOCAL" project source-local relation \
  --locator accepted/locator.json \
  --local-pin accepted/pin.json \
  --request-file quote.relation.json \
  --request-sha256 "$RULE_SHA" \
  --output independent-relation-results
```

这个实际调用读取原当前已接受的纯 i64 工作区，使用原 Source 和独立已检查 IR 实际核对明示域。原 Gate 和审批不变；报告不会自动提交任何改动。当前工作区非空 WAL 或同步文件不符合要求会被拒绝，请勿强改数据库或 Pin。

## 4. 限定语法和结果

草案必须依次有五个非注释行：relation 独立稳定名称、reference 明确引用说明（一个双引号字符串）、domain 明确输入封闭区间、when 条件、must 业务关系。可空行和整行 # 注释，不接受行内注释或多行表达式。文件 UTF-8，最多 16 KiB，表达式 ASCII 且每行最多 4096 字节。输入名是 ASCII 标识符，转换器不接受 result、true、false、语言关键字等保留名；每份草案明确 1–4 个不同输入端口，最终实际工具仍核对它们和当前函数的真实端口完全一致。

支持十进制有符号 i64 整数字面量、true/false、括号、+ - *、比较 == != < <= > >=、and/or/not。负数字面量可写 -1；可链式比较（相邻比较共同成立）。布尔条件不允许直接拿整数作为真假，比较双方为整数，when 不能引用 result，must 必须引用实际 result。原工具的树节点/深度限额不被放宽（64 个关系节点、最大深度 12）。不支持函数调用、索引、属性访问、字符串表达式、任意代码、除法、幂、浮点、位运算或自定义宿主函数。转换器解析 AST 数据，不编译或执行它。业务关系数学整数算术不是原 Bind 机器溢出语义；实际程序溢出仍由原工具报告 UNKNOWN。

合法大范围草案（例如 101×2=202 组）仍可转换，清楚返回预算不足；原实际关系工具会给 UNKNOWN_DOMAIN_TOO_LARGE 并运行零探针，不自动采样或缩域。反向区间、超 i64、未知端口名、错误类型/操作、深度超界、已有文件等直接拒绝转换。空适用域和溢出都不是关系通过。最终输出仍是原 JSON 请求，不是新语言标准、原 Gate 的永久独立约束、自动批准，或所有可能输入的证明。

## 5. 实际复验

5 个草案（报价、库存、超预算、空适用、溢出）输出的 JSON 与已公开 V179 原先实际验证的 5 个请求逐字节一致；两种替代比较写法输出相同 JSON。实际通过真实公开 V179 对原四个独立合成业务项目、溢出项目做了 8 次原关系调用，共 56 组实际 Source 与独立 IR 配对观察。错误报价 price=40、tier=2 返回 41；错误库存 available=5、requested=2 返回 4。原已接受的固定案例并未改变，两种正确版本只在明示有限域内观察为符合；超预算、空适用和程序溢出仍未知。21 个不支持或无效输入真实拒绝，原文件/Store 不变。37 条外层命令全部符合预期（16 成功和 21 预期拒绝）。这只是独立可选的草案转换器，不改 CLI、Core、已有接受工作区或权限。
