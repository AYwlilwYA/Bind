# current-flow LLVM 源码学习入口缺项：独立524文件研究修复

原公开 current-flow 的522文件源码投影，普通 source-local compile 在真实
已attested环境报 E_INPUT：缺 bind-native-scalar-next/src/abi64.py。
原失败保留，旧522源码、旧learning descriptor和正式安装未改。
原正式完整V186同公开5函数仓储 settlement fixture和真实attestation，
O0/O2已真实可编译。根因不是LLVM本身无效，而是公开源码投影缺少原
编译器实际锁定的 ABI 辅助源码。另一个原 signed LLVM 依赖也漏投影。

这不是正式统一入口升级，不是默认 bindlang 注册或安装。原 setup
的目录保护仍保留；不得伪造 learning descriptor、原批准或改写旧源树。

## 精确可复建独立源码

- 固定原522 aggregate: be34f2f07e225e22a5bac4aca766687506801201baeb949d7c54433092aa2ec3
- 固定独立524 aggregate: 965414b11a43cdea7e34d6a286266522f31d205530e197a5777696c503240970

两件必要自有源码已存在于固定公开提交
d82bd86eb7385ccc7fc840f7dc5143429f165123，新增11,469逻辑B：

| 独立新源路径 | 原真实固定 SHA256 |
| --- | --- |
| bind-native-scalar-next/src/abi64.py | fffb9c49c142ecba5aa7650dc68ea01f7fd50b3931f66d9385673527aa3a9d3a |
| bind-native-mixed-next/src/mixed_admission.py | 79cdfaad72f00de888b1988261c5e07437b34d3b2c6058a84f8cd70c8558c41b |

两份原正式文件与原Git blob逐字同。原522所有源、CLI和Builder无改动；
独立源码只有这两个新路径。原正式 accepted-project LLVM路由还要求
其他正式原源/Pin/独立检查，并不因此成为source-only可用能力。

本研究用真实、独立、用户明确选择的新源码目录，不进行学习工具
setup。取得已核验正常 current-flow 后，将完整精确522文件（保留原
权限模式）复制到独立外部新源码目录，绝不能覆盖原工具或原项目。
仅从上述固定Git提交读取两件字节，分别放在表中独立新源路径并保留
通常的644权限。若原投影/setup拒绝，不能绕开或改动其安全保护；
此处没有创建旧learning收据或任何接受记录的步骤。

使用只读 verifier：

    python3 -I -S -B /absolute/public-checkout/v24/bind-llvm-source-524-research/verify-llvm-source-524.py \
      --checkout /absolute/public-checkout \
      --base-source /absolute/current-flow/tool/source \
      --candidate-source /absolute/independent-new-source

实际 verifier 核对固定 Git 对象（blob和SHA）、原522、新524全部成员
及模式，检查根独立，不写文件；原根假冒独立候选会真实拒绝。
必须得到 source_only=true、toolset_registered=false、
official_install=false、setup_performed=false。

## 普通用户命令（独立源研究入口）

从真实已核验原本地 source build 获得真实 attestation 与SHA；
使用上述新源码树中 bind-public-cli-release-v169-next/bind 的绝对
路径（避免 Bash 的 bind 内建冲突），该 CLI SHA 保持
a680df673e565d88096972354b107337245e82ea9e074cb38e16d0b4f7d814d2。
不要把兼容源码附加到旧已验证工具。

使用公开 settlement_fixture.py 产生独立 schema1 小源和参考输入：

    python3 -B /absolute/public-checkout/v24/bind-llvm-checked-call-dag-research/settlement_fixture.py /absolute/new-owned-work-dir

使用同一原真实已验证attestation。在新工作目录输出新对象：

    "$NEW_SOURCE/bind-public-cli-release-v169-next/bind" project source-local compile \
      --source "$WORK/source.json" --attestation "$ACTUAL_ATTESTATION" \
      --attestation-sha256 "$ACTUAL_ATTESTATION_SHA" -O 2 \
      --target x86_64 -o "$WORK/new.o"

原对象编译会真实执行 Core check/translate、独立 check-ir、实际
LLVM19.1.7默认O级pass前后验证，以及对象/stack机器检查。独立对象
编译不自动接受工程、不自动运行程序、更不是正式安装。

## 实际有限范围

旧522正常compile真实E_INPUT，无产物。新独立524真实正常入口：
同一公开5函数settlement，编辑 nonnegative 的分支常量0→1；
原/编辑各O0/O2共4个真实对象，全部逐字同正式V186相应对象，真实
独立checkedIR/机器stack/所有manifest字段除单一raw objdump摘要
外一致。首次错误要求完整manifest相等的外层HOLD保留；实际对
现有两份对象重新执行原objdump，只归一准确自身路径header后整个
机器/符号反汇编文字逐字相同，不倒推先前已删除临时raw。

4份正式及4份524对象分别实际运行原独立数学/燃料参考矩阵，
每份18,835组ABI调用，合计150,680次实际调用，两组全状态、输出、
剩余fuel、失败输出哨兵与独立期望逐字同。错误载体也实际覆盖。
坏attestation E_PIN、已占输出E_OUTPUT在正式/新524入口错误
及rc1均等值，无新对象/旧输出不变。

第二个新增mixed_admission依赖也真实验证：两函数signed-i64
checked inc→main 的 schema4 路线实际 O0/O2 均成功，独立原
checkedIR、机器检查保留；每份781个极值、随机和燃料控制，
共1,562次真实ABI调用，输出、overflow、燃料及失败哨兵等值。

就模块增量而言，原O0六符号中五个机器区不变，仅 edited
closed_3 改变；O2经whole-module内联只余三个符号，其中两者不变，
closed_3改变。现有LLVM路径执行整模块优化，没有模块级增量缓存。
该观测提示可研究改动局部化，不证明任意程序能拼接先前旧机器区；
跨函数优化、relocation、独立完整验证和身份均必须纳入新缓存设计。
未改默认入口、未绕过任何原guard、未注册524为新工具。
