# Bind 0.1 / V80 原创源码预览
**V66 已有**：可选 `--java-target` 的原受检普通标量 Java JAR 实际消费者166例；本地自家库统一 `project library` 和多入口精确目标影响需经验证相应精简/完整工具链，真实旧权限不自动迁移。 [Java JAR 入门](JAVA-SOURCE-STARTER-V80.zh-CN.md) · [本地自家库](../bind-v89-project-library/README.zh-CN.md)。

V80 是已实际验证的工具链实现更新，语言仍为冻结的 Bind 0.1，不是另一门语言。此 GitHub 增量保留 V79 已公开代码、原许可证与全部 Git 历史；不发布完整安装包、第三方编译器归档、历史运行时二进制或私人测试证据。公开源码与完整历史安装版仍是两件事；本版保留 V59 已有的纯值入门与混合标量原生入口、V60 的包裹计费练习与工具链预检，保留 V61 的普通 C++20 多文件往返入门，V62已加入普通库源安装及实际目录，V63已有项目开发和Studio回归修复，V64已有变量、精确小提交Pin、CSV与普通循环，V65新增私有函数、Python默认参数、统一文件与独立目标工作台；V66增加受检普通 Bind 到实际 Java JAR、自家库本地生命周期与多入口静态影响证据；V67增加已审查C/JDK宿主库、有限本机HTTP和受影响目标复核，V68增加同一受限本机HTTP的真实独立原生程序、已封闭SQLite提供者目录、受影响多入口目标图形工作台；V69增加实际C ABI机器库输出、限单连接本机服务器以及暖认证图导航；V70增加直接AMD64机器库、最多32个顺序本机请求以及显式SQLite内存会话组合；V71新增固定POD结构体ABI、Graph冲突后重新提案和SQLite快照会话。

## 零基础，先做真实图形练习

实测 Debian Linux x86-64；WSL 须满足相同工具链条件、尚未独立验证。从本仓库执行一次：

~~~sh
python3 v24/install-pure-starter-v80.py "$HOME/bind-source-starter"
B="$HOME/bind-source-starter/bind-public-cli-release-v24-next/bind"
~~~

[从零安装、运行 Hello/Add/Graph 的中文详细说明](PURE-SOURCE-STARTER-V80.zh-CN.md)。真实公开源码重建的核心 SHA-256 与历史原 pin 完全相同。默认入门子集含原普通纯值解释和图形练习工作区（CLI可运行）；可选原生标量模式需明确加 --native-scalars。它不是完整原生 SDK，历史全部核心与外部语言层仍未安装；不关闭任何校验。也可使用完整 V80 安装版的实际 bind-public-cli-release-v80-next/bind。先阅读四条独立演示规则，再明确接受练习项目：

~~~sh
"$B" new-project --standard bind-0.1 --template graph --describe
"$B" new-project --standard bind-0.1 --template graph --directory ./graph-practice --demo-policy graph-four-cases-v1
cd graph-practice
"$B" run --standard bind-0.1 --workspace workspace.json --pin pin.json --args '{"a":2,"b":3}'
~~~

V63 修复 V62 Studio 启动身份回归，V79继续保留，原严格 CLI 身份校验保留。图形练习运行成功后可启动：

~~~sh
python3 "$(dirname "$B")/studio.py" --workspace workspace.json
~~~

打开终端显示的本机地址。默认只读/预览；需自己的明确练习、显式 --allow-graph-commit、复核和确认才可真正原小提交。V65 精简安装实际函数56HTTP/DOM、四小提交，源码冷安装实际启动、取得会话与真实add定义，默认提交关闭。不冒称浏览器渲染或源码入门的图形提交全验。

## 可选真正原生入门例子

[从源构建后编译第一个原生程序](NATIVE-SOURCE-STARTER-V80.zh-CN.md)。重新选择不存在的新安装目录：

~~~sh
python3 v24/install-pure-starter-v80.py "$HOME/bind-native-starter" --native-scalars
~~~

原固定入口混合宽度纯标量 schema4 后端生成真正静态 AMD64 ELF，无需再启动解释器执行该 ELF。已有标准工作区的六条独立原业务规则、fresh Gate、真实独立 IR 与原生六例全部核验；例子为两个 u32 明确转换到 i64 相加，实际最大和 8589934590。其余原生范围需要准确验证的完整 kit，原因是历史完整链接资产及旧独立 verifier 不在此源码仓库。V79 能力卡已精准区分完整链接工具包和原有限 schema4 直接标量通路，以当前已接受项目的原 IR、精确原组件、原独立静态核验决定 direct_scalar_native 是否可申请；即使显示可申请，仍需原 Gate 与实际编译。不能用这个例子证明任意程序可原生编译。

## V70 已有实际能力（原语言规则不变）

- [直接AMD64 C ABI `c-abi-native`](../bind-native-cabi-v90/README.md)：编译直接机器 `.o`/`.a`/`.so`，仅C声明header，不生成或编译C/汇编，不回退解释器。原/新两道独立IR检查、稳定DefID/PortID、原求值顺序、显式每次调用fuel与固定状态；仅普通无宿主纯i64/Bool、有限静态函数。保留原GCC派生 `c-abi` 路径。**当前公开源入门器不安装这个旧 `c-abi-native` 目标的历史校验器**：其原固定独立历史检查器 `bind-selfhost-v2-ir-cli-probe/build/bind` SHA055ceacb…在已审查公开源中不可完整重建，不发布旧二进制、不猜替代或放宽hash；旧目标必须使用相应准确已验证compact/完整安装；V72新增独立同范围新source target，见下文。此前V70实际独立公开源投影其余六原依赖和三新组件均精确到位，只缺上述旧checker，原 CLI E_ENGINE、输出目录仍空；不伪造通过。可选 `--c-abi-target` 仍是上版实际验证的GCC C11派生库，不混淆两者，不宣称Rust/Android/Windows。
- [最多32个顺序本机连接](../bind-v93-http-loopback-sequential/README.zh-CN.md)：固定127.0.0.1，明确端口/总deadline/双字节上限/总连接上限，逐连接真实接收回复，非并发/TLS/keepalive/公网、无自动授权；原V90/V91客户端及V92单连接scope保留。
- [独立SQLite内存会话与HTTP组合](../bind-v94-http-sqlite-session/README.zh-CN.md)：原已审核SQL provider、同一进程有限实际内存连接及明确HTTP顺序交易；DB-only一项grant，HTTP+DB需各自显式grant。无文件路径/持久数据库/用户原DB、无任意provider混合；单SQL失败原回滚，外部已提交效果不能说成全事务撤销。现有解释与直接机器区域用相应精确新kit，源码入门器不是其运行时。

## V69 原有已验证能力（原规则不变）

- [真正的 C ABI `.so`/`.a`](CABI-SOURCE-STARTER-V80.zh-CN.md)：可选 `--c-abi-target` 独立原受检普通标量源到GCC C11派生机器库，独立实际C静态和C++动态消费者各170用例（166 oracle+4 ABI控制），显式稳定PortID和输出状态。不是直接Bind原生后端、业务认可或任意外部类型/平台兼容；未验证Rust/Android/Windows。
- [固定本机单连接服务器](../bind-v92-http-loopback-server/README.zh-CN.md)：明确独立端口/时限/双上限和显式grant；仅127.0.0.1的一次同步接收和回应、严格scope原解释及实际机器ELF。原V90/V91客户端能力保持，不自动授权/监听公网或网络泛化。对应实际独立安装，不在源入门默认。
- [暖认证图导航](../bind-v100-warm-studio/README.zh-CN.md)：同一实际大工程首次完整权威校验保留，后续认证局部索引精确读。不降低业务门禁、不复用跨版本缓存，原接受版本变化立即E_STALE；实际当前同一121定义/3入口/原6 Gate的本机隔离样本 cold约16.95秒，原首次权威校验11.30秒保留；暖导航25.40ms、精确函数20.15ms、40节点页22.63ms、精确节点19.97ms、引用20.49ms，认证指标0 program source读/0全图扫描（不含模块/CLI pin I/O）。另一路真实原全6 Gate/CAS新提交后，旧工作台6入口实际E_STALE，原独立目标不变。实际HTTP/Node DOM，未真实渲染浏览器画布；这些为同样本一次实际行为，不是通用性能保证。

## V68 原有已验证能力（原规则不变）

- [真实原生的有限本机HTTP](../bind-v91-http-loopback-native/README.zh-CN.md)：在对应原精确安装核心/链接kit中，静态普通图源/已锁包可编译真正AMD64 ELF，既有单一、显式授权、固定127.0.0.1范围保持；编译不联网或授权，执行明确端口、时限与上限。原V67解释入口保留，不开放任意网络/TLS/监听/自动重试/标准工作区宿主批准。**不是默认源码入门器能力**，所需原运行组件未全部公开。
- [受审查封闭SQLite目录](../bind-c-library-catalog-v88/README.md)：固定已有原组件明确标识真实系统DSO和已有受审API切面，不合成缺失官方头。只明确原内存与只读输入快照、独占新输出快照的既有能力和显式原约束，不自动升级或打开任意数据库，不把DSO元数据视为权限。实际原组件依赖需对应经验证精简/完整安装，源码入门器不含该运行时。
- [多入口受影响目标工作台](../bind-v99-affected-goal-studio/README.zh-CN.md)：明确选择已有真实独立目标与已接受Pin、查看实际重验证与候选差异，保未知与旧批准，默认只读，不自动发布。需对应当前精确认证索引及独立目标，不带原用户DB或批准。

## V67 原有已验证能力（原规则不变）

- [已审查的 C zlib 库](../bind-c-library-workflow-v87/README.md)：真实 libclang19 C11 AST 声明与原受审静态机器码库连接，精确三项显式授权；普通同步解释入口，未提供任意 DSO/裸指针/原生宿主。
- [已审查的 JDK 对象库](../bind-java-library-workflow-v86/README.md)：真实 JDK21 metadata 与明确 reviewed JDK 对象能力选择，单独生成/核验原provider，准备不自动授予权限，任意JAR仅受限本地静态metadata，不加载/执行。非Java8/Android或通用Java库支持。
- [普通有限本机 HTTP](../bind-v90-http-loopback/README.zh-CN.md)：解释执行仅127.0.0.1、明确端口/时限/上限与每次grant，不连接公网，不带TLS、无原生/工作区网络批准；原业务不因静态锁而批准。
- [受影响目标复核](../bind-v98-affected-goal-review/README.zh-CN.md)：认证跨版本静态证据与明确独立目标；实际121定义/3根工程，选中Compile/Front 5条独立目标观察真实冲突，显式选择中的合法唯一草案原6 Gate/5目标重验，NOT_PUBLISHED，另一根不冒称重验；保持未知、原业务批准和原目标原样，不自动发布。

这些新增宿主/目标工作流需要对应精确已验证安装组件及明确权限，不在纯源入门器中，不假冒默认网络可用。原宿主工作流README里的历史测试目录指维护者已验证的安装包和私有测试材料，源预览不复制原测试批准/证据、旧链接对象或官方头文件/库；从公开V79默认源安装器不能完整重建这些宿主运行时或原生网络链接kit。

## V66 原有已实际能力（原规则不变）

- 受检普通 Java JAR：19普通定义、6明确公开方法，真实独立 JVM Consumer166例，142正常/24 trap。原 JDK21 模块、classfile52；不证明Java8 API/runtime或Android。派生源检查不是业务接受。
- 本地自家库的 `project library` 打包、精确安装、锁和升级：本地归档摘要不代表签名/业务批准。新版本仅明确选择、原Gate/CAS通过后接受，未知参数不猜；原批准不变。需相应精简/完整工具链。
- 多入口目标影响精确比较仅认证局部索引：实际 r1/r2 路径有3-hop/2-hop需要重查、无显式路径的IR相同；15认证记录181387B、0源/0语义扫描。业务行为仍UNKNOWN、独立批准未迁移，旧/反向Pin和过小预算明确拒绝。需对应准确索引与现有工程。

## V65 原有实际能力（原语言规则不变）

- 普通Graph人类工作台新建、明确接入、展开、解除连接、退休私有函数；原56 HTTP/Node DOM、4真实小提交各原4Gate、两版独立原生4例。旧DefID与原批准不变，在用删除或错误参数拒绝；不将最小DOM当实际浏览器画面。
- Python常见关键字调用扩展静态不可变标量默认参数/仅关键字、dataclass默认字段，原改各204真实CPython/反译/VM/IR/native、182原Gate各版。任意动态Python不保证；源入门器不默认安装新兼容运行层。
- [统一普通文件工程](V65-FILE-WORKFLOW.zh-CN.md)：bind project file review/start/cases/run/compile，真实原11独立业务测试，新工程和独立属性合同草稿不自动批准。精确已批准输入与独立另外明确的有界CSV属性合同分开，真新文件200行→141行，原子新输出、同汇总错字节与覆盖拒。实际绑定当前接受版本和原系统file kit；源码入门器不含文件宿主运行时，须相应准确完整或经验证精简工具链及明确独立授权。
- 普通Graph独立目标工作台选择批准的独立目标/输入，原真实37+3覆盖、8UNKNOWN、1新见证不自动批准；同返回值99却错误分支实际冲突，三个明确候选中一个未发布0草案，原权威和批准不动。受控标量/typed观察和明确libz3系统需求；不猜未知或自动修复发布。源码入门默认不装精确观察核心。

旧V64的精确小提交Pin、图形变量操作、CSV、schema4循环和六普通库练习继续保持。复杂范围以相应独立安装和原权限为准。

## V60 完整版保留能力

- 已有的原生计费例子17原独立Gate、原实际ELF，原精确工具链预检与直接标量能力卡继续有效。
- C++受控多文件POD（原改各48例）、跨文件按值模板（原改112例）、普通Bind.Checksum@1及角色多入口流程观察等原V60实证保持，完整能力需对应准确运行时。

## V59 完整版原有实际能力

- 多入口原生完整构建实测提速：65定义、10入口、140原独立规则，三对交替完整构建中位43.352→34.737秒（减少19.87%），实际ELF、IR、原Gate和140例一致。未移除独立检查或复用已缓存验证结果；不能推广到全部程序速度。
- 普通 Bind.HttpMessage@1 处理有限HTTP/1.1消息解析与生成，二进制正文、明确内容长度，189实际VM/IR/native用例一致；不提供网络连接、TLS、Chunked或完整HTTP规范。
- 普通 Bind.Date@1 日期计算、月末Clamp/Reject、ISO周、天数与显式假期营业日；288用例实际VM/IR/native一致，2畸形Syntax只核nested family与offset；不猜测时区或国家假期。
- 能力卡指出当前安装缺少的工具组件和不支持的程序 scope。实际八个接受工程及原源码入门 Graph 复核。能力发现不替代真实执行或授权。
- 多入口独立目标图形工作台：明确host固定根与独立目标证据，真实观察目标、草案表单；原20 Gate与22独立目标真核验，同值99错分支仍CONFLICT。初始UNKNOWN，未确认目标不冒充不可达；不自动批准修复或提交。真实HTTP/DOM，仅已证实的路径画SVG，并未完成真实浏览器绘制验收。

这些完整 kit 实测功能并非源入门子集全部功能。

## V58 完整版原有实际能力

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

本仓库沿用旧公开源码目录 bind-public-cli-release-v24-next，实际当前原创前端来自精确历史 V79 安装目录。此前 V59 的公开提交在 Git 历史中完整保留；若要复现 V59 版本，请检出 V59 原提交而不是用当前 V79 前端核对旧文件哈希。

在仓库根目录：

~~~sh
python3 v24/verify-v79-source.py
v24/bind-public-cli-release-v24-next/bind --help
v24/bind-public-cli-release-v24-next/bind new-project --standard bind-0.1 --template graph --describe
sh v24/build-standard-pure-v55.sh /path/to/new-build
python3 v24/v55-tests/smoke_pure_core.py /path/to/new-build/build/bind-core
~~~

源核心构建沿用上一公开版已独立复现的 V37 flow-fix loader 源码链（此次没有修改核心）。需要 GCC/G++ 14、GNU make、Linux 开发头、zlib 开发静态库及 Python 3。独立源码构建的二进制可能有自己的 SHA，不替代任何历史精确 pin。帮助和模板描述不创建可写工作区；此版安装器能真实创建普通标准纯值工作区，其他完整 scope、原生及平台适配仍需对应验证安装版/运行时资产和官方工具链。

有维护者提供的精确完整 V80 安装版时，可只读核对本次公开选定的源文件：

~~~sh
python3 v24/verify-v80-source.py --installed-v80 /path/to/Bind-V80
~~~

这不是下载、安装或完整运行 kit 验收。GitHub 仍无完整公开 V80 二进制安装附件。原许可为 MIT + NO CLAUDE License (MITNC-1.0), LicenseRef-MITNC-1.0，原独立第三方许可继续保持；此增量仅原创项目文件和公共说明。

当前源码入门器必须安装原精确 `reviewed_catalog.json`（只读元数据），保证所有普通CLI解析与 `c-library list` 正常；实际list无任何宿主grant/执行。不是安装C/SQLite运行时或任意外部授权，inspect/prepare/run需对应原精确组件。

V70独立实际同一121定义/3根工程：cold16.113秒，完整原authority13.808秒保留；暖目录23.67ms/定义24.26ms/40节点25.98ms/单节点21.58ms/refs21.03ms，0程序源bytes/0语义全扫（不含模块/CLI pin I/O）。旧V69 cache实际E_CACHE_MISS，V70按原合成authority重建新认证索引后通过；同一连接另一路全原6 Gate/CAS后旧六路径E_STALE，原authority/独立目标字节不变。不是所有大型工程的普遍性能保证。

## V71 原有范围（精简或完整工具链）

- [固定 POD 原生 C ABI](../bind-product-cabi-v91/README.md)：明确的结构体布局、字段、标签和旧独立核验。需要精确历史验证器和原 V19 链接工具；**源码入门未安装该二进制闭包**，不承诺 `c-abi-native-product` 在源码入门可运行，不替换原 pin。
- [Graph 重新提案](../bind-v102-graph-reproposal/README.md)：仍需当前认证索引和独立门禁，不自行接受业务规则、不自动提交。
- [SQLite 快照会话](../bind-v95-http-sqlite-snapshot/README.zh-CN.md)：需实际相应宿主组件和明确限定授权；默认源码入门不包含完整宿主运行时，不读任意文件或授予网络权限。

V71 独立精简工具链：固定 POD 原/编辑/显示和旧消费者各121，双并发16000例；独立旧原生标量目标回归。原受审快照三代的VM、IR、原生结果字节一致；只读、独占新输出、失败不发布与并发独占竞争实际检验。Graph 重新提案在同一已接受工程19,743旧节点的A/B中，B先经原2 Gate提交；旧A明确E_STALE，重建精确认证缓存后A的当前紧凑预览3252B，正常完整预览2,492,957B，原preview token相同。实际本次约20.610s和20.156s，不宣称速度提升；仍需用户明确原提交，原2 Gate后共19,794节点、旧ID完整。错误owner/hash拒绝E_CONFLICT，陈旧E_STALE，原批准不变。
V71 源码安装实际 `c-abi-native-product` 在缺原精确载体/独立校验器时拒绝E_ENGINE且未创建产物；不将已有GCC派生 `--c-abi-target` 误称新 POD 后端。

## V72 原有范围

- [直接原生 C ABI（源构建独立校验器）](CABI-NATIVE-SOURCE-STARTER-V80.zh-CN.md)：可选 `--c-abi-native-source`，不同于旧 `--c-abi-target` GCC 派生及需旧固定检查器的 `c-abi-native`。从原 Wave1 验证源、明确新启动器和本机系统哈希锁重建新的独立 IR checker；不是重建旧历史 binary。旧POD目标仍需要原历史检查器和V19载体，源入门不包含。
- [有界目录元数据](../bind-v96-fs-directory/README.zh-CN.md)：须当前完整对应宿主组件及显式自己选择的目录授权；无递归、读取内容或修改。默认源码入门不含此宿主运行时或官方头/对象。
- [Studio 重新提案](../bind-v103-studio-reproposal/README.md)：原独立规则、Gate、明确接受仍保留；不自动提交或替代业务批准。

V72 实测：新source标量机器C ABI完整冷构建＋单独option闭包均真实 C/C++各170，六root新独立checker5a46dffa…，旧 `.so/.a` bit-identical；单独checker合成主IR真实19函数0 imports。旧直接标量原binary target与POD仍E_ENGINE/no output在该source-only投影。V96目录元数据当前三个原生ELF、19×3实际独立OS oracle/VM/IR/native、13×3约束拒、128entry和4096B边界；未触用户目录。V103当前双Studio A/B真实主工程18 HTTP/Node DOM，B原Gate r2，旧A ticket E_STALE，同owner冲突E_CONFLICT，明确新review/commit后r3；不冒称真正浏览器图形渲染或自动业务批准。

## V73 已有实际能力（原规范不变）

- [Python 类型列表与 for 源入门](PYTHON-LIST-STARTER-V80.zh-CN.md)：`--python-projects` 受限闭合Python模块，精确原AST和独立CPython对照，不直接执行外来输入，无业务批准，不承诺源码安装原生。
- [纯 Glob 库](PURE-LIBRARY-GLOB-V80.zh-CN.md)：`--pure-libraries` 增加第七个准确包，三普通纯业务示例；目录组合需另外已有精确宿主和显式目录授权，不在源默认。
- [普通Graph直接小编辑紧凑预览](../bind-v104-live-graph-compact/README.md)：同原Gate和明确二次确认，源码默认工作台仍只读，不凭静态检查自动批准、不冒称真正浏览器渲染。

V73 的独立真实 source 第三次完整冷安装通过：普通原精确核心、旧库16/旧native6+17/旧C++8+8/Java166、两原C ABI可选各170×2。新 Python 原AST双向、独立原/反CPython266(214正常/52 traps)，仅 Python option 的无其他选项投影亦同，未建立业务工作区；新Glob ordinary exact core锁/独立纯check/实际相同IR，三示例通过，无host。前两真实安装不完整（缺明确core、named完整native kit E_ENGINE），修正为原明确 ordinary interpreter 核检查，不替换旧profile/pin。真实普通包lock/check/run源码文档也通过。

当前精简工具链独立 V93 三组586原/投影CPython与VM/IR/native一致、482实际Gate/3ELF；V97 105×3pure与四组明确目录授权三路，原9 Gate与错误编辑E_VALIDATOR。V104 direct普通大型工程30实际HTTP/Node DOM：新语句/leaf经原完整preview token相同的紧凑输出、明确原2 Gate真实r2/r3，19743旧ID保留/19745当前；错误独立诊断E_VALIDATOR、重复票E_STALE，原规则不变。不是浏览器绘制或自动批准。

## V74 已有源入门范围

- `--python-projects` 保留原三个模块类型列表/for的266例，另安装原三个模块有序字符串键字典350例，实际CPython AST双向、独立原/反投影CPython值及明确错误一致。字典使用现有Map和独立顺序列表；有限i64/bool值，非任意可变字典。源安装不建立这些外语练习的已批准工程、不声称其原生Gate；合成policy仅供你独立审阅后明确批准实际摘要。
- `--cpp-projects` 保留两个各8例原多TU/模板练习，另实际原/反投影固定const数组range-for 128个定义域GCC14/UBSan结果一致。旧POD路径保持，未声称POD+range任意组合、任意指针或signed overflow等价。原生Bind工程执行需另对应完整/精简工具链。
- `--pure-libraries` 保留七原包，另准确复制旧Schema@1和Regex@1与新JSON.Validate@1、Regex@2。六个普通明确输入例（设置、订单、表单、日志标记、字段、提取匹配区间）实际 package-lock、check、run；明确原source core、纯effect0、独立checked IR同一hash，普通解释不承诺完整named native profile，旧@1锁不变。
- [认证局部图导航](../bind-v105-ordinary-cached-nav/README.md) 仅使用对应准确安装、明确私有索引及当前Pin，不能从源码预览凭空取得旧私人索引或批准。

## V75 已有实际范围

- 名义 RoleID/FieldID 与普通纯i64/bool局部变量、有限keep/once/完整返回，在明确新项目 `--role-control` 范围内组合。旧默认对相同角色+keep源仍明确 E_SCOPE，不修改旧engine或Store，不宣称任意角色与宿主/闭包/并发组合。源码入门默认附原作者合成图 `examples/role-control/source.json`，真实独立检查旧默认拒、新显式scope通过，不创建工作区或审批、不生成该样例原生程序。完整/精简原生范围需对应组件和独立批准。
- `--pure-libraries` 保留V74十一原包，另安装原 Decimal.Fixed@1、Binary@1、Varint@1 与新 Decimal.Fixed@2、Binary.FrameStream@1，精确锁而非自动升级，共16个原包。四定点业务合成样例（发票、测量、配方、批次）以及三有界分帧（日志、记录、传感数值模拟）通过普通显式core的锁/独立check/run；无浮点假设、未知宿主、文件/网络访问。
- [普通 Graph 独立消费者连接修复](../bind-v106-ordinary-connection-goal/README.md)：实际数值相同仍以独立目标定位错误来源，有限候选逐一原 Gate 和源/IR观察，唯一成立只提供草案，不发布。需要对应准确安装、明确本机独立目标及输入目录，认证导航另需明确私有索引/当前Pin。源码预览不含任何真实历史 GoalStore、批准、索引钥匙或缓存。

## V76 已有实际源入门范围

- `--cpp-projects` 保留原闭合普通源及模板、固定常量数组的实际8+8+128例，另加入实际libclang19语义选择的不可变名义POD固定数组成员 range-for，独立原与逆投影GCC14/UBSan定义域68例。原RoleID/FieldID/PortID与源求值规则保持，预检明确采用V75原 `--role-control`；原默认同一图仍E_SCOPE。实际源码不建立已批准项目、不生成该例Bind原生，真实工程需独立新批准。任意指针/引用、可变成员、通用迭代器、任意POD ABI或UB不承诺。
- `--python-projects` 保留列表for和有序dict 266+350，另加入实际CPython3.12闭合list[i64]/list[bool]原生下标，负索引按原Python范围，正负界外 IndexError 在明确边界对应Bind E_BOUNDS；原 checked SDK bind_get 仍只接受非负，实际错误类型分别验证。单次左到右求值，未声称任意动态类型、切片、列表突变或Python任意精度。新194独立原/逆CPython结果，包含错误，没有已批准工作区或新Bind原生编译。
- `--pure-libraries` 旧16个准确原包不变，新增 Bind.Unicode.Scalar@1，仍只依赖原 Std@9。昵称、预览、标量UTF8位置三个普通实际锁/check/run，不是视觉字素簇个数；不默默做标准化、折叠或删除控制字符，不访问宿主。
- [多入口独立消费者连接修复](../bind-v108-multi-connection-goal/README.md) 同一原多入口编辑器、原所有独立Gate、显式有限候选和所有提供的原root目标，缺失root为UNKNOWN。源码预览不提供私人GoalStore、原批准、密钥、真实索引或缓存；帮助可查，正常真实复验需准确精简/完整kit及独立明确本机任务。无自动批准/提交。

## V77 已有能力及源码范围

- [普通新工程计划和启动](../bind-v79-project-admission/README.zh-CN.md) 是精确版本化工具链入口，先只读业务规则和源图、明确独立审核实际摘要，才允许原 init/Gate 新建工程；不复制历史批准或旧Store。源入门仍优先已验证 new-project 与直接精确 check，不能伪造完整安装清单来使用所有 project 子命令。
- --pure-libraries 现在19个精确原包，新 Bind.Ordered.I64@1 与 Bind.Interval.I64@1，原稳定复合键排序/归并/相等区间，半开区间归一/并交差与精确长度；九样例均只处理明确纯数据，不访问真实日历、文件、网络或持久索引。旧包版本不自动升级。
- [可选本机 TypeScript](TYPESCRIPT-SOURCE-SETUP-V80.zh-CN.md)：--typescript-sdk-sources 只安装原项目自有适配器和官方文件哈希锁，不含官方 TypeScript 5.9.3 编译器归档或许可证内容。用户从正常官方渠道独立取得确切版本，本机有 Node 后明确提供本地归档；安装器不联网、不执行 npm 安装脚本、不覆盖不同文件。源码入门实际验证适配器精确、归档缺失时拒绝和独立三规则编辑样例生成（未批准）。此项未在源码安装中实际装入官方编译器，不声称源码安装直接可执行TypeScript/原生Bind。对应精简原生工作流实际验收另行记录。
- [多入口独立阈值修复](../bind-v109-multi-threshold-goal/README.md)：已有明确目标、精确受影响根和有限候选，原全Gate和独立观察一致才输出草案。源码预览不包含私有目标、原工件、历史Pin/DB、批准、缓存或密钥；绝不自动提交。

实际独立源码冷构建的精确入门子集调用新 project plan 仍正确拒绝 E_INSTALL（缺版本化完整安装清单），不创建 workspace/DB/Pin，也不放宽检查。用源码入门原已验证 new-project/直接 check，或在对应精准精简/完整工具链中使用 V79 规则、plan 和 start 原入口。不能把这个拒绝当作新语义错误或伪造安装清单。

## V78 已有能力及源码范围

- --java-projects 可选择准确本机 JDK21.0.13.1（官方 java 与模块原精确哈希，另核原release），实际官方 javac AST解析/语义选择/原逆投影，闭合不可变名义记录 List.of 的 enhanced-for。原 V75 明确 role-control 预检、旧默认拒绝。153个原/逆JVM 用例149正常/4 checked overflow，原 RoleID/FieldID、PortID、求值顺序保持；无任意Java集合/Android/JNI、可变别名、未经证明的 wrapping arithmetic。新样例源码预检不建立工作区或审批、不承诺 Bind 原生。旧 --java-target 仍原受检普通标量 JAR 166 另一路；不混淆。
- V78 已有 --pure-libraries 增加 Bind.Version.SemVer@1，旧19原包保持，共20个实际源码包；V79 另加已公开 Table@1，共21个。三个普通纯样例（兼容区间、numeric prerelease版本比较、build标签解析）实际精确锁、独立纯check、相同IR运行。不下载或安装包、不自动选择依赖范围或修改原exact package lock，SemVer优先级相同不等于同一源身份。
- [实验性原生 Tk 独立桌面IDE](../bind-v78-desktop-ide/README.zh-CN.md)：非浏览器包装，真实控制器在精确私有工具链中验证原Gate/CAS、读取和普通叶值编辑；当前隔离环境只有本机Tk无DISPLAY，实际 E_DISPLAY，未完成真实窗口绘制、点击、视觉验收。本源码入门仅帮助/无显示拒绝试验，不承诺完整project运行入口或 GUI 画面。
- [大型历史工程结构目标修复](../bind-v110-structured-mother-goal/README.md) 只依据明确独立原结构目标及现有原业务Gate，有限选择候选，不自动批准或发布。需要对应精确工具链和显式本机独立目标，源预览无私人DB/目标历史/审批/密钥、缓存或实际私证。

## V79：从一张 CSV 到第一份真正的应用报告

[六库月度收货汇总源码练习](RECEIVING-SOURCE-STARTER-V80.zh-CN.md)。通过可选 `--pure-libraries` 安装，直接使用真实精确原普通 package-lock/check/run；输出报告和原合成样例逐字节比较。统一 `project library` 的当前安装清单校验不能用源码锁伪造，本源入门器明确不含该完整清单，未获得业务批准或宿主访问权。当前实际精简/完整安装另有原独立业务 Gate/native。实验桌面新增[连接函数](../bind-v79-desktop-function/README.zh-CN.md)及[长操作工作线程](../bind-v80-desktop-worker/README.zh-CN.md)，未实际验收 Tk 绘制、点击。

## V80：C 循环与 Python 列表推导式

[原始代码往返和实测范围](C-PYTHON-CONTROL-SOURCE-V80.zh-CN.md)。可选 `--c-projects` 使用已有精确本机 libclang19/GCC14，`--python-projects` 继续支持原三路并加入新推导式。普通源兼容检查不形成已批准工作区，不宣称 Bind 原生。另有[闭合锁类型结果目标审查](../bind-v111-typed-locked-goal/README.md)，必须提供真实原已接受工作区及独立目标；[普通结构文本](../bind-v108-standard-structural-text/README.zh-CN.md)只读，不替代图权威。实验桌面[复制粘贴](../bind-v80-desktop-clipboard/README.zh-CN.md)仅验证当前真实控制器与原门禁，仍无显示环境，未验实际窗口绘制/点击。
