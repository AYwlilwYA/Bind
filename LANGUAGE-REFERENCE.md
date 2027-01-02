# Bind 语言速查：编写新草案与修改已有图

**不是 Python。** Bind 的程序主体是带稳定定义、节点、端口身份的图；下面的文字只是创建新图的草案语法、阅读投影的记法。已有项目请先查局部图、读取当前 Pin、预览一项语义变更，再由独立业务规则检查后提交。不要整份重写 JSON 或文字，也不要用 Python 执行这些示例。

第一次使用：[零基础第一课](LEARN.zh-CN.md) · [AI 图开发入口](AI-START.md) · [当前工具](CURRENT-TOOLS.md)。命令始终使用已经确认的绝对路径 `"$BIND"`，因为 Bash 自带同名 `bind`。

## 新建单文件时可以直接用这些写法

当前正式 V169 和公开本机 V173 单文件新建路线已经实际验证下表组合。旧工具可能只支持后文的基础函数；多模块入口不一定接受所有辅助简写。已有图应使用节点操作，不是把文本投影当成权威源码。

| 新写法 | 实际语义 |
|---|---|
| a / b | i64 向零截断，等同 div(a,b)，不是浮点除法 |
| a // b | i64 向负无穷取整：-7 // 3 = -3 |
| a % b | floor 余数，非零余数与除数同号：-7 % 3 = 2；7 % -3 = -2 |
| min(a,b)、max(a,b) | 恰好两个位置 i64 参数，各求值一次，生成普通图辅助定义 |
| x: i64 = 0 | 仅首次、顶层、初始化的局部标量；i64/bool/text/unit，后续每次写入均通过同类型检查 |
| x += 1 | 已绑定局部变量的增量赋值，支持 += -= *= /= //= %=，不允许重绑定参数 |
| return a if cond else b / x = a if cond else b | 只求值所选分支；整个返回值或局部绑定右侧可用（允许分支自身继续是整个条件表达式），但不能嵌入调用、算术或条件表达式中的任意位置 |

`div/mod` 不改变旧语义：div(-7,3)=-2、mod(-7,3)=-1。/、//、%、div/mod 的零除数均报 E_DIV_ZERO；最小 i64 / 或 // -1 溢出，余数 0。min/max、floor 运算等隐式算术辅助语法仍按已验证的单文件组合使用；不要推断多模块支持。公开 V172 本机路线已实际补足多文件的顶层初始化局部标量类型注解（见下方），累计 V180 学习工具包含该实现。不要把 `select(cond,a,b)`（eager）与 `a if cond else b`（lazy）混淆。变量取负仍写 0-a。

```python
def main(a: i64, b: i64) -> i64:
    total: i64 = 0
    total += max(a,0)
    return total // b if b != 0 else 0
```

独立规则示例：a=7,b=3 应为 2；a=-7,b=3 应为 0；a=7,b=0 应为 0。这是根据已支持语义给出的例子。以下另有独立实测的组合例子。

**真实组合练习**（不是 Python）：

```bind
def main(a: i64, b: i64, n: i64) -> i64:
    total: i64 = 0
    i: i64 = 0
    while i < n:
        total += i
        i += 1
    return total + min(a,b) + max(a,b) + a / b + a // b + a % b if b != 0 else total
```

独立预期：

| a | b | n | 结果 |
|---:|---:|---:|---:|
| -7 | 3 | 4 | -1 |
| 7 | 3 | 4 | 21 |
| 7 | -3 | 4 | 3 |
| 7 | 0 | 4 | 6 |
| -7 | -3 | 0 | -7 |

正式 V169 与公开 V173 本机真实核心两路均实际计划、接受，各通过 5 条独立规则，另各运行 5 次得到上表结果。包括除数为零时惰性条件不执行除法。只验证这个组合与输入范围，不声称所有输入或多文件语法一致。

## 1. 最小程序与类型

```python
def main(a: i64, b: i64) -> i64:
    total = a + b
    return total
```

这不是 Python 源程序：`def` 声明一个定义及端口，`total = ...` 绑定局部值，`return` 是结束节点。新草案中函数每个参数与返回值必须标注类型。常见类型：

| 类型 | 含义 | 值例 |
|---|---|---|
| i64 | 有符号 64 位整数，范围 -9223372036854775808 到 9223372036854775807 | 42、-7 |
| bool | 真或假 | True、False |
| text | 文本 | "hello" |
| unit | 无数据的单值 | None |
| list[T] | 指定元素类型的列表 | [1, 2, 3] |
| map[T] | 文本键到 T 值的映射 | 明确 `typed_record({"map":"i64"},{"A":3})` 或实际类型化图形成；不能把任意 record 当作 map |
| Record(field=type, ...) | 明确的记录类型 | {"price": 30, "qty": 2} |

例：`def main(order: Record(price=i64, qty=i64)) -> i64:`，函数内 `return get(order,"price") * get(order,"qty")`。固定的 record 字段名可静态检查与推断类型。动态字段名须单独考虑检查；不应将其当成精确静态字段。

局部变量使用 `x = value`，由检查器推断；相容类型可以再绑定，例如：

```python
def main(a: i64) -> i64:
    x = a
    x = x + 1
    return x
```

旧版草案不支持局部类型标注与增量赋值；V154 及后续的实际单文件更新见顶部语法表。**公开多模块路线也已支持**函数最外层首次初始化的 i64、bool、text、unit 局部变量类型注解；后续同型普通赋值及已支持的复合赋值、分支写入仍经原类型检查器。嵌套块内首次声明、无初值、任意泛型局部注解和其他尚未纳入的隐式辅助算术不在这个范围。

例如公共四模块报价练习的折扣模块：

```bind
def discount_rate(level: i64) -> i64:
    rate: i64 = 0
    if level >= 2:
        rate = 10
    return rate
```

另一个结算模块先声明 `net: i64 = price * quantity`，再使用原有明确的 `div` 函数计算折扣。见[公开 V172 多模块报价实作](v24/bind-v172-multifile-typed-locals/README.zh-CN.md)（8 条独立规则及 8 次保存运行公开源码重投影实际通过，错误初值和后续赋值实际拒绝）；使用当前累计 V180 [一命令学习入口](LEARN.zh-CN.md)的真实工具，无需重装旧投影。

仍不支持参数重新绑定、元组解包或多个赋值目标。区分“创建草案中可写”和“现有图可以无条件改形状”两件事；已有图仍经受限编辑入口。

## 2. 运算、比较、条件

| 功能 | 当前冷启动草案语法 | 结果与边界 |
|---|---|---|
| 加减乘 | a + b、a - b、a * b | i64 溢出报 E_OVERFLOW |
| 整数除法 | div(a, b) | 向零截断；div(-7,3) = -2 |
| 余数 | mod(a, b) | a - div(a,b)*b 的数学余数；mod(-7,3) = -1 |
| 比较 | a == b、a != b、a < b、a <= b、a > b、a >= b | bool；顺序比较此处用 i64 |
| 布尔逻辑 | a and b、a or b、not a | Bool，不是 Python 的任意值真假；and/or 短路；两个以上需明确括号分组 |
| 二选一值 | select(condition, x, y) | 条件为 bool；**x 和 y 都会求值** |
| 一元负数 | -7 | 负数字面量；变量取负写 0 - a |

除数或模数为零报 E_DIV_ZERO；`div(-9223372036854775808, -1)` 溢出。旧版基本草案没有 /、//、%、惰性三元及 min/max；V154 及后续受限单文件支持见顶部语法表。链式比较、隐式浮点数仍不在该范围。值已计算且类型相同时可写 `select(a < b, a, b)` 取较小值，反之取较大值。需要避免执行另一个可能出错的分支时用 if / else，不要用 select，例如：

```python
def main(a: i64, b: i64) -> i64:
    if b == 0:
        return 0
    else:
        return div(a, b)
```

规则示例：`case("positive", a=7, b=3, expected=2)`、`case("negative", a=-7, b=3, expected=-2)`、`case("zero", a=7, b=0, expected=0)`。这里选择除零返回 0 是示例的业务规则，而非语言默认值。

## 3. 分支、循环及函数调用

```python
def main(n: i64) -> i64:
    result = 0
    i = 0
    while i < n:
        result = result + i
        i = i + 1
    return result
```

n=4 时预期 6。**实际源码学习测试**：普通局部重新绑定、while 和 div/mod 组合在新工程经原 Gate3 接受；对 a=-7,b=3,n=4 返回 3，对 7,3,4 返回 9，对 b=0 的独立分支返回 6。if/else 对应单次条件激活；while 对应持续激活，条件为布尔。已有核心及该草案入口支持 break / continue（在循环内使用）、有限和类型 match 需穷尽 case Exit("Tag", payload)；普通草案不支持 Python for/range、while-else、任意模式匹配、try/except。复杂类型模式必须先确认所用路线支持。

```python
def plus(a: i64, b: i64) -> i64:
    return a + b

def main(n: i64) -> i64:
    return plus(a=n, b=1)
```

参数连接尽量写显式名称；新草案的本地函数也允许完整位置参数（不能混合命名和位置参数），形成图后绑定到实际端口身份。现有图调用的参数顺序不等于稳定端口 ID。锁定外部库用 `use("Package@Version::function", "alias")`，并用实际参数名调用 alias；不要猜库坐标、版本、签名。 [当前工具](CURRENT-TOOLS.md) 提供库查询入口。

## 4. 容器及字符串

| 操作 | 用法 |
|---|---|
| get | get(xs, 0) / get(order, "price") |
| put | put(xs, 0, 7) / put(order, "price", 7)；返回新值，不就地改原值 |
| append / remove | append(xs, item) / remove(xs, index)；返回新列表 |
| has / keys / drop_key | 文本键存在、键列表、新记录或映射去掉键 |
| len | 文本、列表、记录或 map 的长度 |
| concat | concat("hello ", "Bind") |
| slice | slice(xs, start, end) 或文本；左闭右开 [start,end)，要求 0 <= start <= end <= len(xs) |
| 数字与文本 | i64_text(n) / text_i64(s)；十进制转换，非法数字或超界拒绝 |
| UTF-8 字节与文本 | text_bytes(s) / bytes_text(xs)；字节值列表和合法 UTF-8 文本转换 |
| JSON 值与文本 | json_text(value) / text_json(s)；按实际 JSON 类型转换，不执行文字 |
| 文本合并 | join_text(parts, separator)；list[text] 和分隔符 |
| 类型谓词 | is_i64、is_bool、is_text、is_unit、is_list、is_record、is_ref；一个值输入，bool 返回 |

列表索引从零开始，get/put/remove 的负索引、越界或不存在字段可能在检查期或运行期拒绝；不是 Python 负索引。put 返回新集合，不表示 O(1) 原地更新。普通已安装新草案路线可有额外字段/索引糖；公开源码本机路线请使用明确 `get`，不要假设 `obj.field`、`obj[index]` 或赋值糖一致。

## 5. 独立业务规则不是写对程序的证明

草案和规则分开：

```python
case("small", a=2, b=3, expected=5)
case("zero", a=0, b=5, expected=5)
case("negative", a=-2, b=5, expected=3)
```

规则输入要覆盖每个根参数，expected 由独立业务需求或独立计算给出，不得用被检查程序自己提供。业务中的折扣、税、阈值应至少覆盖“恰好等于阈值、阈值两侧、每种优惠档、舍入边界”等。即使全部已有规则通过，遗漏输入仍可能算错；状态 tested 不等于证明所有输入。若独立实现给出不同结果，应先补充独立反例并分析差异；不要为让程序通过而降低或篡改期望。

## 实际数据更新和控制流（普通开发工具 V155 实测）

列表、记录、Map 的更新共用一个 put 积木。实际新工程中旧值保持不变，改字段从旧记录产生新记录，再产生新 Map。常量键字段名拼错在原检查器拒绝；同质 list/map 的值类型不匹配、有限和类型漏写一个 match 分支都在计划阶段实际拒绝，未建工程。5 条独立 Gate 和5次保存后运行验证这些操作；另有嵌套 Map 记录的2条独立案例和2次运行。范围是该实际例子，不是全部类型/输入证明。文本键 Map 与记录内部采用可持久结构共享，不能据此声称哈希 O(1) 或所有负载性能领先。

## 最小可读示例：一个积木 put

```python
def main(items: list[i64]) -> list[i64]:
    return put(items, 1, 99)
```

输入 [1,2,3] 返回 [1,99,3]，索引从 0 开始。输入原值不是就地修改对象，不需要额外 list_set。记录同理：

```python
def main(item: Record(sku=text, stock=i64)) -> Record(sku=text, stock=i64):
    return put(item, "stock", 7)
```

输入 {sku:"A",stock:3} 返回 {sku:"A",stock:7}。若 `get(item,"stok")`，实际检查报未知字段，不是 Any 静默通过。V154 已安装普通草案也允许 `item.stock`（投影为字面键 get）；保守的源码学习路线使用显式 get。

## 新建 Map：精确类型，不把 Record 当 Map

```python
def main() -> map[i64]:
    return typed_record({"map": "i64"}, {"A": 3, "B": 5})
```

Map 的键是文本、值类型固定为 i64。核心输出保留完整类型见证，JSON 表现形式为 `{"type":{"map":"i64"},"entries":{"A":3,"B":5}}`。空 Map 同样明确写 `typed_record({"map":"i64"}, {})`，现有模块内部图仍使用原 record 表达式携带 Map 类型，不新增内建指令。名称 typed_record 是当前既有投影 helper，建议在语言参考/API 快查中明确，不再人为引入两套函数。

## 嵌套库存修改：用原 get/put 拼图

```python
def main(catalog: map[Record(sku=text, stock=i64)], key: text, qty: i64) -> Record(before=i64, after=i64, sku=text):
    old_item = get(catalog, key)
    new_item = put(old_item, "stock", qty)
    next_catalog = put(catalog, key, new_item)
    return {"before": get(old_item, "stock"), "after": get(get(next_catalog, key), "stock"), "sku": get(get(next_catalog, key), "sku")}
```

独立规则：catalog 为 A(stock=5)、B(stock=8)，key="A"，qty=7，预期 {"before":5,"after":7,"sku":"A"}。真实 V154 原核心 source 和独立 IR 执行均返回此值（29步）；V155 普通工程另独立 Gate2 与保存后的两次实际运行通过：A 5→7，B 8→6。本函数先读取 A，再产生新的记录，再产生新的 Map；没有手动复制 B，没有新增底层原语。若复合路径重复，应通过图绑定保存一次键和主体，避免重复求值。未来 IDE 可以进一步提供“更新此路径”模板，生成明确 get/put 节点与原类型/业务门禁，仍保持稳定图节点可查询。一次修改不需要额外库；多键比较旧值的原 MapPatch@1 已接入 V156 当前普通工具目录；真实结构化本地应用包自动锁定、Gate6和7次运行（含256条64编辑和失败不返回部分值）通过。V157 普通单文件可读草案实测显式泛型 use，明确闭合参数即可生成真实应用私有适配定义，原库身份不变；这是 V157 当时的单文件范围；后续 V160 已补足支持的多文件显式闭合泛型，见下方。未闭合类型仍不支持。

## 流程：match 和 break

```python
def main(result: Type({"sum": {"Error": "text", "Ok": "i64"}})) -> i64:
    match result:
        case Exit("Ok", payload):
            return payload
        case Exit("Error", _):
            return -1
```

选择完整类型集合的一个分支。漏掉 Error 直接拒绝。泛化的动态 Any 或传统非类型化 reason/value 不应冒充穷尽类型化 match。循环提前结束：

```python
def main(n: i64) -> i64:
    i = 0
    while i < n:
        if i == 3:
            break
        i += 1
    return i
```

n=10 得3，n=2 得2。循环退出是原 graph keep 里的明确控制边，不是任意 goto。


## V157：实际单文件泛型库使用示例

```bind
use("Bind.Data.MapPatch@1::apply", "patch", {"T": "i64"})
def main(base: Param("patch", "base"), changes: Param("patch", "changes")) -> Returns("patch"):
    return patch(base=base, changes=changes)
```

实际读写本地 Map 的值可以是闭合的记录类型，例如 `{"T":{"record":{"quantity":"i64","revision":"i64","status":"text"}}}`。普通 catalogue 自动锁定准确原库，给本应用生成私有闭合适配定义，实际原泛型 apply 接收命名端口。普通真实库存 Gate6 与6次保存运行通过，256记录64修改和最后冲突的整个 Error；同一应用另测两个具体类型别名 i64 和 text，仍然只锁定同一份原库。遗漏、错名、Any、类型不匹配及累计展开过大被拒绝；仅出现在返回值的泛型参数和多文件泛型 use 不在上述 V157 单文件例当时的支持范围。后续 V160 支持明确闭合、多模块、全应用唯一别名的公共泛型 use；实际两个模块以 i64 和 text 使用同一 MapPatch 原库，只锁一份。公开 V172 四模块报价实际使用明确闭合的 Data.Index@1 泛型，十模块库存真实同时使用 Data.Index@1、MapPatch@1 两个库；累计 V180 学习入口包含这些实现。见[V160 多文件实作](v24/bind-v160-ordinary-graph-workflow/README.zh-CN.md)及[V172 公开源码练习](v24/bind-v172-multifile-typed-locals/README.zh-CN.md)。不是任意动态泛型、返回值推断、全类型系统证明或新增核心。

## 6. 能写草案，不代表已有图可任意编辑

用 [AI 图开发入口](AI-START.md) 找到真实 ID 和当前 Pin。原有普通 source-local 例程支持同类型常量叶节点替换，已形成图后把 < 改成 <=、增删分支、改函数结构并不是这一叶编辑的权限；[新的公开源码学习更新](v24/bind-graph-first-workflow-v2-update/README.zh-CN.md) 另行实际验证了有限 i64 比较节点运算符修改，需要实际更新及新建练习工程，V154 及后续正式工具按各自实际能力查询使用，源码学习路线不冒充正式安装。不得将新草案成功解析当成已有图迁移成功。其他结构编辑功能按实际当前路由确认是否适用。遇到不支持的操作应报告实际错误和限制，不能回退成在数据库或 JSON 上直接动手。

本速查描述目前实际公开源码学习路线及兼容的普通语法，不把源码检查或有限例程当作全语言、所有安装版本或所有后端的运行证明。具体构建版本和验证范围见 [当前工具](CURRENT-TOOLS.md)。

## V158：普通已接受图的固定产品原生出口

这不是新增语法或底层原语。当前实际 V158 的 `project compile --target c-abi-native-product` 接收真实当前 Pin，明确导出主入口。对于有界 i64/Bool 与嵌套记录生成实际 ELF 动态库、静态库、对象和 C11 头文件；实际调用按生成布局、状态和标签，错误不覆盖输出。详见 [实际用法](v24/bind-v158-accepted-native-product/README.zh-CN.md)，不声称任意指针、C++、平台或优化。

## V159：已有普通图的 LLVM 直接优化

不新增语法或底层原语。明确 project compile --target freestanding-object -O2 可选择 -O0/-O1/-O2/-O3/-Os；直接从确切当前原 checked schema1 编译支持的纯有界 i64 函数图、加减乘和比较分支。机器码对象保留原错误与燃料；不支持图形拒绝，不自动降级。详见 [真实普通图优化](v24/bind-v159-ordinary-llvm-update/README.zh-CN.md)。

## V160：多文件明确泛型与普通图操作

明确闭合泛型 use 可用于支持的多模块应用，别名整个应用唯一，真实私有适配在其声明模块，原库锁唯一。函数签名配方与普通分支观察是图操作，不新增底层语言原语。参照 [实际用法](v24/bind-v160-ordinary-graph-workflow/README.zh-CN.md)。

## V161：泛型唯一键索引

当前标准库新增 Bind.Data.Index@1::build 与 lookup，明确闭合泛型 T；重复键、缺失、超过1024条或128键长有明确 Error，原 Map 是持久 AVL，不增加底层语言原语。参见 [实际例子](v24/bind-v161-index-studio-c-roundtrip/START-HERE-V161.zh-CN.md)。

## V162：普通多模块目录解析

多个模块已有的明确 use 声明可直接由当前已安装纯库目录解析原精确依赖锁，无需自己拼装锁或源 JSON；不是新底层语法。图内定位和有序阈值修复使用原稳定图对象，不直接写初始文本。见 [实际当前工作流](v24/bind-v162-multimodule-catalogue-ordered-goal/GRAPH-REVIEW-WORKFLOW.zh-CN.md)。

## V163：文件工程及图查询

支持的 CSV 文本/stream 文件工程使用原可读 Bind 调用和独立文件案例，审核不授予宿主权限。标准结构查找、新多模块调用流程是编译器原图操作，不新增底层语法。见 [当前真实文件工作流](v24/bind-v163-file-and-locked-flow/FILE-WORKFLOW.zh-CN.md)。

## V164：流程纠错

有限独立流程修复是稳定程序图和原规则的编译器能力，不新增底层语法。参见[真实跨模块练习](v24/bind-v164-locked-flow-repair/LOCKED-FLOW-REPAIR.zh-CN.md)。

## V165：既有语句移动的有限流程纠错

原 stable statement_move 操作、现有语义和独立流程规则，不新增底层语法。参见[实际六模块例子](v24/bind-v165-locked-order-and-read/LOCKED-ORDER-REPAIR.zh-CN.md)。

## V166：稳定表达式根的有界结构编辑

[原 standard_replace_expression_v1 的真实九模块练习](v24/bind-v166-locked-expression-and-compile/LOCKED-EXPRESSION.zh-CN.md)。不新增语言语法；稳定函数/端口与节点类型由当前图查询。

[实际完整运算与流程速查、五案例可复制代码](v24/bind-v165-public-source-learning/arithmetic-control.zh-CN.md)。
