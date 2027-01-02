# CSV 批次：全部解析成功才返回行（实验性普通库源码）

**新项目请看[纯依赖 Batch@2 本机使用教程](../bind-csv-pure-local-research/README.zh-CN.md)**：新坐标已真实通过 V180 普通本机 Gate5/8次保存运行，不放宽旧权限；本页旧 Batch@1 的 E_SCOPE 与原证据仍真实保留。

业务程序不应该一边读订单，一边把已经结束的行当成整份输入成功。例如第一块 `a\n` 已解析，第二块 `b"` 却有非法引号。原流式库的第一块成功结果无法自动撤回。这个新增的纯 Bind 库解决的是**整批一次返回**：

- `Bind.CSV.Batch.Portable@1::parse(chunks)`：输入 `list<list<i64>>`，每个子列表是一个字节块（字节 0–255）。内部由原 `Bind.CSV.Stream.Portable@1` start、逐次 feed、finish 处理，调用者不用管理透明状态，也不用自己累计行。
- 成功：`Ok(list<list<text>>)`，按原输入顺序返回全部行。
- 失败：`Error(...)`，不含前块成功行、部分结果或成功后继状态。原流错误双层保留为 `Stream {chunk, phase, error}`；chunk 是从 0 开始的索引，若 phase=finish，chunk 为块数；原始绝对字节偏移保持不变。空输入和空块合法。错误不等于修改任何文件、数据库或网络事务，库本身不访问宿主。
- 资源边界：最多 128 块、累计 32768 个输入字节、1024 条成功行（含标题，若有）；原每块 4096 字节与每行最多 1024 列等规则仍在。首先检查块数，逐块先检查累计总字节，再由原 feed 处理，最后检查累计返回行数；结束时同样 check finish 的完整返回。超界分别是 `ChunkCount`、`TotalBytes`、`Rows` 或原 `Stream.ChunkLimit` 等。不是跨所有错误的优先级合并。
- **容量上限不是所有形状、所有分块都保证完成。** 原流式解析器每次重新检查透明状态里的整个尚未完成字段，因此很长的字段和细碎分块会增加执行预算。实际 8×4096 字节无换行的同一字段在原 15000000 步预算内返回运行错误 `E_BUDGET`，不是库的 Error 返回值，也没有部分行；未提高预算。32768 字节由 256 条每行 128 字节组成时，已在原预算内实际成功。需处理更大文件时，应单独使用原流式库，业务调用者自己定义输出发布条件。这里不承诺无界 CSV、完整 CSV 方言、任意 Unicode 错误组合的数学证明、生产文件事务或内存/吞吐上限。

## 真实普通项目示例及实际范围

目录里的 `examples/main.bind`、`rules.bind`、`lock.json` 和三份 args 是自己的合成订单导入示例。该应用需要先得到整批 CSV 的成功结果，才能调用旧 `Bind.Sequence@1::gather` 选择订单行（索引从 0 开始）。若 CSV 在后一块或 finish 失败，即使请求选择第一条已解析行，结果仍只有 CSVError；索引越界则只有 SelectionError。实际完整 Gate 5 条、8 次保存后运行，均使用现行已封存的 **V169 正式工具的显式锁定普通项目**，没有更换核心或改变现有标准。中型输入由 Python csv.writer 独立构建，11949 字节、257 行（标题 + 256 条合成订单），127 与 4096 字节分块均返回独立 Python 预期值。重复索引与顺序选择保留旧 Sequence 语义。

另有原 V169 解释 Core 24 个独立 Source/checked IR 对照（10 个成功、14 个错误）及单独极长字段 E_BUDGET 双路。成功输入参考 Python csv.reader(strict=True, UTF-8-sig)，只对空物理行调整成旧 Bind 的单空字段方言；错误由原已文档化语法与独立固定字节偏移验证。中文、emoji、BOM、引号、引号中的逗号与换行、CRLF 跨块、空块、中型输入、全部三项新增容量边界及原 chunk/column 限制均有实际例子。同一四包和相同 24 个用例另在此前真实构建的本机 attested Core 上，以独立 source / checked IR 路径实际通过，IR SHA 与原 Core 相同；病态长字段两个本机执行也真实 E_BUDGET（无 value）。这证明的是两个精确 Core 对这 24 个有限输入的一致解释语义，不是本机普通项目 Gate 或安装兼容。不是全部输入或所有分块的证明。原 Stream 和 UTF8 的另一套既有大矩阵不重复算入本次。

**当前从公开源码本机学习工具创建普通项目的路径仍有明确缺口。** 实际公开 V180 学习工具在 `project source-local plan` 拒绝这个项目（E_SCOPE: source-local dynamic callable or host operation not admitted）。它检查全部显式锁定定义，旧 `Bind.Std@9` 包含未被本例运行的高阶 callable 定义。我们不删除旧库函数、不替换旧坐标、不放宽门禁、不假装本机已接受项目。本例已验证的普通应用路径只有上述 V169 正式安装显式锁；以下步骤不适用于未获得相应正式工具的环境。新包仅公开源码研究，不代表它已加入正式自动目录。

## 有正式 V169 工具者可复现

在 Linux 的独立新目录里使用 **外部工具的绝对路径**（避免 Bash 内建 `bind`）。以下假设 `REPO` 是本仓库根目录的绝对路径，`BIND` 指向已有真实 V169 安装的外部 CLI；不要使用未核对的其他工具或权限替代。复制自己的示例源和精确旧包后检查计划，再决定是否接受独立 rules。

```sh
export REPO=/absolute/path/to/Bind
export BIND=/absolute/path/to/installed-v169-cli/bind
WORK=$(mktemp -d)
cd "$WORK"
mkdir libraries
DEMO="$REPO/v24/bind-csv-batch-portable-research"
cp "$DEMO/examples/main.bind" "$DEMO/examples/rules.bind" "$DEMO/examples/lock.json" .
cp "$DEMO/examples/"*.args.json .
cp "$DEMO/Bind.CSV.Batch.Portable@1.json" libraries/
cp "$REPO/v24/bind-csv-stream-portable-research/"Bind.CSV.Stream.Portable@1.json libraries/
cp "$REPO/v24/bind-csv-stream-portable-research/"Bind.UTF8.Portable@1.json libraries/
cp "$REPO/v24/v15-standard-library/stdlib/Bind.Std@9.json" libraries/
cp "$REPO/v24/bind-v80-stdlib-sequence/library/Bind.Sequence@1.json" libraries/
"$BIND" project plan --text-source main.bind --rules-text rules.bind \
  --library-dir libraries --library-lock lock.json \
  --text-package App.CSVBatchReview --review review.json
```

库锁中的 SHA256 是解析 JSON 后按原工具 canonical 规则（键排序、UTF-8、去除无意义空白）计算的内容哈希，不是漂亮排版文本的原始文件哈希。上述两个旧包 Std9 和 Sequence 的公开原文件原始 SHA 与锁值不同属正常，原工具从真实公开 Git 原文件读取的内容摘要和本例锁完全一致；从真实公开 Git 493b6d21… 读取四份旧依赖原始文件，配合新候选与同一示例，原 V169 project plan 已实际再次通过并核对同一 source、policy 和 checked IR。这一次仅为 plan，无审批、无 Store、无新 Gate。不要为了匹配而手改库源或锁。

查看计划中的 independent rules、精确 review_sha256；计划不是批准。仅当自己理解并同意这五条合成规则时，才根据实际返回的 start_command 确认外部工具绝对路径、review 路径、真实 review SHA，执行 `project start --review review.json --review-sha256 <真实SHA> --accept-reviewed-rules`。不要照抄上一份 Pin、自动接受他人规则或把尖括号占位符当作命令。成功后会生成 pin.json；三份独立样例运行：

```sh
"$BIND" project run --pin pin.json --args-file select-simple.args.json
"$BIND" project run --pin pin.json --args-file select-bad-csv.args.json
"$BIND" project run --pin pin.json --args-file select-medium.args.json
```

第一份预期 `Ok([["c","d"],["a","b"]])`，第二份预期 `CSVError(Stream(chunk=1, phase="feed", UnexpectedQuote(offset=3)))`，第三份预期选择订单 1、128、256 三行，详见同目录 independent expected 文件。JSON 是传递输入/返回结构，不需要编辑程序图底层或已接受 Store。业务规则仍由用户指定；Gate 5 条不证明所有可能业务约束。

如果只想在已有合格工具里调用新纯库，可以编写 `use("Bind.CSV.Batch.Portable@1::parse", "parse_batch")`，按命名参数 `chunks=...` 调用；精确锁应包含新包、旧 Stream、旧 UTF8、Std9。公开源码不更改旧库、核心、语言 profile、正式 Catalog 或任何宿主权限。generator.py 可用精确旧 Stream 源独立生成同一 JSON 源字节，只是开发源生成器，不是运行 CSV 的 Python 解释器。沿用仓库原许可。
