# 第一次写 Bind 程序

**不需要懂其他编程语言。** 这里使用已经校验过的 Bind V144 Linux x86-64 工具包，不需要自己编译，也不需要装库。Windows 原生运行尚未验证。

## 1. 建立练习目录

在解压后的工具包根目录打开终端，逐行复制：

    export KIT="$PWD"
    export BIND="$KIT/bind-public-cli-release-v144-next/bind"
    python3 "$KIT/verify-scoped-kit.py"
    "$BIND" project doctor
    mkdir "$HOME/bind-my-first"
    cd "$HOME/bind-my-first"

如果练习目录已存在，换一个新的名字，不要覆盖旧工程。终端是给电脑输入操作指令的地方。

## 2. 写你的第一个程序

用任意文本编辑器新建 main.bind，写入：

    def main(a: i64, b: i64) -> i64:
        if a < 0:
            return b
        return a + b

这段程序表示：已有数量 b，新增数量 a；若 a 是负数，就不增加。否则把两数相加。

- main 是函数名。函数就像一个接收输入、给出结果的小盒子。
- a、b 是两个输入，i64 表示整数。
- if 表示「如果」；缩进去的那一行只在条件成立时执行。
- return 表示把结果交出去。

电脑不一定知道你的意思，所以再新建 rules.bind，写下你独立确定的三个正确答案：

    case("negative", a=-2, b=5, expected=5)
    case("zero", a=0, b=5, expected=5)
    case("one", a=1, b=5, expected=6)

这些是你的练习规则，不是程序执行后反过来抄的答案。

## 3. 检查并运行

    "$BIND" project plan --text-source main.bind --rules-text rules.bind --review review.json

这一步不会建立已接受的程序。阅读输出中的三条规则；确认它们就是你要的答案后，复制实际输出的完整 start_command 到终端执行。如果命令开头是 bind，就改成 "$BIND"，其余原样复制。无需自己计算哈希。

三条规则都通过后，工具会生成 workspace.json 和 pin.json。Pin 是这个程序当前版本的票据，不用你手写它。

用下面命令检查已接受程序：

    "$BIND" check --standard bind-0.1 --workspace workspace.json --pin pin.json

新建 input.bind：

    args(a=1, b=5)

运行它：

    "$BIND" project run --pin pin.json --args-text input.bind

输出中的 core.value（结果字段）应为 **6**。你现在已经亲手写完并运行了第一个 Bind 程序；不必手写任何 JSON、库锁或源码哈希。

## 4. 试着修改一次

建立工程后，应从已接受的程序导出可审阅的文本草案，不是直接修改原 main.bind 来覆盖工程。

    "$BIND" text view --workspace workspace.json --pin pin.json --definition App.Local@1::main --output change.bind

打开生成的 change.bind，把比较条件中的 < 0 改成 < 1；其余文字、缩进、标记都不要改。整数 a=0 时，两种写法都返回 b，所以这次修改不改变规则规定的结果。

    "$BIND" text preview --workspace workspace.json --pin pin.json --definition App.Local@1::main --text-file change.bind

这只是预览。核对修改后，从真实输出复制 preview_token，替换下面的“实际令牌”字样（不要自己编造）：

    "$BIND" text commit --workspace workspace.json --pin pin.json --definition App.Local@1::main --text-file change.bind --preview-token 实际令牌 --next-pin pin2.json
    "$BIND" project run --pin pin2.json --args-text input.bind

三条规则仍全部通过，所以产生第二版；输出仍是6。pin2.json 是这次接受的新版本票据，旧 pin.json 不会被覆盖。

如果把阈值继续改成2，输入 a=1 的答案就会错：原本正确6，现在变5。用 pin2.json 导出新草案，预览再尝试提交时，原业务规则会返回 E_VALIDATOR，旧接受版本不变。不要为了让程序通过而修改独立答案。

**实际验证范围**：同一 Linux x86-64 V144 正式候选安装上，此练习两个接受版本均实际通过三条规则；两版共六个原源码/独立 IR 输入结果一致，旧 JSON 输入与可读输入的完整原运行回执一致。后续工具收据须匹配实际安装。当前可读无库输入限定原普通纯静态标量默认函数和单 value 出口；不代表任意 Python 表达式执行、所有类型或 Windows 已支持。
