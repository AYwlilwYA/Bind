# 独立实验：真正 hosted C11 的单静态只读扫描导入 Bind

## 可以做什么
这是研究入口，不是已安装/注册的 Bind translate-language 新 adapter。输入一份普通 C11 文件、显式 static 函数符号、1..64 的只读值 span 上限，输出通过原正式 Bind 0.1 静态检查的标准源。它使用本机实际固定 GCC14 C11 编译 AST/SSA、精确系统头锁和已验证 Bool/canonical 类型候选，**不要求输入 C 文件的预登记 SHA，也不接受调用者提供的 raw AST/SSA**。本轮独立第二源 second.c 是自行编写的统计函数，不复制原 V95 的 le/utf8。

入口只接受这个非常窄的语义子集：单个 static leaf、二端口 readonly unsigned byte span + LP64 size_t length、scalar return，实际编译后的一个严格 index<length 的 0 起始/+1 单循环，所有 byte loads 受严格真分支支配、无 pointer escape/call/store，unsigned 安全算术和已证 local Bool。它不支持任意未知源、多个函数、输出写、未知头、指针可写、外部ABI、泛用指针算术、任意 C、SQLite 或 Linux。正负例均真实执行编译入口或拒绝，未审核子集不静默放行。

## 如何复建
保持目录结构（local_bool_candidate.py 在 hosted-research/ 的父目录），使用已经存在的 exact V186 工具包及同版本 GCC14/系统头。完整研究检查：

    bash hosted-research/replay-hosted.sh /path/to/exact-kit /path/to/NEW-external-output

或者只导入已知第二源（新外部目录不得位于源文件目录或 formal kit，也不得已存在/祖先 symlink）：

    PYTHONDONTWRITEBYTECODE=1 python3 -B hosted-research/hosted_leaf.py /path/to/exact-kit hosted-research/second.c tally 64 /path/to/NEW-external-output

输出 standard.json 是普通 Bind 0.1 标准候选源码，wire.json/ir.json 是本地研究传输/检查结果，不是已接受项目。原正式 CLI 的真实 preflight 命令：

    /path/to/exact-kit/bind-public-cli-release-v186-next/bind check --standard bind-0.1 --source /path/to/output/standard.json

已实际通过，status=standard_source_checked_not_business_accepted。用户仍需要按普通 Bind 工作流建立自己的项目、独立业务规格/规则 Gate、通过计划后得到已接受工作区及 ProgramPin 才能运行。这里不预设业务规则、授予业务批准或造 Pin；真实直接标准 run --source 返回 E_SCOPE（需要已接受的工作区+Pin）。研究运行对照使用原 core source/独立IR，不把它冒充正式 workspace 运行。
老正式 c-gcc14-byte-memory + C11 route 对 second.c 仍实际 E_FOREIGN_DIALECT、无图。原标准注册、原memory_ingest及原核心均未修改，不新增语言profile。

## Hosted 编译事实与隔离范围
- 固定本机 GCC/cc1 SHA a23ecab8.../02675980...，原 pinned core 72505742...，固定参数 -std=c11 -m64 -fsigned-char -O1 -fkeep-static-functions -nostdinc 和三层精确 staged -isystem。实际 GCC macros __STDC_HOSTED__=1、__STDC_VERSION__=201112L、指针/long 8字节、无__CHAR_UNSIGNED__；因此虽禁默认搜索路径，仍是 hosted C11，并非把 C11 假报 GNU/freestanding。
- header-lock.json 仅列实际 GCC -M 所见20系统头的根/相对路径/哈希（106872B），不包含、不公开系统头内容。实际导入读取本机精确哈希内容并临时复制到受限自己的三层 staging，源只能显式 stdint.h/stddef.h 各一次，不允许用户宏、include 变体、条件预处理/未知头、compiler extension、extern/volatile。实际 -MD 闭包21文件（1源+20头），精确集合及内容验证。固定 header lock SHA8bc55219...；环境变化即拒，非跨任意发行版兼容。
- 只 -S 不链接/运行原源；实际源及每个头复核、GCC输出/时间/内存有上限；不接受用户 compiler flags/plugins/executables/raw SSA。对实际单 static declaration 和 assembly 对象/导出/别名/额外 section 拒绝；old dominance/type checks 与受证受限 loop proof 配合，原 core effect_mask0。研究范围是可信本地固定工具链和受控 staging，不是针对恶意并发路径篡改/编译器漏洞/通用 OS 沙箱保证。
- 输出新外部目录，审查祖先属主/模式和 symlink；所有实际编译临时内容都在自己 mktemp 目录，退出清理，不删用户输出。源和 formal kit 不写入。

## 实际结果和复现
真实第二源 SHA04dac444...，实际 staged AST 72915883.../SSA ef1d7e73...，3个编译 local Bool。真实 canonical induction（严格 less-than、0、+1，移除唯一backedge余CFG为DAG），1只读byte load，无 call/store/escape。原 pinned core check + 独立 check-ir + 原 direct.fresh + 原正式 CLI standard preflight 同一 checked IR SHA4bbda6dd989bd4b03617e7e3bee94144992f726c5cbb957c4bf7aba524cd45fb。
326组输入（含所有256种单byte、0..64长度、随机及边界）：原C GCC/UBSan 652次、Bind source/IR 652次，真实输出同独立Python oracle，source/IR steps相同。8运行负例精确 E_BOUNDS/E_TYPE。9真实入口拒且不生成输出：未知头、用户宏、未知外部call、mutable pointer写、i+1越界未证、外部导出、动态不安全shift、非unit循环、static状态。最后完整脚本重新跑通过，wire、标准源、IR和receipt四文件逐字节复现（包括无原源SHA白名单的通用入口）。
- standard.json SHA6d032b8c3de945705dfe80172c501eacd4306d06fff3b993727b38bf57e56bb0
- wire.json SHA13bcdbffc1f9db33bcffb09da606a8d02a0fbbcce16b5783d4ba9adc64783e5e
- ir.json SHA4bbda6dd989bd4b03617e7e3bee94144992f726c5cbb957c4bf7aba524cd45fb
- receipt.json SHA3137f2f3a109a9055112afb581fd0ef477304af7e3d88b6d71bb6a2382df459b
未声明原 C ABI、正式 C11 注册、更未完成 SQLite/任意C/Linux；需正式独立审核后才能接入普通 translate-language。

## 仅原创候选文件白名单
独立审核后可公开这个 README、下列原创研究源码和仅哈希锁：
- ../local_bool_candidate.py 50e45efbda9acdcea45ba485feb85e2e3b8964a370984e196891be61ce5ff269
- hosted_leaf.py bdf84f709cfb7ae911e5a37ebb858ea60ce48335c057fb8f284514abdc39b726
- header-lock.json 8bc55219b91c76cfe58a30ea05d299042294c7d41ccce64fbb47e9ed178b3ff1
- second.c 04dac444bd4e4900e54a61f357d66256438660ac576139aa9e0c43f39cf541fd
- probe_second.c 6a8ac84848fdb36c7c15fdf775388300f4939de3448f26ea40c41a2a0eab0093
- test_second.py fadcad7fa76943f321712141b70267a74387fd5cd93053e70a8e88fc77c2cd19
- test_negative.py af5a75eb32281baa19fb0e7387a5207d714e3b0b896cc5d6ace4864caef6cb7b
- replay-hosted.sh f9e89051e36eab7b7864a765aa0b3fd856a2c6302e8e96cdc1f547b533413462
不发布原系统头内容、任何 private raw/生成图/IR/receipt/ELF/ProgramPin/DB/项目/测试结果证据。全部可从公开候选+固定本地工具链实际重新生成；不是把固定原样例SHA replay 冒充通用导入。正式源码仍只读，未提交。

后续：[两个独立 hosted 源的原项目 Gate 与持久运行](PROJECT-GATE-EARLY.zh-CN.md) 已真正通过各8规则并在新已接受项目各运行13次；含独立早退/双分支 C11，仍不是正式转换注册。

继续：[真实已接受图的有界值 C 反向生成](SPAN-REVERSE.zh-CN.md) 已从两真实图重新派生 C，717 组六路径4,302次一致；现有一般 C11 导入器仍实际拒绝这些多 helper 生成源，未声称完整往返。

后续：[受控生成 C 中单个解析函数的真实再导入](GENERATED-SCALAR-REIMPORT.zh-CN.md)：两份 C 真实编译重构同一新图和 IR，逐个256字节共2,048次验证，错误显式为值；仍不是整个业务程序的再导入，普通陌生 C11 入口不变。

后续：[两个真实完整业务 value-list 函数重构](GENERATED-BUSINESS-REIMPORT.zh-CN.md)：两份受控派生 C 的全6内部业务/值函数和新根接口，直接从真实GCC AST/SSA重构，717组8路径5,736次相同。新原标准项目各8独立Gate通过及保存运行。不是任意陌生C、生成CLI main或一般指针ABI。
