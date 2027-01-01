# 只有 GitHub 源码：在 Linux 上先运行 Bind

**这是一条源码学习路线，不是正式 V153 安装。** 你会在自己的 Linux 电脑中构建本机核心，建立一个独立练习程序图，核对规则后运行 Hello, Bind!。GitHub 源码 ZIP 不等于完整可执行工具包。

请先读[零基础入门](../START-HERE.zh-CN.md)，特别注意 Bash 自带 bind 命令，不是 Bind 编译器。脚本使用真实程序路径，后续调用也必须使用真实 "$BIND"。

## 准备

- Linux x86-64、Python 3.11+、Git、GCC/G++（包括标准开发头）、make、sh、patch、zlib 开发文件和静态 libz。
- 编译建议另外至少准备 2 GiB 磁盘和 4 GiB RAM。下载体积随 Git 仓库历史增长，不能承诺固定值。
- 必须使用完整 Git 克隆，不能用 Download ZIP、浅克隆缺失历史对象或只获取部分 blob。
- 初次源码学习输出目录必须是全新且不存在的目录，不能位于源码仓库内部。

## 完整操作

复制以下 Bash 命令。任何一步失败先停止，不继续运行旧目录，也不修改源码校验以绕过失败。

~~~bash
set -eu
cd "$HOME"
git clone https://github.com/AYwlilwYA/Bind.git bind-public
cd "$HOME/bind-public/v24/bind-source-local-bootstrap-draft"
printf '%s  %s\n' \
  90377c487126c86c3defff1525c6d4efc125b27f44d81d2b2d59584f9ddfe000 bootstrap_bind.py \
  6f6d0693249c8e24951baf4c5a862905098c9504d1ff884354820b09b54a96ec BOOTSTRAP-SOURCES.json | sha256sum -c -
python3 -I -S -B bootstrap_bind.py \
  --checkout "$HOME/bind-public" --directory "$HOME/bind-learning" \
  --cc /usr/bin/gcc --cxx /usr/bin/g++
~~~

脚本从已有克隆的精确公共 Git 历史对象中读取源码，验证并提取到新目录，再执行原本机编译。它不会自动补下载缺失 Git 对象，也不会自动替你批准任何工程的规则。

脚本写入最初的练习草案 work/main.bind：

~~~bind
def main(message: text) -> text:
    return message
~~~

它是一个接收文字并返回同样文字的程序，不是伪造打印输出。请阅读脚本显示的两条独立练习规则，明确接受后才输入 ACCEPT。原工具真正接受规则、执行当前图后，应看到 Hello, Bind!。如果不确认，保留未接受草案；如果失败，看新目录中的 logs，不重复覆盖失败现场。

若只想验证和提取源码，不编译或执行，将最后一条命令改为（输出仍需全新目录）：

~~~bash
python3 -I -S -B bootstrap_bind.py \
  --checkout "$HOME/bind-public" --directory "$HOME/bind-source-preview" \
  --materialize-only
~~~

这只验证源码文件，不能当作程序已经运行。

## 继续操作已建立的图

如果完整脚本成功创建了练习，程序图位于 bind-learning/work/project/program.sqlite。不要直接修改它，使用实际本机 locator 和 Pin。设置真实入口：

~~~bash
export LEARN="$HOME/bind-learning"
export BIND="$LEARN/source/bind-public-cli-release-v145-next/bind"
export LOCATOR="$LEARN/work/project/locator.json"
export PIN="$LEARN/work/project/pin.json"
export PYTHONDONTWRITEBYTECODE=1
cd "$LEARN/work"
"$BIND" project source-local run --locator "$LOCATOR" --local-pin "$PIN" \
  --args-text "$LEARN/work/args.bind"
~~~

下一步去[零基础入门的源码学习章节](../START-HERE.zh-CN.md#6-只有-github-源码先走本机学习路线)，练习建立自己的算数图、通过真实 NodeID 修改一个节点、原规则接受后得到新 Pin。源码学习项目不是普通安装项目，必须使用自己的 locator/local-pin 路线；不能替换以前工具包的核心、Pin 或权限。

## 真实验证范围

已在全新公开 Git 完整克隆 cd265cb4 上使用 GCC14.2 真实构建本机核心。交互明确审阅两条独立示范规则后，原 Gate2 接受新 Hello 工程，并实际返回 Hello, Bind!。

同一独立源码学习环境另建算数图：原 Gate3 接受 r1，查询真实 12 个稳定身份，精确修改比较右侧节点的整数 0→1，原 Gate3/CAS 产生 r2，新 Pin 实际返回 6；旧 r1 Pin 被拒绝 E_STALE。进一步提出 1→2 候选，提交被独立规则 one 拒绝 E_VALIDATOR，无新 Pin，r2 仍返回 6。只验证该宿主与两份练习，不是正式 V153 安装或所有结构编辑、全语言能力。

[完整历史验证、原始源码范围及工程限制](DEVELOPMENT-HISTORY.zh-CN.md)保留原历史文档；其中过去尚未重放全新克隆的描述属于当时状态，不是当前实验结果。
