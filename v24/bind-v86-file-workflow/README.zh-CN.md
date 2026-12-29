# 普通 Bind 文件处理样例：库存 CSV 筛选（V86）

不需要写路径、调用或权限 JSON 就能操作一个已经批准的文件程序：

```sh
python approved_file.py --workspace project.ws --pin project.pin cases
python approved_file.py --workspace project.ws --pin project.pin run \
  --case normal --grant stdlib-stream --input 替换成明确输入.csv --output 新结果.csv
```

`bind` 已安装到 PATH 时直接使用；也可在 `--workspace` 前提供一次明确 `--bind /安装路径/bind`。上面的 `project.ws/project.pin` 必须是真实已有 Bind 0.1 工作区及当前 ProgramPin；本样例可以按下方命令独立新建一个合成测试项目。`cases` 只读列出已批准用例和端点要求，不发放权限；`run` 必须明确选择一个用例及授权类型。输入快照按实际用户指定的文件只读取得，精确与该批准用例的原始 bytes 一致才传给原 CLI；不同已批准用例即使参数相同也不能冒充所选用例。真正原 file Gate 与原宿主只负责独立验证和原子新文件发布，不覆盖已存在文件。输出为类型化结果且公布实际输出 hash；业务错误不生成新文件。不自动重试或清理已经发布的输出。没有把文件路径放入 Bind 程序图；无网络、无环境权限自动推导。

**重要限制**：当前原生标准文件工程只认可先独立批准的有限输入参数与完整文件 bytes。它并非可以直接处理任意新输入的成熟通用文件工作区。未知内容必须拒绝，不能用样例预期值虚构业务批准。原 ordinary detached mode 可实测显式授权文件调用，但不冒称数据通过已批准工作区 Gate。真实新业务批准由外部人/规则单独给出，绝不从程序本身推导。

## 样例业务

直接复用 V63 已存在、锁定的 `Bind.Config.Input@1`、`Bind.IO.InputCursor@1`、`Bind.IO.OutputCursor@1`、`Bind.Std@9`、V60派生例 `Example.InventoryCSV@1`，无新库、无新核心。读取UTF8 CSV，使用原类型 codec 将行变为 `active/id/note/quantity/status`，拒绝空/超长ID、重复ID、负数/超出1000000的数量、超出1024行，然后按active及最小数量筛选，保持原输入顺序和原字段，输出标准类型CSV。数量求和为0..1024×1,000,000范围。原库限定65536 bytes，explicit stdlib-stream仅原两项导入，没有其他宿主。展示144行样例是真实独立合成业务，不是用户生产任务；独立 Python csv.writer/reader 与域规则提前给出准确 expected result+file bytes，不从 Bind 运行推导。

## 复现（独立临时目录）

从冻结源码拷贝 `make.py`、`policy.py`、`approved_file.py`、`verify_live.py`、`verify_gate.py` 到新空工作区，创建 `library/fixtures/evidence/standard`。指定 `BIND_ROOT`（真实物理解包根）和 `BIND_CLI`（精确安装CLI路径的父目录），无需改源：

```sh
export BIND_ROOT=/path/to/verified/install
export BIND_CLI=bind-public-cli-release-v63-next
B="$BIND_ROOT/$BIND_CLI/bind"
python make.py
python policy.py
"$B" package-lock --package fixtures/app.json --package-entry filter --library-dir library --output fixtures/lock.json
"$B" init --standard bind-0.1 --package fixtures/app.json --package-entry filter --library-dir library --library-lock fixtures/lock.json \
  --workspace standard/project.ws --database standard/project.db --policy fixtures/policy.json --approved-spec-sha256 "$(cat fixtures/policy.sha256)" > evidence/standard-init.json
python -c 'import json; d=json.load(open("evidence/standard-init.json")); assert d["ok"]; json.dump(d["program"],open("standard/project.pin","w"))'
python approved_file.py --bind "$B" --workspace standard/project.ws --pin standard/project.pin cases
python approved_file.py --bind "$B" --workspace standard/project.ws --pin standard/project.pin run --case normal --grant stdlib-stream --input fixtures/inputs/normal.csv --output standard/new.csv
```

独立合成样例的 `policy.py` 并非生产业务的批准工具。CLI实际建立的原工作区保存全部独立策略判据，runner仅透传已有approved case args，始终要求用户明确grant与端点。未授权内容、选错用例、错授权、已有文件、输入symlink拒绝。Native standalone 需要明确原宿主 grant，不自动扩大批准范围。工具是外围Python工作流，不是新语言命令，实际业务由 Bind 普通对象执行。原file核心是现有 V44，因为它独立实现这组明确能力。保持原旧版本和政策不变。
