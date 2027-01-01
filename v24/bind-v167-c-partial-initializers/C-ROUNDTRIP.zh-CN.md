# Bind V167：把 C 小工程转换成 Bind 程序图，再转回 C

**新增日常能力：支持 C11 中常见的结构体、固定数组部分初始化和自动补零。** V167 正式工具已实际完成全新安装，并执行三文件 C→Bind→C、源程序与独立 IR 执行、GCC/UBSan 对照及重新导入，属于有限转换能力的真实证据。本页不是任意 C/C++ 转换器，也不声称完整 Linux 内核或通用指针 ABI 已支持。

## 1. 一个真实的 C 小工程

下面的 C 代码短，但手写图时容易漏掉初始化：

```c
struct Inventory {
    long base;
    long slots[4];
    long debt;
};
struct Inventory a = {0L};
struct Inventory b = {7L, {2L, -1L}};
```

C 会把省略的字段和数组元素初始化为零。Bind 导入的是**完整的程序图**，例如 b 的 base 为 7、slots 为 [2, -1, 0, 0]、debt 为 0；反向生成 C 时也保留这个实际语义。数组是第一个字段时，常见写法 `{0}` 同样适用。

本页附带真实合成示例：

- `examples/scalar-first-partial/`：`inventory.h` 声明结构与函数；`adjust.c` 更新库存，`quote.c` 计算金额，`checkout.c` 调用前两个文件中的函数。
- `examples/array-first-partial/`：相同业务，交换结构体字段顺序，演示首字段是数组的 `{0}`。
- `examples/consumer.c`：简单 C 测试入口，以普通标准输入传三个整数。

这些是导入前的 C 源文件，不包含任何已接受的 Bind 工作区、规则授权或运行证据。

## 2. 第一次转换

需要支持本能力的真实 V167 Linux x86-64 正式工具、GCC 14.2（LP64 signed-char）、libclang 19、原适配的 pycparser 环境；不是随便一个编译器版本都可用。公开本机学习核心不自动具备这个既有 C 兼容入口。Bash 的 `bind` 是它自己的内置命令，务必使用实际 Bind 入口的绝对路径。

在本页所在示例目录打开 Bash：

```bash
set -eu
type -a bind
BIND="/实际V167工具目录/bind-public-cli-release-v167-next/bind"
test -x "$BIND"
WORK="$PWD/my-c-bind-roundtrip"
mkdir "$WORK"
cp -R examples/scalar-first-partial "$WORK/source"
cp examples/consumer.c "$WORK/consumer.c"
cd "$WORK"
```

`source/project.json` 是明确的 C 文件清单，而非第二份程序源码。已提供的示例清单对应真实 C 文件；包括一份共同头文件、三个编译单元的精确 SHA256 和入口函数：

```json
{
  "schema": "bind-c-embedded-array-project-v1",
  "project": "partial-stack-initializer",
  "header": {
    "path": "inventory.h",
    "sha256": "59d63c0e3e1cd93f42f1850c540361333ba80f4b10f710ac59354f6655fb256d"
  },
  "units": [
    {"path":"adjust.c","sha256":"20a287a5d04862d744e9d3ca49635d49a179be08e670ce3a4c5b8119ded20dfd"},
    {"path":"quote.c","sha256":"8ee8793f40964e80ddc7656c2ce9373d2ecc9f0c3827b69ac6058310096cbd84"},
    {"path":"checkout.c","sha256":"6f3ec1b78fc93d746688929f2a89f64ce8050d253d0698c569b3a35da846509c"}
  ],
  "entry": {"unit":"checkout.c","symbol":"stock_checkout"}
}
```

真正的导入命令：

```bash
"$BIND" translate-language --from c --to bind \
  --standard bind-0.1 --profile c-lp64-embedded-array-project \
  --source-dialect c11 --source-abi lp64-signed-char \
  --source source/project.json --target-package App.Inventory \
  --target-version 1 --output imported.json > import-receipt.json
"$BIND" check --standard bind-0.1 --source imported.json > check.json
```

输出：

- `imported.json`：原始 C 文件实际转换成的 canonical Bind 程序图。
- `imported.json.origin.json`：C 来源、声明身份、字段和原始布局、调用关联、原图的映射证据。它不是可执行程序的第二份权威。
- `check.json`：实际检查结果。C 原始代码经 GCC 编译检查、AST 解析和独立 libclang 语义关联后映射进现有 Bind 对象，Bind 再检查自己的图。

转换与静态检查都不会执行原来的 C，也没有创建已接受的工作区或批准实际业务。出现错误就停止，保留返回信息；不要修改哈希或覆盖输出以跳过检查。

## 3. 不用阅读整份 JSON，就能看到图里的内容

下面只读取刚生成的局部定义、稳定端口及根初始化对象，打印实际 C 字段名称。注意：端口编号从本次真实转换结果查得，不能复制其他项目的编号。

```bash
python3 - <<'PY'
import json
g=json.load(open("imported.json"))
o=json.load(open("imported.json.origin.json"))
e=g["entry"]
for package in g["packages"]:
    for name,f in package["defs"].items():
        print(package["id"]+"@"+package["version"]+"::"+name)
        for port in f["port_display_order"]:
            print(" ",port,f["ports"][port])
root=next(p for p in g["packages"] if p["id"]==e["package"])["defs"][e["def"]]
field_names={f["id"]:f["name"] for f in o["struct"]["fields"]}
def value(x):
    if x["op"]=="const": return x["value"]
    if x["op"]=="list": return [value(y) for y in x["items"]]
    if x["op"]=="record":
        return {field_names[k]:value(v) for k,v in x["fields"].items()}
    raise ValueError("不属于这个初始化结构")
print("入口:",e)
print("初始对象:",value(root["body"][0]["value"]))
PY
```

在本例，你会看到三个函数及实际稳定端口，初始对象的字段、尾元素都正确补零。已经建立的程序图才是后续正常图开发的主体；如需在正式 Bind 工程里修改它，要另行提供自己批准的独立业务规则并创建工作区，随后走 query/preview/commit 和真实 Pin。不能直接重写已接受图的 JSON 数据库，也不能从这次导入结果伪造独立业务规则。参见 [Bind 零基础图开发](../START-HERE.zh-CN.md)。

## 4. 把图转回易读的 C

使用原图和原来源映射；此处 `imported.json` 未被修改，所以它同时是当前图与原基准图。映射要求 canonical JSON SHA256，不是原始文件的 SHA256（末尾换行可能不同）。

```bash
MAP_SHA="$(python3 - <<'PY'
import json,hashlib
m=json.load(open("imported.json.origin.json"))
b=json.dumps(m,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
print(hashlib.sha256(b).hexdigest())
PY
)"
"$BIND" translate-language --from bind --to c \
  --standard bind-0.1 --profile c-lp64-embedded-array-project \
  --source-dialect c11 --source-abi lp64-signed-char \
  --source imported.json --standard-base-source imported.json \
  --identity-map imported.json.origin.json \
  --expect-map-sha256 "$MAP_SHA" --output derived > export-receipt.json
```

这会生成一个全新的 `derived/` 目录，包含普通 C 源文件、头文件、新的清单及转换收据。不要提前建立同名目录。打开 `derived/checkout.c`，会看到自然的 C 源码，例如 b 的初始化变成：

```c
struct Inventory b = {7L, {2L, -1L, 0L, 0L}, 0L};
```

Bind 会把反向生成的 C 再交给原 GCC/libclang AST 路线验证，不是简单复制原 C 文件，更不是把原有机器码黑箱嵌进程序图。

你还可显式再次导入并比较：

```bash
"$BIND" translate-language --from c --to bind \
  --standard bind-0.1 --profile c-lp64-embedded-array-project \
  --source-dialect c11 --source-abi lp64-signed-char \
  --source derived/project.json --target-package App.Inventory \
  --target-version 1 --output reimported.json > reimport-receipt.json
cmp imported.json reimported.json && echo "本例的程序图完全相同"
```

## 5. 用普通 C 编译器实际运行原始和生成的代码

```bash
GCC=/usr/bin/x86_64-linux-gnu-gcc-14
"$GCC" -std=c11 -pedantic-errors -O2 -Wall -Wextra \
  -fsanitize=undefined -fno-sanitize-recover=undefined \
  -I source consumer.c source/adjust.c source/quote.c source/checkout.c -o original-c
"$GCC" -std=c11 -pedantic-errors -O2 -Wall -Wextra \
  -fsanitize=undefined -fno-sanitize-recover=undefined \
  -I derived consumer.c derived/adjust.c derived/quote.c derived/checkout.c -o derived-c
printf '0 2 5\n-1 0 5\n' | ./original-c
printf '0 2 5\n-1 0 5\n' | ./derived-c
```

两个程序都应分别输出 80、-100。原始 C 可能提示省略 debt 字段的 initializer 警告，这是示例刻意使用的合法 C 初始化写法；没有关闭检查或 sanitizer，不代表所有编译警告都可忽略。V167 此实际验证覆盖两种字段排列、原 C、生成的 C 及真实 Bind 源执行和独立 IR 结果，有限范围一致，不等于整个 C 语言正确。

要尝试数组在第一个字段的版本，另建新目录，并在步骤 2 把复制的 `examples/scalar-first-partial` 换成 `examples/array-first-partial`，其余命令一致。

## 6. 自己的 C 工程可以怎么接入？

现有路线需要明确范围：一个共同头文件、2–8 个相邻 C 文件，精确文件 SHA256；一个完整声明的结构体、普通 signed long 固定字段与有界数组（1–64 个元素）、完全或部分显式位置字面量初始化的局部栈对象，辅助函数只借用明确对象，动态数组下标有支配的显式范围保护，闭合静态调用和有限纯计算。

自己的原始 C 文件有变化时，从真实更新后的文件重新生成 manifest 中的 SHA256，使用新转换输出，不篡改已有来源映射。可运行 `sha256sum inventory.h adjust.c quote.c checkout.c` 获得相应文件摘要。

未初始化的整对象、指定初始化器、一般非零省略大括号、运行时计算初始化、超容量、不安全下标和写入 const 指针都仍拒绝。没有支持任意 C/C++、堆内存/逃逸指针、外部调用、宏与复杂系统头文件、任意 ABI、全部语言转换或完整 Linux 内核。签名、布局或语义超出适配范围时应停止，不能默默转成看起来相似的程序。

这条路线是**C 语义→Bind 对象图→自然 C 投影**，由真正的编译器和独立类型检查核实语义；不是 Bind 必须翻译成 C 才能运行，也不是任意程序可互转的承诺。
