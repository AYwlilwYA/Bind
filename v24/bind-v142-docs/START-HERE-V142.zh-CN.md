# Bind V142：从空目录写本机多库程序，以及图形小提交

语言仍为 **Bind 0.1**。本目录的两个待验收增量是：在真实当前安装的目录中让本机源码开发从显式 `use(...)` 自动准备准确库依赖，以及修正实际 Chromium 启动时两个前端脚本错误。当前安装清单只证明选件身份；具体实测范围以匹配当前清单的 `SCOPED-RECEIPT.json` 和 `project guide` 实际事实为准。没有匹配收据时，只说明当前路由和源码存在，不宣称实际通过。原底层标准、原十四目标、业务规则、旧安装及 Pin 不自动迁移。

## 从零写第一个 Bind 程序

先选自己已经验真的完整当前范围工具目录与真实编译器。普通已安装路线和本机重新编译路线不同；不要把自己编的 core 覆盖到旧安装。真实本机 GCC/G++ 12.2 可以用于原97项源码构建；此前独立原构建在 Debian13.7 / glibc2.41 宿主上验证真实 Debian `12.2.0-14+deb12u1`，不是用户完整机器或完整 Bookworm ABI 证明。

```sh
export KIT=/path/to/verified-v142-kit
export BIND="$KIT/bind-public-cli-release-v142-next/bind"
python3 "$KIT/verify-scoped-kit.py"
"$BIND" project doctor
"$BIND" project guide --route project/source-local/plan
mkdir my-local-bind
cd my-local-bind
"$BIND" project source-local build \
  --source-root "$KIT/bind-v130-source-build-inputs" \
  --cc /usr/bin/gcc-12 --cxx /usr/bin/g++-12 --directory local-core
```

用你真实编译器的路径；需要 Linux x86-64、C11/C++20、make、Python3、系统开发头、链接器和静态 zlib。当前已安装普通路线无需重新构建 core；本机路线明确使用自己的真实本机描述符，不自动继承正式安装的身份或批准。

创建 `main.bind`（是 Bind 文本表示，不执行 Python）：

```python
use("Bind.Interval.I64@1::measure", "measure_intervals")

def billable(subtotal: i64) -> i64:
    if subtotal < 0:
        return 0
    return subtotal

def main(items: Param("measure_intervals", "items"), subtotal: i64) -> Record(amount=i64, measure=Returns("measure_intervals")):
    return {"amount": billable(subtotal=subtotal), "measure": measure_intervals(items=items)}
```

另写 `rules.bind`。这些是独立合成练习预期，不是你真实业务批准；根据自己的需求独立审阅，不从程序输出反推规则。

```python
case("negative-special", items=[], subtotal=-7, expected={"amount":0,"measure":{"case":"Ok","value":0}})
case("zero-adjacent", items=[{"start":1,"end":4},{"start":4,"end":8}], subtotal=0, expected={"amount":0,"measure":{"case":"Ok","value":7}})
case("one-disjoint", items=[{"start":0,"end":2},{"start":5,"end":8}], subtotal=1, expected={"amount":1,"measure":{"case":"Ok","value":5}})
case("overlap-nine", items=[{"start":2,"end":8},{"start":5,"end":13}], subtotal=9, expected={"amount":9,"measure":{"case":"Ok","value":11}})
case("positive-eleven", items=[{"start":1,"end":3},{"start":6,"end":9},{"start":12,"end":13}], subtotal=11, expected={"amount":11,"measure":{"case":"Ok","value":6}})
case("negative-other", items=[{"start":4,"end":9},{"start":7,"end":11}], subtotal=-2, expected={"amount":0,"measure":{"case":"Ok","value":7}})
```

本机构建原来就返回实际 `attestation_sha256`；明确核对本次真实构建描述符并读取它的实际摘要，不手工编造。

```sh
ATTESTATION_SHA=$(sha256sum local-core/attestation.json | cut -d ' ' -f1)
"$BIND" project source-local plan \
  --text-source main.bind --rules-text rules.bind \
  --attestation local-core/attestation.json --attestation-sha256 "$ATTESTATION_SHA" \
  --package Example.RecoveryBilling --entry main --review review.json --directory project
```

这里省略 `--library-dir` 与 `--library-lock`。在有真实认证当前安装的情况下，原目录解析 `Interval.I64@1` 与传递依赖 `Ordered.I64@1`，使用已安装 V37 做一次**仅依赖选择的分离预检**，不在这个预检执行业务、批准或建立 Store；真正的本机候选检查、独立规则和原 Gate/CAS 都走你明确提交的实际本机 core。清单也不会授权执行。

另一真实自有纯库示例 `Bind.Table.Alignment@1` 会带入 `Bind.Table.KeyIntegrity@1`，可参考原 [V136 表格练习](../bind-public-cli-release-v136-next/RELEASE-V136.md)。纯源码预览没有当前安装清单时不能诚实地自动识别目录，仍要显式提供本机所选准确 `--library-dir`；显式 lock 还需要目录。无 `use` 的本机路线仍须显式目录，普通已安装原无 `use` 路线不变。

真正计划成功后才会产生原 `review.json` 与确切 `start_command`。在明确审核全部独立业务规则、候选、锁与本机构建身份后，复制实际返回的完整命令；若 `bind` 不在 PATH，保持其余实际参数不变，仅将开头改为 `"$BIND"`。不要自己写 review token、源 JSON、policy JSON 或猜 Pin。原 Gate 全部通过才创建 `project/locator.json` 和 `project/pin.json`。任何尚未确认的结果都不是接受。

新计划在审阅文件旁拥有 `.bind-catalog-review-…` 私有依赖阶段。其名字绑定原审阅路径及来源记录，记录原安装目录、库的准确字节与身份、原 lock、实际本机构建等。不要移动、替换或手工输入其内部路径，不能绕过其原 review 直接 start。源、规则、依赖、安装、构建或阶段变化时重新计划。已有 review/阶段不会被覆盖；如主动删除未接受 review 再计划，可能分配独立新阶段，原阶段保留。故障可能留下未接受阶段或尚未接受的工程部分；不要把部分数据或未确认 Pin 当成成功。原提交确实持久后若输出发布失败，按实际原恢复定位只读核查，不要盲目重跑。原有独立权限和核验没有变化。

创建 `input.bind`：

```python
args(items=[{"start":2,"end":8},{"start":5,"end":13}], subtotal=9)
```

```sh
"$BIND" project source-local run --locator project/locator.json --local-pin project/pin.json --args-text input.bind
"$BIND" project source-local text view --locator project/locator.json --local-pin project/pin.json \
  --definition Example.RecoveryBilling@1::billable --output change.bind
```

此例独立预期 `amount:9, measure:Ok(11)`。在导出的 change.bind 只改 `< 0` 为 `< 1`，保留其余稳定节点标记。先真正预览，再确认实际返回的 `commit_command`；同一 Store 的原 Gate/CAS 通过才生成新 Pin。

```sh
"$BIND" project source-local text preview --locator project/locator.json --local-pin project/pin.json \
  --definition Example.RecoveryBilling@1::billable --text-file change.bind \
  --review change-review.json --next-pin project/pin2.json
# 独立核对后运行实际返回的 commit_command
"$BIND" project source-local run --locator project/locator.json --local-pin project/pin2.json --args-text input.bind
```

`base_program` 是旧实际 Pin；`head_program` 才是确认接受后的当前新 Pin。旧 Pin 不覆盖。原业务 rule 的 subtotal=1 用例会拒绝进一步改成 `<2`；这不是建议改变业务批准。当前本机路线不授原生编译、host/provider、原正式工程迁移或自动批准。

## 现在写一个可修改的程序（实际浏览器图形工作台）

原 Graph 练习仍与本机源码开发隔离，是用户明确审阅接受的合成示例，不是生产业务。先看规则、新建全新 Graph 目录，然后从终端打开本机网页：

```sh
"$BIND" project new --template graph --describe
# 只有明确接受原四条练习规则后才执行：
"$BIND" project new --standard bind-0.1 --template graph --directory "$HOME/bind-first-graph" --demo-policy graph-four-cases-v1
python3 "$KIT/bind-public-cli-release-v142-next/studio.py" --workspace "$HOME/bind-first-graph/workspace.json" --port 0
```

先只读浏览实际函数、节点、块、准确稳定 PortID。图形剪贴板保存程序内部结构模板，不等于访问操作系统任意系统剪贴板。选择明确源节点/块，目标位置和参数连接必须明确。仅在你确实授权自己的原 Graph 工程编辑时，结束只读服务并用真实 `--allow-graph-commit` 启动：

```sh
python3 "$KIT/bind-public-cli-release-v142-next/studio.py" --workspace "$HOME/bind-first-graph/workspace.json" --allow-graph-commit --port 0
```

实际操作是选择原结构，Ctrl+C/Ctrl+V 或对应图内按钮，按界面选择目标和明确稳定端口绑定，预览、独立确认。原规则与 Gate/CAS 决定是否接受；错误绑定或业务失败不能被强行发布。逆向编辑是明确的新草案、新 Gate、新版本，不是无审阅自动回滚。两个启动脚本修正仅是浏览器启动时 DOM 选择与顶层命名冲突，不扩大写入、运行、宿主或任意编辑权限；没有跨系统剪贴板、任意视觉桌面或所有 Graph 功能的证明。真实当前浏览器结果应以匹配当前实际安装的验收收据为准。

## 其他原路线

- [普通已安装文本与自动依赖](../bind-public-cli-release-v136-next/RELEASE-V136.md)；旧显式目录和源码树路线继续可用，不混成同一个已有权威。
- [原普通入门及文件/编译范围](../bind-v93-workflow-guide/FIRST-STEPS.zh-CN.md)，当前真实导览 `project guide --topic start` / `--topic graph` / `--topic library`，精确参数用 `--route` 与该命令 `--help`。
- 更新只使用真实新安装，不移动旧已接受项目的绝对定位、旧 Pin 或旧 core，不从候选输出反推批准。独立附加 C/目标源码版本不等于完整当前物理工具链；不宣称任意 C/Linux/Windows/Android 或系统全兼容。
