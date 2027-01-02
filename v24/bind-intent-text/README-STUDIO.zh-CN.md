# 同一份业务目标，CLI 和现有图形 Studio 共享

前置：已经用 [统一业务意图入口](README-GOAL.zh-CN.md) 完成一次 flow 观察，并保留输出目录。图是主体，业务意图不是程序文件。

    PYTHONDONTWRITEBYTECODE=1 python3 -B v24/bind-intent-text/studio-preview.py \
      --goal-directory /absolute/completed-goal-output \
      --goal-result-sha256 <verified-goal-result-raw-sha256> \
      --pin /absolute/accepted-pin.json \
      --output /absolute/new-preview-dir

这个纯转换器校验已完成 goal 结果、原真实 catalogue/观察报告/稳定参考摘要、同一 Pin，以及独立静态边期望与原检查结果是否一致。输出：

- studio-intent.json：原 V181 Studio flow-only 面板能载入的独立案例 counts/relations 格式。
- studio-mapping.json：每个独立角色对应实际稳定 NodeID、指纹，你仍需在当前真实 Studio 目录明确选择相同节点。
- graph-preview.json：相同 Pin 的节点查询定位、实际旧结果、角色/调用来源、每案例发生次数的匹配或冲突；不完整证据记作 UNKNOWN。额外 requires/forbids 静态依赖检查保留在这里，因为原 Studio flow 面板只支持次数和顺序，不验证这类额外静态边。

打开原 [V181只读流程 Studio](../bind-v181-source-local-flow-studio/README.zh-CN.md) 的 flow-only 模式，先读当前真实目录，再导入 studio-intent.json，在角色选框明确选择 studio-mapping.json 对应的 NodeID（指纹变化必须重新绑定）。只有你明确确认一次只读对照才运行原 flow；这个生成器不构造/复制会话 token，不自动勾选确认，不发送网络请求。

需要从源节点查看图时，在独立的原图只读会话中查询 graph-preview.json 的节点。原 flow-only 会话不提供图编辑/图查询路由，不能混用或切换权限。当前已有的 graph 节点 api/query JSON 形状为 action=node、node_id；每个链接都有原调用者 DefID、预期节点 SHA，不能用显示路径代替稳定 ID。图形界面目前仍需手动选择这些角色，尚无自动预填和一个面板直接跳转另一面板的正式集成。

## 实际什么已证实

在同一原六模块采购图 r1，用真实原 V181 Studio Python 后端执行 in-process 只读方法（没有启动 HTTP 服务或浏览器）：

1. 原 flow-catalog 与 CLI 的实际 checked catalogue 完全相同。
2. 使用生成的 Studio 格式，显式只读 flow-intent/flow-compare。重新运行实际完整8个 Source/独立 IR；原独立参考请求 SHA 与 CLI 一键目标完全相同，五个拒绝案例 MATCH、三个报价来源 CONFLICT。
3. 另用原独立 graph 只读后端查询8个真实 role NodeID，全部 fingerprint/DefID 与 flow catalogue 一致。错误指纹以及在 flow-only 请求 graph 路由均被原代码拒绝。
4. 新生成器对错误目标摘要或不同 Pin 拒绝，不生成预览。旧 DB/WAL/locator/Pin/policy 五项内容不变。

上述是原后端合同的真实复验，不是网页渲染、浏览器交互、自动导入角色选择或 Studio 正式集成。生成预览是同一原 Pin 的既有证据视图，仍需重查当前图。对未观察路径、静态边支持缺口及 G07 search 专属模型，当前 Studio 不能宣称已接通。
