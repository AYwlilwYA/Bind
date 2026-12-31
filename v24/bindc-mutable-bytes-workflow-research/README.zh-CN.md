# 普通 C 可变字节函数：独立 bindc 静态 SDK 示例

把一个普通 C 函数 size_t own_compact_ascii_line(uint8_t *bytes, size_t n) 作为 Bind 库调用。它去掉开头/末尾的 ASCII 空格或 Tab，将中间连续的空格/Tab 折成一个空格；其他字节（含 NUL、UTF-8 字节）不改。provider.bindc 明确函数、参数名和 4096 字节容量，normalize.bind 返回原大小、新大小和完整新值。

这不是借用 Bind 内存或任意指针 FFI：原 HostRegistry 检查每个 byte 值及长度，适配器复核输入种类和长度，复制入自身有界可变缓冲区，C 返回有效新长度，只交出该前缀的新 Bind 值；原输入不变。C 作者仍应保证不逃逸、不越界、不产生未声明效果；可信静态 SDK 不是未知 C 代码的沙箱。保留原 bind-c-v1 和 HostRegistry 外部效果，未授予 provider 权限不能调用。原标量研究入口不变；本例不是 V147/V148 安装内通用动态加载功能。

## 如何尝试

需要已通过可信来源核验的完整 V147 Linux x86-64 工具包、精确 GCC14/SDK 依赖（代码及 SHA 列表会检查）；不适用于 V148 或随意拼凑的目录。本仓库不提供完整执行包。KIT、EX 设为你自己的真实工具包与本示例的绝对路径。先执行真实工具包核验与 doctor，确认当前实际 V147 发行身份。下面得到的本地清单/收据 SHA 仅绑定已经核验的安装，不是从任意文件自签批准。遇到任何失败停止，不改原库或文件绕过检查。

    set -eu
    export PYTHONDONTWRITEBYTECODE=1
    python3 "$KIT/verify-scoped-kit.py"
    "$KIT/bind-public-cli-release-v147-next/bind" project doctor
    SCOPE=$(sha256sum "$KIT/SCOPED-MANIFEST.json" | cut -d' ' -f1)
    RECEIPT=$(sha256sum "$KIT/SCOPED-RECEIPT.json" | cut -d' ' -f1)
    WORK=$(mktemp -d)
    python3 -I -S -B "$EX/bindc.py" prepare \
      --kit "$KIT" --local-scope-sha256 "$SCOPE" --local-receipt-sha256 "$RECEIPT" \
      --provider "$EX/provider.bindc" --header "$EX/scalars.h" --source "$EX/scalars.c" \
      --application "$EX/normalize.bind" --package Example.CByteNormalize --version 1 \
      --entry normalize --output "$WORK/review"

先检查 review.json、原 C、生成的 adapter、原库锁和真实 checked IR，确认外部操作只有自己明确允许的 compact_line。prepare 没有编译或执行 provider，也不授予权限。只有你独立审核并确实选择这份合成试验后，才把审核输出的准确 review_sha256 设为 REVIEW（不是自动批准）。

    python3 -I -S -B "$EX/bindc_sdk.py" build \
      --kit "$KIT" --local-scope-sha256 "$SCOPE" --local-receipt-sha256 "$RECEIPT" \
      --review "$WORK/review" --approved-review-sha256 "$REVIEW" --output "$WORK/build"

build 使用原 SDK、校验普通 C 函数签名及符号闭包，不运行 provider；审核精确 build.json 后，手动设定 BUILD 为其实际 build_sha256。仅明确接受本次合成输入和操作时选一次执行路线，不自动重试或重复有外部效果的运行。

    printf '%s' '{"raw_bytes":[32,65,9,66,32]}' > "$WORK/args.json"
    python3 -I -S -B "$EX/bindc_sdk.py" run \
      --kit "$KIT" --local-scope-sha256 "$SCOPE" --local-receipt-sha256 "$RECEIPT" \
      --build "$WORK/build" --approved-review-sha256 "$REVIEW" --approved-build-sha256 "$BUILD" \
      --route source --grant compact_line --args "$WORK/args.json" --output "$WORK/run"

预期返回 {"original_size":5,"cleaned_size":3,"cleaned":[65,32,66]}，实际运行回执另含原外部效果与调用信息。独立合成检查可另外选择 --route ir 和新的输出目录；真实有副作用业务不要重复。不要把示例授权当成自己的业务许可。

## 实测与限制

在精确 V147 上，固定身份版本的同一描述、源码和静态 SDK 真实检查/构建/运行：18 个不同有效案例实际 source+独立 IR 各一次，共36，完整返回值与独立预冻模型相等；3个超界案例各两次实际原 HostRegistry 拒绝 E_FFI_BOUNDS（负值、256、4097长度），原范围检查先于适配器调用。普通 C reference 与适配器正常/UBSan 各18例，实际全值及哨兵检查通过，适配器另有各5项拒绝。当前公开可移植本地身份参数版实际 prepare 通过，生成审阅和15个选定文件与原实测完全相同；未重新执行该参数版完整 build/run 矩阵。仅源码、合成生成脚本、原 SDK 和工具 SHA 列表，不提供生成二进制、任何私有收据、真实工程或授权。fixture.py 在独立新目录中的副本上可生成18个独立期望及3个错误案例；reference_fixture.py 生成普通 C 测试运输数据。边界内有限实测，不代表任意 C 指针、Unicode 规范化、内核/其他平台或通用安全证明。
