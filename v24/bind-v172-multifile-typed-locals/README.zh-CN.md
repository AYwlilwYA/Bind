# Bind 多模块：明确变量类型，而不牺牲图编辑

在创建一个程序图时，可以给变量明确标注类型。比如一份报价软件的两个模块：

```bind
# pricing.bind：按客户等级给出折扣百分比
def discount_rate(level: i64) -> i64:
    rate: i64 = 0
    if level >= 2:
        rate = 10
    return rate
```

```bind
# settlement.bind：计算实际应付金额
def net_amount(price: i64, quantity: i64, customer_level: i64) -> i64:
    net: i64 = price * quantity
    net = net - div(net * discount_rate(customer_level), 100)
    return net
```

两种写法都保持正常 Bind 图语义。**第一次给 rate 或 net 指定 i64 后，以后每次给它赋值也要通过原类型检查器。** 若让 rate 接收布尔/整数不匹配的值，或让 net 接收文字，创建候选图时会得到 E_TYPE。不会悄悄丢掉注解、转为 Any 或等运行后才发现。

目前支持第一次在函数最外层初始化的 i64、bool、text、unit 局部变量；原函数后续普通写入、被支持的复合赋值和分支写入沿用相同类型。暂不支持在嵌套块新声明类型、无初始值、任意泛型局部注解；未纳入的隐式算术辅助语法仍明确拒绝（请用原有明确函数）。这不是新标准、新原语或新权限。底层是原来的图、类型检查器与独立规则。你无需自己写辅助函数或给它起名字。

## 1. 使用真正的工具

**先看命令名：Bash 自带 bind 内建命令，不是本编译器。** 使用真实可执行文件绝对路径 "$BIND"。

这份教程使用源学习路线：Linux x86-64/WSL2、完整 Git、Python 3.11+、GCC/G++ 14.2；编译分区至少 2 GiB 空闲。先打开一个可写工作目录的终端。

```bash
set -eu
export PYTHONDONTWRITEBYTECODE=1
ROOT="$(pwd -P)"
REPO="$ROOT/Bind-public"
if [ ! -d "$REPO/.git" ]; then
    git clone https://github.com/AYwlilwYA/Bind.git "$REPO"
else
    git -C "$REPO" pull --ff-only
fi
V168="$ROOT/Bind-learning-v168"
V169="$ROOT/Bind-learning-v169-for-v172"
V172="$ROOT/Bind-learning-v172"
python3 -I -S -B "$REPO/v24/bind-v168-public-source-learning/projector.py" \
    --checkout "$REPO" --directory "$V168" --cc /usr/bin/gcc --cxx /usr/bin/g++
python3 -I -S -B "$REPO/v24/bind-v169-local-signature-recipe/projector.py" \
    --checkout "$REPO" --directory "$V169" --materialize-only

# 读取包含本次精确源码覆盖的真实公开提交；投影工具会核验每个 Git blob。
OVERLAY_COMMIT="$(git -C "$REPO" log -1 --format=%H -- v24/bind-v172-multifile-typed-locals/current-v172-source-overlay)"
test -n "$OVERLAY_COMMIT"
python3 -I -S -B "$REPO/v24/bind-v172-multifile-typed-locals/projector.py" \
    --checkout "$REPO" --base-projection "$V169" \
    --overlay-commit "$OVERLAY_COMMIT" --directory "$V172"

BIND="$V172/source/bind-public-cli-release-v169-next/bind"
ATT="$V168/work/local-core/attestation.json"
LIB="$V172/work/libraries"
PRACTICE="$REPO/v24/bind-v172-multifile-typed-locals/examples/quote"
type -a bind
test -x "$BIND"
test -f "$ATT"
```

已经拥有自己真实 V168 本机核心证明时，可以跳过重复核心编译，将 ATT 指向它实际产生的 attestation.json。V169 基础投影必须是完整精确、未改写的源码目录；若以前使用生成了缓存或修改文件，就重新创建一个新的 V169 投影目录，不删除自己的项目。新 V172 投影应在新目录中生成。

这里的 513 个源码文件来自已公开的精确 V169 Git 基础源码和随后精确覆盖。核心的 97 个真实构建输入没有变化，使用原有本机核心证明。没有正式安装包、宿主能力、原生权限或自动业务批准。查看其他路线见[当前工具](../../CURRENT-TOOLS.md)。如果任何校验失败，停下来查看错误，不要伪造 attestation。

## 2. 创建第一个四模块报价程序

复制公开的合成练习（两个模块是上面的计算逻辑，第三个模块通过真实标准库查询商品价格，第四个入口模块连接起来）：

```bash
D="$ROOT/Bind-quote-practice"
mkdir "$D"
cp "$PRACTICE/"{modules,catalog,pricing,settlement,app,rules}.bind "$D/"
cd "$D"
cat pricing.bind settlement.bind app.bind
less rules.bind
```

按 q 退出 less。rules.bind 是独立的业务目标，不是程序自己的结果。规则示例：单价 100，买 3 件，等级 2 有 10% 折扣，应付 270；单价 99×3=297，整除折扣 29，应付 268；商品不存在或数量非法返回 -1。练习还有其他明确结果。

```bash
ASHA="$(sha256sum "$ATT" | cut -d' ' -f1)"
"$BIND" project source-local plan --module-manifest modules.bind \
    --rules-text rules.bind --library-dir "$LIB" \
    --attestation "$ATT" --attestation-sha256 "$ASHA" \
    --review review.json --directory "$D/project" > plan.json

python3 - <<'PY'
import json,hashlib
p=json.load(open('plan.json'))
assert p['ok'] and not p['approval_granted'] and not p['workspace_created']
assert hashlib.sha256(open('review.json','rb').read()).hexdigest()==p['review_sha256']
print(p['module_mapping'])
print(p['complete_lock'])
print(p['independent_rules_readable'])
PY
```

这个步骤只检查候选和创建审阅说明，不接受任何业务规则。看清实际独立规则后，**仅当你确认这些是本练习要的规则**，再执行：

```bash
H="$(python3 -c 'import json;print(json.load(open("plan.json"))["review_sha256"])')"
"$BIND" project source-local start --module-review --review review.json \
    --review-sha256 "$H" --accept-reviewed-rules --directory "$D/project" > start.json
LOC="$D/project/locator.json"
PIN="$D/project/pin.json"
"$BIND" project source-local check --locator "$LOC" --local-pin "$PIN"
```

这两个文件由真正的 Bind 工具建立；Pin 是当前已经接受的程序版本。

## 3. 亲自运行一次

准备一个数据输入（这是业务输入，不是程序图）：

```bash
cat > quote-input.json <<'JSON'
{"rows":[{"key":"basic","value":100},{"key":"plus","value":99},{"key":"zero","value":0}],"sku":"basic","quantity0":3,"level0":2}
JSON
"$BIND" project source-local run --locator "$LOC" --local-pin "$PIN" \
    --args-file quote-input.json > quote-result.json
python3 -c 'import json; print(json.load(open("quote-result.json"))["core"]["value"])'
```

预期结果是 270。这里输入商品编号、商品价格、数量和会员等级，由程序图调用价格库、折扣模块和结算模块，不需要手动改图文件。

## 4. 如果修改类型会怎么样？

在一个**新的未接受练习目录**中，尝试把 pricing.bind 里的初值改成 `rate: bool = 0`，或者在 settlement.bind 中先保留 `net: i64`，下一次却写 `net = "wrong"`。运行上面的 plan 流程，指定不同的新审阅文件与项目输出目录。实际原类型检查器均拒绝 E_TYPE，不能创建有效审阅或已接受的项目。不要在原来接受的项目内直接修改文本作为第二份源码；后续编辑使用当前稳定图和真实 Pin。

程序图可以查询真实函数及调用点。这里的自动私有类型辅助函数在同一应用只产生一个 i64 身份，价格和结算模块都连接它；它没有新增权限，也不能作为导出的公共库使用，不必编辑它。声明同一类型的第一个 manifest 模块持有该辅助定义，其它模块复用原同应用 DefID。与自动生成的函数名冲突会被拒绝而不是重命名。原程序没有这些声明时，不添加辅助函数。

## 实际已验证范围

在实际本机构建的公开源码投影候选：
- 上述四模块报价项目使用真实 Bind.Data.Index@1，独立 8 项业务规则全部通过，另外实际运行 8 项得到 300、270、268、0、-1、-1、-1、99；两个错误类型的候选原检查器拒绝。
- 原十模块库存工程同时锁定 Bind.Data.Index@1 与 Bind.Data.MapPatch@1。旧、新工具未标注变量时，源图、独立规则、模块映射、完整库锁和 checked IR 完全一致；加入四种标量注解后，16 项独立规则及 16 次实际运行正确。旧版本不能在多模块使用这些注解，当前已补足；多模块生成辅助名冲突、错误类型及不支持的语法仍按原限制拦截。
- 这不是正式安装验证、任意类型系统支持、任意 C/C++ 兼容或新的宿主权限。公开源码投影必须用上述实际 Git 路线验证，不能靠复制私有可执行文件假装发布。

补充实际公开复验：从 GitHub 提交 63f65a20fd6628565c36c6f118768e1e6154996b 全新物化 513 个精确源码文件，复用实际 V168 本机核心（97 个构建输入未变），四模块报价 8 条独立规则及 8 次保存运行实际全部通过，错误初值和后续赋值实际拒绝。不是新的正式安装或重复全量核心构建。
