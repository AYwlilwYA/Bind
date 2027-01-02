# G11：受控 compiler-generated C 再导入（窄 scalar helper，不是整个业务程序）

## 入口与证据边界
普通陌生 hosted C11 的原严格入口、正式 translate-language 注册和已接受图均不变。上一步派生 C 的普通单静态scan再导入实际拒绝，仍然如此。这里另做受控 compiler-owned 研究入口：实际指定真实 editable accepted Store/当前 Pin、已派生 C 文件目录、新外部输出。先直接复用已验证的 span_reverse.py 从当前真实 accepted source 再生成 C；与待导入 program.c 和 checked header **逐字节相等** 才允许固定 GCC 实际重放。旧图只用来认证生成来源；导入的重构器只读取本次真实 C 的 compiler AST/SSA，不读取旧 graph sidecar、不复制原图、不嵌入原业务源码，不接受外部传入 raw AST/SSA，不授宿主权限。
- 上一步真实两份派生 C program.c SHA分别4177926a94fc431bf0f1d9c126e4e8e2175c9871e17f5e8f3960dd125e601a6e、c3574f5c3b6d41742648ca41f10212f74cff1279865fac7f38441be771f859de。
- fresh compiler：GCC14 pinned C11 hosted LP64 signed-char -O1 -fkeep-static-functions；-nostdinc + 三层实际锁定 header staging。generated-header-lock.json 只含47系统头路径/哈希（272543B），另实际生成 C 和 exact bind_checked_width.h，真实 -MD 全49依赖精确集合/内容（含原 asm/errno.h symlink目标的明确本地映射，stage为普通文件）。不发布、不分发系统头内容。实际 C 编译捕获完整 TU，受限资源，原源码/工作区不写入。
- 完整生成 C 的多内部 helper、内联 checked math、value structs、main/stdio/exit/strlen 等仍未整体翻译。实际 GCC SSA 的 main 两次调用 private bm_hex_nibble，第一 nibble 左移4、与第二 OR 后写 byte，观察到了真实依赖；main、该复合写入和业务循环没有重构。
- 本实验从实际完整 TU 选一窄独立生成结构：真实 private static bm_hex_nibble(char)。两份真实派生源实际 compiler AST/SSA重放分别验证 plain char signed8（compiler promoted ABI argt i32，不冒充外部 ABI）、u32 return、8 CFG blocks/9 edges/1 phi；只有整数 SSA assignment/cast/plus/比较/分支/phi/return 及不可返回的精确 bw_trap("E_TYPE")。实际 signed 加法 range-checked，unsigned wrap 明确，实际 SSA operands/path dominance及phi原前驱核对，无循环、未知操作或 host call。按实际 CFG 展开得到三正常返回路径、一错误终端，重构新 Bind scalar graph，并非原业务图/原函数体回放。

## 显式错误标签，不授宿主能力
真实生成 C 中 bw_trap 的实际 SSA 是 fputs(stderr, code)、fputc(stderr, LF)、exit70；实际原头锁、终点和 effect 皆查验。该真实不可返回终点只映射到明确有独立语义的 **值** 标签 {ok:false, reason:"E_TYPE", value:0}；正常 {ok:true, reason:"value", value:nibble}。不是执行 stderr/exit、不授 host permission、不宣称同一种 C ABI。通过核心 checker 与独立 IR，effect_mask0。对照用实际 C rc70+stderr E_TYPE 与该明确标签表示同一解析错误边界。

## 真正重构与全输入域对照
两份派生 C 经各自独立真实 fresh GCC AST/SSA重放+解析重构，新图与独立 checked IR逐字节相同：
- 新 graph SHA17bcd332b84770dca6ab2009bff32e385eaf0335f824795f3fcb9c9ce327c874
- 新 checked IR SHAc1d4b8d102e49c04f078977f062555427bf662aeebaad40a1db8a1d55c17fe7c
这不等于原已接受业务图 IR；仅新独立 scalar helper 语义。本次原 core source/IR 真实执行前不建立业务 Project/Pin。
实际 test caller #include 对应真实派生 C translation unit，仅为测试将无关原CLI main重命名、调用真实内部helper，不复制 C body、不导出为生产函数。每源独立遍历**全部256 byte输入**，原 actual C GCC14 和 UBSan各256，Bind新图 source/IR各256；每源22有效 nibble、234实际C rc70/stdErr E_TYPE且无stdout，全部与独立 ASCII Python oracle 一致，Bind返回上述明确标签，source/IR值和steps相等。两份共2048真实调用，另每源2真实错类型 E_TYPE拒绝。旧 accepted业务图没有被替换。
真实 provenance 负例把派生 C 字符比较条件改一字符，实际从当前 accepted Graph真实再生成后检测 program.c 不同、无新图；失败输入、raw stdout/stderr和专属目录实际保留。四个合成 SSA 内存负例（错误trap label、未知host call、signed arithmetic无范围证明、phi前驱错误）均拒绝，未创建/执行合成图。普通 C guard 未改，未假报完整 generated-C roundtrip。

## 怎样复建
先按 SPAN-REVERSE.zh-CN.md 从真实当前已接受的 editable test workspace 生成派生 C。再在同 exact kit/source 环境中执行：

    PYTHONDONTWRITEBYTECODE=1 python3 -B hosted-research/generated_scalar_intake.py /path/to/exact-kit /path/to/accepted-edit-workspace /path/to/accepted-edit-workspace/pin.json /path/to/generated-C-dir /path/to/NEW-external-helper-output

实际编译器捕获存于自己专属临时目录，成功 AST 无损 gzip 压缩并解压字节验证后删除重复未压缩文件；原SHA可核。失败 capture/原件和目录不删。生成 graph.json、ir.json 仅研究值图及真实检查，不改已有接受图。提供完整脚本编排供独立复审：

    bash hosted-research/replay-generated-scalar.sh /path/to/exact-kit /path/to/accepted-edit-workspace /path/to/accepted-edit-workspace/pin.json /path/to/generated-C-dir /path/to/NEW-external-helper-output

本次两源实际 intake、原 C/UBSan 全域、Bind source/IR全域及两类负例各步骤均已执行验证；完整脚本把这些实际步骤组合，未再次重复完整脚本以免堆积重复生成器和捕获。
下一步需真实 checked graph value struct/field/pointer index/loop/checked math helper call语义的通用识别和证明，再逐段重新构图并验证 whole-graph。不得用生成C SHA代替语义重构，也不能因 provenance 验证就放开陌生 C；正式C11注册仍未做。

## 仅原创候选文件白名单
延用上一阶段公开候选依赖 span_reverse.py、hosted_leaf.py、local_bool_candidate.py 等精确版本。独立评审后新增以下研究源码/仅哈希锁及本解释：
- generated_scalar_intake.py faf9e602e0b4f027869e593f4141c7d023c740930a73b322b7fc4875f44310ff
- generated-header-lock.json d8409c65ac18893a09f6d8e5b4ba9c855ed90eb2b96d1c1bae32761bc98c2452（仅47系统头路径/哈希）
- probe_generated_scalar.c da9f1fec2360994ba1ae1a692daa8f3048a45931fa7f6192a006fae155e8341e（测试include实际派生C，不含原body）
- test_generated_scalar.py f3cc638e8de3d532f8f9f7a763c2adfd962140dc98ea51491609967c0c236a73
- generated_scalar_negative.py 4cd4e665158c85fb802afb60da2380667aecb32fecee14f7c8558a970d863559
- replay-generated-scalar.sh cda651cca990d71c6488a0237b75029b5003ede12929164eddcc55c58bd23c51
不公开任何系统头内容、checked helper原头、原业务/派生C、accepted graph/Pin/DB、私有新图/IR、capture raw/receipt、审批、测试输出和失败原件。正式源/旧图/旧入口未改、未push。
