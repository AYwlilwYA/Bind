# 原生程序启动：同一不可变原始摘要的局部复用研究

原27函数仓储r2真实native ELF，31轮轮换共93个实际进程，正例和错误结果逐字稳定：

| 实际完整调用分类 | 墙钟中位 |
| --- | ---: |
| --help（未载入程序） | 2.400ms |
| load/独立admission之后的未知入口 E_REF | 14.262ms |
| 真实业务正例 | 16.335ms |

第二行是原真实错误路径，不能把两行相减当精确阶段耗时。结果仅提示短程序启动/checked load可能主导，不能推广到长期运行程序。

原 host_driver.cpp 对同一已经检查长度的不可变 raw IR 计算三次 SHA-256：首次与链接只读原始摘要比对，再为 input_raw_sha256 和 checked_ir_raw_sha256 两个报告字段重复计算。候选把 raw 设为 const，第一次原摘要身份检查原样执行，只复用该单次结果写两个报告字段。不同数据、不同阶段的 canonical SHA 和 verify_native_v5_plan 独立admission保持原样。

在真实原已编译 digest.o 和从实际原已链接ELF只读取得、核对原SHA的87048B嵌入checked IR上，9组交替原三次/候选一次，每组各1000轮。每份真实摘要及报告结果一致：

- 三次摘要中位1.540ms；
- 一次摘要中位0.450ms；
- 逐组差值中位节省1.031ms。

这是局部真实摘要工作量，不是经过改造的整启动加速或完整运行时验收。另用原digest.o做七个隔离摘要边界控制：真实摘要、修改字节、错误摘要、长度优先拒绝、空输入不符、空摘要匹配、不同内容正确摘要，原/新第一错误或两个字段皆一致。解析/类型/独立业务错误不由这项摘要小实验验证；它们在真实源候选中保持不变。

原/新 driver 整个源文件均由准确原锁定编译器、相同C++20/O1/Wall/Wextra/Werror及原源/头文件通过真实 -fsyntax-only，无警告；原源所有文件与原记录hash未变。候选未编成新实际driver.o、未重建kit、未完整链接或真实程序运行，不能冒充正式后端。

## 最小源补丁

raw-sha-reuse.patch 与 SOURCE-MAP.json 给出精确旧/新 SHA（只改一份 driver 源）。公开树没有单独存放该精确旧 driver 文件，但已从固定公开项目自有源码精确复建：SOURCE-MAP.json 指明公开提交 cc1756fedb1e65aebf173556775904fe4f5f3964、v112 repeated generic callable verifier driver 路径、真实 Git blob 和 SHA。该公开源与原 V37 源649行中648行一致；derive-v37-driver-base.patch 只去除其后来浮点分支恢复 V37 原范围，不新增旧能力，不改变原正式driver。实际从固定 commit 读真实公开 Git blob，放入**独立新源目录**的 V37 逻辑路径，严格 patch --fuzz=0 -p1 应用 derive-v37-driver-base.patch，复得原V37 driver 逐字节及精确SHA。再严格应用 raw-sha-reuse.patch 并核对新源码SHA，亦真实通过。无需发布完整旧driver或私有kit。此两阶段纯源码可公开复建不等于整个原kit、driver对象身份或新正式后端可公开自行构建；没有准确原依赖、原Core或真实runtime收据时仍拒绝。

要进到普通真实小工程完整验证，需要独立新源及身份：
1. 精确原kit、compiler/cc1plus及头文件/系统依赖逐项核对；在单独新源目录应用补丁，再真实新driver TU编译，取得实际新driver.o及依赖哈希。其他17个原runtime/Core构建输入仍逐件与原锁一致。
2. 现有真实原build_runtime.py的旧driver source/object SHA检查会正确拒绝新driver。不能覆盖它或伪造原manifest。新独立driver闭包和接受记录需明确新源/对象、原其余运行时固定身份；新原生编译器实际 source pin/profile/driver pin按实际构建更新。
3. 同独立真实checked IR分别由原/新后端实际完整链接，保留原独立检查和真实link审核，真实14业务规则、输入/燃料错误、交叉身份及不可变段控制；然后比较真实完整进程性能，不以局部1ms推代整体。

当前资源仅支持小源码和digest隔离实验，暂不另建全kit。保守下一次实际重建应预留至少24MiB额外可用空间（不是实测精确峰值；含新driver对象、编译临时、真实候选链接输出和保留失败），同时保留原runtime和全部唯一证据。真实每阶段测量物理占用，触碰既定空间底线即停止，不删失败或旧权威。

真实只读依赖补验：以原锁定 compiler/cc1plus 和相同C++20/O1/Werror/include 参数进行实际 -M；旧和候选各25逻辑本地依赖、358系统依赖。全部358系统文件SHA相同，25本地仅目标host_driver.cpp变化；48原源和18原runtime输入（7,696,704逻辑B）逐件旧锁等值。新driver对象SHA仍未生成。
