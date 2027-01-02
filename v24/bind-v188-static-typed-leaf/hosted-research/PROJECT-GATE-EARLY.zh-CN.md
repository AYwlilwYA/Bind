# G11 续：真实 hosted 研究标准源 → 原正式项目 Gate → 持久保存运行

## 不绕开原项目接受门槛
上一阶段真实 hosted C11 窄入口输出的 tally standard.json SHA6d032b8c3de945705dfe80172c501eacd4306d06fff3b993727b38bf57e56bb0，checked IR 4bbda6dd989bd4b03617e7e3bee94144992f726c5cbb957c4bf7aba524cd45fb。本阶段没有改其任何源码/图，也没有用旧 Pin 或伪造 Gate。
- 独立规则 policy-tally.test.json 是新自编有限测试合同，8个明确期望（空、两段区间边界、全允许/全拒、重复、容量）。原 V186 CLI SHA8c11a275dcf11eaaeb93aabf6e61d23d53a8b77d8c2f37dc2ba6d1220d4ad01f。实际 project plan --source 原 standard.json --policy 独立policy：GO，approval_granted=false、workspace_created=false、仅标准预检。
- 在独立全新工作目录，显式使用实际 plan 返回的本次独立测试规则摘要，经原 project start 执行完整 Gate。真实8/8 cases expected/actual hash一致；实际持久 SQLite program.sqlite、pin.json、workspace.json 生成，initial_accepted_receipt、revision1。不是正式生产授权。
- 原 project run --pin 实际接受 Pin，8旧规则+5新业务输入=13实测精确。保存的 DB/Pin/workspace 读取前后 SHA 不变。直接标准 run --source 仍须已接受工作区和 Pin，不绕过该 E_SCOPE。
- 独立错误规则负例：lower-edge 正确23，故意期待24。实际 plan仍为只读预检GO（不会假报业务通过）；使用这份错误测试规则的真实摘要 start，原 Gate 实际 E_VALIDATOR: independent case value differs: lower-edge；head null、无 pin，存在16KiB未接受的半成品 DB。已按同精确错误policy再真实重现且保留原件、raw stdout/stderr/RC、plan、policy、目录清单及文件SHA。第一次负例在追加保留要求前记录结果后清自己的临时目录；最终复现实物未删。

## 独立第三源：早退与双分支，仍在证明过的窄域
新增 early.c（自编独立 C11 静态 prefix_score）目的是在遇255时立即停止，255及后缀不计；否则低于100的字节贡献1，大于等于100贡献字节值。无需改上一阶段 hosted_leaf.py/body proof 或正式 compiler。实际新源 compiled AST/SSA，仍严格一个0起始+1/真分支支配字节读/一loop、unsigned安全运算、无 call/store/escape、真实21依赖，actual standard check GO。
- 原 C/UBSan 391×2=782，Bind source/IR 391×2=782，精确值/steps一致；覆盖全部256单字节、marker在每个位置、随机长度及边界。独立 Python prefix-before-marker oracle。
- 实际 marker 后的 initialized=false suffix 两路不读取且成功；marker自身、marker前一项未初始化、超容量三类×2 E_BOUNDS。实际 C11 编译入口负例 if marker return p[i+1] 被 induction phi proof 拒，无输出；不运行原 C 未定义域。
- early standard.json SHA1665928c914542c57255d5174551823ba20b4238c5a6538e5fe765e162f7d2ac；IR94351153eaa18a629fbc9025c307d63008e5b76252a722ef351320115a54545b；wire82858888e86b399aedfe6c53804d32acd11883d686a7c6beae4847489c2325f9；receipt2d02a7d62f69b0ff74eb38513f9c7a880e3654e9f5a7b1d4c67944e3beb289ce。
- 新独立 policy-early.test.json 8明确规则，原 plan/start 8/8实际独立 Gate 接受、另一个独立新 revision1 DB/Pin；8规则+4新输入=12实际原 project run 精确。额外测试 marker后未初始化 suffix 不读，保存 DB/Pin/workspace 不变。两个正例项目非生产授权，不互相复用 Store 或 Pin。

## 复建与显式测试接受
先读该目录 README.zh-CN.md。上一阶段 tally 输出通过 replay-hosted.sh 重建；早退输出通过以下命令重建。两条只创建新外部目录，不改源/正式kit：

    bash hosted-research/replay-hosted.sh /path/to/exact-kit /path/to/NEW-tally-import
    bash hosted-research/replay-early.sh /path/to/exact-kit /path/to/NEW-early-import

普通 Bind 的独立业务规则仍应由使用者决定。下面只是刻意接受本目录的两套明确定义 synthetic test rules，要求显式 test-only 接受选项，不会批准真实业务项目、任意源码或已有 workspace：

    PYTHONDONTWRITEBYTECODE=1 python3 -B hosted-research/replay-project-test.py /path/to/exact-kit /path/to/NEW-tally-import/standard.json tally /path/to/NEW-tally-project --accept-synthetic-test-rules
    PYTHONDONTWRITEBYTECODE=1 python3 -B hosted-research/replay-project-test.py /path/to/exact-kit /path/to/NEW-early-import/standard.json early /path/to/NEW-early-project --accept-synthetic-test-rules

脚本只认上述精确的标准源码与规则 fixture 字节；原实际 plan 不签发批准，必须显式测试接受后使用返回的摘要，原 start 运行独立 Gate。其后实际 project run 读取真实新 Pin。错误规则负例另创建独立 negative-control 目录，保存 raw stdout/stderr/rc、故意错误独立规则和实际失败半成品，明确不删、不覆盖、不接受。真实保存下来的 test stores 不进入公开源码。
实际旧 formal C11 translate-language 注册仍 E_FOREIGN_DIALECT；本研究独立 hosted 导入器仍窄域，并未成为正式注册入口。真实项目接受证明标准源码普通路径已可用，不是任意 C/SQLite/Linux 已完成或成熟语言。

## 仅新增公开原创候选白名单
在上一份 README 的白名单基础上，独立评审后仅可增加本说明与下列原创源码/独立测试规则草案：
- early.c d1a8978f3184e040c0410fac958c96dbdacd0c142c0014b12f11cc77e44bb5eb
- probe_early.c 91297ed69d9c330ccc3054c7d881cd66e2527d39c8fc3f57c12503164f4c5a6b
- test_early.py fc90f80f24f8a5a4bbc24b6de87533cc171a17db249f28e2fb1ab8e3143a2e44
- replay-early.sh 60d038c03d70cbba00ee41824bf54f17d76c54025a356a873292a6e814ba919c
- replay-project-test.py 0f213cbeaba6ada720008b3557841ef12731b29247efc6faabd48738677da3fc
- policy-tally.test.json 6ff86b3c7f832cbdaf94efac015edc9b09cbcf4c35487f17f9f97f7c386396b6
- policy-early.test.json c7338dd1f9d9d0380b5f3cdf508bacdc95cc6f6fc6c2bb74b050a73a6d6c581f
不公开实际审批摘要/凭证、私有 Pin/DB、失败半成品、raw stdout/stderr/manifest、实验输出、原系统头（仍只有哈希锁）、私有生成图/IR、ELF、任何原工作区。保留失败原件，成功临时重复产物仅经实际可重现验证才清理。未推进正式注册、未改原source/core、未push。

### 最终完整独立复跑确认
上述最终版本 replay-early.sh 全流程新目录实际重跑：第三源 wire/IR/standard/receipt 四文件均逐字节一致，原C+UBSan 782、Bind source/IR 782、8早退控制（2成功+6拒绝）；unsafe p[i+1] 实际拒绝，其独立负例源码、raw stdout/stderr/rc、SHA manifest 在新外部输出 negative-input 目录保留。最终 replay-project-test.py 两模式真实复跑各原Gate8/8、实际保存项目均13次原 project run（早退在原12次基础上增加1个新输入），持久文件读后 hash 一致；故意错规则实际 E_VALIDATOR，半成品 DB、raw stdout/stderr/rc、目录 SHA 和独立错误 policy 全部保留在负例外部目录。两成功重复 test stores 及负例现仍本地，不公开、不销毁失败证据。
