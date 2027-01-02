# 多目录 C 工程的来源记录（独立只读研究）

当前真实 C 适配器可处理特定闭合 C11/LP64 源集，但通常有相邻头/明确可达闭包的限制。现有自有 SQLite snapshot 工具确实有三个 C 编译单元、多个目录/头及系统头；其普通原 C、UBSan 真实通过，普通 Bind 转换却在来源输入阶段拒绝。不能因需要更多头就放宽原语义和承认规则。

本工具仅新建独立来源与观察记录，不是 C 转换器、编译器、语言 profile、接受图、业务规则或权限。原 V178 source-manifest、原正式CLI完全不改；它可在未来真实翻译之前作为受限输入核对。

## 明确支持范围

- 用户明确指定可信项目根、源及include目录、所有选定 C TU、原编译工作目录和既存证据目录。只读取所选TU和实际 -M 文档列出的 .h 文件，路径限明确选定项目源/包含目录或固定系统根。全部依赖路径先分类，再读原源字节；拒绝任意其他绝对路径、逃逸、未选C、重复、软链接、硬链接、非常规文件和读写竞争。
- 固定 Debian GCC14.2.0-19 的真实 gcc/cc1 字节；仅明确 /usr/bin/gcc-14 已知安装别名可指向固定真实 compiler，不接受任意编译器或文件链接。预定义记录核对 C11/LP64、signed-char、pointer/long/int 宽度。工具本身不运行 gcc/cc1 或编译数据库。
- 编译数据库每行必须是明确 arguments、directory、file、output，不接受 command 字符串。当前只接收 -std=c11、-m64、-fsigned-char、-O0 或 -O1、按顺序指定的全部 -I（各TU都要求明确指定相同集合）、单 -c 源、单 -o 及可选实际 AST/SSA 输出参数。这些输出参数只记录、路径须在证据根。拒绝 unknown flags、隐式ABI、@response/plugin/-include/任意-D/脚本或命令。不能删不认识的构建参数后假称原工程等价。
- 系统头仅限调用明确选择三个固定标准根：/usr/include、/usr/lib/gcc/x86_64-linux-gnu/14/include、/usr/lib/linux/uapi/x86。最后这一个源于真实 V95 的5个 Linux UAPI asm头，绝不是整个/usr/lib。只选择实际需要的标准根。
- 支持明确单 target GCC -M、简单安全路径、行延续及有限依赖；不支持所有 Makefile 转义。每TU≤256依赖，合并≤512文件、总内容≤4MiB。超过范围拒绝，不忽略真实依赖。
- record 写全新外部 JSON；verify 需明确旧记录 SHA、同一输入及记录文件，重新验证文件模式/大小/SHA、原参数和观察依赖。无覆盖。输出操作全部使用同一个已核验、持有的父目录描述符（同目录随机相对临时名、O_EXCL/NOFOLLOW、0600、同 dirfd 硬链接/fsync/删除本次 staging）；若输出路径父目录被替换或内容身份不能重新确认，即 E_OUTPUT_UNCONFIRMED，不盲目重试、不删除其他路径或已出现的输出。记录无原源代码字节、无原始 shell 命令，路径为 project/system/evidence 相对标签，保留原始证据字节哈希；不能从这一记录本身执行语言程序。

## 原编译数据已存在时的使用方式

示例为当前自有 V95 SQLite snapshot 组件，两个真实自有头目录及系统头。使用自己已经真实验证的原编译输入队列和实际 -M、预定义宏输出，不要求重新构建全部工具。

从完整仓库根运行如下命令，换成自己的实际外部证据目录、真实编译工作目录。EVIDENCE 中有 prior compile_commands、lp64-predefines 和三个真实 -M 文档；记录的 directory 与实际编译工作目录一致，真实 *.o 及 AST/SSA 输出路径在证据目录。

    REPO="$(pwd -P)"
    V=v24/bind-v95-http-sqlite-snapshot
    EVIDENCE=/actual/prior/compiler-evidence
    CWD=/actual/prior/compile-cwd
    OUT=/actual/new/record-folder
    mkdir "$OUT"

    RESEARCH="$REPO/v24/bind-c-source-intake-research/c-source-intake.py"
    COMMON=(
      --project-root "$REPO" --compile-cwd "$CWD"
      --evidence-root "$EVIDENCE"
      --compile-db actual-compile-commands.json
      --predefines lp64-predefines.txt
      --source-root "$V/src" --include-root "$V/include"
      --include-root native/include
      --system-root /usr/include
      --system-root /usr/lib/gcc/x86_64-linux-gnu/14/include
      --system-root /usr/lib/linux/uapi/x86
    )
    for n in sqlite_snapshot_session sqlite_snapshot_manifest sqlite_provider; do
      COMMON+=(--unit "$V/src/$n.c" --dep "$V/src/$n.c=$n.dependencies")
    done
    python3 -I -S -B "$RESEARCH" record "${COMMON[@]}" --output "$OUT/provenance.json"

    SHA=$(sha256sum "$OUT/provenance.json" | cut -d' ' -f1)
    python3 -I -S -B "$RESEARCH" verify "${COMMON[@]}" --record "$OUT/provenance.json" --expect-record-sha256 "$SHA"

记录的 schema 为 bind-c-source-provenance-v1，包括固定工具链身份、先前宏证据哈希、原参数哈希/规范化实际参数（保持次序、不执行）、每TU先前实际依赖证据哈希、观察的源/头路径标签及模式/字节/SHA。当前 closure_replayed:false、compiler_commands_executed:false、translated:false、business_accepted:false、workspace_created:false、authority_granted:false。即使重新核验成功，也只证明先前提供的观察记录与当前文件匹配，不是通用依赖闭包重放证明。

若无原始编译记录，请在明确知道可信源码、编译器、flags、头根及权限的原构建环境中独立保留真实编译记录和实际 -M 输出，不要根据源文件名猜 flags，或执行别人提供的命令/数据库。宏记录来自实际相同目标的预处理预定义，例如已知本机 GCC14 C11 LP64 signed-char 参数的 -dM -E -x c /dev/null。此 helper 不自动生成、获取、执行命令。普通旧 V178 单头相邻项目仍直接采用其现有 manifest 入口。

## 测试与事实边界

    python3 -I -S -B v24/bind-c-source-intake-research/test-intake.py /actual/new/parser-proof

复现脚本只建独立小合成来源、参数及依赖记录，验证解析与不可信输入拒绝，**没有实际 compiler replay**。包含精确重新核验、外部私有路径、未授权系统根、遍历、链接、硬链接、额外TU、重复、错误target、flags、plugin、@response、篡改和旧输出控制。

在实际自有 V95 三TU此前真正 GCC -M 记录上，helper 实际重复记录及核验：142唯一输入（6本地、136标准系统头）、670704源字节，规范记录逐字节一致。首次未指定 Linux UAPI x86 根时 E_PATH；仅固定显式标准 x86 UAPI 根加入后实际核验通过，未允许其他私有/外部路径。独立合成测试26次实际调用（3正、23拒绝），另两项真实发布函数竞态控制分别在硬链接前和后替换自己测试目录的父路径：两者均 E_OUTPUT_UNCONFIRMED，替换目录哨兵完全未触碰；前者未生成目标，后者在原捕获目录留下已发生的实际记录，绝不删掉或假称未发生。实际 V95 记录在安全发布修订后重新生成并核验，字节摘要与原结果一致。旧 V178 helper 在独立公开相邻源码小例中输出与原公开 manifest 逐字节一致。三TU原始源码与实际证据不改。

普通正式转换对真实 SQLite 工程的 E_PIN（相邻头 helper）、E_UNSUPPORTED（单TU头白名单）和 E_INPUT（多头旧schema）原事实保留。来源记录现在可以核对，不证明任意 C/SQLite host effects/动态符号/ABI 可转换，更不产生图或业务审批。后续在真实受限读取环境中才能单独重放合法依赖、检查真实可达静态符号，并继续原 foreign/effects/目标检查。本入口不执行重放、编译或翻译。 输出目录描述符防护针对父目录路径替换；应使用本人控制的外部新输出目录，不宣称能抵抗同目录中任意恶意并发修改。
