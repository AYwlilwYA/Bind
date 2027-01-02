# Bind.Text.Literal@1 — Unicode 文字的原样替换（可选纯库源码）

例如，一个订单标签原本写作 `订单#待审🙂/待审`，想把其中的“待审”都换为“已复核”，结果是 `订单#已复核🙂/已复核`，替换 2 次。无需正则表达式，也不会把一个中文或 emoji 拆成几段 UTF-8 字节。它按 **Unicode 标量** 精确寻找一段字面文字，不把匹配字符解释成代码或模板。

原 Bind.Std@9 已有按标量的 text.length/text.slice、find_from/split；Bind.Unicode.Scalar@1 已有 scan/decode/count/slice/encode；Bind.Regex@2 的待匹配文本仅支持 ASCII。本库填补 Unicode 文本的有界字面替换，完全组合现有 Core len/slice/concat/比较/分支/循环等图节点。没有新 Core 指令、host/provider、权限或 profile，也不改变任何既有库的字节和版本锁。*本批是经过实际验证的可选库源码，不表示已收录进 V186 默认标准库目录。*

## 一、直接执行

先准备已经安装的真实 Bind 可执行文件（用完整路径，避免 Bash 的 bind 内建命令冲突）。下载本目录源码到普通工作目录。把 BIND 换成实际可执行路径，LIB 换成这里的 library/ 目录，WORK 换成新的、安装目录之外的练习目录：

```bash
mkdir "$WORK"
"$BIND" package-lock --package "$LIB/Bind.Text.Literal@1.json" \
  --package-entry replace_all --library-dir "$LIB" --output "$WORK/literal.lock.json"
"$BIND" run --package "$LIB/Bind.Text.Literal@1.json" \
  --package-entry replace_all --library-dir "$LIB" --library-lock "$WORK/literal.lock.json" \
  --language-profile pure-typed-exits-v37 \
  --args '{"text":"订单#待审🙂/待审","needle":"待审","replacement":"已复核","max_matches":10,"max_output_scalars":100}'
```

结果中的 core.value：

```json
{"case":"Ok","value":{"count":2,"text":"订单#已复核🙂/已复核"}}
```

`replacement=""` 删除匹配片段；`max_matches=0` 仅允许没有匹配的输入（否则返回 MatchLimit）；`max_output_scalars=0` 允许输出为空。若 needle 为空则返回 Error，不定义任何插入行为。

## 二、函数与边界

`replace_all(text:text, needle:text, replacement:text, max_matches:i64, max_output_scalars:i64)`

返回值是一种显式二选一：

- Ok {text:text,count:i64}：完整输出及替换次数。
- Error {kind:text,at:i64,actual:i64,limit:i64}：错误详情，不包含部分输出。

输入限制：text 最多 1024 标量，needle 1..128 标量，replacement 0..1024 标量。用户指定 max_matches 范围 0..1024，max_output_scalars 范围 0..4096（4096 个标量至多 16384 个 UTF-8 字节）。这些是库的业务容量，不是所有 Core 输入的通用传输容量。原 Core 的输入类型、合法 text、budget 等检查保持不变；非法参数类型与执行预算耗尽仍是 Core 失败 E_TYPE/E_BUDGET，不伪装成库 Result。

搜索按输入原顺序，不重叠，不再搜索替换结果。发现匹配后，按原输入标量位置检查下一次匹配数和即将构造的精确输出长度；全部符合才构造。最后也检查原输入剩余尾部，避免尾部超限。拒绝顺序明确：

| kind | at | actual / limit |
|---|---|---|
| TextLimit / NeedleLimit / ReplacementLimit | -1 | 输入实际标量长度 / 相应上限 |
| EmptyNeedle | -1 | 0 / 1 |
| InvalidMatchLimit / InvalidOutputLimit | -1 | 传入数值 / 被违反的下界0或上界 |
| MatchLimit | 当前匹配起始 | 首个超限的完整匹配数 / max_matches |
| OutputLimit | 当前匹配起始，或尾部结束位置（原 text 长度） | 将要构造的精确标量长度 / max_output_scalars |

先按 TextLimit → NeedleLimit → ReplacementLimit → EmptyNeedle → InvalidMatchLimit → InvalidOutputLimit 顺序检查输入；随后在每次匹配先查 MatchLimit 再查 OutputLimit，最后查尾部容量。不会静默截断、返回已有部分输出或自动提升上限。

**标量不等于屏幕字符或字素簇**。例如 `é` 是 e + combining acute 两个标量，`é` 是一个标量；本库不进行 Unicode 规范化，也不将两者视为相同。👩‍💻 包含多个标量，替换其中的 👩 只替换匹配的标量；不保证保持整个视觉字素。不做大小写折叠、全文搜索、Unicode 正则或语义脱敏。所有比较都是字面匹配，`.*`、反斜线、`$0`等本来是什么文字就是什么文字。

## 三、真正的工程：标签规则索引 + 文字替换

examples/ 是由三个可读模块组成的小型合成订单标签处理工程。业务规则的替换字典先使用既有 Bind.Data.Index@1 安全构建唯一键索引，然后按请求的 marker 查找替换文字，最后调用这个新库。重复规则或找不到规则均明确报错；没有匹配时不偷偷更改文字。你可以先看 app.bind，程序图中调用其他模块的节点与调用端口由原工具绑定。

本地依赖目录必须包含本目录新库的原文件，以及真实现有 Bind.Data.Index@1 原文件（不是重写的版本）。example 中 library.lock.json 记录两个确切依赖的 canonical hash。已实际验证：同名同版本但篡改一处 library graph 的文件会被原工具拒绝。不要为了消除哈希错误而修改锁；若要升级库，由开发者重新审查确切源和独立规则。

以下仅适用于已经有真实本机构建 attestation 的 source-local 工作流（如 V186 的受支持本机构建），不冒充官方安装的 Core attest 或增加宿主权限。BIND 是上述可执行文件；ATT、AT_SHA 是真实本机构建的 attestation 文件和实际哈希；EXAMPLES 为本目录 examples/；新 ROOT 在安装目录之外。实际 V186 tool 中，原 Bind.Data.Index@1 可取自同一发行树中的 `bind-v161-data-index-catalog/library/Bind.Data.Index@1.json`，或 GitHub 对应库源码目录；检查它与示例锁中公开 canonical SHA 一致。

```bash
mkdir "$ROOT" "$ROOT/libraries"
cp "$LIB/Bind.Text.Literal@1.json" "$ROOT/libraries/"
cp "$INDEX_LIBRARY" "$ROOT/libraries/Bind.Data.Index@1.json"
cp "$EXAMPLES/"{modules.bind,app.bind,labels.bind,rules_helper.bind,rules.bind,library.lock.json} "$ROOT/"
"$BIND" project source-local plan --module-manifest "$ROOT/modules.bind" \
  --rules-text "$ROOT/rules.bind" --library-dir "$ROOT/libraries" \
  --library-lock "$ROOT/library.lock.json" --attestation "$ATT" \
  --attestation-sha256 "$AT_SHA" --review "$ROOT/review.json" \
  --directory "$ROOT/project" > "$ROOT/plan.json"
```

阅读 review.json 和独立 rules.bind。下面的 `--accept-reviewed-rules` 只适用于明确接受这份合成练习规则的读者，不是任何真实生产订单批准。确认后：

```bash
H="$(sha256sum "$ROOT/review.json" | cut -d' ' -f1)"
"$BIND" project source-local start --module-review --review "$ROOT/review.json" \
  --review-sha256 "$H" --accept-reviewed-rules --directory "$ROOT/project"
printf '%s\n' '{"rows":[{"key":"待审","value":"已复核"}],"label":"订单#待审🙂/待审","marker":"待审","max_matches":10,"max_output_scalars":100}' > "$ROOT/args.json"
"$BIND" project source-local run --locator "$ROOT/project/locator.json" \
  --local-pin "$ROOT/project/pin.json" --args-file "$ROOT/args.json"
```

像正常 Bind 工程一样，后续程序体操作的是图中的定义和节点，并用当前 Pin 约束修改。不要直接改 program.sqlite 或把 JSON 文本当普通文件式源码。

## 四、验证与源文件

library/Bind.Text.Literal@1.json 是可实际执行的原 Bind 图源码。build-library.py 只是能重建相同源码字节的图节点生成器，不是 Python 运行时或第二套解释器。verify-library.py 是独立参考与真实 Core 测试工具；examples/make-rules.py 仅生成独立规则（Python 标准字符串搜索和替换作为参考），examples/verify-project.py 使用已接受的真实项目、原 flow 的独立 checked IR 和每条业务规则复验。

本地实际 V186 验证：标准普通 package-lock/check/run，实际 Core source-check、translate/independent check-ir，direct 72 个边界及随机用例（44 Ok +28 Error，144 次 source/IR 实际运行），另外两个针长边界普通 CLI 运行、错误类型 E_TYPE、低预算 E_BUDGET。三模块两库新合成程序的独立 Gate 26/26（12 Ok +14 Error），26 次保存 Pin 实际 run 和26次独立 IR run 的值、tick完全一致，项目文件 SHA 不变。匹配上限、输出上限、UTF-8 标量索引等已覆盖所述范围，未声称所有输入数学证明、grapheme 支持、完整 Unicode 处理、性能与其他语言对等，未测试原生编译或提供任何生产批准。
