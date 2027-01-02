# 重提案通过结构检查后，再检查独立业务目标

不同节点、旧指纹相同、原有限 Gate 通过，仍然可能改变其他人的业务目标。例如 A 扩数量上限、B 改折扣时，两者可能在新范围发生业务冲突。参见[真实冲突练习](../bind-semantic-collaboration-impact/README.zh-CN.md)。

本工具**不推断规则、不求解业务、不生成修复、不自动接受**。它要求开发者先明确输入应满足什么（独立期望与来源），然后调用实际原只读 impact，执行真实 Source 和独立 checked IR 观察。给出的有限检查结论只是是否应停止，以及是否可以进入明确的下一轮审查。

## 用法

按[图编辑](../bind-graph-guide/README.zh-CN.md)与[结构重提案助手](../bind-reproposal-guide/README.zh-CN.md)取得原请求、真实当前 head Pin、只读结构建议和在当前 head 的真实新 preview。旧 token 不复用。

BIND 与 BIND_SHA 是自己可信且核验的同一 tool-info 中的 Python CLI 绝对路径及 SHA-256，绝不从外部请求或预览获取可执行文件。

另行按业务来源写出独立 case（1–16 个），所有输入和期望都要明确，例如：

```json
{"cases":[
  {"args":{"q":"80"},"expected":64,"reference":"Reviewed: original 1..100 gets 20%, unit price 1"},
  {"args":{"q":"110"},"expected":99,"reference":"Reviewed: expanded 101..120 keeps 10%, unit price 1"},
  {"args":{"q":"121"},"expected":-1,"reference":"Reviewed: outside 120 is invalid; -1 rejection"}
]}
```

这份参考必须来自独立业务意图，而不是候选的输出或助手猜的规则。工具不会认证参考来源的真实性，必须由开发者明确审查。

```bash
export PYTHONDONTWRITEBYTECODE=1
python3 -B v24/bind-business-review-guide/business-review-guide.py \
  --bind "$BIND" --bind-sha256 "$BIND_SHA" \
  --locator "$LOCATOR" --head-pin "$ACTUAL_HEAD_PIN" \
  --request-file original-edit.json --reproposal-result structural-advice.json \
  --current-preview current-preview.json --cases-file independent-business-cases.json
```

本工具只接收现有同型标量常量表达式替换或原支持的直接 i64 比较符替换。前者尝试通过原标量叶 impact 路线创建临时请求（原请求从不改），后者使用原比较符请求。**必须**核对真实 impact 候选 Source SHA 与实际当前 preview 的候选 SHA 完全一致，以及真实 head、原规则摘要、目标节点一致；否则立即拒绝，不能把一个候选的观察值套用到另一个。只读结构建议文件与原 preview 是输入资料而非可授权凭证；权威仍是原工具的实际查询、预览、impact 和明确接受后的原完整 Gate/CAS。

## 结果

- E_BUSINESS_CONFLICT：实际原 Gate 未确认、候选身份不一致、任何**指定的**独立见证未知/不匹配，或原工具拒绝、超时等，停止接受。输出实际已观察的值及独立期望；未知不虚构结果。
- `suggestion: explicitly_review_finite_witnesses_before_any_acceptance`：原 Gate 回放和所有明确指定的有限见证均匹配，允许开发者进入下一次独立审查，仍不是提交批准。未检查的其他输入依然 UNKNOWN，不能声称所有输入正确。
- 无论哪种结果，`approval_granted:false`、`commit_performed:false`、`all_inputs_proved:false`。工具不会修改请求/旧Pin，不写 Store、不自动修改独立业务目标。人或受明确授权的 AI 审查候选与意图后，才可按原流程独立决定是否原 commit。

工具沿用 Linux exact-file 防护：可信 CLI 及输入是普通单链接文件，拒绝 FIFO/软链/硬链等，原 impact 前后比对身份和字节。失败均关闭建议，不能把此检查理解成敌对文件系统隔离器。


## 真实正反对照

本版用原冲突练习已接受的 r2 保存图再次运行：A 扩大数量至 120，B 全局改 20%，结构建议原样，实际 impact 原 Gate 5/5 绿，q80 候选64、q121拒绝均符，但 q110 候选88≠独立期望99。工具实际返回 E_BUSINESS_CONFLICT，旧 r2 保存图与旧文件未改。

另建独立两模块项目（可复现源码在 example-positive），同样数量 A 100→120 真实通过原 Gate 5/5 并接受 r2；把旧范围和新增范围折扣作为不同函数，B 只改旧范围函数 10→20。真实结构重提案、新 preview 和原 impact 运行均完成，原 Gate 5/5、三个明确参考与实际 Source/独立 IR 观察完全匹配：

| 数量 | 保存图 r2 | 候选 | 独立期望 |
|---:|---:|---:|---:|
| 80 | 72 | 64 | 64 |
| 110 | 99 | 99 | 99 |
| 121 | -1 | -1 | -1 |

工具只返回明确重新审查建议，没有提交 B。新保存图仍是 r2，后续实际运行仍返回 q80=72、q110=99。

两个新合成负例也实际重跑原 impact：其一人为替换一份新 preview 副本的候选 SHA（非真实原 preview），原查询 rc=0 仍因候选不一致拒绝；其二向实际 text 参数送入错误 i64 输入形成 UNKNOWN，原 impact rc=0 但工具按未知见证拒绝，未虚构观察值。全部正反操作均不改变已接受工程、原规则或旧请求。
