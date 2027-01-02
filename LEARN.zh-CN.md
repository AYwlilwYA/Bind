# 从零开始：写出你的第一个 Bind 程序

**不用懂编程、JSON 或图数据库。** 你只需要能复制命令、输入文字，并知道自己希望程序得到什么结果。全文使用仓库根的一个工具：`./bindlang`。

Bind 有一个与普通语言不同的地方：起初可以写几行可读文字；接受新程序后，真正的程序是带稳定身份的图。以后修改的是图里的某个对象，而不是重新写整个文件。

## 1. 准备工具（只做一次）

目前公开源码路径适用于 Linux x86-64，也可用相应的 Windows WSL2 Linux 环境。需要 Git、Python 3.11+、GCC/G++ 14.2、make、patch、zlib 开发文件以及至少 2 GiB 可用空间。它不是 Windows 原生安装包。

打开终端（输入命令的窗口）。如果你使用 Debian 13 且还缺构建依赖，可先自行安装：

```bash
sudo apt install git python3 gcc-14 g++-14 make patch zlib1g-dev
```

其他 Linux 发行版按对应软件包安装，不要修改系统默认编译器。接下来一行一行复制执行：

```bash
git clone https://github.com/AYwlilwYA/Bind.git
cd Bind
REPO="$(pwd -P)"
LEARN="$HOME/BindCurrent-New"
/usr/bin/gcc-14 --version
/usr/bin/g++-14 --version
```

确认两个编译器均为 14.2。如果实际安装在别的路径，先验证版本，再替换下面的路径。选择尚不存在的新学习目录，不覆盖旧工程。

```bash
./bindlang setup --directory "$LEARN" --cc /usr/bin/gcc-14 --cxx /usr/bin/g++-14
```

已经实际构建过可信的旧 V180 学习根时，可以改用 `./bindlang setup --directory "$LEARN" --legacy-learning "$HOME/BindLearn180"`，但不要两次都执行。没有旧环境就使用前一条。等待工具准备通过，不要因中途报错继续执行后面的命令。失败时先看错误、编译器和空间，另选全新目录重试；不要删已有工程或伪造构建证明。

注意：Bash 本身有一个叫 `bind` 的命令，不是我们的语言。始终用仓库根 `./bindlang`。

创建一个专门放你自己程序的目录，并选择实际准备好的工具：

```bash
DEMO="$HOME/MyFirstBind"
mkdir "$DEMO" && \
  (set -C; ./bindlang context --repo "$REPO" --learning "$LEARN" > "$DEMO/tools.json") && \
  ./bindlang --context "$DEMO/tools.json" tool-info
```

这里的 tools.json 只是告诉工具用哪个学习目录，不是源代码或授权。只有输出 `"ok": true` 才继续。若目录已存在，请另选名字，不覆盖。关闭终端后需要重新设置这些变量并回到同一仓库。

## 2. 写两行代码

用任意文本编辑器新建 `$DEMO/main.bind`，输入下面两行，保留第二行前的四个空格。也可以直接从终端复制整段：

```bash
(set -C; cat > "$DEMO/main.bind" <<'BIND'
def main(message: text) -> text:
    return message
BIND
)
```

- 第一行说：建立一个叫 main 的函数，接收一段文字 message，结果也是文字。
- 第二行说：把收到的文字原样返回。

现在程序应该能返回“Hello, Bind!”。独立写下什么结果才算对，而不是让程序自己给自己打分：

```bash
(set -C; cat > "$DEMO/rules.bind" <<'BIND'
case("greeting", message="Hello, Bind!", expected="Hello, Bind!")
case("empty", message="", expected="")
BIND
)
```

第一条要求收到问候语时返回问候语；第二条要求收到空文字时返回空文字。

## 3. 检查、接受、运行

```bash
PROJECT="$DEMO/project"
./bindlang --context "$DEMO/tools.json" plan \
  --text-source "$DEMO/main.bind" --rules-text "$DEMO/rules.bind" \
  --directory "$PROJECT" --review "$DEMO/review.json"
```

这一步只检查草案和规则，不建立已经接受的程序。阅读实际输出和刚才的两条规则；确认结果是自己要求的，才执行下一段。审核文件的 SHA-256 是本次审核的指纹，不能换成其他项目或旧审核的指纹。

```bash
REVIEW_SHA="$(sha256sum "$DEMO/review.json" | cut -d ' ' -f1)"
./bindlang --context "$DEMO/tools.json" start \
  --review "$DEMO/review.json" --review-sha256 "$REVIEW_SHA" \
  --directory "$PROJECT" --accept-reviewed-rules
```

成功后，项目有自己的程序图和版本票据 Pin。把这个已接受的项目作为你的明确操作对象：

```bash
(set -C; ./bindlang --locator "$PROJECT/locator.json" --pin "$PROJECT/pin.json" \
  context --repo "$REPO" --learning "$LEARN" > "$DEMO/project.json")
printf '%s\n' 'args(message="Hello, Bind!")' > "$DEMO/input.bind"
./bindlang --context "$DEMO/project.json" run --args-text "$DEMO/input.bind"
```

实际结果在输出的 `core.value` 中，应为 `"Hello, Bind!"`。成功了：你刚写出了一个有独立规则的 Bind 程序。把输入文件中的文字换成自己的名字再运行，它应该原样返回新文字。

## 4. 自己写一个计算程序

现在另建一个全新的目录，沿用之前的工具 context：

```bash
SECOND="$HOME/MySecondBind"
mkdir "$SECOND"
```

用编辑器保存以下程序到 `$SECOND/main.bind`：

```bind
def main(a: i64, b: i64) -> i64:
    return a * b
```

i64 表示整数。a 和 b 代表两个输入。星号表示乘法。你自己先算出结果，再把独立规则保存到 `$SECOND/rules.bind`：

```bind
case("small", a=2, b=3, expected=6)
case("negative", a=-4, b=7, expected=-28)
case("zero", a=0, b=0, expected=0)
```

同样先检查（注意这里仍使用原 tools.json，但输出都是新目录）：

```bash
./bindlang --context "$DEMO/tools.json" plan \
  --text-source "$SECOND/main.bind" --rules-text "$SECOND/rules.bind" \
  --directory "$SECOND/project" --review "$SECOND/review.json"
```

确认自己写的三条规则后，才执行接受和运行：

```bash
REVIEW_SHA="$(sha256sum "$SECOND/review.json" | cut -d ' ' -f1)"
./bindlang --context "$DEMO/tools.json" start \
  --review "$SECOND/review.json" --review-sha256 "$REVIEW_SHA" \
  --directory "$SECOND/project" --accept-reviewed-rules
(set -C; ./bindlang --locator "$SECOND/project/locator.json" --pin "$SECOND/project/pin.json" \
  context --repo "$REPO" --learning "$LEARN" > "$SECOND/project.json")
printf '%s\n' 'args(a=23,b=19)' > "$SECOND/input.bind"
./bindlang --context "$SECOND/project.json" run --args-text "$SECOND/input.bind"
```

实际得到 437。你现在能独立写出一个自己的程序、给出正确条件并运行；你也可以写别的计算。这里使用新草案只是为了建立另一个独立程序，不会覆盖第一个已接受程序。

## 5. 以后怎么改程序（图，而不是文件）

刚才的 main.bind 只负责新建程序。接受之后，编辑旧草案不会自动修改实际程序；真正的主体是已接受的对象图。先查询它的定义和端口：

```bash
./bindlang --context "$DEMO/project.json" graph defs
./bindlang --context "$DEMO/project.json" graph ports 'App.Local@1::main'
```

这里的函数名来自你刚建立的简单项目实际定义；其他工程要用自己的实际查询结果。图中每个节点可以有稳定身份，用来查找、连接、编辑和检查。**已有项目不要全量重写文本、JSON 或 SQLite。**

人可以用[图形工作台](STUDIO.zh-CN.md)；AI 或高级用户可以用[图优先操作教程](v24/bind-current-wrapper/README.zh-CN.md)与[实际图编辑引导](v24/bind-graph-guide/README.zh-CN.md)。这就是局部修改的安全顺序：

1. 查当前图中的真实节点、端口和调用关系。
2. 只提出需要的一个或一组明确修改。
3. 预览，检查类型和独立规则；明确接受后再提交。
4. 如果规则不通过，旧版本仍保留。成功才使用新 Pin。

本机同一统一入口已经实际验证：单模块 Hello 的两条独立规则及运行、乘法新程序三条独立规则及实际结果 437、另一个加法图的三条独立规则；按实际节点身份把乘零项里的 0 改为 1，预览成功但提交被 E_VALIDATOR 拒绝；把乘零项里 17 改为 18，原三条规则通过才发布 r2，实际结果 42，旧 Pin E_STALE。该例只证明这些受支持操作，不证明所有输入和任意编辑。

## 接下来

- [会 Hello 以后：用一个库写实用程序](SECOND-PROGRAM.zh-CN.md)

- [语言速查：变量、数据、分支、循环、库](LANGUAGE-REFERENCE.md)
- [查找和准备路径、时长、UTC 等实用库](v24/bind-public-library-current-stage-research/FOUNDATIONS.zh-CN.md)
- [JSON 结构校验与固定字段更新](v24/bind-public-library-current-stage-research/JSON-VALIDATION.zh-CN.md)
- [明确授权读取项目文件](v24/bind-toolsets/READONLY-FILE-ENTRY.zh-CN.md)（源码工具可选路径，不是第一课前置条件）
- [让 AI 直接操作程序图](AI-START.md)
- [图形工作台](STUDIO.zh-CN.md)
- [当前公开工具及实际范围](CURRENT-TOOLS.md)

以上是公开源码学习入口，不是完整正式编译器安装。当前实测使用真实先前本机构建核心，新工具 setup 的核心构建依赖详见[旧版完整构建说明](LEARN-LEGACY.zh-CN.md)。已有旧 V180 学习项目继续使用[原第一课和原命令](LEARN-LEGACY.zh-CN.md)，不迁移、不覆盖。内部设计、版本历史与独立审查材料不是你写第一个程序的先修知识。

## 多人一起改同一张图

如果另一个人或 AI 比你先提交，你的旧版本票据可能报 E_STALE。这是正常的保护。先重新取得真实的新版本，查原来的节点；不同节点且原指纹未变，可以重新预览；同一个节点已经改过，需要先商量，不能强行覆盖。详细实操见[多 AI 同图小提交](v24/bind-g03-same-graph/README.zh-CN.md)。
