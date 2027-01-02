# 独立源码候选：从 current-flow 真正生成并写新项目

这是研究版，不是默认工具、正式安装发行版、现有工作区的迁移或新的 ABI。与本目录单文件微基准不同，本候选实际在完整公开 current-flow 源工具链上实现了静态依赖闭合，并用真实本机 Core 的原有证明重新创建、接受两个合成工作区。

## 生成新独立源目录

先从完整公开 Git，按 [current-flow 学习工具](../bind-toolsets/README.zh-CN.md) 的原正常 setup 和 tool-info 验证本人已有521→522学习根。若已有成功的 current-flow 根，不必重建 Core。确保 tool-info 返回的 source_aggregate 是 be34f2f07e225e22a5bac4aca766687506801201baeb949d7c54433092aa2ec3，保留原学习根与原 context。

在一个新路径生成独立源码。FLOW 是实际已验证的原 current-flow 根；OUT 必须不存在，并位于原 FLOW 学习根、仓库和任何识别到学习/安装标志的既有目录之外。REPO 是已取得源码的公开仓库。新目录发布只支持 Linux/WSL 原子 no-replace；若平台不支持或其他进程先创建了目录，明确拒绝，绝不覆盖。

```bash
OUT="$HOME/BindWireIndexResearchSource"
python3 -B "$REPO/v24/bind-direct-wire-index-research/project-source.py" \
  --base-source "$FLOW/tool/source" --output-source "$OUT"
```

生成器核对源文件、mode、大小和全树 aggregate；使用本目录固定补丁的精确 hunk（无 fuzz、无任意修改）；重新计算从实际旧字节 SHA 引出的完整静态依赖闭包，并严格核对 SOURCE-MAP.json 的每个旧/新 SHA 和精确 literal 重绑定。522件源保持数量不变，共93件变更，其中一件 direct 模块实现改动、其余92件仅精确 SHA 引用变化。原 builder 字节不改。全树由 8,050,977B 变成 8,051,529B，新 aggregate：

4631a1163289a439f4855f8c97ad6a5a76ed867024a265d1d3f2a457e49d5bf7

生成器也有只读 --verify-candidate "$OUT" 验证模式。使用首次实测的独立完整候选源码，已执行该模式实际重建全部522份预期字节，并逐件核对实际文件；由于基准工作区空间限制，本轮没有再重复物化一套相同源码；另实测旧学习根、仓库、正式安装根的输出拒绝及 no-replace 原语在竞态存在的空目录保护。生成器不生成 Core、安装回执、工具 context、批准身份或工作区，不修改原公开源树；不应手工伪造这些证明。

## 用一个新公开合成示例试用

从原真实 tool-info 获取当前本人实际 attestation.json 和 library_dir，将它们分别设为 ATT、LIB。原 attestation 和其真实 Core 不改，不输出或伪造替代证明。指向新候选的真实绝对可执行路径，而不是 Bash 内建 bind 或原 bindlang context：

```bash
BIND="$OUT/bind-public-cli-release-v169-next/bind"
ASHA="$(sha256sum "$ATT" | cut -d' ' -f1)"
D="$HOME/BindWireIndexWarehouseNew"
mkdir "$D"
cp "$REPO/v24/bind-v166-locked-expression-and-compile/examples/warehouse/"*.bind "$D/"
cd "$D"
"$BIND" project source-local plan --module-manifest modules.bind \
  --rules-text rules.bind --library-dir "$LIB" --attestation "$ATT" \
  --attestation-sha256 "$ASHA" --review review.json --directory "$D/project" > plan.json
```

验看真实返回的完整规则、库锁及编译检查。只有本人确认这个新合成项目的独立业务规则之后：

```bash
H="$(sha256sum review.json | cut -d' ' -f1)"
"$BIND" project source-local start --module-review --review review.json \
  --review-sha256 "$H" --accept-reviewed-rules --directory "$D/project" > start.json
LOC="$D/project/locator.json"
PIN="$D/project/pin.json"
"$BIND" project source-local check --locator "$LOC" --local-pin "$PIN"
```

新项目的真实图身份由新候选正常创建，旧 locator、Pin、review 和 token 绝对不要混用。使用 [图优先说明](../bind-current-wrapper/README.zh-CN.md) 理解 node/port 查询、preview、commit；普通源工具的项目直接命令使用自己的新 locator/Pin。该示例在 source-local 路线中的实际应用 DefID 通过 definitions 查询取得，不能把正式工具路径的名字照抄过来。

## 已验证的完整源工具闭环

原 current-flow 和上述独立候选均实际用同公开11文件仓储示例、9个应用模块、两库和原独立规则，分别独立 plan→start 形成新接受 r1（27个实际定义，14条独立规则）。原/候选的完整规范源、独立 checked IR、全部 Gate case 及其核对字段一致，只有各自实际两项新引擎 SHA 不同。随后各自从真实图 query 得到稳定 N252 和目标 port22/23，将数量减申请量的表达式替换成已有 remaining(quantity2, requested2) 调用，经普通 preview→commit 正常生成各自新 r2；完整14条规则、独立 checked IR 和正常 check 结果完全一致。两套真实新工作区的旧 r1 Pin 都被 E_STALE 拒绝、跨工具读对方的新身份被 E_PIN 拒绝；同类型、破坏真实业务规则的替换为 0 在预览后 commit 被 E_VALIDATOR 拦截，未产生新 Pin，原工作区记录不变。

这些是实际完整 source-local 正常路径，不等于全格式语言的兼容保证、正式安装/native admission 或整项目编译性能改善。没有注册新的默认工具、没有迁移或重绑任何旧 Pin。原工具对原已接受图持续负责，新研究源只用于显式新项目。实际研究证据含内部身份的部分不公开。

## 整命令性能（不能混同微函数）

在两边实际独立接受的 r2 图上，各操作实际 7 对（首观察 1 对、重复 6 对，交替先后、每次新进程，不宣称清空系统缓存）。42 次原完整只读命令语义结果一致、工作区权威身份前后不变。重复配对中位变化：node −4.25%、definitions −1.21%、find +8.06%（负值是耗时降低）；18 对总体中位耗时 +3.91%，仅 8 对较快。因此虽然单独图转换函数局部提速，尚无稳定整体查询收益，不能宣称普通完整命令变快。完整编译性能亦未证明。

另实际完整 preview（仅预览不提交）7 对、14 次全正常，预览语义字段一致，原权威身份不变；重复 6 对的原/候选中位 3.126→3.110 秒，但逐对中位相对变化 +2.05%，仅 3/6 较快，没有稳定收益。实际完整原 find/preview 的独立 profiling 显示新进程导入源码编译与深复制是重要耗时点；后续从这些原因着手，不能为优化跳过原权限、身份或完整检查。
