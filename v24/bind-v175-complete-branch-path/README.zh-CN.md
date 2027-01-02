# V175：每条分支都走过，不代表所有组合都走过

**Bind 0.1 源码预览，不是正式安装包。** 新增的是现有纯标量分支观测器内一个自动探索目标，复用已有 checked IR、符号模型、原 Source/独立 IR 执行和完整轨迹核验。不增加底层原语、profile、核心编译器能力或任何宿主权限。

## 为什么需要它

假设订单金额分别由会员优惠、远程运费、批量优惠、优惠券四项决定。只测试下面两种情形：

```text
          会员  远程  批量  券
规则 A     否    否    否   否
规则 B     是    是    是   是
```

四个决定的真和假都发生过，但 16 种组合只实际测试了两种。单独变动一个输入，也不保证能找到双因素冲突。不能因为每条边都出现过，就认为整个业务分支已覆盖。

V175 的自动探索从已接受图的真实 checked IR 推导**完整正常返回的分支结果顺序**，与原规则的真实执行顺序比较，在调用者明确提供的类型域及预算内选择一条没见过、符号模型可满足的新顺序。

- 使用原模型区分已观察、模型 SAT（预测可达，仍待实际执行）、枚举的正常返回路径公式 UNSAT、证据不足/预算限制 UNKNOWN。
- 优先选与各已有完整分支顺序都更不同的候选；只比较双方共同执行的静态分支位置，不把没执行的分支虚构成真或假。
- 冻结预测，再用真实原编译器的 Source 和独立 checked IR 实际执行所选输入。只有实际两者的完整轨迹一致并符合预测，才报一条新的已观测分支结果顺序。
- 不从程序返回值得到业务真理。没有单独提供预期的输入，业务状态明确为 `UNKNOWN_MISSING_INDEPENDENT_REFERENCE`，不会写进原 Gate、自动批准或提交。

这是完整分支结果序列，不是任意程序的全部指令路径，也不是通用数据流/因果证明。初始范围保持原工具支持的纯标量、无递归、无回边、checked IR1。超过作用域或证据不完整就拒绝、停止或 UNKNOWN。

## 实际验证

实际为四模块、五函数的合成结算应用，会员/批量定价、运费、优惠券、结算入口分开放置。原正式 V169 的两条独立规则结果分别为105和308；两份 Source/独立 IR 完整执行一致，观察到 10 条可能分支边中的9条。

原正式 `project branch` 对其中一个已覆盖的分支边尝试搜索，实际返回 `NOT_RUN_TARGET_ALREADY_OBSERVED`。独立的小规模数学域有 24 个具体输入、16 种可行组合；围绕两个规则只做单轴变动可得到10种组合，仍有6种双因素组合未覆盖。本例还包含一个故意不可满足的嵌套条件作为测试控制，不是推荐的业务设计。

本次隔离的新候选实际得到：

- 24 个模型枚举的正常返回分支序列：2 个来自原规则观察；14 个模型可满足；8 个枚举公式 UNSAT（在该明确域内，且不是任意程序的全局不可达证明）。22 次真实模型求解，另有独立于待测代码的数学域对照。
- 从14个预测候选中仅执行一个新输入：普通会员、本地运费、批量购买、使用优惠券。它相对于两个原规则都改变了两个决定，也不在上述单轴变动的10种组合中。
- 新输入真实 Source 和独立 IR 执行完全一致，实际返回200，**新增分支边为0，但新增完整分支结果序列为1**。测试专用独立预期也为200，但工具本身没有得到该输入的业务预期，仍明确 UNKNOWN。
- 显式零搜索不进行探索；真实截断轨迹不能被算作完整覆盖，返回 UNKNOWN。
- 原工作区保持 r1、原规则和身份完全不变，没有提交。

正式 V169 普通入口对新增自动目标仍返回 E_INPUT；此次新选择函数在隔离源码中，经原正式只读 Workspace、原引擎、原模型及原运行验证，不是新的正式安装。

## 用现有普通工具体验旧限制

如果你有真正已安装的 V169 正式 Linux 工具包，可以先体验原有**已验证**的边级查询。以下为便于独立使用的同业务、单文件初始草案；实际验证的原例使用四个模块的图，但函数内容、独立规则相同。

在新建空目录操作。Bash 的 `bind` 是内置命令，所以使用工具的绝对路径：

```sh
set -eu
BIND=/path/to/genuine-installed-toolkit/bind
test -x "$BIND"
"$BIND" project doctor
cat > main.bind <<'B'
def membership(tier: i64) -> i64:
    if tier == 2:
        if tier == 1:
            return 999
        return 7
    return 0

def bulk(qty: i64) -> i64:
    if qty >= 2:
        return 3
    return 0

def shipping(zone: i64) -> i64:
    if zone == 2:
        return 20
    return 5

def coupon_credit(coupon: bool) -> i64:
    if coupon:
        return 2
    return 0

def main(qty: i64, tier: i64, zone: i64, coupon: bool) -> i64:
    member = membership(tier)
    freight = shipping(zone)
    bulk_credit = bulk(qty)
    coupon_amount = coupon_credit(coupon)
    return qty * 100 - member - bulk_credit - coupon_amount + freight
B
cat > rules.bind <<'B'
case("ordinary-basic", qty=1, tier=1, zone=1, coupon=False, expected=105)
case("ordinary-premium", qty=3, tier=2, zone=2, coupon=True, expected=308)
B

"$BIND" project plan --text-source main.bind --rules-text rules.bind \
  --text-package App.CheckoutPaths --review review.json > plan.json
```

仔细看独立规则和生成的 review。只有你认可这两条结果规则作为该新学习工作区的初始规则后，才接着执行：

```sh
REVIEW_SHA=$(python3 -c 'import json;print(json.load(open("plan.json"))["review_sha256"])')
"$BIND" project start --review review.json --accept-reviewed-rules \
  --review-sha256 "$REVIEW_SHA" > start.json

EVIDENCE=$(mktemp -d "$(cd .. && pwd)/bind-branch-evidence.XXXXXX")
"$BIND" project branch --pin pin.json \
  --output "$EVIDENCE/catalog" > catalog.stdout.json
```

这会打开自己当前工作区的真实分支目录，不执行新候选，不修改图。后续查询和编辑使用 [AI 图优先操作指南](../../AI-START.md)，而不是直接覆盖存储图或复用他人的 Pin。

下面把上述独立业务预期与当前工作区真实分支身份绑定起来，不硬编码 NodeID，不从程序返回值提供预期：

```sh
python3 - "$EVIDENCE/catalog/branch-catalog.json" <<'PY'
import json,sys,pathlib
d=json.load(open(sys.argv[1]))
assert d["program"]==json.load(open("pin.json"))
def pick(name,path):
    f="App.CheckoutPaths@1::"+name
    rows=[q for q in d["branches"]
          if q["definition_id"]==f
          and q["source_path"]=="$/defs/"+f+"/body/"+path]
    assert len(rows)==1
    return rows[0]
by={"member":pick("membership","0"),
    "impossible":pick("membership","0/body/0"),
    "remote":pick("shipping","0"),
    "bulk":pick("bulk","0"),
    "coupon":pick("coupon_credit","0")}
domain={"qty":{"min":1,"max":3},"tier":{"min":1,"max":2},
        "zone":{"min":1,"max":2},"coupon":{"values":[False,True]}}
refs=[
    {"args":{"qty":1,"tier":1,"zone":1,"coupon":False},
     "expected_value":105,
     "branches":[{"anchor":by[k],"expected":v}
                 for k,v in {"member":[False],"impossible":[],
                             "remote":[False],"bulk":[False],"coupon":[False]}.items()]},
    {"args":{"qty":3,"tier":2,"zone":2,"coupon":True},
     "expected_value":308,
     "branches":[{"anchor":by[k],"expected":v}
                 for k,v in {"member":[True],"impossible":[False],
                             "remote":[True],"bulk":[True],"coupon":[True]}.items()]}
]
req={"schema":"bind.ordinary-branch-request-v1",
     "domain":domain,"references":refs,
     "target":{"anchor":by["member"],"condition":True}}
with pathlib.Path("edge.request.json").open("x") as f:
    json.dump(req,f)
PY

"$BIND" project branch --pin pin.json --request-file edge.request.json \
  --searches 1 --output "$EVIDENCE/old-edge" > old-edge.stdout.json
python3 - <<'PY'
import json
d=json.load(open("old-edge.stdout.json"))
print("已有观测边：",d["observed"]["original"])
print("检查状态：",d["prediction"]["status"])
PY
```

现有普通工具会对已观测的分支边停止继续搜索，这是本次要改进的真实限制。

## 源码预览的边界

扩展使用的候选选择目标为 `{"mode":"unobserved_complete_branch_path"}`，仍使用原 `--searches 0/1` 预算。它只是本次**隔离验证过的源码功能**，不是现有普通命令已经接收的目标，原正式入口明确 E_INPUT。不能通过改哈希、伪造安装清单或运行私有适配器来声称功能正式可用。

本目录仅公开新语义源码 `source-overlay/bind-public-cli-release-v169-next/ordinary_project_branch.py`。其公开前驱 Git `a297f5a83ab33f61842337f4736c51f55a41e98c` 对应的 [ordinary_project_branch.py](../bind-v165-locked-order-and-read/current-v165-source-overlay/ordinary_project_branch.py) SHA-256 为 `a4a8697201a7a94e9d52d5e1f9836ea9f2c266d6eb5df3380d8410f110bf585a`；本次新 SHA-256 为 `cb9d0c02f04a03ddeb049c9943583d17ef57d053b7eec41cb6a2679b62707fad`。

复用未修改的 [branch_witness.py](../bind-public-cli-release-v122-next/branch_witness.py) SHA-256 `0161d9b83e5cbbc4de04e126e2a56ac4234d3827c715944e65f6b971e21ab4dd`，以及 [standard_direct_context_observer.py](../bind-v165-locked-order-and-read/current-v165-source-overlay/standard_direct_context_observer.py) SHA-256 `c23834c23dfb2f6660315957b0b192a490d293aec2eb134761011976188584b5`。正式集成还需要 [project_quickstart.py](../bind-v169-local-signature-recipe/current-v169-source-overlay/project_quickstart.py) 的两个精确组件哈希重绑定，以及正式完整构建、封存、全新安装和独立复验；这些尚未在新正式工具完成。仅下载这份源码不能获得新安装或工作区权力。

没有发布任何私人数据库、Pin、独立批准、原始测试证据或程序二进制。
