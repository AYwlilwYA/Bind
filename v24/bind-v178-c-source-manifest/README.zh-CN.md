# 已有 C 工程：先生成可验证的 Bind 源文件清单

以前转换多文件 C 工程时，需要自己手写每个源文件的 SHA-256。现在这个小工具可以代劳。它读取你明确列出的源文件和（可选）编译数据库，生成已有转换器认识的清单。

**它不会执行编译数据库里的任何命令，也不会编译、运行或批准 C/Bind 程序。** 不新增语言 profile，不会查找未指定的项目、文件或凭据。

## 第一步：确定真实的源文件和编译条件

目前只支持原转换器已验证的相邻文件 C11、LP64 signed-char 子集。一份共享头文件和明确列出的 C 编译单元，不能自动寻找额外文件。两种现有清单格式：

- `structured`：普通标量结构化控制，例如 [三文件保护分支计费程序](../bind-v175-c-guard-return/README.zh-CN.md)。
- `embedded-array`：固定结构体数组，例如 [三文件库存扫描](../bind-v176-c-array-scan/README.zh-CN.md)。

如果已有 `compile_commands.json`，工具要求每行包含实际的 `arguments` 数组（不是 `command` shell 字符串），例如：

```json
{
  "directory": "/path/to/my-c-project",
  "file": "/path/to/my-c-project/rate.c",
  "arguments": ["/usr/bin/gcc", "-std=c11", "-m64", "-fsigned-char", "-I.", "-c", "rate.c", "-o", "rate.o"],
  "output": "/path/to/my-c-project/rate.o"
}
```

真正的数据库是这些记录组成的 JSON 数组。你必须明确列出自己的全部选定 TU；数据库中额外文件、重复文件或不同工作目录会被拒绝，而不是自动加入或忽略。

当前只接受明确的普通 GCC/cc token、`-std=c11`、`-c`、当前源文件、同目录同名 `.o` 输出，以及可选 `-m64`、`-fsigned-char`、`-I.`（或 `-I .`）、`-pedantic-errors`。这些参数只被检查，**不会被执行**。例如 `-D`、`-include`、响应文件 `@...`、插件参数、未审核的优化标志、shell 字符串都明确拒绝。不要把不认识的构建参数删掉后假称原项目运行条件相同。

## 第二步：生成新清单

在你明确审查的真实项目目录里运行（以下以计费例子三个编译单元为例）：

```sh
HELPER=/path/to/Bind/v24/bind-v178-c-source-manifest/c-source-manifest.py
ROOT="$(realpath .)"

python3 -I -S -B "$HELPER" \
  --directory "$ROOT" --layout structured \
  --header billing.h --unit rate.c --unit cap.c --unit settle.c \
  --entry-unit settle.c --entry-symbol settlement \
  --source-dialect c11 --source-abi lp64-signed-char \
  --compile-db "$ROOT/compile_commands.json" --compiler-token /usr/bin/gcc \
  --output "$ROOT/project.bind-manifest.json"
```

没有数据库？只在你确认这些已选源文件不需要额外编译参数时，将 `--compile-db … --compiler-token …` 换成明确的 `--reviewed-default-flags`。它不是用来绕过被拒绝的数据库参数。

固定数组库存项目则使用 `--layout embedded-array --project-id bounded-stock-scan`，列出 `inventory.h`、`scan.c`、`quote.c`、`checkout.c`，入口单位/符号为 `checkout.c` / `checkout`，其它设置相同。

成功后会得到一个新清单，其中每个源文件的摘要来自真实文件字节。工具会检查缺源、链接或路径问题、身份/内容变化、原有清单范围限制，并且不覆盖旧文件。返回中有 `compiler_commands_executed:false`、`translated:false`、`business_accepted:false`。若文件或数据库已改变，应重新审查，而不是手改摘要。

## 第三步：交给原真实 C 转换器

使用 [已有统一 C→Bind 入口](../bind-v177-c-auto-selection/README.zh-CN.md)。对于刚才结构化计费清单：

```sh
BIND=/path/to/exact-reviewed-c-adapter/bind
"$BIND" translate-language --from c --to bind --standard bind-0.1 \
  --source-dialect c11 --source-abi lp64-signed-char \
  --source "$ROOT/project.bind-manifest.json" \
  --c-struct-namespace Billing.GuardTree --entry settlement \
  --target-package Import.C.GuardTree --target-version 1 \
  --output "$ROOT/imported.bind.json"
```

固定数组清单已经包含入口，要指定目标包 `App.StockScan` 和版本 1，而不再手写 namespace/entry。原工具仍执行原真实 GCC/Clang AST、类型与 Bind 检查；只有后续你独立审查业务规则并明确建立工作区才有接受版本。

公开本机学习版不自动拥有正式 C 转换入口。这个清单小工具本身只是 Python 源码，无需正式 Bind 安装即可生成清单；真正转换必须使用匹配的经过验证的转换工具。它不复制安装清单或权威记录。

## 实际验证及边界

分别用上述两个实际三 TU 项目进行了验证：六次真实 GCC 编译由测试程序自行构造已审核的安全参数并记录为数据库（小工具没有执行它们）。两份来自数据库的清单、两份手动确认无额外 flags 的清单，与原来明确写出的两份真实清单逐字节一致。

随后执行了四次真实原转换入口。两组自动/显式 Bind 图和来源记录逐字节相同，checked IR 身份一致。两条真实项目路线本身的 C→Bind→局部修改→C→独立 AST 重导入证据见前两篇文档。

最终测试还覆盖未提供数据库参数审核、手动模式和数据库审核混用、未审核编译标志、shell 命令、错误目录/文件、额外 TU、缺源、符号链接、错误 ABI、已有输出文件，并在捕获后将新建测试源码替换为完全相同字节的新文件，真实返回 E_STALE、没有生成清单。没有完整 Linux 内核、任意 CMake 工程或任意编译参数自动迁移的承诺。
