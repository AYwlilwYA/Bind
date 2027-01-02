# G11：受控生成C的真实完整 value-list 业务核心再导入

## 本阶段实际完成
从两份真正已接受图所派生的 C 的实际 fresh GCC AST/SSA，重构两个完整业务值接口，含循环、区间计算、早退、checked read、pointer add及原边界错误。两份业务图的全部6个生成内部函数重构为新 Bind 图，另生成独立 value-root（bytes list<u8>, initialized list<bool>）。tally累计76 CFG块/48φ/7实际array reads；early累计88块/63φ/7读取。没有手写业务阈值或从旧图sidecar拷贝；旧图只参与前阶段实际生成C来源认证。新图IR不同于旧图，不声称结构完全相同。
仍不是任意C11、生成CLI main完整回导、直接C指针ABI、SQLite或Linux。前阶段解析helper已独立证明；普通陌生C和旧正式注册不改变。本研究限定两份已实际验证的generated provenance captures，不接受任意raw或未审核源。

## 来源及实证结构
前阶段 generated_scalar_intake.py 从真实当前 accepted editable graph重新派生并验证C/source/header；实际固定 GCC14 C11 hosted LP64 signed-char -O1 重放，47系统头哈希锁+生成C+原checked header共49实际 -MD 依赖。此次只接受上述两实际 proof SHA（tally a621b9db30f47e7aab1d74444da104f53472660d606e3064fa4764b69bff2ca3、early a923d81e4fc7e24430628e5458cb00edf3072fdeb0701827ac6ee80a41646eea），复核真实capture路径、生成C/原standard及IR来源指纹、实际compiler argv、gcc/cc1哈希、全部49实际依赖内容、fresh AST/SSA。重构器不读取旧graph/flat/IR body。
- tally staged AST de988162b2dad912d77d001fc09dbf5cfe36e469a53e46eb5662e9c9ecb328cb、SSA aae5275b9effc05efc2b35109f8b5ca527df27dc12eba432de82e53228bcaabf。
- early staged AST 4dc7da035ed871f749f4afdc533fb4e25668f671eadd256768f7233c0ba48ee2、SSA fb0549f892be2d0a9fad92c0818964877127d7142107839a7dab8afc35334356。
- actual GCC AST多函数聚合6个C record类型，字段宽度/符号、8或1024固定数组，并与认证后C仅typedef声明完整字段/长度交叉核对（不读C函数体作新图）。SSA连续完整record字段初始化、明确单元素list constructor才归并，拒缺字段/长度错。C list的len/data映射逻辑值列表，真实每个array_ref需同一list上的负值/upper判断false边支配read、base无多次重写。
- 实际CFG含循环/φ/branch；有限checked helper意义来自精确原checked-width header既有契约，实际编译后helper call width/sign/operation/wrap/checked flags核对，不接受任意helper名。单SSA定义、全部phi前驱、definite-assignment/clobber、受证byte/Bool ABI promotion均查证。C trap真实stderr+LF+exit70，业务call只接受明确E_BOUNDS标签，Bind映射实际checked OOB产生E_BOUNDS，不授宿主权限。
- 未识别类型/聚合/表达式/call/CFG/array guard拒绝，新图输出前原pinned core check+translate+独立check-ir真实GO、effect_mask0。独立复建两组graph/IR逐字节一致；不声称任意C所有输入等价。

## 完整八路线实际结果
717组（tally326，early391）×8真实路线=5736次：原C GCC普通/UBSan、派生C普通/UBSan、旧真实已接受图flat source/IR、新SSA/AST重构图source/IR，与独立业务oracle全部精确一致；新source/IR steps一致。tally最大585806、early1096679步骤，测试明确5M budget，不声称优化或性能领先。
- 新 tally graph123415ccbab9c906e14bafe2aac6c504dcd0a3dca5823240d3a85bf10d0d3417；新独立IR dd77d77287b13a118d84849d7bca90ae842425596c436d82ed231a80b3c62000。
- 新 early graph1fdfb5499893c99079529aaa3558f3e20f743aa7c9d8ed8ea9d386a418bfc4d8；新独立IR511194439e816cd1b162eba663f6ea360064ec34768cbe6644ab67a884df9c0f。
- 新图实际超容量/metadata不符/uninitialized拒，early另marker/prefix未初始化，两图错元素E_TYPE，共20条新图实际拒；旧图/派生C业务错误对照一致。early marker后的未初始化suffix两route真不读而返回100，与旧图/派生C相同。
- 故意变更来源proof真拒无图；9个合成内存结构负验拒绝：checked helper flags、partial record、list length、phi前驱、缺array bound guard、use-after-clobber、unknown call、foreign CFG edge、AST/source array cap冲突。仅诊断，不生成/执行伪图。真实失败raw/日志/原件保留。

## 新业务图真正通过普通标准和正式独立项目
新flat经原direct.fresh显式包装新 C.GeneratedReimport@1::value_root（非旧图/身份），原正式V186 check --standard bind-0.1 实际GO，status standard_source_checked_not_business_accepted；新package身份使IR hash与flat不同。
- tally新standard SHA9a01693b3164ab79afb48f768e6d1f87cb10ac9677805ab5d8eb5e48110cf7dd，正式IR6a27567a3a7f6082b9f7806ab6b0ff675d44cace0bd7b03311f2e0be08114c43。
- early新standard SHAc63c4f4e05aa52f270b43bffa8f05f6faabb3d253edb011385042c0beaa8988f，正式IR907020d555ab2732b26eee73e5004c8b0bce66599ca261548751511a32954f67。
- 两standard和独立规则重新生成byte exact。原独立8条测试期望保持、仅新entry/provenance；各新独立项目原 plan（不授权），新测试policy摘要明确测试批准，原完整Gate实际8/8 initial_accepted_receipt。两独立新SQLite+Pin/workspace，不复用旧授权。真实原 project run 各两个新输入：tally返回0、42；early100、2；持久DB/Pin/workspace读后hash不变。非生产业务批准。

## 复建（普通开发者）
先按 SPAN-REVERSE.zh-CN.md 从真实当前accepted editable Store生成C，再按 GENERATED-SCALAR-REIMPORT.zh-CN.md 真GCC provenance编译捕获（非任意raw）。该阶段输出 proof.json 与 local-capture-path.txt。新业务图：

    PYTHONDONTWRITEBYTECODE=1 python3 -B hosted-research/generated_business_intake.py /path/to/exact-kit /path/to/actual-capture /path/to/generated-helper-output/proof.json /path/to/NEW-external-business-output

原核心及独立IR在入口内先验证，再输出graph.json、ir.json、proof.json。失败checker原件当地保留。仅接受已证两provenance fixture，未知源走严格旧入口。
普通标准打包：

    PYTHONDONTWRITEBYTECODE=1 python3 -B hosted-research/prepare_business_standard.py /path/to/exact-kit /path/to/NEW-external-business-output tally

early替模式。生成standard.json及独立synthetic policy.test.json，实际formal check仅预检无业务批准。进入新项目目录，原 bind project plan --source 该标准源 --policy 该规则，用户检查并明确接受本测试独立规则后，用实际返回policy_sha256运行原 bind project start --source 同源 --policy 同规则 --approved-spec-sha256 ACTUAL_HASH。原独立Gate通过才生成实际项目和Pin；原 bind project run --pin /path/to/project/pin.json --args 输入bytes typed u8列表与initialized bool列表。真实用户业务必须另定自己的规则，不能套试验批准。
test_generated_business.py 完整八路线需新graph/IR、前次实际accepted-flat输出、mode与原/派生C真实test binaries，只把旧图作对照，不作重构输入；generated_business_negative.py 对已证capture做合成诊断。最终入口及标准打包再次真实执行，新graph/IR/standard字节重现。

## 新增可公开候选白名单
此前 generated scalar/hosted/reverse 条件及文件白名单延用；独立评审后只新增：
- generated_business_intake.py 1e9d33624180f5afc9b882920cce303ca026f6e9c80425a0b9c216e6311fe4e2
- generated_business_negative.py 36956555f5212618829d6f7ca9267ba4a2690964ff677454e8ab1d21d015e786
- test_generated_business.py d07d1eef8cb1c7d81fd9f06792db4304593acc8222e547d50fa076d7af73f9be
- prepare_business_standard.py f90599cc27ddc6bbd63f832dbdac3d3844d2164e41f73fdd243f05785089581b
- 此说明。
不公开私有raw/compiler evidence、旧/新业务图/IR、实际生成C、系统头/checked helper内容、Pin/DB/Store、批准凭证、receipt/运行证据/失败原件。失败原件保留；成功重复文件仅完整无损压缩并核对前后字节后移除未压缩副本。正式/旧图/陌生C guard不改，未push。两受证业务fixture不代表泛用C。
