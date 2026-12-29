# AI 开发入口：不需要先遍历编译器源码

**先查实际注册语言能力：** [机器可查询语言字典（V26 语言 + V27 纯值原生 profile）](reference/README.zh-CN.md)。源预览可直接查询字典；V28 新能力先读 [机器可读补充](reference/updates-v28.json)，V29 新增能力见 [机器可读补充](reference/updates-v29.json) 和 [实际操作](V29-OPERATIONS.zh-CN.md)；V30 新增能力见 [机器可读补充](reference/updates-v30.json) 和 [实际操作](V30-OPERATIONS.zh-CN.md)；V31 新增明确能力见 [机器可读补充](reference/updates-v31.json) 和 [实际操作](V31-OPERATIONS.zh-CN.md)；完整运行自检需对应精确发布 kit。

[新手从零开始](START-HERE.zh-CN.md) · [语言指南](LANGUAGE-GUIDE.zh-CN.md) · [操作手册](OPERATIONS.zh-CN.md) · [AI指南](AI-GUIDE.md) · [示例](examples/)

## 一、先读这些说明
1. START-HERE.zh-CN.md：新用户、实际安装和操作。
2. LANGUAGE-GUIDE.zh-CN.md：底层积木、类型、函数、语义与版本。
3. OPERATIONS.zh-CN.md：按任务找命令，错误码及具体使用。
4. reference/capabilities.json（按实际安装版本匹配 profile）：准确机器可读能力，按显式后端 profile 使用；未列入状态不得猜。
5. GOAL-STATUS.md 与 RELEASE-Vxx.md：阶段进展与实际支持限制。LANGUAGE-GOALS.md 是独立原目标，不得为了方便实现而改它。
6. 当前公共入口 bind --help 和具体命令 --help 是参数的实际描述，版本不一致时，以真实入口为准。
不要从历史 README 的 V10/V12、旧候选目录或示意伪语法推断当前功能；先确认用户安装/目标版本。

## 二、程序是一个共享对象
普通 JSON schema1 的真实样例在 examples/*.bind.json。定义字典键为真实定义标识，params 为端口，returns 为返回类型，body 为执行对象序列，entry 为入口。较新模块/版本化库、注释和约束由实际检查器与公共同一权威提供。不要把 JSON 文字顺序、显示序号、机器 ABI 或执行顺序混为一谈：调用 args 是按实际顺序排列的端口-表达式边。
不可变源文件读视图用 --source；需要真实历史、独立目标和事务小提交的操作用 --workspace。源文件模式并非授权覆盖或发布。

## 三、按需取精确上下文
例如从完整安装根目录设置 B=./bind-public-cli-release-v26-next/bind，D=当前说明目录。
~~~sh
$B query --source "$D/examples/add.bind.json" --request '{"relation":"contains"}'
$B read --source "$D/examples/add.bind.json" --id add
$B query --source "$D/examples/add.bind.json" --request '{"relation":"incoming","select":"add"}'
$B query --source "$D/examples/add.bind.json" --request '{"relation":"outgoing","select":"add"}'
$B query --source "$D/examples/add.bind.json" --request '{"relation":"flow","detail":"overview"}'
~~~

工作区改成 --workspace path。先保存 actual response 中的 program 对象为 pin.json；后续在相应命令提供 --pin pin.json 固定一次读取的权威版本。复杂数据按功能提取而非读取全部代码；关系图分页需要精确图 SHA。只展开待修改定义、其输入输出、受影响调用点、原政策及实际测试。不要用付出 token 换取无关上下文。

### V28 稳定身份与有限上下文
[实际稳定节点操作说明](NODE-WORKSPACE.zh-CN.md)给出创建流程、node-list/node 查询、精确 pin、预算、编辑请求和提交边界。只在新 node-edit-v1 工作区使用稳定 NodeID/BlockID；旧工作区仍按原 profile。不要把文本、数组下标或图形坐标当成永久节点身份。

对于未知语言能力，先查机器字典的明确版本，再看 [V28 新能力及已知限制](P0-LANGUAGE-PROGRESS.zh-CN.md) 与实际公共命令帮助；不要先扫描编译器或假装旧 V26 字典已自动覆盖 V28。

## 四、实际开发顺序
1. **理解意图**：先把用户的独立业务目标、旧批准规则和本次要改的范围确认清楚。
2. **读取**：实际 query/read、类型规则与调用边，定位稳定 DefID/PortID 和实际版本。
3. **构造**：按现有语言积木表达，不猜新增字段、动态调用和未知业务值。保留旧求值顺序。
4. **检查**：实际 check 及独立 checked IR（如果该profile支持），必要时实际 run、有限输入探索和目标对齐。
5. **预览**：实际 preview，检查变化、依赖、批准影响。
6. **小提交**：仅当用户授权且原真实 Gate 通过，使用实际返回 preview token 提交。失败不发布；旧 pin 被其他代理修改时重新读新 head，明确迁移并复验。
7. **验证**：重新读取新版本，实际运行，记录仍未知的情况，更新独立目标地图。不得将仅通过编译冒称业务正确。
修改函数签名使用 signature draft/preview/commit，阅读调用表及显式槽。新派生参数在安全直接调用上可由旧 PortID 的明确纯表达式统一推导。未知动态引用仍阻止候选，原规则仍检验，不猜默认业务值。

## 五、跨语言
不要把外部文本直接当权威。原语言成熟AST和语义工具→明确映射→新Bind对象；原source/map/notes及hash保留。目标代码由普通Bind的checked对象/IR派生，绝无第二权威。C/JS目标不支持的语义（特别是外部效果、业务约束、动态值）必须明确拒绝。不任意添加授权/替换core。若公共源码预览缺少历史精确kit，报告具体缺失，不伪造通过。

## 六、开发 Bind 编译器本身的入口
先看代码目录说明和能力索引。编译器的常规工作路径：普通源对象→front end（类型、稳定调用判定）→checked IR/独立load Gate→VM 或机器码生成与链接；公共 bind CLI、Project store、Studio、库/外语桥集中在真实入口。读 exact source manifest、测试和当前profile，别从历史同名文件误读现实现。
新增语言规则要给源码及独立IR正负验证，并保留旧合法程序。新增普通库尽量用旧积木，避免新特殊语法。修改CLI后Studio精确CLI pin要同步更新并实际HTTP复测；不能放松校验。遇到权限或缺组件，应明确边界，不能绕过。

## 可直接查机器说明
在文档目录运行 python3 reference/reference.py primitive add 或 python3 reference/reference.py search 加法，输出真实签名，不需读源码。可查 type sum、library Bind.Std@9 map.lookup、profile invariant_native_v27。V27纯值原生为明确精确候选，不是V26默认。

实际限定局部context例：
~~~sh
$B query --source "$D/examples/add.bind.json" --request '{"relation":"context","select":"add","max_bytes":4096,"limit":12,"code_bytes":600}'
~~~
返回不到4096字节，带函数卡与真实调用关系、source/coverage/context digest；后续分页带原source hash、context hash和offset。91定义的实际较大 bundle 150KB context测试还发现variant遍历缺口，明确返回unknown而非假装没有调用者。当实际工作区为 V28 node-edit-v1 时，使用 node-list/node 获取已存储的稳定 NodeID，而不是猜测相对 path；旧 profile 仍不具备该语义。
