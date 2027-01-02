# 已有项目怎么开 O0 / O2 优化？

## 1. 正式已接受项目（有真实 workspace 和当前 Pin）

在已核验正式工具包内选择其真实 Bind 可执行文件的绝对路径。Bash 自带
bind 键盘命令，所以不能直接打裸 bind。进入你现有的工程目录。如
最近提交产生了 pin2.json，使用它，不用旧的 pin.json。

    cd /absolute/my-existing-project
    "$BIND" project guide --feature native_compile --workspace "$PWD/workspace.json" --pin "$PWD/pin2.json"

这是只读查询，不编译、不批准。出现 native_compile 能力也不代表
任意优化均允许。当前正式 LLVM 优化的明确支持范围是普通、独立、纯
signed-i64 GraphMove checked-schema1 的 freestanding-object；不支持
其他形状时原工具拒绝。原始 native 路线与 LLVM 优化路线不可混称。

实际编译命令：

    "$BIND" project compile --pin "$PWD/pin2.json" --target freestanding-object -O2 --output "$PWD/app-O2.o"

输出必须是新文件（不能覆盖 .o 或 manifest）。将 -O2 改成 -O0 即可
编未优化的对应目标；-O1、-O3、-Os 也有原参数。O0适合对照，O2是正常
平衡选择，O3不保证更快，Os优先体积。省略 -O 仍走原已有后端。
正式编译原当前门禁、独立源/IR/机器检查必须通过才发布对象；不改变
已接受程序图，不创造新 Pin。.o 是机器对象，不是可以直接运行的独立应用；
调用入口和ABI、燃料/错误协议以实际导出清单为准。

想用更直观的 --opt O2？本文件旁边的 compile-route.py 是只读命令导航，
不是新编译器、不执行实际编译。它先请求原工具真实注册的命令声明及
当前已接受能力，确认明确GraphMove编辑配置，再生成待你审阅的原命令
与正确工作目录。原编译器依然是最终检查者。

    python3 -I -S -B /absolute/compile-route.py workspace \
      --bind "$BIND" --bind-sha256 "$VERIFIED_BIND_SHA" \
      --workspace "$PWD" --pin "$PWD/pin2.json" --opt O2 \
      --output "$PWD/app-O2.o"

VERIFIED_BIND_SHA 应来自你已经核验的真实工具；此导航不会代替正式
安装核验。返回 compilation_performed=false、authority_granted=false
是预期结果。读完其 command 后在 working_directory 自己执行，或直接
使用上面的实际原命令；本导航不自动覆盖文件、不运行编译、不接受项目。

## 2. 只有公开源码/已attested本地源码（未正式注册）

已有独立524文件源码可按上一页说明获取和只读核对：
[LLVM源码投影修复](../bind-llvm-source-524-research/README.zh-CN.md)。

源预览能够展示原命令帮助，并不等于已正式安装或获得旧workspace权限。
已有 source-local workspace 的图与Pin仍属于它当前原授权；不得把原
图转写为独立源码去绕过其规则，不能用这里的 detached 入口冒充已接受
产品编译。若当前只有source-local工程，可继续原 project source-local
run 等支持操作；其已接受工程直接选正式LLVM -O并未在这里授予。
真实正式workspace需要其原匹配工具和原当前Pin。

对于自己明确独立的普通原 schema1 源及真实已核验本地 attestation，
原 detached LLVM 路线支持：

    "$SOURCE_BIND" project source-local compile --source "$SOURCE" \
      --attestation "$ATTESTATION" --attestation-sha256 "$ATTESTATION_SHA" \
      -O2 --target x86_64 -o "$WORK/app-O2.o"

同样可以用只读命令计划：

    python3 -I -S -B /absolute/compile-route.py detached \
      --bind "$SOURCE_BIND" --bind-sha256 "$VERIFIED_SOURCE_CLI_SHA" \
      --source "$SOURCE" --attestation "$ATTESTATION" \
      --attestation-sha256 "$ATTESTATION_SHA" --opt O2 \
      --output "$WORK/app-O2.o"

这只产生 detached source-only 计划；不注册工具、不授予原项目权限、
不声明正式安装。真实生成由原正当 source-local compile 自己执行完整
check/translate、独立 check-ir 和 LLVM/机器检查。不能提供假的
attestation或直接改用旧工程的数据库/Pin。原已有 output 必须保留。

## 实际核对范围

- 在正式V186原工具的真实guide、原当前既有r2 workspace精确native_compile
  card中，确认原命令确实有五档 -O，但原card只说需要明确请求和原Gate。
  该既有仓储采用非GraphMove配置，所以本导航实际返回 E_SCOPE，
  没有声称它支持这个特定LLVM入口。
- 独立524源码的真实guide显示同一原 -O 语法，但明确 source_preview；
  查询已有正式workspace的实际原guide拒绝 E_INSTALL。本导航同样拒绝。
- 用已验证524的真实CLI和真实attestation，两个 detached O0/O2 计划实测
  都生成正确原 argv；已有输出实测 E_OUTPUT，无新产物、不改旧文件。
  之前真实独立524已有O0/O2对象与原正式对象完整内容一致及原生矩阵
  验证，本次仅查询入口，不重复大规模机器执行。
- 既有正式V159历史实际正证重新读回：O0/O2两个完整ELF对象的原SHA、
  精确r2 Pin、原3条独立业务规则完整native收据均吻合真实原证明。
  O0机器段1708B，O2机器段517B，只代表该实际算例。当前任务没有重建
  V159安装或在正式workspace新编译，不把旧记录冒充新的当前验收。
- 首个核验历史收据的外层程序误把实际三项收据列表当作布尔True，已
  保留其失败；按原真实列表格式重新独立核对原三条期望值、实际机器
  状态/输出/燃料及两档完整行相同。没有擦除失败或修改旧项目。

本页是用户端入口说明；编译器实现细节、研究证据、安装收据不应当塞进
普通入门步骤。没有修改默认 bindlang 或正式注册源预览。
