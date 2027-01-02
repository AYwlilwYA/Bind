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

## 可选的新只读 companion：角色预填与节点直达

上面的原 V181 Studio 保持不变，仍按原方式手动选角色。新增可选的 studio-goal.py 同伴页面，使用相同原 V181 后端、当前证据和会话保护；不改变原 Studio、CLI 或根工具身份。更新后的 studio-preview.py 同时生成一个 studio-goal-package.json，原三个输出保持不变。

### 预填模式

在已有真实 current Pin、经验证的本地 CLI 与原 V181 Studio 源目录时，使用一个新会话目录：

    PYTHONDONTWRITEBYTECODE=1 python3 -B v24/bind-intent-text/studio-goal.py \
      --original-studio /absolute/repo/v24/bind-v181-source-local-flow-studio \
      --bind /absolute/trusted/bind --bind-sha256 <verified-cli-sha> \
      --locator /absolute/project/locator.json --pin /absolute/accepted-pin.json \
      --session-dir /absolute/new-flow-session --mode flow

程序启动时打印本机回环地址。打开后选 studio-goal-package.json，这一包是明确供给的目标与映射，不是授权或可信真值。原当前 Pin/checked IR、八个角色实际 NodeID、指纹、调用定义和额外静态边检查均重新核对，成功才预填。不会自动执行对照；界面仍有独立的明确确认复选框，核对后点击运行。后端原 FlowPanel.compare 同样检查确认、当前 token、真实指纹；静态边冲突单独显示，不能被原运行时结果覆盖或丢失。

### 节点直达模式

另启动 mode graph，新独立会话目录、同一原 Pin。导入同一个包，选择角色，再点击打开。后端用原当前检查与原真实图节点查询，验证稳定 NodeID、指纹、所属 DefID 和调用 target，返回只读精确节点资料。不通过 flow-only 会话查询图，不在 graph-only 会话运行流程，两个模式都拒绝预览编辑、审核或提交。不会随角色导航更改其它节点或规则。非空 WAL、错误 Pin、错误身份或不适配输入拒绝；不恢复或迁移 Store。

### 实证边界

旧六模块采购图 r1：新后端在同一原 V181 真实 in-process Session.route 中预填8个角色，不运行、不确认；明确只读确认后原完整8对 Source/独立 IR，5 MATCH/3 CONFLICT，与上一 CLI 同一原参考 SHA；静态来源 CONFLICT 原样保留。独立 graph 模式实际打开 cached N87，原指纹和实际 call target 一致。错误 Pin/指纹/静态检查、未确认、改映射、跨模式、提交、错误 callee 等10种请求实际拒绝，原 DB/WAL/locator/Pin/policy 不变。

页面 HTML/JS 已提供且 JS 通过语法检查，但没有启动 HTTP 或浏览器验证，不宣称实际页面渲染或完整原 Studio 界面已改造。这个只读同伴不是产品级 IDE，也尚未接通 G07 search 图形观察。

## 节点旁注、参数连线和关联导航

在独立 graph 只读模式打开角色时，页面同时展示：

- 独立业务目标旁注：该角色在每个明确案例中应出现多少次、哪些角色间的先后顺序与它相关。这是原用户供给的期望，不是当前运行结果或新用户可写便签。没有新增可写权限或业务程序节点。
- 实际静态参数连线：原图当前调用点、真实 reverse refs 调用关系和真实 callee ports 共同确认的 argument NodeID、参数名、PortID、类型、求值次序。不是扫描普通文本猜测。
- 关联的真实目标调用点：同一定义的其他角色、与当前定义直接调用的角色、当前 callee 内角色。每个导航链接都先查询当前原图稳定 NodeID、指纹、DefID、callee，验证失败显示 UNKNOWN，不产生可点击跳转。点击上游/同级链接再次执行原检查及真实节点查询，不改变程序或其他角色。

浏览器验收目前仍为 HOLD。执行实际本机 /usr/bin/chromium --version 返回 /usr/lib/chromium/chromium: not found；已安装的 Playwright 仅工具包，Chromium、Firefox、WebKit 三个 executable_path 均不存在/不可执行。没有安装依赖、没有关闭沙箱、没有启动 HTTP 服务、没有假装真实浏览器渲染。

本轮实际复验仍为原后端 in-process 验证和 JavaScript 语法检查；页面关联按钮是新增源码，尚未真实浏览器点击验收。

六模块同一旧图 r1 的实际具体例子：打开 cached N87，当前原真实参数 N86 → price:i64（port:3）；独立旁注要求 cached_order 出现1次，另外七例0次；关联导航实际校验 upstream choose N77 与同定义 verified N93。通过后端关联导航打开 choose N77，原真实端口连线两条（price 与 live_required）；篡改 verified 指纹后，此关联实际标 UNKNOWN，试图直接打开该错误指纹则拒绝，图模式提交同样拒绝。原 DB/WAL/locator/Pin/policy 五项 SHA 不变。

真实控制 stock_denied 原运行次数/顺序全部 MATCH，但禁止静态边 cached_price→legacy_source 存在，故综合 CONFLICT。运行时状态和静态状态区分，不是业务批准。
