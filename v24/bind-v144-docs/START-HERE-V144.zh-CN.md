# Bind V144：第一次写程序、多文件和简单值读取

语言仍为 **Bind 0.1**。这是组合候选的当前使用说明，只有实际匹配本次清单的 `SCOPED-RECEIPT.json` 才提供本次实测事实。未有收据时仅说明源入口、范围和审阅方式，不宣称已经通过。原十四目标、原引擎/规则/旧项目权威、旧 Pin 不自动迁移。V143、V142 旧实际证据各有独立范围，不自动成为本次实测。

## 先写一个最小程序

在已经完整校验的 Linux x86-64 范围工具包中：

```sh
export KIT="$PWD"
export BIND="$KIT/bind-public-cli-release-v144-next/bind"
python3 "$KIT/verify-scoped-kit.py"
"$BIND" project doctor
"$BIND" project guide --topic start
mkdir "$HOME/bind-my-first"
cd "$HOME/bind-my-first"
```

下面是练习；不要在工具包内部写工程，也不需要手写 graph JSON 或计算审核 token。创建 `main.bind`：

```text
def main(a: i64, b: i64) -> i64:
    if a < 0:
        return b
    return a + b
```

main 是函数名，a 与 b 是两个整数输入；return 是把计算结果交回。独立写 `rules.bind`（不是从任何程序输出抄答案）：

```text
case("negative", a=-2, b=5, expected=5)
case("zero", a=0, b=5, expected=5)
case("one", a=1, b=5, expected=6)
```

```sh
"$BIND" project plan --text-source main.bind --rules-text rules.bind --review review.json
```

阅读完整独立规则和计划。只有确切认可新练习的实际规则才使用返回的完整 start_command，开头的 bind 可换成 "$BIND"；其余真实参数照抄。原完整 Gate 接受才创建工程和真实 pin.json，不从候选猜权威。

创建 `input.bind`：
```text
args(a=1, b=5)
```
```sh
"$BIND" project run --pin pin.json --args-text input.bind
```
本候选新增原无锁 GraphMove 静态标量、单 value 出口、原 V37 精确当前默认根的可读数据入口；不能写任意表达式、不能指定其他入口/主机/权限/历史票据。原 JSON 输入不变。具体实际接受与错误见本次匹配收据，不用其他项目的结果猜测。

可选：真实 `text view` 导出当前 main 后将比较 <0 改成 <1，原 `text preview` / 独立审核真实 token 后原 `text commit` 使用 --next-pin 新文件进行小提交。原三规则仍通过方接受新 Pin；再改成 <2 则违背独立 a=1 预期，不应为了让程序通过去改规则。改动不等于业务批准。

## 初始多文件：显式锁的普通项目

已有精确本地库目录、精确原 library.lock.json 时，可以把**新的**程序分开写。例如 `project.bind` 是声明清单：

```text
module("charge", "charge.bind")
module("main", "main.bind")
```

`charge.bind`:
```text
def charge_amount(subtotal: i64) -> i64:
    if subtotal < 0:
        return 0
    return subtotal
```

`main.bind`:
```text
use("Bind.Interval.I64@1::measure", "measure_intervals")

def main(items: Param("measure_intervals", "items"), subtotal: i64) -> Record(amount=i64, measure=Returns("measure_intervals")):
    return {"amount": charge_amount(subtotal=subtotal), "measure": measure_intervals(items=items)}
```

模块名只表达定义位置；同包函数名字仍全局唯一，不是运行时命名空间、不支持同名重载。每个实际模块需要明确相对 .bind 路径，不允许路径跳转、符号链接替换或同一 inode 重用。另写独立业务规则，锁必须来自真实核对过的库文件而不是猜内容。

```sh
"$BIND" project plan --text-source project.bind --rules-text rules.bind \
  --text-package Example.MultiModuleCharge --text-entry main \
  --library-dir libraries --library-lock library.lock.json --review review.json
```

必须在计划绑定的同一个真实工程目录中启动，审阅文件的实际路径也绑定；原完整 Gate 才创建新 Store。不得移动 review 或借用其他自动目录 owner 私有阶段。本候选多文件只支持显式配对的非空原锁与库目录；没有自动目录或本机 source-local 多文件入口，不改变旧单文件路线。初始文件在接受后只是历史草稿，后续实际编辑以原 accepted graph/Pin 为权威。

## 新普通单文件草案的简单值访问

在新普通单文件（包括已认证自动库目录）候选中，`row.amount` 是 `get(row,"amount")` 的简写；`rows[index]` 是 `get(rows,index)`。base/index 原表达式各一次、原顺序，不运行 Python、不猜字段，不新增类型/原语。静态类型/字段/索引由原 checker 最终审查。原显式 get 保持可用；不接受赋值索引、slice、动态方法或多维元组索引。固定 Record 更新应明确构造返回 Record，Map/List 的 put 是新值，不是原地修改或 O(1) 保证。缺少 Map key 不等于值0。此简写不自动扩大已接受 text view、source-local 或本候选多文件语法；旧 text view 还可能显示 get。具体实际范围只有本次匹配收据才确定。

## 本机、图形与独立规则变化

继承 [V143 原范围使用说明](../bind-v143-docs/START-HERE-V143.zh-CN.md)；若按那份历史说明操作，选择真实当前 V144 路径和当前工具，而不是旧入口。原 GCC12.2 本机描述符不能覆盖正式核心；原库锁、规则时期、旧 GUI 内容仍按精确当前身份核查。旧物理实测历史与本次新的测试分开。没有新主机许可、任意图编辑、任意语言转换或 Windows 原生支持保证。旧已接收工程不迁移。
