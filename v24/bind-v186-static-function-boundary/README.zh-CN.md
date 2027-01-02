# 函数能调用什么：独立静态边界检查（源码试用）

Bind 的程序是图，调用是一条有身份的连接，并非靠搜索文本判断。在金额相同的前提下，订单报价也不应该偷偷去读另一个子系统。本工具补充了一个独立的静态问题：**某个函数以及其下游函数，是否只连接到我允许的函数？**

这不是一种新语言、第二套编译器或新的 Core profile。这个小工具直接调用原有的 `project source-local flow`，读取经过当前 Pin、原 Core source-check/translate、独立 check-ir 和原 Gate 核实的 schema5 IR。它对所有编译后的直接调用进行保守的传递可达检查，包括条件分支中的潜在调用。它不修改程序、权限、已有业务规则，不接受/提交修复，也不代表产品批准。当前只支持已校验的本机源码 pure 工程，不宣称实现 Blood 的一般 host effects 或 refinement 系统。

## 1. 你已经有一个 Bind 工程

如果还未安装实际源码工具，先按仓库统一入门方式准备拥有 `project source-local flow` 的原始实际本机工具；用原有项目的 locator 和当前 Pin，不操作数据库。这里使用工具的实际绝对路径，而不是 Bash 内建命令 bind，也不要把文本投影当程序主体。

例如你允许报价程序 main 使用自己项目的 index_prices、quote 和锁定的 `Bind.Data.Index@1::build`，并规定 quote 不能再调用其他函数。将下面的独立合同保存为 boundary.json；不从程序生成允许列表：

```json
{
  "schema": "bind.static-function-boundary-v1",
  "functions": [
    {
      "function": "App.Local@1::main",
      "allow_transitive_calls": ["App.Local@1::index_prices", "App.Local@1::quote", "Bind.Data.Index@1::build"],
      "require_pure": true,
      "allowed_exits": ["value"]
    },
    {
      "function": "App.Local@1::quote",
      "allow_transitive_calls": [],
      "require_pure": true,
      "allowed_exits": ["value"]
    }
  ]
}
```

函数身份来自原图，不是编辑后的文本行号。允许列表是传递闭包上限，不要求每个声明目标实际被调用（名称必须能在当前 checked IR 匹配）。被检查函数本身不需要列入允许列表；循环和递归由有限可达集合处理。对于尚未被编译的函数、未识别的调用或 opcode、缺失的声明、错误 Pin 或 hash 等，结果为 UNKNOWN，不当作合格。

`require_pure` 必须为 true；检查所及每个 checked function 的 Core effect_mask=0、may_pause=false、requires_atomic=false。 `allowed_exits` 是被声明根函数的 Core exits 上限。当前示例只有 value；函数返回值是 sum 类型时，业务结果的 Ok/Error 标签不同于 Core exits，这里不做 sum 标签/refinement 完备性分析。未支持 IR imports/动态调用的范围不批准。

```bash
python3 -I -S -B /absolute/path/static-contract.py \
  --bind "$BIND" --locator "$PROJECT/locator.json" --pin "$PROJECT/pin.json" \
  --contract "$CONTRACT" --contract-sha256 "$(sha256sum "$CONTRACT" | cut -d' ' -f1)" \
  --output "$NEW_EVIDENCE_DIRECTORY"
```

先确认 BIND、PROJECT、CONTRACT、NEW_EVIDENCE_DIRECTORY 是实际路径，最后一个必须不存在。合同哈希是本次独立输入的身份，不授予任何权限。命令退出码 0 表示 MATCH（所有列出的静态边界匹配），2 表示 CONFLICT 或 UNKNOWN。CONFLICT 给具体调用图 caller/callee、checked_pc、可用时给稳定 NodeID 和来源路径；UNKNOWN 给未确定原因。不应把 MATCH 看作全部业务输入已证明，也不会代替事务提交的 Gate。调用报表只对应这次明确的当前 Pin；后续修改需重新检查。

## 2. 可复现的真实三模块练习

examples/ 提供两个真实图的文本初始化草案。选择独立的空目录 D；BIND、ATT、LIBRARY_DIR 指向同一真实源码工具和原 attestation、公共库目录（包含 Bind.Data.Index@1），EXAMPLE 指向 examples/。使用原工具的 plan/start 创建新合成工程，不覆盖已有项目。

```bash
mkdir "$D" "$D/good" "$D/bad" "$D/evidence"
for MODE in good bad; do
  W="$D/$MODE"
  cp "$EXAMPLE/modules.bind" "$EXAMPLE/audit.bind" "$EXAMPLE/rules.bind" "$W/"
  cp "$EXAMPLE/app.$MODE.bind" "$W/app.bind"
  cp "$EXAMPLE/pricing.$MODE.bind" "$W/pricing.bind"
  "$BIND" project source-local plan --module-manifest "$W/modules.bind" \
    --rules-text "$W/rules.bind" --library-dir "$LIBRARY_DIR" \
    --attestation "$ATT" --attestation-sha256 "$(sha256sum "$ATT" | cut -d' ' -f1)" \
    --review "$W/review.json" --directory "$W/project" > "$W/plan.json"
done
```

先读两份 review.json 和相同 rules.bind；这里明确接受的是合成练习的四个数值规则，而不是独立的函数边界合同、宿主权限或真实业务。

```bash
for MODE in good bad; do
  W="$D/$MODE"
  H="$(python3 -B -c 'import json,sys; d=json.load(open(sys.argv[1])); assert d["ok"] and not d["approval_granted"] and not d["workspace_created"]; print(d["review_sha256"])' "$W/plan.json")"
  test "$H" = "$(sha256sum "$W/review.json" | cut -d' ' -f1)"
  "$BIND" project source-local start --module-review --review "$W/review.json" \
    --review-sha256 "$H" --accept-reviewed-rules --directory "$W/project" > "$W/start.json"
done
```

使用第 1 节命令，分别检查两个工程，CONTRACT 指向同一独立 boundary.json，使用不同且全新的输出目录。例中两者数值规则均 4/4 通过，连 qty=999 的特殊路径也得到 4995；但 bad 在该分支调用了独立 audit_quote（原函数没有这么做），故静态边界冲突。引用 unknown-boundary.json 检查 good，缺失函数必须为 UNKNOWN；exit-conflict.json 错误允许出口必须为 CONFLICT。对任一真实工程传入另一个工程的 Pin 或不正确的合同 SHA-256 必须 UNKNOWN。

实际本机验证的六种结果：good MATCH；bad CONFLICT；missing UNKNOWN；不同 Pin UNKNOWN（原 Core 路径返回 E_STALE）；错误合同 hash UNKNOWN；错误 exits CONFLICT。good/bad 的 Gate 均 tested 4/4。在 bad 的当前图中，违规边是 quote → audit_quote, N26, checked_pc=5。N26 仅是这一次生成图的具体身份，别拿去硬编码到其他项目。未验证任何新宿主能力、任意 C ABI、动态调用、一般 typed effect/fails、完整 refinement 或正式安装整合。

复核：两次静态检查均未执行流程案例（原 flow 返回 execution_performed=false）。真实 good checked graph 含 4 个函数、86 条指令、3 条直接调用边；bad 含 5 个函数、98 条指令、4 条边。checked-ir.json 与原 translate 的完整 IR、source-check 和 independent check-ir 报告的函数数目与 hash 一致。重复检查以及拒绝路径前后，两个合成项目各自的 program.sqlite、policy.json、locator.json、pin.json 原始字节 SHA-256 均相同。另在纯内存副本上做防御性单元测试（不是新真实 Core 能力证据）：未知 invoke/host_call/import、缺失 effect/exits 元数据、缺失 app 稳定锚点、非法目标 index 全 UNKNOWN；声明了非零 effect 返回 CONFLICT。原图、原规则和权限不受这些单元测试影响。
