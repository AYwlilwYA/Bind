# 大型 Mother 编译器真实图编辑：原工具与索引候选

这次不是小图微基准。使用已有公开 Mother 编译器自己的图（118个定义、347个活PortID，规范源约755KB），以同一份独立业务规则，在原 current-flow 与本研究独立源码候选分别新建并真实接受两个工作区。旧 Mother 工作区与历史 Pin 不迁移、不更换引擎。

真实原正式 Mother 已接受图普通定义查询的 cProfile 总自身时间24.223秒（仪器化）。slots、owner_ports 分别调用140,668/133,956次，自身合计7.324秒；完整 wire 转换4次累计19.307秒。嵌套不可相加、不能当墙钟节省量。之前小仓储整查询/预览没有明显改进。在真实大图上，两方向纯转换实际各7对，第1版逐对中位−48.56%/−80.11%，第2版−65.25%/−79.78%，完整规范输出、别名与错误对照一致。

## 独立新工程复现

从完整公开 Git 按 [current-flow 学习入口](../bind-toolsets/README.zh-CN.md) 验证实际 current-flow 学习根，再按 [独立源码候选](SOURCE-CANDIDATE.zh-CN.md) 生成新 OUT。BIND 是原工具绝对可执行路径，或独立候选的真实绝对路径；不要用 Bash 内建 bind，也不要改变原工具 context。ATT 必须来自本人原真实 tool-info 验证的 attestation.json；原证明和 Core 不改。REPO 是公开仓库，D 是新不存在的可写项目目录。

    D="$HOME/BindMotherResearchNew"
    mkdir "$D"
    SRC="$REPO/v24/bind-mother-compiler-maintenance/mother.bind-graph.json"
    RULES="$REPO/v24/bind-mother-compiler-maintenance/baseline.rules.json"
    ASHA="$(sha256sum "$ATT" | cut -d' ' -f1)"
    "$BIND" project source-local graph-plan --graph-source "$SRC" \
      --graph-policy "$RULES" --attestation "$ATT" \
      --attestation-sha256 "$ASHA" --review "$D/review.json" \
      --directory "$D/project" > "$D/plan.json"

graph-plan 只审核原公开图和规则，不批准、不建立 Store。阅读完整独立规则和真实新 review，明确接受本人新建的合成项目后才 start：

    H="$(sha256sum "$D/review.json" | cut -d' ' -f1)"
    "$BIND" project source-local start --graph-review --review "$D/review.json" \
      --review-sha256 "$H" --directory "$D/project" --accept-reviewed-rules > "$D/start.json"
    LOC="$D/project/locator.json"
    PIN="$D/project/pin.json"

程序现在是**已接受的图**，不是原始母图JSON或草案文件。实际导航查定义、根块：

    printf '%s' '{"relation":"standard-definition","definition_id":"Bind.Compiler.Front@1::check.prim","max_bytes":65536}' > "$D/definition.request.json"
    "$BIND" project source-local query --locator "$LOC" --local-pin "$PIN" \
      --request-file "$D/definition.request.json"
    printf '%s' '{"relation":"standard-block","block_id":"B19792"}' > "$D/block.request.json"
    "$BIND" project source-local query --locator "$LOC" --local-pin "$PIN" \
      --request-file "$D/block.request.json" > "$D/block.json"

B19792只作为固定公开练习中的查找候选；必须核实本人当前查询实际返回身份、定义、路径和hash。若实际拒绝或返回其他定义，应先核对当前图，不能使用他人的 Store、Pin、request 或 token。下面合成练习在编译器根块首语句之前插入一个局部识别标记，实际业务输出不改变。正常图请求：

    cd "$D"
    python3 - <<'PY'
    import json
    b=json.load(open("block.json"))
    p=json.load(open("project/pin.json"))
    assert b["ok"] and b["program"]==p
    assert b["definition_id"]=="Bind.Compiler@1::compile" and b["path"]==["body"]
    req={"op":"standard_statement_insert_v1","block_id":b["block_id"],
         "old_block_sha":b["block_sha256"],"previous_statement_id":None,
         "next_statement_id":b["statements"][0]["statement_id"],
         "statement":{"op":"bind","target":"local_graph_probe_marker","value":{"op":"const","value":17}}}
    with open("edit.request.json","x") as f: json.dump(req,f,separators=(",",":"),sort_keys=True)
    PY
    "$BIND" project source-local preview --locator "$LOC" --local-pin "$PIN" \
      --request-file edit.request.json > preview.json

阅读真实 checked preview 并核对待编辑内容；preview 不执行完整规则，确认只对本人新建的独立练习执行具体修改之后：

    TOKEN="$(python3 -c 'import json;print(json.load(open("preview.json"))["preview"]["preview_token"])')"
    "$BIND" project source-local commit --locator "$LOC" --local-pin "$PIN" \
      --request-file edit.request.json --preview-token "$TOKEN" --next-pin pin2.json > commit.json
    PIN="$D/pin2.json"
    "$BIND" project source-local check --locator "$LOC" --local-pin "$PIN"

用实际新 Pin 继续图查询，不修改旧 Pin 或混用其他工具。若采用其他独立候选源码，从同一公开源/规则重新建它自己的新项目，并重复正常流程。未改变原工具的源身份校验。

## 实际完整命令结果

两套独立新工程使用同一份独立规则，r1与真实插入后r2均完整接受。相同规范源、完整独立 checked IR、Gate及3条实际规则执行结果一致，区别仅在真实引擎身份和各自Store；实际正例运行完整编译器输出一致。旧Pin真实 E_STALE，跨引擎读取真实新身份 E_PIN。

|真实完整 source-local 命令|原 / 候选墙钟秒|逐对变化|测量数量|
|---|---:|---:|---|
|graph-plan|9.243 / 6.416|−30.6%|1对|
|start（独立Gate3）|46.918 / 25.422|−45.8%|1对|
|definition 查询|16.445 / 10.165|−36.09%|4对，4/4快|
|根块查询|13.949 / 7.521|−46.1%|1对|
|preview 真实图编辑|42.917 / 21.708|−49.01%|3对，3/3快|
|commit 真实图编辑（独立Gate3）|100.788 / 36.360|−63.9%|1对|

多轮轮换先后，单对仅为实际观测；共享主机负载不受完全控制。这是真实较大工程的完整普通开发操作，不删除之前小图负结果，不称全部工程都快。它属于源码本机能力，未获 native admission，不是完整机器编译性能或正式安装语言发行版。

首次 commit 后只读控制组中，未保存完整前态逐文件记录的组合物理 hash 断言失败，原失败保留，未追认为通过。随后两套真实 r2 重新独立核对 head/history/approved 规范快照与Pin、源、Gate；再次实际运行 check、块查询、正例、旧Pin和跨引擎拒绝，共10条。逐项记录物理 SHA、device/inode、权限、大小、mtime/ctime、链接数：8条普通 SQLite 只读或旧Pin拒绝只改变 SHM 的 mtime/ctime，SHM字节SHA及其他字段不变；2条跨引擎拒绝全部文件无变化。主数据库、WAL、独立批准规则和两个真实好身份均精确不变。该范围的实际重查通过，未声称首次物理断言失败历史已被精确归因。
