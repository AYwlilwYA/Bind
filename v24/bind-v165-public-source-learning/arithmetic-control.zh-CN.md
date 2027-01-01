# Bind 单文件草案运算与流程速查（V166 正式 / V165 公共源码本机）

这是创建 Bind 程序图的文字记法，不是 Python。已有工程仍以稳定 DefID/PortID/NodeID 为权威，先查当前 Pin 和局部图，预览再经独立规则提交；不要重写整份图 JSON。

## 运算与赋值（两个路线共用同一解析器）

- `a+b`、`a-b`、`a*b`：明确 i64 算术；溢出时报 `E_OVERFLOW`。普通变量取负写 `0-a`，负常量可以写 `-7`。
- `div(a,b)` 和 `a/b` 均为 i64 向零截断，不是浮点；`div(-7,3)=-2`。原 `mod(a,b)` 的余数同被除数符号：`mod(-7,3)=-1`。
- `a//b` 和 `a%b` 是新单文件文字入口生成的普通图辅助定义：floor 商和与之配对的余数。例 `-7//3=-3`、`-7%3=2`，`7//-3=-3`、`7%-3=-2`。不是新 primitive。零除数在这些路径上均拒绝 `E_DIV_ZERO`。
- `min(a,b)`、`max(a,b)` 恰好两个位置 i64 参数；先各求值一次再比较。不是任意数量或列表版 Python min/max。不支持隐式浮点。
- `x=0` 创建函数内局部绑定，`x=x+1` 或 `x+=1` 更新。允许 `+= -= *= /= //= %=`；`x:i64=0`、bool/text/unit 标注仅首次、顶层、带初始化的局部标量，每次写入都经类型检查。函数参数不可直接重绑定，先 `x=arg`。不支持多个目标、解包、字段就地赋值；集合修改使用原 `put`。
- `if/else`、`while`、循环体内 `break/continue` 存在。条件要求 bool。fresh text 不接受 Python for/range、while-else、任意 goto。
- `return x if c else y` 或 `v=x if c else y` 只执行选中分支；目前只允许完整返回式或局部绑定右侧，不任意嵌入别的表达式。`select(c,x,y)` 是 eager 原语，不可用它躲开可能零除的分支。

## 可直接使用的算术例（原 V157 已有独立 Gate3 + saved-run3）

main.bind：

```bind
def main(a: i64, b: i64, n: i64) -> i64:
    total: i64 = 0
    i: i64 = 0
    while i < n:
        total += i
        i += 1
    q = 0 if b == 0 else a // b
    r = 0 if b == 0 else a % b
    t = 0 if b == 0 else a / b
    return total + q + r + t + min(a, b) + max(a, b)
```

rules.bind（独立预期，不从编译器结果反生）：

```bind
case("negative", a=-7, b=3, n=5, expected=3)
case("positive", a=7, b=3, n=4, expected=21)
case("zero-safe", a=7, b=0, n=3, expected=10)
```

## 可直接使用的有限结果与提前退出例（原 V155 已有独立 Gate3 + saved-run3）

main.bind：

```bind
def choose(x: i64) -> Type({"sum": {"Error": "text", "Ok": "i64"}}):
    if x < 0:
        return variant({"sum": {"Error": "text", "Ok": "i64"}}, "Error", "negative")
    return variant({"sum": {"Error": "text", "Ok": "i64"}}, "Ok", x)

def main(x: i64, n: i64) -> Record(value=i64, count=i64):
    count = 0
    while count < n:
        if count == 3:
            break
        count += 1
    result = choose(x=x)
    match result:
        case Exit("Ok", payload):
            return {"value": payload, "count": count}
        case Exit("Error", _):
            return {"value": -1, "count": count}
```

rules.bind：

```bind
case("early", x=5, n=10, expected={"value": 5, "count": 3})
case("natural", x=-1, n=2, expected={"value": -1, "count": 2})
case("empty", x=0, n=0, expected={"value": 0, "count": 0})
```

`Exit("Tag", binder)` 是穷尽有限和类型的匹配写法，不是 Python 类。每个 case 的 payload 必须是新局部名或 `_`；不允许 guard、通配所有结果、复杂解构，漏分支由原 checker 拒绝。

**重要区分**：以上 fresh text 用 `Type({"sum":...})` + `variant(...)` 创建有限结果值，再 match。既有真实图可能另有原生静态多出口表 `exits`，其阅读投影会显示 `-> Exits({...})` / `return exit_value("Tag", value)`。当前 fresh parser 不接受这两个构造，也不能通过文字假造或更改既有出口表。既有图须走显式支持的结构编辑入口，现有投影只保留已存在的出口 ID 并可依原范围编辑其值。不要把两套概念混淆。

## 两个入口

正式 V166 安装：在一个新建的普通工作目录内，设 `BIND` 为真实已验证安装的绝对路径（Bash 有同名内置命令，勿用裸 bind），保存同目录 main.bind/rules.bind。

```sh
"$BIND" project plan --text-source main.bind --rules-text rules.bind --review review.json
# 仔细检查独立 rules 与回显的完整 start_command；明确认可后执行该命令。
"$BIND" project run --pin pin.json --args '{"a":-7,"b":3,"n":5}'
# 第二个例子的参数为 {"x":5,"n":10}，非同一工程或同一输入。
```

public V165 已真实本机构建（实际 attestation，非官方引擎替代）：设 `BIND` 为公开源码实际入口绝对路径，`ATT` 为自己原 builder 生成的 attestation.json，`ATT_SHA` 为其原实际 build receipt 的摘要；另在源目录之外创建独立草案目录。无 use 时需要明确现有空的库目录。

```sh
mkdir empty-libraries
"$BIND" project source-local plan --text-source main.bind --rules-text rules.bind \
  --attestation "$ATT" --attestation-sha256 "$ATT_SHA" \
  --library-dir empty-libraries --review review.json --directory project
# 认可独立规则后运行返回的完整 start_command。
# a/b/n 例：另存 args.bind，内容 args(a=-7,b=3,n=5)
"$BIND" project source-local run --locator project/locator.json --local-pin project/pin.json --args-text args.bind
```

两例要用不同新目录/工程，old graph 不迁移。不应使用 source-local 的本机证明冒充正式原生工具链。以上算术/匹配实例有历史真实原始回归记录；当前 V166/V165 parser 文件 SHA 一致。此外，本版已在 V165 公开本机学习与 V166 正式新建工程实际复验五个独立规则和各五次运行；负数、匹配与循环见下方完整例子。

## 完整实例：同一程序验证两种入口

[main.bind](arithmetic-example/main.bind) 与 [rules.bind](arithmetic-example/rules.bind) 包含整除、负数余数、最小最大值、赋值、循环提前退出与 finite Sum 结果。复制两份文件及 [五个可读参数文件](arithmetic-example/) 到一个新的目录。按上述相应入口由你自己创建程序图和批准这组固定合成规则后运行。

正式 V166 的这个**记录返回值**工程，要用 `project run --pin pin.json --args '{"a":-7,"b":3,"n":8}'` 这样的显式 JSON 参数（用 rules.bind 中相应输入）；其 `--args-text` 只接受有限标量根，本例返回记录会报 E_SCOPE，不能说已通用。V165 公开学习的 source-local run 可以直接使用附带 .args.bind 参数文本。

两条实际路径的五条 Gate 及五次独立执行均匹配独立值。公开本机缺失一个 match 分支实际拒绝 E_MATCH，fresh Exits 拼法实际拒绝 E_TEXT。无全部输入或正式原生证明。
