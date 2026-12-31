# 第一次接触 Bind：从零运行、写程序

不需要先学 Python、C 或其他编程语言。先区分你手上有什么：

- **已有完整 Bind V145 Linux x86-64 工具包**（例如此前收到的完整包或按指定增量更新后的工具包）：可以继续下面第一节。
- **只在 GitHub 上下载了源码**：现在还没有公开的 V145 完整可执行工具包或 GitHub Release 资产。源码 ZIP 不是安装包；先看最后一节。不要照着下面命令在源码目录里运行，不要从其他版本拼凑一个假安装。

Bind 语言标准仍是 0.1。V145 是工具实现版本。当前简易路线仅面向已经核验过的 Linux x86-64 工具包；Windows 原生、Android 和其他系统尚不在此教程的验证范围。

## 1. 先让电脑说你好

用文件管理器解压真实工具包，打开该文件夹中的终端（终端就是输入命令让电脑执行的窗口）。以下每行复制后按回车，等待上一行结束：

```sh
export PYTHONDONTWRITEBYTECODE=1
export KIT="$PWD"
export BIND="$KIT/bind-public-cli-release-v145-next/bind"
python3 "$KIT/verify-scoped-kit.py"
"$BIND" project doctor
```

需要 Python 3；若命令报错、核验失败或显示不是 V145，请先停下，不修改清单、核心或文件来绕过检查。KIT 是当前真实工具包的目录，BIND 是里面的程序入口，之后不用每次输入长路径。

先查看示范程序和它的独立练习规则（只看，不建立工程）：

```sh
"$BIND" project new --standard bind-0.1 --template hello --describe
```

读过示范规则后，如果你确实接受它只作为自己的练习，再创建工程：

```sh
"$BIND" project new --standard bind-0.1 --template hello --directory "$HOME/bind-first-hello" --demo-policy hello-exact-v1
cd "$HOME/bind-first-hello"
"$BIND" project run
```

如果目录已经存在，请换一个尚不存在的新名字（创建命令与 cd 都换）。创建失败不要继续运行旧目录。结果中应看到 `hello bind`，这表示电脑确实执行了第一份示范程序，而不只是显示教程文字。其他字段是核验信息，第一次可以先不读。示范规则的接受不等于批准商业项目。

## 2. 自己写一个能算数的小程序

现在另建一个空练习文件夹，不要改工具包文件：

```sh
mkdir "$HOME/bind-my-first"
cd "$HOME/bind-my-first"
```

如果目录存在，另换一个新名字。用普通文本编辑器（不要用 Word）新建 `main.bind`，输入并保存：

```bind
def main(a: i64, b: i64) -> i64:
    if a < 0:
        return b
    return a + b
```

假设 b 是已有数量，a 是新增数量。a 为负数就不增加，否则相加。main 是函数名；函数像一个接收数据、交出结果的小盒子。i64 表示有范围的整数，if 表示“如果”，return 表示把结果交出去。空格缩进要照抄。

再建一个文件 `rules.bind`，单独写下你认为应该正确的答案，不要先看程序输出再抄答案：

```bind
case("negative", a=-2, b=5, expected=5)
case("zero", a=0, b=5, expected=5)
case("one", a=1, b=5, expected=6)
```

请电脑整理程序和规则：

```sh
"$BIND" project plan --text-source main.bind --rules-text rules.bind --review review.json
```

plan 是预览，还没有建立已接受工程。查看实际输出列出的规则；如果它们与你的三个正确答案一致，再复制输出里的完整 `start_command` 到终端执行。如果开头是 bind，就改成 `"$BIND"`，其余原样复制。start 会重新检查输入，并用原独立验证（Gate）实际核对每条规则。无需手写 JSON 或计算哈希。如果失败，请读错误并停下，不要改规则只为让程序通过。

成功后会有 `workspace.json`（工程所在位置）和 `pin.json`（当前已接受版本的票据）。它们由工具产生，而不是你手写。之后要修改程序，通过当前票据预览、复核、提交，得到新票据，而不是覆盖原票据。原始 main.bind 是初次草案，不会偷偷同步进已接受的对象图。

再新建 `input.bind`，填入：

```bind
args(a=1, b=5)
```

运行：

```sh
"$BIND" project run --pin pin.json --args-text input.bind
```

结果字段 `core.value` 应为 **6**。现在你亲手写完了第一个程序。全部练习无需手写 JSON、库锁或源码哈希。

这份文字练习在 [V144 第一次写 Bind 程序](bind-v144-docs/第一次写Bind程序.zh-CN.md) 曾经真实验证；当前 V145 保留普通入口，上面改成当前 BIND 路径。本页没有再次从空机器重放 V145。历史教程还有一个不改变答案的实际编辑练习，若用 V145 请保留开头设置的当前 BIND，不要把它换回旧版入口。

下一步：[多库和多文件入口](bind-v144-docs/START-HERE-V144.zh-CN.md)（历史 V144 验证） · [当前 V145 使用指南](bind-v145-docs/START-HERE-V145.zh-CN.md) · [双 CSV 报价实际研究示例](bind-two-csv-quote-example-research/README.zh-CN.md)（已有完整工具包后的进阶阅读，非已安装 job 命令）。

## 3. 如果你只有公开源码

仓库目前公开源码与更新器，不提供可直接下载安装的完整 V145 Release 资产。即使有 [V144→V145 增量更新器](bind-v145-scoped-checkpoint/README.zh-CN.md)，仍需要另行取得准确的完整 V144 和对应更新 ZIP，不能从空目录开始装。请勿把更新器当安装器。

**源码投影已实测 / 完整构建尚未验证：** [新的 Bind 源码学习入口](bind-source-local-bootstrap-draft/README.zh-CN.md) 适用于先准备正常完整 Git 克隆的 Linux x86-64 源码学习者。已在隔离无外网环境中，从已有的公开 Git 对象库精确生成 567 个文件（含原 97 项核心源码输入），并通过六项拒绝覆盖/缺失输入测试。只证明源码投影，不是完整 GitHub 冷启动或可运行安装；编译、首程序及独立样例 Gate 仍待真实验证。不要把源码 ZIP、投影目录或下述历史源码工具当成正式 V145 安装。

如果你是已经会自行编译的 Linux 开发者，可参考历史 V122 的明确本机源码构建路线。这个过程不是零基础安装教程，也不是把 V122 构建结果充当正式 V145：

1. 实际公开目录 `v24/bind-public-cli-release-v122-next/` 包含 [源码构建工具](bind-public-cli-release-v122-next/source_core_build.py) 和 [97项核心源码输入清单](bind-public-cli-release-v122-next/SOURCE-CORE-INPUTS.json)。真实源码需要 Linux x86-64、Python 3.11+、C11/C++20 编译器、make、POSIX shell、开发头、静态 zlib 库及编译链接工具。
2. 从你自己的真实源码 checkout 根目录运行 `python3 v24/verify-v122-source.py`，这个命令只核验原选定源码身份，不代表可执行安装或业务审批。核验失败就停下。
3. 历史 V122 工具注册了以下真实本机构建入口。示例假定 /usr/bin/gcc 和 g++ 是你的实际受信任编译器，且输出目录尚不存在：

```sh
export PYTHONDONTWRITEBYTECODE=1
export REPO="$PWD"
export BIND="$REPO/v24/bind-public-cli-release-v122-next/bind"
"$BIND" project source-local build --source-root "$REPO/v24" --cc /usr/bin/gcc --cxx /usr/bin/g++ --directory "$HOME/bind-local-core"
```

查阅返回的实际本机 attestation（构建证明）路径和准确摘要，按 [历史源码双库入门](bind-v116-source-local-text/README.md) 使用独立规则/显式库目录开始新的本机工程，或查阅 [真实 GCC12.2 历史验证与限制](bind-v115-source-local/GCC12-SOURCE-LOCAL.zh-CN.md)。本机工程和正式安装使用不同核心身份与票据，不允许替换或默默迁移。V145 公开源码目录没有对应源码构建清单/工具完整闭包，当前全新公开 checkout 的零基础一键安装尚未实测。本页不会承诺不存在的下载、一键安装或任意系统支持。
