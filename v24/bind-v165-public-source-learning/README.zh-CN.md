# 从零开始使用 Bind：公开 V165 源码、本机构建与图编辑

> 这里使用真实公开的 V165 CLI 源码与本机自行编译、认证的运行核心。已从完整公开 Git 克隆实际构建，使用 GCC/G++ 14.2 实际编译，并通过 Hello、两数相加和双库图编辑练习。它不是正式安装工具包，也不能假定支持正式版的所有操作。

## 1. Bind 是什么？

Bind 的程序主体是**图**，不是某个文本文件。你第一次可以用简短文字写一个程序；电脑把它变成函数、输入端口和节点的图。之后找到具体节点，提出一处修改，原有独立规则通过后才更新图。

例：输入 5 和 1，通过减法节点，返回 4。你不必重写函数，更不必让 AI 重写程序数据库。每个接受的版本有一个 Pin（版本身份）。修改时需要正确的当前 Pin；旧 Pin 不可用来继续修改现有图。

这里从完全没有编程基础开始。只需跟着下面的步骤做。

## 2. 安装自己电脑所需工具

需要 Linux x86-64（Windows 可用 WSL2 Linux），Python 3.11+、Git、GCC/G++、make、sh、patch、zlib 开发头文件和静态库。Git 克隆完成后，给构建目录所在分区额外留至少 2 GiB。建议 4 GiB 内存。本次实际使用 GCC/G++ 14.2，不能保证其它编译器版本全部兼容。

Bash 自己也有叫 `bind` 的键盘设置命令，它不是 Bind 编译器。运行 `type -a bind` 查看；下文统一使用真正的可执行文件路径变量 `"$BIND"`。不要裸写 bind 或去卸载 Bash。

## 3. 一次构建，得到你的第一个程序

在普通可写目录中打开 Linux 终端。完整克隆公开仓库，不使用浅克隆或 Source ZIP。已存在同名目录时另选新目录。

```bash
set -eu
ROOT="$(pwd -P)"
git clone https://github.com/AYwlilwYA/Bind.git "$ROOT/Bind-public"
SOURCE_COMMIT=8514e4fbfc12fdf97076f83c45dd6bf4ffa392bf
git -C "$ROOT/Bind-public" rev-parse "$SOURCE_COMMIT^{commit}" "$SOURCE_COMMIT^{tree}"
df -h "$ROOT"
TOOLS="$ROOT/Bind-public/v24/bind-v165-public-source-learning"
python3 -I -S -B "$TOOLS/projector.py" \
  --checkout "$ROOT/Bind-public" \
  --directory "$ROOT/Bind-learning-v165" \
  --cc /usr/bin/gcc --cxx /usr/bin/g++
```

第一条固定的 Git 提交和第二条树应分别为 `8514e4fbfc12fdf97076f83c45dd6bf4ffa392bf` 与 `ecfc7202e49836327eba31eec78bac9d07c51581`。构建脚本始终核对这些固定公开 Git 对象；不会把将来的任意 main 当已验证的 V165。

脚本会提取公开源码，用本机 GCC 编译核心，并显示 Hello 的两条独立规则：输入问候语就返回同样的文字；输入空字符串就返回空字符串。**阅读实际显示的规则**，同意才输入 `ACCEPT`（不同意直接停止）；这只接受你新建的这个练习，不为其他业务授权。成功时显示 `Hello, Bind!`。

目录说明：

- `source/`：只包含确定来自公开 Git 源码的工具；
- `work/local-core/`：你本人电脑构建并认证的核心；
- `work/project/`：已接受的 Hello 程序图；
- `logs/`：真实构建、审核、运行的输出。

出现 STOP、依赖缺失、磁盘不足、Git 对象缺失，先停止。补齐真实依赖、空间或完整 Git 对象，保留目录和日志，用另一个不存在的目录重试。不要改哈希、伪造官方清单或覆盖失败项目。

## 4. 再运行一次 Hello

```bash
BIND="$ROOT/Bind-learning-v165/source/bind-public-cli-release-v165-next/bind"
WORK="$ROOT/Bind-learning-v165/work"
"$BIND" project source-local run \
  --locator "$WORK/project/locator.json" \
  --local-pin "$WORK/project/pin.json" \
  --args-text "$WORK/args.bind"
```

这是运行已经接受的图。源文字草案 `work/main.bind` 不是接受后的权威程序。想修改程序应当查实际节点并走局部提案，而不是把文件当成旧式编译器每次覆盖。

## 5. 你自己写一个程序

现在写一个两数相加的程序。这是一个真实验证过的练习。 `def main` 定义一个名为 main 的函数；a、b 是两个输入，i64 表示整数；`return` 后面的表达式是输出。独立规则事先写明输入和你期望的结果。

```bash
D="$ROOT/Bind-my-first"
mkdir "$D"
cd "$D"
cat > add.bind <<'EOF'
def main(a: i64, b: i64) -> i64:
    return a + b
EOF
cat > rules.bind <<'EOF'
case("two_numbers", a=2, b=3, expected=5)
case("zero", a=0, b=7, expected=7)
EOF
printf '%s\n' 'args(a=2, b=3)' > args.bind
ATT="$WORK/local-core/attestation.json"
ASHA="$(sha256sum "$ATT" | cut -d' ' -f1)"
"$BIND" project source-local plan \
  --text-source "$D/add.bind" --rules-text "$D/rules.bind" \
  --library-dir "$WORK/libraries" --attestation "$ATT" \
  --attestation-sha256 "$ASHA" --review "$D/review.json" \
  --directory "$D/project" > plan.json
python3 - <<'PY'
import json, hashlib
p=json.load(open("plan.json"))
assert p["ok"] and not p["approval_granted"]
assert hashlib.sha256(open("review.json","rb").read()).hexdigest()==p["review_sha256"]
print(p["independent_rules_readable"])
PY
```

你应看到 2+3→5、0+7→7。确认规则是你真正希望的结果后，执行下一步：

```bash
H="$(python3 -c 'import json;print(json.load(open("plan.json"))["review_sha256"])')"
"$BIND" project source-local start \
  --review "$D/review.json" --accept-reviewed-rules --review-sha256 "$H" \
  --directory "$D/project" > start.json
"$BIND" project source-local run --locator "$D/project/locator.json" \
  --local-pin "$D/project/pin.json" --args-text "$D/args.bind" > run.json
python3 -c 'import json;print(json.load(open("run.json"))["core"]["value"])'
```

你会得到 `5`，两条独立规则都实际运行通过。想测试别的输入可以编辑 args.bind 再运行；这不会改变程序图。想改变程序本身，下一节学习如何通过稳定节点做小提交。以后自己的规则、程序、需求由你确定，而不是从程序已有输出抄出期望值。

## 6. 下一步：真实双库库存练习

另一个独立练习：[用 get / put 更新真实类型的列表、字典和记录](typed-inventory.zh-CN.md)，实际256行库存、64次更新，原容器保持，闭合字段拼错静态拒绝。

学习版可以使用原公开 MapPatch 与 Data.Index 两库。下面的脚本是固定合成工程测试，不用于自动批准你的真实业务规则：

```bash
python3 -I -S -B "$TOOLS/smoke.py" \
  --checkout "$ROOT/Bind-public" \
  --learning "$ROOT/Bind-learning-v165" \
  --directory "$ROOT/Bind-warehouse-smoke" \
  --synthetic-test
```

它创建独立的库存工程，使用两个精确公开库，检查正常、错误、256 条库存与 64 次修改等独立规则；再查询真实局部图和身份，改单个比较节点，重验规则，使用新 Pin 并拒绝旧 Pin。

当前 V165 这条真实公开源码路线已经跑完 43 个实际命令，7 条原独立规则在原图及修改后分别全部通过；稳定比较节点 N15 保持身份，比较从 < 0 改为 <= 0，零这个未被原规则覆盖的输入的业务结果真实改变。错误修改被原规则拒绝。这个例子只证明相应有限行为，不是任意输入的全自动正确性。

你自己开发时，必须写自己的独立预期，不从程序输出反推业务规则，也不使用合成测试自动批准真实工程。

## 7. 已知边界

此学习版不发放官方安装身份；它使用明确认证的本机核心、local locator 和 local Pin。正式安装 V165 的最新普通结构定位、自动已安装目录、锁定流程修复、某些原生输出等不自动属于这里。需要正式安装的功能返回 E_INSTALL 或 E_SCOPE 是正确拒绝。完整工具的设计方向另见 [当前工具](../../CURRENT-TOOLS.md) 和 [语言参考](../../LANGUAGE-REFERENCE.md)。

[运算、赋值、循环及有限结果的完整可运行速查](arithmetic-control.zh-CN.md)。
