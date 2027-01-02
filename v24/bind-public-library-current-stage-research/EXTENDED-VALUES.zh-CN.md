# 常用值库：统计、日期、不可变 Map 和浮点位表示

这四个已有的精确公共库候选接入同一原公开库工具，不新增编译器、语法、profile 或已安装库：

- Bind.Stats.Integer@1：整数分桶、最近秩分位数。以万分比指定秩，不插值。
- Bind.Date@1：公历、ISO 周、明确假日的工作日，依赖 Bind.Time.UTC@1。
- Bind.Data.MapPatch@2：不可变 Map 的正反向差异、旧值校验及原子应用，最多1024项、128个变更，不写数据库。
- Bind.FloatBits@2：IEEE 754 位分类、整数/位转换、有界 Java 文本，不是完整的浮点数学库。

旧17行候选全部原样保留；新增四项均显式可选，不改变原默认选择。普通工程的 use、独立规则、原规划和完整锁仍负责约束，不自动接受。

在公开仓库根目录运行现有工具（无需建立工程）：

    export PYTHONDONTWRITEBYTECODE=1
    REPO="$(pwd -P)"
    DIR="$REPO/v24/bind-public-library-current-stage-research"
    MANIFEST="$DIR/catalog-extended-values.json"
    python3 -I -S -B "$DIR/public-libraries-current.py" --repo "$REPO" --manifest "$MANIFEST" --manifest-sha256 5e86e5513796fe2eea128ef417deee81453a2e51d5246972b7515f6b21eceedc find quantiles

原工具 prepare 子命令继续使用项目独立 source/rules 文件，显式选择需要的 --require-coordinate Bind.Stats.Integer@1。日期项目同时选择 Date@1 和 Time.UTC@1；MapPatch@2 及 FloatBits@2 不自动加载。已有17库清单与旧项目不变化；新21条清单共846270字节，继续使用原公共源校验器。

此扩展实际 find 六次验证；尚未针对新21条清单做独立双plan和建立Store。此前 Date 的独立双plan、Gate16来自不同的实际已验证路径。

## Unicode 的边界和真实可用入口

Bind.Unicode.Scalar@1 有 scan/count/slice/encode/decode，依赖原 Bind.Std@9。UTF-8字节、Unicode标量、用户看到的字素簇不同：é 是两个标量；👩‍💻 是三个标量。Unicode 标量与字节位置可双向映射，不提供字素簇分割或Unicode规范化，也不等于屏幕字符长度。公共候选原安全资源上限为每库512KiB，原 Std@9 是562313字节；未放宽上限，也没有把它伪装入21条候选。

直接使用原实际 CLI 和独立精确的公共 lock 可用。选择事先不存在的新目录，明确复制原公共源：

    mkdir "$HOME/BindUnicode-Library-New"
    U="$HOME/BindUnicode-Library-New"
    git -C "$REPO" show 401da1b00f09f21f789875e1c3caff0dc2ec19f9:v24/v15-standard-library/stdlib/Bind.Std@9.json > "$U/Bind.Std@9.json"
    git -C "$REPO" show 401da1b00f09f21f789875e1c3caff0dc2ec19f9:v24/bind-v102-unicode-scalar/library/Bind.Unicode.Scalar@1.json > "$U/Bind.Unicode.Scalar@1.json"
    git -C "$REPO" show 401da1b00f09f21f789875e1c3caff0dc2ec19f9:v24/bind-v102-unicode-scalar/scalar.lock.json > "$U/scalar.lock.json"

使用已实际构建的学习工具 BIND 和其原 Core 的绝对路径（避免 Bash bind 名冲突）；将 CORE 设置为实际本地 Core：

    "$BIND" run --package "$U/Bind.Unicode.Scalar@1.json" --package-entry scan --library-dir "$U" --library-lock "$U/scalar.lock.json" --core "$CORE" --core-sha256 "$(sha256sum "$CORE" | cut -d' ' -f1)" --args '{"text":"中é👩‍💻A"}'

原当前521实际执行统计5例（含三类明确错误）、FloatBits四次整数到binary64位转换、Unicode5例（含非法surrogate），共14次符合事前独立参考；effect0、原独立checked IR transport验证为真。没有另调独立IR执行，也没有创建Store或批准项目。这不是所有浮点/Unicode/统计行为的证明。

复验14项：同目录的 verify-value-libraries.py、cases.json、unicode-cases.json、empty.lock.json。工具只读真实公开库、精确锁和 Core；锁定本次实测的本地 Core SHA 5799c3…；只跑过521。其他Core可使用原正常工具测试，脚本不会冒充相同身份。

    python3 -I -S -B "$DIR/verify-value-libraries.py" --repo "$REPO" --bind "$BIND" --core "$CORE" --unicode-library "$U"
