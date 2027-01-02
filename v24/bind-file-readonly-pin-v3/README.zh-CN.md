# 文件只读项目 v3 版本化学习入口（独立新Store实际通过）

旧v2要求根 bindlang 文件固定SHA。根分发表更新后，旧 wrapper 的真实前置 E_INPUT 拒绝了同一个已接受r2；并未开始r3或实际竞争恢复。不能偷偷替换旧launcher、改旧adapter、改descriptor、重绑旧Pin，或把只读查询当成有权执行旧图。

真实独立诊断：
- 历史固定Git 8670521aceeba9062811d7360cbf5ad2db5afe40 的根 bindlang SHA9fb0b486…58c62；当前根入口SHA17cede20…b4af。
- 历史固定Git与当前公开版本化具体学习验证器 v24/bind-current-learning/learn-current.py 字节精确相等 SHA e174be73974f736edb131cbb611145906be5880e3d9d35ec8a6a92d712700468。
- 直接执行这个原公开真实版本化 verifier 的 tool-info，返回合法原521、完整真实源聚合09323715…0345、原anchor e74da824…56b、原CLI0b8232…4cd、真旧attestation86ac1a…b2b。其内仍实际验证所有原公开Git anchors、原source inventory、97项builder输入、旧V180 descriptor和实际本地core证明。
- 对自己原v2合成r2作只读诊断，校验真实Pin对应snapshot摘要；18个已存engine pins与上述原已验证源的具体组件（file Core、原CLI、file-build receipt、原Policy/Project/CAS/PortID/lock/allocator组件和既有v2源码）均实际逐字节SHA相同。根launcher不在已存engine pins。旧Store字节未改，原v2 wrapper仍阻止执行；诊断没有替代原Project权限。

建议新独立v3：明确选择真实已经准备好的 versioned learner（不是猜可执行文件），固定实际公开 learn-current.py 原历史Git与严格SHA，读取原真实 descriptor，直接调用原完整 tool-info，核验原CLI/attestation/路径，再加载原FileEngine组件。新v3 engine pins额外绑定版本化resolver、具体verifier、真实learner descriptor和attestation；原精确file-core构建证明、固定四包锁、只读权限、独立Gate、原Project/Pin/CAS、原no-replace逻辑保持。未来根分发表更新没有理由使新独立v3旧图凭证失效；真正的语义组件或固定learner变化仍应真实拒绝。

新候选文件名 project-file-readonly.py（本提案为 project-file-readonly-v3.py），versioned_file_learner.py、small.lock.json。原 v2 的输入草案/独立规则仍可作为明确选择的新项目输入，不能复制旧Store或继承旧批准。新v3入口参数 --learning 指向真实现有学习环境，不再使用 --context/根分发表。例如新空目录的 plan（已实际验证此路径）：

    T="$REPO/v24/bind-file-readonly-pin-v3"
    OLD="$REPO/v24/bind-file-readonly-pin-v2"
    python3 -B "$T/project-file-readonly.py" --repo "$REPO" --learning "$LEARN"       --build-receipt "$RECEIPT" --build-receipt-sha256 "$(sha256sum "$RECEIPT" | cut -d' ' -f1)"       --directory "$DEMO" plan --text-source "$OLD/file-text-fields.bind"       --policy "$OLD/rules.json" --review "$REVIEW"

v3 固定只读权限/完整锁与Gate逻辑保留，新的 profile 和组件pins不接受旧v2 Store。旧v2恢复需要合法、完整的原固定 root launcher/dispatcher 及原真实旧学习上下文（不能以别名/假descriptor冒充或修改旧项目）。若历史环境无法恢复，应使用明确新项目、独立规则与真实重新验收；不得静默迁移已有Pin。

初次只读诊断完成原版本化 verifier 和18个真实旧r2 semantic pin 对照；后续实际新v3验证见下节。旧Store保持原样；后续真实post-CAS竞态验证见下节。

## 新v3实际验证（追加）

上述候选现已真实建独立的新v3合成项目（不是旧v2迁移）：使用仍为新版SHA17cede20…b4af的根分发表所在公开仓库，直接固定原521版本化verifier，真实plan、独立规则原Gate3接受r1。同一100字节现场输入按显式grant运行，原Source与独立checked IR结果和步数相等。对旧v2目录执行新v3只读head，真实返回E_STORE wrong file authority；旧v2数据库SHA原样。

v3的22个组件pins包括旧v2的17个相同底层组件、不同的新v3 adapter，以及新增resolver/verifier/真实descriptor/attestation四项。无旧入口重绑。实际原图稳定N446 64→32，preview成功（业务Gate在commit），真实commit Gate3通过，原CAS接受r2并原子no-replace+fsync发布pin2.json。新r2现场再次Gate3、原Source及独立IR同结果，真实完整读取100字节且无输出授权；旧r1 Pin真实 E_STALE；N446仍在，新值32；r2现场读操作没有改变数据库、原Pin、现Pin、独立规则、locator和库锁字节。

新独立v3的上述例程已经实际通过，但不意味着默认正式注册、任意文件权限、广泛结构编辑或旧v2可以恢复执行。后CAS真实竞争详见下节。

## 实际后CAS竞争与恢复（同一自造v3 r2→r3）

再次将稳定N446的首次读取块32改为16（读取至EOF、批准业务结果不变），原真实preview后执行原commit。独立进程以Linux inotify观察同目录临时Pin的实际写入事件（代码仅在原Project.commit完成后写入该Pin），随即使用O_CREAT|O_EXCL创建竞争目标 collision-r3.json，写入自己的哨兵。没有插入延迟、修改或注入核心/发布逻辑；没重试旧Pin。真实commit返回 E_PIN_PUBLICATION、committed=true、真实新HEAD为r3、目标未获发布、完整暂存Pin仍在；独立进程成功先占目标，哨兵未被覆盖。

显式恢复步骤：

    pf head
    pf recover-pin --next-pin recovered-r3.json
    pf run --pin recovered-r3.json --case long-cross-chunk --input long.input --grant stdlib-readonly

真实HEAD、错误回执里的committed_pin/actual_current_head、完整暂存Pin、恢复新Pin及现场回执全部相等；现场重新通过独立Gate3，原Source/独立checked IR相等，完整UTF8读取100字节，无输出权限，旧r2 pin真实E_STALE。N446仍为同一NodeID、新值16。恢复/只读现场后DB、旧Pins、规则、locator、锁、竞争哨兵及暂存Pin原字节均未改动。这个真实Linux竞态表明后CAS文件发布失败不等于数据库回滚，应明确查HEAD并选择新名字恢复凭证，不能重试旧版本或覆盖竞争者；不是任意进程崩溃、并发编辑或平台的完整证明。
