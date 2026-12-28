# Bind 自举扩展：四波真实固定点与边界

首波已冻结，不覆盖其图或证据。每一波仍以普通 Bind 稳定对象定义为权威：独立检查器校验源图，Bind lowering 发真实 IR，Bind codegen 发原生目标 C++，外部通用固定构建器只写入精确生成翻译单元并系统编译，不理解源语言/不替换 lowering。原生执行共享 Value/Heap/runtime；独立 IR verifier 是运行入口的安全关卡。

## Wave 2：纯同步、多出口、直接 rank-1 泛型

- `compiler/wave2-drafts/master_sync_wave2.json`：67 定义，独立检查器、lowerer、native codegen，保留旧首波。
- `stage2-evidence/master-sync-wave2-proof/result.json`：上一波实际 native Stage2 ELF 构建本波；本波两代实际 ELF 在 PATH 不存在独立目录编译同一个母图，完整 descriptor/源码固定点，实际泛型/多出口/旧 Scan 输出与错误负控。
- 一键新独立重跑 `python3 experiments/master_sync_wave2_fixedpoint.py --output NEW_DIR`。
- 不把上一波 stage0 参考 oracle 当成该 compiler 的编译实现。

## Wave 3：同步 closure/invoke/heap 与精确 effect

- `compiler/wave3-drafts/lowerer.json`：普通 Bind checker_sync + lower.with_effects。public lower 自行调用真实检查器，不接收外部伪称已检查的 effect map。实际 Emit closure/ref capture、invoke ordered stable port names、effect flags 由真实 checker 生成。
- `stage2-evidence/lower-wave3/`：实际旧 legacy_closures、legacy_combined、源图真实编辑后两个版本自产 IR，并独立与 stage0 describe 完整对照；IR-only runtime 组执行实际自产 IR 检验共享与独立闭包、递归/取消/回收/旧新版本 pin。
- `compiler/wave3-drafts/master_sync_units.json`：79 定义；机械合并相同 checker 定义时要求完整等值，实际 native units-codegen 发所有显式 TU。第一代由真实 Bind checker/lowerer 生成 IR，经独立 verifier、前代实际 native units compiler 生成译文。随后 `experiments/master_sync_wave3_fixedpoint.py --proof-dir ...` 让第一代整个 compiler native 自编译并从其实际 units 重编第二代。检查实际完整 descriptor、每一 TU hash、目标 ELF、原始旧 combined 与 capture-port 负控，完整性以 proof/result.json 为准。
- 适应性小 TU 并发是构建过程优化，host 不切分代码或翻译 IR。内存不足自动单编，所有输入源描述/每个 TU 均留 SHA 证据。

## Wave 4：异步、atomic、外部能力与包

- `compiler/wave4-drafts/lowerer.json`：真正 Bind 异步 checker 与单一 effect receipt、emit/wait/spawn/join、ordered stable edges、atomic begin/end、调用已声明 import。实际 `stage2-evidence/lower-wave4/` 四个冻结业务图（integrated, scale, payment, callback）整 IR 与独立 stage0 oracle 相同。运行组独立通过真实自产 IR 的 scheduler/100k/callback/atomic/业务决策，不能用这些组件证据替代整个 compiler 的 native 固定点。
- `compiler/wave4-drafts/master.bundle.json`：单一权威包源，五个精确版本对象包：app、front/checker+lowerer、linker、sync native units、async native units。两个后端本地稳定同名 DefID 不手工改名；实际普通 Bind linker artifact 在独立无 PATH 目录链接到 `master.linked.json` 115 reachable stable qualified IDs（projection，不以此手工编辑包）。compiler 接受 {source,profile}，profile 必须 sync/async。若 source 是 bundle，真正内置 Bind linker 先解析同一个精确引用/导出闭包，再调用 checker/lowerer，再按显式 profile 发 target units。如当前 sync profile不支持 async，明确拒绝，不暗中 fallback。
- 完整第四波 `experiments/master_unified_wave4_fixedpoint.py --output NEW_DIR` 要求第三波真实 completed proof；由第三波 native Stage2 编译第四波已由真实 Bind linker 产生的 projection。下一代则直接接受原始 bundle 并使用内置 linker 重编母图。实际 `stage2-evidence/master-unified-wave4-proof/result.json` **complete=true**：115 reachable DefID、116明确翻译单元，两代各50,420,270 dispatch，generated descriptor及每份源码严格相同、两次独立 fresh g++ 产生23,341,816 B整ELF同SHA短前缀e2abba2e。真实最终compiler又从原callback graph发async3TU实际ELF，授权时C事件21、无授权E_FFI_DENIED，同图sync profile E_UNSUPPORTED且不生成源；直接从原Std package bundle发37TU实际ELF，返回23业务字段、sum6/Unicode好🙂/gcd6等独立预期。完整证据中也保留实际输入、descriptor、两代ELF、build/执行回执和每份源码哈希。

## 固定目标构建入口

用户命令 `experiments/selfhost_cli.py` 是通用 transport/build glue（不调用旧 stage0），显式选择真实 native compiler artifact。例如：

```sh
python3 experiments/selfhost_cli.py --compiler stage2-evidence/master-proof/stage2/compiler \
  --interface source run SOURCE.json --args-file ARGS.json
python3 experiments/selfhost_cli.py --compiler WAVE4_ELF --profile async \
  --provider-lock HOST_TRUSTED_LOCK.json compile BUNDLE_OR_GRAPH.json NEW_ELF
```

提供 check（实际 compiler 通过检查并能为所选 profile 发目标描述）、translate（保留真实 descriptor）、compile（实际目标ELF）和 run（独立执行目标）；不会自动切回旧语言实现。冻结wave1–3使用 `--interface source`；统一profile版使用默认 source-profile。真实 Wave1 Stage2 CLI check/translate/run（19−7=12），错误引用 E_REF 和准确 path 见 `stage2-evidence/selfhost-cli-test`。真实 Wave4 Stage2 的同一个用户CLI实际check sync、async及sync拒原异步图，见 `stage2-evidence/master-unified-wave4-proof/cli-user-entry`；目标独立ELF真实执行分别在该波callback/linked-stdlib证据中。

```sh
python3 experiments/build_generated_units.py DESCRIPTOR.json NEW_ELF --jobs 2
python3 experiments/build_generated_units.py ASYNC_DESCRIPTOR.json NEW_ELF \
  --provider-lock HOST_TRUSTED_LOCK.json --jobs 2
```

成功 descriptor 仅含 `ok,kind,runtime,source,units`，units 由真实 Bind compiler发出，名字只能 entry.cpp + 连续 fn_0.cpp…，不接受来自图的编译 flags、provider 文件名或任意目录；host 不会切生成 C++ 文本。64 MiB transport 界限；不覆盖已有文件；输出每份 exact source SHA 和 ELF，真实 ELF/符号门禁，无 C++ 源 lowering / VM operation decoder（async 仍链接 NativeFrame/Scheduler 的执行内核，并非运行 bytecode IR）。受信任本地 descriptor 不是隔离的恶意任意 C++ sandbox。

异步仅固定 native-only runtime；host 必须显式提供所信任 provider object 锁，预编译 .o 的字节校验后复制到私有链接目录并真正链接，绝不为 AOT 重编 C provider 源码。锁本身是受信任构建配置，不是攻击者可改的图级数据，也不是签名/远程授权；原来 VM 用的同一个 C/event-provider机器码可见实际 build/aot.o 内嵌 SHA 对应。stdlib_host object 的固定链接依赖不等于授予文件/time/random capability；当前 async native profile的host入口仅 C/BindEvent，其他外部权限不得自动开放。

真实小目标准备和证据见 `stage2-evidence/wave4-async-units-builder`：native units compiler 的真实 callback descriptor 3 TU→实际 ELF；PATH不存在，C callback7→21 且 accepted=delivered1/live0；无显式grant E_FFI_DENIED；坏 expected provider SHA/路径穿越 unit 均拒且无产物。

独立可选构建试验 `--precompiled-support` 仅当代预编译固定 sync support 头，不改变编译器产出的单位源码，也不复用旧目标对象。真实13TU closure 试验逐个通过 GCC `-H` 确认实际使用，source SHA+整ELF字节与普通构建完全一致，真实Demo16/26；`stage2-evidence/pch-support-trial` 记录工具链、头哈希、每个unit和成品。头缓存约111 MB，在当前磁盘很紧时第四波默认不用，采用已验证的 `--jobs 2`，试验临时缓存自动清除。

## 完整性边界

当前 staged selfhost 底座仍复用系统 C++ 工具链和固定 native runtime；语言编译语义不借 C++ lower/emitter。宿主 durable journal/OS threads 的既有 SDK 验证、包资源、stdlib provider、真正完整业务压力与工具链之外各平台SDK是独立项目门槛，不能因组件或单元测试通过宣告全部 native 工具链完全自举。
