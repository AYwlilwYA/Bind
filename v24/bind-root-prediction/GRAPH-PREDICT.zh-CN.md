# 不手拼 JSON：当前图的只读根预测入口

predict-graph.py 将原 graph query、真实 checked IR 证据和已经验证的统一 predict.py 连接为一条命令。你只选择实际根 DefID、条件语句 NodeID、要达到的条件方向、明确有限根输入域。它自动查对应真实指纹、确认当前 Pin、检查已有静态目录与实际 live call anchors、重新核对当前 checked IR、用实际 attested Core 单独 check-ir，再生成原统一 JSON 请求并调用原两个求解器。最后重新查询同一当前节点，确保原输入和图权威未变化。

这是有固定 current521 公开根命令的只读有限研究能力，不是正式安装或批准/提交接口；不运行生成的输入、不自动批准、不推测业务目标、不修改 Store。源码此版本锁定已真实验证的原 source-local CLI、统一 predictor 和两个原求解器精确 SHA，不冒用其他编译器版本。

## 根统一命令（固定 current521，只读）

与原普通图命令一样，先选择真实 context、locator 和当前 Pin，不再填写四个求解器的路径。实际公开根 Git 93e4e44 已在同一真实当前 N60 运行，底层预测结果逐字一致；错误节点原样 E_REFERENCE，旧 branch catalog 的非空 WAL 保护仍原样 E_STALE（不是正向目录回归）。两工程原数据库、票据和策略均未改变。

```sh
./bindlang --context "$CTX" --locator "$LOC" --pin "$PIN" branch predict \
  --definition "$DEF" --node "$NODE" --condition true \
  --domain "$DOMAIN" --domain-sha256 "$(sha256sum "$DOMAIN" | cut -d' ' -f1)" \
  --catalog "$CATALOG" --checked-ir "$IR" --output "$NEW_EVIDENCE"
```

域与静态目录是独立输入；预测不运行程序或提交。输出必须是外部新目录。先用 `./bindlang --context "$CTX" flow catalog --output "$OUT/catalog" > "$OUT/catalog.stdout"`，`--catalog` 指向完整 STATIC_CATALOG_ONLY 的 stdout 文件，不是 `$OUT/catalog/catalog.json` 内层目录；`--checked-ir` 指向 `$OUT/catalog/checked/checked-ir.json`。实际传内层文件会返回 E_INPUT/UNKNOWN，不能称为预测成功。

## 原独立命令（供审计与复现）

先按照普通 graph 工作流在当前真实工作区取得原 locator、明确当前 local-pin、实际原 flow 静态目录回执和该目录的 checked-ir 文件。用户若已接受新版本，应使用原返回的新 Pin；此工具不会替换或制造 Pin。域可用简短数据文件书写，例如随附 domain.bind：

    stock_level i64 -100 100
    account_level i64 -100 100
    audit_level i64 -100 100
    unit_price i64 11 31
    live_required bool both
    quantity_text text "19"

根参数必须全部明确且类型与原 checked IR 一致；不支持隐式默认、任意表达式或自动业务真值。Bool 写 both/true/false；固定短文本使用 JSON 双引号字符串，从而无需手写整个 JSON。

    python3 -B predict-graph.py \
      --bind /absolute/trusted/1bind \
      --locator /absolute/project/locator.json \
      --local-pin /absolute/current.pin.json \
      --definition '实际根DefID' --node 实际条件语句NodeID \
      --condition true --domain /absolute/domain.bind \
      --domain-sha256 DOMAIN_SHA \
      --catalog /absolute/actual/catalog.stdout \
      --checked-ir /absolute/actual/checked/checked-ir.json \
      --predict /absolute/predict.py \
      --root-solver /absolute/root-invert.py \
      --path-solver /absolute/path-invert.py \
      --output /absolute/new-evidence

bind 参数填写原可信实际 CLI 文件，名字不是要求一定叫 1bind；固定 SHA 为 0b8232e0cdb3ba50e059ce60429721252e59de98fb06538ccb25c820c4faf2cd。调用 python3 -B 避免 Bash 自带 bind 命令冲突及原源码 pyc 污染。DOMAIN_SHA 是真实 domain.bind 的 sha256。

输出含 actual_current_node_reconfirmed、fresh_independent_check、witnesses 和 prediction_report。完整原查询、检查器及 predictor 原始收据在新 evidence 目录审计。预测输入仍须在真实 Source/独立 IR 的只读 test-only 路径运行，并独立检查业务目标；不能据此直接提交。

## 实际验证

原六模块订单 r1 的审计拒绝目标 N60：当前原节点查证、完整真实 root node-list、当前 Core check 和独立 check-ir 均实际通过，自动建原统一请求。原 solver 结果与已有实际验证的单路径预测逐字一致；目标 N60 指纹、checked PC23 同原查证。最后同一真实 Pin 重查节点一致，旧五份权威文件 SHA 保持。新输入候选仍标记未执行，本接口没有重复冒领原运行证据。

实际原 N999999 查询返回 E_REFERENCE（unknown typed stable identity）；另一个原合成图先前真实接受 r3 后退役的 N52，使用其真实当前 Pin 调用本入口，原工具返回 E_ID_RETIRED（typed stable identity retired）。两次均在首个真实节点查询被阻止，不生成候选、不调用 predictor、不尝试复活节点，也不使用不相关图证据。所有保护保持。

**下一步是真实验证，不是让预测为自己作证：** [预测见证到独立 test-only 运行](VERIFY-WITNESS.zh-CN.md)，实际同一图及当前 Pin 的 Source/IR 双运行，区分 MATCH/CONFLICT/UNKNOWN，不自动扩充 Gate 或提交。
