# Bind 编译：我应该运行哪条命令？

先区分运行程序和生产机器码。当前公开默认学习工具支持原图工程的查询、检查、运行和事务编辑；不是完整的公开二进制安装包。**现在不要在默认学习工具上把 `bindlang compile` 当成已经能执行的通用编译命令。**

| 你已有的工具/程序 | 命令 | 实际范围 |
|---|---|---|
| 公开默认 `current` 或 `current-flow` 学习工程 | `./bindlang --context context.json run --args-text input.bind`（已有当前 Pin） | 普通执行；不是机器码编译。根 `compile` 实测拒绝 E_SCOPE；直接旧源码编译也实际缺 ABI 文件。 |
| 原匹配的正式工具包、已接受工程 | `"$BIND" project compile --pin pin2.json --target freestanding-object -O2 --output app.o` | 有界纯 signed-i64 GraphMove checked-schema1；原门禁与独立检查必须通过。这是原正式接口，有历史真实编译证据，不是 GitHub 学习安装。 |
| 独立合法物化的合并524源码、新独立纯源码（不是已接受工程） | `"$SOURCE_BIND" project source-local compile --source source.json --attestation "$ATTESTATION" --attestation-sha256 "$ATTESTATION_SHA" -O2 --target x86_64 -o app.o` | Linux AMD64；O0/O1/O2/O3/Os 五档均对有限 signed-i64 实例实际通过；产生 ELF .o 和 .manifest.json。不是通用编译。 |
| `current-unified-525` 注册候选 | `./bindlang --context detached-context.json compile --source source.json --opt O2 --output app.o` | 根帮助只接受 O0/O2 和 x86_64；候选 setup 实际被原保护拒绝，尚无注册后端到端编译验证。不要把此命令作为默认可用流程。 |
| 527 合并源码候选（含 Bool 和 SHLD 审核） | 暂无新正式命令 | 已核验源码闭包，独立实际类型和机器审计有证据；尚未物化完整工具、注册或验证整个新 CLI。 |

`"$BIND"` / `"$SOURCE_BIND"` 始终指向经过核验的真实程序绝对路径，Bash 自带的裸 `bind` 不是这门语言。已接受对象图是程序主体：使用现在的 Pin，而非重新导出文本、转换成独立源码绕过项目规则。独立源码/attestation 入口只处理自己明确独立的新源码。

## 目标和选项

- `-O0/-O1/-O2/-O3/-Os`：不运行优化、轻量、均衡、较激进、偏体积；O3 不保证更快。原正式/独立源码接口使用 `-O2`，根候选使用 `--opt O2`。均不自动切换语言标准。
- `app.o` 是本机目标对象，不是可直接运行的程序。必须遵循实际清单中的调用、燃料和错误协议；输出文件和清单都必须是新路径。
- 原正式 `project compile --help` 另列 tool、terminal、terminal-stdin、freestanding-borrowed-object、freestanding-borrowed-view-object、freestanding-byte-output-object、c-abi-native-product；这些是不同目标、不同资格边界，不能类比为任意目标均可用 LLVM 五档。C ABI 产品的独立真实历史说明见 [原正式产品](v24/bind-v158-accepted-native-product/README.zh-CN.md)。
- 顶层旧 `"$BIND" compile --help` 还列 i386、不同 emit、workspace 与 package 等参数；帮助声明不是这些组合均实测通过。当前公开独立 LLVM 路径只验证 AMD64 有界程序，不是 i386/ARM/Windows/Android/WASM 或完整 C ABI。
- 输入/类型/身份/原生目标不匹配可能被 E_INPUT、E_TYPE、E_SCOPE、E_PIN、E_TARGET_UNSUPPORTED、E_INSTALL、E_OUTPUT 拒绝。必须使用真实独立检查及新输出，不更改核验文件、不假造已接受 Pin。

## 需要深入时

[正式工程与独立源码两条真实操作路线](v24/bind-llvm-compile-route-research/README.zh-CN.md)；
[独立源码合并524重建](v24/bind-unified-source-524-research/README.zh-CN.md)；
[同一有限实例五档真实机器验证](v24/bind-llvm-unified-five-levels/README.zh-CN.md)；
[新审计的有限常量优化例](v24/bind-llvm-shld-five-levels/README.zh-CN.md)。
