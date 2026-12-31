# Clean adapter 接口清单（设计，未实现）

不发布研究临时代码的 `/tmp` 固定路径、private ledgers、生成图和真实数据。不要重新建一个用户命令；现有 C→Bind narrow forward addon 如能真正复用时，经原真实入场路径接内部、默认拒绝未证明形状。

| 层 | 最小输入→输出 | 必须由官方真实工具生成还是纯函数 |
|---|---|---|
| existing forward source capture | 用户明确的本地授权原 C/自有头、exact GCC/cc1、Clang/目标/flags、原 path FD/identity 和受限环境 → 实际编译器 AST/type metadata、SSA/CFG、原源/依赖 SHA+闭包；前后重核 | 必须真实官方工具，不接受伪造用户手写 metadata/dumps；保留原 provenance、闭包、原工具链批准 |
| `parse_ssa_function`（由现有研究 `typedfn`/`splitfn` 抽取） | 捕获的 bounded actual text+官方元数据 → 实际 ordered instructions、完整 CFG predecessor/successor、entry/reachability | 纯函数，只支持明确编译器格式，未知/重复/不完整拒绝 |
| `prove_scalar_and_memory`（`scalar`/`aggregate_narrow`） | 实际声明/SSA/CFG/record layouts/calls → exact width/signedness/promotions、def/use/dominance、memory/aggregate initialization/alias/ranges、actual phi incl virtual-memory phi / closed call graph | 纯函数，但证据来源必须上游真实编译器；不能自行猜缺失声明、完整 alias 或 arbitrary C |
| `prove_selector_route` / `actual_compose` | 已核 helper source/official metadata 与 CFG边 → exact finite selector keys、不可达/总性、保原真实分支顺序、phi parallel obligations、unknown branch/loop/trap/call 未改变 | 纯函数，helper totality需真实 exact source/width证明，禁止从输出/旧 Bind graph/model 反推真实 keys |
| `build_transformed_cfg`（研究 `graph`） | 上述证明与真实原指令 → pruned synthetic routing、实际边/phi、完整 def/use/类型、exact allocation obligations | 纯函数，转换后重新证明所有 retained blocks/edges、实际 phi、must-def；不以旧结果替代 actual proof |
| `cfg_compact.allocation` / `balanced` | exact admitted scalar liveness/finite keys → same-type storage and scratch、确定性树 | 本包原纯函数，可复用；caller证明完整数据和 unknown key不发生 |
| `emit` + `forest.emit` | actual compiler block lowering + exact original synthetic go/trap callbacks +完整 phi/CFG → detached canonical candidate 与结构 proof | 纯函数，先真实编译器得来的 typed lowering，保原所有动态操作/表达式顺序，禁止 arbitrary AST rewrite |
| 原 public check / exact core translate / independent check-ir / bounded actual run | 新 detached candidate → 真实 accepted static receipt/independent transport，独立测试预期及实际 source/IR完整 typed value+steps | 必须真实 original toolchain/runtime，不能 cache/跳过原 cap 或 Gate，不自动批准/Store |

真实头文件依赖是现有公开 `v24/bind-c-width-project-next/bind_checked_width.h` 精确字节（也见 `...width-bidir-next/...`），先核原 compiler/capture 接口及本机工具身份，非本包重写系统/第三方头。原 C→Bind addon 的旧 `lower.py` 与 direct renderer `typed_cfg.py` 不同层，保持旧源路径不动。clean bridge 原 typed semantics 必须独立审查，精确 source inputs/outputs 与真实 first refusal 保留，再单独授权实际 current checker/runtime。新 helper 接口只是建议，未将临时研究脚本复制、去掉固定证据约束或声明已实装。
