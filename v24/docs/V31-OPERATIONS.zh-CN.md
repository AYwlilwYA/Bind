# V31 语言操作：多种返回结果、精确读取和真实因果

[从零开始](START-HERE.zh-CN.md) · [已有稳定节点练习](NODE-WORKSPACE.zh-CN.md) · [V30 实际操作](V30-OPERATIONS.zh-CN.md)

以下以已验证完整 V31 Linux x86-64 / WSL kit 为例。GitHub 仍是源码预览，不带所有精确运行时。已有项目的原 profile、版本 pin 和独立业务批准不会因安装 V31 被自动修改。

## 1. 先运行第一个程序

~~~sh
B=./bind-public-cli-release-v31-next/bind
$B new-project --template hello --directory ./my-hello
$B run --source ./my-hello/main.bind.json
~~~

核心返回 hello bind。想编辑可创建新 add 工作区，显式接受有限练习规则，再打开本地图形工作台：

~~~sh
$B new-project --template add --describe --edit-profile node-edit-v1
$B new-project --template add --directory ./my-add --demo-policy add-three-cases-v1 --edit-profile node-edit-v1
python3 bind-public-cli-release-v31-next/studio.py --workspace ./my-add/workspace.json --allow-run --allow-commit
~~~

旧 UI/CLI 练习的稳定 ID、真正门禁和 CAS 原有语义仍保留。三案例只是练习，不能冒充所有输入或真实业务批准。

## 2. 函数的不同结果有不同类型

比如库存申请不应该拿一个字符串说“成功/失败”再猜 payload 是什么。现在可定义：
- Invalid：非法数量 i64；
- Missing：缺少商品编号 text；
- Insufficient：商品编号、请求数量、实际库存组成的 record；
- Reserved：商品编号和剩余数量。

新 `exits` 表是唯一返回事实，至少两种出口。不再额外重复 returns 类型；普通单结果函数仍使用 returns。正常 call 返回由这张表自动派生的有限 Sum，现有 match 必须包含所有真实出口，并获得相应准确 payload 类型。若新增 Backorder 而旧调用者不处理，即使它尚未执行，也会 E_MATCH 提醒；错误字段、错误 payload 或弱 Any 不会凭编译器“猜”成正确。旧式 reason 数组与统一 payload 的 legacy 返回仍保持旧语义。

实际运行：

~~~sh
$B run --source bind-v31-typed-exits-source/fixtures/decide.json --language-profile pure-typed-exits-v33 --args '{"stock":{"A":5,"B":2},"sku":"A","qty":3}'
$B compile --source bind-v31-typed-exits-source/fixtures/batch.json --language-profile pure-typed-exits-v33 --output ./inventory.elf
./inventory.elf --args '{"stock":{"A":5,"B":2},"requests":[{"sku":"A","qty":3},{"sku":"A","qty":3},{"sku":"X","qty":1},{"sku":"B","qty":0}]}'
~~~

第一条返回 Reserved，payload 商品A/剩余2。第二条实际输出四个不同结果 Reserved、Insufficient、Missing、Invalid，最后库存A=2、B=2。新命名 profile 保留 V30 的不可变集合与前面的静态字段/循环；仅普通同步纯值源、匹配的精确 native kit，不扩张旧宿主、异步、SDK、Float或工作区批准权限。旧默认 core 不变。遇到缺 exact kit 或不支持定义应拒绝，不降级。

## 3. 人可以读高级结构的简短文本

~~~sh
$B text view --source bind-v31-typed-exits-source/fixtures/batch.json --definition decide
$B text view --source bind-v31-typed-exits-source/fixtures/batch.json --definition batch
~~~

文本展示出口类型和实际 match，或 break/continue 等控制流。它是程序的投影，不是 Python 程序、另一份权威源或可直接覆盖的文件。新增高级结构视图明确只读；原样 roundtrip 可核对同一 canonical graph，改动后的文本不承诺写回。继续使用原有受支持图形/对象编辑与小提交；不要用任意文本替换绕过类型、稳定版本和独立目标。

## 4. AI 只查一块积木和真正调用关系

V31 新 `graph_index_v34.py`，保留原 V32/V33 独立缓存，不静默升级。首次从真实权威和准确 ProgramPin 构建；随后读取真正稳定 NodeID：
~~~sh
I=./bind-public-cli-release-v31-next/graph_index_v34.py
python3 "$I" build --workspace ./my-add/workspace.json --pin ./my-add/program-pin.json --cache-dir ./my-private-index
python3 "$I" query --cache-dir ./my-private-index --pin ./my-add/program-pin.json --request '{"relation":"node-list","definition_id":"main","max_bytes":4096,"limit":6}'
~~~

选实际返回的 NodeID（不要猜固定编号），将请求换成 `{"relation":"node","node_id":"实际ID","max_bytes":4096}` 或 call；也能查准确 DefID 的 signature、definition。返回真实子树、实际有序参数端口、可选目标签名和准确摘要。若内容超预算只返回 digest/size 明确省略，编辑不可用截断内容。续页同一 exact pin、offset、expected_index_context_sha256。旧无 NodeID 的程序使用实际来源定位与 fingerprint，不虚构 ID。

新版本仍通过原 bind preview/commit，再以新准确 pin 和已建相邻旧 pin 增量构建。旧历史只查询准确历史版本。私有缓存及密钥不能上传；过期、损坏、未知/退休 ID 都明确拒绝。索引不是当前 head、业务批准或运行证明，不可依它直接提交。

真实母编译器118定义、779边局部签名/调用/节点片段与原源完全一致；独立进程原源 anchor 中位178.88ms→75.67ms，仅读取指定已验证内容。新增精确缓存物理容量也增加：约2,891,776B vs 690,641B源；不宣称压缩整个程序或普遍低成本。每轮新版本仍核对整源。

## 5. 区分先后顺序和真正的数据来源

真实例子：函数 one 和 two 都返回7，但 consumer 实际只使用 two 的返回。两个数相等，不证明 one 的值传给了 consumer。新增明确解释运行 v2 记录真实执行位置、子调用上下文、返回到父调用栈、实际参数接收；独立验证依据真实已检查IR操作与事件重放来源身份，不靠数值相同猜关系。真实使用的数据来源可确定，另一个未知；伪造上下文或不完整轨迹会被拒绝或 UNKNOWN。

目前这是受限同步标量普通解释运行的独立明确 profile，不适用任意 scheduler、message、宿主能力、native或数学反事实因果。真实独立业务目标仍不随候选实现而改变；发现新证据也不代表唯一业务意图，多个匹配必须未知。已有选点/修复权限与 Gate/CAS 仍保留。

### 原强目标的因果证据现在可验证

在 V30 的原强目标 repair 命令中明确加 `--flow-profile call-flow-v2`。使用原先独立批准的准确目标，不重新定义它；原 workspace engine、业务批准和版本 pin 不变。新解释观察核心与旧运行引擎逐候选实际核对 canonical checked IR、返回值/错误、逻辑步和独立 trace，缺少实证不猜。

~~~sh
$B node-goal-repair diagnose --workspace ./workspace.json --pin ./pin.json --goal-store ./goal.sqlite --goal-revision 1 --approved-target-sha256 "$APPROVED_TARGET_SHA" --request-file ./authorized-repair.json --evidence-dir ./new-diagnosis --flow-profile call-flow-v2
~~~

真实原强目标在旧默认观察仍 UNKNOWN，显式 v2 证明 freight 实际返回如何被后续 shipping 消费，限定测试唯一候选 N26 gt→ge，通过旧三案例再经显式 commit。阈值116→106，原NodeID、旧程序历史和原目标字节不变；若两种候选都满足，仍 UNKNOWN。独立核验缺证据、截断、伪造、不同引擎IR、不支持 profile 都拒绝或未知。不自动批准新目标，不是对所有输入的完整证明或跨 GoalStore/Project 的原子提交。

## 6. 可视化签名修改：直接在共享函数上改

在普通新 node-edit-v1 工作区，打开当前 call 卡，点击“编辑共享签名”；同一个 add 定义展开。新端口 a1 选择 i64 和显示位置；从实际调用者变量或明确常量、显式派生规则补线，不能默认为未知值。需要替换本体表达式时，从稳定节点面板选实际表达式并确认，无需记 NodeID 或输入哈希。未填槽不产生可提交候选，错派生通过静态类型也会被真实独立业务用例拒绝。

实际普通 add 练习由 fresh new-project 产生，24 次本机 HTTP 真实操作（实际浏览器 JS 跑在最小 DOM harness，不是界面绘制验收），错误减法 E_VALIDATOR，正确派生1处真实调用迁移、3规则通过、rev2、值5，独立批准未变。更复杂的已验证5调用例同样通过。旧稳定签名命令与历史只读语义保留，锁定/未知动态调用无法凭猜测重构。

## 7. C++ 的 Bool、局部变量和循环

原闭合 `cpp-gcc14-closed` 保留，新的明确 profile `cpp-gcc14-control` 准入受限的实际 Bool 端口/返回、已初始化标量局部、顺序赋值和 GCC 验证的前测循环。仍无任意 break/continue/early-return、指针、类、全ABI或未知副作用的通用翻译。先由实际 GCC 解析符号和局部声明，生成真实图与 identity map：

~~~sh
$B translate-language --from cpp --to bind --profile cpp-gcc14-control --cpp-namespace policy --cpp-entry-symbol _ZN6policy5countEi --source bind-cpp-control-v34/examples/policy.cpp --output ./policy.bind.json
$B check --source ./policy.bind.json
~~~

使用实际 PortID；Bool 只能真实 true/false，i32 输入按 type/bits_hex；不猜 p0 或把 1 当 Bool。对支持的已编辑同源图，可以反向投影：
~~~sh
$B translate-language --from bind --to cpp --profile cpp-gcc14-control --source edited.json --cpp-base-source policy.bind.json --identity-map policy.bind.json.map.json --output ./policy.cpp
~~~
真实重新GCC导入 canonical图和独立IR完全相同才发布。生成的C++使用G++14.2 `-std=c++20 -O0 -fsanitize=undefined -fno-sanitize-recover=all`，否则不能宣称与检查溢出规则相同。实际count(5)步长1→2旧10新6、Bool端口拒数值1，生成C++和Bind同值。当前不广义恢复泛型实现、终止/资源预算或任意源/ABI。

## 8. 标准库新增的真实应用能力

- Bind.Time.UTC@1：纯UTC公历解析/格式化/Unix秒互转。年份0001–9999，严格UTC秒级格式，非法日期明确 Error；没有时区/DST/闰秒，不自行读取现实钟表。
- Bind.Args@1：普通应用接收已经分好词的文本列表，根据明确 Flag / Integer / Text / Enum 声明完成类型、默认/必填和范围检查。重复、未知、漏值或非法值都有结构化错误；不从路径标签打开文件/授予宿主或偷偷读环境。

实际 UTC 秒 -1→1969-12-31 23:59:59，2023-02-29返回Field(day,29)，2024闰日通过。实际应用数据4,7,9与LIMIT2、CSV参数返回2行CSV；未知选项是 ArgsError.UnknownOption。这不是只声明接口；纯普通Bind本体和精确本地包锁实测。

## 9. 大软件原生能力：真实母编译器验证但仍有边界

独立新的 bounded-pure-two-bank-v1 编译实验实际运行115/117可达函数、2万余真实IR指令的自有母编译器普通纯值源，旧1MiB/64函数原生profile保持拒绝；新双bank有严格128函数、32768总ops、4MiB IR限制，每分区≤32函数/4096ops/1MiB。唯一完整已检查IR，实际跨区直接机器调用，最终ELF重新审计。115定义七partition，真实原native/VM业务诊断一致；117维护版97区域复用，故障引用E_LINK，129明确拒绝。仍限普通schema1纯直接、无host/constraint/atomic/scheduler、没有通用大规模schema5、跨进程代码缓存或成熟语言保证。

这不是把旧保护改小，也不是完成所有语言目标、一般大型软件支持或完整自举。大型长期维护、C/Linux/Android全面兼容、通用业务推导等仍需继续。参看 [按原14项核对的目标地图](GOAL-MAP-V31.zh-CN.md)。

## 已知兼容回归（V31 尚未修复）

新可选 pure-typed-exits-v33 对已有标准库 Bind.Std@9 的泛型 map.diff 真实拒绝 E_IR（Sum/Map/泛型见证合流无法证明），而原默认核心在同样两个 Map 输入返回 Modified、Added。不能宣称新 profile 完全兼容旧标准库；旧默认保留其准确原行为。没有为了通过而放宽独立检查或暗中 fallback。公开小型重现见 [V31 测试](../v31-tests/README.md)。
