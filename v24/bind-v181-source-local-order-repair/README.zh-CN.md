# Bind 本机流程纠错：先验证独立目标，再给具体图编辑建议

假设仓储系统要求**库存检查先于权限检查**，但是现在程序图把两步反过来了。数值结果可能一模一样，旧数值测试全通过。Bind 可以从当前接受的稳定调用节点、独立输入的先后要求和真实执行轨迹，找出一个适用的安全相邻移动，再把候选的旧业务规则与独立流程目标都重跑。不会让 AI 重写整个文件，也不会读一份正确实现照抄。

本页是基于真正公开 V180 本机源码的可复核累计源预览。独立候选已真实通过下述测试；并已从真实公开 Git 提交 `493b6d21dfe06e77cfe68ab4c36b7d9b9e210d0d` 全新投影 518 个精确源文件，核对原实际 97 个核心构建输入与 Git 对象，从公开 Git 重新取 12 个实际示例文件（未读取正确程序），使用公开请求生成器，完整重跑 15 次普通 CLI。候选原 Gate15、独立流程6项、普通 preview 与非相邻/矛盾/截断/过期拒绝均真实通过。未重新完整编译核心，不等于正式安装包。仍用原本机 Core、原独立业务规则和原锁定项目，未新增持久语言 profile 或底层原语。

## 准备本机源码

[先按 V180 图流程对齐教程](../bind-v180-source-local-flow-reference/README.zh-CN.md) 获得真实 V180 投影、实际本机构建的 attestation 与两个公开库。下面使用已核验的真实公开提交（含本页投影器与七个精确源文件），生成一个全新的 V181 源投影：

```bash
PUBLISHED_V181_COMMIT=493b6d21dfe06e77cfe68ab4c36b7d9b9e210d0d
python3 -I -S -B "$REPO/v24/bind-v181-source-local-order-repair/project-current-source.py" \
  --checkout "$REPO" --base-projection "$V180" \
  --overlay-commit "$PUBLISHED_V181_COMMIT" --directory "$V181"
export BIND="$V181/source/bind-public-cli-release-v169-next/bind"
export LIBRARY_DIR="$V181/work/libraries"
```

本机投影与旧 Core 的真实对应见先前教程。旧默认 learn 入口若尚未自动指向本页，就使用以上确切投影，不声称它已经包含新功能。不要使用别的工具包的 locator 或假证明。

## 新练习：相邻反向的两个检查

先按 [V180 步骤1](../bind-v180-source-local-flow-reference/README.zh-CN.md#1-准备统一源码与两个独立练习项目) 建立一个新合成练习项目。使用 V180 同一组仓储模块、同一份 15 条独立数值规则与独立流程目标；只在**第一次建立项目之前**，将本页 `examples/app.adjacent-bad.bind` 作为新练习的 `app.bind`。它故意先检查权限，再检查库存，最后检查审计。阅读并明确接受这份练习的独立数值规则后，原普通 plan/start 得到新项目。不要改已接受工程的源文件或原数据库。

已有适用的真实本机锁定项目，则直接使用实际当前 locator 和 Pin，不重建。当下独立流程目标由开发者提供，不能由程序运行结果反推。这里独立流程目标来自 V180 例子的 `independent-flow-intent.json`。

```bash
# APP 是当前真实工程目录，不是文本草案目录；
# EVIDENCE 是已有的、新的外部证据父目录（不能在 APP 或工具目录内）。
# EXAMPLE 是 V180 例子的 examples/warehouse。
export PYTHONDONTWRITEBYTECODE=1
"$BIND" project source-local flow --locator "$APP/locator.json" \
  --local-pin "$APP/pin.json" --output "$EVIDENCE/catalog" > "$EVIDENCE/catalog.json"
python3 -I -S -B "$EXAMPLE/make-request.py" \
  "$EVIDENCE/catalog.json" "$EXAMPLE/independent-flow-intent.json" "$EVIDENCE/request.json"
H="$(sha256sum "$EVIDENCE/request.json" | cut -d' ' -f1)"
"$BIND" project source-local flow --locator "$APP/locator.json" \
  --local-pin "$APP/pin.json" --request-file "$EVIDENCE/request.json" \
  --request-sha256 "$H" --propose-order --output "$EVIDENCE/repair" > "$EVIDENCE/repair.json"
```

不加 `--propose-order` 保持原只读流程比较。加它时必须有独立参考和精确 SHA；不是给流程目标自动批准的开关。

## 看结果和单独预览

```bash
python3 -B - "$EVIDENCE/repair.json" "$EVIDENCE/move-request.json" <<'PY'
import json,sys
r=json.load(open(sys.argv[1]))
print("current flow:",r["status"])
q=r["order_repair"]
print("repair:",q["status"],q.get("reason"))
if q["proposal"] is not None:
    assert q["status"]=="UNIQUE_DETACHED_LOCAL_ADJACENT_FLOW_ORDER_REPAIR"
    p=q["proposal"]
    print("old Gate count:",p["original_gate_case_count"])
    print("stable edit:",p["request"])
    with open(sys.argv[2],"x") as f: json.dump(p["request"],f)
PY
# 仅有唯一建议时才执行以下只读预览。
if test -f "$EVIDENCE/move-request.json"; then
  "$BIND" project source-local preview --locator "$APP/locator.json" \
    --local-pin "$APP/pin.json" --request-file "$EVIDENCE/move-request.json" \
    > "$EVIDENCE/preview.json"
fi
```

请求为已有的 `standard_statement_move_v1`，原 BlockID 与 block hash、源语句稳定 NodeID、目标间隙的前后锚点。不要写死本次测试的 ID。预览重用原检查器，返回与建议内部 `order-repair/candidate/original-preview.json` 相同的精确候选报告；候选源和 checked IR、完整数值 Gate、实际流程观察都单独保留在证据目录。

**没有 commit 权限**。本机相邻移动在这里仅开放 preview，不提供该操作的提交路由；预览 token 并非提交授权。不能直接改图数据库或规则。原接受 r1、Pin、规则与历史纹丝未动，建议仍为 NOT_APPROVED_NOT_ACCEPTED。

## 已实际验证的范围

- 两个全新七模块本机锁定工程，各有两个真实公开库和 15 条独立原业务规则。
- 相邻错误项目的六个独立流程案例都真实冲突；候选仅移动一个 existing statement，稳定 NodeID 不分配、不退役，原 15 条 Gate 全重跑成功；六条独立流程匹配，各自完整源程序/独立 checked IR 事件一致。普通 preview 独立再执行，精确候选报告相同。
- 同组 fixture 另一项目要跨越中间语句才可修复，当前本机路线诚实返回 UNKNOWN。参考要求自身相反、截断实际 trace 也返回 UNKNOWN。过期 Pin 被拒，旧 V180 无该移动 preview。独立候选额外三次真实控制：旧 block hash E_STALE；无独立目标 E_INPUT；非法相邻间隙 E_SCOPE。
- 有限相邻范围：同一 app 的同一 block、两条独立新 bind 语句，直接纯 total scalar（i64/bool）callee，参数仅同类型不可变 formal 或 literal，原 checked schema5、原词法身份和锁约束全保留。并非任意代码自动修复，不推导数据依赖，不保证全部输入、不跨 block、不自动移动库/宿主操作，不使用另一个正确程序作为 oracle。
- 原不带 proposal 的 flow 已用同一新 r1、真旧/新 CLI 完整重跑，报告逐字节一致（43653 bytes）；不影响原只读比较。

本页功能仅源预览与实际本机工具的有限证据，不声称正式安装、全语言自动修复、全输入形式化证明或 GUI 更新。未获独立目标、证据不完整、多个反向关系或安全范围不匹配，宁可 UNKNOWN。
