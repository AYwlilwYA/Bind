# 第一次使用 Bind 0.1：从公开源码安装纯值入门版
**V66 已有**：可选 `--java-target` 的原受检普通标量 Java JAR 实际消费者166例；本地自家库统一 `project library` 和多入口精确目标影响需经验证相应精简/完整工具链，真实旧权限不自动迁移。 [Java JAR 入门](JAVA-SOURCE-STARTER-V80.zh-CN.md) · [本地自家库](../bind-v89-project-library/README.zh-CN.md)。

**V63 已修复 V62 Studio 旧CLI身份回归，原严格校验不关闭；V79 独立源码冷安装已实际启动HTTP、读取真实add定义，默认提交关闭；独立精简工具链另有真实图形常用编辑/变量/签名小提交复验。源码入门器的完整历史安装专用 doctor/inspect 仍会拒绝，请优先使用本教程原CLI命令。**

本说明适用于 V80 原创源码预览，不需要下载所有历史版本或第三方归档，也不需要知道 C++ 的写法。安装会用电脑上的准确工具链构建原有 Bind 纯值解释核心，并核对它是否与已经验证的历史核心逐字节相同。不冒充老版本，不自动批准你的业务规则。

## 第一步：准备工具、安装

实测环境：Debian Linux x86-64。WSL（Windows 子系统）须满足相同工具链条件，尚未独立实测；未验证原生 Windows、macOS 或 ARM。需要 Python 3、GNU make、patch、GCC/G++ 14.2.0-19（Debian 构建）、相同系统 zlib 开发静态库及系统开发头，磁盘预留约 200 MB。脚本不联网、不替你安装系统包。其他工具版本可能产生不同字节；若报 E_TOOLCHAIN 或 E_ENGINE，应停下准备相同工具链，不要改哈希。

在 V80 GitHub 源码仓库根目录的终端，先按 [官方软件包准备和只读预检](SOURCE-TOOLCHAIN.zh-CN.md) 检查准确工具，再执行：

~~~sh
python3 v24/install-pure-starter-v80.py "$HOME/bind-source-starter"
~~~

须指定不存在的新目录。安装核验实际原核心 SHA-256 72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8，并在独立临时目录试验三个练习，成功才独占发布安装目录；临时试验不会变成你的项目，旧文件不覆盖。

## 第二步：第一个程序

复制到终端：

~~~sh
B="$HOME/bind-source-starter/bind-public-cli-release-v24-next/bind"
"$B" new-project --standard bind-0.1 --template hello --describe
"$B" new-project --standard bind-0.1 --template hello --directory "$HOME/my-hello" --demo-policy hello-exact-v1
cd "$HOME/my-hello"
"$B" run --workspace workspace.json --pin pin.json --args-file input.json
~~~

第一行给工具起一个暂时的短名字 B。第二行显示演示规则；第三行只接受这个例子规则并创建新练习项目。最后 JSON 中 core.value 应为 hello bind。这是真正程序返回的文字，不是未经授权的系统打印操作。

## 第三步：两个数相加、学习图编辑

~~~sh
"$B" new-project --standard bind-0.1 --template add --describe
"$B" new-project --standard bind-0.1 --template add --directory "$HOME/my-add" --demo-policy add-three-cases-v1
cd "$HOME/my-add"
"$B" run --workspace workspace.json --pin pin.json --args-file input.json
~~~

输出 core.value 应为 5。add 函数只定义一次；其它函数连接真实端口。

~~~sh
"$B" new-project --standard bind-0.1 --template graph --describe
"$B" new-project --standard bind-0.1 --template graph --directory "$HOME/my-graph" --demo-policy graph-four-cases-v1
cd "$HOME/my-graph"
python3 "$(dirname "$B")/studio.py" --workspace workspace.json
~~~

终端出现本机 http://127.0.0.1 地址后在浏览器打开。可以查看真实节点、共享函数的三处调用、复制和移动，默认只静态预览，不写入。停止后只有明确加入 --allow-graph-commit、接着在页面复核并确认，才可运行原独立业务门禁与版本检查。旧规则未通过时更新拒绝。不要添加其他授权选项来解决错误。

本安装工具的独立测试覆盖 hello/add/graph 的 1/3/4 原业务演示案例与原同一已接受版本的 standard 能力查询入口。服务实际本地 HTTP 可启动；浏览器画面未在无浏览器引擎的构建环境完成渲染验证。停止服务按 Ctrl+C。

## 当前范围和限制

默认安装是精确原核心的普通纯值解释运行和图形入门子集，不是 V80 全量安装 kit。历史默认核心、native SDK、可选语言适配器、外部工具及库、跨平台/宿主权限不在这里。原生编译需要另外一套经验证的准确工具链资产；compile-large-workspace 会拒绝缺失 native kit。原检查不会关闭。完整 kit 的 project doctor / inspect 会明确拒绝本子集（E_INSTALL）；已接受项目可直接查询：

~~~sh
"$B" project standard --workspace workspace.json --pin pin.json --capabilities-only
~~~

若希望编译一个真正的限定混合标量原生程序，可选择独立新安装目录加 --native-scalars；[原生入门课程](NATIVE-SOURCE-STARTER-V80.zh-CN.md)。其他原生或工程能力请使用相应维护者验证的安装版。源码与原许可证一起保留，原冻结语言标准不因安装方式改变。旧项目不自动迁移，不重新授予旧权限。

## 可选 C++20 入门

选择全新安装目录，明确加 `--cpp-projects` 后安装器会检查原官方 libclang19 精确路径及哈希，真实运行两个受控 C++20 多文件往返示例；详见 [C++ 源码往返](CPP-SOURCE-STARTER-V80.zh-CN.md)。可与 `--native-scalars` 一起使用。不是复杂C++或全原生kit。

## 可选真正普通库

安装命令明确加 `--pure-libraries`，选择新的目录。六个原普通包和四个验证过的练习见 [本地普通标准库](PURE-LIBRARY-STARTER-V64.zh-CN.md)，[原库目录](../bind-v82-library-catalog/标准库目录.zh-CN.md)。

注意：V79 的独立目标观察器和普通文件工程需要原精确附加运行时及明确独立批准，不在此源码入门器。详见 [文件工程](V65-FILE-WORKFLOW.zh-CN.md)。

V67 已有 C/JDK reviewed 宿主库、有限本机HTTP和受影响目标复核；V68 新增原生本机HTTP、已有封闭SQLite和多入口目标工作台均需独立精确安装及明确授权，**不在此源入门器默认或可选范围**；原规则不因源码安装改变。

原语和冻结语义没有改变；纯值入口的可选原生标量不是新原生网络能力。

当前源码入门器必须安装原精确 `reviewed_catalog.json`（只读元数据），保证所有普通CLI解析与 `c-library list` 正常；实际list无任何宿主grant/执行。不是安装C/SQLite运行时或任意外部授权，inspect/prepare/run需对应原精确组件。

V69 已有且V79保留可选 `--c-abi-target`：实际普通标量C ABI机器库和独立C/C++消费者各170例，详见 [C ABI入门](CABI-SOURCE-STARTER-V80.zh-CN.md)。V69的明确本机服务器/暖认证多入口目标工作台需对应原精确安装组件，不在新手源安装默认或C ABI范围。

V70 已有直接AMD64 `c-abi-native` 必须使用原固定独立旧检查器，当前公开源入门只验证派生C ABI，不复制旧checker binary或放宽校验；顺序本机HTTP和SQLite内存会话组合需对应准确原生kit/各自授权，不在此默认范围。

V72 已增加明确可选 `--c-abi-native-source`，见 [从源构建新的独立校验器后直接输出机器C ABI](CABI-NATIVE-SOURCE-STARTER-V80.zh-CN.md)。普通纯标量限定范围，历史原 `c-abi-native` 与 POD 所需旧二进制闭包仍不在此源码安装中；不要改变旧 pin。没有完整宿主运行时或目录访问批准。

V73 已有可选 Python 原AST往返与独立CPython对照见 [Python 类型列表入门](PYTHON-LIST-STARTER-V80.zh-CN.md)。`--pure-libraries` 增加第七个库，见 [Glob普通纯值入门](PURE-LIBRARY-GLOB-V80.zh-CN.md)；无目录权限。

V74 的 `--pure-libraries` 已加入 JSON.Validate@1、Regex@2（保留原Schema@1/Regex@1），当时安装共11个原包。下面是源入门中普通解释的真实新例：

```sh
D="$HOME/bind-source-starter"
B="$D/bind-public-cli-release-v24-next/bind"
CORE="$D/bind-v37-flow-fix/bind-core-flow-fix"
H=72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8
APP="$D/bind-v99-regex-spans/demo/redact.json"
"$B" package-lock --package "$APP" --package-entry run --library-dir "$D/library" --core "$CORE" --core-sha256 "$H" --output ./redact.lock.json
"$B" check --package "$APP" --package-entry run --library-dir "$D/library" --library-lock ./redact.lock.json --core "$CORE" --core-sha256 "$H"
"$B" run --package "$APP" --package-entry run --library-dir "$D/library" --library-lock ./redact.lock.json --core "$CORE" --core-sha256 "$H" --args '{"text":"INFO ID=12 x ID=3"}' --budget 50000000
```

如已有锁文件请换新名字。实际结果为 Ok、count=2、text="INFO ID=*** x ID=***"。完整包说明可能示范命名 native profile；源入门必须使用这里已经实际验证的精确普通core，不冒称安装完整原生闭包。无读取日志文件、发送网络或批准权限。JSON验证示例同样使用 `bind-v98-stdlib-json-validate/demo/settings.json` 及明确输入 `{"text":"{\"name\":\"test\",\"port\":8080}"}`。

## 新增角色控制与两种普通库

源码默认安装后，可先核对原角色合成源（不创建项目，不批准）：

```sh
D="$HOME/bind-source-starter"
B="$D/bind-public-cli-release-v24-next/bind"
"$B" check --standard bind-0.1 --role-control --source "$D/examples/role-control/source.json"
```

同一源不加 --role-control 时，原默认明确 E_SCOPE。旧工作区不自动迁移。只在新明确范围允许普通纯局部变量和控制组合，不支持任意角色+宿主/异步或新批准。

V75 的 `--pure-libraries` 当时安装16个精确原包。定点发票无需浮点，分帧只处理用户显式提供的字节。如要运行下面的原普通合成发票样例：

```sh
CORE="$D/bind-v37-flow-fix/bind-core-flow-fix"
H=72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8
APP="$D/bind-v100-decimal-arithmetic/demo/invoice.json"
"$B" package-lock --package "$APP" --package-entry run --library-dir "$D/library" --core "$CORE" --core-sha256 "$H" --output ./invoice.lock.json
"$B" check --package "$APP" --package-entry run --library-dir "$D/library" --library-lock ./invoice.lock.json --core "$CORE" --core-sha256 "$H"
"$B" run --package "$APP" --package-entry run --library-dir "$D/library" --library-lock ./invoice.lock.json --core "$CORE" --core-sha256 "$H" --args '{"quantity":{"units":125,"scale":2},"price":{"units":1999,"scale":2}}' --budget 50000000
```

普通结果 Ok units=2499, scale=2，即24.99。文件已存在则换新锁名。旧原包版本不自动升级，原完整安装中的命名native profile不是此源码入门器。分帧三个样例由同一个新纯库读取明确分段JSON byte数组，不读用户文件、不接网络，不宣称全设备协议。

V76 同一 `--pure-libraries` 当时安装17个精确原包，新 Bind.Unicode.Scalar@1 只依赖旧 Std@9。真实例：“中🙂文”的第1号Unicode标量是🙂（128578），UTF8半开区间3..7：

```sh
D="$HOME/bind-source-starter"
B="$D/bind-public-cli-release-v24-next/bind"
CORE="$D/bind-v37-flow-fix/bind-core-flow-fix"
H=72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8
APP="$D/bind-v102-unicode-scalar/examples/location.json"
"$B" package-lock --package "$APP" --package-entry run --library-dir "$D/library" --core "$CORE" --core-sha256 "$H" --output ./unicode-location.lock.json
"$B" check --package "$APP" --package-entry run --library-dir "$D/library" --library-lock ./unicode-location.lock.json --core "$CORE" --core-sha256 "$H"
"$B" run --package "$APP" --package-entry run --library-dir "$D/library" --library-lock ./unicode-location.lock.json --core "$CORE" --core-sha256 "$H" --args '{"text":"中🙂文","index":1}' --budget 50000000
```

如已有锁换名字。原库完整安装说明命名native profile需要相应原kit；这里使用已经实际验证的独立普通解释core，未授任何文件、网络或业务权限。Unicode scalar不是视觉字符，含组合字符/ZWJ的文本可有多个标量。

V77 的 --pure-libraries 当时安装19个精确包（旧17保持），增加 Ordered.I64 与 Interval.I64，九个普通纯数据样例。以工作日9:00–17:00减去明确输入的预约为例，不读取你真实日历：

~~~sh
D="$HOME/bind-source-starter"
B="$D/bind-public-cli-release-v24-next/bind"
CORE="$D/bind-v37-flow-fix/bind-core-flow-fix"
H=72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8
APP="$D/bind-v104-interval-i64/examples/availability.json"
"$B" package-lock --package "$APP" --package-entry run --library-dir "$D/library" --core "$CORE" --core-sha256 "$H" --output ./availability.lock.json
"$B" check --package "$APP" --package-entry run --library-dir "$D/library" --library-lock ./availability.lock.json --core "$CORE" --core-sha256 "$H"
"$B" run --package "$APP" --package-entry run --library-dir "$D/library" --library-lock ./availability.lock.json --core "$CORE" --core-sha256 "$H" --args '{"booked":[{"start":600,"end":630},{"start":720,"end":780}]}' --budget 50000000
~~~

预期半开区间 [540,600)、[630,720)、[780,1020)。同一精确源解释core，非自动授予日历或宿主权限。另有可选 [TypeScript 本机依赖](TYPESCRIPT-SOURCE-SETUP-V80.zh-CN.md)，编译器归档并未分发。

实际独立源码冷构建的精确入门子集调用新 project plan 仍正确拒绝 E_INSTALL（缺版本化完整安装清单），不创建 workspace/DB/Pin，也不放宽检查。用源码入门原已验证 new-project/直接 check，或在对应精准精简/完整工具链中使用 V79 规则、plan 和 start 原入口。不能把这个拒绝当作新语义错误或伪造安装清单。

## 新增受限 Java 源与版本判断

若你拥有已经取得的精确官方本机 JDK21.0.13.1，可以选择不存在的新目录添加 --java-projects：

~~~sh
python3 v24/install-pure-starter-v80.py "$HOME/bind-java-source-practice" --java-projects
~~~

安装器从原作者Java三个文件/记录和不可变List.of 示例做真实AST正逆投影，再用实际本机官方JDK编译并运行原/逆源153例（149正常、4 checked overflow），未创建批准工作区或该例Bind原生ELF。不复制JDK、不下载、不临时替换版本或放宽固定哈希。旧 --java-target 另是普通标量JAR输出（实际166例），不是同一个功能。

V79 的 --pure-libraries 安装21个准确原包（原20个加已公开 Table@1）。V78 已有 SemVer 例如明确范围 [2.1.0,3.0.0) 的版本判断：

~~~sh
D="$HOME/bind-source-starter"
B="$D/bind-public-cli-release-v24-next/bind"
CORE="$D/bind-v37-flow-fix/bind-core-flow-fix"
H=72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8
APP="$D/bind-v105-semver/examples/compatibility.json"
"$B" package-lock --package "$APP" --package-entry run --library-dir "$D/library" --core "$CORE" --core-sha256 "$H" --output ./semver-compatibility.lock.json
"$B" check --package "$APP" --package-entry run --library-dir "$D/library" --library-lock ./semver-compatibility.lock.json --core "$CORE" --core-sha256 "$H"
"$B" run --package "$APP" --package-entry run --library-dir "$D/library" --library-lock ./semver-compatibility.lock.json --core "$CORE" --core-sha256 "$H" --args '{"version":"2.5.0+local"}' --budget 50000000
~~~

结果 Ok true，不等于安装或升级批准，原 exact 版本哈希锁仍不改。真实已验证的是普通纯参数解释，不是假装完整 native profile。

实验性独立原生 Tk 工作台源包含在当前CLI目录，帮助可通过 python3 "$(dirname "$B")/desktop_ide.py" --help 查看；实际当前环境无图形显示，启动明确 E_DISPLAY，不声称成功打开窗口、鼠标或视觉。若自行在真实有Tk桌面的电脑上使用，应采用对应准确版本化工具链，当前源码入门没有完整 project 安装清单，不保证原控制器整个工作流。详见 [实验桌面说明](../bind-v78-desktop-ide/README.zh-CN.md)。

## V79：从一张 CSV 到第一份真正的应用报告

[六库月度收货汇总源码练习](RECEIVING-SOURCE-STARTER-V80.zh-CN.md)。通过可选 `--pure-libraries` 安装，直接使用真实精确原普通 package-lock/check/run；输出报告和原合成样例逐字节比较。统一 `project library` 的当前安装清单校验不能用源码锁伪造，本源入门器明确不含该完整清单，未获得业务批准或宿主访问权。当前实际精简/完整安装另有原独立业务 Gate/native。实验桌面新增[连接函数](../bind-v79-desktop-function/README.zh-CN.md)及[长操作工作线程](../bind-v80-desktop-worker/README.zh-CN.md)，未实际验收 Tk 绘制、点击。

## V80：C 循环与 Python 列表推导式

[原始代码往返和实测范围](C-PYTHON-CONTROL-SOURCE-V80.zh-CN.md)。可选 `--c-projects` 使用已有精确本机 libclang19/GCC14，`--python-projects` 继续支持原三路并加入新推导式。普通源兼容检查不形成已批准工作区，不宣称 Bind 原生。另有[闭合锁类型结果目标审查](../bind-v111-typed-locked-goal/README.md)，必须提供真实原已接受工作区及独立目标；[普通结构文本](../bind-v108-standard-structural-text/README.zh-CN.md)只读，不替代图权威。实验桌面[复制粘贴](../bind-v80-desktop-clipboard/README.zh-CN.md)仅验证当前真实控制器与原门禁，仍无显示环境，未验实际窗口绘制/点击。
