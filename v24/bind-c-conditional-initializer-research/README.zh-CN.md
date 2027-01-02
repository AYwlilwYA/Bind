# C↔Bind：带惰性条件的新局部变量初始化（源码候选）

此前 [V173](../bind-v173-c-conditional-tree/README.zh-CN.md) 与 [V175](../bind-v175-c-guard-return/README.zh-CN.md) 支持 C 三元条件返回和已初始化变量的条件赋值，却拒绝常见的声明初始化：

```c
long rate = mode == 0L ? 19L :
            (units == 0L ? 17L : unit_rate(amount, units));
```

这是自行编写的 [两编译单元及共享头](examples/) 中的计费程序。只在分母非零且确实需要计算时调用另一个 C 文件中的 `unit_rate`，然后应用价格限制。把该声明转为普通函数调用式 select，会可能同时计算未选中的分支，错误执行除零等操作。

本候选只修改原 V175 的一个真实 libclang 19 AST 适配器。语言仍是 Bind 0.1，不新增 profile、原语、运行时、宿主权限或 ABI。**不是正式 CLI 安装更新，也不是把 C 代码文本嵌入图。**

## 图与反向转换

原真实 C AST 的 DeclStmt/VarDecl/ConditionalOperator 被转成：

```text
内部绑定 rate=0（不可由 C 初始化表达式读取）
条件 mode==0
  true  → rate=19
  false → 条件 units==0
             true  → rate=17
             false → 调用 unit_rate 后赋给 rate
后续原程序语句使用 rate
```

内部零值仅保证原 Bind 可变局部绑定存在；转换完整条件树后才把真实 C 的新变量加入作用域，因而自引用拒绝。每条分支都赋给同一局部身份，只有当前分支生效。现有原核心检查并实际执行图和独立 checked IR。

生成 C 时检查不可见内部零绑定、紧接的条件树、全部叶子目标身份和不含对新局部自己的读取；再从当前图恢复真正的 `long rate = ... ? ... : ...;`。内部零绑定不是可改的业务值，不输出为 C 的多余初始化。若图变更破坏约定则拒绝，不用旧函数体拼回行。两个版本的生成 C 都重新经过真实 Clang AST 导入，图和声明/调用身份完全一致。

本轮支持明确限定于 C11 LP64 signed-char，已具备真实闭合标量来源的函数体顶层、单个自动、可变的 signed-long 新变量和原 V175 已有的有界条件树表达式。继续拒绝 const、static、多变量声明、自己的初始化值、隐式整数真值、非既有表达式中的任意三元、未支持指针/外部调用等。作用域、C 未定义行为和其他原边界不放宽。

## 亲自复现有限证明

本目录的 `structured_switch.py` 是基于原公开 V175 源码的候选完整文件；`structured_switch.patch` 是精确局部差异，`test-conditional-initializer.py` 是原始独立复现脚本。它直接加载真实 AST 适配器模块，不需要向当前安装目录写入或复制工具。需要实际已核验的 Linux x86-64 V186 安装、原固定 libclang19、GCC 与 UBSan。不要用不同工具的版本假冒；脚本核对原适配器、Clang 元数据及实际安装标识。

从完整仓库根目录，把示例路径替换为自己的实际安装与新的独立输出目录：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -I -S -B \
  v24/bind-c-conditional-initializer-research/test-conditional-initializer.py \
  v24/bind-v175-c-guard-return/source-overlay/bind-c-structured-control-project-v136/structured_switch.py \
  v24/bind-c-structured-control-project-v136 \
  /actual/verified/Bind-V186 \
  /actual/new/condition-initializer-proof
```

也可以先从真实 Git 对象投影最小 AST 文件（**不是正式工具安装**）：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -I -S -B \
  v24/bind-c-conditional-initializer-research/projector.py \
  --repo "$PWD" --output /actual/new/adapter-folder
```

它只读取固定的公开 Git 源文件和本目录候选，校验 SHA-256，并在全新外部目录输出三份文件及路径/摘要回执。原完整 V175 AST 来源：公开 commit `a1284d90dc2ce4c8b31ab65446d4b445e23376ea` 的 `v24/bind-v175-c-guard-return/source-overlay/bind-c-structured-control-project-v136/structured_switch.py`（Git blob `7f0ef29aac9f7745ffc97f9eedcbd648b0194368`）；原 libclang shim 来自 `cc1756fedb1e65aebf173556775904fe4f5f3964` 的 `v24/bind-c-structured-control-project-v136/clang_meta.py`（blob `8c4d2e8d2a8985993400a76391f2238555a20260`）。不会下载、安装、替换旧源或获得权限。测试脚本也可将上例头两个参数换为此投影目录里的 `prior_structured_switch.py` 和目录路径。

不覆盖已存在的输出。只运行此自编写 C 示例和独立测试，不操作用户工程或工作区，不接受业务规则或提交。脚本输出原始命令、真实回执、定义域独立预期、原图及单叶编辑后的图、反向 C、检查后的 IR 和独立摘要。普通 V175 已支持的条件赋值作为回归对照。修改后的本机 AST 模块尚未替换已发布 CLI 的组件 SHA，不得冒用正式权限、执行来源不明的输入或声称生产安装已支持。

## 实际结果与边界

- 原 V175 对上述 GCC 接受的合法 C 给 E_C_SCOPE；新适配器真实完成导入。
- 47 个互异 C 定义域输入，改前/改后两张图分别实际经 V186 原 check、原核心 source 和独立 checked IR 运行，合计 188 个来源/IR 结果与独立 Python 整数模型一致。已逐次核对完整激活轨迹，证实未选的除法调用确实未发生。
- 单叶业务值 17→21 的独立图测试实际导出新 C；原C、反向原图C及反向编辑图C各在 GCC 和 GCC/UBSan 两路径运行，合计 282 个结果一致，无 sanitizer 诊断。反向两图再由独立的 libclang AST 转换，源图与身份精确一致。
- 10 个拒绝控制正确（含原适配器拒绝、新候选六种输入边界和三种反向破坏），额外 4 次核心 source/IR 执行域外 MIN/-1 精确 E_OVERFLOW；实际 C 从不执行该未定义输入。旧支持的条件赋值原 graph、origin、emission 精确保持。
- 新图是独立未接受的 detached source，真实正式 V186 check 已通过，但当前公开 `project plan` 的普通直接根入口仍拒绝该未接收入图（E_SCOPE）。这项研究没有真实项目 Gate 或 Store 提交，不声称已扩展正式项目入口。

有限研究通过，不能推论全 C、所有数据类型或 Linux 内核已经兼容。原 C 来源、测试和适配器源代码可独立检查。
