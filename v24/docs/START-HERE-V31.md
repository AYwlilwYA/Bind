# Bind V31 新手入口
旧V30中文教程依然可用。本安装新CLI是 bind-public-cli-release-v31-next/bind，以下 bin 是该程序路径。

1. 普通同步纯值带多退出类型的实际库存例：

    bin check --source bind-v31-typed-exits-source/fixtures/batch.json --language-profile pure-typed-exits-v33
    bin text view --source bind-v31-typed-exits-source/fixtures/batch.json --definition decide
    bin text view --source bind-v31-typed-exits-source/fixtures/batch.json --definition batch
    bin run --source bind-v31-typed-exits-source/fixtures/batch.json --language-profile pure-typed-exits-v33 --args '{"stock":{"A":5,"B":2},"requests":[{"sku":"A","qty":3},{"sku":"X","qty":1}]}'

原普通call，已有match即可以选择不同结果携带的精确类型。新增case未被处理，检查应明确拒绝。text view仅投影，不执行Python；可无损验证roundtrip，新typed退出/loop/match视图暂不支持直接文本提交。

2. 如果已有新版本的 accepted ProgramPin，graph_index_v34.py build --workspace ... --pin ... --cache-dir private-cache。以后局部 query 必须明确同一个 --pin，选择 relation node/call/node-list/signature/definition；source不重新读取。旧pin对应旧历史，retired与未知ID不是同一个错误，输出预算只能明确省略，不伪造不完整子树。见 bind-v31-local-read/README.md。

3. 要自动对齐真实跨调用因果，见 bind-v35-call-flow/README.md 中显式观察器示例。它依赖真实只读独立目标和确切核心，不会直接提交程序。多个候选满足有限目标也不能猜开发者意图。

4. 人机图形签名新手操作：用你明确选择的 node-edit-v1 workspace 启动 studio.py --workspace ... --allow-commit --allow-run；在当前调用卡点「编辑共享签名」，查看真实所有调用者。添加端口，选择类型和新值，必须补完实际调用方才出现可提交的预览；经过旧业务门禁后发布。网页界面实测HTTP和DOM，不声称桌面或真实浏览器渲染已验证。

5. 实际大型母编译器profile是独立工具：

    python bind-v35-bounded-large-native/component/large_module_build.py --release-root /path/Bind-V31 --source bind-v35-bounded-large-native/fixtures/mother.json --output NEW_AOT_DIRECTORY

它从匹配的可信旧runtime构建新driver、完整独立检查、真实直接native生成。仅范围明确的纯 ordinary schema1，默认编译器未切换。实际批准例与运行命令见 README/fixtures；不要把新规模上限当所有语言能力已经成熟。

6. C++新控制流导入 profile：

    bin translate-language --from cpp --to bind --profile cpp-gcc14-control --cpp-namespace policy --cpp-entry-symbol _ZN6policy5countEi --source policy.cpp --output graph.json

反译选同一profile，传当前图、确切旧base及identity map。新例有bool、局部变量、for及while；保留GCC执行域和校验，不支持全部C++。

7. UTC标准库最小实际例：

    bin run --package bind-v34-stdlib-utc/fixtures/from_unix_seconds.json --package-entry main --library-dir bind-v34-stdlib-utc/library --library-lock bind-v34-stdlib-utc/fixtures/library.lock.json --args '{"seconds":-1}'

结果Ok日期1969-12-31T23:59:59Z；更多四个API及真实CSV工作流见组件 README。

8. 实际应用参数工具：Bind.Args@1。参看 bind-v35-stdlib-args/README.md，同一类型化声明可以解析参数并在真实应用生成 CSV/JSON；现有CLI使用 --args/--args-file 接收已经分词的参数列表。

[从零和实际操作细节](V31-OPERATIONS.zh-CN.md) · [14 项目标地图](GOAL-MAP-V31.zh-CN.md)。
