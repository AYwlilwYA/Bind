# Bind 0.1：从公开源码使用结构查询和表达式编辑

程序本体是带稳定身份的图，而不是文本文件。已有项目直接查询相关定义、节点、端口；仅提交相关结构修改，使用实际当前 Pin 和独立业务规则。

如果刚开始，请先看 [V167 从零开始的公开源码教程](../bind-v167-public-source-learning/README.zh-CN.md)。该入口已经从完整公开 Git 全新本机构建并实际验证。不要使用 Bash 自带的 bind 命令；以下 BIND 必须是实际工具的绝对路径。

## 获取 V168 的本机源码

V168 的局部结构查找和闭合根表达式修改，已从完整公开 Git 获取源码、真实 GCC/G++ 14.2 新建本机核心并实际复验：查找 23 条、表达式 31 条操作（包括正确拒绝）。没有正式安装、原生或主机授权。投影器不复制数据库或安装权限。

Linux x86-64/WSL2、Python 3.11+、完整 Git、GCC/G++ 14.2、make、sh、patch、zlib 开发头文件和静态库。使用真实终端并预留至少 2 GiB 编译空间。

~~~bash
set -eu
export PYTHONDONTWRITEBYTECODE=1
ROOT="$(pwd -P)"
REPO="$ROOT/Bind-public"
LEARNING="$ROOT/Bind-learning-v168"
if [ ! -d "$REPO/.git" ]; then
  git clone https://github.com/AYwlilwYA/Bind.git "$REPO"
else
  git -C "$REPO" pull --ff-only
fi
TOOLS="$REPO/v24/bind-v168-public-source-learning"
python3 -I -S -B "$TOOLS/projector.py" --checkout "$REPO" \
  --directory "$LEARNING" --cc /usr/bin/gcc --cxx /usr/bin/g++
BIND="$LEARNING/source/bind-public-cli-release-v168-next/bind"
ATT="$LEARNING/work/local-core/attestation.json"
LIB="$LEARNING/work/libraries"
test -x "$BIND"
test -f "$ATT"
~~~

已有真实 V167 本机证明时，可以使用同样已复验的旧核心路线：投影器改用 `--materialize-only`，ATT 指向实际已有的认证文件。原 97 个核心构建输入未变，不自己构造认证文件，不重用旧数据库身份。任何 STOP 保留日志并按真实依赖或空间要求修正。

## 精确修改一个表达式

从 [图编辑进阶：比较表达式改成已有函数调用](EXPRESSION.zh-CN.md) 开始。这个练习由五个合成模块、两份公开纯库组成，先根据独立规则建立图，再从当前图查实际根节点及函数端口，提出两个小候选。错误业务候选即使类型检查通过，也必须被原 Gate 拒绝。正确的候选只修改指定根，原根身份保留；其两个旧内部节点退役，新节点获得身份。只用实际返回的新版 Pin，不读取或改写整份程序文件。

仅支持已实现的明确结构和闭合根类型范围；查询不会授予修改权限，也不代表任意表达式、所有输入或业务逻辑已证明。所有样例都是独立合成练习，不能充当真实业务批准。

正式 V168 工具也已经相邻全新安装并独立复验（22,419 文件）；如果持有该精确工具包，请使用 [当前工具指南](../../CURRENT-TOOLS.md)。此公开源码练习仍是独立本机认证路线，不代表正式安装能力。
