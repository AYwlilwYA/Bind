# 当前公开学习工具：受影响关系与非相邻流程纠错收敛候选

**独立源码候选，非当前默认工具或正式安装。** 当前公开 learn-current.py 和 bindlang 仍严格核验原521源码学习路径；这里不修改旧descriptor、程序图/Pin、原核心或业务要求，不把新源工具认作正式 V186。未来若更新默认工具，应联合其他已验证能力一次公开更新其精确白名单。

合并基于真实 [当前公开学习入口](../bind-current-learning/README.zh-CN.md) 已验证的521源码，而非从旧 V183 再起分支。保留 [受影响关系查询](../bind-affected-v183-integration/README.zh-CN.md)、两处可读运行原校验、原 Studio 身份、现有相邻移动/原Gate/Pin/CAS；引入 [有界非相邻修复提案](../bind-v187-source-local-nonadjacent/README.zh-CN.md)，仍只读，不能由原相邻审查入口提交。

## 真实源码回归

- 522 源码、7 个精确新增/替换路径；8 类明确依赖边、156 静态可解析路径、117 原显式组件映射全部一致，无已替换旧 SHA 留在活动源码。未选择的正式目标/抽象摘要不被当成已验证能力。
- 实际4个合成新工程、32次原CLI：菱形调用查询、完整原3条Gate、真实运行、故意错误修改拒绝；七模块相邻调用原15条独立规则及审查后合成 r2、真实非空WAL只读观察MATCH、旧Pin及非空WAL新提案拒绝；两保险例各12条原Gate、独立完整源/IR的非相邻唯一候选、两解UNKNOWN、原安全短路不能跨越、原相邻review拒绝。
- 原有521路径的独立合成项目实际旧工具check成功；显式522只读check也成功，**不表示任意工程可原地迁移**，更不允许改写Pin或engine身份。旧项目正常使用原对应工具。
- 原公开 source-local Studio 的无WAL图/流程和新顶层严格 CLI guard 实际通过；原公开 V181 流程面板在r2非空WAL实际拒绝（CLI stdout额外真实WAL观察摘要，而原面板要求stdout和落盘报告完全相同）。保留这一失败，下面的独立补充候选为专门修复；不是把原面板算作通过。

## 源码投影方式

先按当前学习教程用真实原工具核验已有521学习根，而非任意旧源码树。下列绝对路径设为真实目录。新输出必须不存在，不在 Git checkout 或旧学习根中：

~~~sh
export PYTHONDONTWRITEBYTECODE=1
REPO=/path/to/public/Bind
OLD=/path/to/existing-verified-current-learning
NEW=/path/to/new-current-flow-source-only
ENTRY="$REPO/v24/bind-current-flow-merge"
python3 -I -S -B "$ENTRY/project-current-source.py" \
  --repo "$REPO" --base-learning "$OLD" --directory "$NEW"
~~~

它先实际调用原固定 learn-current.py tool-info 对旧521源码、Core与attestation重新检查，再验证每项新源码和公开锚点、复制到独立目录，重查两个源树及库。公开映射见 [SOURCE-MAP.json](SOURCE-MAP.json)。开发机先独立合并执行过实际522源树，后用公开投影脚本的 --directory 真正新建独立522源码树，再逐文件校验SHA/字节数/权限及独立物理文件，与前次实际受测522逐件完全相同。原真实当前学习核验器、完整原521库存、源依赖与公共库全部重新通过；没有复制旧项目或修改原目录。由这一真正新源码目录的绝对CLI，再实际新建两份小型独立项目、13个真实命令：菱形图原3条Gate、全量check、运行及实际图引导affected均通过；另一个紧邻调用保险项目原12条Gate全通过，经明确合成审查接受真实r2；正常40帧非空WAL只读MATCH，旧Pin拒绝。仍是独立源码预览，不是默认学习工具或正式安装。

新工具路径为 $NEW/source/bind-public-cli-release-v169-next/bind，库路径为 $NEW/work/libraries。仍使用原已核验的真实本机 attestation（未复制旧Core、数据库或Pin）。在新合成目录按既有教程真实 plan/start，读取独立规则后明确接受；旧项目仍以原路径操作，不强升级。

## 独立的非空 WAL 只读 Studio 补充

最小外围修复两个文件：[WAL-STUDIO-MAP.json](WAL-STUDIO-MAP.json) 固定原公开七个资源的来源和准确SHA、唯一允许的新CLI a680df67…和原WAL helper，source_local_studio.py 严格固定新面板哈希。唯一合法额外字段 current_readonly_wal_observation 必须字段与类型精确、其它报告内容完全一致、源CLI和原WAL guard精确匹配、当前Locator/Pin不变；只读物理文件完整性核验前后main/WAL/SHM摘要身份一致，完整帧checksum/salt/正常末提交帧验证。**不执行SQL、不重建/清除/写入/恢复WAL，不读取图作另一份权威，不增加任何提交路径。** 无WAL路径仍用原完整报告严格匹配。

已实际执行：

- 原未修正面板的非空WAL HTTP400有记录，不把它算通过。
- 新独立面板使用同一真实合成r2，完整82帧WAL、原CLI原Pin，13个实际HTTP（静态目录、独立目标MATCH与明确反向对照CONFLICT、无令牌/未确认或编辑权限拒绝），原程序与WAL不改，按原本机工作台SIGINT处理退出（-2，不声称新的退出API或浏览器渲染）。
- 真实旧Pin启动新面板，原CLI E_STALE，无法开始。另15个仅内存伪造字段、主/WAL摘要、帧/类型/Pin/错误CLI以及截断/checksum/salt对照全部拒绝，未伪造真实数据库/WAL。
- 新面板无WAL的9个图操作、13个独立流程只读HTTP再次实际通过。另在真正全新公开522源码投影创建的第二个独立保险合成r2（正常40个WAL帧）上，用轻量公开addon投影重新实际跑13个HTTP、三份实际WAL观察回执，MATCH、反向CONFLICT和拒绝控制均通过；原r2、主库/WAL与Pin不改变。顶层Studio独立原CLI校验真实启动及JSON session、正常退出另有验证；未宣称公开静态资源或浏览器渲染。

可选地装配独立的七个工作台源码资源（五个原公共文件+两个精确更新，实际轻量重新投影已通过），不替换默认学习工具提供的Studio：

~~~sh
ADDON=/path/to/new-readonly-wal-studio
python3 -I -S -B "$ENTRY/project-wal-studio.py" --repo "$REPO" --directory "$ADDON"
BIND="$NEW/source/bind-public-cli-release-v169-next/bind"
# 仅自己明确接受的新合成工程、真实当前Pin；SESSION必须不存在
LOC=/path/to/new-synthetic-project/locator.json
PIN=/path/to/actual-current.pin.json
SESSION=/path/to/new-studio-session
python3 -B "$ADDON/source_local_studio.py" --bind "$BIND" --locator "$LOC" \
  --local-pin "$PIN" --session-dir "$SESSION" --flow-observation-only --port 0
~~~

用原 [可视独立流程手册](../bind-v181-source-local-flow-studio/README.zh-CN.md) 在本机浏览器只读比较独立意图。在正常前台启动，结束用 Ctrl+C。本补充只允许对应经过实测的合并CLI身份呈报非空正常WAL，不能凭该补充运行任意CLI或获得写权限；未完整或不匹配状态仍拒绝。无需另造语言 profile、默认 launcher 或第三种持久学习descriptor，本页仅作为后续一次收敛更新的候选。
