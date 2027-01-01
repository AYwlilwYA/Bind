# 不可变 Map 的差异、更新与撤销（Bind.Data.MapPatch@2）

这是一项 **纯值标准库源码**，不改 Bind 0.1 核心，也不替换原有的 `Bind.Data.MapPatch@1`。

## 为什么有它

设想两份库存表：原来有苹果、豆子和茶；新的库存记录减少了苹果、删除豆子、新增枣。过去调用 `apply` 时，需要手工填写每个键的旧值和新值。现在：

1. `plan(before, after)` 直接生成正向补丁和反向补丁；
2. `apply(before, forward)` 得到新库存；
3. `apply(after, reverse)` 恢复旧库存（从这次实际补丁生成的准确新值开始）。

这三个操作只处理值，不写数据库、不写文件、不提交程序，不授予权限。旧值检查覆盖补丁触及的键；它不是整个外部数据库的事务或全快照锁。业务上该不该修改库存，仍由独立业务规则决定。

## 接口

- `Bind.Data.MapPatch@2::plan<T>(before: Map<T>, after: Map<T>)`
  - `Ok` 包含 `forward` 与 `reverse` 两张同类型补丁表。
  - 每行含 `key`、`before`、`after`；旧值/新值是 `Some(value)` 或 `None`。
- `Bind.Data.MapPatch@2::apply<T>(base, changes)`
  - 与 @1 的原有 apply 定义完全相同；验证旧值、重复键、容量后，返回新 Map 或明确错误。

顺序：先按原 Map 键的顺序生成变更过的旧键（更新/删除），再按新 Map 键顺序加入仅存在于新 Map 中的键。反向补丁保持这一列表顺序，互换 before/after。

本版本的边界：两份 Map 各最多1024项，最多128条变更，发生变更的键最长128个 Unicode 字符。超界返回明确的 Error，不返回部分补丁。未变更的长键不受补丁键长度限制。

## 跟着实际通过的例子运行

这些是独立的示例源码和显式库锁，不包含已经运行过的 Store、Pin 或审批。把路径设置为你实际的 Bind 可执行文件（不要直接输入 Bash 的 `bind` 内置命令）。

在仓库根目录运行：

```sh
SRC="$PWD/v24/bind-map-patch-plan-library-research"
BIND=/absolute/path/to/bind
WORK="$(mktemp -d /tmp/bind-map-reconcile-demo.XXXXXX)"
cd "$WORK"
cp "$SRC/examples/main.bind" "$SRC/examples/rules.bind" .
"$BIND" project plan --text-source main.bind --rules-text rules.bind \
  --library-dir "$SRC/library" --library-lock "$SRC/examples/lock.json" \
  --review review.json
```

读完实际返回的独立规则和精确库锁，明确同意后，执行该命令给出的完整 `start_command`（保留实际 review SHA；这一步才会建立示例程序图）。

```sh
"$BIND" project run --pin pin.json --args-file "$SRC/examples/small-mixed.args.json"
"$BIND" project run --pin pin.json --args-file "$SRC/examples/medium-256-64.args.json"
"$BIND" project run --pin pin.json --args-file "$SRC/examples/changes-129.args.json"
```

第一个输入返回正向/反向清单以及完整更新和恢复的库存；第二个输入有256条库存、64次变更；第三个输入应该明确返回 `ChangeCapacity`。不要把输出理解成对真实库存的自动批准。

人和 AI 都可以从当前 Pin 查询程序图并修改对应稳定节点，文本是创建示例的可读入口，而不是要反复覆盖的大 JSON 程序文件。此库仍通过显式库目录和锁接入；尚未自动加入当前已封存的标准库目录。

## 如果使用源码自建的本地 Core

先按当前公开的源码自建说明得到实际 attestation 文件，再开一个新的示例目录，复制同样的 main.bind 和 rules.bind。这条路线会从实际库目录自动解析明确的 use，不把源码自建 Core 冒充正式安装：

```sh
LOCAL_BIND=/absolute/path/to/local/bind
ATTESTATION=/absolute/path/to/attestation.json
WORK="$(mktemp -d /tmp/bind-map-local-demo.XXXXXX)"
cd "$WORK"
cp "$SRC/examples/main.bind" "$SRC/examples/rules.bind" .
"$LOCAL_BIND" project source-local plan --text-source main.bind \
  --rules-text rules.bind --library-dir "$SRC/library" \
  --attestation "$ATTESTATION" --attestation-sha256 "$(sha256sum "$ATTESTATION" | cut -d ' ' -f1)" \
  --review review.json --directory accepted
```

查看独立规则并明确同意后，执行返回的完整 start_command；然后：

```sh
"$LOCAL_BIND" project source-local run --locator accepted/locator.json \
  --local-pin accepted/pin.json --args-file "$SRC/examples/small-mixed.args.json"
```

## 实测范围

- 原始独立 Core：13组 plan 参数及 @1/@2 各4组 apply 参数，42个实际 Source/独立 IR 结果均与独立字典模型一致；原有 apply 的四组实际结果和步数相同。
- 正式显式库锁路线与已有实际编译证明的本地 Core 路线：各5条独立规则和11组已接受 Pin 的实际运行，完整补丁/正向更新/反向恢复结果一致。未将本地运行认作正式机器码或正式安装。
- 首次把所有大输入期望写进规则文本时触发原 AST 节点上限。没有提高上限，而是将大体积用例作为实际保存 Pin 的独立运行；相同输入和独立期望仍保留。

具体实测只覆盖记录/i64、这些有限输入及明确的容量边界，不是任意类型或全输入正确性证明。@2 尚未正式纳入安装目录；文件中的版本号是包版本，不是语言核心版本。
[通过显式归档打包、接收和使用 @2](ARCHIVE.zh-CN.md)：真实原归档及消费工程验证通过，不是正式目录收录。
