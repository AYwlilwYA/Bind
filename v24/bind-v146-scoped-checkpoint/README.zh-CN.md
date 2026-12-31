# Bind 当前工具链：从 V145 增量更新（Linux x86-64）

如果你已经解压了此前收到的完整 V145 工具链，不必再下载整包。此次更新包只有 **7,154,965 字节（约 7.15 MB）**，复用原目录中的 9,634 个已验证文件，新建一套完整的当前工具链。Bind 语言仍是 0.1；内部发行标识为 V146。

需要 Linux x86-64、Python 3、`sha256sum`，以及支持 Linux 原子不覆盖重命名的文件系统。旧工具链之外另留约 700 MB 磁盘空间。不要把更新目标设成旧目录，也不要提前创建目标目录。

## 1. 校验下载

把这两份下载文件放在同一个目录，并进入该目录的 Linux 终端：

- `Bind-V145-to-V146-Scoped-Checkpoint.zip`
- `scoped_checkpoint_v145_to_v146.py`

以下命令在一个 shell 中依次执行；任何一步报错即停止。

```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1

ZIP="$PWD/Bind-V145-to-V146-Scoped-Checkpoint.zip"
HELPER="$PWD/scoped_checkpoint_v145_to_v146.py"
ZIP_SHA=3b2108cd776577faaf0ccebe44c03ebffa76d8fcba3c13552dba1b286ade6dda

printf '%s\n' \
  "$ZIP_SHA  $ZIP" \
  "36f852de87a5dfd5393c3b4a62603f02b88e9952a4d7dc0a003a9cce3d257b63  $HELPER" |
  sha256sum -c -
```

## 2. 验证并安装

下方假设以前解压得到的目录是 `$HOME/Bind-V145`。如果放在其他位置，**只修改 OLD 这一行**为你的真实 V145 目录（不是 ZIP 文件）。新的 `Bind-Current` 将位于同一父目录，且必须不存在。更新不会覆盖旧工具链。

```sh
OLD="$HOME/Bind-V145"
NEW="$(dirname "$OLD")/Bind-Current"

test -d "$OLD"
test ! -e "$NEW"
test ! -L "$NEW"
export TMPDIR="$(mktemp -d /tmp/bind-checkpoint.XXXXXX)"

python3 -I -S -B "$HELPER" apply \
  --base "$OLD" --archive "$ZIP" --update-sha256 "$ZIP_SHA" \
  --verify-only --target "$NEW"

python3 -I -S -B "$HELPER" apply \
  --base "$OLD" --archive "$ZIP" --update-sha256 "$ZIP_SHA" \
  --target "$NEW"
```

第一条仅验证，不安装；第二条在校验通过后新建工具链。无需解压增量 ZIP、重新编译核心或重下 V145。遇到 `E_INSTALL` 不要尝试绕过、覆盖或删除旧工具链；先核对旧目录是否为原版 V145 及下载校验值。

## 3. 使用当前工具链

```sh
python3 -I -S -B "$NEW/verify-scoped-kit.py"
BIND="$NEW/bind-public-cli-release-v146-next/bind"

"$BIND" project doctor
"$BIND" project guide --topic start
"$BIND" project guide --topic goal
"$BIND" project guide --topic native
"$BIND" compile --help
```

安装校验应报告 9,662 个原选定文件，整个新工具链共 9,668 个文件。普通项目入口和原不带优化选项的编译路径保留。显式 `-O` 优化是有限的已验证标量范围，另需匹配的 Linux 系统 Python 及 LLVM 19.1.7 依赖（精确库路径和文件身份由工具链核验；仅同版本号不保证匹配），不要求你安装它才能使用普通工具。目标观察也以独立规则和实际已验证范围为准；指南中的发行收据是已完成测试记录，不等于再次执行。

旧目录及项目、审批、Pin 不自动复制或迁移。请保留原项目的权威记录；这个更新只安装工具链，不提交任何业务修改。原许可证随工具链保留。
