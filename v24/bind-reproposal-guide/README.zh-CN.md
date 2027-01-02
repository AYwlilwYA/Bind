# 小提交发生冲突时，检查能否原样重提案

已接受的 Bind 程序是一张版本化图。两个 AI 从同一版本各改一个节点时，第一个小提交成功后，第二个旧 Pin/旧 token 即使曾通过预览，也不得直接覆盖现在的图。

本工具**只读地给出建议**，不产生提交，不修改旧请求、节点指纹、规则、Pin 或程序，也不会自动调用 preview。它使用原 source-local query 查实际当前图，而不是根据旧的导出文本猜测。

## 使用

先按[第一课](../../LEARN.zh-CN.md)建立自己的真实项目，再按[图编辑教程](../bind-graph-guide/README.zh-CN.md)操作。本例只适用已核实支持的当前本机源码工具；BIND 是从自己的真实核验工具信息（tool-info）取得的可信 Python CLI 绝对路径，BIND_SHA 是同一份可信工具信息中的 CLI SHA-256，不是 Bash 内建的 `bind`。不要采纳来历不明的请求、文档或上次预览中的可执行文件路径或摘要。摘要只能确认文件与可信已核验值一致，不能让不可信文件变得可信。

如果自己在 r1 曾保存成功的原 preview 和原结构化请求，但另一方已提交出 r2，则先从真实接受回执取得新 Pin：

```bash
export PYTHONDONTWRITEBYTECODE=1
python3 -B v24/bind-reproposal-guide/reproposal-guide.py \
  --bind "$BIND" --bind-sha256 "$BIND_SHA" --locator "$LOCATOR" \
  --base-pin "$OLD_PIN" --head-pin "$ACTUAL_NEW_HEAD_PIN" \
  --request-file original-edit.json \
  --prior-preview original-preview.json
```

- **成功**：返回 `suggestion: repreview_identical_request_on_confirmed_head`。原目标仍在同一 Store 的当前图，稳定节点 ID、定义 ID、原指纹及当前同型操作模板匹配。它不证明上下游语义、业务含义或未来 head 不变。
- **拒绝**：节点、指纹、类型、Store、上次预览与原请求不一致，或原查询未确认当前 head（包括 E_STALE、未知节点）均停止。不要把新指纹偷偷写进旧请求。原因和必要时原工具的错误码会返回。
- 任一结果都不会授权提交：`approval_granted`、`preview_performed`、`commit_performed` 均为 false。

只有在成功且独立确认业务意图仍允许时，**另行**执行原工具 preview，保留原请求不变：

```bash
python3 -B "$BIND" project source-local preview \
  --locator "$LOCATOR" --local-pin "$ACTUAL_NEW_HEAD_PIN" \
  --request-file original-edit.json > new-preview.json
```

必须重新审查这份实际候选，再按原流程明确接受、使用新 preview token/新 Pin 路径、运行完整原 Gate/CAS。旧 token 永不复用。若原工具拒绝，以它为准，不重试绕过。

## 能力边界

目前只接受两种原请求：`standard_replace_expression_v1` 的同型标量常量表达式，以及 `standard_replace_operator_v1` 的原工具明确支持的两个直接 i64 操作数比较。比较运算仅限 eq/ne/lt/le/gt/ge；不自行重建操作数，不承诺支持算术运算、一般表达式调用或其他复杂编辑。签名迁移、调用变更、多节点事务、结构体替换等仍拒绝，不推测可合并性。上次 preview JSON 必须和原 Pin、原请求结构一致；本助手不鉴定这份历史文件的来源真实性，它不是权限或批准凭证。唯一权威仍是原工具查询、重新预览和完整 Gate/CAS。当前 Linux 源码路线仅接收有大小限制、单链接普通文件；拒绝 FIFO、目录、软/硬链接，包括路径中间软链接。工具使用不跟随链接、非阻塞的文件描述符，检查路径、设备/ inode、类型、大小、时间戳及内容；查询前后都核对原输入及可信 CLI 身份和字节，查询失败、超时、输出未知都拒绝。安全检查不等于隔离恶意文件系统；原 CLI 仍需自行打开可信项目文件，后续 head 仍可能变化。因此只对自己可信源码工具和工作区使用。实际有限验证见下节。

### 实际有限验证

- 在已接受到 r3 的原三模块 invoice 合成项目上，传入已经过期的 r2 head，原 query 实际返回 E_STALE，本工具拒绝；针对三个真实旧 r1 请求，当前 r3 对应节点指纹均已改变，拒绝。原 Store 数据库、WAL、policy、r1/r2/r3 Pin、旧请求各自字节未变。
- 另起独立两模块合成项目，使用真实 `Bind.Std.Pure.Values@1::text.parse_i64`。A 将数量上限 100→120，B 将文本长度上限 128→64；两个真实 r1 preview 成功。A 明确接受进入 r2，原四条独立规则及各自输入、期望完全相同且均通过。B 的旧节点指纹未变，本工具仅建议重预览。独立调用原 preview 实际取得 r2 的新 token、同原请求；没有提交 B，也没有生成 r3 Pin。
- 同一测试中原 A 节点冲突、篡改 B 请求均拒绝；用明确人工构造的未知节点负例测试失败路径时，原查询实际返回 E_REFERENCE，本工具拒绝（该未知节点记录不是历史实际 preview）。
- 无库文本入口的原表达式预览在该小对照中实际返回 E_SCOPE（需要独立闭合纯 schema5 IR）；未绕过，独立正例由原支持的锁定纯库模块工程建立。

上面第一轮实际正反测试是 i64 常量节点；其他标量类型仍须由具体工具查询模板及原 preview/Gate 再确认。以上没有默认自动合并、通用冲突求解、历史预览认证或业务等价证明。

前一版常量路线的加固实现实际重测 16 组：原 invoice 四组、独立小工程成功/冲突/篡改/未知四组，以及新合成文件八个负例（FIFO、软链接、目录、硬链接、中间目录软链接、错误 CLI 摘要、CLI 软链接、原查询期间同字节替换为新 inode）。均与预期匹配，最后一组原查询本身 rc=0，但助手仍因输入身份改变拒绝，没有宣称输入未变；成功才报告原请求字节确实未变。原工程 DB/WAL、Pin、policy、规则和原请求均保持原字节。

## 比较运算也是小提交

例如数量限制从 `q < 100` 改成 `q <= 100`。请先从图查询精确找到该比较节点，不要把数字 100 换成 101 来假装等价，也不要替换整份程序：

```bash
# ACTUAL_NODE 来自真实图的 find 查询，不猜测 ID。
(set -C; printf '{"relation":"standard-edit-options","node_id":"%s"}' "$ACTUAL_NODE" > node-query.json)
python3 -B "$BIND" project source-local query \
  --locator "$LOCATOR" --local-pin "$HEAD_PIN" --request-file node-query.json
```

仅在原查询返回 `operator_edit_supported:true` 时，使用它的 `request_template`；从返回的 `allowed_operators` 明确选择 `le`（小于等于）。模板中的稳定节点、原指纹均原样保留，不由助手猜测。原预览应该报告比较符变更、操作数顺序与无增删节点等真实条件。

另一位开发者接受了别的节点后，按上节以实际新 head Pin、原请求文件及旧 preview 调用同一个重提案助手。它查原 `standard-edit-options`，核对原比较符、旧 node SHA、定义 ID、当前原工具范围、原模板与实际允许的新运算符，只有完全一致才建议重预览。旧比较节点已被修改则拒绝，绝不更新原指纹。即使两个节点不同，也不能据此认定业务行为等价。

### 比较符真实验证

再次新建独立两模块合成项目，真实使用原 `Bind.Std.Pure.Values@1::text.parse_i64` 将数量文本解析为 i64，并使用两个独立比较限制（数量小于 100、价格字段长度小于 128）。初始原 Gate 7/7 通过。

- A（数量 `<→<=`）、B（长度 `<→<=`）和 C（与 A 同节点 `<→>`）从同一 r1 取得真实、独立的原预览。三次预览均未改变原图。
- A 明确接受后的完整原 Gate 7/7，通过并真正发布 r2。B 的旧 Pin/旧 token 提交被原工具 E_STALE 拒绝。
- 在 r2，本助手确认 B 的原比较节点仍为同一稳定 NodeID、同一原指纹与合法比较模板，只返回重预览建议；C 的节点指纹变过，助手实际拒绝。C 使用真实 r2 Pin 与未改的原请求再次原预览也返回 E_STALE。
- B 另行执行原 preview，得到新 token、完全相同的原请求；经明确接受，完整原 Gate 7/7 后真正发布 r3。两次提交的全部原 7 条规则编号、输入、独立期望与初始逐项不改。最终两个比较节点都保持原 NodeID，并与各自接受候选的新指纹精确匹配；原请求、初始和中间 Pin 均不覆盖。
- 另行提前确定 9 条边界运行期望，在真实保存图分别执行：r1 的 q=100 和长度128均拒；r2 的 q=100允许、长度128仍拒；r3 各自与同时恰好达两个上限均允许、数量101或长度129仍拒。从结果可见这不是等价重写，而是明确选择的业务边界变更。

本次增加比较符能力的版本同时在原独立 i64 常量工程实际重跑成功建议、同节点冲突与未知节点拒绝三项，原旧工程字节保持，未改变之前验证的加固工具文件。其他比较符虽然原工具可能提供模板，实际验收本轮只证明上述 `lt→le` 与竞争错误提案的有限情况；无自动合并、依赖无关性或任意业务等价的结论。
