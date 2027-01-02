# Bind：审查具体图修复，一次明确接受，再检查已提交后的真实流程

如果业务要求库存先于权限检查，Bind 可以在当前实际图中定位两条相邻调用的逆序，给出一个具体稳定节点移动建议，重跑独立数值规则和独立流程目标。你审查该具体操作，再明确确认这一次小提交。无需重写源文件，也不会自动批准或推断正确业务规则。

本页为累计源码预览，以真公开 V181 为基底，包含从只读建议到一次经审查的相邻移动提交、再到真实非空 SQLite WAL 的只读流程观察。它在新的隔离本机候选项目中真实验证；正式安装包、默认学习入口及全量跨平台支持未更新。不要把旧工具的普通 preview token 当成提交许可。

## 准备

从 [V181 相邻修复教程](../bind-v181-source-local-order-repair/README.zh-CN.md) 获得实际 V181 公开投影和真正本机 Core/attestation；本页公开九个源码文件与精确投影器；用含这些精确文件的 Git commit 一次投影成新 V183，**不依赖私有 V182 或任何旧测试 Store**。

```bash
PUBLISHED_V183_COMMIT="$(git -C "$REPO" log -1 --format=%H -- v24/bind-v183-source-local-reviewed-order-commit/current-v183-source-overlay)"
python3 -I -S -B "$REPO/v24/bind-v183-source-local-reviewed-order-commit/project-current-source.py" \
  --checkout "$REPO" --base-projection "$V181" \
  --overlay-commit "$PUBLISHED_V183_COMMIT" --directory "$V183"
export BIND="$V183/source/bind-public-cli-release-v169-next/bind"
export LIBRARY_DIR="$V183/work/libraries"
export PYTHONDONTWRITEBYTECODE=1
```

首次本机 Core 构建及完整实际库从原教程完成。旧默认 learn 若未指向此公开版本，使用上面的确切投影，不把旧 V180 内置能力说成更新。

按 V181 教程新建一个七模块、双公共库的练习工程；保留 V180 的原15条独立数值规则，在第一次建项目之前选用 V181 的错误初始文件 examples/app.adjacent-bad.bind。它故意先查权限、再查库存（与独立目标相反），不影响原数值结果。已有正常本机锁定项目则必须使用该项目的实际 current Pin，不复制数据库。以下 APP 为这个已初始化的正常本机锁定练习工程，EXAMPLE 为 V180 examples/warehouse，EVIDENCE 是存在的、外部独立证据目录（不在工具/Core/DB 目录），所有路径使用实际绝对路径，输出文件和子目录必须不存在。

## 1. 先查当前图和独立要求，再获取明确审查文件

实际本次新 WAL 验证明确选择一个独立流程场景 two_line_reservation，同时保留原全部15条数值规则。可用原公开请求生成器从已有的独立业务要求绑定当前图的稳定 NodeID 和指纹；不是从执行结果反推业务要求。

```bash
"$BIND" project source-local flow --locator "$APP/locator.json" \
  --local-pin "$APP/pin.json" --output "$EVIDENCE/catalog" > "$EVIDENCE/catalog.json"
python3 -I -S -B "$EXAMPLE/make-request.py" \
  "$EVIDENCE/catalog.json" "$EXAMPLE/independent-flow-intent.json" "$EVIDENCE/full-reference.json"
python3 -B - "$EVIDENCE/full-reference.json" "$EVIDENCE/request.json" <<'PY'
import json,sys
r=json.load(open(sys.argv[1]))
[case]=[x for x in r["cases"] if x["case_id"]=="two_line_reservation"]
with open(sys.argv[2],"x") as f:
    json.dump({"schema":r["schema"],"cases":[case]},f)
PY
H="$(sha256sum "$EVIDENCE/request.json" | cut -d' ' -f1)"
"$BIND" project source-local flow --locator "$APP/locator.json" \
  --local-pin "$APP/pin.json" --request-file "$EVIDENCE/request.json" \
  --request-sha256 "$H" --propose-order --output "$EVIDENCE/repair" \
  --review "$EVIDENCE/review.json" --next-pin "$EVIDENCE/accepted-r2.pin.json" \
  > "$EVIDENCE/repair.json"
```

此时仅生成精确审查对象，不是批准。唯一建议存在时，审查文件绑定实际 current Pin、独立 target 原始内容/哈希、真实候选源与 checked IR、原 Gate、移动请求和稳定身份、普通 preview token、下一 Pin 输出路径；独立规则不会被自动改写。没有唯一有效建议则不生成可用审查文件。

打开 review.json，重点看 program、independent_reference_raw_sha256、preview.request（稳定 BlockID/源语句/目标间隙，而非文件行号）、candidate_checked_ir_sha256、original_gate_case_count、next_pin。另看 repair.json 与独立业务目标：当前 conflict，候选是否真的 MATCH。不要把普通 preview token 当授权。要单独查看原普通预览，可以从审查文件提取 preview.request 并调用普通 preview；此操作本身不写 Store。

## 2. 明确接受这一次建议（仅在真实核读后执行）

下一步是有实际写入的操作。只有你确实同意这次相邻移动、确认独立参考和具体候选，才运行：

```bash
R="$(sha256sum "$EVIDENCE/review.json" | cut -d' ' -f1)"
"$BIND" project source-local flow-commit --locator "$APP/locator.json" \
  --local-pin "$APP/pin.json" --request-file "$EVIDENCE/request.json" \
  --request-sha256 "$H" --review "$EVIDENCE/review.json" --review-sha256 "$R" \
  --accept-reviewed-order-repair --output "$EVIDENCE/commit-replay" \
  > "$EVIDENCE/commit.json"
```

这条独立入口不是给 AI 自动提交的许可证，也不是证明真人身份的签名。它在本机文件权限下表示调用者明确接受具体 review；如果需要可信团队成员签名或区分 AI 和真人，当前工具没有提供那种认证。普通 commit 仍不能提交这种相邻移动。原 Project.commit 重核 current Pin/CAS，原 Gate15 全重跑，在同一个候选内真实重查独立目标的源/IR完整生命周期；不相信旧报告作为新批准。失败、证据不足、冲突、过期 Pin 或错误 review/目标 SHA 均不能当成接受。

成功返回 committed=true、新 program、actual_current_head、next_pin_written=true，实际新 Pin 文件为 reviewed 路径 accepted-r2.pin.json；旧 r1 成为真实原历史。若返回提交已接受但 Pin 发布失败或需恢复，不要重试；使用原恢复 locator 确认真实接受状态。

## 3. 在已接受的新图上重新执行实际流程

```bash
"$BIND" project source-local flow --locator "$APP/locator.json" \
  --local-pin "$EVIDENCE/accepted-r2.pin.json" --request-file "$EVIDENCE/request.json" \
  --request-sha256 "$H" --output "$EVIDENCE/after" > "$EVIDENCE/after.json"
```

查看 after.json 的真实 current program、status 与 actual_cases；若通过正常非空 WAL 观察，CLI 最终回执额外包含 current_readonly_wal_observation（实际 main/WAL 哈希、页大小和帧/终提交位置）。证据目录的 call-flow-reference.json 是原流程比较报告；CLI 最终回执额外包含该只读观察元数据。不是把旧候选结果复制到 r2，也没有手工 checkpoint 或重建数据库。正常非空 WAL 只读路径使用原 SQLite mode=ro 一致读事务、原 Project/current Pin/metadata、另一真实只读连接反复核验当前 head、完整 WAL frame/checksum 和真源/独立IR实际观察；正常 WAL 原字节不变。旧 Pin 必须拒绝。

## 实际证据与准确限制

- V182 独立候选确曾真实接受 r2（全原15 Gate、六个独立流程案例）；但其后普通 flow 由于原 nonempty WAL guard 返回 E_STALE。历史失败保留，不以本页结果改写过去。
- 本页 V183 在新七模块、两个真实公共库的合成项目实际15次 CLI 完整通过：原15条 Gate、明确的一次合成接受、**一个**独立流程案例修复、同一已接受 r2 上普通 flow 再次 MATCH；两路完整111个实际事件逐事件一致，独立结果相同。原真实 r1 历史、新 Pin 与644个稳定ID、原 policy/lock/engine 精确核对。真实 SQLite WAL为82完整frames且终commit frame82，未清除、未复制冒充权威。原主库及 WAL 在后续观察保持原字节。真实普通MOVE commit、错误目标/review SHA、缺明确接受、旧 Pin 及非空 WAL新proposal均拒绝。
- 新 WAL helper 对四种内存反例（截断、数据checksum错误、salt错误、末终提交frame缺失）真实拒绝；没有进行真实活数据库并发攻击/竞态注入，不宣称该项实测证明。正常并发变化时设计为拒绝当前观察，不声称全部OS级安全。
- 只支持原普通锁定 app 同 block 相邻两条安全 total pure scalar 调用的一个明确 reviewed move；无通用纠错/任意 MOVE commit。正常 nonempty WAL 观察仅开放普通只读 flow（现首批4096页、完整终commit等原守卫条件）；此状态下新 proposal/flow-commit 以及原 branch/relation 非空 WAL 守卫仍拒绝，不能说可以无限连续提交。不能手工 checkpoint、删除 WAL 或伪造 locator 绕过。原数值规则不被改写；独立 target 仅此一次审批并非永久全输入规则。没有任意 flow 自动接受，更不是完整正式安装或已更新的默认 V180 工具。
