# Bind 0.1：从公开源码使用结构查询和表达式编辑

程序本体是带稳定身份的图，而不是文本文件。已有项目直接查询相关定义、节点、端口；仅提交相关结构修改，使用实际当前 Pin 和独立业务规则。

如果刚开始，请先看 [V167 从零开始的公开源码教程](../bind-v167-public-source-learning/README.zh-CN.md)。该入口已经从完整公开 Git 全新本机构建并实际验证。不要使用 Bash 自带的 bind 命令；以下 BIND 必须是实际工具的绝对路径。

## 获取 V168 的本机源码

V168 当前新增的局部结构查找和闭合根表达式替换已经在真实公开 Git 投影与 V167 全新本机构建的核心组合中实际复验通过（查找 23 条、表达式 31 条操作，含正确拒绝）。这不是 V168 重新编译核心，也不是正式安装。此投影器不伪造安装身份、不复制项目数据库。要使用现成的真实本机认证核心，先按 V167 教程得到自己构建的 attestation.json，再在完整 Git 仓库运行新的公开投影器。未构建本机核心的使用者先走已经全新验证的 V167 构建路线。

~~~bash
set -eu
ROOT="$PWD"
REPO="$ROOT/Bind-public"
LEARNING="$ROOT/Bind-learning-v168"
TOOLS="$REPO/v24/bind-v168-public-source-learning"
# 如果 REPO 不存在，先完整 git clone；已有仓库请正常获取公开最新提交
python3 -I -S -B "$TOOLS/projector.py" --checkout "$REPO" \
  --directory "$LEARNING" --materialize-only
BIND="$LEARNING/source/bind-public-cli-release-v168-next/bind"
ATT="$ROOT/Bind-learning-v167/work/local-core/attestation.json"
LIB="$LEARNING/work/libraries"
test -x "$BIND"
test -f "$ATT"
~~~

如果旧本机编译目录不同，请设置 ATT 为实际已有本机证明的位置，不手工构造证明。V168 的 97 个核心构建输入没有改变；新的投影仍采用原核心执行机制，并且明确无正式安装、原生或主机授权。若希望重新本机构建，新的投影器仍保留原 Linux x86-64 + GCC/G++ 14.2 + 真实终端和 2GiB 空间要求；V168 新版本完整默认构建实测需另行验证。

## 精确修改一个表达式

从 [图编辑进阶：比较表达式改成已有函数调用](EXPRESSION.zh-CN.md) 开始。这个练习由五个合成模块、两份公开纯库组成，先根据独立规则建立图，再从当前图查实际根节点及函数端口，提出两个小候选。错误业务候选即使类型检查通过，也必须被原 Gate 拒绝。正确的候选只修改指定根，原根身份保留；其两个旧内部节点退役，新节点获得身份。只用实际返回的新版 Pin，不读取或改写整份程序文件。

仅支持已实现的明确结构和闭合根类型范围；查询不会授予修改权限，也不代表任意表达式、所有输入或业务逻辑已证明。所有样例都是独立合成练习，不能充当真实业务批准。

正式 V168 工具也已经相邻全新安装并独立复验（22,419 文件）；如果持有该精确工具包，请使用 [当前工具指南](../../CURRENT-TOOLS.md)。此公开源码练习仍是独立本机认证路线，不代表正式安装能力。
