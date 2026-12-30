# 真实 C 结构化状态研究 addon（源码候选）

此次不再仅把 C 函数的返回码转换为 Bind。我们实际转换了原仓库一个
真实静态参数解析函数 params_decode，包含局部结构体数组索引、字段读写、
普通条件和循环、提前失败、同单元 le/utf8 调用。原编译器 GCC14 的
真实 AST/SSA 是转换输入，原规则及 Bind 0.1 核心未更改。

输入是明确受限的只读 byte 数据和已初始化状态：
- 输入记录 kind、present、size、data；nonnull 时声明长度与真实列表长度一致。
- 状态 n + 恰好 32 个 Cell；tag/u8、bits/u64、bytes/逻辑来源和偏移、
  size/u64。byte 来源仅为 null、同一有效只读输入或独立稳定 sentinel
  的可保留身份。没有把任意地址当作整数。原 C 调用者保证有效可读内存、
  已初始化、输入/输出不重叠，生命周期内不并发改写。
- 返回明确 status:i32 和 state:{n,values}，包含整个 32 个 Cell。
  失败前已经写入的 tag/bits/bytes/size 和未写字段也被保留。
  逻辑来源/偏移不是原 C 指针或 ABI。未访问字段与 padding 不声明映射。

真实已取得的研究结果：
- 原 GCC/UBSan C 127例，对照独立 Python 事前模型及 Bind source VM、
  独立 checked IR：127/127 完整状态相同。31 成功、96 返回失败值，含
  5 项在 bytes/size 写入之后 UTF8 校验失败。两条 Bind 执行步数逐项
  相同，总 3,459,004，最高 1,881,082，未超过原每例15m fuel。
  两个独立非法表示（状态仅31个单元、nonnull 声明长度错误）真实
  E_BOUNDS，未执行非法 C。125 原批处理，2 原单例因1MiB批输入上限。
- 实际 30 个 CFG 块、46 边、57 SSA 定义、21 字段读取、5 字段写入，
  一处明确局部 Cell 指针来源，真正 le×3/utf8 调用及只观察零值的
  固定 memcmp 四字节比对。原 C 对照未加载或调用 SQLite。
- 既有实证仅为选定精确源码和固定初始状态测试域，不是任意 C 程序、
  任意初始指针、任意输入长度/燃料、原生 ABI、完整 SQLite 或 Linux
  移植。未建立业务 Store/批准，未生成 Bind native 或反向 C 输出。

## 独立复现路径（已实际从全新精确依赖子集验证）

本目录仅拟提供自有源码和合成 fixture 生成器。没有原 C 源/头副本、
第三方系统头字节、历史 GCC raw dump、生成 Bind 图或 IR、可执行文件、
数据库或批准/私有实证。原项目源已由其权利人另行发布，本目录不重复
分发。使用者自己取得有权使用的确切源码，遵守原项目 MITNC-1.0
许可；不得混合其他许可内容。

以 PUBLIC 表示已独立取得的正确源码根，KIT 表示真实已验证的 V130
Linux x86_64 工具包；仅源码预览不包含所需原 V37 核心/独立工具。
DEPENDENCY-SCOPE.json 列出确切原路径与 SHA256，包括先前公开 V131
只读字节内层 helper；后者与已测试私有 helper 的共同函数文本逐字节相同，
只是公开版本移除了另一旧 CLI 入口。这里的 bootstrap 仅显式绑定该确切
原模块名，不改本次已测试 structured_ssa.py 和真实转换逻辑。

实际历史 GCC14 driver SHA a23ecab8…、cc1 02675980…，原确切系统头
锁在 V131 SYSTEM-HEADER-LOCK.json。先独立检查本机工具链及所有
系统头实际身份、原源和两头文件。不同系统、头或 GCC 版本不承诺可复现。
原研究当时确切 compiler raw dump 全文件哈希见依赖清单；不同路径、
编译器或工具环境导致字节变化时，新包装器将拒绝，不提供放宽或自写
parser 的 fallback。

在自己全新独立的工作目录（非仓库/安装目录）中，示例清洁编译命令：

    /usr/bin/x86_64-linux-gnu-gcc-14 -std=gnu11 -O0 -fno-builtin -ffreestanding \
      -I"$PUBLIC/v24/bind-v95-http-sqlite-snapshot/include" \
      -I"$PUBLIC/v24/core-source/include" \
      -S -fdump-tree-original-raw -fdump-tree-ssa-raw -MMD -MF source.d \
      "$PUBLIC/v24/bind-v95-http-sqlite-snapshot/src/sqlite_provider.c" -o provider.s

这个步骤仅产生本机真实 compiler dumps 和编译过程汇编，不执行或链接
SQLite。本次实际从独立全新目录、9 个精确公开依赖和8个本 addon 源文件构建，
事前核对133项系统头、GCC14/cc1和 specs。两个实际 GCC dump 全文件
SHA 与此前历史证据精确一致。全文件 dump 仍可能受工具链环境影响，
不声称任意机器或所有 GCC 版本成功。
若 sha256sum 两文件与依赖清单的 original_raw_dump_sha256、
original_ssa_dump_sha256 不同，应停下并独立重新验证，不伪造旧哈希
或使用第三方预制 dump。脚本检查哈希，不证明使用者实际怎样取得 dump。

使用原确切源码目录中的公开 addon 代码路径 ADDON；输出目录均为新路径。
请使用普通 python3，勿用 -O 优化关闭研究工具断言。

    python3 -I "$ADDON/reproduce_fixed_dumps.py" --public "$PUBLIC" \
      --raw "$PWD/provider.c.005t.original" --ssa "$PWD/provider.c.022t.ssa" \
      --output "$PWD/new-detached"

    python3 "$KIT/verify-scoped-kit.py"
    python3 -I "$ADDON/normalize_checked.py" --kit "$KIT" \
      --wire "$PWD/new-detached/graph/wire.json" --output "$PWD/new-checked"

二者均已从该独立全新精确依赖子集真实运行。实际布局、SSA分析投影、
wire、canonical、transport、proof、独立 IR 及三个检查回执共10项
逐字节与原实证一致。改动 raw dump 和已有输出目录两项实际拒绝。
这是精确依赖子集的实际复现，不是完整仓库或跨平台 clean-checkout
验证；包装脚本内部早期注释保留原测试前写法，源码字节不改。
第一步只生成 detached 名称兼容 wire 候选，第二步使用原真实
Bind 0.1 canonical PortID inverse、原实际 whole-source check、translate、
独立 check-ir，按既有研究图/IR exact SHA 比较。若遇权限、导入、路径、
工具链或哈希问题，明确拒绝，不覆盖旧目录。新目录可能部分形成，仅作
研究输出，不是原 V131 原子公用工具，也不是新的项目或批准。

合成独立期待可在另一新空目录运行：

    python3 "$ADDON/independent_state_oracle.py"

原 C 对照 harness 是 original_state_reference.c（自编，宏
PROVIDER_SOURCE 指向确切原源码，使用 GCC14/UBSan 和函数/数据 section GC
以保留仅选定静态闭包；不得链接/调用 SQLite host provider）。实际历史
对照无 SQLite/dlopen/dlsym/pthread 依赖。独立模型期待完整 127×32
状态，模型诊断字段仅是独立解释。这里不提供全矩阵 clean-source 运行包装器。本次新包装实际只复现
完整源图与独立 IR，先前真实127四路矩阵与本次包装验证明确分开，
未重新跑127例。
