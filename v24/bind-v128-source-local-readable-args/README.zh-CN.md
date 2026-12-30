# V128：运行本机源码工程，直接写可读输入

之前需要准备 JSON 输入文件。现在同一条原命令可选可读数据文件；这不是第二种程序源，不增加 Bind 0.1 语言规则，不改变原图、规则、编译核心、Pin 或权限。

## 已经有自己的本机源码工程？

按 [本机源码构建](../bind-v115-source-local/README.md) 和 [文本创建双库练习](../bind-v116-source-local-text/README.md) 建立自己的工程，独立审阅业务规则，原 Gate 通过才有真实接受版本。使用明确原 locator 和已接受的本机 Pin，不选择其他来源官方 Pin 或猜最新版本。

示意：若自己的原函数定义确实有 items 与 subtotal 两个参数，可在工程之外的普通输入文件 input.bind 写：

```text
args(
    items=[],
    subtotal=0
)
```

这只是数据；不需要改写原程序、生成需手工填写的 JSON，或再批准规则。实际函数接受的参数名称和类型由原图核实。无参数可写 args()，不允许猜不存在的参数。

```bash
"$BIND" project source-local run \
  --locator project/locator.json --local-pin project/pin.json \
  --args-text input.bind
```

原 --args-file JSON 路径完全保留，两者必须选择一个，不能混用。支持原字面量读入器的数据范围：负整数、布尔、文字、None、列表与字符串键记录/Map，最终仍由原真实运行类型检查决定。不执行 Python；不允许函数调用、变量、表达式、位置参数、展开、重复键、多语句、Unicode 隐藏别名、浮点或字节字面量。顶层参数名必须为显式简单 ASCII，最多256项，原始文本及派生规范数据最多1MiB，数据嵌套最多32，原 AST 节点最多20000。原 JSON 文件上限及语义不改。

这条运行路径的新回执区分 args_input_format、args_text_raw_sha256、args_canonical_json_sha256 和原 args_sha256；文本原字节与派生规范数据的摘要不是一回事。运行不写 Store、不授予任何主机许可或原生编译权限。

## 怎样取得这个源码入口

这是对 V122 基础源码五个精确既有模块的附加投影，不是新完整安装。完整真实运行需要原可信源码本地构建证明、原本机核心、原全部实际 CLI 源/组件和原已接受工程。先保留原安装不动，按原源码说明在独立新源码投影准备全部原精确模块，再将本目录 cli_payload/ 下五个文件一起放入该投影自己的 active CLI 同目录（实测目录名为 bind-public-cli-release-v122-next），不得只换一个模块、覆盖正在使用的旧工具或假造 formal manifest。依赖与原/新文件身份见 [精确清单](DEPENDENCY-SCOPE.json)。此增量不包含完整运行时或完整源构建包；上一版 V123/V124/V125/V126/V127 独立附加入口依旧原样保留，不会因这五文件自动合并。

确认该隔离投影的真实入口之后，可以先实际查看注册参数：

```bash
"$BIND" project guide --route project/source-local/run --limit 8
```

真实源码导航可列出 --args-file 与 --args-text 必须互斥，并明确 source_preview:true、installation_verified:false；不是当前本机核心已经安装或工程获批的证明。没有原完整精确组件时先停，不手工修改校验摘要。普通已安装 project run 的 JSON --args/--args-file 与其他普通工程/host/effect 路径不在这次变更内。

## 本次真实验收

同一自有 V117 本机双库已接受 r2，旧 JSON 和新文字各运行3次（共6次），结果、真实 checked IR、原图/实际 Pin 与步数分别一致：

| 有效输入类别 | 实际金额/区间结果 | 步数（两路径相同） |
|---|---|---:|
| 零区间 | 0 / Ok(0) | 130 |
| 重叠区间 | 8 / Ok(10) | 585 |
| 不相交区间 | 10 / Ok(5) | 627 |

新回执原始文本与规范数据摘要独立核对；两项既有 V117 实际完整旧 JSON 回执也完全相同，第三项仅声明此次旧 JSON 与文字运行语义一致，不声称另一份历史完整回执比对。实际21个负例分别以 E_TEXT、E_INPUT、E_TYPE、E_RESOURCE 或 E_STALE 拒绝：位置参数、嵌套重复/展开、调用/表达式、错误/缺失/额外参数、Unicode别名、深度/大小、两项或未选输入、旧 Pin、符号链接等。原 authority 文件原始身份不变，无新 Store、批准、host 权限或 native。

最初源码投影因缺一个已存在的精确 V119 模块而在分派前失败，随后只补该原模块，五个候选源码不改。另一个测试 harness 误认为参数拒绝只从 stderr 输出，核对原实际 JSON 拒绝后修正测试认知；没有改变原候选。以上是真实独立本机核心的受限源码投影验收，不是正式完整安装、任意类型/宿主能力、原生编译或跨环境保证。
