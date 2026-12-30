# V123：C 的两段只读字节输入，直接生成 AMD64 目标文件（实验能力）

Bind 语言标准仍为 **bind-0.1**。这里增加两件独立、明确调用的兼容工具，不更改普通 Bind 源码、现有标准或 V118 的四载体 ABI。

## 它能做什么

示例是自编的小程序 `fixtures/transform.c`：先提供 256 字节查表数据、一段 0–4096 字节输入，以及一个 u32 初值，每读一个字节更新 u32 结果。C 的声明由真实固定版本 GCC 14 的原始类型 AST、SSA 和控制流解析；两段借用输入转为 Bind 的两个不可变 `list<u8>`，长度由列表本身决定，初值是独立 u32。一次明确导入得到普通 Bind 候选图、稳定端口对应和实际原标准检查证据，**还没有业务批准，也没有建立 Store**。实际目标生成器从同一 Bind 图取得原独立检查 IR 并直接发出机器码，不再生成 C 让 GCC 编译该 Bind 实现。

## 如何尝试

本目录仅提供原创源码和自编示例。现有 **已准备并经完整核验的物理工具链**仍是必要条件：原普通 CLI、其精确运行时、历史 C SSA 模块和机器码生成模块、指定版本独立 V37 核及指定 GCC14 驱动/cc1（路径和 SHA 见 DEPENDENCY-SCOPE.json）。不能仅凭本 GitHub 源码 checkout 假定这些二进制已安装或可完整重建，不能用任意 GCC 或邻近核心替代。没有这些条件时先读示例和接口，不必运行；此发行不附二进制、系统编译器、完整安装器或第三方 C 项目。

在上述已有工具链中，令 KIT 为实际物理安装根，CLI 为该根下真实已核验的 `bind-public-cli-release-…/bind`。下面命令在本目录执行；所有输出必须是安装根外的全新路径：

```bash
python3 ssa/import_readonly.py --kit "$KIT" --cli "$CLI" \
    --manifest fixtures/project.json --output ./my-candidate
```

- 查看新目录的 `source.json`（候选 Bind 图）和 `origin.json`（真实源、端口和原标准检查结果）。其中 `source_candidate_sha256` 是精确候选源身份；不要自己编造。
- 独立模型 `fixtures/oracle.py` 提供事前计算的预期。原 C 仅用于对照，不是 Bind 编辑后的第二份权威程序。
- 要生成直接机器目标文件（不是应用程序、不是已接受项目），使用刚才真实返回的 `source_candidate_sha256` 作为 SOURCE_SHA：

```bash
python3 borrowed5/borrowed5_emit.py --kit "$KIT" --cli "$CLI" \
    --source ./my-candidate/source.json --expect-source-sha "$SOURCE_SHA" \
    --output ./my-transform.o --manifest ./my-transform-abi.json
```

ABI 清单给出真实导出符号、按稳定 PortID 的载体顺序、检查 IR 身份和状态码。调用者使用 SysV AMD64 ABI：`uint32_t status(uint64_t *out, uint32_t *fuel, ...)`，之后根据清单排列输入；每个借用列表是 `const uint8_t *`、`uint64_t length`，u32 使用一个 64 位整数载体。不能自行按显示参数位置交换载体。真实已测顺序为 table 指针/长度、data 指针/长度、seed，第五载体由栈 `[rbp+16]` 读取。调用者负责提供在整次调用期间有效、初始化、稳定可读的内存，以及正确对齐、互不重叠且不和输入重叠的可写 out/fuel 单元。输入段可以重叠，空段允许 NULL。接口不能验证任意地址是否真实有效，错误状态下不得认为输出值已更新。

## 已有实证（不是源代码自动复现声明）

- 实际固定 GCC C 类型/SSA 导入、原 Bind 标准源检查和独立 IR 检查通过。
- 105 个自编独立用例，在原 C、Python 独立模型、Bind VM、独立 IR 下结果一致。
- 原 Bind 机器目标文件实际为 AMD64 ET_REL，8232 字节机器码；无重定位、未定义符号、外部运行时。实际独立 no-libc 调用者对同样 105 个有效用例检查值和 fuel 一致，另有 NULL 空段成功 1 个。
- 实际 16 个负例：bad_argument 状态 3×13、bounds 状态 5×1、budget 状态 2×2；旧四载体接口仍拒绝五载体。
- 测试使用独立自编例及已有核验工具链；不附实际 ELF、编译器 dump、私有 Store 或审批数据。此源码发布本身没有再次进行完整安装或运行复验。

只承诺这个无调用、无写入、同步、有限的只读字节与 u32 计算范围；不声称通用 C 指针转换、任意内存安全、反向 C 转换/重导入、参数 PortID 重排变体、通用 Linux/驱动/内核、普通项目直接编译整合或全量安装已验证。混合指针来源、原始地址比较、volatile、写入、宏/头文件/typedef、回调、递归等不在这个入口的初始支持范围。旧四载体 ABI 不升级、不放宽，普通项目 Gate/CAS 权威不变。
