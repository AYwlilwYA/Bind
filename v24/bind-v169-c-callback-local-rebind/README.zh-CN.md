# Bind：怎么理解和转换 C 回调函数（V169 源码更新）

V169 回调局部重新选择已从真实 V167 工具源码提取至隔离开发测试环境，并复用原有检查器验证，并通过实际 C、Bind 源执行、独立 IR 和 C 反向转换。本页公开的是**已验证的源码更新和原始例子**，不是一份 V169 正式机器安装包。正式工具需要另行完整构建核验；现有 V167 正式工具已支持下面的声明识别和旧的不可重绑回调例子，但会拒绝这次新增的回调重绑。只有公开学习源码/旧工具时，不应假定已具备新增能力。

## 1. 一堆括号，其实只是函数的输入和输出

C 的这个声明：

```c
long (*register_handler(long mode, long (*next)(long)))(long);
```

可以表示成：

```text
register_handler
  输入 mode：i64（整数）
  输入 next：函数引用 (i64) → i64
  输出：函数引用 (i64) → i64
```

用现有 Bind 声明查看命令，得到真实 AST 解析的可读结果：

```bash
type -a bind
BIND="/实际工具目录/bind-public-cli-release-v167-next/bind"
test -x "$BIND"
"$BIND" inspect-c-declaration --source examples/decl.c \
  --namespace Example.Price --abi lp64-signed-char \
  --output declaration.json > declaration-receipt.json
python3 -c 'import json;print(*json.load(open("declaration-receipt.json"))["display"],sep="\n")'
```

真实显示：

```text
register_handler(mode: i64, next: CFn(i64)->i64)->CFn(i64)->i64
```

CFn 在这里是外部 C 函数引用的类型描述。它让人或 AI 看清签名和稳定端口，不代表可以直接执行任何外部函数地址，更不是异步信号注册权限。Bash 自带 `bind` 命令，请始终使用真实工具的绝对路径 `"$BIND"`；旧版或新源码开发环境应替换为各自真实入口。

## 2. 写 C 回调时，Bind 如何保存程序

本示例有两个可选的价格函数：base_price 把金额加 3，discount_price 把金额减 2。原始 C 的关键部分：

```c
handler_fn current = &base_price;
if (mode != 0L) {
    current = register_handler(mode, &discount_price);
}
long first = apply_handler(current, amount);
if (mode == 2L) {
    current = &base_price;
}
long second = apply_handler(current, amount);
```

它是普通的 C 局部变量：初始绑定基价函数，条件满足时更换所引用的函数，随后调用。不是注册至操作系统，也没有全局保存指针。

Bind 的程序本体是图。此次转换用现有有限类型、绑定、分支、调用表达：

```text
current ── 初始绑定 ──> base_price
    │
    ├── mode != 0 时 ──> 切换至已声明的 discount_price
    │
    ├── 第一次调用
    │
    ├── mode == 2 时 ──> 切回 base_price
    │
    └── 第二次调用
```

图里是同一个稳定局部绑定，实际的两个目标来自 C AST 和显式清单；不是用数值模拟机器地址，也不是新增一种回调专用语言操作。

## 3. 完整 C 小项目转换为 Bind

这一部分新增的局部重绑需要匹配 V169 源码更新的真实可执行开发测试工具（正式版本若已完整安装发布，则用该版本真实入口）。Linux x86-64、原适配 libclang 19、GCC14.2、既有检查器与解析器身份需匹配。仅有公开学习版源码并不自动具备正式工具的 C 转换入口。

本页目录中：
- `examples/rebound/`：两个 C 文件、一份共同头和精确项目清单。
- `examples/immutable/`：实现相同业务，不进行局部回调变量重绑。使用 V167 原有能力的用户可以先试这一份。
- `examples/decl.c`、`examples/consumer.c`：声明查看与 C 标准输入测试入口。

打开终端，设定实际入口，把样例复制到一个新的可写目录（不要在原样例目录生成或覆盖文件）：

```bash
set -eu
BIND="/实际匹配V169工具目录/bind-public-cli-release-v169-next/bind"
test -x "$BIND"
WORK="$PWD/my-c-callback"
mkdir "$WORK"
cp -R examples/rebound "$WORK/source"
cp examples/consumer.c "$WORK/consumer.c"
cd "$WORK"
"$BIND" translate-language --from c --to bind \
  --standard bind-0.1 --profile c-lp64-closed-callback-project-v1 \
  --source-dialect c11 --source-abi lp64-signed-char \
  --source source/project.json --c-callback-namespace Example.Price \
  --entry checkout --target-package App.Price \
  --target-version 1 --output imported.json > import-receipt.json
"$BIND" check --standard bind-0.1 --source imported.json > check.json
```

你刚得到 `imported.json`（真实的 Bind 程序图）、`imported.json.origin.json`（C 来源和类型/身份映射）与实际检查收据。`source/project.json` 已列出原始 C 文件的准确 SHA256 和两个明确允许的闭合回调目标。不是需要你手写巨大的程序 JSON。

导入过程解析实际 C 文件，不执行这些 C 函数，不建已接受工作区，也不授予外部函数执行权限。如果 CLI 返回错误，不更改哈希、不覆盖输出；先看错误。V167 旧工具上请复制 `examples/immutable/`，使用其同一旧 profile，而不是绕过重绑拒绝。

## 4. 查看图里的实际函数、端口与那个回调

不需要读完程序图的全部 JSON。下面只看刚得到的图中的相应函数和稳定端口：

```bash
python3 - <<'PY'
import json
g=json.load(open("imported.json"))
o=json.load(open("imported.json.origin.json"))
f=next(x for x in o["functions"] if x["symbol"]=="checkout")
d=next(p["defs"][f["DefID"]] for p in g["packages"] if f["DefID"] in p["defs"])
print("入口:",f["symbol"])
for port in d["port_display_order"]:
    p=d["ports"][port]
    print("输入",p["name"],p["type"],"身份:",port)
print("返回:",d["returns"])
print("两个闭合目标:",[x["symbol"] for x in o["targets"]])
local=next(x for x in f["locals"] if x["name"]=="current")
print("局部回调:",local["name"],"身份:",local["id"])
print("实际允许重新绑定:",local["id"] in f.get("rebound_callback_locals",[]))
PY
```

你会看到 mode、amount 两个参数、两个已声明的回调目标以及原图中 current 的真实局部身份。不要复制别人项目的编号。后续开发应在自己明确接受的工作区内按稳定身份查询和提出图的局部修改，原独立业务规则通过才接受。导出文本不是第二权威，也不能自己改运行结果去替换独立规则。

## 5. Bind 转回 C

用自己刚取得的图及来源映射，计算其 canonical JSON SHA256（不是直接对带换行的原文件取 hash）：

```bash
MAP_SHA="$(python3 - <<'PY'
import json,hashlib
m=json.load(open("imported.json.origin.json"))
print(hashlib.sha256(json.dumps(m,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest())
PY
)"
"$BIND" translate-language --from bind --to c \
  --standard bind-0.1 --profile c-lp64-closed-callback-project-v1 \
  --source-dialect c11 --source-abi lp64-signed-char \
  --source imported.json --standard-base-source imported.json \
  --identity-map imported.json.origin.json --expect-map-sha256 "$MAP_SHA" \
  --output derived > export-receipt.json
```

`derived/` 是全新的、可读的 C 文件目录；生成 C 还会交给独立 AST 路径重新导入以核实原图身份。此次实际验证回调重新选择能生成自然的 C 赋值和调用，不是复制旧文本。可自行再次导入生成的 C：

```bash
"$BIND" translate-language --from c --to bind \
  --standard bind-0.1 --profile c-lp64-closed-callback-project-v1 \
  --source-dialect c11 --source-abi lp64-signed-char \
  --source derived/project.json --c-callback-namespace Example.Price \
  --entry checkout --target-package App.Price \
  --target-version 1 --output reimported.json > reimport-receipt.json
cmp imported.json reimported.json && echo "本例重新导入的程序图完全相同"
```

## 6. 让两个 C 程序实际运行

```bash
GCC=/usr/bin/x86_64-linux-gnu-gcc-14
"$GCC" -std=c11 -pedantic-errors -O2 -Wall -Wextra \
  -fsanitize=undefined -fno-sanitize-recover=undefined \
  -I source consumer.c source/handlers.c source/checkout.c -o original-c
"$GCC" -std=c11 -pedantic-errors -O2 -Wall -Wextra \
  -fsanitize=undefined -fno-sanitize-recover=undefined \
  -I derived consumer.c derived/handlers.c derived/checkout.c -o derived-c
printf '0 7\n1 7\n2 7\n' | ./original-c
printf '0 7\n1 7\n2 7\n' | ./derived-c
```

两份程序都应显示：

```text
10010
5005
5010
```

原程序把第一次价格乘以 1000，再加第二次价格。金额 7 时，mode 0 都调用基价函数（10），mode 1 都调用折扣函数（5），mode 2 第一次折扣 5、第二次基价 10。本次实际测试还独立对照了 Bind 源执行和独立 IR，原始和生成 C 的结果一致。

## 适用边界

支持当前明确的 C11 LP64 signed-long 闭合回调源集，一份头文件、2–11 个相邻 C 编译单元，显式的 2–16 个已知同型回调目标，callback 参数和结果范围为固定 1–4 个 signed long 参数与 long 结果。新增只适用于同一个已初始化、可变、自动局部回调变量的确切同类型重新绑定。其他普通计算仍按原适配范围。

参数重新赋值、未初始化局部、全局/静态保存指针、null/指针转换、指针比较、未知目标、取局部地址以及超出原映射的反向重绑均拒绝。不支持任意 C/C++、原生外部回调 ABI、操作系统信号异步注册、任意函数指针或全部业务证明。更改自己 C 源文件后，应按新真实源文件计算新的 manifest SHA256 并建立新转换，不应修改旧映射或批准文件。

这里解决的是开发者日常可迁移的局部代码结构，而不是让 Bind 必须用 C 编译运行；真正的程序图仍是一个可以查询、验证和受控修改的对象。
