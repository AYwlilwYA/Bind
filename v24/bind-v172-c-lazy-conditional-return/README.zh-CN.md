# C 的三元条件运算：按真正的控制流程转换

**V172 源码预览（不是安装包）。** 本更新针对原有 Bind 0.1 的 C11 LP64 结构化源码转换路径，使用原 libclang 19 AST，不新增底层原语、语言标准或 profile。这里只发布 Bind 自己的四个适配器源码文件；不附带第三方源码、原始测试数据、数据库、审批或机器二进制。

## 解决了什么问题

C 的 `condition ? left : right` 只计算被选中的表达式。不能把它直接变成一个同时计算两个参数的普通选择函数，否则没有选中的一支可能错误触发除零、调用或溢出。

这次支持的是函数**末尾直接返回**的普通同类型 signed-long 三元表达式。转换后是现有 Bind 图控制：

```text
条件
  ├─ true  → 计算左表达式 → 返回
  └─ false → 计算右表达式 → 返回
```

同时支持编译器实际证明的非负 signed int 常量提升为 LP64 signed long，以及普通 signed-long 算术取负（使用已有 checked sub）。原有循环、分支和其他 C 来源行为保持不变；没有支持任意嵌套三元、GNU 省略中间项、含副作用的条件、任意整数转换或通用 C。

## 真实验证

这次选用了 MIT 许可证的 musl v1.2.5 中真实的 [labs.c](https://raw.githubusercontent.com/ifduyue/musl/v1.2.5/src/stdlib/labs.c)，原文件 65 字节，SHA-256：

```text
78a5995f16e631532914bb5bc967462b5b6a9780f4be68a00b2414503df8adb7
```

许可证及归属见 [musl COPYRIGHT](https://raw.githubusercontent.com/ifduyue/musl/v1.2.5/COPYRIGHT)。上游文件只在隔离测试中使用，不进入本仓库的源码更新。另外独立编写一个小函数，分母为零时返回固定值，否则才调用这个真实 libc 函数并相除。

- 112 个独立的 C 定义域输入，原图与编辑后图分别进行源码和独立 IR 实际运行，共 448 个正常结果，全部一致。
- 原 C、原图反向 C、编辑后反向 C，三份代码实际经 GCC/UBSan 运行，共 336 个结果，全部一致，无 UBSan 诊断。
- 12 条独立规则在图建立和真实提交时均通过；比较节点身份保留，27 个原节点身份均未改。把真实 libc 函数条件中的 `>` 改为 `>=`，零值选择的分支确实发生变化，但原有效输入的最终值保持不变。
- 分母为零的 18 个输入中，实际源码和 IR 的完整事件均显示没有调用另一支的 `labs`，其中包括 LONG_MIN。对于 LONG_MIN 且分母非零的 C 未定义情况，只执行 Bind 的受控溢出检查，不执行原生 C；4 个实际检查均拒绝。
- 原有 V136 例子的图及完整来源记录逐字节不变；5 个额外的 GCC 有效但当前超出支持范围的 C 来源均被拒绝。原图和编辑后的 C 反向投影均通过独立真实 Clang AST 重新导入，得到相同的当前图。

## 怎样使用

本次验证分两个工具范围：

1. 精确脱离安装的 C 源码转换候选（521 个文件、原核心字节身份不变），只负责 C 导入、导出和原标准预检；没有安装清单、工作区或生产权限。实际测试候选文件描述表 canonical SHA-256 为 `3fa44aaeec3b59283ff55532cad9b4501c0b0232ba03faa72d1fe834fe5e7bba`。
2. 真正已安装的原 V169 工具负责普通图工作区、独立 Gate、节点编辑和受控提交；能力边界没有改变。

公开的普通源码学习 projector 是图编辑功能路线，未独立验证其 C 转换组件闭包和原正式核心。**不能仅下载此页四个文件便宣称安装完成，也不能给本机非正式核心编造安装清单或通过绕过检查获得该能力。** 如果尚无匹配的已验证转换工具，这里是供审阅的源码预览；等待完整实际安装或单独验证的新转换工具。

如果你有匹配的转换工具和原正式图工具，使用绝对入口路径。Bash 的裸 `bind` 是 shell 内建命令，不等同于本工具。

```sh
set -eu
TRANSLATE_BIND=/path/to/exact-reviewed-c-adapter/bind
AUTH_BIND=/path/to/genuine-installed-toolkit/bind
mkdir my-c-conditional
cd my-c-conditional
mkdir source

curl -fsSL https://raw.githubusercontent.com/ifduyue/musl/v1.2.5/src/stdlib/labs.c \
  -o source/labs.c
printf '%s  %s\n' 78a5995f16e631532914bb5bc967462b5b6a9780f4be68a00b2414503df8adb7 source/labs.c | sha256sum -c
curl -fsSL https://raw.githubusercontent.com/ifduyue/musl/v1.2.5/COPYRIGHT \
  -o source/THIRD-PARTY-COPYRIGHT

# 显式选择的局部声明，不搜索系统 stdlib.h，也不修改上游函数体。
printf '%s\n' 'long labs(long a);' 'long guarded(long a, long den);' > source/stdlib.h
cat > source/guarded.c <<'C'
#include "stdlib.h"
long guarded(long a, long den) { return den != 0 ? labs(a)/den : 7L; }
C
python3 - <<'PY'
import hashlib, json, pathlib
p = pathlib.Path("source")
names = ("stdlib.h", "labs.c", "guarded.c")
files = {n: hashlib.sha256((p/n).read_bytes()).hexdigest() for n in names}
(p/"project.json").write_text(json.dumps({
    "schema": "bind-c-structured-switch-project-v1",
    "header": "stdlib.h", "files": files
}), encoding="utf-8")
PY

"$TRANSLATE_BIND" translate-language --from c --to bind \
  --standard bind-0.1 --profile c-lp64-structured-switch-project-v1 \
  --source-dialect c11 --source-abi lp64-signed-char \
  --c-struct-namespace Musl.LazyConditional --entry guarded \
  --target-package Import.C.MuslLazy --target-version 1 \
  --source source/project.json --output original.bind.json
```

实际预检成功后得到程序图 `original.bind.json` 和来源记录 `original.bind.json.origin.json`。它们不是已接受工作区。审查来源记录中的实际符号、端口和图身份。

用原正式 `AUTH_BIND project plan`、自己的独立规则及明确审核的 `--approved-spec-sha256` 建立新工作区（`--edit-graph`），然后按 [AI-START.md](../../AI-START.md) 的图优先工作方式查询当前函数/节点、预览、提交；不要手改图 JSON 或复用他人 Pin。

实际这次图操作是读取当前来源记录中 `labs` 的 DefID、查询 `standard-find-expression` 的 `{"op":"prim","name":"gt"}`，再用 `standard-edit-options` 取得当前稳定 NodeID、原哈希和请求模板。仅把 `new_operator` 设为 `ge`，经原独立 Gate 提交。待你自己的明确审核通过后，从新接受 Pin 导出图（不能用本次历史测试的 NodeID 覆盖自己的工作区）：

```sh
"$AUTH_BIND" project snapshot-source --pin pin-next.json \
  --output edited.bind.json
```

反向转换读取当前图与原始来源映射；新 C 文件另存，不覆盖原始文件：

```sh
MAP_SHA=$(python3 - <<'PY'
import hashlib, json
with open("original.bind.json.origin.json", encoding="utf-8") as f:
    x=json.load(f)
b=json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
print(hashlib.sha256(b).hexdigest())
PY
)
"$TRANSLATE_BIND" translate-language --from bind --to c \
  --standard bind-0.1 --profile c-lp64-structured-switch-project-v1 \
  --source-dialect c11 --source-abi lp64-signed-char \
  --source edited.bind.json --standard-base-source original.bind.json \
  --identity-map original.bind.json.origin.json --expect-map-sha256 "$MAP_SHA" \
  --output reversed
```

若有拒绝，保留错误和当前 Pin，不改变检查器范围或自行修改哈希。原 adapter 对本次新增能力的拒绝是预期行为，不能用兼容性标签绕过。

## 源码来源及范围

公开前驱 Git `3b7bedd7948cc31c2b4b8c8d81ced37171c80e77` 的四个源码对象与当时原正式 V169 的对应有效源字节完全相同。新增文件在本目录 `source-overlay/`，相对实际工具根目录保存。源码前驱路径：

- [structured_switch.py](../bind-c-structured-control-project-v136/structured_switch.py)
- [c_structured_switch_cli.py](../bind-public-cli-release-v122-next/c_structured_switch_cli.py)
- [standard_language_translation.py](../bind-v169-c-callback-local-rebind/source-overlay/bind-public-cli-release-v169-next/standard_language_translation.py)
- [language_translation.py](../bind-v169-c-callback-local-rebind/source-overlay/bind-public-cli-release-v169-next/language_translation.py)

这是一个有限、实际验证的 C 源码兼容扩展。不是完整 C/C++ 兼容、任意嵌套表达式、外部函数授权、原生 Bind 机器码、Linux 内核编译或整体语言成熟的证明。
