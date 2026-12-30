# 用 GCC/G++ 12.2 从源码开始写 Bind 小程序

如果你的机器已经有 GCC 12.2，不必为了使用 Bind 把它升级到 GCC 14，也不应把现有正式工程的 core 指向自己编译的二进制。用原来的 `project source-local` 路线建立一个新的本机开发工程：它使用同一 Bind 0.1、原库锁、原独立业务规则和原 Gate/CAS，但拥有自己的真实本机 core 身份与 Pin。

**实测范围：** Debian 12 的真实官方 `gcc-12`/`g++-12` 版本 `12.2.0-14+deb12u1`（上游 12.2.0）在 Linux x86-64 Debian 13.7 宿主上直接执行。使用宿主 glibc 2.41、binutils 2.44、zlib 1.3.1 等系统依赖，不是完整 Debian 12/Bookworm ABI 复现，也不等于任意同版本编译器、Windows、Android 或你的整台机器。源码无需修改；实际成功不代表所有输入或全部原生后端已经覆盖。

## 1. 准备工具和真实源码

需要 Linux x86-64、可执行的 GCC/G++ 12.2（C11/C++20）、Python 3、make、POSIX shell、汇编器/链接器、C/C++ 开发头和静态 zlib 开发库。使用从可信来源安装/取得的编译器及开发依赖。先看真实版本：

```sh
/usr/bin/gcc-12 --version
/usr/bin/g++-12 --version
```

如果你的真实路径是 `/usr/bin/gcc`、`/usr/bin/g++`，或你自己准备了经验证的编译器目录，用其真实路径。不要用伪造版本的包装脚本。不要将旧正式安装的 core 替换成这个新文件。

获取已验真的 V136 工具目录及原 97 个源码输入。下列路径针对真实 V136 安装；若使用公开源码 checkout，先确保它具备原 [`source_core_build.py`](../bind-public-cli-release-v122-next/source_core_build.py) 所需的完整源码和运行依赖（见[历史本机开发说明](../bind-v115-source-local/README.md)）；单独下载本页或一个 Python 文件并不是完整工具链。

```sh
export KIT=/path/to/verified-v136-kit
export BIND="$KIT/bind-public-cli-release-v136-next/bind"
export CC=/usr/bin/gcc-12
export CXX=/usr/bin/g++-12
python3 "$KIT/verify-scoped-kit.py"
mkdir my-local-bind
cd my-local-bind
```

真实构建源位于 `$KIT/bind-v130-source-build-inputs`。若使用已具备原 97 行的公开 checkout `v24`，也可选择它作为 `--source-root`；不修改源码哈希清单来强行通过。新输出目录 local-core 不能已经存在：

```sh
"$BIND" project source-local build \
  --source-root "$KIT/bind-v130-source-build-inputs" \
  --cc "$CC" --cxx "$CXX" --directory local-core
```

本次实测直接执行的是同一真实原 `source_core_build.py`，由原项目入口调用的未修改构建函数完成。它核对全部97个源码、使用原 V55 源码链及 Makefile、真正编译，再运行三个独立算术测试的源码和独立 IR，并确认错误目标被拒绝。成功返回本次真实的 `attestation_sha256`，这个本机描述符只用于你明确选择并信任的实际本机构建，不是签名、官方二进制证明或业务批准。不同构建可以产生不同二进制与描述符；绝不要照抄别人的实际 SHA 当作自己的结果。

## 2. 写程序和独立的业务规则

创建 `main.bind`（这是 Bind 文本表示，不执行 Python）：

```python
use("Bind.Interval.I64@1::measure", "measure_intervals")

def billable(subtotal: i64) -> i64:
    if subtotal < 0:
        return 0
    return subtotal

def main(items: Param("measure_intervals", "items"), subtotal: i64) -> Record(amount=i64, measure=Returns("measure_intervals")):
    return {"amount": billable(subtotal=subtotal), "measure": measure_intervals(items=items)}
```

这里真实使用 `Interval.I64@1` 的区间长度计算，它又依赖真实 `Ordered.I64@1`。在本机源码模式下仍需要选定精确库文件所在的目录，但不需要手写 library lock。V136 另外具有已安装普通文本的自动目录准备 (`project plan`)；不能把它当成本机模式已经支持自动选目录，二者保留各自的真实权威。

创建 `rules.bind`。这些是独立合成练习预期，不能替代你自己的业务批准。要求独立写出负数收费归零，以及整数半开区间的并集长度；不要从程序实际输出反推规则。

```python
case("negative-special", items=[], subtotal=-7, expected={"amount":0,"measure":{"case":"Ok","value":0}})
case("zero-adjacent", items=[{"start":1,"end":4},{"start":4,"end":8}], subtotal=0, expected={"amount":0,"measure":{"case":"Ok","value":7}})
case("one-disjoint", items=[{"start":0,"end":2},{"start":5,"end":8}], subtotal=1, expected={"amount":1,"measure":{"case":"Ok","value":5}})
case("overlap-nine", items=[{"start":2,"end":8},{"start":5,"end":13}], subtotal=9, expected={"amount":9,"measure":{"case":"Ok","value":11}})
case("positive-eleven", items=[{"start":1,"end":3},{"start":6,"end":9},{"start":12,"end":13}], subtotal=11, expected={"amount":11,"measure":{"case":"Ok","value":6}})
case("negative-other", items=[{"start":4,"end":9},{"start":7,"end":11}], subtotal=-2, expected={"amount":0,"measure":{"case":"Ok","value":7}})
```

真实 V136 安装中的原双库示例目录就是这两份经验证的同字节库。把实际构建返回的 `attestation_sha256` 填入下面命令中的变量，或者在独立核对本次实际构建信息后，用 `sha256sum local-core/attestation.json` 读取真实摘要（不手算、不自造）。

```sh
ATTESTATION_SHA=$(sha256sum local-core/attestation.json | cut -d ' ' -f1)
"$BIND" project source-local plan \
  --text-source main.bind --rules-text rules.bind \
  --library-dir "$KIT/bind-v150-text-bootstrap/examples/locked-interval/library" \
  --attestation local-core/attestation.json --attestation-sha256 "$ATTESTATION_SHA" \
  --package Example.RecoveryBilling --entry main \
  --review review.json --directory project
```

真实计划将从所选库的 `use` 闭包生成明确锁，产生原独立规则审阅文件及实际 `start_command`。此时还没有批准或已接受工程。独立确认全部预期并核对本机描述符、库锁、候选检查后，才运行实际返回的 `start_command`；如果 `bind` 不在 PATH，将命令开头换成 `"$BIND"`，完整保留其它参数。不要自行生成 review token；实际命令会包含 review 路径、实际 review SHA、显式 `--accept-reviewed-rules` 和新的工程目录。成功的原 Gate 创建新工程及 `project/pin.json`，不是迁移任意旧工程。

## 3. 运行、预览修改、真正小提交

创建 `input.bind`：

```python
args(items=[{"start":2,"end":8},{"start":5,"end":13}], subtotal=9)
```

```sh
"$BIND" project source-local run \
  --locator project/locator.json --local-pin project/pin.json --args-text input.bind
"$BIND" project source-local text view \
  --locator project/locator.json --local-pin project/pin.json \
  --definition Example.RecoveryBilling@1::billable --output change.bind
```

真实结果为 `amount:9, measure:Ok(11)`。在新导出的 `change.bind` 中只把比较 ` < 0` 改成 ` < 1`，保留其余图身份标记。这个小改动在以上独立要求下仍正确，先预览：

```sh
"$BIND" project source-local text preview \
  --locator project/locator.json --local-pin project/pin.json \
  --definition Example.RecoveryBilling@1::billable --text-file change.bind \
  --review change-review.json --next-pin project/pin2.json
```

独立核对候选与原业务规定，确认后运行实际返回的 `commit_command`，同样使用实际返回的完整参数。如果真实原 Gate 成功，才会出现 `project/pin2.json`，这是同一个 Store 的新版本。原 `project/pin.json` 保留旧版本；提交回执中的 `head_program` 才是实际接受的新 Pin，`base_program` 是旧 Pin；预览没有新 head。

```sh
"$BIND" project source-local run \
  --locator project/locator.json --local-pin project/pin2.json --args-text input.bind
```

使用旧当前 Pin 会得到 `E_STALE`。如果再把阈值改成 `<2`，用当前 r2 Pin 创建独立新预览及尚不存在的 review/next-Pin 路径，原业务 Gate 会发现 subtotal=1 的用例不符合独立规则，返回 `E_VALIDATOR`，旧 r2 不变，不产生新 Pin。如果你确实想改变业务要求，必须走独立明确的规则审阅，不从程序输出反推批准。若回执显示接受后 Pin 写入未确认，先根据真实返回的恢复 locator 只读核对，不要盲目重跑提交。

## 4. 具体实测结果和未验证范围

- 官方 Bookworm 签名 Release、精确 SHA256 Packages 索引以及六个精确 `.deb` 均经核验，只提取到独立目录，未安装系统包或替换系统 GCC14。真正 C11/C++20 编译和执行成功，C++ 使用真实 GCC12 前端、C++12 headers 和 libstdc++ 静态库。
- 原97个输入全部原样，实际原构建耗时约84.3秒，生成不同本机 core；三个独立源码/IR兼容探针及错误目标拒绝全过。系统头并未完整独立锁定，故不声称全系统可复现。
- V136 原 CLI 真正使用该本机 attestation，原独立六规则 Gate6 新建 r1，原稳定文本 Gate6/CAS 到同一 Store r2；1,458 原稳定节点全部不变，唯一源码变化为一个整数常量0→1。原 policy、engine、库锁与历史保持。
- 两个版本各6次真实可读参数运行；另两版本各6次实际源码与独立 checked IR 执行，12对值、步数和 checked IR 一致。验证脚本先错误地把稳定标准图直接交原 core，得到实际 `E_SCHEMA`；后有一处测试脚本函数名错误，均保留失败证据，随后仅改测试接线为原有精确 source→wire lowering，所有实际检查通过。没有改产品源码、重复提交或降低原 Gate。
- 真实旧 Pin 拒绝 `E_STALE`、错误业务 `E_VALIDATOR`，未产生 r3；新试验 Store 原字节保持。实际 V136 全部6,979选件前后验真一致，原正式 GCC14 core 未改。没有测试用户自己系统的完整 ABI、原生后端、host/provider 或旧工程自动迁移，没有提供编译器、core/二进制、私有实际 Store 或通用安全证明。

原公开[源码本机开发](../bind-v115-source-local/README.md) 与[普通 V136 已安装文本流程](../bind-public-cli-release-v136-next/RELEASE-V136.md)继续保留各自适用范围；本页补充的是实际 GCC12.2 本机开发实测，不修改旧底层标准或批准契约。
