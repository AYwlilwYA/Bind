# Bind V136：从空目录写带标准库的小程序

这次解决的是实际使用摩擦：写普通 Bind 文本时，只要在顶层明确声明使用哪个版本的库，就可以让真实已安装目录自动准备精确依赖。不必先手写 package JSON、库目录或 lock，也不必手算规则 SHA。语言仍是 Bind 0.1，没有新增底层原语或用户编辑 Profile。

**范围：** 两个源码文件是一项经过真实 V136 当前工具链验证的普通入口增量，不是单独完整安装包。需要本实际经独立校验的当前 V136 物理工具链，原 V134 目录、原 V133 Alignment+KeyIntegrity、原有核验、规则审阅、Gate/CAS 和原 runtime。V135/V137 等独立 C 源码附加工具不代表相邻通用物理工具链，也不自动成为此入口的依赖。不要把源码覆盖到现有旧安装，或自动迁移旧工程、旧 Pin、旧 Policy 或 local core。

## 1. 在新目录写程序

设 BIND 指向实际验真 V136 安装里的 bind-public-cli-release-v136-next/bind：

```sh
export KIT=/path/to/verified-v136-kit
export BIND="$KIT/bind-public-cli-release-v136-next/bind"
python3 "$KIT/verify-scoped-kit.py"
"$BIND" project doctor
"$BIND" project library find Alignment
"$BIND" project library inspect Bind.Table.Alignment@1 --export align
mkdir my-first-bind
cd my-first-bind
```

用普通文本编辑器创建 main.bind：

```python
use("Bind.Table.Alignment@1::align", "align_rows")

def normalize_width(width: i64) -> i64:
    if width < 0:
        return 0
    return width

def main(before: Param("align_rows", "before"), after: Param("align_rows", "after"), width: i64) -> Returns("align_rows"):
    return align_rows(before=before, after=after, width=normalize_width(width=width))
```

这里是 Bind 文本表示，用 AST 安全读取语法，不执行 Python。第一行明确指定库及导出函数；Param/Returns 引用真实单态库签名，不猜测类型。例子将两个库存快照按仓库/商品复合文本键对齐。只读取输入数据并返回对齐结果；不访问数据库、不自动更新库存。

## 2. 另外写下你期望的业务行为

创建 rules.bind。以下是独立合成练习，而不是你的真实库存或生产批准；每个 case 明确写出你要求的输入与答案。你必须根据自己的需求独立审阅，不要从程序实际输出抄回规则。

```python
case("empty", before=[], after=[], width=2, expected={"case":"Ok","value":[]})
case("width-one", before=[{"row":4,"key":["sku"]}], after=[{"row":8,"key":["sku"]}], width=1, expected={"case":"Ok","value":[{"kind":"Matched","key":["sku"],"left_row":4,"right_row":8}]})
case("mixed", before=[{"row":10,"key":["North","A"]},{"row":20,"key":["South","B"]},{"row":30,"key":["North","C"]}], after=[{"row":70,"key":["North","C"]},{"row":60,"key":["North","D"]},{"row":50,"key":["North","A"]}], width=2, expected={"case":"Ok","value":[{"kind":"Matched","key":["North","A"],"left_row":10,"right_row":50},{"kind":"LeftOnly","key":["South","B"],"left_row":20,"right_row":0},{"kind":"Matched","key":["North","C"],"left_row":30,"right_row":70},{"kind":"RightOnly","key":["North","D"],"left_row":0,"right_row":60}]})
case("negative-width", before=[], after=[], width=-3, expected={"case":"Error","value":{"before":{"case":"Error","value":{"kind":"width","side":"","row":-1,"column":-1,"position":-1}},"after":{"case":"Error","value":{"kind":"width","side":"","row":-1,"column":-1,"position":-1}}}})
case("zero-width", before=[], after=[], width=0, expected={"case":"Error","value":{"before":{"case":"Error","value":{"kind":"width","side":"","row":-1,"column":-1,"position":-1}},"after":{"case":"Error","value":{"kind":"width","side":"","row":-1,"column":-1,"position":-1}}}})
case("duplicate-before", before=[{"row":10,"key":["North","A"]},{"row":11,"key":["North","A"]}], after=[{"row":50,"key":["North","A"]}], width=2, expected={"case":"Error","value":{"before":{"case":"Ok","value":{"valid":False,"index":[{"key":["North","A"],"rows":[10,11]}],"issues":[{"kind":"duplicate_primary","key":["North","A"],"row":11,"index_group":0,"match_count":2}]}},"after":{"case":"Ok","value":{"valid":True,"index":[{"key":["North","A"],"rows":[50]}],"issues":[]}}}})
```

## 3. 计划、审阅、明确接受

```sh
"$BIND" project plan --text-source main.bind --rules-text rules.bind --review review.json
```

此处不传 library-dir 或 library-lock。现有真实目录识别精确声明，自动准备 Alignment@1 及传递的 KeyIntegrity@1，两库内容、原锁和原 Core 真实检查。审阅仍是原 bind-cold-text-project-review-v1，完整独立规则、候选检查和原 review token 都保留；未运行独立业务 Gate、未建立已接受 Store、无批准或宿主权限。

读完完整规则并确认是你想要的行为，**仅在确认后**复制命令输出的 start_command。若未把当前 bind 加入 PATH，保留原命令所有参数，将开头 bind 换成 "$BIND"。形式如下（占位 token 不是可运行值，使用真正返回的原 review token）：

```sh
"$BIND" project start --review review.json --review-sha256 <RETURNED_REVIEW_TOKEN> --accept-reviewed-rules
```

真正的原 Gate 通过才创建 workspace.json、program.sqlite、policy.json 和 pin.json。错误规则或程序失败不会被包装成接受；如果真实回执提示 unconfirmed/接受后输出故障，不要盲目重跑，按原恢复提示核对当前 Pin。

### 那个自动生成的依赖目录是什么？

review.json 旁边会出现名称以 .bind-catalog-review- 开头的私有目录。它属于这次审阅，内部包含真实目录来源记录、准确库字节、锁文件和派生应用。目录名包含 review 完整路径摘要及来源记录的完整 SHA，原 review 绑定这些确切目录及文件身份。不是第二个程序库或业务批准，不是可以随意移动的缓存。

- 保留原 review 及其目录，不要手改、替换同名字节或移动。开始时会从原实际安装重新解析和核对，直至原 init 真正调用前再次检查。
- 已存在的 review 文件不覆盖。已有依赖目录也不覆盖；失败若已经发布依赖阶段，会明确保留未接受的阶段，供检查；不要删除已有接受工程。
- 如果你主动删除了一个未接受 review 再用同一名称计划，可能得到不同的新依赖目录；旧目录保留不被替换。不是对同一前缀的永久占位。
- 改过输入、换过安装、移动了 review 或阶段，重新做计划。清理时只清楚处理自己不再使用的未接受 review 和对应阶段，不删除接受工程/Pin/原工具链。不要用其他目录或旧库强行修复失败。
- 仍可以显式手动传入成对的 --library-dir/--library-lock；不混用自动方式。保留目录命名受原审阅所有权约束，不能借用另一 review 的阶段。

## 4. 运行与同一个程序的版本

创建 input.bind：

```python
args(before=[{"row":4,"key":["sku"]}], after=[{"row":8,"key":["sku"]}], width=1)
```

```sh
"$BIND" project run --pin pin.json --args-text input.bind
"$BIND" text view --workspace workspace.json --pin pin.json --definition App.Local@1::normalize_width --output change.bind
```

在已导出的 change.bind 文本里将 width < 0 的常量改成 1，其余图身份/标记保持不变（此例独立规则的现有输入仍允许）；先 preview，再明确提交原 preview_token：

```sh
"$BIND" text preview --workspace workspace.json --pin pin.json --definition App.Local@1::normalize_width --text-file change.bind
"$BIND" text commit --workspace workspace.json --pin pin.json --definition App.Local@1::normalize_width --text-file change.bind --preview-token <RETURNED_PREVIEW_TOKEN> --next-pin pin-r2.json
"$BIND" project run --pin pin-r2.json --args-text input.bind
```

记住输出的两个字段：base_program 是被编辑的旧实际 Pin；head_program 是完成真实接受后的新实际 Pin。旧兼容 program/new_program 字段仍保留，不能一概当作新 Pin。仅成功接受后使用 head_program / 原 next-pin 文件；预览不创造新 head，历史或不确认的返回也不猜测当前 head。老 pin.json 仍代表原历史版本，不覆盖。实际例中 <2 的进一步修改被原独立业务 Gate 拒绝（width-one），没有 r3 Pin。业务规则发生真实变化时须独立审阅，不从程序输出反推批准。

## 实际验收范围（当前 V136 独立物理范围）

- 一条实际 use 根 Alignment@1 自动带入其真实 KeyIntegrity@1，原审阅 schema/token 保持，独立六规则原 Gate6 创建单一试验 Store；真实稳定文本编辑后同一 Store Gate6/CAS，580 个原稳定节点、原 policy/engine/lock 保持。独立预期全部相等；真实读取627步、旧 Pin E_STALE、错误宽度业务修改 E_VALIDATOR 无新接受。
- 另实际旧显式库锁计划与自动结果的完整 checked/source/policy 一致；无 use 普通旧计划及独立 Gate1 实际通过；真实 Interval@1→Ordered@1 目录解析等同旧已验证源/IR；现有源码本机工具以真实原 attested core 只读计划同原 source/policy/IR（未重新编译或访问旧 Store）。旧 source-local 仍要求它自身原精确本机 attestation 与真实显式目录。
- 16 个实际来源/身份拒绝（含真实原 init 调用边界的同字节规则 inode 替换：原 init 未调用、unconfirmed、没有数据库/工作区/Pin，生成的 policy 明确保留），6 个实际声明拒绝，4 个实际输入/运行/错误提交拒绝。目录 provenance 检查到原 init 调用前，不承诺跨文件原子性、密码学认证或接受后自动回滚。没有原生、GPU、GUI 绘制、任意语言互转或生产批准的声明。

有关新纯表格库本身，见 [V133 Table.Alignment](../bind-v133-stdlib-table-alignment/README.zh-CN.md) 和 [V134 普通目录入口](../bind-public-cli-release-v134-next/RELEASE-V134.md)。

本版保留既有 guide 真实参数/导航，未改写其中历史显式锁示例；最新无手工锁使用步骤以本说明及上述实际 route 为准。最终实际 doctor、guide 及 Alignment 目录查询另复验。本工具链保留全部原 V134 正式历史记录与原选件，不宣称提供未选中的完整历史原件。
