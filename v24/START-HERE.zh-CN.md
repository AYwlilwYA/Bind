# 第一次接触 Bind：从零运行、写程序

**V153 当前有限实测工具链（独立最终导航通过）：** [导览声明修正与代表性复验](bind-v153-unified-toolchain/README.zh-CN.md)。修正四字段归组，不改解析器、上限或底层；目录105、1纯根检查、Gate1/保存后1次普通运行；O2两路径共4对象、2拒绝、3项旧控制、2新链接及4574原生结果，五项最终只读导航与14项本次事实均独立核验。匹配收据、13615实物文件核验通过；原 V152 导览 HOLD 与首次收据权限拒绝历史保留。V153 更新包、辅助脚本与说明已私下交付（尚未验证全新目录实际应用），V151 为已交付历史版本，无公开机器包或全语言成熟/性能声明。[十四项目标](docs/GOAL-MAP-V153.zh-CN.md)。

**V152 历史有限实际执行源码预览（导航 HOLD）：** [IPv6 与 signed i64 LLVM](bind-v152-unified-toolchain/README.zh-CN.md)；105目录、IPv6六入口原检查、合成 Gate8 与8次普通运行；signed20个对象、6拒绝、分开3项旧编译，10个真实新链接、22870条原生结果（安装与本机各11435）均核验。底层实际收据和13050实物文件通过，指南事实声明28>24导致实际投影 HOLD，native/start 未执行。当时稳定导航为已私下交付 V151；[原十四目标新增证据](docs/GOAL-MAP-V152.zh-CN.md)。无 V152 私下交付、公开机器包或性能优势宣称。

**V151 历史实测源码（独立实际核验，已私下交付的历史版本）：** [有限直接因果候选](bind-v151-unified-toolchain/README.zh-CN.md)。8例当前 source/IR 对照，6冲突2匹配，当前8/24关系解析匹配，其余16 UNKNOWN；唯一分离候选通过原 Gate8 和8例24/24关系，三项实际保守控制 UNKNOWN。候选未经接受，无新 Pin 或 CAS。最终收据、12476个实物文件、三项实际只读导航独立核验通过。V150 已私下交付，V151 已私下交付，无公开机器包。

**V150 历史独立实测** [工具范围](bind-v150-unified-toolchain/README.zh-CN.md)，最终收据与五项只读导航实际核验；V150 已私下交付且无公开机器包。一旦取得真实核验 V150，使用 `export BIND="$KIT/bind-public-cli-release-v150-next/bind"`，特别注意选择自己实际核验的版本。

**V149 历史独立实测** [工具范围](bind-v149-unified-toolchain/README.zh-CN.md)，最终收据及十项真实导航已独立核验，V149 已通过实际增量私下交付且无公开完整机器包。只有实际取得真实核验 V149 后，才将下方 BIND 设为 `export BIND="$KIT/bind-public-cli-release-v149-next/bind"`，执行安装核验与 doctor；下列已交付旧路径继续保留。

**历史 V148 实物已独立核验，尚未私下交付，也没有公开完整执行包。** 你若持有已交付 V147，仍按下列入口操作；取得真正核验 V148 后，按 [V148 当前 JSON Patch 与工具范围](bind-v148-json-patch-catalog/README.zh-CN.md) 先做安装核验，并仅将下方 BIND 设为 `export BIND="$KIT/bind-public-cli-release-v148-next/bind"`。

不需要先学 Python、C 或其他编程语言。先区分你手上有什么：

- **已有完整 Bind V146、V147、V148、V149、V150、V151 或已实际取得并核验 V153 Linux x86-64 工具包**（例如此前收到的完整包或按指定增量更新后的工具包）：可以继续下面第一节。
- **只在 GitHub 上下载了源码**：现在还没有公开的完整可执行工具包或 GitHub Release 资产。源码 ZIP 不是安装包；先看最后一节。不要照着下面命令在源码目录里运行，不要从其他版本拼凑一个假安装。

Bind 语言标准仍是 0.1。V146 / V147 / V148 / V149 / V150 / V151 / V153 是工具实现版本。当前简易路线仅面向已经核验过的 Linux x86-64 工具包；Windows 原生、Android 和其他系统尚不在此教程的验证范围。

## 1. 先让电脑说你好

用文件管理器解压真实工具包，打开该文件夹中的终端（终端就是输入命令让电脑执行的窗口）。以下每行复制后按回车，等待上一行结束。已交付的 V149 用 `export BIND="$KIT/bind-public-cli-release-v149-next/bind"`；仅在实际取得并核验 V153 后用 `export BIND="$KIT/bind-public-cli-release-v153-next/bind"`；实际取得核验 V151 后用 `export BIND="$KIT/bind-public-cli-release-v151-next/bind"`；实际取得核验 V150 后用 `export BIND="$KIT/bind-public-cli-release-v150-next/bind"`；旧 V147 用以下 V147 路径；如已取得真正核验 V148，请只把 BIND 那行换成 `export BIND="$KIT/bind-public-cli-release-v148-next/bind"`；此前交付的 V146 则使用 `export BIND="$KIT/bind-public-cli-release-v146-next/bind"`。

```sh
export PYTHONDONTWRITEBYTECODE=1
export KIT="$PWD"
export BIND="$KIT/bind-public-cli-release-v147-next/bind"
python3 "$KIT/verify-scoped-kit.py"
"$BIND" project doctor
```

需要 Python 3；若命令报错、核验失败或显示不是你所取得的核验版本（V146、V147、V148、V149、V150、V151 或 V153），请先停下，不修改清单、核心或文件来绕过检查。KIT 是当前真实工具包的目录，BIND 是里面的程序入口，之后不用每次输入长路径。

先查看示范程序和它的独立练习规则（只看，不建立工程）：

```sh
"$BIND" project new --standard bind-0.1 --template hello --describe
```

读过示范规则后，如果你确实接受它只作为自己的练习，再创建工程：

```sh
"$BIND" project new --standard bind-0.1 --template hello --directory "$HOME/bind-first-hello" --demo-policy hello-exact-v1
cd "$HOME/bind-first-hello"
"$BIND" project run
```

如果目录已经存在，请换一个尚不存在的新名字（创建命令与 cd 都换）。创建失败不要继续运行旧目录。结果中应看到 `hello bind`，这表示电脑确实执行了第一份示范程序，而不只是显示教程文字。其他字段是核验信息，第一次可以先不读。示范规则的接受不等于批准商业项目。

## 2. 自己写一个能算数的小程序

现在另建一个空练习文件夹，不要改工具包文件：

```sh
mkdir "$HOME/bind-my-first"
cd "$HOME/bind-my-first"
```

如果目录存在，另换一个新名字。用普通文本编辑器（不要用 Word）新建 `main.bind`，输入并保存：

```bind
def main(a: i64, b: i64) -> i64:
    if a < 0:
        return b
    return a + b
```

假设 b 是已有数量，a 是新增数量。a 为负数就不增加，否则相加。main 是函数名；函数像一个接收数据、交出结果的小盒子。i64 表示有范围的整数，if 表示“如果”，return 表示把结果交出去。空格缩进要照抄。

再建一个文件 `rules.bind`，单独写下你认为应该正确的答案，不要先看程序输出再抄答案：

```bind
case("negative", a=-2, b=5, expected=5)
case("zero", a=0, b=5, expected=5)
case("one", a=1, b=5, expected=6)
```

请电脑整理程序和规则：

```sh
"$BIND" project plan --text-source main.bind --rules-text rules.bind --review review.json
```

plan 是预览，还没有建立已接受工程。查看实际输出列出的规则；如果它们与你的三个正确答案一致，再复制输出里的完整 `start_command` 到终端执行。如果开头是 bind，就改成 `"$BIND"`，其余原样复制。start 会重新检查输入，并用原独立验证（Gate）实际核对每条规则。无需手写 JSON 或计算哈希。如果失败，请读错误并停下，不要改规则只为让程序通过。

成功后会有 `workspace.json`（工程所在位置）和 `pin.json`（当前已接受版本的票据）。它们由工具产生，而不是你手写。之后要修改程序，通过当前票据预览、复核、提交，得到新票据，而不是覆盖原票据。原始 main.bind 是初次草案，不会偷偷同步进已接受的对象图。

再新建 `input.bind`，填入：

```bind
args(a=1, b=5)
```

运行：

```sh
"$BIND" project run --pin pin.json --args-text input.bind
```

结果字段 `core.value` 应为 **6**。现在你亲手写完了第一个程序。全部练习无需手写 JSON、库锁或源码哈希。

这份文字练习在 [V144 第一次写 Bind 程序](bind-v144-docs/第一次写Bind程序.zh-CN.md) 曾经真实验证；当前 V147 保留普通入口；已有 V146 则用自己的当前 BIND。本页没有再次从空机器重放 V147。历史教程还有一个不改变答案的实际编辑练习，请保留开头设置的当前 BIND，不要把它换回旧版入口。

下一步：[多库和多文件入口](bind-v144-docs/START-HERE-V144.zh-CN.md)（历史 V144 验证） · [当前 V147 使用范围](bind-v147-unified-toolchain/README.zh-CN.md) · [双 CSV 报价实际研究示例](bind-two-csv-quote-example-research/README.zh-CN.md)（已有完整工具包后的进阶阅读，非已安装 job 命令）。

## 3. 如果你只有公开源码

仓库目前公开源码与历史更新器，不提供可直接下载安装的完整机器 Release 资产。V147/V149 已私下交付，V150 已私下交付。即使有 [V145→V146 增量更新器](bind-v146-scoped-checkpoint/README.zh-CN.md)，仍需要另行取得准确的完整 V145 和对应更新 ZIP，不能从空目录开始装。请勿把更新器当安装器。

**本机源码构建与首程序已实测：** [修正版 Bind 源码学习入口](bind-source-local-bootstrap-draft/README.zh-CN.md) 已有精确公开 Git 对象库补齐三个公开依赖后实际投影570项（含原97核心源）、GCC14.2 本机构建、独立兼容探针与实际 Hello 原 Gate2/运行。另一新合成两库工程 Gate3/CAS编辑、6次运行通过。尚未从全新 GitHub 克隆重放，仍非正式 V147 安装。请使用修正版最新公开脚本，不要使用旧 f0aa 脚本。

如果你是已经会自行编译的 Linux 开发者，可参考历史 V122 的明确本机源码构建路线。这个过程不是零基础安装教程，也不是把 V122 构建结果充当正式 V147：

1. 实际公开目录 `v24/bind-public-cli-release-v122-next/` 包含 [源码构建工具](bind-public-cli-release-v122-next/source_core_build.py) 和 [97项核心源码输入清单](bind-public-cli-release-v122-next/SOURCE-CORE-INPUTS.json)。真实源码需要 Linux x86-64、Python 3.11+、C11/C++20 编译器、make、POSIX shell、开发头、静态 zlib 库及编译链接工具。
2. 从你自己的真实源码 checkout 根目录运行 `python3 v24/verify-v122-source.py`，这个命令只核验原选定源码身份，不代表可执行安装或业务审批。核验失败就停下。
3. 历史 V122 工具注册了以下真实本机构建入口。示例假定 /usr/bin/gcc 和 g++ 是你的实际受信任编译器，且输出目录尚不存在：

```sh
export PYTHONDONTWRITEBYTECODE=1
export REPO="$PWD"
export BIND="$REPO/v24/bind-public-cli-release-v122-next/bind"
"$BIND" project source-local build --source-root "$REPO/v24" --cc /usr/bin/gcc --cxx /usr/bin/g++ --directory "$HOME/bind-local-core"
```

查阅返回的实际本机 attestation（构建证明）路径和准确摘要，按 [历史源码双库入门](bind-v116-source-local-text/README.md) 使用独立规则/显式库目录开始新的本机工程，或查阅 [真实 GCC12.2 历史验证与限制](bind-v115-source-local/GCC12-SOURCE-LOCAL.zh-CN.md)。本机工程和正式安装使用不同核心身份与票据，不允许替换或默默迁移。V148 或 V147 公开源码叠加目录不是完整安装或全新克隆已实测源码构建闭包，当前全新公开 checkout 的零基础一键安装尚未实测。本页不会承诺不存在的下载、一键安装或任意系统支持。

### 当前指南分页

分页时 `omitted_routes` 是本页之外的总条数（`total_routes - returned`），不是从当前 offset 到末尾的剩余条数。例如总17条，第一页 offset=0/returned=16/omitted=1，末页 offset=16/returned=1/omitted=16。判断结束用 `offset + returned >= total_routes`；否则按实际 returned 增加 offset，并核对各页 `full_topic_sha256` 相同。
