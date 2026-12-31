# Bind.Data.MapPatch@1：先核对旧值，再一次产生新的 Map

这是普通 Bind 0.1 的**外部源库**，用于库存或配置的有界批量修改。它不是 V153 已安装目录新增项：V153 已验证的当前目录仍为 105 项；本目录是独立公开源码研究，不提供机器安装包。

## 怎样使用这条规则

每条 change 有 `key`、`before`、`after`。以库存为例：先要求旧库存/修订号精确匹配，再产生新值。如果最后一项已经被别人改过，整个调用返回类型化 `Error(kind,index,key)`，不返回部分 Map。不存在不是零、空字符串或空列表。不同 Unicode 规范形式按精确文本区分，不替用户做归一化。

- `None → Some(value)`：原键必须不存在，加入值。
- `Some(old) → Some(new)`：旧值必须精确一致，替换。
- `Some(old) → None`：旧值必须精确一致，删除。
- 拒绝重复键（不把两个修改当顺序事务）、None→None 空修改条目（空批次允许）、缺失键、冲突或容量越界。

限制：初始和最终 Map 最多 1024 项，批次最多 128 条，每条修改的键最多 128 个 Unicode 标量（不另限制未修改的旧键，仍受原核心资源上限），最终容量按整个批次净结果核对。错误包括 BaseCapacity、ChangeCapacity、KeyCapacity、Duplicate、EmptyChange、ExpectedAbsent、Missing、Conflict、ResultCapacity。纯值成功返回带完整类型见证的 Map；错误返回独立 Sum 分支及位置，不是外部数据库事务或并发 CAS。未声称 O(1)、任意泛型或 native。

## 当前实测

原 V153 既有工具和真正原始核心，不新增原语：

- 四个具体根：`apply_i64`、`apply_text`、`apply_list`（i64 列表）、`preview`（quantity:i64、revision:i64、status:text 库存记录）。每个实际原 check / translate / 独立 check-ir，真实 schema5、2 个可达函数、231 条指令；总 12 条静态命令。
- 冻结独立模型 38 例，真实 source/独立 IR 各一次共 76 次，20 个 Ok、18 个 Error，完整类型、结果、错误位置、步数和峰值帧一致。最多 13,361 steps（128 条修改），峰 2 帧。包括零值、空文字/列表、i64 边界、Unicode 128/129 字符、1024/1025 Map、128/129 修改、容量优先级、反向变更和重复键。反向变更是本例显式构造的独立测试，不是通用 diff 工具实测。
- 实际库存例 256 项、64 次修改：成功 6,961 steps；最后一项旧值冲突在 index 63 返回 Error，3,534 steps，不返回部分 Map。
- 另在**新合成普通锁定工程**中，以明确单独审核的 7 条规则执行真实原 Gate7，并以实际接受的 r1 Pin 执行 7 次普通保存后 source 解释运行（4 Ok/3 Error），完整嵌套核心结果均与原 Gate 和上述历史独立 IR 对照一致。没有再次执行独立 IR。无生产授权、外部副作用或任意 FFI。新库仍未安装进 V153 目录，无性能计时。

## 文件及复现

`library/Bind.Data.MapPatch@1.json` 是库，`Example.InventoryMapPatch@1.json` 是四根应用，`library.lock.expected.json` 是精确内容锁（不授予权限）。`fixtures.json` 是独立模型冻结全38例；`policy.draft.json` 是从预期中选出的7条**未批准的合成规则**（不含已接受工程、Pin、密钥或数据库）；`args.json` 是 medium 示例。生成器同时具备独立 Python 预期模型和源料生成，只产生自己的新目录，不运行 Bind。仅有源码时，可复现模型和精确源文件：

```sh
set -eu
sha256sum -c SOURCE.sha256
MODEL="$PWD/reproduced-map-patch"
python3 -I -S -B generate_and_oracle.py "$MODEL"
cmp SOURCE.sha256 "$MODEL/SOURCE.sha256"
```

`MODEL` 事先必须不存在。上述是源料生成验证，不是 Bind 运行或自动业务批准。

### 已有真实核验 V153 工具包

从本公开研究目录执行。把 `KIT` 设为你真正取得并验证的 V153 工具包绝对路径；源码 ZIP 不能替代工具包。先读整个 `policy.draft.json` 的7条规则，确认独立输入/预期符合你的**合成练习**。下面仅在你独立审阅且接受这份合成规则后执行，禁止把预览或库锁当作授权。

```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1
export BIND="$KIT/bind-public-cli-release-v153-next/bind"
python3 "$KIT/verify-scoped-kit.py"
"$BIND" project doctor
SRC="$PWD"
RUN="$HOME/bind-map-patch-demo"
sha256sum "$SRC/policy.draft.json"
printf '仅在你已独立审核并接受上述合成练习规则时，输入其完整 SHA256：'
read -r APPROVED_SHA
test -n "$APPROVED_SHA"
mkdir "$RUN"
"$BIND" init --standard bind-0.1 \
  --package "$SRC/Example.InventoryMapPatch@1.json" --package-entry preview \
  --library-dir "$SRC/library" --library-lock "$SRC/library.lock.expected.json" \
  --policy "$SRC/policy.draft.json" --approved-spec-sha256 "$APPROVED_SHA" \
  --workspace "$RUN/workspace.json" --database "$RUN/project.db" > "$RUN/init.json"
python3 -I -S -B - "$RUN" <<'PY'
import json, sys
from pathlib import Path
r=Path(sys.argv[1])
x=json.loads((r/'init.json').read_bytes())
assert x['ok'] is True and x['status']=='initialized'
assert x['head_program']==x['program'] and x['head_program']['revision']==1
with (r/'pin.json').open('x') as f:
    json.dump(x['head_program'], f, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
PY
"$BIND" run --workspace "$RUN/workspace.json" --pin "$RUN/pin.json" --args-file "$SRC/args.json"
```

必须使用不存在的 `RUN`；任何核验或 Gate 失败都停住查看原因，不修改规则以绕过检查，不拿历史测试的批准或 Pin 继续。源库已验证的实际入口是这种外部 package/library-dir/lock 路径，未声称普通目录自动发现本库。完整 run 结果含核心的 `value`、steps 等；不要把已接受头与旧 Pin 混淆。用户真实库存规则需要独立编写与审阅，不复用这份合成规则为任何生产批准。
