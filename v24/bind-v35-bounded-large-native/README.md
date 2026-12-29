# V35：真正115/117定义母编译器的有界独立原生模块 profile

## 关键突破及范围
原母编译器源有118定义、实际115 reachable / 20,815 ops / 2,713,223 bytes。真实旧维护合并版117 reachable /20,977 ops/2,736,645 bytes。两者均由原冻结 common core 实际 whole-source translate 和 independent check-ir 检查，全部纯普通 schema1，0 effects、无imports/constraint/atomic/scheduler/dynamic。不是toy，也不是重复堆函数。实际完整母编译器自身首次在此独立 profile 原生编译并执行，处理其真实旧业务输入并输出既有编译器所需结果（其历史行为是生成C++代码或结构化诊断；本轮没有把母编译器的机器码生成走C++转换，也不等同于新完整语言自举）。

## 为什么旧profile不能直接跑
- 旧公共 shared native 编译的1MiB IR守卫实测E_PIN；冻结原直接代码生成器另有64函数/4096总ops边界。后两者是原生代码生成的资源/实现容量，不是源语言表达能力；旧 common core 确实独立加载了大于1MiB、115/117甚至129函数的真实 checked IR。
- 更重要的是从真实 V19 source-lock 精确恢复的 region_gate.hpp（SHA c290790a…）：旧 resolver 实际拒绝 >64 Program，且按 max_functions=64 编译固定 NativeEntry adapter table。这是旧driver的实际ABI/实现与资源准入边界，不是 Python 改一个数字就能合法消失。原文件、原resolver和旧公开driver均未修改、未代替、未绕行。
- V35只建立新显式 bounded-pure-two-bank-v1 driver。原resolver的代码/原64常量完整保留。新 resolver 使用两组各64个实际 native adapter，最多128函数；强链接的精确 checked-IR hash marker、原完整独立 loader、每函数直接 native entry、无 interpreted entry、完整idx/region映射。新 driver 再要求 schema1纯直接值、0 effect、无imports/constraints/atomic、无host/scheduler/trace；不授予更广能力。
- 新明确资源边界：整源8MiB canonical、checked IR4MiB、128函数、32768总ops；原每region≤4096；按真实 package@version / stable DefID 分割每个机器对象≤32函数、≤4096ops、≤1MiB；最多32partition、16MiB机器对象/dispatcher总字节、32MiB ELF。分区不是独立虚拟源或stub：唯一完整checked IR和真实跨区调用，最后独立全量检查、链接审计。旧默认限额完全不变。
- V19的25个真实driver源码和本地头文件全通过原source-lock从授权历史源/归档按字节还原；新两个driver源显式 diff；实际编译一次，依赖25源/头、358系统headers及实际cc1plus、原g++和kit/system pins核验。新driver编译SHA 51de93d67a4137bae0dc6e575acc42369320f16d229fe037b89b4b1484d0a644，以精确原冻结runtime objects和链接器real link。新 profile 总是从这些可信源重新构建私有driver，evidence .o只供审查、不作为缓存输入。

## 使用
    ./reproduce.sh /path/to/Bind-V30-independent /tmp/new-v35-repro

新目录，确切历史V26 CLI/core/kit及Linux AMD64/GCC14系统pins。也可单独：
    python component/large_module_build.py --release-root /path/to/Bind-V30-independent --source fixtures/mother.json --output /tmp/new-mother-aot
    /tmp/new-mother-aot/build-00.elf --args-file /path/to/approved-args.json --budget 150000000

支持一个批次最多4个真实普通bundle源；一次driver构建后逐候选执行完整检查、partition/native link，进程内稳定区域/partition对象可复用，任何拒绝无新ELF，旧接受产物不覆盖。明确独立工具链profile，不自动替换默认CLI。driver编译C++仅为基础设施与原生ABI适配；真实用户Bind机器code由V34稳定重定位encoder直接生成，非生成用户C/C++源码再编。

## 真实母编译器和维护版本
- 115母本5个真实包分7partition：Async14/3943ops；Front 25/4006、31/4095、15/3327；Linker17/2298；Sync12/3066；Compiler1/80。实际115全reachable、777调用site、275不同静态边、139真实跨partition调用site（81不同跨partition边）。每个真实机器对象在保护容量内，最终 ELF约6.1MiB，可直接执行。
- 历史维护版本117全reachable、783调用site、277不同静态边、111跨partition site、7个真实对象。实际源局部修改与新增诊断影响：2个partition字节复用，20个区域重编，97个区域真实复用。回到原精确母本：7partition及115region复用，完整check/实际link仍运行，最终 ELF字节恢复原摘要。故意坏稳定引用真实E_LINK，不产生候选ELF、不改原成功文件。
- 两版本各8真实VM/native对照，共16对。原2历史独立批准的有/错误编译目标完全保持预期（10082及2160步骤）；维护版6个旧历史独立诊断（missing/duplicate/unknown port、missing package、private target、missing local）包括真实新details全部精确匹配；原code/error保持。上述批准均为历史独立synthetic test owner，不是用户审批任何生产业务。稳定 native index表、全部115/117个实际链接region与dispatch、完整已检查IR及新profile marker在最终ELF逐字节审计；无可写/动态修改该区域、无interpreted fallback。
- 实际128边界（原真实母本+13明确合成probe求值）编译执行且真实旧expected保持、VM/native 10110步一致；129（原母本+14probe）原真实核心独立 check-ir承认129，新的有界native admission E_RESOURCE 无产物。新窄profile拒实际schema5普通多包程序，执行旧能力的 host grant / scheduler / trace 请求真实E_TARGET_UNSUPPORTED。旧公开母本编译仍E_PIN，已有结果目录拒覆写。边界probe仅证明边界，不用于宣称语言成熟或大型业务工作量。

## 成本和未解决项
真实初次driver构建约10秒、本体大型冷编译约2.70–2.85秒、实际维护版1.63–1.93秒、回原母本1.19–1.82秒（有限单机重复观测、全量source checker与独立IR admission及真实完整link均保留；不要和用户其它934指令生成C++数据直接比较）。还未实现跨进程安全cache、schema5高级语言特性大规模native、真正不限大小、全量语义checker增量合成或生产级新driver发布。下一步应低风险扩展严格独立可核验profile和实际大型工程，而非抛弃限制或核验。

## Public source-preview note

The two exact new driver diffs/lock and original encoder/core source are published. To reconstruct exact 25 driver sources without repeating prior source files:
~~~
python3 prepare_driver_source.py /path/to/new-driver-source
~~~
All 25 source identities must match the lock. Copy this reconstructed directory into a fresh disposable complete-component work tree as `driver-source` beside the corresponding original component source and driver-build-lock. Full actual compilation still requires the verified exact historical runtime, compiler/system headers and complete previously verified mother-project fixture from installed kit. This source preview does not distribute the large repeated mother variants, prior approved data, historical binaries or evidence. Actual full-kit result is not a claim that the public source preview is a standalone complete large-native kit.
