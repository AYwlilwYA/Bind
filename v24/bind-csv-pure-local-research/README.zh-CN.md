# CSV 全批解析：公开学习工具可用的纯依赖新版

如果使用原来的 `Bind.CSV.Batch.Portable@1`，后面的块有非法引号时，它不会返回前面已经解析的行。但旧版间接需要整个 Std9，其中包含未调用的动态闭包定义。原正式 V169 接受这个程序；原公开 V180 本机学习工具为保证其纯项目边界，实际拒绝旧组合（E_SCOPE）。新版没有关闭这项检查，而是提供更小的明确依赖。

## 这次新增了什么

| 明确的新坐标 | 内容 |
| --- | --- |
| Bind.Bytes.Pure@1 | 原 Std9 的两个独立纯定义 `bytes.from_text(value)`、`bytes.decode_utf8(bytes)`；函数体、参数、返回、类型化错误原样保留，另一个新的包坐标，不含其余高阶库 |
| Bind.CSV.Stream.Portable@2 | 原 Stream@1 的版本号及五个调用字节工具的目标改为以上纯库，其他数据、字段、状态、错误与实现保持原样 |
| Bind.CSV.Batch.Portable@2 | 原 Batch@1 的版本号及三个流式调用目标改为 Stream@2，其他实现与语义保持原样 |

原 Bind.UTF8.Portable@1、Bind.Sequence@1、Std9、Stream@1、Batch@1 都没有改，也没有自动迁移原程序图。新示例的五个精确锁定包是 Bytes.Pure@1、Stream.Portable@2、Batch.Portable@2、UTF8.Portable@1、Sequence@1，不再依赖整个 Std9。本版仍然是**源码研究**，没有自动加入正式安装目录；不需要修改任何原语言核心、权限、宿主导入或旧作用域。

## 使用方法

`Bind.CSV.Batch.Portable@2::parse(chunks)`，参数为字节块的列表 `list<list<i64>>`（每项 0–255）。成功：Ok，返回全部 CSV 行；失败：Error，只有错误，不含前块解析成功的行或成功后继状态。Stream 错误保留准确的绝对字节偏移、从 0 开始的 chunk 索引与 feed/finish 阶段，finish 的 chunk 等于块数。不会自动写文件、网络、数据库或回滚外部事务；这是纯函数的一次批次返回。

最多 128 块、累计 32768 字节、1024 行；原每块 4096 字节、每行列数等上限不变。容量不是所有形状的成功保证：长字段和细分块可能消耗原运行预算。实际 32768 字节的单个无换行字段在原 15000000 步限制下两核均 E_BUDGET，不返回 value。不会提高预算来伪造通过。相同总大小的 256 条每行 128 字节数据实际通过。参见上一版本的 [CSV 批次语义与真实限制](../bind-csv-batch-portable-research/README.zh-CN.md)。

## 真实的普通多库程序

合成订单示例先解析全部 CSV，再使用原 Bind.Sequence@1::gather 选行。即使第一行已完成，后块发生错误也不能向业务调用者返回选中的第一行。新旧示例独立 rules.bind **完全相同**（原五条业务规则），main.bind 只有一处 use 坐标由 Batch@1 改为 Batch@2。新项目有自己的 Pin，并不继承旧工程的批准。

原公开 V180 源码工具 + 真实本机 attested Core 已实际完成新项目 plan、独立 Gate5、8 次保存后运行；原正式 V169 同一新五包项目也实际完成相同五条和八次。两个项目未授予宿主、native 或官方等价的假承诺。11949 字节、标题及 256 条含中文/emoji/引号内换行的订单，两种真实块大小 127 和 4096，实际输出和旧正式项目的对应八次结果、执行步数完全相同。

另有两精确原 Core 的新四包 CSV Source/独立 checked IR 各 24 对（10 成功/14 typed Error），逐值、步数及峰栈帧对照先前旧四包实际结果完全一致；另各二次病态长字段 E_BUDGET，均无 value。两个从 Std9 原样拆出的字节定义另有 22 个独立案例（17 解码其中 11 错误，5 编码），新旧包在两核各 Source/checked IR 的 176 次实际运行完全符合独立 Python UTF-8 预期（非法输入使用独立明确字节偏移），新旧结果、步数及峰栈帧逐案一致。不是全部 Unicode/CSV 输入的数学证明、无界文件解析、速度基准、正式自动安装或跨平台能力证明。

可选：如果不想手工搜集五个依赖，请使用[按公开库坐标准备库和锁](../bind-public-library-stage-research/README.zh-CN.md)。它用原真实规划器选包并生成新的显式锁，不自动批准项目。

## 自己运行（公开 V180 本机学习工具）

先参照 [第一课](../../LEARN.zh-CN.md) 准备 V180 本机学习工具。只有 setup 实际通过后再继续。原构建依赖、2 GiB 资源下限和真实核验不变。如果已有实际准备好的 V180 学习目录，不需要重复构建。打开完整的本仓库根目录，使用当前源码和实际工具信息：

```bash
python3 -I -S -B learn.py --directory "$LEARN" tool-info
```

阅读返回中的 `bind_executable`、`attestation` 和对应证明 SHA-256，分别设置为下面的变量；不要猜路径或用 Bash 自带的 bind。假定 REPO 是本仓库的实际绝对路径。以下三个占位值由你从 tool-info 实际输出填入，不是固定路径，也不是审批。

```bash
export REPO=/absolute/path/to/Bind
export BIND=/actual/absolute/path/to/bind
export ATTESTATION=/actual/absolute/path/to/attestation.json
export ATTESTATION_SHA=actual_sha256_from_tool_info
WORK=$(mktemp -d)
cd "$WORK"
mkdir libraries
DEMO="$REPO/v24/bind-csv-pure-local-research"
cp "$DEMO/examples/main.bind" "$DEMO/examples/rules.bind" "$DEMO/examples/lock.json" .
cp "$DEMO/examples/"*.args.json .
cp "$DEMO/Bind.Bytes.Pure@1.json" "$DEMO/Bind.CSV.Stream.Portable@2.json" "$DEMO/Bind.CSV.Batch.Portable@2.json" libraries/
cp "$REPO/v24/bind-csv-stream-portable-research/Bind.UTF8.Portable@1.json" libraries/
cp "$REPO/v24/bind-v80-stdlib-sequence/library/Bind.Sequence@1.json" libraries/
"$BIND" project source-local plan --text-source main.bind --rules-text rules.bind \
  --library-dir libraries --library-lock lock.json --attestation "$ATTESTATION" \
  --attestation-sha256 "$ATTESTATION_SHA" --review review.json --directory "$WORK/accepted"
```

注意库锁是规范化 JSON 内容 SHA（不是格式排版原文件 SHA）。指南使用精确公开旧依赖文件，不修改旧源或锁。计划只检查源、库和独立规则；没有授予业务审批，没有建 Store。只有你查看并同意五条规则后，才取实际返回的 review_sha256 填入 REVIEW_SHA，再执行下面 start。它是此次新合成项目的明确接受，不可替其他人批准，也不自动改变旧项目：

```bash
export REVIEW_SHA=actual_review_sha256_from_plan
"$BIND" project source-local start --review review.json \
 --review-sha256 "$REVIEW_SHA" --accept-reviewed-rules --directory "$WORK/accepted"
```

成功后，新对象图保存在 accepted 内，使用实际 locator 和 Pin 运行：

```bash
"$BIND" project source-local run --locator accepted/locator.json --local-pin accepted/pin.json --args-file select-simple.args.json
"$BIND" project source-local run --locator accepted/locator.json --local-pin accepted/pin.json --args-file select-bad-csv.args.json
"$BIND" project source-local run --locator accepted/locator.json --local-pin accepted/pin.json --args-file select-medium.args.json
```

第一份应是 Ok，返回 ["c","d"]、["a","b"] 两行；第二份应是 CSVError，后块 UnexpectedQuote offset=3，不返回先解析的行；第三份是订单 1、128、256 三行（见 examples/independent.expected.json）。这些是合成数据，不是原用户生产订单。今后编辑实际程序应使用当前对象图和新 Pin，不是任意覆盖已接受程序的草案、锁或 Store。

有已验证 V169 正式工具的用户可用原 `project plan` / `project start` / `project run` 显式锁定路径，见上一版本指南，只需更换本例新 main 和新五包 lock。不能把正式与本机 Pin 混用，也不能自动升级旧工程。新库是原 Bind 源码组成；generator.py 输入旧 Std9、旧 Stream1、旧 Batch1 精确源，生成以上三个新包的同一规范化内容，先核对原源/版本再使用，不是 CSV 的 Python 运行时。

沿用原仓库许可。未改语言核心、权限、正式目录、旧包、旧批准。
