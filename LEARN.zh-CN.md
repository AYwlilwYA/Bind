# 你的第一个 Bind 程序

你不需要先懂图数据库、编译器或者 JSON。先写两行代码，告诉 Bind 什么结果算对，再运行。下面只有一个学习工具入口。

## 1. 准备工具（只需一次）

需要 Linux x86-64（Windows 可用合适的 WSL2）、完整 Git、Python 3.11+、交互终端，以及至少 2 GiB 可用空间。公开构建实测使用 GCC/G++ 14.2，还需要 `make`、`/bin/sh`、`patch`，以及 zlib 的开发头文件与静态库（`zlib.h` 和 `libz.a`）。只有 zlib 运行库不够。

如果使用 Debian 13（amd64）且缺少这些编译依赖，可以按需通过 Debian 的系统包管理器安装：

```bash
sudo apt install gcc-14 g++-14 make patch zlib1g-dev
```

这是可选的手动安装命令，需要你自行决定是否执行；学习工具不会替你安装软件。Debian 13 的 `/bin/sh` 通常已经由 `dash` 提供，不要为了 Bind 修改它。其他发行版请使用对应的开发包。Debian 官方说明：[GCC 14](https://packages.debian.org/trixie/gcc-14)、[G++ 14](https://packages.debian.org/trixie/g%2B%2B-14)、[make](https://packages.debian.org/trixie/make)、[patch](https://packages.debian.org/trixie/patch)、[dash](https://packages.debian.org/trixie/dash)、[zlib 开发包文件](https://packages.debian.org/trixie/amd64/zlib1g-dev/filelist)。

先确认实际使用的编译器与上述依赖，不必修改系统默认的 gcc 命令：

```bash
git clone https://github.com/AYwlilwYA/Bind.git
cd Bind
LEARN="$HOME/BindLearn180"
/usr/bin/gcc-14 --version
/usr/bin/g++-14 --version
test -x /bin/sh && test -x /usr/bin/make && test -x /usr/bin/patch && echo "构建工具 OK"
test -r /usr/include/zlib.h && test -r "$(/usr/bin/gcc-14 -print-file-name=libz.a)" && echo "zlib 开发文件 OK"
df -h "$HOME"
```

确认两个编译器均为 14.2、两项检查都显示 OK、所在磁盘至少还有 2 GiB 可用空间后，再执行：

```bash
python3 -I -S -B learn.py --directory "$LEARN" setup \
  --cc /usr/bin/gcc-14 --cxx /usr/bin/g++-14
```

如果你的 GCC 14.2 安装为没有版本后缀的 `/usr/bin/gcc` 和 `/usr/bin/g++`，请先运行这两个程序的 `--version`，确认版本，再把 setup 的两个路径换成实际路径。即使已经安装 GCC 14，也不要假定系统默认的 `gcc` 就是 14.2。本次没有验证其他编译器版本。如果找不到合适的编译器，先安装发行版提供的对应版本，不要改系统默认链接。

这一条 setup 命令会自动从完整 Git 克隆取得并核验固定公开提交中的所有源码：V169 → V172 → V173 → V174 → V176 → V177 → V178 → V179 → V180 累计统一工具。你不用手工下载或操作任何历史投影器，也不用关心历史版本号。V175 的参数显示改名已经包含在累计统一源码内，不需要单独安装。首次 setup 同时沿用原真实 V168 构建器编译本机核心、检查兼容用例和原 97 个构建输入。不安装正式工具包，也不会替你批准任何程序。构建需要一些时间；只有看到 `Learning tools ready` 和 `ok: true` 后才进入下一步。

**如果准备失败：** 先阅读输出的 `code` 和 `error`；检查编译器版本、构建工具、zlib 开发文件、磁盘空间和路径。如失败发生在实际构建中，已有的 `$LEARN/compiler/logs/build.stderr` 和 `build.stdout` 可以用于排查。失败可能留下当次目录，这是为了保留证据，不需要删除或覆盖。修正问题后，设置 `LEARN="$HOME/BindLearn2"` 指向另一个全新目录，再执行同一 `setup` 命令。后续所有命令都用 `$LEARN`，不需要换回失败目录。若重新打开终端，请重新设置这个变量。已有旧版学习工程不要向旧目录重新 setup，也不要自动迁移；保留原对应版本的学习入口。新版应另选全新目录。

想查看已经核验的实际本机工具路径，可以执行：

```bash
python3 -I -S -B learn.py --directory "$LEARN" tool-info
```

它只读返回当前实际工具绝对路径 `bind_executable`、本机核心证明 `attestation` 及其 SHA-256、库目录 `library_dir`、固定公开提交和源码身份。先完整核验最终源码和原核心，不创建项目、不迁移、不授权。setup 的成功结果也有这些字段，避免误把 Bash 内建的 `bind` 当成编程语言工具。

## 2. 第一个程序：你好，Bind

```bash
python3 -I -S -B learn.py --directory "$LEARN" new hello
```

打开 `$LEARN/hello/main.bind`。内容只有两行：

```bind
def main(message: text) -> text:
    return message
```

第一行定义一个名叫 main 的函数，它接收文字 message，返回文字。第二行直接把收到的文字返回。

再打开同目录的 `rules.bind`：

```bind
case("greeting", message="Hello, Bind!", expected="Hello, Bind!")
case("empty", message="", expected="")
```

这两条规则独立指定程序应做到什么。第一条要求原样返回问候语，第二条要求空文字仍为空文字。

下面先检查，再由你明确接受这些规则：

```bash
python3 -I -S -B learn.py --directory "$LEARN" plan hello
python3 -I -S -B learn.py --directory "$LEARN" accept hello --accept-reviewed-rules
python3 -I -S -B learn.py --directory "$LEARN" run hello --message "Hello, Bind!"
```

只在检查通过、且你认可这些规则后执行 accept。最后应看到结果 `"Hello, Bind!"`。你也可以把最后的文字换成自己的名字。

## 3. 自己改变程序的行为

```bash
python3 -I -S -B learn.py --directory "$LEARN" new sum
```

打开 `$LEARN/sum/main.bind`。工具先给出一个最小的加法草案。现在不是直接运行它，而是让你亲手改变程序的行为：把第二行的加号改成乘号，保存这两行（保留缩进）：

```bind
def main(a: i64, b: i64) -> i64:
    return a * b
```

这里 a、b 是两个整数，i64 指定它们的类型。return 后面是计算结果。你刚刚改变了程序，从加法变成乘法。

**先算规则，再运行程序。** 打开同目录的 `rules.bind`。原来验证的是加法，因此不能原样接受。把三条规则全部换成下面四条。比如 2 × 3 是 6，−4 × 7 是 −28；最后一条是新增的独立例子：

```bind
case("two_times_three", a=2, b=3, expected=6)
case("negative_times", a=-4, b=7, expected=-28)
case("zero", a=0, b=0, expected=0)
case("my_case", a=4, b=5, expected=20)
```

你也可以把最后一条例子换成自己选择的两个数，先在纸上算好结果，再独立写入 expected。这些规则由你写，不由工具看运行结果后自动改成通过。

保存两个文件，再进行首次审查：

```bash
python3 -I -S -B learn.py --directory "$LEARN" plan sum
python3 -I -S -B learn.py --directory "$LEARN" accept sum --accept-reviewed-rules
python3 -I -S -B learn.py --directory "$LEARN" run sum --a 23 --b 19
```

只有在独立规则是你认可的情况下才执行 accept。23 × 19 的预期结果是 437。换成自己想算的两个整数试试。现在你已经亲手改变程序的行为、独立规定正确结果，并让 Bind 检查和运行了它。

## 4. 为什么 Bind 和普通文本编程不同（可选）

接受草案后，真正的程序保存在程序图中。文本是入口，不是需要 AI 反复重写的真相来源。先看图结构：

```bash
python3 -I -S -B learn.py --directory "$LEARN" graph sum
```

这个命令只显示定义、端口和稳定节点编号。你的乘法练习保持简单，不修改它。下面另建一个**可选的图编辑练习**：

```bash
python3 -I -S -B learn.py --directory "$LEARN" new edit
python3 -I -S -B learn.py --directory "$LEARN" plan edit
python3 -I -S -B learn.py --directory "$LEARN" accept edit --accept-reviewed-rules
python3 -I -S -B learn.py --directory "$LEARN" graph edit
```

这个新练习计算 `a + b + 0 * 17`，也就是原来的加法（乘以零的部分不影响结果）。它有独立的三条加法规则，先检查并接受。现在故意把乘数 0 改成 1：

```bash
python3 -I -S -B learn.py --directory "$LEARN" edit-preview edit --kind wrong
python3 -I -S -B learn.py --directory "$LEARN" edit-commit edit --kind wrong --accept-example-edit
```

这个局部修改能通过类型检查，但会让结果多出 17，所以原来的独立规则会拒绝（E_VALIDATOR），程序仍保持原来版本。再把乘以零的 17 改成 18；结果不变，门禁应允许一个新版本：

```bash
python3 -I -S -B learn.py --directory "$LEARN" edit-preview edit --kind neutral
python3 -I -S -B learn.py --directory "$LEARN" edit-commit edit --kind neutral --accept-example-edit
python3 -I -S -B learn.py --directory "$LEARN" run edit --a 23 --b 19 --pin "$LEARN/edit/neutral-next-pin.json"
```

接受修改后，要使用新版本票据 Pin。旧票据不再能操作当前版本。这不是证明所有输入正确：只有你实际写下并通过的独立规则提供有限的验证证据。不要删除票据、改数据库或绕过规则。

已经拥有**自己此前实际构建、可信的本机核心证明**时，可以使用 setup 的 `--existing-attestation` 和 `--existing-attestation-sha256` 参数，避免重复构建。必须使用真实构建时的 attestation.json 及自己审阅的 SHA-256；学习工具仍核验 97 个原始构建输入，原检查器也会核验核心。不要从不可信网络下载证明或编造 SHA。此方式只重建公开源码投影，不重复编译核心，需要至少 256 MiB 可用空间，新目录仍必须为空（尚不存在）。例如你自己已经从之前构建记录得到这两个绝对路径/哈希变量：

```bash
python3 -I -S -B learn.py --directory "$LEARN" setup \
  --existing-attestation "$CORE_ATTESTATION" \
  --existing-attestation-sha256 "$CORE_ATTESTATION_SHA"
```

若没有自己的真实证明，就使用第一节正常的首次编译方式，不要把这个参数当成免验证捷径。首次新编译仍要求交互终端和至少 2 GiB 可用空间。

**实际验证范围：** 当前学习入口已从固定公开 V180 源码提交 `61bbfedbc34303156fb592cf34b28336afa37c0c` 自动、完整地重建九个公开源码阶段；独立核验最终 517 个精确源码文件、此前各完整投影及原 97 个构建输入。使用此前实际本机构建的 V168 核心，43 项真实命令符合预期（31 次成功、12 次有意构造的错误拒绝）。Hello、图编辑、旧目录/错证明/源码篡改/未接受规则/旧 Pin 的拒绝仍符合预期。按本页自己写出乘法、另写 4 条独立规则后接受，保存后实际运行得到 437、20 和 −28；局部图编辑练习仍独立拒绝错误修改并保存正确修改，结果 42。

现在同一个通过 `tool-info` 确认的工具也已经实际提供两种独立的只读观察：[有限数值关系](v24/bind-finite-relation-research/README.zh-CN.md)与[独立调用流程对齐](v24/bind-v180-source-local-flow-reference/README.zh-CN.md)。上面的乘法例子在明确有限域 20 个输入上由源程序和独立 checked IR 实际配对执行，与独立乘法规则全部一致；另一个七模块双库工程先通过 15 条独立数据规则，28 个静态调用锚点、6 条独立流程案例全部 MATCH，源和独立 IR 的实际生命周期一致。这两种观察均不修改程序或授权，不证明所有可能输入。本轮 V180 实际核验复用真实既有 V168 本机核心，没有重复全量核心构建，也不是正式安装验收。默认新建核心仍需原交互终端和 2 GiB 空间。

本页介绍公开源码学习路线，不含正式安装或原生/宿主授权。正式接口、版本历史、构建详情与内部测试记录另见开发文档，不需要先阅读它们才能开始学习。

## 下一步：用图形工作台

已经准备了上面真实工具？使用[图工作台教程](STUDIO.zh-CN.md)中与当前实际 CLI 精确对应、已验证的外部工作台，查看现有对象图、稳定节点和调用，或试用独立只读观察。不把旧版工作台的身份检查当成新版兼容证明；不要把旧文本草案当程序本体。
