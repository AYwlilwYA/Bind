# 当前安装库查找、准备和原业务项目（Bind 0.1）

历史 V61/V64 catalog 和工具保持原精确内容。新版本在同一公开 bind project library 入口增加受安装清单和显式精确 inventory 双重验证的15个后来实际包，加原已核 CSV 扩展共16个。没有扫描任意目录寻找相似版本，不采用最大版本号，不联网。库源必须在所选当前安装 manifest 中、精确相对路径/size/mode/raw SHA/canonical package SHA一致，并通过原 semantic package resolver 的直接依赖事实验证。安装元数据查询不能批准执行。已审核有宿主 import 的6包明确标 host，普通纯 prepare 不自动开启权限；原历史目录同名冲突拒绝，本地 archive 不能用不同内容覆盖既有精确坐标。

普通新项目 prepare 明确使用当前 Bind 0.1 已存在的纯 typed 标准实现（实际 V37 core，安装清单与预期 SHA 共同验证）。在 lock/check/run 全链使用这一把精确 core，检查实际独立 checked IR、source/lock/engine和值。不先试旧引擎再猜另一个，不新增语言规则/公开 profile。新 detached workflow 保存所选 core 和 checked IR identity，后续 run 遇到不同 app 或 lock 拒绝并应明确新建项目；detached metadata 不是业务批准或抗篡改的程序权威。旧 detached 项目没有新字段，保持原历史 CLI 执行路径；已批准 workspace 继续使用原 Project/ProgramPin/Gate，不迁移旧历史。

## 新手：用已经写好的普通程序

例如当前安装中的 Example.MonthlyReceiving@1 月度收货汇总（V106）。打开样例CSV，运行现有数据参数准备脚本。无需手动寻找或复制六个库，也不需要手抄JSON/hash。命令会从程序中声明的精确包坐标及依赖引用，按当前被验证的 catalog 自动暂存对应局部库并生成实际精确锁；不会把计算出的版本范围当作授权，也不选择未明确版本。

    bind project library find Bind.Decimal.Fixed@2
    python3 prepare_args.py examples/example-input.csv 2024 2 > input.args.json
    bind project library prepare --package receiving.json --entry run --directory my-receiving --args-file input.args.json
    bind project library run --directory my-receiving > receipt.json
    python3 extract_csv.py receipt.json > report.csv

目标目录必须不存在。输出实际 lock、check、detached-run receipt；未显式提供独立策略即 detached，不生成批准或 ProgramPin。若确需原业务工作区，先独立定义并 review 业务目标，再向 prepare 显式提交策略文件及其已确认 canonical SHA；由原标准 Project init/Gate 实测决定是否接受，不因为 package 通过检查而放宽。已有批准 Pin 使用 project library run/compile 原入口。

此次真实 V106 同一应用此前 V77 的两个错误：目录缺 Decimal@2；本地明确archive后旧默认 checker unknown activation break。现在 exact installed 6 package lock 与原冻结 lock 相同，实际同 checked IR、CSV/ticks；独立原25业务Gate/native通过，实际坏金额精度仍被原Gate拒。不是以复制现有项目、伪造成功回执或自动选择依赖解决。原 archive 的选定入口静态验证使用既有原archive规则，不隐式改其 checked-build core；此次普通 prepare 的实际新项目标准执行是明确独立的阶段。
