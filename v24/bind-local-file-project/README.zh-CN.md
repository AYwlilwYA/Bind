# Bind 文件工程：不是改文本文件，而是修改已接受的图

这是本地源码构建的独立文件 provider 工程入口。程序从自己的可读草案起步，原 Bind 解析器生成图，原 Project 存进 SQLite；之后修改的是稳定节点，通过原 preview、独立实际 Gate 和 CAS 发布完整新 revision。旧正式安装、纯 source-local 工具、以及其它已有工程的身份不自动变更；这里的 local_file_pin 不是正式安装 ProgramPin。

本入口使用实际源码构建的受限单输入、新输出 cursor。每一次检查和执行都使用原 checker/translator/独立 checked IR 和真实 provider；不是 Python 替代业务逻辑。独立案例明确指定输入文件字节和预期输出，只有匹配已批准案例才执行现场文件。

## 1. 只准备一次

需要完整公开 Git 检出、Linux x86-64、已核验的本地 current 521 学习工具，以及已独立实际构建的文件 core。下面假定按 [公开文件 core 入门](../bind-public-local-file-core/README.zh-CN.md) 和 [current 学习工具](../bind-current-learning/README.zh-CN.md) 已完成这两项，或已有自己的真实路径。

从仓库根目录：

    export PYTHONDONTWRITEBYTECODE=1
    REPO="$(pwd -P)"
    LEARN="$HOME/BindCurrent"
    BUILD="$HOME/BindFileCore-New"
    TOOL="$REPO/v24/bind-local-file-project"
    CTX="$HOME/BindFileProject-tools.json"
    PROJECT="$HOME/BindTextStats-New"

CTX 是一个事先不存在的新路径；不要覆盖旧工作区 context。

    (set -C; "$REPO/bindlang" context --repo "$REPO" --learning "$LEARN" > "$CTX")
    CORE_SHA="$(sha256sum "$BUILD/build/bind-core" | cut -d' ' -f1)"
    RECEIPT_SHA="$(sha256sum "$BUILD/local-file-build.json" | cut -d' ' -f1)"
    pf() {
      python3 -B "$TOOL/project-file.py" --repo "$REPO" --context "$CTX" \
        --build-receipt "$BUILD/local-file-build.json" \
        --core-sha256 "$CORE_SHA" --build-receipt-sha256 "$RECEIPT_SHA" \
        --directory "$PROJECT" "$@"
    }

只有上述两个工具都真实核验成功，才进行下一步。这个独立入口不使用旧正式核心，也不会将学习工具原纯值核心冒充文件核心。

## 2. 从零编一个自己的文本统计程序

打开 text-stats.bind（可读程序草案）和 text-stats.rules.json（明确独立规则）。例程读取 UTF-8 文本，计算真实字节数量和换行 LF 数量，再写一个 JSON 报告。

五个独立规则事前给出：
- 空文件：0 字节、0 换行。
- 两行文本 a 换行 b 换行：4 字节、2 换行。
- UTF-8 的“仓库”换行：7 字节、1 换行。
- 2302 字节长合成文本：2 换行。
- 非法 UTF-8：返回 Error，不发布文件。

确认这是你想要的程序行为后，明确接受这两份确切文件：

    DRAFT_SHA="$(sha256sum "$TOOL/text-stats.bind" | cut -d' ' -f1)"
    RULES_SHA="$(sha256sum "$TOOL/text-stats.rules.json" | cut -d' ' -f1)"
    pf init --text-source "$TOOL/text-stats.bind" \
      --approved-draft-sha256 "$DRAFT_SHA" \
      --policy "$TOOL/text-stats.rules.json" --approved-rules-sha256 "$RULES_SHA" \
      --package Local.TextStats --entry summarize

PROJECT 必须原本不存在。原独立规则实际全部通过后，才建立新目录及真实 r1 pin.json；建项本身没有现场文件访问权限。已接受程序图在 program.sqlite，draft.bind 只是初始草案，不要覆盖来修改已接受程序。

准备一个恰好与批准独立案例相同的自己的输入：

    printf 'a\nb\n' > "$PROJECT/work/two-lines.input"
    pf run --pin pin.json --case two-lines --input two-lines.input \
      --output summary.json --grant stdlib-stream
    cat "$PROJECT/work/summary.json"

独占输出得到 {"bytes":4,"newlines":2}。每次现场 run 仍执行全部独立 Gate、重新检查原图、实际运行 source 与 checked IR 并比较真实输出。输入与输出只允许在工程的 work 目录下使用明确的直接文件名；输入必须匹配独立批准的具体案例。已有输出、路径穿越、缺 grant 或旧 Pin 都拒绝。没有任意文件、自动授权、网络或原生机器码的承诺。

## 3. 修改图，而不是重新生成 JSON

想把每次读取块从 4096 变成 1024。先查真实稳定节点：

    pf nodes --pin pin.json --definition Local.TextStats@1::summarize > "$PROJECT/nodes.json"

定位 value 为 {"op":"const","value":4096} 的真实 node_id 与 old_node_sha。不要猜编号。下面的小工具只把查到的真实节点形成一条修改请求，不修改程序文件：

    python3 -B - "$PROJECT" <<'PY'
    import json, sys
    from pathlib import Path
    p=Path(sys.argv[1])
    rows=[x for x in json.load(open(p/"nodes.json"))["nodes"]
          if x["value"]=={"op":"const","value":4096}]
    assert len(rows)==1
    node=rows[0]
    request={"op":"standard_replace_leaf_v1","node_id":node["node_id"],
             "old_node_sha":node["old_node_sha"],
             "value":{"op":"const","value":1024}}
    with open(p/"edit.json","x") as f: json.dump(request,f)
    PY

    pf preview --pin pin.json --request "$PROJECT/edit.json" > "$PROJECT/preview.json"

预览只做候选检查，不执行新独立规则、也不更新权威图。读取实际 preview.json，确认修改。如果确实接受：

    TOKEN="$(python3 -B -c 'import json,sys;print(json.load(open(sys.argv[1]))["preview"]["preview_token"])' "$PROJECT/preview.json")"
    pf commit --pin pin.json --request "$PROJECT/edit.json" --preview-token "$TOKEN" \
      --next-pin pin2.json --accept-edit

独立实际源运行和 checked IR Gate 全通才由原 Project CAS 发布 r2；旧 pin.json 保留作历史凭证，但不能用于当前 run/preview。查 pf nodes --pin pin2.json --definition Local.TextStats@1::summarize 仍是同一个稳定 node_id。这不是修改一个字符串然后覆盖 4000 行 JSON。

实际长文件在 r1 读取 2 次，在 r2 读取 4 次，输出始终是精确 {"bytes":2302,"newlines":2}。将换行匹配值 10 改成 11 虽然类型检查可通过，却违反独立案例，因此 commit E_VALIDATOR，HEAD 与 pin2 都不变。

## 4. 另一种图、同一入口

例如规范化 JSON 使用公开文件例程的 normalize.bind 作为草案、同目录的 normalize.rules.json 作为此处原 Project 形式的独立规则。建立一个全新 PROJECT 路径，使用 --package Local.JsonFile --entry normalize，明确接受实际两份 SHA。没有新的编译器或新的语言标准，仍用同一文件 provider adapter、原图和同样的独立 Gate。

同样还能建立库存 CSV 工程：选择 csv-inventory.bind 和独立 csv-inventory.rules.json，以 --package Local.InventoryCSV --entry summarize 新建另一独立 PROJECT。它直接使用既有 Bind.Std@9 的 CSV、整数解析和 JSON 库；图里处理重复 SKU、数量非负与范围，最后输出 SKU 数和数量总计。没有更换 adapter 或 Core，也没有增加宿主权限。

批准正常合成案例后：

    printf 'sku,quantity\r\n"A,1",12\r\n"B""2",7\r\n' > "$PROJECT/work/normal.input"
    pf run --pin pin.json --case normal --input normal.input \
      --output inventory.json --grant stdlib-stream
    cat "$PROJECT/work/inventory.json"

独立预期是 {"count":2,"total":19}。八个事前独立案例还涉及 Unicode、仅表头、重复 SKU、负数、非法数字、错误表头、坏引号；错误案例不发布任何新文件。

这只是有界同步文件工程的真实局部能力：四个既有依赖锁定、两个精确 file cursor imports，有限业务案例、稳定标量叶修改、独立本地文件 core。尚未接入默认纯 source-local 工作区或正式 native 安装，未支持任意 provider、动态/并发宿主文件语义，也不宣称有限 Gate 覆盖所有可能输入。

## 5. 真正两个文件：计划库存与实际库存对账

同一个本地源码构建的文件 core 已有独立两角色 cursor。本入口增加明确选择 --provider pair，不增加语言核心语义或替换已有单输入工程。两种工程使用同一个原 Project、图身份/CAS 与独立规则框架，但各自有精确、不同的宿主权限、源锁和本地 Pin；不可自动互换。

打开 reconcile.bind 和 reconcile.rules.json，这是独立合成库存对账草案及规则。程序分别通过原确定的 First/Second 读取计划与实际两个输入，使用既有 CSV/整数/JSON 库做总量差异，并写报告。七条事前独立案例包括：正常、交换意图（独立另外批准的反向案例）、Unicode 引号 SKU、计划数量错误、实际重复 SKU、只有表头、两个各 5KB 以上的跨读取块文件。

用一个原本不存在的 PROJECT 路径，新建双角色工程。前面同一 pf 函数仍可用：

    PROJECT="$HOME/BindPairInventory-New"
    DRAFT_SHA="$(sha256sum "$TOOL/reconcile.bind" | cut -d' ' -f1)"
    RULES_SHA="$(sha256sum "$TOOL/reconcile.rules.json" | cut -d' ' -f1)"
    pf --provider pair init --text-source "$TOOL/reconcile.bind" \
      --approved-draft-sha256 "$DRAFT_SHA" \
      --policy "$TOOL/reconcile.rules.json" --approved-rules-sha256 "$RULES_SHA" \
      --package Local.PairInventory --entry reconcile

建项全部独立 Gate 通过后才获得本地 r1 Pin。准备两个自己合成的独立批准角色文件：

    printf 'sku,quantity\nA,5\nB,3\n' > "$PROJECT/work/planned.csv"
    printf 'sku,quantity\nA,4\nB,10\n' > "$PROJECT/work/actual.csv"
    pf --provider pair run --pin pin.json --case normal \
      --first planned.csv --second actual.csv --output delta.json \
      --grant stdlib-pair-stream
    cat "$PROJECT/work/delta.json"

实际得到 {"actual":14,"delta":6,"planned":8}。计划与实际不能调换：如果仍选 normal 案例，交换输入被独立角色 SHA 和字节检查拒绝；不能把同一个文件或两个指向同一 inode 的文件作为两角色。每次执行原 provider 实际建立两份密封快照、两个独立读取 cursor，原 checked IR 必须正好包含三个已知外部 ABI：read_first/read_second/write_next；没有图内文件路径、任意宿主权限或 Python 业务逻辑替代。两份文件分别在独立角色受控捕获，不承诺两个文件在物理同一瞬间读取。

仍可按第三节同样的 nodes、preview、commit 操作显式 --provider pair 的工程。稳定节点属于实际 pair 图，不借用单文件 Pin。双输入已批准的业务案例只在原 Gate 全部通过后才由原 Project CAS 接受新 revision；旧 pin 和破坏业务的图修改照原规则拒绝。实际跨块案例计划 5252 字节、实盘 5253 字节，各发生三次真实读取，计划总量 2080、实盘 2144、差 64（输出 41 字节）；两个密封角色快照和 source/checked IR 结果严格一致。实际把 total_csv 内 CSV 限额从 65536 改为 32768，稳定节点保持、原 CAS 接受 r2，旧 Pin 拒绝，跨块结果不变；随后数量上限错误改为 1 被独立 Gate E_VALIDATOR 拒绝，HEAD 仍为 r2。合法跨块读取与现场输出是实际的原 provider 能力，当前两个输入各最大 65536 字节，并且只运行那些事前独立批准的有限案例。不能因此宣称开放任意文件系统、多输入任意并发、原生编译或无限流式处理。

## 6. 在真实文件工程里修改比较符与子表达式

这项独立本地编辑能力只适用于新单输入工程：明确选择 --editor structural。旧 leaf 和 pair 工程不迁移，也不改变原 core、旧 lock 或语言底层。稳定图节点是程序主体，不需要把工程 JSON 全部展开。

新例程 reservation.bind：读取 CSV 数量，根据 eligible(qty,cap) 判断是否可接受，统计接受数量并输出 JSON 报告。先阅读独立 reservation.rules.json 的四个案例；用新 PROJECT 路径，明确审批草案和规则摘要：

    PROJECT="$HOME/BindReservation-New"
    DRAFT_SHA="$(sha256sum "$TOOL/reservation.bind" | cut -d' ' -f1)"
    RULES_SHA="$(sha256sum "$TOOL/reservation.rules.json" | cut -d' ' -f1)"
    pf --editor structural init --text-source "$TOOL/reservation.bind" \
      --approved-draft-sha256 "$DRAFT_SHA" \
      --policy "$TOOL/reservation.rules.json" --approved-rules-sha256 "$RULES_SHA" \
      --package Local.ReservationCSV --entry reserve

    printf '3\n12\n' > "$PROJECT/work/normal.input"
    pf --editor structural run --pin pin.json --case normal \
      --input normal.input --output r1.output --grant stdlib-stream

原四条独立规则全部实际 Gate 通过，结果 {"count":1,"total":3}。

### 比较符：先找节点、再看调用影响

    pf --editor structural nodes --pin pin.json \
      --definition Local.ReservationCSV@1::eligible > "$PROJECT/nodes.json"
    pf --editor structural affected --pin pin.json \
      --definition Local.ReservationCSV@1::eligible > "$PROJECT/affected.json"

affected 返回已知静态调用点 reserve→eligible，含稳定参数 PortID、调用 NodeID、参数表达式 NodeID 和实际求值顺序。它不是全部动态目标分析；其他锁库动态站点不跟踪，完整原 Gate 仍实际执行。

用真实查到的比较节点（不要猜编号）生成局部请求：

    python3 -B - "$PROJECT" <<'PY'
    import json, sys
    from pathlib import Path
    p=Path(sys.argv[1])
    rows=[x for x in json.load(open(p/"nodes.json"))["nodes"]
          if x["value"].get("name")=="le"]
    assert len(rows)==1 and rows[0]["operator_edit_supported"]
    node=rows[0]
    req={"op":"standard_replace_operator_v1","node_id":node["node_id"],
         "old_node_sha":node["node_sha"],"new_operator":"lt"}
    with open(p/"compare.json","x") as f: json.dump(req,f)
    PY

    pf --editor structural preview --pin pin.json --request "$PROJECT/compare.json" > "$PROJECT/compare-preview.json"

阅读预览，确认要把 <= 替换为 <，操作数顺序与稳定 NodeID 保持不变；预览不能改变程序。确定接受后：

    TOKEN="$(python3 -B -c 'import json,sys;print(json.load(open(sys.argv[1]))["preview"]["preview_token"])' "$PROJECT/compare-preview.json")"
    pf --editor structural commit --pin pin.json --request "$PROJECT/compare.json" \
      --preview-token "$TOKEN" --next-pin pin2.json --accept-edit

独立四规则实际通过，才发布 r2。原规则里的正常输入没有恰好等于 cap 的案例，旧规则不会证明额外边界行为正确。当前有限批准明确拒绝把未批准的边界文件作为正常现场输入。若把比较符改成 >，原独立 Gate 拒绝，会保留 r2 的原 Pin 和已接受图。

### 子表达式：保留根节点，明确重建后代

当前候选支持有限闭合标量表达式，操作数来自声明明确的 i64/bool 参数或字面量，使用已知算术、比较、布尔运算，不接收任意调用、动态对象、Any、未声明本地变量或新宿主效果。

先用 nodes 或 node-options 对 pin2 查真实新值及新摘要。可将同一个比较节点的表达式改成 and(原比较, true)，用 standard_replace_expression_v1 请求提供新的 canonical expression 对象。新图由原检查器实际验证；已实测同一稳定根的两个旧子节点退役、四个新后代分配新 NodeID，并由原 CAS 提升 r3。选中根 NodeID 保持，原后代明确退役，新增后代使用原编号分配器新编号，不依赖文本匹配或数组位置猜测身份。提交仍必须走原 preview/commit、完整独立 source 和 checked IR Gate；若改成 and(原比较,false) 破坏已批准规则，提交拒绝且 HEAD 不变。

### 规则边界是一件不同的事

业务修改、独立规则批准、宿主文件授权分别是独立事项。这里的 boundary-old.rules.json、boundary-new.rules.json 是事前独立定义的合成边界案例，用来区分 <= 与 <；不是对当前 Store 的追加权限。比较符修改后的新图可以另建一个明确独立批准新规则的新 authority，不能偷偷重写已有 authority 的批准规则，现有这一文件编辑入口不提供隐式规则迁移。实际旧图在独立私有边界规则下输入 10、9 得到 {"count":2,"total":19}；修改后的实际新图在另一个独立私有边界规则下得到 {"count":1,"total":9}。使用原新图的确切逆向程序表示和明确批准的新边界规则，新建另一独立 Store 后实际现场输出后者；原 Store r3 与原批准规则不变。这证明真实业务边界改变，不宣称原有限规则已覆盖新边界。
