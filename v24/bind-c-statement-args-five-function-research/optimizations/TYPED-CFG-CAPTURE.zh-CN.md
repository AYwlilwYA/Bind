# 官方编译器到 typed CFG 的最小可复现样例（内部研究接口）

这是现有五函数 C→Bind 附件的内部研究代码，不改变原 forward 入口/权限，不是新 Bind 命令、完整 C 前端、已安装语言能力或原生 Bind 后端。保留 Bind 0.1、原许可证及目标14。原两个 forest/活跃性 helper 与原文档历史陈述仍保持原字节，新进展不重新解释以前的实测。

## 自有 tiny C 示例，一条命令

只运行此目录提供的自有 `examples/tiny.c` 与预先独立编写的 `examples/EXPECTED.json`，不读取用户任意 C 内容、旧项目、历史 graph/IR/model 或私人输入。依赖真实已信任本机 GCC 14.2.0（实测 Debian 14.2.0-19）、官方 libclang 19.1.7 shared library（实测 Debian clang 19.1.7 (3+b1)）及 Python 支持 ctypes。这里使用**官方 libclang C API cursor AST**，并非调用 `clang` executable；系统是否安装 clang driver 与本样例无关。先确认本机实际工具及来源，路径必须显式指定，程序记录真实选中工具文件 SHA/身份，不把本机 hash 当作上游签名、自认证或系统 sandbox。其它版本、SSA 格式或工具身份不宣称支持。

从源码目录外的自己的工作目录执行（以下三个 shell 变量由你设置为真实路径；运行目录必须不存在）：

```
python3 -I -S -B "$ADDON/optimizations/reproduce_tiny.py" \
  --gcc "$GCC" --libclang "$LIBCLANG" --workdir "$NEW_WORKDIR"
```

`ADDON` 是原五函数公开附件目录；`GCC` 和 `LIBCLANG` 是绝对、真实受信工具路径；`NEW_WORKDIR` 是绝对、未存在、父目录已存在且独立的路径，不能在源码附件内。原目录已有文件不会被覆盖，也不要把 workdir 指到自己的已接受项目。`-I -S -B` 避免环境 Python 模块/用户 site/pyc，脚本只选择本目录精确 helper bytes；已有额外 cache 不自行删除。真实工具在受信本机执行，不能抵御同用户/OS 恶意替换；不应把不可信程序当 GCC 或 libclang。

脚本在新 workdir 先记录 source + 独立有限期望、实际工具/cc1 身份、真实 argv/env/cwd/rc，GCC真实 SSA/actual -v cc1 invocation、官方 Clang AST metadata，单独链接 own native .so 并实际验证10个值。之后使用实际 capture bytes 和已选 receipt SHA 调用内部 `gcc_typed_cfg.derive`/`typed_cfg_contract.verify`/`optimize`。不从历史私有 dump 取数据，不猜 φ，不生成假官方元数据或接受权威。不调用原 Bind core/任何业务程序，不输出已安装 manifest。`RESULT.json`、`ACTUAL.sha256` 及真实元数据/本机工具记录留在自己的运行目录（不要上传其中 raw 编译器数据/系统路径/本地程序证据给别人）。如果失败保留这一目录，只有显式选择新的目录才可重新试，不能覆盖。

## 这次实际结果

单条 intended runner 已在精确上述真实工具上实际通过：原生 C finite fixture 10/10（仅 own C，不是 Bind runtime）；真实 GCC/Clang 的两个函数成功进入纯结构 verifier：

- `identity`：2块/1边、真实无φ → `PASS_DETACHED_FRAGMENTS`。是结构性优化片段，无完整 dispatcher/原 checker/独立 IR 或真实 Bind execution 证明。
- `select_value`：4块/4边、真实 scalar φ1 → verify PASS、optimize `E_SCOPE`。不假设 phi 可以省略，因为真实 sequential/parallel phi lowering 还未接通。
- `unsupported_add`：确实有真实 GCC SSA 算术，当前窄 parser `E_SCOPE`；原生 C 正确也不代表当前 C→Bind 可以转换。

独立 capture helper 和原 typed CFG 纯结构层已分别复核：先前 own synthetic 32 项（4正向、28拒绝）是结构控制，不是32项实际 C；此前真实 compiler capture 和6个 tamper/metadata controls 另有私有证据。本次新 runner 的旧 workdir 再用会实际拒绝，原 evidence bytes 不变；不宣称抵御恶意机器。原大型 forest 各版本旧52/104、9/104 等是其他已记录研究 artifact 的样例，**这些 10 个 native C case 不能算入它们，也不是新的实际 Bind 10-case Gate**。新 runner 不增加原 Bind 预算、语言能力或生产批准。

## 内部 API 与下一步

- `capture_ast.capture(source,library,expected_library_sha)`：有界已选本地 C，真实官方 libclang cursor/类型/宽度/定义证据。当前受信本机用途；完整 compiler/依赖闭包、环境和外部 provenance 验证仍需上游真实 capture。
- `gcc_typed_cfg.derive(source,ssa_raw,ast_raw,receipt_raw,expected_receipt_sha)`：拒绝 raw hash 不符，读取完整上述 capture 关系，返回按实际 compiler function name 的 `(body,types,origin)`。`derive_function(name,body,ast_types,origin)` 由实际 GCC details-blocks predecessor/successor flags、Clang exact type/width、实际 SSA/phi/branch/order 产生 canonical typed CFG。只支持当前 bool/i64 copy、direct return、fixed bool branch 和 scalar phi structure 等窄格式；不解析完整 C 或任意 compiler dump。
- `typed_cfg_contract.verify(raw,expected_raw_sha256=...,expected_origin=...)`：128KiB、blocks128/edges256/ops256/SSA128/phi64/nesting32 范围，完整 reciprocal reachable CFG，SSA unique definition/dominance、typed phi per-edge。仅 structural proof/liveness planning，明确 `origin_authentication:not_performed_here`。未知动态目标/raw AST/不完整φ/不支持类型/算术等拒绝。
- `typed_cfg_contract.optimize(...)`：无 executable φ的小子集，返回 original forest detached fragments，不完整程序、不执行、不创建 approval/Store。已验证完整的 scalar φ仍拒绝实际 emitter，未来真实并行移动 lowering 必须另独立证明。

后续在原 forward addon 的真实 `lower.py` projection/domain_types/emit 接 capture proof 和优化，不增加新语言命令：先扩展真实官方 compiler metadata、闭包/别名/初始化/整数语义/phi/memory/控制流完整性，原默认路径和真实输出不动；只有真正 admitted 候选才能走原真实 Bind check/translate/check-ir/独立测试/原 cap，不能因本样例 native C 或结构通过便跳过原 checker。


## 后续已实际验证：真实标量 φ 到 Bind 0.1 值执行

前文原 `typed_cfg_contract.optimize` 仍拒绝 executable φ，原有 forward 路径不变。新增内部纯函数 `scalar_dag_lower.capture_to_drafts` / `lower` 复用上述真实 capture 和 typed CFG 验证。实际 C 的 identity 和 select_value（后者真实 GCC 4块、4边、1个 scalar φ）已自动形成普通 package 及对应原 bundle wire 草案；不从旧 graph/IR 或旧参考答案取得程序。原 V37 的真实 check、translate、独立 check-ir 各两次全部通过；再由原 source 与独立 checked IR 各执行同一7项，14次实际返回与先前独立预冻结并实际通过的 native C 值一致，独立复核通过：

| 原函数 | 实际选定结果 | 原 Bind source / 独立 IR 步数（逐项） |
|---|---|---|
| identity | 0、i64 最小值、i64 最大值 | 8、8、8 |
| select_value | -9、5、i64 最大值、i64 最小值（两个实际分支） | 14、15、14、15 |

全为完整 i64 值、峰值1帧、静态效果0、无宿主端点/授权。原 budget 15M、maxframes120。最初真实 identity checker 已通过，但外层 harness 错把导出总数2当作可达定义数；保留首轮外层 HOLD，经独立确认原入口可达数为1后，仅修正测试期待，重新完成实际静态六项。后续14次真实值执行无失败，物理安装完整文件/目录/ctime 护栏前后一致；不追认其他历史完整性 HOLD。原 C native10中 unsupported_add 的另外3项仍不属于本次转换运行。

新 emitter 仅在原已验证的纯标量有向无环图中沿实际路径展开；true/false 顺序原样，选实际前驱的全部 φ RHS，先读进互异临时量、再绑定全部新目标，不合并可变槽。每条已验证返回路径写统一 typed result，最后原 End。128扩展块、24层、1024语句、128KiB输出上限；不支持循环/memory φ、复杂控制、动态调用、指针、任意算术或 ABI。当前 GCC parser 更窄，仅 admitted copy/固定布尔分支/标量φ，不能从结构 verifier 对常量或比较的支持推断任意 C 已转换。自有 `test_scalar_dag_lower.py` 有36个 Python 结构 evaluator 值对照、6个有界拒绝，**不是36个 Bind runtime**。

从已有文件使用（例示 API 调用，与已验证的原捕获重派生使用同一函数；这段便携操作说明本身未重新跑一遍）。先按上文 `reproduce_tiny.py` 真实选定 GCC 和官方 libclang，得到自己全新 workdir 的实际 capture。将 `CAPTURE` 和 `EXPECTED_RECEIPT_SHA256` 分别设置为该受信、实际核对过的 workdir 及明确选中 capture receipt 的 raw SHA；哈希不是外部工具真实性或批准：

```python
from pathlib import Path
from scalar_dag_lower import capture_to_drafts

capture = Path(CAPTURE)  # 本次真实 capture 的目录
draft = capture_to_drafts(
    (capture / "tiny.c").read_bytes(),
    (capture / "tiny.c.022t.ssa").read_bytes(),
    (capture / "clang-ast.json").read_bytes(),
    (capture / "CAPTURE-RECEIPT.json").read_bytes(),
    expected_receipt_sha256=EXPECTED_RECEIPT_SHA256,
    selected_functions=["identity", "select_value"],
    package_id="Example.CapturedScalar",
)
# draft["package"], draft["direct_wire_by_entry"], draft["proofs"] 暂为隔离候选
```

若使用原确切 V145/V37 真实工具，先验证完整物理安装，并把各 wire 按 UTF-8 canonical JSON（sorted keys、紧凑 separators、无尾换行）独占保存到自己的全新目录；不能写入安装树或覆盖旧文件。用原 core 的 `check` / `translate`（`--expect-source-sha` 指定已明确选中的 raw wire SHA）和独立 `check-ir`（`--expect-ir-sha` 指定实际 translate 得到的 canonical IR SHA），确认实际类型、准确返回和前置限制；`run` / `run-ir` 只对明确选中输入执行。入参用 proof 的 `ports_in_c_order`，不猜 C 参数顺序。上述实际证据是直接原 V37，**未实际普通 package 安装、业务 Gate、Store 或新正式功能**。不要把本地 captured metadata 的 hash 当上游签名。没有新增 CLI 命令、语言标准、任意 C 或 Linux/ABI 平台支持；未实测的其他源码、编译器或系统不承诺。
