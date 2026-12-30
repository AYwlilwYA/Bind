# Bind 0.1：库存与订单的三个版本（源码增量）

这次要解决的是开发中的真实问题：业务规则改变以后，为什么不能直接改代码、跳过原先的检验？

这里有一个独立合成的库存规划应用。输入是昨日库存、今日库存和待处理订单三张 CSV；它不是库存系统本身，不扣真实库存、不发货、不访问数据库或文件宿主。程序只计算完整的类型化计划。外部调用者自行选择明确的输入文件，搬运其原始字节；这不等于 Bind 获得文件读写授权。

## 1. 示例里做了什么

- 校验每张表的必填字段、整数范围和数据行数；拒绝重复库存键、重复订单号及无对应库存的订单。
- 按仓库与商品的精确复合键对齐两天库存，保留原行号和原顺序。
- 明确按订单 CSV 行序优先预留，用当前库存与每单上限共同限制数量，计算未满足数量和补货建议。
- 输出逐订单、逐库存项以及汇总。输入坏时返回整体错误，不给部分可用计划。

源码分为 parse、keys、align、allocate、report、main 六个真实模块、12 个本地定义。使用现有 CSV.Contract、CSV.Header、KeyIntegrity、Alignment 和 Std9 五个锁定库；没有增加语言底层原语、核心或用户可选择的语言版本。

example/author_graph.py 是可读的确定性作者构图脚本；example/Example.InventoryOrderPlanning@1.json 是它生成的普通图源码。前者不参与运行、不解释 Bind、不生成业务答案。example/reference.py 是事先独立编写的 Python CSV + SQLite 窗口函数/关联/汇总参考，给出完整预期而非从 Bind 反推。源文件内的库存样例全部为自制合成数据，参考端 SQLite 仅在内存中运行，不能把这当成 Bind SQLite 宿主事务支持。

说明中的复现命令依据真实工具入口和已验证步骤整理；这份公开源码目录本身未再次执行安装/创建工程。当前短文本冷启动尚不能完整写出这个多模块、嵌套封闭 Sum 的 match 程序，因此这里诚实使用作者构图脚本，而不是称作从纯短文本创建全部六模块。进入普通已接受工作区后，现有文本视图可对应用自己的单个同类型常量进行小步预览。依然不声称任意文本结构可逆编辑。

## 2. 从零运行原普通图（已有 V136 完整安装包）

本目录只有源码增量，不是安装包。不要覆盖已安装工具、原 manifest、旧工作区，或用本目录假冒安装。请先用原完整安装包的校验器核对其精确版本（依赖路径与 SHA 在 SOURCE-ORIGIN.json、example/DEPENDENCIES.json）。受限旧安装包不应自动切换到任意新核心。

在新空工作目录，保存环境变量 KIT 为已校验的 V136 物理安装根，ADDON 为本源码目录的绝对路径：

    export BIND="$KIT/bind-public-cli-release-v136-next/bind"
    export CORE="$KIT/bind-v37-flow-fix/bind-core-flow-fix"
    export CORE_SHA=72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8
    python3 "$KIT/verify-scoped-kit.py"
    mkdir author library
    cp "$ADDON/example/author_graph.py" "$ADDON/example/reference.py" author/
    python3 author/reference.py
    python3 author/author_graph.py "$KIT"

reference.py 生成独立的 v1 用例与后来规则变更的研究预期；没有生成已接受政策、Pin 或 Store。它们是合成示例草案，不是生产批准。author_graph.py 只在新目录生成普通图、依赖路径表和库锁，不覆盖同名图。可比较生成图与此目录中的固定图源码，确认可重复。

将原安装包的五个精确库文件复制到这个新 library 目录（不用猜版本）：

    python3 - <<'PY'
    import hashlib,json,pathlib,os
    k=pathlib.Path(os.environ["KIT"]).resolve()
    rows=json.load(open("author/DEPENDENCIES.json"))
    out=pathlib.Path("library")
    for name,expected in rows.items():
        src=k/name
        assert src.is_file() and src.resolve()==src and src.is_relative_to(k)
        data=src.read_bytes()
        assert hashlib.sha256(data).hexdigest()==expected
        with (out/src.name).open("xb") as f:
            f.write(data)
    PY

先做原库解析和静态检查，不会接受业务：

    "$BIND" package-lock --package author/Example.InventoryOrderPlanning@1.json --package-entry plan --library-dir library --output actual.lock.json
    cmp actual.lock.json author/InventoryOrderPlanning.lock.json
    "$BIND" check --package author/Example.InventoryOrderPlanning@1.json --package-entry plan --library-dir library --library-lock actual.lock.json --core "$CORE" --core-sha256 "$CORE_SHA"

以上示例实际使用精确已存在的普通 V37 检查/运行核心；不是为了通过检查另造核心或切换语言标准。原生编译和三输入宿主没有在本例验证。

选一个小型明确用例，使用自己的数据或参考中的合成字节输入。在运行前只搬运输入，不替 Bind 算预留/结果：

    python3 -c 'import json; x=json.load(open("author/cases-v1.json"))[0]; open("small.args.json","x").write(json.dumps(x["args"],ensure_ascii=False))'
    "$BIND" run --package author/Example.InventoryOrderPlanning@1.json --package-entry plan --library-dir library --library-lock actual.lock.json --core "$CORE" --core-sha256 "$CORE_SHA" --args-file small.args.json

真实文件读入可由开发者显式使用 Python bytes 传输，三个参数名为 before_bytes、after_bytes、orders_bytes，均是 list<i64> 字节。此处没有新的文件授权、真实输出发布或库存提交。

## 3. 普通接受工程与小修改

独立审阅规则是必要步骤。由真正负责业务的人明确阅读每条预期并确认适用范围；不能仅运行旧实现，把它输出的结果当成新标准。研究参考生成的 cases-v1.json 可作为新合成项目的独立草案：

    python3 - <<'PY'
    import json
    rows=json.load(open("author/cases-v1.json"))
    policy={"schema":"bind-approved-flat-workspace-v1","revision":1,"ordinary_rule_pins":None,"provenance":"自己的独立合成测试规则，尚未批准","cases":[{"entry":"Example.InventoryOrderPlanning@1::plan",**x} for x in rows]}
    with open("policy-v1.draft.json","x") as f: json.dump(policy,f,ensure_ascii=False)
    PY
    "$BIND" project rules --policy policy-v1.draft.json

人工确认后才使用 review 输出的准确策略 digest 进行普通 init。APP 初始原始图、库锁和独立业务策略分别固定。下面 APPROVED_V1 是审核者实际选定的 digest，不是本文提供的批准：

    "$BIND" init --standard bind-0.1 --package author/Example.InventoryOrderPlanning@1.json --package-entry plan --library-dir library --library-lock actual.lock.json --workspace workspace.json --database program.sqlite --policy policy-v1.draft.json --approved-spec-sha256 "$APPROVED_V1" > init.receipt.json
    "$BIND" project current-pin --output pin-r1.json
    "$BIND" project run --pin pin-r1.json --args-file small.args.json

同一个实际工作区可以读出可视结构文本，不用直接改巨大的图 JSON：

    "$BIND" text view --workspace workspace.json --pin pin-r1.json --definition Example.InventoryOrderPlanning@1::replenish_target --output target.txt
    "$BIND" text view --workspace workspace.json --pin pin-r1.json --definition Example.InventoryOrderPlanning@1::shipment_cap --output cap.txt

建议复制成新草案，只改补货目标 5→8 与订单上限 20→15（分别独立草案）。保持其他文本、锚点、签名和节点标签不动：

    "$BIND" text preview --workspace workspace.json --pin pin-r1.json --definition Example.InventoryOrderPlanning@1::replenish_target --text-file target-draft.txt > preview-A.json
    "$BIND" text preview --workspace workspace.json --pin pin-r1.json --definition Example.InventoryOrderPlanning@1::shipment_cap --text-file cap-draft.txt > preview-B-initial.json

预览表示结构和类型通过，不表示业务已经接受。初始旧规则要求旧目标/旧上限，真实旧 Gate 拒绝这两次变更。这是正确行为，不应该通过删除工作区、改原审批文件或关闭 Gate 来绕过。

## 4. 独立业务规则演进（本源码增量；待正式物理安装）

cli/ 是三个审查过的源码组件及两个现有模块的精确增量补丁，供后续正式工具链整合。旧 V136 安装不能直接支持此新增锁定普通项目的规则演进，必须先得到确切新正式安装包；不要手工覆盖工具/manifest 当成已安装。

新路径重用原来的普通项目、原锁定引擎、稳定图身份、原候选校验和原 Gate，不另选语言 profile，不修改旧审批。只有明确的、应用自身一处同类型常量编辑可用。其它工程或编辑范围不支持时真实拒绝。

- 新要求 A：补货目标 5→8。这两代独立规则18项中，6条实际预期改变、12条保留。
- 新要求 B：保留 A 的目标8，将每单上限 20→15。在 A/B 的18项中，4条实际预期改变、14条保留。

参考程序提前生成了独立未来预期。把 A/B 的 rows 分别按上节策略草案格式转换为新的独立文件、revision 分别为2、3；不要替换旧政策文件。人工审阅并准备明确新的原始文件 SHA 与策略 canonical SHA。原正式工具的新入口形如：

    "$BIND" project rules --previous-workspace workspace.json --previous-pin pin-r1.json --policy policy-A.draft.json

这里的 review 返回全部差异、原 Pin、原新策略 digest 与 comparison_sha256，不自动批准。提取原 preview-A.json 中的 request 对象到新的 request-A.json（不是自行猜 NodeID）。新规则批准后，使用实际输出的四个摘要及原 preview token：

    "$BIND" project policy-epoch-transition --previous-workspace workspace.json --previous-pin pin-r1.json --policy policy-A.draft.json --request request-A.json --directory accepted-A --approved-spec-sha256 "$APPROVED_A" --policy-raw-sha256 "$POLICY_A_RAW_SHA" --request-raw-sha256 "$REQUEST_A_RAW_SHA" --expected-transition-sha256 "$REVIEW_A_SHA" --preview-token "$PREVIEW_A_TOKEN"

目录必须全新，原完整 Gate通过才更新同一Store，旧记录进入历史，同一原数据库事务原子保存新版本、政策epoch与历史。得到新的 accepted-A/epoch-locator.json 与 accepted-A/pin.json；旧定位器不能冒充当前新政策。原有旧文件不覆盖。若数据库已提交但新 Pin 发布失败，工具按实际证明报告 committed:true 或 unconfirmed、恢复定位器状态，不要盲目再提交。

B 的旧 request 可以来自先前原 cap 文本预览，但它必须重新在实际 r2 上检查；不能复用 r1 的 preview token：

    "$BIND" project preview --locator accepted-A/epoch-locator.json --pin accepted-A/pin.json --request-file request-B.json
    "$BIND" project rules --previous-workspace accepted-A/epoch-locator.json --previous-pin accepted-A/pin.json --policy policy-B.draft.json

同样需独立明确批准新 B 策略，使用新的真实 r2 token、B 请求/策略原始 SHA、B canonical 策略 SHA 与 B review digest，再执行新的 transition，使用 accepted-B 为全新目录。当前仅普通 epoch run、单常量 preview、独立规则 transition 和历史 read；一般同政策 commit、任意结构编辑、显式 locator 可读参数文本均未在该新范围支持。原普通入口不改。

    "$BIND" project run --locator accepted-B/epoch-locator.json --pin accepted-B/pin.json --args-file small.args.json
    "$BIND" project policy-epoch-read --locator accepted-B/epoch-locator.json --pin pin-r1.json
    "$BIND" project policy-epoch-read --locator accepted-B/epoch-locator.json --pin accepted-A/pin.json

历史读验证每代原存储证明与政策身份，不重跑旧的全部 Gate；旧预览 token 是当时实际重新核对过并记录的证据，不宣称后来历史读独立重构出该 token。该设计依赖本地受信目录及精确文件身份，不是抵抗任意恶意文件系统替换的保证。

## 5. 真实验证到哪里

已在独立研究用普通锁定 Store 与精确 V136 源码投影中实际验证，并完成独立审查。不是正式安装包证明：

- 初版 18/18 完整业务报告与事前独立 Python/SQLite 参考一致，源程序与独立 checked IR 的值和步数完全一致。实际原 Gate18 接受 r1。
- A 与 B 分别真实重新预览、分别独立批准、运行原 Gate18 并同一 Store 原子提交 r2、r3。三代原历史快照/完整54项结果逐项核对，5304个稳定节点身份及原端口、锁定依赖、原引擎身份保留。旧规则实际拒绝两个不合要求的候选。
- 中型样例含96→128条库存与128条订单，产生144行对齐库存输出；三代小/中型真实 current run 与独立 IR 完整结果和步数一致。原 v1 中型4280497步、A4280517步、B4280475步。步数不是现实耗时或性能优势承诺。
- 原新 Pin 和策略定位器拒绝旧当前入口/旧 Pin：E_STORE、E_POLICY、E_STALE；历史仍按各自原规则验证。初版读取创建了空 WAL 与 SHM 文件，主数据库/规则/Pin/定位器原始字节不变；两次规则变更后各自只读核对的原始文件全部一致。
- 此例没有验证新宿主文件写入、真实库存扣减/下单、SQLite 宿主、任意 CSV 错误语义、通用业务证明、任意语言互操作或原生输出。原有外设权限不扩大。

许可证沿用原仓库 LICENSE（完整保留），本增量不改变许可。
