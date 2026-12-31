# Bind 与普通 C：现有 bind-c-v1 静态兼容 SDK 例子

给已有 C 库写一个窄的、显式类型的接口描述，再用 Bind 正常的 import/call 调用它。这例使用 C11 的普通 int64_t 与 _Bool，不发明新的 Bind 语言语义。C函数签名和 ABI 与 BindCManifest 的内部传输分开，不把内部 carrier 当作普通 C ABI。生成的 C adapter 由实际 C11 编译器检查 _Generic(&symbol, exact function pointer type)。每个参数由稳定名字对应普通 C 实际参数位置；原 HostRegistry 独立检查包、版本、operation、稳定名字和类型。普通 C 返回后才写内部结果。调用依然是原 checked foreign_call、有外部 effect，而非伪装成纯 Bind 函数。

本例的两个真实普通 C 函数：

    int64_t own_select_value(int64_t when_true, _Bool choose, int64_t when_false);
    _Bool own_signed_lt(int64_t left, int64_t right);

descriptor.json 明确真实 provider/source/header SHA、C 类型、物理有序参数、返回和外部 effect；generate.py 产生绑定到这些普通符号的 adapter C 源和原 imports 声明。支持本研究边界内精确 i64 / bool、有界静态 operation，拒绝 u64、任意指针、动态符号、未知类型与错误字段。不把 C 源的可信来源或无副作用自动推断出来：这里的具体自有 C 源已独立审阅。生成器仅作可信本地输入的有界源码工具，不是任意不可信文件/编译器安全沙箱。

## 实际独立复核

原现有 V37 真实 check、translate、independent check-ir 成功。schema1 的两处真实 foreign_call（PC3、7），外部 effect_mask=64、may_pause=true；checked IR SHA256 为 0e97114bdcb1587fc0607baf7c55890ba8cd158bc95b62f2e8dc2e4de7fe7279。原封存 CLI 未授权执行 source、独立 IR 各一次真实 rc1 E_FFI_DENIED，0 ticks，未自动授予权限。

在单独可信宿主中，原 SDK 的11个 C++ 组件及原 c_provider.c 保持源码不变，实际重新编译链接；显式通过原 HostRegistry::grant 仅授予此自有合成研究 provider 的 select_value、signed_lt。在真实原 VM 中，两条外部调用依序暂停，原 execute_foreign 按已授 manifest 解析实际普通 C 函数。实际源 VM 162例、独立 checked IR VM 162例、单独编译的普通 C reference 162例，全部完整 i64/bool 值与冻结独立数学模型一致。两条 VM 路径每例11步、峰1帧，观察到的实际依次调用 select_value、signed_lt。普通 C reference 实际调用同一 C 函数，独立数学模型不调用这些 C 函数，是另外冻结的期望。

另8个实际受控拒绝：空 registry 的 source/IR，两者均拒绝；只授权第一 operation 拒绝；错误返回类型拒绝；adapter 无效 bool、错误 arity、结果 kind、输入 kind 四类均拒绝且输出数字哨兵不变。原封存 CLI 两个未授权拒绝在这8个之外。实际 adapter 对普通 C symbol 的两条 PLT32 relocation 及原 C provider 无 undefined symbol 均已检查。无自动 host grant、用户业务批准或项目数据。不是完整 C/ABI/指针、全 u64、任意动态库、原封存 CLI 新 provider 动态加载或直接机器 native 全程序的声明。

## 复现需要什么

本源码附加示例以已有精确原 V37 core 可执行文件为静态对照（Linux x86-64，SHA256 72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8）。当前 GitHub 源码目录 v24/core-source 提供原 SDK；历史公开 commit 7f4ea45be2d64513a74ab4ad91e7726124d2a5d4 的 src/include 全部72个原文件由本研究逐项核对与实际使用的 V130 source-build-inputs SDK 相同。当前在线仓库的 ffi.hpp、bind_c_abi.h、ffi.cpp、frontend.cpp、vm.cpp、selfhost_ir.cpp、Makefile 的 Git blob 标识也实际核对一致。以 ORIGINAL-SDK.sha256 对自己的 SDK 原目录逐项核验；也可使用已有精确 V145 套件中的 bind-v130-source-build-inputs/core-source。不要用其他版本凑结果。完整公共树冷构建或不同编译器未由本研究实测。实际使用 GCC/G++14.2、Python3.13、Linux SysV AMD64。

以下是原实际命令的便携编排，尚未另做一次全公共树冷构建。请使用空目录，不在 repo 原件或封存 kit 内生成文件。设置 SDK 为自己核验的原 SDK 绝对路径，CORE 为已有精确原 V37 可执行文件，EXAMPLE 为本例源码绝对路径。在新的 Bash 工作目录执行：

    set -eu
    export PYTHONDONTWRITEBYTECODE=1
    test "$(sha256sum "$CORE" | cut -d' ' -f1)" = 72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8
    (cd "$SDK"; sha256sum -c "$EXAMPLE/ORIGINAL-SDK.sha256")
    cp "$EXAMPLE"/{scalars.h,scalars.c,descriptor.json,generate.py,fixture.py,reference.c,runner.cpp} .
    python3 -I -S -B fixture.py
    python3 -I -S -B generate.py --descriptor descriptor.json --expected 60ff7dc5b25457fc79745db963874c321782b27792e657ca7e25582e207aa029 --header scalars.h --source scalars.c --output generated
    cmp generated/imports.json expected-imports.json
    test "$(sha256sum source.json | cut -d' ' -f1)" = 3ca7a5390415381dd7748899ab169a7967a404e7a5408f1b91da9167b325bbdd
    test "$(sha256sum cases.json | cut -d' ' -f1)" = 481a7004eb32e36e624b67dd544293c3430a31bb61d3a46d6e7731cde9de7241
    "$CORE" check source.json --expect-source-sha 3ca7a5390415381dd7748899ab169a7967a404e7a5408f1b91da9167b325bbdd --revision 1 > check.json
    "$CORE" translate source.json --expect-source-sha 3ca7a5390415381dd7748899ab169a7967a404e7a5408f1b91da9167b325bbdd > translate.json
    python3 -I -S -B -c 'import json,hashlib; t=json.load(open("translate.json")); assert t["ok"] is True; raw=json.dumps(t["ir"],sort_keys=True,separators=(",",":")).encode(); assert hashlib.sha256(raw).hexdigest()==t["checked_ir_sha256"]=="0e97114bdcb1587fc0607baf7c55890ba8cd158bc95b62f2e8dc2e4de7fe7279"; open("checked-ir.json","xb").write(raw)'
    "$CORE" check-ir checked-ir.json --expect-ir-sha 0e97114bdcb1587fc0607baf7c55890ba8cd158bc95b62f2e8dc2e4de7fe7279 --revision 1 > check-ir.json
    python3 -I -S -B -c 'import json; a=json.load(open("check.json")); b=json.load(open("check-ir.json")); assert a["ok"] is b["ok"] is True and a["effect_mask"]==b["effect_mask"]==64 and a["may_pause"] is b["may_pause"] is True and b["independent_transport_verified"] is True'

接着以真实原 CLI 检查默认拒绝。以下两次均应退出1、E_FFI_DENIED；如果成功或出现别的错误，停止：

    python3 -I -S -B -c 'import json; a=json.load(open("cases.json"))[0]["args"]; open("denied-args.json","x").write(json.dumps(a,sort_keys=True,separators=(",",":")))'
    rc=0; "$CORE" run source.json --expect-source-sha 3ca7a5390415381dd7748899ab169a7967a404e7a5408f1b91da9167b325bbdd --args-file denied-args.json --mode interpreted --budget 15000000 --max-frames 120 > denied-source.json || rc=$?
    test "$rc" = 1
    rc=0; "$CORE" run-ir checked-ir.json --expect-ir-sha 0e97114bdcb1587fc0607baf7c55890ba8cd158bc95b62f2e8dc2e4de7fe7279 --revision 1 --args-file denied-args.json --mode interpreted --budget 15000000 --max-frames 120 > denied-ir.json || rc=$?
    test "$rc" = 1
    python3 -I -S -B -c 'import json; a=json.load(open("denied-source.json")); b=json.load(open("denied-ir.json")); assert a["ok"] is b["ok"] is False and a["code"]==b["code"]=="E_FFI_DENIED"'

以下仅在用户明确同意本例自有合成研究 provider 后，才在新的独立宿主执行（不修改原 core/已接受工程/原 CLI）：

    mkdir build
    for f in frontend selfhost_ir load_v5 emit_v5 vm ffi heap value_ops json digest linker; do
      g++-14 -std=c++20 -O1 -g0 -Wall -Wextra -Werror -I"$SDK/include" -I"$SDK/src" -c "$SDK/src/$f.cpp" -o "build/$f.o"
    done
    gcc-14 -std=c11 -O2 -Wall -Wextra -Werror -I"$SDK/include" -I"$SDK/src" -c "$SDK/src/c_provider.c" -o build/c_provider.o
    gcc-14 -std=c11 -O2 -Wall -Wextra -Werror -I"$SDK/include" -I. -c scalars.c -o build/scalars.o
    gcc-14 -std=c11 -O2 -Wall -Wextra -Werror -I"$SDK/include" -I. -c generated/adapter.c -o build/adapter.o
    gcc-14 -std=c11 -O2 -Wall -Wextra -Werror -I"$SDK/include" -I. -c reference.c -o build/reference.o
    g++-14 -std=c++20 -O1 -g0 -Wall -Wextra -Werror -I"$SDK/include" -I"$SDK/src" -c runner.cpp -o build/runner.o
    g++-14 -pthread -Wl,-z,noexecstack -Wl,--no-undefined -Wl,-Map,runner.map -o runner build/*.o
    nm -P build/scalars.o
    objdump -dr build/adapter.o
    ./runner source.json checked-ir.json 0e97114bdcb1587fc0607baf7c55890ba8cd158bc95b62f2e8dc2e4de7fe7279 cases.json > actual.jsonl
    test "$(wc -l < actual.jsonl)" = 163
    test "$(sha256sum actual.jsonl | cut -d' ' -f1)" = d76352ef2fa8f66ef7445063005d0f19ae6039467ef96a9926b1ce0056ad0db3

宿主 runner.cpp 本例固定只授予两个 exact operations，所有导入都先经 original require_import；同时运行空/部分/错误授权等拒绝控制，真实观察 ForeignCall。原 c_provider.c 仅满足 SDK 内置 manifest 链接符号，没有授予它的任何 operation；不引入 SQLite/JVM/外部服务。源代码、生成器、合成 fixture、宿主示例可阅读；实际生成 adapter、IR、机器对象、运行结果不随本例发布。正式把任意用户 C 库纳入现有普通项目工作流，仍需明确 provider 安装/审查/授权、版本锁、权限回执及独立验证策略；本例只提供实际受限 SDK 集成，不是自动授权功能。
