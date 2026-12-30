# 我已经用 GCC 12.2 编出了 bind-core，怎样继续开发？

先说结论：不必改语言、换 GCC 或修改旧工程的 Pin。使用 Bind **本地源码开发入口**，它会按原始冻结源码和你的工具链重新构建，并核对已有二进制。不同编译器的产物有独立的本地引擎身份，不能直接冒充官方预编译核心。

以下以 V121 公开源码目录为例。从干净的 Bind 仓库根目录开始，旧的编译产物保持原样。要求 Linux x86-64、本机可信的 GCC/G++、make、patch、zlib 开发头及静态库。先确认 GCC 路径；如果不是 /usr/bin/gcc-12 和 /usr/bin/g++-12，请换成实际路径：

```bash
/usr/bin/gcc-12 --version
/usr/bin/g++-12 --version
/usr/bin/gcc-12 -print-file-name=libz.a
```

## 1. 一次性确认本地核心

在 Bash 里执行下面的命令。把 OLD_CORE 改为你此前编译出的实际 bind-core 路径。WORK 必须是仓库外**尚不存在**的目录；已有同名目录不要覆盖。

```bash
SOURCE="$PWD/v24"
export PATH="$SOURCE/bind-public-cli-release-v121-next:$PATH"
OLD_CORE=/实际路径/build/bind-core
WORK="$HOME/bind-local-v121-demo"

mkdir "$WORK" && bind project source-local build \
  --source-root "$SOURCE" \
  --cc /usr/bin/gcc-12 --cxx /usr/bin/g++-12 \
  --directory "$WORK/local-core" \
  --expect-existing-core "$OLD_CORE" > "$WORK/build-receipt.json"
```

如果命令返回失败，先查看 build-receipt.json，停在这一步；不要继续创建项目。

成功意味着新构建的核心与旧文件**字节和长度完全一致**，且实际独立源码/IR 算例、步数和错误静态目标检查通过。旧文件没有被覆盖或直接拿来执行。原 Makefile 的 GCC14 默认值由上述明确参数正确覆盖，不用改源代码。

如果提示源码不一致，请使用干净的原始源码；如果旧二进制与重新构建结果不一致，不要强行改哈希。你可以保留旧二进制，另选全新的目录，去掉 `--expect-existing-core` 重建一个独立本地核心。新核心仍必须完整通过原检查，不能自动替换旧工程。若之前已通过本入口生成可信的 attestation 目录和构建回执，可以直接复用它们，不必每建一个工程重新编译。

## 2. 从普通文字和独立规则建立新工程

以仓库自带的两库区间合并练习为例，复制到自己的新目录。它是练习用例，不是你的业务批准。

```bash
EXAMPLE="$SOURCE/bind-v150-text-bootstrap/examples/locked-interval"
mkdir "$WORK/input"
cp "$EXAMPLE/main.bind" "$EXAMPLE/rules.bind" "$WORK/input/"
cp -r "$EXAMPLE/library" "$WORK/input/"
```

构建回执已经给出本地核心的验证 token。以下只读取成功回执，不手算哈希、不改 JSON、不执行其中的任何命令：

```bash
(
  set -e
  TOKEN=$(python3 -c 'import json,sys; r=json.load(open(sys.argv[1])); assert r.get("ok") is True; print(r["attestation_sha256"])' "$WORK/build-receipt.json")
  bind project source-local plan \
    --text-source "$WORK/input/main.bind" \
    --rules-text "$WORK/input/rules.bind" \
    --attestation "$WORK/local-core/attestation.json" \
    --attestation-sha256 "$TOKEN" \
    --library-dir "$WORK/input/library" \
    --package Example.ColdLocalInterval \
    --review "$WORK/review.json" \
    --directory "$WORK/project" > "$WORK/plan-receipt.json"
  python3 - "$WORK/plan-receipt.json" <<'PY'
import json, sys
r = json.load(open(sys.argv[1]))
assert r.get("ok") is True and r["approval_granted"] is False
print("独立规则：")
print(r["independent_rules_readable"])
print("确认规则确实符合要求后，再手动复制执行：")
print(r["start_command"])
PY
)
```

此时只生成审核材料，不创建已接受工程、不自动批准。阅读独立规则；确认明确预期结果确实正确，再复制终端打印的 start 命令。不要让程序自己生成期望结果并批准自己。对于你自己的业务，把示例换成独立编写的 main.bind / rules.bind 和需要的精确本地库即可；现有支持范围仍由原检查器决定。无需手写依赖锁、规则 JSON、图请求或手算 SHA。

新工程建立后，使用生成的 locator.json 和 pin.json。具体入口：

```bash
bind project source-local --help
bind project guide --route project/source-local/text/view
bind project guide --route project/source-local/text/commit
```

若以后单一同类型字面值编辑已经真实提交，但新 Pin 文件写入失败，请勿重试提交；使用错误回执中的恢复 locator 执行 `bind project source-local read --locator <恢复文件>`，只读确认真实提交版本。

## 已实测与未实测

- 本项目环境实际使用 GCC 14.2 独立构建；源码/IR 检查、两精确库新项目的原 Gate、同一 Store 的文字单字面值提交、提交后 Pin 冲突和真实恢复读取已验证。
- 本环境没有 GCC 12.2，**未实测 GCC 12.2**。你此前编译成功是你的机器上的实际情况；上述重建核对才验证准确产物身份。本入口用原编译选项（C++20/C11、-Werror 和原链接配置），不以关闭检查换取兼容。
- 本地源码路径目前只允许明确支持的普通纯、无角色锁定项目和单字面值编辑。不承诺任意 C/C++、本地 host、原生目标或全部高级特性；旧官方工程不能自动迁移。验证 token 来自你信任的本地构建过程，不是对陌生二进制或第三方回执的安全证明。实际独立算例也不代表所有输入已证明。
- 无安装清单时，guide 只说明真实注册的命令及帮助，不宣称已安装运行能力。
