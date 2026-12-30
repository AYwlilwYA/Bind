# 从零用文本建立普通工程

Bind 的程序仍只有一个权威对象图。初次编写的文本是草案，不是另一个持续同步的源码文件。独立业务规则由你单独写，不能让程序运行结果替代你要的规则。初始化和每次提交仍走原完整 Gate。

## 先跑最小工程

打开终端，设置你的实际安装目录：

```sh
export KIT="$PWD"
export BIND="$KIT/bind-public-cli-release-v115-next/bind"
"$BIND" project guide --topic start
mkdir "$HOME/my-bind-text"
cd "$HOME/my-bind-text"
cp "$KIT/bind-v150-text-bootstrap/examples/local/"*.bind .
"$BIND" project plan --text-source main.bind --rules-text rules.bind --review review.json
```

按输出完整阅读你的三个独立案例。它只生成审阅草案和精确审阅令牌，没有建立已接受工程。你决定接受这些规则之后，把输出的 start_command 整条复制执行（如果 bind 不在 PATH，将其开头 bind 换为 "$BIND"）。不用计算哈希，不用选择内部编辑器。成功后生成实际 workspace.json 和 pin.json，原草案保留但不是权威。

```sh
"$BIND" project run --args '{"a":2,"b":3}'
```

三个函数的示例结果为 10。

## 使用两库

```sh
cd "$HOME"
mkdir my-bind-two-libraries
cd my-bind-two-libraries
cp -a "$KIT/bind-v150-text-bootstrap/examples/locked-interval/." .
"$BIND" project plan --text-source main.bind --rules-text rules.bind --library-lock library.lock.json --library-dir library --review review.json
```

这里是已有 Interval + Ordered 的真实两库完整锁，应用直接调用 Interval.measure，且它明确传递依赖 Ordered。软件自己核对原精确锁、源程序图和原独立检查；锁不属于应用可随意编辑的代码。先看完整独立规则，明确接受才执行 start_command。

```sh
"$BIND" project run --args '{"items":[{"start":0,"end":5},{"start":3,"end":10}],"subtotal":8}'
```

应得到 amount 8、measure 的 Ok 值 10。这个示例使用 Param("measure_intervals", "items") 与 Returns("measure_intervals") 从已锁定的真实导出签名直接读取类型，Record(amount=i64, measure=Returns("measure_intervals")) 组合原类型。短写与旧长类型形成完全同一规范图/IR/锁/规则，真实新Gate3和运行已核验；不猜 Any 或符号/角色/闭包/未知类型。长写 main-long.bind 也保留。

## 改同一个工程的文本

权威建好后不用改原来 main.bind 草案。导出精确当前函数投影：

```sh
"$BIND" text view --workspace workspace.json --pin pin.json --definition 'App.Local@1::nonnegative' --output change.bind
```

把其中比较 subtotal < 0 的整数常量改为 1（同一非负整数函数逻辑）。其余投影、身份和内容保持原样。

```sh
"$BIND" text preview --workspace workspace.json --pin pin.json --definition 'App.Local@1::nonnegative' --text-file change.bind
```

检查实际原草案及返回的 token，再按同一精确输入提交并保存新的 Pin：

```sh
"$BIND" text commit --workspace workspace.json --pin pin.json --definition 'App.Local@1::nonnegative' --text-file change.bind --preview-token <RETURNED_TOKEN> --next-pin pin-r2.json
"$BIND" project run --pin pin-r2.json --args '{"items":[{"start":0,"end":5},{"start":3,"end":10}],"subtotal":8}'
```

接受成功时，返回的 head_program 是本次实际接受的新版本；program 原有历史含义保留。拒绝时不要把旧 program 当成新 Pin。若存好程序但新 Pin 文件发布失败，先读取明确的已接受版本和恢复提示，不要重复提交。旧 Pin 不会被自动覆盖。

当前普通默认文本投影支持精确一个同类型字面值、旧节点工程支持原一个表达式；并非任意文本/多处任意改动都自动转换。既有稳定节点、原签名编辑和更专业原操作继续使用同一个工程及版本。原独立规则改变必须另行独立审阅，不会因为文本的结果而自动调整。
