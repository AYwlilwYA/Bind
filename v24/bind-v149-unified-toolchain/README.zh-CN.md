# Bind 0.1 · V149 统一工具链源码与已核验范围

这是 V149 新独立选定实物的精确增量源码，不是源码 ZIP 安装器。以下为已经独立核对的本次实际测试；最终物理收据、11346 个选定文件（11352 个实物文件，1172 个目录不计根目录）以及十项真实导航均已独立核验；V149 尚未私下交付，已交付最新正式版为 V147。本说明不能代替原安装收据。使用者须取得真实核验安装；不公开机器二进制、不迁移项目权限。底层 Bind 0.1、原许可证和十四目标不变。

## 普通项目：不手填库目录或锁

纠正了此前普通无目录 catalogue 冷文本路径遗留的旧 helper SHA，以及未捕获的新目录描述组（Portable CSV/UTF8、JSON Patch、本次 Time.Duration）。原独立规则审阅、新鲜项目、真实 Gate 和 Pin 不变。真实三个 no-dir/no-lock plan 均无批准/Store，随后对独立合成规则显式接受：旧 Interval+Ordered Gate3，新 Duration+Offset+UTC Gate4，精确 GCC12.2 本机新 Duration/Offset/UTC Gate4；三个独立新 r1，每个实际普通代表运行与完整 Gate 对应结果相同。旧 overlap 585 步/峰5，新和本机 nanosecond-edge 2719 步/峰5（VM 步数不是耗时）。本机 attestation 仅该原本机核心，不等于正式原核或通用任意 GCC/平台。首次真实 plan 已成功，但测试器误把普通纯准入摘要当底层字段而 HOLD，改正核验格式后新鲜完整执行；历史 HOLD 未重分类。

取得真实核验 V149 后，先核验安装和当前入口，在 kit 外自己的新目录复制本次 [main.bind](../bind-v149-time-duration-catalog/examples/cold-text/main.bind) 和 [rules.bind](../bind-v149-time-duration-catalog/examples/cold-text/rules.bind)：

```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1
export KIT="/绝对路径/已核验V149"
export BIND="$KIT/bind-public-cli-release-v149-next/bind"
python3 "$KIT/verify-scoped-kit.py"
"$BIND" project doctor
"$BIND" project plan --text-source main.bind --rules-text rules.bind --review review.json
```

只有独立审核完整真实规则、确实接受后才使用实际输出的精确 review token / start_command；不是自动批准。新 Store 的实际 head_program/Pin 用于后续 run。示例返回分别解析时长和时间戳两个 Sum；不是完整期限运算。另见 [固定时长与保留期限](../bind-v149-time-duration-catalog/README.zh-CN.md)（原选件内作者候选说明保留）。当前实际普通目录103项，新增严格固定单位时长解析；本次真实选定根 parse 静态核验，完整期限预览原 Gate9 后一条代表普通运行。此前独立 parser 23 对 source/IR、期限 Gate9+9次普通运行是先前 V148 研究，不计成本次重跑。当前安装 guide 的启动示例仍含显式 --library-dir（可用替代路线）；实际 argparse 支持可省略，以上本轮两条普通及一条本机无目录 plan 已实测，不表示任意库或项目都支持。目录中的 Duration source_visibility 仍为较保守的 full-install-only 显示标签，不等于源码未被选定。无隐式时钟、配置删除、完整 ISO 8601 或权限。

## 显式有限五函数 LLVM 优化

同一真实 checked schema5 65条操作、4 个直接调用点及8个端口参数边的纯 i32/u64 闭合调用图，已实际接入当前 `compile -O0/-O1/-O2/-O3/-Os` 和显式 attested `project source-local compile`。两个入口各五个对象，共10，真实新链接原生结果 18,835×10=188,350；每个状态、值和剩余燃料等于先前独立预冻矩阵；新对象真实机器调用链栈证明分别612/120/104/104/104字节（此图非任意机器栈证明）。旧单函数 u8 O2 两入口各2,304条（4,608）仍字节与运行相同。两个已检查但不支持的 wrap 变体实际 E_TARGET_UNSUPPORTED，另错误本机 attestation 实际 E_PIN，不产生对象。旧不带优化选项的普通编译真实对象及 manifest 字节完全相同。主矩阵测试器曾因旧源码摘要字面错误而 HOLD，残余两项另行执行；残余真实结果正确但历史综合 guard 因现有临时文件引发两个安装目录时间戳变化而 HOLD，完整文件和其身份未变。独立物理核验记录该元数据变化，不恢复时间或把 HOLD 改成通过。

只限本次支持的 checked 标量操作、受限闭合无递归调用图以及确切 LLVM/core/attestation；不是任意多函数、外部 FFI、泛型/容器、全原生或通用速度领先。原研究的 [五函数 LLVM 与 GCC 有限同语义对比](../bind-llvm-checked-call-dag-research/README.zh-CN.md) 保留；其中 O2 此工作负载中位 36.713/73.219 ms，O3 GCC 略快，是此前特定主机实验而非本次安装再测。查当前 `compile --help` 和 `project guide --topic native`，具体准入由原检查执行。未指定 -O 原行为不变。

[源码映射](SOURCE-MAP.json) 仅列本次实际改变的24个自有源码/合成草案/作者说明，以及选中作者导航声明；不包含完整旧依赖物理包、原安装清单、权威数据库、批准、实际原始测试日志、第三方源码或生成机器码。旧历史 [V148](../bind-v148-json-patch-catalog/README.zh-CN.md) 与 [V147](../bind-v147-unified-toolchain/README.zh-CN.md) 明确分开，不称本次重跑旧 GUI/CSV/所有标准库。
