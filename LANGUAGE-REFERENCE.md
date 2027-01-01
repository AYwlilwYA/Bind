# Bind 语言速查：编写新草案与修改已有图

**不是 Python。** Bind 的程序主体是带稳定定义、节点、端口身份的图；下面的文字只是创建新图的草案语法、阅读投影的记法。已有项目请先查局部图、读取当前 Pin、预览一项语义变更，再由独立业务规则检查后提交。不要整份重写 JSON 或文字，也不要用 Python 执行这些示例。

第一次使用：[零基础入门](v24/START-HERE.zh-CN.md) · [AI 图开发入口](AI-START.md) · [当前工具](CURRENT-TOOLS.md)。命令始终使用已经确认的绝对路径 `"$BIND"`，因为 Bash 自带同名 `bind`。

## V154 新建单文件草案语法（V154 源码增强／实际更新并核验后）

以下是 V154 的语法入口增强。老版仍按后文基础语法。不是已有图的任意文字投影编辑授权。

| 新写法 | 实际语义 |
|---|---|
| a / b | i64 向零截断，等同 div(a,b)，不是浮点除法 |
| a // b | i64 向负无穷取整：-7 // 3 = -3 |
| a % b | floor 余数，非零余数与除数同号：-7 % 3 = 2；7 % -3 = -2 |
| min(a,b)、max(a,b) | 恰好两个位置 i64 参数，各求值一次，生成普通图辅助定义 |
| x: i64 = 0 | 仅首次、顶层、初始化的局部标量；i64/bool/text/unit，后续每次写入均通过同类型检查 |
| x += 1 | 已绑定局部变量的增量赋值，支持 += -= *= /= //= %=，不允许重绑定参数 |
| return a if cond else b / x = a if cond else b | 只求值所选分支；整个返回值或局部绑定右侧可用（允许分支自身继续是整个条件表达式），但不能嵌入调用、算术或条件表达式中的任意位置 |

`div/mod` 不改变旧语义：div(-7,3)=-2、mod(-7,3)=-1。/、//、%、div/mod 的零除数均报 E_DIV_ZERO；最小 i64 / 或 // -1 溢出，余数 0。min/max、floor 运算或显式局部类型辅助定义仅在当前单文件新草案形成路线可用；多文件辅助函数受限。不要把 `select(cond,a,b)`（eager）与 `a if cond else b`（lazy）混淆。变量取负仍写 0-a。

```python
def main(a: i64, b: i64) -> i64:
    total: i64 = 0
    total += max(a,0)
    return total // b if b != 0 else 0
```

独立规则示例：a=7,b=3 应为 2；a=-7,b=3 应为 0；a=7,b=0 应为 0。这个小示例由源码所支持语法组合而成，实际完整回归另见 V154 当前验收证据。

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
| map[T] | 文本键到 T 值的映射 | 通过实际类型化图/库形成，不能把任意 record 当作 map |
| Record(field=type, ...) | 明确的记录类型 | {"price": 30, "qty": 2} |

例：`def main(order: Record(price=i64, qty=i64)) -> i64:`，函数内 `return get(order,"price") * get(order,"qty")`。固定的 record 字段名可静态检查与推断类型。动态字段名须单独考虑检查；不应将其当成精确静态字段。

局部变量使用 `x = value`，由检查器推断；相容类型可以再绑定，例如：

```python
def main(a: i64) -> i64:
    x = a
    x = x + 1
    return x
```

当前冷启动草案不支持 `x: i64 = ...`（AnnAssign）、`x += 1`、参数重新绑定、元组解包或多个赋值目标。区分“创建草案中可写”和“现有图中可以无条件改形状”两件事；已有图仍经受限编辑入口。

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

除数或模数为零报 E_DIV_ZERO；`div(-9223372036854775808, -1)` 溢出。当前没有 /、//、% 的直接草案语法，也没有 Python 式三元表达式、链式比较、内建 `min`/`max` 或隐式浮点数。值已计算且类型相同时可写 `select(a < b, a, b)` 取较小值，反之取较大值。需要避免执行另一个可能出错的分支时用 if / else，不要用 select，例如：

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

## 6. 能写草案，不代表已有图可任意编辑

用 [AI 图开发入口](AI-START.md) 找到真实 ID 和当前 Pin。原有普通 source-local 例程支持同类型常量叶节点替换，已形成图后把 < 改成 <=、增删分支、改函数结构并不是这一叶编辑的权限；[新的公开源码学习更新](v24/bind-graph-first-workflow-v2-update/README.zh-CN.md) 另行实际验证了有限 i64 比较节点运算符修改，需要实际更新及新建练习工程，不代表 V153 正式安装。不得将新草案成功解析当成已有图迁移成功。其他结构编辑功能按实际当前路由确认是否适用。遇到不支持的操作应报告实际错误和限制，不能回退成在数据库或 JSON 上直接动手。

本速查描述目前实际公开源码学习路线及兼容的普通语法，不把源码检查或有限例程当作全语言、所有安装版本或所有后端的运行证明。具体构建版本和验证范围见 [当前工具](CURRENT-TOOLS.md)。
