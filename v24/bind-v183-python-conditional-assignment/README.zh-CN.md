# Python→Bind→Python：局部变量的惰性条件表达式

这是既有 Python 3.12 多模块 AST 转换器的一项小但常用的扩展。之前可以写终端 return a if condition else b，但在局部变量初始化或重新赋值中会被拒绝。现在，同一个既有 profile 的已核验源码候选支持这些有限情况，不增加语言核心规则或 primitive。

## 实际例子

三个普通业务模块：[rates.py](examples/rates.py)、[checks.py](examples/checks.py)、[report.py](examples/report.py)，使用原来的 [checked SDK](examples/bind_checked_py.py) 和明确文件摘要的 [source-set manifest](examples/project.json)。

```python
subtotal: i64 = charge(quantity, unit, divisor) if active else fallback
eligible_now: bool = eligible(check, check_divisor) if active else False
subtotal = bind_add(subtotal, 7) if eligible_now else bind_sub(subtotal, rebate)
```

先只求值条件；只运行选中表达式，然后初始化/更新原同一个局部绑定。未选分支不会调用函数、不会因为潜在除零或溢出失败。Bind 用原有 activate once 的两个明确分支分别 bind 同一目标，并保持随后使用该局部的原流程，不需要新增 eager select 或隐藏预执行。

这不是普通 Python 任意精度整数与 Bind 全语义等价。示例显式使用原 SDK 的 i64 和 bind_add、bind_mul、bind_div 等检查型操作，以及 bind_signature 检查输入输出。**普通 Python 的 int 可超出 64 位；这里约定的是 checked-i64 语义。** 两路实际 CPython 使用同一已公开 SDK，溢出/除零应返回对应错误，而不是假装任意 Python 算术都相同。新增的核心是惰性求值顺序和选中/未选分支的异常关系。

## 实际可重复流程

按[公开精确源码投影器](PROJECTOR.zh-CN.md)准备经过对应源码组件验证的适用工具。默认只重建源码；真实执行需要用户已拥有匹配的两份原核心。此目录是源码候选，尚不是正式安装发布；普通公开学习版不会自动获得该转换入口。

```sh
BIND=/path/to/exact-reviewed-python-adapter/bind
SRC=/path/to/Bind/v24/bind-v183-python-conditional-assignment/examples/project.json

"$BIND" translate-language --from python --to bind \
  --standard bind-0.1 --profile python-keyword-result-project-v1 \
  --source-dialect python3.12 --source-abi none --source "$SRC" \
  --target-package App.PyBilling --target-version 1 \
  --output imported.json
```

原入口用实际 CPython 的 ast、compile、symtable 检查明确模块及类型/局部绑定，不在导入时执行外部 Python；原 Bind core 独立检查转换图。成功会生成新图和 imported.json.origin.json，没有自动创建业务工作区或批准规则。

反向时，明确使用同一原映射的 canonical SHA-256，而不是猜 Python 文件形式：

```sh
MAP_SHA=$(python3 - <<'PY'
import hashlib, json
o = json.load(open("imported.json.origin.json"))
print(hashlib.sha256(json.dumps(o,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest())
PY
)
"$BIND" translate-language --from bind --to python \
  --standard bind-0.1 --profile python-keyword-result-project-v1 \
  --source-dialect python3.12 --source-abi none \
  --source imported.json --standard-base-source imported.json \
  --identity-map imported.json.origin.json --expect-map-sha256 "$MAP_SHA" \
  --output reverse
```

reverse 必须是新的目录。原工具重新解析、compile、symtable 验证反向源码实际重新导入的图与原图完全相同、原定义/端口身份一致。局部条件发生位置在 origin 中有明确路径和目标约定（是源图 occurrence 路径，不声称是任意结构编辑后仍不漂移的 NodeID）。如果原 local 作用域、形状或目标不再匹配，就拒绝反向，而不是随意猜测。

可在已审核的示例目录使用 CPython 3.12 自己运行：

```sh
cd /path/to/examples
python3 -B -c 'from report import bill; print(bill(quantity=3, unit=2, divisor=2, active=True, check=True, check_divisor=2, fallback=13, rebate=2))'
```

预期打印 10。把 active 改为 False，两个 divisor 改为 0，预期打印 11：不活动的分支既不做 charge，也不做 eligible 的除零操作。

## 实际验证与限制

- 旧 V135 真实拒绝本例的 IfExp 值表达式；新候选通过原 Bind core 检查及独立 checked IR。
- 192 个预先计算的输入，原 Python / 反向 Python 合计 384 次真实 CPython 执行，Bind 源 / 独立 IR 合计 384 次实际执行，全部与独立数学预期一致；其中 126 个正常结果、42 个明确 checked i64 溢出、24 个除零，Bind 源/IR 步数一致。
- 91 个 inactive 的成功案例中，67 个未选分支含至少一个潜在无效运算（例如除零或乘法溢出），仍正常返回。
- 既有 V135 的不同业务样例在原适配器与新候选上，图、来源记录、反向源文件逐字节不变。
- 9 个真实 CPython 可编译但超出本范围的输入被拒绝，包括任意 truthiness、不同类型分支、表达式内嵌套三元、自引用新局部、参数重写、非标量、tuple/attribute 目标及需要前置计算的分支。4 个反向 occurrence/目标/重复/初始化声明篡改也真实拒绝。
- 此次只扩展直接 i64/Bool 局部 typed initializer 或已有可变局部的单目标重新绑定，要求明确 Bool 条件和无前置求值。一般嵌套 IfExp、任意函数效果、动态属性/容器身份、Python 任意精度语义及通用 Python 解释器迁移仍不支持。

源代码位于 [source-overlay](source-overlay/)，保留原 profile、核心与 SDK 不变，只更新有限 AST importer/emitter 及依赖 pin。没有公开运行时二进制、私有证明、业务权限或工作区。
