# C11 窄研究增量：无符号字面量位移（不是通用 C）

已证单私有只读 byte-span / 0起始+1循环 / 实际边界支配条件保持。原 hosted_leaf.py 的精确 SHA 锁不变。原入口对自行编写的 shift_scan.c 真 GCC 编译后拒绝 arithmetic undefined-domain or unsupported operation outside bounded scan，未产生图。本候选不更改正式源/原适配器；精确三处内存源码锚点，唯一新语义是实际 GCC SSA unsigned scalar lshift_expr/rshift_expr：实际 operand/result unsigned 同型（字面量显式由原 lower 验证），count 必须是非负十进制字面量且小于实际整数位宽。动态/有符号位移不给许可。原 parser/lower、readonly guard、严格 21 依赖锁、原核心和独立 IR/check 全保留；不新增正式标准/profile/ABI/宿主权限。

实际 shift_scan 复合 (x << 37) ^ (x >> 2) 两个 uint64_t 位移。原 C 正常与 UBSan、不依旧图而真实转换的 Bind 源及独立 IR 四路线 322 组×4=1288，全部与独立预期 sum(x*137438953472 + x//4) mod 2**64 一致（高低字段不交叠），含空、每个256单byte值、64字节边界和随机长度。源/IR steps相同。实际 E_BOUNDS/E_TYPE 8条负例。动态count被新具体 bound guard拒绝；signed源被原有unsigned cast guard拒绝；count64由实际GCC警告拒绝。无图，未运行危险的C负例。

实际 original compiler AST sha095ff5265942163a5a848eb6e8c44e8d648981ad538af50447ca5ee6abb1f88d、SSA7a8acf11bc45d03536e4b0bed5afc7f70090a3cff8a94300420e9ff10658c1b6；21依赖均精确，actual 两步unsigned width64/count37,2、effect_mask0；standard0b738945fa816ff9ebd6c03ae803b3d77d09f78839ea73b4314c6e7c8cc65342、checked IR0726d9eadc5a5d3f461c044d59b95746afd13cdccf32e6c4ccd09c76badb2472、wire1ac8fda2ff87cf3c1ed6537c3f8d8580af81356e39fc62492e0496239e02b9f8。原正式 standard check GO 仍是标准预检，不是独立业务Gate接受，也未声称整个C语言。

## 复建
保持本目录 constant-shift 放于原 hosted-research 下，固定 V186 kit 与 GCC14/系统头。新外部目录不得位于源/kit内。以下命令等同于本次实际验证所用命令，不关闭任何门禁。

    export PYTHONDONTWRITEBYTECODE=1
    R="$(realpath hosted-research)"
    D="$R/constant-shift"
    KIT="/actual/exact-kit"
    T="$(mktemp -d /tmp/bind-shift-test.XXXXXX)"
    python3 -B "$R/hosted_leaf.py" "$KIT" "$D/shift_scan.c" shift_scan 64 "$T/old" # 预期拒绝
    python3 -B "$D/hosted_literal_shift.py" "$KIT" "$D/shift_scan.c" shift_scan 64 "$T/new"
    gcc-14 -std=c11 -m64 -fsigned-char -O1 -I"$D" "$D/probe_shift.c" -o "$T/gcc"
    gcc-14 -std=c11 -m64 -fsigned-char -O1 -fsanitize=undefined -fno-sanitize-recover=all -I"$D" "$D/probe_shift.c" -o "$T/ubsan"
    python3 -B "$D/test_shift.py" "$KIT" "$T/new" "$T"

负例分别将源中的 x << 37 换成 x << x 或 x << 64，以及将 uint64_t x 局部变量换 int64_t。各负例保存在自己独立外部输入文件夹，再运行候选，目标必须在该输入文件夹之外且不存在，实际拒绝后无输出；不要编译并执行这些 C 负例。保留失败 stdout/stderr/rc 及源原件。本次最初候选有原精确锚点空格不符的一次实现失败，原件保留；修正后才取得以上语义证据。此为公开源码研究候选，不发布实际图/IR/二进制/业务规则批准/私有证据。
