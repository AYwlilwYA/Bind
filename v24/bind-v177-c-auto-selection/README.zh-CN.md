# C 转 Bind：不用先研究每个兼容 profile

这是现有 `translate-language` 的有限外围改进，不新增 Bind 底层语言 profile，也不是任意 C/C++ 转换器。以前 Bind 0.1 的 C 转换必须先手动指定正确的适配器；现在对于三条已实际验证的路线，可以省去 `--profile`。

## 一条统一的命令

仍须告诉工具实际源语言方言和数据 ABI，不能凭代码文件名猜测。当前自动选择明确限定 **C11、LP64、signed-char**：

```sh
BIND=/path/to/exact-reviewed-c-adapter/bind
SOURCE=/path/to/score.c
mkdir my-bind-conversion && cd my-bind-conversion

"$BIND" translate-language \
  --from c --to bind --standard bind-0.1 \
  --source-dialect c11 --source-abi lp64-signed-char \
  --source "$SOURCE" --target-package App.Example \
  --target-version 1 --output imported.json
```

这里的工具需要有相应真实兼容组件。这个目录是实际核验的源码更新，不是正式安装包；本机公开学习版也不自动拥有正式 C 转换权限。一定使用实际入口绝对路径（Bash 中裸 `bind` 是同名内建命令）。

### 目前能自动选择哪些？

| 输入 | 自动选中的已有适配器 | 判定依据 |
|---|---|---|
| 一个 [score.c](examples/score.c) 类的闭合标量程序 | `c-i64` | 实际原版预处理及 pinned pycparser AST，严格 `int64_t` / `bool` / `_Bool` 函数签名、闭合定义 |
| 明确的 [C 保护分支三文件项目清单](../bind-v175-c-guard-return/examples/project.json) | `c-lp64-structured-switch-project-v1` | 精确现有清单 schema，成员 SHA，随后原真实 Clang AST 完整检查 |
| 明确的 [结构体固定数组扫描三文件项目清单](../bind-v176-c-array-scan/examples/project.json) | `c-lp64-embedded-array-project` | 精确现有清单 schema，成员 SHA，随后原 GCC/成熟 AST/独立 Clang 完整检查 |

文件名后缀仅用于确定输入是源码还是清单；不是适配器判定依据。声明的清单格式决定有限的候选路线，而原适配器自己负责真正支持与否；选择成功并不代表程序检查或业务通过。

对于多个标量函数，明确填写 `--entry 函数名`。对结构化 C 项目，仍须指定自己的身份命名空间、入口和目标包版本，因为它们影响稳定 DefID：

```sh
"$BIND" translate-language --from c --to bind --standard bind-0.1 \
  --source-dialect c11 --source-abi lp64-signed-char \
  --source /path/to/guard-project.json \
  --c-struct-namespace Billing.GuardTree --entry settlement \
  --target-package Import.C.GuardTree --target-version 1 \
  --output guard.bind.json
```

固定数组项目的现有清单自身声明了入口，因此不用再写 `--entry` 或 namespace。其他参数保持同样明确：

```sh
"$BIND" translate-language --from c --to bind --standard bind-0.1 \
  --source-dialect c11 --source-abi lp64-signed-char \
  --source /path/to/stock-project.json \
  --target-package App.StockScan --target-version 1 \
  --output stock.bind.json
```

这三个例子都输出普通 Bind 图和 `.origin.json`。转换没有批准规则、创建工作区、获得宿主许可或执行 C。下一步可以按 [图优先入门](../../AI-START.md) 用真实独立规则建立自己的工作区。

## 失败时看什么？

命令返回中的 `auto_selection` 会显示 `selected_profile`（如已确定）、选择依据、候选范围以及原始实际错误。比如：

- 普通 `int` 函数不是自动明确的 `int64_t` 形状；不会猜成 i64 或 fixed32。错误返回候选，需明确选择适用的现有入口。
- 同一标量文件多个函数而未选择入口：明确要求 `--entry`。
- 明确的回调清单属于另一种现有候选，但本自动选择范围尚未支持该路。
- 输入清单成员摘要变化、符号链接或源文件身份变化会拒绝。
- 已选定的适配器若拒绝某个 C 表达式或结构，会保留实际拒绝，**不会换个适配器再碰运气**。

不支持的目录、未知清单、其他宽度及 ABI 不声称自动适配。候选提示不等于支持证明。

## 反向转换仍使用原映射

反向时不要猜测适配器，仍须明确使用刚才实际的 `auto_selection.selected_profile`、原始 map 和原始 ABI。入口原来的真值验证、重新导入与身份检查都不变。例：

```sh
MAP_SHA=$(python3 - <<'PY'
import hashlib,json
o=json.load(open("imported.json.origin.json"))
print(hashlib.sha256(json.dumps(o,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest())
PY
)
mkdir reversed
"$BIND" translate-language --from bind --to c --standard bind-0.1 \
  --profile c-i64 --source-dialect c11 --source-abi lp64-signed-char \
  --source imported.json --standard-base-source imported.json \
  --identity-map imported.json.origin.json --expect-map-sha256 "$MAP_SHA" \
  --output reversed/score.c
```

标量输出是文件；结构化和固定数组项目输出新的文件目录（目录本身须不存在）。具体图编辑和完整多文件反向示例参考上表各项目文档。

## 有限实际验证

最终候选通过三条自动/显式真实转换对照：三个 Bind 图及其来源记录均逐字节相同，实际 checked IR 身份一致。三条原 profile 的显式反向均完成精确原映射重导入；两个多文件项目的反向清单再经自动入口导入，得到同一图。

11 个实际拒绝控制涵盖旧入口、不相符/缺失 ABI、未知清单、成员指纹错误、未经确认的标量形状、已经选择但原适配器不支持的表达式、多个入口未选择、符号链接、反向错误 map 和反向不指定原 profile。额外一次受控测试在选择后把新建测试源码换成**完全相同字节的新文件**，原真实适配器走正常检查，最终发布前身份复验返回 E_STALE，未生成图或来源记录。

不改变已有 C 谓词、源→IR 语义、目标后端、原 Gate 或任何正式安装授权。这只是三个既有真实路线的统一选择起点；没有覆盖所有 C 编译器方言、任意结构、通用机器地址或完整 Linux 内核转换。
