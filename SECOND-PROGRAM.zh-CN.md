# 会 Hello 以后：用一个库写实用程序

我们来把整数变成十六进制文字（例如 255 → ff）。这个功能常用于编号、日志和显示数据。你不需要自己实现换算算法。

前提：已按[第一课](LEARN.zh-CN.md)成功运行 Hello，正在 Bind 仓库根目录，仍用原 tools.json。若关闭过终端，把下面的 CTX 路径换成自己保存的 tools.json。始终用 ./bindlang，不要裸用 Bash 自带的 bind。

## 1. 找库，看懂草案和规则

```bash
REPO="$(pwd -P)"
CTX="$HOME/MyFirstBind/tools.json"
EXAMPLE="$REPO/v24/bind-public-library-current-stage-research/radix-plan-example"
SECOND="$HOME/MyIdentifierBind"
mkdir "$SECOND"
./bindlang --context "$CTX" libraries --catalog radix-26 find Bind.Int.Radix
cat "$EXAMPLE/main.bind" "$EXAMPLE/rules.bind"
```

如果 mkdir 报目录已存在，另选新目录，不覆盖。查询应找到 Bind.Int.Radix@1 和 format。1 是库的版本；选择目录只是查找库，不自动使用任何库。

草案第一行 use 引用这个确定版本的库，函数 identifier 接收 value（整数）和 radix（进制，16 表示十六进制），把二者交给库计算。rules.bind 独立写出了三个正确结果：255/16 应得 ff，最小负整数也能正确转换，基数37应返回错误。你可以读这两个小文件，先不需要理解完整类型描述。

## 2. 先检查，再明确接受

```bash
PROJECT="$SECOND/project"
./bindlang --context "$CTX" plan \
  --text-source "$EXAMPLE/main.bind" --rules-text "$EXAMPLE/rules.bind" \
  --directory "$PROJECT" --review "$SECOND/review.json" \
  --package App.Identifier --entry identifier \
  --library-dir "$REPO/v24/bind-int-radix-library" \
  --library-lock "$EXAMPLE/radix.lock.json"
```

这里的锁文件明确固定库版本和内容；无需复制26个库。plan 成功只表示检查和生成审核文件，不是批准。确认三条独立预期是你要的结果，才执行：

```bash
./bindlang --context "$CTX" start \
  --review "$SECOND/review.json" \
  --review-sha256 "$(sha256sum "$SECOND/review.json" | cut -d ' ' -f1)" \
  --directory "$PROJECT" --accept-reviewed-rules
```

成功后 project/program.sqlite 是真正程序图，locator.json 是定位文件，pin.json 是这次接受的版本票据。它们由工具创建，不用自己写，也不要手动修改。

## 3. 运行并查看真实程序

```bash
bl() { "$REPO/bindlang" --context "$CTX" --locator "$PROJECT/locator.json" --pin "$PROJECT/pin.json" "$@"; }
printf '%s\n' '{"value":255,"radix":16}' > "$SECOND/input.json"
bl run --args-file "$SECOND/input.json"
```

input.json 只装本次运行的输入，不是代码。实际输出中 core.value 为 {"case":"Ok","value":"ff"}。现在可以改输入里的两个数字再运行，程序图本身保持不变。

以后要改的是图里的对象，而不是第一步的旧草案。先查询：

```bash
bl graph defs
bl graph ports 'App.Identifier@1::identifier'
bl graph refs 'Bind.Int.Radix@1::format'
```

真实查询显示一个自己的函数和一个库函数、两个整数输入端口，以及调用该库的节点。读取 refs 返回的 call_node_id，再运行 bl graph node 实际编号（本次实测是 N3；不要假设所有工程都相同）。它会显示该节点的调用目标、输入关系及指纹。

要修改功能时，按[图编辑练习](EXAMPLES.zh-CN.md)提出局部修改→预览→独立规则检查→提交。只在成功后使用工具生成的新 Pin，不要重写数据库或整个草案。

**出了错怎么办？** plan 报错先读错误、核对库版本/路径及规则，不执行 start；E_STALE 表示 Pin 已旧，重新选择实际当前 Pin；E_VALIDATOR 表示独立规则拒绝修改，旧版本仍保留。有限规则通过不等于所有输入都被证明正确。

想做更实际的业务？继续[订单批次重复统计](v24/bind-public-library-current-stage-research/examples-order-batch/README.zh-CN.md)，整理重复订单ID、次数和原始位置。该库已公开源码，但还不在26项候选目录；这个示例直接指定 v24/bind-sequence-unique-i64-library 及随附精确 lock.json，不需要更换学习工具或默认目录。运行时仍把输入写入自己的 input.json，再传 --args-file。
