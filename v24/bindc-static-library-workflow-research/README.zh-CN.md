# 普通 C 库怎么给 Bind 用：可读的 bindc 报价工作流

这是一个完整实际跑通的、范围明确的静态 C 库 SDK 示例。写几行 C 函数接口描述，写普通 Bind 文本程序，先让原工具核验类型、库版本、依赖和外部调用，再由可信宿主显式授权执行。无需手填 graph JSON、lock JSON 或手算库的哈希。

示例的两个报价：普通客户1299分，会员1000分。程序选择适用价格，再判断预算能否支付（含相等边界）。两个普通 C 函数是 select_value 和 signed_lt，Bind 代码决定业务怎样组合它们。非负 i64 分值与 bool 是本例的输入范围；C 函数本身的选择/比较对全部 i64 有定义。不是自动处理真实报价客户数据或财务授权。

- provider.bindc：可读声明，注明 C 符号、真实 C 类型、参数物理顺序及 Bind 稳定端口名。只作为显式兼容元数据，不是新的 Bind 核心语法。
- scalars.h / scalars.c：两个真实普通 C 函数，普通 int64_t、_Bool，无指针参数。实际编译器用 _Generic 检查准确函数指针类型。
- quote.bind：普通 Bind 文本，使用现有 use 明确导入两项库 export。
- bindc.py prepare：复用原 text reader、library_lock.pin、依赖 discover/assemble、原 check/translate/independent check-ir。生成原普通命名库 package、真正库锁及检查后的 IR，记录外部 effect，不编译或执行 C，不授权。
- bindc_sdk.py build：在明确审阅确切摘要之后，才在新目录构建原 SDK 与普通 C adapter。原组件逐项 SHA 验证，库真实符号及 ABI 类型由 C 编译器检查。此时仍无 grant、不执行函数。
- bindc_sdk.py run：绑定实际构建和审阅摘要、单次选 source 或 independent IR，显式 --grant 选择 operation。使用原 HostRegistry 精确注册静态 manifest，全部 import 在执行前复核，未授权默认拒绝。实际普通 C 函数由真实原 ForeignCall resolution 调用，不把 C 效果伪装成纯 Bind 运算。

这是可信本地开发者的静态 SDK 宿主，不是针对任意不可信 C 编译过程的安全沙箱，不是当前封存通用 CLI 可以随意加载新 provider。库锁没有赋予执行权；当前普通项目/生产 Store/Gate/Policy 不会被此例更新。原 bind-c-v1 的内部 manifest transport 和普通 C 函数 ABI 分开，支持本研究 i64/Bool 范围，不是任意指针、完整 u64、struct、动态库、任意 C ABI 或直接 native 全程序支持。

## 独立复核的实际证据

在真实正式 V146 上，prepare 使用原普通文本 parser 和原 library resolver，实际得到：

- app Example.CQuote@1、真实 provider Bind.Research.CScalar@1、两个真实语义 export 引用和一个精确库锁 dcc3bc741ca6d36d235d5cb110184d9eba8cacd57915a25a9f0fea0be531d1b2；
- 原实际 transport 89115b733fd4000a3c89d407db9993ead8da98a18656703823b5a962e9f65cbe，原 check、translate、独立 check-ir 的 IR 0702f093a55681c65bf96189d184a952eebaf79051262e847a6d017343bd283b；三项定义，两项真正外部调用，effect_mask=64，may_pause=true。原库锁证据 grant_source=none_from_library_lock；
- 审阅阶段返回实际 review_only，没有 approve/execute；构建阶段实际 GCC/G++14.2 编译未改动原 SDK 与自有 C、指定 adapter，实际普通 C provider 的两个 T symbol、adapter 的对应两个 PLT32 外部调用核验通过，构建仍无 grant、未运行。修改单独拷贝的 app.bind 一个空格后，以旧摘要构建，实际拒绝且没有输出目录；
- 原 source 22例、独立 checked IR 22例，共44次真实分别显式授权的有限合成程序执行，全部完整价格 i64 / 可负担 bool 与独立预冻结模型一致：13 true、9 false。每次21步、峰2帧，实际观察到两项原 foreign operations 依次调用 select_value、signed_lt。包含价格/预算相等、非会员与会员、零及非负 i64 最大值等有限边界；
- 另外5项真实授权拒绝：source 无 grant、IR 无 grant、只 grant 第一项均由原 registry 拒绝（E_FFI_DENIED）；未知 grant、重复 grant 在进入执行前由外层拒绝，无运行输出目录。没有默认授权。实际本例运行只针对自有合成 provider，公开验证脚本也明确禁止借此重复任意实际外部效果；
- 原 V146 完整9668文件及1137目录（含根）内容和实际身份/ctime 守卫前后相同。这里只公开源码，不公开实际私有回执、review/build、Pin/DB、IR、安装包、生成 adapter 或可执行/对象文件。

## 如何用（已有精确正式 V146 Linux x86-64 套件的开发者）

需要精确 V146 套件、Python3.13、GCC/G++14.2、GNU binutils。源码依赖来自原 SDK：历史公开 commit 7f4ea45be2d64513a74ab4ad91e7726124d2a5d4 的 v24/core-source src/include 72项文件逐件 SHA 与实际 V130 source-build-inputs SDK 一致。原源码路径在 GitHub 的 v24/core-source；本例使用正式套件中 bind-v130-source-build-inputs/core-source 的实际原件，各文件 SHA 由 ORIGINAL-SDK.sha256 验证。源代码访客可以阅读这些公开组件，但没有精确 V146 scope、receipt 和原 core 不能用不相符版本冒称同一结果；本例不是完整公开源码冷构建或下载完整 V146 安装包的入口。后续将此独立工作流加入正式通用项目安装/审查体验仍需另行验证。

将 KIT 指向实际套件根目录、EXAMPLE 指向本源码目录（绝对路径），在 kit 及 repo 外新的空 Bash 工作目录执行。原文件只读，所有输出新建。

    set -eu
    export PYTHONDONTWRITEBYTECODE=1
    python3 -I -S -B "$EXAMPLE/bindc.py" prepare --kit "$KIT" --provider "$EXAMPLE/provider.bindc" --header "$EXAMPLE/scalars.h" --source "$EXAMPLE/scalars.c" --application "$EXAMPLE/quote.bind" --package Example.CQuote --version 1 --entry quote --output quote-review

读取实际输出和 quote-review/review.json。这个阶段没有权限变化。检查真实 C 源、C 签名、provider/operation 和程序后，只有自己明确同意这个源码构建，才以刚才实际返回的 review_sha256 替换 REVIEW_SHA：

    python3 -I -S -B "$EXAMPLE/bindc_sdk.py" build --kit "$KIT" --review quote-review --approved-review-sha256 "$REVIEW_SHA" --output quote-build

检查实际 build 回执、quote-build/build.json，确认仍没有运行/grant 记录。只有自己明确同意本例两项 C 业务调用时才运行。BUILD_SHA 是自己当前实际 build 返回的 build_sha256，不是假定任何旧构建自动获批。示例会员价1000分、预算1100分；用自己的新输入文件名和输出目录：

    printf '%s' '{"standard_price":1299,"member_price":1000,"member":true,"budget":1100}' > args.json
    python3 -I -S -B "$EXAMPLE/bindc_sdk.py" run --kit "$KIT" --build quote-build --approved-review-sha256 "$REVIEW_SHA" --approved-build-sha256 "$BUILD_SHA" --route source --grant select_value --grant signed_lt --args args.json --output quote-result

预期本例返回 price=1000、affordable=true。实际返回还有 effect_mask、已授 operation、真实观测的 foreign_calls 等证据。在一次实际用户任务里只选择一个 route；不要为了比较重复执行可能有外部效果的程序。缺失 grant 会在执行前拒绝。

## 自己复核有限合成矩阵

fixture.py 生成独立数学预期（源未执行被测 C/Bind）。只在自己明确同意重复调用这份确切自有合成示例时运行下列独立测试；portable verify_quote.py 严格固定本例 C 源、descriptor、adapter、原 transport/checked IR 和独立预期哈希，不允许将同名 operation 的其他 C 源用于重复执行。其每次 source/IR 实际各是明确单独的 run 调用。默认没有 repeat 或 grant。测试脚本是从已通过的实际审计矩阵参数化整理，未另行全量运行此公开包装器；实际完整历史 physical 守卫不随便携脚本冒充复验，便携脚本中该字段明确为 false。原 SDK 子命令依然逐项核验各自实际绑定的组件、review/build bytes。

    mkdir model
    cp "$EXAMPLE/fixture.py" model/
    python3 -I -S -B model/fixture.py
    test "$(sha256sum model/expected.json | cut -d' ' -f1)" = d5d68adaf0e97cef6c128ebd7eee3632c7563b17733deb884d03273f1b0b5b2e
    python3 -I -S -B "$EXAMPLE/verify_quote.py" --kit "$KIT" --build quote-build --expected model/expected.json --approved-review-sha256 "$REVIEW_SHA" --approved-build-sha256 "$BUILD_SHA" --grant select_value --grant signed_lt --accept-repeat-synthetic-only --output quote-matrix

每个成功/拒绝都有独立实际日志与 SHA，RESULT.json 只能在全部预期通过后写出。失败停止，不自动重试。文件可能已经在用户自己新目录中生成，不声称业务回滚。示例默认只用于可信本地合成 C 库研究，沿用原许可/冻结 Bind 0.1。
