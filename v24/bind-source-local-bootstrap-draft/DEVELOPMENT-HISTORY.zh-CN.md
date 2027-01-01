# Bind 源码学习入口（本机源码构建与首程序已实测）
**不是正式安装包，修正后已从已有精确公开 Git 对象库真实编译运行首程序；尚未在全新 GitHub 克隆重新验证。** 这是给实际第一次写程序准备的一条源码本地编译路径，不使用已安装的 GCC14 核心，不导入任何历史项目或业务批准，不生成正式安装清单。
 
## 准备一次
- Linux x86-64，Python 3.11+，Git，make，sh，patch，真实 GCC/G++（含标准头文件），zlib 开发文件与静态 libz；工具应事先正常安装。原本的 GCC12.2 路线是在 Debian13 上真实完成，不能推断全部机器。
- 在已得到授权的网络下，正常完整克隆公开 AYwlilwYA/Bind 仓库（例如 `git clone --no-checkout https://github.com/AYwlilwYA/Bind.git bind-public`）；这一步不由脚本执行，不需要 GitHub 私密令牌。仓库体积会随历史增长，不能承诺克隆大小。请用普通完整 Git 克隆，不要用 GitHub Download ZIP（它没有 Git 对象库）或 --filter=blob:none。先单独完成网络抓取，之后再做离线验证；脚本设置禁止 Git lazy fetch/网络协议。已在真正隔离的无外部网络命名空间中通过六项拒绝测试（见下文）：实际脚本使用 /usr/bin/git 2.47.3，执行环境中 PATH 的 Git 2.56.1 并非这次使用的子进程。尚未证明其他版本或所有 partial clone 情形。
- 本脚本和 BOOTSTRAP-SOURCES.json 必须来自修正版公开提交；不要使用旧 f0aa 未修正脚本。修正版脚本 SHA-256 90377c487126c86c3defff1525c6d4efc125b27f44d81d2b2d59584f9ddfe000，映射 6f6d0693249c8e24951baf4c5a862905098c9504d1ff884354820b09b54a96ec。脚本所在新提交与旧固定输入对象提交不同。脚本只读取本地 Git 对象库中的固定公开提交 4a58b4393edb5389a80e55bba69d3514a4eb4eb6 和 tree 7f4caeadd0e4c3b77777fa585e723119ba62e1c6，不读取当前 checkout 源文件、不自动联网。缺对象即停止。脚本中的 SHA 是映射的具体固定锚，不是签名或正式发行回执。
- 建议准备除了完整克隆之外至少 2 GiB 空间、4 GiB RAM；编译峰值尚未实测。原 97 个文件真实 GCC12 单线程编译曾用约84.3秒、最终本地核心目录3.6MiB（不是 GitHub-only 实验）。修正后原97源真实 GCC14.2 编译、兼容探针及首程序已成功；仅此宿主与已有精确公开对象库范围。
 
## 修正版已实测的本机源码入口
在该脚本所在目录：
 
    python3 bootstrap_bind.py --checkout ~/bind-public --directory ~/bind-learning --cc /usr/bin/gcc --cxx /usr/bin/g++
 
目录必须完全不存在，且不在源码仓库里。脚本选择给出的编译器实际目标路径。如原工具链检查不允许则停止，不隐式使用其他核心。使用 `--materialize-only` 可只创建、校验独立源码投影而不编译或建项目；这一步已真实成功并独立复核，但不是正式安装或成功运行证明。
 
脚本实际做：验证公共树与每个对象 → 新目录放置独立源文件 → 原真实 source guide（source_preview:true、installation_verified:false）→ 原 source-local builder 和独立兼容探针 → 新建自己的样例源与独立规则文件 → 原 plan → 先核对事前独立样例、真实 entry 与原规则 canonical SHA → 人工确认**完整**规则（输入 ACCEPT）后才调用原 start/Gate → 使用该次实际返回的新 Pin 调用原 run。未确认，保留草案，不建 Store。拒绝、超时、未确认回执或输出异常，保留明确的原 logs/新目录，绝不重试或覆盖。
 
自己的第一行程序在 work/main.bind：
 
    def main(message: text) -> text:
        return message
 
这里不是调用系统打印，而是纯函数把收到的文字作为结果交回。实际成功后显示经真正原返回回执核对过的 Hello, Bind!；核对当前 Pin、原 checked 源/IR/effect、两个原 Gate 样例及完整 text 类型、返回与 no-host。原 source check/run 回执中的 checked_ir_sha256 是 canonical checked IR 哈希，checked_ir_raw_sha256 字段必须存在但实际为 null（不是另行加载独立 IR 文件的 raw 哈希）；原独立 transport check 不代表脚本另执行一遍 IR，不会把它冒充独立 IR runtime 实验。work/rules.bind 则事先独立写了两个样例期待（Hello, Bind!、空串各自原样返回）；不是执行后抄答案，也不自动批准。work/args.bind 是可读输入。原本的真正业务规则须由使用者自己明确审查。原命令与原 Gate/CAS 仍然权威；此脚本不创建专门的批准层。后续本地文本编辑、规则、Pin、运行和双库路径沿实际 source-local 文档；此处只试 no-use 空库目录，不声称源码预览可用自动已安装目录。
 
## 投影边界
570 行、8,454,437 字节：463 当前 CLI Python/原入口/有限固定构建或 vendor 元数据与许可，10 个外部原通用模块/原 LICENSE/公开 C 库 catalogue，97 原构建源输入。全部为已公开历史 Git 对象，无需四个尚未公开的界面/历史文档。不复制历史研究例、实际 DB/WAL/SHM、Pin、locator、批准、证据、收据、正式 manifest、可执行 Go/C++ 核心或外部编译器。原 MITNC 及具体 vendor notice 保持原样。完整历史 V122 选择清单已明确不复制；也不声称它的正式 verifier 能认证这一裁剪版。原 source-local 的21个固定助手实际哈希全部在此投影；额外实际模块（connection_gate、bundle_store、authority）均有公开精确原字节。未证明全部动态依赖已闭合；任一真实缺件必须停止，另行审查补入公开通用源，不从私有安装补文件。
 
原567项六项拒绝和正向投影已独立复核；修正版570项真实本机编译及新合成项目实测另见下文。对安全范围：用户选择的可信本地克隆、Git/解释器、空且无符号链接的目标和合作式不并发更改的目录；不宣称抵御同账户攻击者或恶意被篡改的 Git 二进制。仍缺从全新 GitHub 克隆的独立重放，不把已有对象库实际构建当正式安装。

## 已实际验证：六项离线拒绝
真实 unprivileged 隔离网络命名空间只含 loopback，无外部路由，前后收发为零。实际脚本六次 --materialize-only 负向调用均按预期返回非零：

- 自己制作的微型 ZIP 导出目录（不是实际 GitHub 仓库 ZIP）：无 Git 对象库，E_SOURCE_NOT_CLONE，目标未创建。
- 真正空的本地 Git 仓库：缺固定提交，E_SOURCE_OBJECT_UNAVAILABLE，目标未创建。
- 三个分别已存在的目录、文件、符号链接目标：拒绝覆盖，原哨兵文件及身份不变。
- 真正不完整的本地 Git 对象库：仅有四个精确已公开的真实 commit/tree 对象，原 tree 路径查询成功，但第一个映射所需 blob 在原 Git 查询中确实缺失；E_SOURCE_OBJECT_UNAVAILABLE，目标未创建。不是完整克隆或伪造成功。

全部旧源码及所读取的四个原公共对象前后哈希一致；这些负向测试未运行原核心。

## 已实际验证：正向源码投影
一次真正隔离、无外部网络的 `--materialize-only` 调用成功（返回码 0），从已有的本地公开 Git 对象库中读取该固定提交全部映射所需对象；不需要访问当前 checkout 文件。原命令实际耗时 9.153 秒（仅投影，不含下载、真实编译或业务运行；独立前后对象校验另计）。完整读回 567 个普通文件、31 个目录（含投影根目录）、8,434,608 字节原始文件内容，所有路径、字节哈希、模式和链接数均精确一致；其中 97 项原核心源码输入与原清单逐项相同。原映射公共对象前后保持精确，网络命名空间仅 loopback、前后零收发。

以上是原567项版本仅投影的历史证明。

## 修正版实际本机源码构建与第一次运行
第一版真实 guide 缺 test_cli 拒绝；补入两个公开 Python 模块后真实 C 库目录检查仍拒绝。再加入原公开 reviewed_catalog.json，最终570项（其余567项完全不改）从已有公开 Git 对象库正确投影。GCC14.2（Debian 14.2.0-19）原97源实际构建，三个 source/独立IR 兼容探针 -12→-21、0→3、17→37，缺目标 E_LINK 实际拒绝。原 guide source_preview:true、installation_verified:false。新合成 Hello 工程独立两条规则明确接受后原 Gate2 通过，实际返回 Hello, Bind!。另一个明确的新合成 Interval+Ordered 两库工程，原 Gate3 创建与同一 Store Gate3 修改，稳定 N12 同型单一字面值修改；6次可读输入运行值精确金额0/8/10、区间长度0/10/5，旧 Pin E_STALE。两库使用显式本地库目录及实际锁，非自动已安装 catalogue。只验证此宿主及已有映射完整公开对象库，不是全新 GitHub clone、正式安装、用户业务批准或 CI；原 V145 工具物料范围不变。
 
未来可另行审核纯人工 CI 方案；本次预览不包含 CI 工作流，未安装、未触发。只允许将来独立审核且所有者明确授权指定不可变公开提交之后（不能依赖活动分支，CI 在执行前强制校验本草案脚本和源映射的两个精确 SHA-256），使用公开标准 Linux runner 检验真正冷源码投影/guide/build；不进行用户业务审批或自动运行 Gate，不上传任何 artifact/二进制，不部署、不用秘密、不改仓库、无自动 trigger。现行 GitHub 官方文档确认公开仓库标准 Ubuntu runner 免费，但实际执行仍需确认当前条件：
https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax
https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow
