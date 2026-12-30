# 从公开源码安装 Bind 0.1：V103 具体浮点闭包原生入门

这个入口已实际从完整公开源码冷构建验证：Linux x86-64，40 个 C/C++ 编译单元本机新编译、两个真实核心重新链接，所有锁定对象比对通过；普通 Bind 源程序、独立 checked IR、原生 AMD64 ELF、独立执行及输出覆盖拒绝均实际通过。一次冷构建约4分21秒（本次验证机器）。这是一项 **V103 有限源码 starter**，不是所有 V103/V104 功能已可从源码完整安装的承诺。

## 1. 安装准备

完整下载本仓库源码，进入仓库根目录。需要 Linux x86-64、Python3、与原 V80 构建锁相同的 GCC/G++14、GNU binutils、make/patch 和系统 libz 开发库。使用原准确工具链和 hash 锁，不自动下载或授予外部访问权限；具备至少 256 MiB 可用磁盘空间。其他平台和工具链尚未独立核验。

~~~sh
python3 v24/verify-v103-source.py
python3 v24/install-closed-float-starter-v103.py v24 --verify-inputs-only
~~~

这两个命令只校验已发布源码和准确输入；不编译，不建用户工程。原 V80 纯标量入门入口不变。

## 2. 安装新环境

~~~sh
python3 v24/install-closed-float-starter-v103.py v24 "$HOME/bind-v103-closed-float"
~~~

安装器使用原公开 build-closed-float-runtime-v103.py、REBUILD-LOCK.json 重建历史 provider 源和两套准确核心，逐对象核验。随后构建最新 V103 CLI 的有限环境，实际验证示例源码、独立 IR、生成的 ELF 和独立运行结果；重复覆盖也必须拒绝，所有步骤通过才独占发布目标目录。原有目录不会被覆盖。首次失败请看具体错误，修正工具链或环境后使用新的安装目录。可选 `--proof-dir NEW_DIRECTORY` 仅在另一个新本地目录保留你自己实际构建的样例验证证据，默认不保留，永远不并入安装产品。

## 3. 运行自己的第一份具体浮点闭包示例

这里程序主体是 Bind 自有对象图。先复制可编辑的自有示例，然后检查、解释运行、原生编译：

~~~sh
B="$HOME/bind-v103-closed-float/bind-public-cli-release-v103-next/bind"
R="$HOME/bind-v103-closed-float"
C="$R/bind-v103-closed-float-native-candidate/bind-core"
S="$R/bind-v102-closed-float-interpreted-candidate/example"
H=e4957b437acb5ef2588e966bff4a199eaf9ca6dca7308f1b290062a60d44db36
mkdir "$HOME/my-calibration"
cd "$HOME/my-calibration"
cp "$S/canonical-source.json" main.bind.json
cp "$S/args.json" args.json
"$B" check --standard bind-0.1 --source main.bind.json --core "$C" --core-sha256 "$H"
"$B" run --standard bind-0.1 --source main.bind.json --core "$C" --core-sha256 "$H" --args-file args.json
"$B" compile --standard bind-0.1 --source main.bind.json --core "$C" --core-sha256 "$H" --target amd64 --emit executable --native-check-args-file args.json --output calibration.elf
./calibration.elf --args-file args.json
~~~

预期结构化结果为 Float64 2.0，确定的位串 `4000000000000000`，13 步、实际5个 native regions。`calibration.elf` 是由本机新生成的实际机器程序，并非调用解释器的包装脚本。应用程序输出及编译收据以 JSON 形式呈现。

## 4. 真实边界

- 支持已独立验证的具体、局部封闭、纯 Float32/64 闭包组合与其有界原生样例。不是任意泛型、嵌套捕获、宿主资源、异步、全部大型程序或一般工程编辑支持。
- 该有限源码 starter 必须显式指定该准确核心及其 SHA；无准确旧默认 checker 时会 `E_ENGINE` 拒绝，不退回别的实现。完整历史工具包和原 V80 纯标量源码入口各自保持原有能力及 pin。
- 真实样例检查与独立原生结果不构成用户的业务许可；没有创建/迁移已有 Store、DB、ProgramPin，未自动批准任何业务规则，也不声称证明所有可能输入。
- 当前仓库的其他最新实现可能包含更多功能；本次实际全冷源码构建证明仅限 **V103 此源码 starter**，不能替 V104 或完整最新版工具包作全量冷构建验证。
