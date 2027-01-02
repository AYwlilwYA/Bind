# 二分机器 dispatcher：独立真实 native 后端候选（不默认启用）

本研究是上一版 [独立 dispatcher 机器原型](../bind-native-dispatch-performance-research/README.zh-CN.md) 的真实后端试验。原正式编译器、默认入口、旧已接受工程、原冻结 region 审计均未修改。新 bounded-typed-v33-two-bank-dispatch-tree-research-v1 只是独立源码候选，不代表已发布安装套件、跨 Pin/Store 兼容或完整语言成熟度。

## 复建边界

以原已核验的 V88 typed 后端源码为基准。必须先核对 SOURCE-MAP.json 的精确旧 SHA；原编译器、运行时、Core 和真实构建收据照旧。本目录不分发私有 ELF、checked IR、接受记录、批准或 Pin。原始精确 V88 源文件和基准说明见公开 native-branch-encoding-research。另建独立源码目录保留旧版完整依赖树：

1. 严格 patch --fuzz=0 -p1 应用 dispatch-engine-tested.patch。
2. 将 native_dispatch_tree.py 放到 bind-v37-restored-large-typed-native/component/native_dispatch_tree.py。
3. 对精确两文件核对 SOURCE-MAP.json 内 tested 新 SHA，另保留旧引擎。真实测试版完整新 profile 及明确源码依赖 pin 会进入机器对象缓存身份，不复用旧引擎 cache，不修改旧 Pin。

真实仓储输入来自 [公开 27 函数仓储例子](../bind-v166-locked-expression-and-compile/LOCKED-EXPRESSION.zh-CN.md)。此次测试的11个 .bind 输入原文件都与该公开目录逐字相等。按原例 plan/start 14条独立规则，按 make_request.py edit 查询稳定减法节点并换为等价 remaining 调用，再通过原 preview/commit 接受新的 r2。原独立规则和其他图节点不变。两个后端使用该同一 r2 的规范 transport 输入、同一真实原 Core 和独立 check-ir；本目录不复制旧工程或 IR。

原 V88 已支持明确输入（新目录，绝不覆盖旧结果）：

    python3 -B -E -s "$OLD_ENGINE" --release-root "$ORIGINAL_RELEASE" \
      --typed-delta "$ORIGINAL_TYPED" --fresh-runtime-build "$ACTUAL_VERIFIED_RUNTIME" \
      --source "$R2_TRANSPORT" --source "$BAD_SOURCE" --output "$NEW_OLD_RESULT"
    python3 -B -E -s "$INDEPENDENT_CANDIDATE_ENGINE" --release-root "$ORIGINAL_RELEASE" \
      --typed-delta "$ORIGINAL_TYPED" --fresh-runtime-build "$ACTUAL_VERIFIED_RUNTIME" \
      --source "$R2_TRANSPORT" --source "$BAD_SOURCE" --output "$NEW_CANDIDATE_RESULT"

原真实环境还需要可复建、逐项核验的18个原 runtime 构建输入。本目录不伪造这些输入的 hash、收据或批准。若原实际 guard 拒绝便停止；此候选没有注册为普通生产编译入口。

## 实际完整链接和独立审计

同一实际r2（27函数）两引擎均真实独立翻译、全IR重载检查、3个分区机器对象生成、真实链接、全原机器区/数据/动态重定位审计通过。原/新每个 ET_REL 分区完整字节一致。只有 dispatcher 改变。新 linked ELF 的实际 dispatcher 通过原模板实际 link 位移验证，并由独立新机器指令解析器验证每个真实 linked relocation 目标，再验证完整uint64输入域、所有合法函数索引和原invalid。原每个函数的冻结原机器对照始终执行。

dispatcher 的机器大小改变后，27个已链接region的相对位移变动，所以原始 linked-region SHA 不等。第一次错误要求全部 raw SHA 等于原的外层断言失败，该HOLD保留；不能把相对位移差简单忽略。独立重新翻译/检查/生成两份原模板，再针对每边 **1,421个** 真正链接 relocation 逐一核验：

- 相同机器区长度、互不重叠合法字段、4B宽度、signed disp 范围；
- 实际源地址、目标真实符号与地址、周围 E8/8B35 原编码；
- 仅恢复原模板预设的{-4,0}精确占位，未授权位置绝不归一。

27个完整实际机器区归一后均与原/新冻结模板相同；原冻结 immediate SHA、gate顺序、直接引用边、完整机器区大小均一致。双向跨引擎 linked ELF、两边各自真实dispatcher opcode/relocation位移篡改均E_LINK。坏源均E_LINK无产物。

## 真正原生语言运行与不利结果

原/候选两份真实native ELF，原14条独立业务规则结果完全一致。进一步5对完整执行（每对28真实完整native invocation，总140次），每次全native receipt都匹配原真实独立期望，无解释器回退。坏类型、缺port、坏入口和燃料耗尽4个控制，原新错误输出也逐字同。

| 全部14次实际程序调用 | 原 | 新 |
| --- | ---: | ---: |
| 中位合计墙时（含进程启动） | 267.04ms | 279.33ms |
| 5对配对中位变化 | — | **+13.20%（变慢）** |

配对实际合计：306.46→440.51ms，267.04→254.18ms，277.37→279.33ms，241.66→273.57ms，259.13→293.58ms。隔离115函数dispatcher曾表现出明显改善，但这次真正27函数语言程序没有证明整体收益。不能把隔离速度用于宣传语言整体速度，暂不默认采用。

## 独立JSON键修正（未重新完整链接）

真实linked proof最初使用Python数字作为valid_steps对象键，使第一次JSON序列化与parse后序列化的字节顺序不稳定。已保留这次外层审计失败，后续结构化等价和机器证明未受影响。

canonical-proof-key-fix.patch 是单独新源码阶段，将键明确文本化、更新对应固定源码pin，不改变机器编码。已用原真实r2 checked IR、原已链接候选ELF的实际机器和真实relocation再验证整uint64域：新证明canonical roundtrip逐字一致且与旧语义对象相同，新机器仍与实际原候选逐字同。但是该后续源码没有重新完整链接、运行语言规则或正式验收，不可用旧候选执行记录冒充新源完整通过。源码闭包及两阶段严格补丁均独立精确重建核对，实际新引擎完整验证仍待后续。
