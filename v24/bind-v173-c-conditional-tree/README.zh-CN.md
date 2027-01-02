# C 的嵌套三元表达式与局部变量条件赋值

**V173 源码预览，不是正式安装包。** 延续 [V172 的惰性条件返回](../bind-v172-c-lazy-conditional-return/README.zh-CN.md)，仍使用 Bind 0.1 已有的图分支和变量绑定、C11 LP64 原 libclang AST，不增加底层原语或新的 profile。

## 解决的问题

不能把 C 的三元运算当成普通函数 `select(condition, a, b)`：真正的 C 只计算选中的一支。现在支持：

- 函数末尾直接返回的同类型 signed-long 条件树，例如 `return c1 ? (c2 ? a : b) : c;`。
- 向已经初始化的可变 signed-long 局部变量赋值，例如 `rate = c1 ? rate : (c2 ? calculate() : 7L);`；普通函数体及已支持的复合控制体。
- 条件必须是当前适配器支持的显式比较或逻辑条件，选中值须符合原 C 类型及求值顺序检查。未选中的调用、除法和算术不执行。

转换不是把 C 复制到另一个文件。条件树映射成真实 Bind `activate once` 分支，叶子映射成返回或绑定已有局部变量。反向生成 C 时仅接受同一来源记录所能解释的精确分支形状、原局部绑定目标；再由实际 Clang AST 重新导入确认。

仍不支持将任意三元表达式嵌入其他算术或调用参数、在声明时用该三元表达式初始化新变量、修改参数本身、隐式标量真值、含可变副作用的条件、无符号混合转换或任意提前条件返回。本次不改变原 C 未定义行为，也不增加对原始指针、外部函数、宿主权限或 Linux 内核的支持。

## 使用例子

这是自行编写的普通计费示例：先选择是否计算单价，再处理特殊模式，最后对正常金额封顶。每个分支都能单独保留并检查。

```sh
set -eu
TRANSLATE_BIND=/path/to/exact-reviewed-c-adapter/bind
AUTH_BIND=/path/to/genuine-installed-toolkit/bind
mkdir my-billing
cd my-billing
mkdir source
cat > source/billing.h <<'C'
long unit_rate(long amount, long units);
long settlement(long amount, long units, long mode);
C
cat > source/rate.c <<'C'
#include "billing.h"
long unit_rate(long amount,long units){return amount/units;}
C
cat > source/settle.c <<'C'
#include "billing.h"
long settlement(long amount,long units,long mode){
    long rate=0L;
    rate=mode==0L ? rate : (units!=0L ? unit_rate(amount,units) : 7L);
    if(mode<0L){
        rate=units==0L ? rate : 11L;
    }
    return mode>=0L ? (rate>100L ? 100L : rate) : (units==0L ? rate : 3L);
}
C
python3 - <<'PY'
import hashlib, json, pathlib
p=pathlib.Path("source")
files={n:hashlib.sha256((p/n).read_bytes()).hexdigest()
       for n in ("billing.h","rate.c","settle.c")}
(p/"project.json").write_text(json.dumps({
    "schema":"bind-c-structured-switch-project-v1",
    "header":"billing.h","files":files
}), encoding="utf-8")
PY
"$TRANSLATE_BIND" translate-language --from c --to bind \
  --standard bind-0.1 --profile c-lp64-structured-switch-project-v1 \
  --source-dialect c11 --source-abi lp64-signed-char \
  --c-struct-namespace Billing.ConditionalTree --entry settlement \
  --target-package Import.C.BillingTree --target-version 1 \
  --source source/project.json --output original.bind.json
```

预检生成 `original.bind.json` 图及其 `original.bind.json.origin.json` 来源记录。它们不是已通过业务规则的工作区。按照 [图优先 AI 操作指南](../../AI-START.md) 用真实 `AUTH_BIND project plan`、自己编写的业务规则、明确审核的规范哈希、`project start --edit-graph` 建立独立工作区。后续按稳定 DefID、BlockID、NodeID 查询、选择、预览、经 Gate 验证后提交。不要将图 JSON 当成普通源码文件直接手改。

本例实测一项当前图编辑限制：局部变量 `rate > 100L` 比较节点已经存在，但原 V169 普通 `standard-edit-options` 的窄操作只接受直接 i64 参数或常量，不接受该局部引用。它明确返回 `operator_edit_supported:false`；不得强改工具、绕过门禁或假装修改已提交。这个新 C 转换能力的测试仍使用原真实批准的 r1 图，不改规则或 Pin。

从当前已接受图导出（只在你自己的工作区用当前 Pin）：

```sh
"$AUTH_BIND" project snapshot-source --pin pin.json --output current.bind.json
MAP_SHA=$(python3 - <<'PY'
import hashlib,json
with open("original.bind.json.origin.json",encoding="utf-8") as f:
    x=json.load(f)
print(hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest())
PY
)
"$TRANSLATE_BIND" translate-language --from bind --to c \
  --standard bind-0.1 --profile c-lp64-structured-switch-project-v1 \
  --source-dialect c11 --source-abi lp64-signed-char \
  --source current.bind.json --standard-base-source original.bind.json \
  --identity-map original.bind.json.origin.json --expect-map-sha256 "$MAP_SHA" \
  --output reversed
```

反向生成是从当前图推导的新 C 源码，不覆盖原 C 输入。只接受来源记录对应的结构和类型。

## 真实验证

本次仅对实际接受的 r1 进行以下验证；前一次窄图编辑尝试的拒绝保留，不将其标成成功，也不进行新的提交。

- 11 条独立业务 Gate 规则全部通过，普通图真实建立 r1；后续原图、独立规则、Pin 和工作区未改变。
- 118 个独立 C 定义域输入，每个分别经过 Bind 源和独立 checked IR，236 个实际结果全一致。
- 原始 C 与由 r1 图自然反向生成的 C 均经过 GCC/UBSan，每份 118 个结果，共 236 个实际输出一致；没有 UBSan 诊断。
- 真实完整执行事件中，58 个输入选择 `unit_rate` 调用，60 个不选择该调用；全部实际分支序列与独立预测一致。其中 mode=0 时，`LONG_MIN / -1` 不会被执行。真正选中 `LONG_MIN / -1` 属 C 未定义行为，只在 Bind 源/IR 中核验两次 E_OVERFLOW，未交给 C 运行。
- 原 V136 结构化例子及 V172 条件返回例子的完整图和来源记录逐字节不变。7 个额外 GCC 有效但超出本次范围的 C 来源均拒绝；原图反向 C 的独立实际 Clang AST 重导入与当前图 canonical 字节一致。

## 工具与源码边界

适配器的四个 Bind 自己的源码文件以 `source-overlay/` 为相对于原工具根目录的路径；公开的直接前驱为 Git `63f65a20fd6628565c36c6f118768e1e6154996b`：

- [structured_switch.py](../bind-v172-c-lazy-conditional-return/source-overlay/bind-c-structured-control-project-v136/structured_switch.py)
- [c_structured_switch_cli.py](../bind-v172-c-lazy-conditional-return/source-overlay/bind-public-cli-release-v169-next/c_structured_switch_cli.py)
- [standard_language_translation.py](../bind-v172-c-lazy-conditional-return/source-overlay/bind-public-cli-release-v169-next/standard_language_translation.py)
- [language_translation.py](../bind-v172-c-lazy-conditional-return/source-overlay/bind-public-cli-release-v169-next/language_translation.py)

本次实际 C 翻译候选是精确脱离安装的完整 521 文件只读来源范围（10,372,988 字节，完整文件描述表 canonical SHA-256 `53b99099900ac0265a95330ea6d4cd68950a918aa617426f1c38cc3cb2fddd6a`），使用原核心字节，不具有安装清单、生产权限或工作区权力；普通图的实际权威仍是真正已安装的原 V169。公开普通图学习 projector 尚未独立验证完整 C 转换闭包。仅下载四个文件不能宣称已完成安装；若没有匹配的已验证转换工具，此页供源码审阅，等待可独立复现的转换工具或正式发布。

此处所述运行是 C 原始/生成源经 GCC/UBSan 和 Bind 源/独立 IR 的有限对照；不是通用 C/C++、任意条件表达式、直接 Bind 原生机器码、内核编译或语言成熟度的证明。
