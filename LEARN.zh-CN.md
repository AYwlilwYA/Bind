# 你的第一个 Bind 程序

你不需要先懂图数据库、编译器或者 JSON。先写两行代码，告诉 Bind 什么结果算对，再运行。下面只有一个学习工具入口。

## 1. 准备工具（只需一次）

需要 Linux x86-64（Windows 可用合适的 WSL2）、完整 Git、Python 3.11+、GCC/G++ 14.2、交互终端，以及至少 2 GiB 可用空间。在终端中执行：

```bash
git clone https://github.com/AYwlilwYA/Bind.git
cd Bind
python3 -I -S -B learn.py --directory "$HOME/BindLearn" setup
```

该命令从已核验的公开源码构建本机核心、检查兼容用例和源码身份，不安装正式工具包，也不会替你批准任何程序。构建需要一些时间。如果空间不足或编译器不合适，它会明确停止；不跳过真实构建检查。目录必须全新，请勿覆盖已有项目。

## 2. 第一个程序：你好，Bind

```bash
python3 -I -S -B learn.py --directory "$HOME/BindLearn" new hello
```

打开 `$HOME/BindLearn/hello/main.bind`。内容只有两行：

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
python3 -I -S -B learn.py --directory "$HOME/BindLearn" plan hello
python3 -I -S -B learn.py --directory "$HOME/BindLearn" accept hello --accept-reviewed-rules
python3 -I -S -B learn.py --directory "$HOME/BindLearn" run hello --message "Hello, Bind!"
```

只在检查通过、且你认可这些规则后执行 accept。最后应看到结果 `"Hello, Bind!"`。你也可以把最后的文字换成自己的名字。

## 3. 自己写一个加法程序

```bash
python3 -I -S -B learn.py --directory "$HOME/BindLearn" new sum
```

打开 `$HOME/BindLearn/sum/main.bind`，试着自己写这两行（保留缩进）：

```bind
def main(a: i64, b: i64) -> i64:
    return a + b
```

这里 a、b 是两个整数，i64 指定它们的类型。return 后面是程序要返回的计算结果。

`rules.bind` 中有三条独立检查，例如输入 2 和 3，期望 5。你也可以在未接受的草案中增加自己的输入及数学上正确的期望值，再计划：

```bash
python3 -I -S -B learn.py --directory "$HOME/BindLearn" plan sum
python3 -I -S -B learn.py --directory "$HOME/BindLearn" accept sum --accept-reviewed-rules
python3 -I -S -B learn.py --directory "$HOME/BindLearn" run sum --a 23 --b 19
```

预期结果是 42。换成自己想计算的两个整数试试。现在你已经能够写、检查和运行自己的第一个程序了。

## 4. 为什么 Bind 和普通文本编程不同（可选）

接受草案后，真正的程序保存在程序图中。文本是入口，不是需要 AI 反复重写的真相来源。先看图结构：

```bash
python3 -I -S -B learn.py --directory "$HOME/BindLearn" graph sum
```

这个命令只显示定义、端口和稳定节点编号。原来的加法程序保持简单，不修改它。下面另建一个**可选的图编辑练习**：

```bash
python3 -I -S -B learn.py --directory "$HOME/BindLearn" new edit
python3 -I -S -B learn.py --directory "$HOME/BindLearn" plan edit
python3 -I -S -B learn.py --directory "$HOME/BindLearn" accept edit --accept-reviewed-rules
python3 -I -S -B learn.py --directory "$HOME/BindLearn" graph edit
```

这个新练习计算 `a + b + 0 * 17`，也就是原来的加法（乘以零的部分不影响结果）。它有相同的三条独立加法规则，先检查并接受。现在故意把乘数 0 改成 1：

```bash
python3 -I -S -B learn.py --directory "$HOME/BindLearn" edit-preview edit --kind wrong
python3 -I -S -B learn.py --directory "$HOME/BindLearn" edit-commit edit --kind wrong --accept-example-edit
```

这个局部修改能通过类型检查，但会让结果多出 17，所以原来的独立规则会拒绝（E_VALIDATOR），程序仍保持原来版本。再把乘以零的 17 改成 18；结果不变，门禁应允许一个新版本：

```bash
python3 -I -S -B learn.py --directory "$HOME/BindLearn" edit-preview edit --kind neutral
python3 -I -S -B learn.py --directory "$HOME/BindLearn" edit-commit edit --kind neutral --accept-example-edit
python3 -I -S -B learn.py --directory "$HOME/BindLearn" run edit --a 23 --b 19 --pin "$HOME/BindLearn/edit/neutral-next-pin.json"
```

接受修改后，要使用新版本票据 Pin。旧票据不再能操作当前版本。这不是证明所有输入正确：只有你实际写下并通过的独立规则提供有限的验证证据。不要删除票据、改数据库或绕过规则。

已经拥有**自己此前实际构建、可信的本机核心证明**时，可以使用 setup 的 `--existing-attestation` 和 `--existing-attestation-sha256` 参数，避免重复构建。必须使用真实构建时的 attestation.json 及自己审阅的 SHA-256；学习工具仍核验 97 个原始构建输入，原检查器也会核验核心。不要从不可信网络下载证明或编造 SHA。

**实际验证范围：** 启动器从公开 Git 全新投影 513 个精确源码文件，复用自己此前真实构建的本机核心，完成 26 次实际操作（11 次独立规则检查、5 次保存后运行），包括问候语、自己的加法结果 42、错误修改拒绝及正确小修改提交。默认新建核心沿用此前真实验证过的构建器；本次启动器复验没有重复全量核心构建。

本页介绍公开源码学习路线，不含正式安装或原生/宿主授权。正式接口、版本历史、构建详情与内部测试记录另见开发文档，不需要先阅读它们才能开始学习。
