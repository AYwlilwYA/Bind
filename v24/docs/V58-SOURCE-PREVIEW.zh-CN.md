# Bind 0.1 / V58 原创源码预览

V58 是已实际验证的工具链实现更新，语言仍为冻结的 Bind 0.1，不是另一门语言。此 GitHub 增量保留 V57 已公开代码、原许可证与全部 Git 历史；不发布完整安装包、第三方编译器归档、历史运行时二进制或私人测试证据。公开源码与完整历史安装版仍是两件事；本版首次同时提供从公开源代码真实构建的纯值入门子集。

## 零基础，先做真实图形练习

实测 Debian Linux x86-64；WSL 须满足相同工具链条件、尚未独立验证。从本仓库执行一次：

~~~sh
python3 v24/install-pure-starter-v58.py "$HOME/bind-source-starter"
B="$HOME/bind-source-starter/bind-public-cli-release-v24-next/bind"
~~~

[从零安装、运行 Hello/Add/Graph 的中文详细说明](PURE-SOURCE-STARTER-V58.zh-CN.md)。真实公开源码重建的核心 SHA-256 与历史原 pin 完全相同。入门子集只含原普通纯值解释和图形工作区，不含原生 SDK、历史全部核心、外部语言层；不关闭任何校验。也可使用完整 V58 安装版的实际 bind-public-cli-release-v58-next/bind。先阅读四条独立演示规则，再明确接受练习项目：

~~~sh
"$B" new-project --standard bind-0.1 --template graph --describe
"$B" new-project --standard bind-0.1 --template graph --directory ./graph-practice --demo-policy graph-four-cases-v1
cd graph-practice
python3 "$(dirname "$B")/studio.py" --workspace workspace.json
~~~

在自己的浏览器打开终端给出的 127.0.0.1 地址。中文结构卡能显示真实函数/块/语句，展开原共享 add、查看三处调用，明确补新参数、复制、移动、调整显示顺序。默认只静态预览，不写程序。如果希望在这个当前纯普通图项目中真实小提交，停止旧工作台，明确加入 --allow-graph-commit；完成静态候选后先点复核，再明确确认。原 CLI 才运行真实独立业务门禁与版本检查；错误或过期修改不更新原接受版本。不会替用户修改批准或授予主机能力。详见 [零基础图形课程](GRAPH-LESSON.zh-CN.md)。已有 hello/add 入口继续保持。

## V58 完整版新增实际能力

- 大项目 AOT 不重复同次已独立校验的传输。真实母编译器 131 声明、128 可达函数，在三对暖缓存实测中总时间中位 20.942→18.585 秒（降低11.3%），实际机器码逐字节一致。单函数实际修改时复用115/128区域、重编13；不保证所有项目同比例，不省原业务与独立IR/native验证。
- 原创普通 Bind.Regex@1 纯 Bind 有界 ASCII 正则查找/全匹配，实现限定字面、点、字符类/区间、简单量词与锚点。271个实际用例 VM/IR/native 一致；不支持复杂断言、捕获、替换、Unicode，不宣称物理内存复杂度。
- 多入口程序的精准历史和局部上下文：原 ABI、批准案例、各入口 IR/transport 哈希核实；显示重排实际10入口 IR 同，普通局部增删/移动报告真实变化。认证暖查询不全扫原源码，但小图认证字节可能比源大。
- 多入口独立目标和有界修复：原20批准 Gate 的相同返回值可能不满足真实分支目标；在已给的三种候选中唯一草案满足22独立目标，未提交。未观察边界仍 UNKNOWN；不是全域证明。

这些完整 kit 实测功能并非纯值入门子集所有功能。

## V57 完整版原有实际能力

- 已接受的精确工作区可使用以下三种同一只读能力卡入口。它标明已支持、需明确输入/授权和未支持的能力，不迁移工程或扩大权限。

~~~sh
"$B" project standard --workspace workspace.json --pin pin.json --capabilities-only
"$B" project doctor --workspace workspace.json --pin pin.json
"$B" project inspect --workspace workspace.json --pin pin.json --capabilities
~~~

这里的 pin.json 必须是当前工作区原工具返回的精确 accepted ProgramPin，不是自行手填；旧版本只读检查按明确历史选项执行。
- C11 LP64 的限定内嵌固定数组、新的 Python 3.12 闭合不可变 Result 与穷尽 match 双向适配。这些是实际受控语义域，而非完整 C/Python。C 需准确 libclang 19、GCC 14 和 pycparser；Python 需实际 3.12。已有真实原 native/IR/外部语言执行分别 40、35 个正常案例，另有错误诊断。外部工具、历史 runtime 和私人测试证据不随仓库发布。
- 实际普通图编辑工作区可使用独立目标向导和自动分支分析；目标批准仍独立，必须验证既有目标证据。移动目标节点位置会导致明确过期，而非暗中同步批准。未覆盖目标仍 UNKNOWN。
- 显式 --multi-entry-editor 选择原独立批准的 2 到 32 个纯标量根。角色多入口工程实测显示排序；普通无角色私有签名和稳定移动实测。所有原入口业务门禁都通过才更新，同一实际原生 ELF 保留各入口 ABI。没有给旧多入口项目或其他工程自动添加编辑、Host 或剪贴板权限。

## 从 V56 保留的实际功能

- 图形练习模板与有界中文源结构卡；已独立实际四例、原生返回 5。
- 当前纯普通 graph 项目可明确开启图形小提交。复制、移动、展示排序三次真实独立业务验证；普通静态签名增删也独立实测。票据一次性、原规则与精确版本不变。真实浏览器引擎未获得，已验证实际 HTTP/DOM，不冒称浏览器绘制验收。
- 独立目标编辑工作台：选择真实类型节点、因果或 Boolean 分支、输入及目标值，保存草案仍需要明确本机授权；不自动批准，来源/歧义证据保留。
- 真实 checked IR 的有限自动分支覆盖和建议输入；未观察到的目标保持 UNKNOWN，不推断用户业务期望或全域不可达。
- 局部认证图移动及端口展示顺序历史；准确区分主动移动与未选中路径变化，索引非第二程序权威。
- 普通 Bind.Url@1 源库支持明确范围的 HTTP(S) 绝对 URL 解析/构造、逻辑 origin；不联网、不隐式解码，不宣称支持所有 IPv6、userinfo 或 IRI。
- TypeScript 5.9.3 官方 AST 判别联合及穷尽分支的限定双向转换。原两个相同载荷形状的不同 Sum 保留标签及稳定身份；需要另行提供准确官方工具依赖及运行时，不复制其发行归档到本仓库。
- 已知的旧锁定库项目历史声明配对修复，仍核对原适配器、独立策略与组件身份，不更改旧快照或批准。

这些都是明确实际实现的范围，不代表支持所有语言/平台特性、完整 Linux 迁移、通用修复或大型软件生产验收。原14目标与冻结底层规则不变。

## 源码核验和可复现纯核心构建

本仓库沿用旧公开源码目录 bind-public-cli-release-v24-next，实际当前原创前端来自精确历史 V58 安装目录。此前 V57 的公开提交在 Git 历史中完整保留；若要复现 V57 版本，请检出 V57 原提交而不是用当前 V58 前端核对旧文件哈希。

在仓库根目录：

~~~sh
python3 v24/verify-v58-source.py
v24/bind-public-cli-release-v24-next/bind --help
v24/bind-public-cli-release-v24-next/bind new-project --standard bind-0.1 --template graph --describe
sh v24/build-standard-pure-v55.sh /path/to/new-build
python3 v24/v55-tests/smoke_pure_core.py /path/to/new-build/build/bind-core
~~~

源核心构建沿用上一公开版已独立复现的 V37 flow-fix loader 源码链（此次没有修改核心）。需要 GCC/G++ 14、GNU make、Linux 开发头、zlib 开发静态库及 Python 3。独立源码构建的二进制可能有自己的 SHA，不替代任何历史精确 pin。帮助和模板描述不创建可写工作区；此版安装器能真实创建普通标准纯值工作区，其他完整 scope、原生及平台适配仍需对应验证安装版/运行时资产和官方工具链。

有维护者提供的精确完整 V58 安装版时，可只读核对本次公开选定的源文件：

~~~sh
python3 v24/verify-v58-source.py --installed-v58 /path/to/Bind-V58
~~~

这不是下载、安装或完整运行 kit 验收。GitHub 仍无完整公开 V58 二进制安装附件。原许可为 MIT + NO CLAUDE License (MITNC-1.0), LicenseRef-MITNC-1.0，原独立第三方许可继续保持；此增量仅原创项目文件和公共说明。
