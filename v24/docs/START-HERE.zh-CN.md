# Bind 从零开始：第一次写程序

[新手从零开始](START-HERE.zh-CN.md) · [语言指南](LANGUAGE-GUIDE.zh-CN.md) · [操作手册](OPERATIONS.zh-CN.md) · [AI指南](AI-GUIDE.md) · [示例](examples/)

**如果从没学过编程，从这里开始。** 不需要先学编译器、AST、IR、哈希或 JSON。先学会打开项目、输入值、运行和修改，再了解程序内部。Bind 目前是实验性语言，会明确提示未支持的功能，不是所有语言代码都能转换。

## 我已经安装 V31：三步创建第一个项目

[V31 快速入口](START-HERE-V31.md) · [实际新增操作](V31-OPERATIONS.zh-CN.md)。

[V30 快速入口](START-HERE-V30.md) · [完整新增实际操作](V30-OPERATIONS.zh-CN.md)。

[V29 新手实际操作](START-HERE-V29.md) · [命名编译、局部图、跨包签名和 C++ 导入](V29-OPERATIONS.zh-CN.md)。

[完整 V28 实际操作与高级 profile 说明](START-HERE-V28.md)。

在 V31 安装根终端：
~~~sh
B=./bind-public-cli-release-v31-next/bind
$B new-project --template hello --directory "$HOME/my-hello"
$B run --source "$HOME/my-hello/main.bind.json"
~~~
输出 core.value 为 hello bind。练习加法和真正可编辑示例见 [BEGINNER-NEW-PROJECT.md](BEGINNER-NEW-PROJECT.md)。想直接在图形工作台练习稳定节点的新建、前后插入、替换与删除，请用 [V28 稳定节点练习](NODE-WORKSPACE.zh-CN.md)。下文保留 V26 Starter、源码预览和通用概念；按实际安装版本使用目录。

## 1. Bind 是什么？

你交给电脑一张能执行的图。图里有三种最重要的信息：

- 数据或变量：盒子里放一个值，例如整数 3。
- 函数：有输入、有处理过程、有返回值的一块积木。
- 连线：谁把什么值传给哪个输入，什么时候运行。

~~~text
x=3 ──┐
      ├──→ [ add : 加法 ] ───→ 7
y=4 ──┘
~~~

add 是一个共享函数，不是五份复制品。即使五个地方调用它，也只有一个函数定义。AI、人和编译器都操作同一份程序对象。业务规则是独立的：如果规定算 3+4 必须得到 7，那么修改后只有规则仍通过时才能更新有效版本。

## 2. 安装（选择一种）

### A0. 如果有独立 Starter 入门包，先用它（推荐）

[独立入门包的获取渠道、校验与运行说明](STARTER-KIT.zh-CN.md)。已有维护者提供的 V26 Starter 可直接解压，无需逐个安装旧版本。GitHub 目前尚无公开预编译附件；没有 Starter 的访客可以按下方 B 从源码编译。入门包完整教程随包提供，请勿混用下文共享原生完整 kit 的命令。

### A. 想直接使用完整工具：推荐完整的 Linux / WSL 开发包

在 Windows 上可以使用 WSL 的 Linux 终端。本版完整包是 Linux x86-64 试验版本，不是 Windows 原生桌面安装器或 Android APK。你应有准确的上一版本安装目录和新版更新包。把更新包解压到新目录，再执行里面的更新程序：

~~~sh
python3 apply_update.py /你安装旧版本的目录 /新的Bind目录
~~~

例如 V26 从准确 V25 更新。依次安装 V22 完整包→V23→V24→V25→V26，不要把增量当独立安装包或覆盖旧目录。安装程序核对每个文件。
Linux 终端中，进入安装根目录，并设置一个方便记忆的命令变量：

~~~sh
cd /你的Bind-V26目录
B=./bind-public-cli-release-v26-next/bind
D=/你的说明目录
$B --help
~~~

看到 run、check、compile-target 等命令就说明工具入口存在。后续版本将路径中的 V26 数字换成实际版本。

### B. 想从 GitHub 自己编译源码预览

这是公开源码预览，不含完整历史二进制和所有精确运行时配置。需要 Linux、GCC/G++ 14、GNU Make、Python3 及 README 列出的 zlib/OpenSSL 开发环境。新手已有 Starter 就选 A0；确需完整 kit 才采用 A。

~~~sh
git clone https://github.com/AYwlilwYA/Bind.git
cd Bind/v24
make -C core-source -j2
python3 smoke_test.py
python3 smoke_v25.py
python3 smoke_v26.py
python3 smoke_v27.py
~~~

Git 里的 v24 目录名称沿用历史，里面是更新后的 V31 源码预览。重建核心不是历史精确核心，不能假装成它。在源码预览中运行普通纯值程序可以传实际重编核心和 SHA：

~~~sh
B=./bind-public-cli-release-v24-next/bind
D=./docs
CORE="$PWD/core-source/build/bind-core"
CS=$(sha256sum "$CORE" | cut -d' ' -f1)
$B run --source "$D/examples/hello.bind.json" --args '{}' --core "$CORE" --core-sha256 "$CS"
~~~

源码预览的完整 Studio、JS/C目标和历史精确配置还需要相应完整 kit；不要为了启动而跳过精确校验。

## 3. 第一份程序：不写任何 JSON

本说明附带 examples/hello.bind.json（返回文本）和 examples/add.bind.json（加法）。在完整安装根目录，把 D 设置为这份说明所在目录（其中有 examples 文件夹）：

~~~sh
$B run --source "$D/examples/hello.bind.json" --args '{}'
$B run --source "$D/examples/add.bind.json" --args '{"x":3,"y":4}'
~~~

第一条返回 hello bind，第二条返回 7。在命令回执内找到 core.value。这表示函数返回结果，不是调用终端打印库。

你也可以启动网页工作台：

~~~sh
python3 bind-public-cli-release-v26-next/studio.py --source "$D/examples/add.bind.json" --allow-run
~~~

1. 找到终端显示的本机网址（127.0.0.1:某端口），在同一台机器的浏览器打开。
2. 选择主函数 main。查看输入 x、y 和输出 i64。
3. 在“运行入口”处输入 {"x":3,"y":4}，点运行，结果应为 7。
4. 左边按项目/模块/函数导航，选择 add，展开定义，查看数据、调用和流程。

此时源文件是只读视图；需要安全编辑，请进入第 5 节。停止网页：回终端按 Ctrl+C。此网址不会自动公开到互联网。工作台的 HTTP/DOM 交互已实测；真实图形渲染的全平台支持尚未建立。

## 4. 看懂编程的几个积木

| 想做什么 | 在 Bind 中的含义 |
|---|---|
| 保存一个数字 | 用 bind 把计算后的值绑定给一个局部名字，例如 result |
| 读取保存的值 | ref，指到名字或稳定端口 |
| 加减乘除 | prim 调用 add/sub/mul/div 等运算 |
| 选择路径 | 用 activate once 加条件；真走一条，假走另一条 |
| 循环 | activate keep：在条件成立时重复 |
| 函数调用 | call：连接目标定义和它的各个参数端口 |
| 返回结果 | end：结束当前函数并交回结果 |

上面是含义，不是七条必须背诵的自然语言命令。你在 IDE/图里操作这些对象，AI也可通过精确对象接口操作。

**什么是类型？** 给盒子贴上它允许装的内容。i64 是有符号64位整数，text 是文字，bool 是真或假，unit 表示无返回内容。还有列表、记录、可辨联合（状态或结果）、Map、泛型。不同业务角色（钱、用户ID）可以有同样存储宽度但不同语义，不能随便互换。

**什么是函数参数？** 数据进入函数的孔。定义一次，其他地方连接孔，而不是靠位置字符串猜。参数有稳定身份；显示顺序与实际求值顺序分别处理。

## 5. 创建可编辑示例项目，第一次安全修改

我们提供独立教程脚本，不让新手手算哈希。先看教程的独立算术规则：3+4=7、0+0=0、-1+2=1。你明确接受这三个教程规则后，创建一个新目录：

~~~sh
python3 "$D/examples/setup-demo.py" --kit "$PWD" --output "$HOME/bind-tutorial" --accept-example-policy
~~~

它只在你明确指定的新目录生成 add 对象、示例政策、数据库和 IDE catalog。它不会覆盖原项目，不会替你批准真实业务规则。输出带完整执行/校验回执。

按脚本打印的命令打开网页，或者打开独立终端 IDE：

~~~sh
python3 bind-public-cli-release-v26-next/ide.py --catalog "$HOME/bind-tutorial/projects.json"
~~~

终端 IDE 中逐条输入：

~~~text
projects
open tutorial
functions
show add
run {"x":3,"y":4}
web
quit
~~~

web 显示当前项目的本机网页；web open 由你明确请求打开系统浏览器；quit 关闭预览服务。

第一次修改：在可编辑网页里选择共享 add(a,b)，新增参数 a1（i64），显示位置插在 a 与 b 中间。启用统一派生规则，选 a、b 和加法，选择原函数本体的返回表达式，并选择“将当前所选本体表达式改为新端口读取”。先创建草案、查看预览；原有调用点自动补线，先检查再决定提交。实际旧规则仍会运行。如果误选减法，业务门禁应拒绝，不会更新有效版本。动态或不确定的调用不猜，保留未完成状态。这里的操作有纯直接调用上下文限制。

## 6. 运行与编译不是一回事

- **运行**：直接由 Bind 解释执行对象。适合开发调试。
- **编译原生**：选择目标处理器，生成机器码；不是先生成 C 再执行。
- **编译到别的语言**：由目标生成器生成 C 或 JavaScript 等派生产物，复用原生态。Bind 自己的程序体仍只有一份。

实际 C / JS 目标命令（完整 V26 kit）：

~~~sh
mkdir ./hello-js
$B compile-target --source "$D/examples/add.bind.json" --target js -o ./hello-js/add.mjs
node ./hello-js/add.mjs --args '{"x":3,"y":4}'

mkdir ./hello-c
$B compile-target --source "$D/examples/add.bind.json" --target c -o ./hello-c/add.c
gcc -std=gnu11 -O2 ./hello-c/add.c -o ./hello-c/add
./hello-c/add 3 4
~~~

JS 产物包含目标映射；C 产生程序.c、checked arithmetic 头和 manifest 三件，不要丢其中任何一件。目前不同目标支持范围不同，不能保持语义的程序会被拒绝。

原生 Linux AMD64 示例（同一 add 对象）：

~~~sh
$B compile --source "$D/examples/add.bind.json" --target x86_64 --emit shared-native-executable --output ./add.elf
./add.elf --args '{"x":3,"y":4}'
~~~

运行和编译失败时先看返回的错误码；不要用换后端、删除约束或更改哈希掩盖问题。

## 7. 下一步学什么？

- 想写更复杂的程序：读 LANGUAGE-GUIDE.zh-CN.md，了解数据、分支、函数、库和兼容。
- 想操作工具：读 OPERATIONS.zh-CN.md，按任务找命令。
- 想让 AI 修改代码：给它 AI-GUIDE.md，从对象查询读小范围，再预览提交流程；不要给它整仓源码后让它猜结构。
- 遇到功能还不支持：查 GOAL-STATUS 和当前 RELEASE 文档，区分实测、候选和未来目标。不要把试验能力说成通用稳定语言。
