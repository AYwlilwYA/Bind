# 双 CSV 报价：Bind 0.1 示例（源码研究版）

订单表有编号、数量；报价表有编号、单价、运费和描述。`app/main.bind` 就是真正的业务程序，`check/main.bind` 是独立核验程序：从**同样的两份原始 CSV 字节**重新检查每条结果、金额、错误顺序。`0007` 和 `7` 是不同的文本编号，不会转换成同一个整数。只在完整 `Ok` 被核验为真时独占写入 JSON；错误无报告。程序与检查器共享现有底层 CSV 解析器，并非两个独立解析器。

本例源码不是已安装的 `bind project job`，不是任意 CSV/Excel/PDF 工具，不处理真实客户或网络数据。已有 V145 Linux x86-64 scoped toolkit 的普通 locked 工程及源码研究工具 `v24/bind-ordinary-value-job-research/{job_service.py,file_guard.py,job_definition.py}`。这三个原始外围工具须精确为 6cfdfc977e0218bd8c302133e14c82887edbba82381ce763822e3d5579b4bae5、1bb3c337d829bff51c06c047a4669dae97c99f377f8d8a0975952715b4e69bd5、131b82e14eb40cf7eca4809abd66c2d58ba9e647a4860cb22461e977f76d4354，无需安装新核心。其他系统或仅源码构建不是这条原始 scoped 工具链认可的身份，尚未在本例验证。

## 1. 准备你自己的工作目录

将这些源码和样例复制到独立本地目录，保留 app/、check/、orders/、quotes/ 相对位置，另建空 reports/、contract/、app/libraries/、check/libraries/。在仓库已有原创库或原 V145 真实安装包中取得以下原始精确库文件，按同名放入相应库目录，不手改锁或复制未知版本。相对仓库路径（V145 工具包中去掉开头 `v24/`）：

- `v24/bind-v111-stdlib-csv-contract/library/Bind.CSV.Contract@1.json` → app/libraries，原 SHA20462f571e23aad9d693fe95ab28b3e60aaf286ca488fdd7c334a5748fdd5a36
- `v24/bind-v109-stdlib-csv-header/library/Bind.CSV.Header@1.json` → app/libraries 和 check/libraries，原 SHA7f95ca4de9195e26890c41745d4a3fc5512b1074c59f46c75d1e947097db8626
- `v24/v15-standard-library/stdlib/Bind.Std@9.json` → app/libraries 和 check/libraries，原 SHA5e5892f2fb0796284a59fe86fa95af7b5a9bd55972ba03e3310e7425e7e39d32
- `v24/bind-v133-stdlib-table-alignment/library/Bind.Table.Alignment@1.json` → app/libraries，原 SHAfc3ab488e49d06ef2324a42d383cd2cfbb5993c1bfb5be3c0f3cc144f8193b69
- `v24/bind-v112-stdlib-table-key-integrity/library/Bind.Table.KeyIntegrity@1.json` → app/libraries，原 SHA45f028580274b39a0a68e81d7f7427c7996e4af80b28a4e656d0369c209eafcc

`app/rules.bind`、`check/rules.bind` 是独立的合成测试规则草案，需由你逐条审阅。它们不是已有批准或授权文件；两组未纳入规则的新输入仍由独立程序真正核验。

## 2. 用原项目入口建立两个新工程

下面是现有 V145 文档的普通文本建工程命令组合；本例实际研究先用原始文本形成器+真实库解析器形成包，再以原 `bind init` 分别接受两个独立合成工程。以下从零进入普通 `project plan/start` 的字面命令在本例未另行完整重放，不应宣称新的安装或验证路径。在真正使用前阅读原 V145 入门文档及上面源码研究工具 README。

```sh
export PYTHONDONTWRITEBYTECODE=1
cd app
bind project plan --text-source main.bind --rules-text rules.bind \
  --text-package Example.QuoteJoin --text-entry join_quote --review review.json \
  --library-lock library.lock.json --library-dir libraries
```

读完独立规则后，仅在自己明确同意的情况下执行原工具实际输出的 `start_command`，使用原实际 workspace.json 与 Pin。返回父目录，在 check/ 异常情况不要照搬旧 Pin，另建工程：

```sh
cd ../check
bind project plan --text-source main.bind --rules-text rules.bind \
  --text-package Example.QuoteIndependent --text-entry verify_quote_files --review review.json \
  --library-lock library.lock.json --library-dir libraries
```

同样阅读并明确审核，执行原工具真实输出的命令。保证两个工程各自的当前实际 `workspace.json`、`pin.json` 与 `job.bind` 相符；若原工具输出文件名不同，使用实际生成的路径，重新审核定义。不要手造 Pin、Store、审核摘要或将旧项目迁移至新策略。原 profile/engine/权限护栏不可绕过。

## 3. 原研究工具只读审核，独立接受，再处理文件

从任务目录执行（`KIT` 为你的实际经过校验的 V145 安装包路径，`JOB_SERVICE` 为上面的研究源码真实路径）：

```sh
( set -C; env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 /usr/bin/python3 -I -S -B "$JOB_SERVICE" review \
  --kit "$KIT" --definition "$PWD/job.bind" > contract/review.json )
```

原审核只读，不代表批准。阅读两份原项目实际源码、规则、当前 Pin、要求及合同；原 README 有从 `review_only` 回执独占保存未批准合同的真实示例。不要从别人的摘要复制批准。由你本人明确同意**确切**合同时，使用实际 `contract_sha256` 与自己保存的未批准候选。只处理明确选择的合成文件：

```sh
env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 /usr/bin/python3 -I -S -B "$JOB_SERVICE" run \
  --kit "$KIT" --definition "$PWD/job.bind" \
  --contract "$PWD/contract/job.contract.json" --approved-contract-sha256 '<你的实际审核摘要>' \
  --accept-independent-review --file "orders_bytes=$PWD/orders/orders.csv" \
  --file "quotes_bytes=$PWD/quotes/quotes.csv" --output "$PWD/reports/base.json"
```

同一内容和权限审核的任务可以选择明确的新文件（例如 `orders/qty5.csv`，新的缺席报告名）；原始业务规则/版本改变则必须重新走原要求。不要覆盖原结果、删除 SQLite 附属文件或假冒批准。错误无报告。`requirements.md` 给出完整有限合成业务范围，真实独立 Gate 和有限测试并不是普遍正确性证明。

### 研究验证边界

原有独立合成例上已真实通过应用的13条原 Gate、独立验证器的37条原 Gate；后者含20个应接受与17个错误结果对照，另两个保留新输入不在原 Gate。以上五项原始库与三段研究工具源码均已在公开仓库中独立核对其精确身份。

在真实 V145 安装包中，以原文本形成器和真实库解析器形成包并由原 `bind init` 分别建立两个合成工程；原研究工具审核并显式接受研究合同后，已独立复核两次真实文件到报告：基础订单总额9347分（4347分及5000分），同一程序、同一独立验证器、同一合同换用此前未列入 Gate 的数量5订单，总额11945分（6945分及5000分），之前报告保持不变。第三次独立复核的真实运行选择非法数量文件，原程序返回 `orders/CELLS`，独立验证器认可该错误，实际状态为 `VALIDATED_ERROR_NO_REPORT`、`published:false`，没有生成第三份报告，先前两份报告的字节和文件身份均未改变。没有把真实客户数据或生产授权用于该实验。

报告是普通 JSON，不是 Excel/PDF。原研究服务内部真实执行源码和独立 checked IR 两条路径并核对完整结果；服务返回的执行证据摘要不是两份内层原始回执。这里只提供自有源码、规则草案和合成 CSV，不包含真实 Store、Pin、合同、审核回执、二进制或任何私有路径。上述公开源码从零 `project plan/start` 命令组合在本例未另行完整重放，不声称全新安装入口已验证。
