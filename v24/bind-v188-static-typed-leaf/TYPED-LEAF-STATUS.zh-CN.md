# G11：真实 V95 内部 le 的 C/Bind/C 私有闭环，正式 hosted C11 前端仍待完成

## 真实来源、原版拒绝
- 公开源 Git main 8670521aceeba9062811d7360cbf5ad2db5afe40，原 V95 sqlite_provider.c SHA d833c521a403bc93f8c390f838d8fe97a704493c261e7b6dddcfe5685509cc64，未修改。既有 bind-v188-snapshot-module-actual 实际 GCC14 C11 LP64 signed-char -O1 捕获，完整 AST 9fde39fabbd06283e7a3e63c5509bbe6856b1a345911911523e10619daa95e6e，SSA 89fe40b45a6db923f9c9418b8e574e4865c57ace968ad637f7939158b2a986a5。
- 原真实 static le @144、utf8 @129 行。测试 C harness 只 #include 原完整 TU（不拷函数体、不导出内部函数、不提交给正式转换器），真实 GCC14 普通及 UBSan 成功。各527组 UTF8（严格Python decode oracle）、412组 le（Python int.from_bytes little oracle），两路1878实际调用全部一致。未执行原 C n>8 潜在无定义位移域。
- 正式 V186 CLI c-gcc14-byte-memory 对 hosted C11 原源 le、utf8 都实际 E_FOREIGN_DIALECT、无图；直接只读原 SSA parser 分别拒 uint64_t 返回别名、const uint8_t* 参数别名，不是正式编译成功。

## 私有语义桥
canonical_type_probe.py 从真实 AST 的 function_decl/type_decl/function_type/parm_decl/ptr pointee/unql 等边核验有限类型及 static 声明、argt 和 type 一致，uint64_t→unsigned64，size_t→unsigned64，const uint8_t*→64位指针 const unsigned8 元素。AST 节点号不是跨版本身份。只在测试进程中按实际证明追加 SSA type spellings，不修改原 parser/core/formal package，也不把旧 SSA 当正式可输入编译证据。三个纯内存负对照：canonical width 不一致、丢 const、pointer width 变更皆拒。生产导入应由受限编译器重放原源/头/flags，不接受自造SSA。真实 utf8 确认 alias 后仍遇 GCC _Bool local 不支持，未转图。
真实 le 经现有 memory_ssa.lower(private) 原 CFG→Bind：4块、2φ、1 byte读/1 pointer+、0写/0调用，无手写 le 算法，原 external scalar root 检查仍拒 actual external scalar root absent。k<n，n≤8 时 k∈[0,7]、8*k≤56，真实输入区域有效初始化，位移和读均在定义输入域；不承诺任意长度/raw pointer/别名/所有C。

## 实际已跑结果
原 pinned core SHA72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8。所有测试 effect_mask0；host default deny；无业务批准/Project/ProgramPin。
1. **变长值 span 测试 fixture**：Bind-only root 接收 bytes list<u8> 与 initialized，同长度且≤8，实际区域 id0/offset0、实际 len 传给原 private graph；没有对应C导出符号。checker、独立IR、原 memory_projection flatten GO；412组 Source/IR 824执行值与steps一致。原 memory_c 逆向实际拒 bounded actual byte memory list（错误分支 U64 list 形状不支持），无派生C。
2. **独立固定容量标量 fixture**：同一实际 private le lowering；另一自编测试 root 8×u8+u64 length，8字节均可读，从原C成功域零填充到8字节，length≤8 明确检查。相同真实 n 字节，非任意外部指针/ABI。实际 source check/独立IR/原 memory_projection flatten GO、IR byte equality。原 memory_c 从受检查图生成独立 C（不是源重放），GCC14 C11 和 UBSan 编译 GO。412组×4路 source、IR、派生C GCC/UBSan 共1648 实际执行，结果同真实原 C+UBSan/Python，source/IR steps一致。原 static 符号仍 private。
3. 16运行拒绝：变长 fixture span过长、metadata短、uninitialized 两路 E_BOUNDS，错误u64元素两路 E_TYPE；固定fixture len9/UINT64_MAX 在 source/IR 与两派生C E_BOUNDS，派生C rc70且无stdout。拒绝域不执行原C UB。

实际 private-le 有限算法 C→Bind→C 研究闭环已验证，不是正式 hosted C11 importer、直接C ABI、泛用 span C 逆向、utf8/statement_args 全翻译、SQLite或Linux完成。无新增语言profile或核心primitive。

## 最小通用适配下一步
1. Hosted C11 intake：保留旧 gnu11/freestanding manifest 和拒绝；外围受限重放事实交接绑定原TU/头/编译器+选项/ABI/静态声明/SSA可达闭包；不导出static或接受自制 raw SSA。
2. Canonical 类型依据实际 precision/signedness/qualifier/unql/typedef，拒冲突/未知宽度/去const/未知volatile；_Bool 需严格SSA布尔语义和独立检查，不绕过。
3. 只读 span 用已有 region identity+offset+length+初始化+借用期限，拒 raw address。固定容量显式n已验证，动态span逆向仍缺。le n≤8 是函数合同/真实调用者证明，不写死到通用转换器。
4. statement_args 的 BindCArg[3]/Params 精确记录布局、独占输出用既有持久 memory/state 返还；保留失败时原部分写入，借用 slice 不逃逸。尚未实现真实 record/write/alias 证明。memchr/memcmp 外部终点及其他外部effects保持已有拒绝，直到已核有限行为和原 registry/effects/权限检查通过。

## 可公开候选白名单（未提交）
只原创研究逻辑 canonical_type_probe.py、probe.c（引用已公开原路径）和本说明。当前脚本需前次真实 AST/SSA，不能单独宣称从干净仓库可复现；公开时必须先增加从真实公开V95源与真实GCC重放的明确步骤、独立评审并保持正式工具拒绝。只发布原创源码/文档；不发布旧私有 raw AST/SSA、任何私有生成图、authority/Pin/DB、receipt、ELF、项目、用户数据。原源不复制到新包。本次保留本地所有失败证据。

### 补充：已实际从公开原源重新捕获并重建
原创 replay-reference.sh 是精确 V95 own-source 研究脚本（非通用 hosted importer，依赖现有 exact kit）。固定 GCC/cc1/core/原 C/三已知项目头的 SHA，实际 GCC14 C11 LP64 signed-char -O1 重放得到 AST、SSA 完整 SHA 与前次一致（见上述），生成 canonical-type-proof、动态span研究fixture、固定标量研究fixture、flat checked graph、派生C program.c 均与原次逐字节一致。新 raw AST/SSA 在本次专属 /tmp 临时目录，重放结束清理；本地仅保存哈希和小型输出。此重放直接使用公开源+实际编译器，不读取私有历史raw作为输入；系统完整头闭包的长期锁定/隔离需要生产前端再实现。原测试 oracle 和已证运行结果另存，重放证明生成物完全重现；本次未重复1648运行。更新候选白名单为 replay-reference.sh + canonical_type_probe.py + probe.c + 本文（独立评审后），私有raw/生成物/权威仍不发布。

### 研究重放输出路径加固（最终候选）
最终 replay-reference.sh 仅接收三个参数：真实公开源根、真实独立 exact kit 根、一个不存在且位于两根之外的外部输出目录。先拒绝已有路径（包括断链）、父级遍历、缺失/非目录或 symlink 祖先、不安全祖先属主或非 sticky 可组/全员写权限，再比较规范路径（例如 Linux 双斜线变体），最后只新建权限 0700 的输出目录。原公开源码和 kit 内部禁止写入。固定 GCC/cc1/core/原C/三已知项目头 SHA 未改。临时重放使用专属 mktemp 目录，退出只清除该目录，不清除用户提供的输出目录。此为受信本地研究路径约束，不是防恶意并发文件系统篡改、系统头全隔离或正式通用 C11 导入的沙箱承诺。
实际标准重放在全新外部 /tmp 目录成功，原 AST/SSA 哈希及 canonical-type-proof、两 fixture、flat graph、派生C 五文件仍逐字节一致；不重复既有1648运行。九条实测拒绝：公开源内部、正式kit内部、双斜线规范变体、已存在、symlink祖先、缺失祖先、父级遍历、参数不足、非sticky全员可写祖先，全部 rc2，无新输出（已存在对照不改原目录）。
最终候选公开文件白名单仅此说明及下列三项原创研究源码：
- replay-reference.sh SHA256 382475edaf6317dc9683a89f617a82f03f536a5e77d6f1acd50c18de1f23bee7
- canonical_type_probe.py SHA256 880870ef83ef50f6fb85ed7d939d0200188ad7d87c1ec5f0d9c0f4af2c3abb4b
- probe.c SHA256 79a787c3011a05b97b79f71024fe1e10ecefaba6d152d427923e721e4ae89809
首次未加强路径约束的 replay-reference.first.sh、path-*、旧 raw/生成图/authority/Pin/DB/ELF 等均仅保留本地证据，明确不在白名单。公开前仍独立评审，不涉及 formal source、语言profile 或生产 ABI。

后续：[实际局部 Bool 支持候选](LOCAL-BOOL-CANDIDATE.zh-CN.md) 已在同一真实原 GCC 源中打通 UTF-8 静态叶函数，并完整复验 le；两组共 939 个输入、源/独立 IR 1,878 次全部匹配原 C/UBSan 与独立参考。仍不是正式 hosted C11 入口。
