# Bind Studio：同一程序的人类中文工作台（G13 / G05 / G06 / G07）

这不是新程序格式，也不是第二个对象数据库。旧版三栏编辑器的 HTML/CSS、DOM
交互、安全 HTTP 骨架复用在新版；所有实际查询、检查流、受控预览/发布都委托
冻结的 `bind-public-cli-release-v12-next/bind`。中文是显示词汇，原始DefID、PortID、源定位和
真实表达式不变；没有AI根据显示文字生成第二份程序，也没有从卡片重建整份源码。

## 如何本地使用

本版与 `bind-public-cli-unified` 同一公共包解压，保持路径。先核对
`PACK-MANIFEST.json` 中的依赖和文件 SHA。无需编译、无需外网、无需网站账号。
在其共同根目录开终端运行真实库存只读示例：

~~~sh
W=bind-public-cli-release-v12-next/evidence/inventory.readonly.workspace.json
C=bind-program-authority-bridge/evidence/batch
A=bind-composition-probe/evidence/branch-analysis-reserve.json
T=bind-unified-simulation-next/evidence/inventory-trace-reserve.json
G=bind-goal-authority/evidence/authored-goal-public-view.json
python3 bind-public-cli-release-v12-next/studio.py --workspace "$W" --checked-evidence "$C" \
  --branch-evidence "$A" --branch-sha256 "$(sha256sum "$A" | cut -d' ' -f1)" \
  --trace-evidence "$T" --trace-sha256 "$(sha256sum "$T" | cut -d' ' -f1)" \
  --target-report "$G" --target-sha256 "$(sha256sum "$G" | cut -d' ' -f1)"
~~~

终端会给出一个 `http://127.0.0.1:...` 本机地址，在自己的浏览器打开即可。
只监听IPv4 loopback，不提供公网地址或路径选择接口。会话固定主机所选源码/已有
工作区；网页不能指定任意输入文件路径、主机授权或解释器。关闭终端即可停止。
如不需要证据层，省略对应的两个选项。

自己的普通程序也能直接读取：

~~~sh
python3 bind-public-cli-release-v12-next/studio.py --source my.bind.json
~~~

普通文件读取只读。真实流投影只支持当前保真 checked IR subset；带不能保真序列化
的新guard时明确显示流程不可用，并保留真实checker源约束关系，而不是忽略guard。

## 从人读流程到AI精确编辑

- 左侧按原包/模块和稳定定义展开；中间默认入口按源语句显示设置、调用、条件、循环、
  返回和外部效果，例“当索引小于请求列表数量时，重复”，不是先展示助记词。
- 点击实际稳定调用引用的“展开共享定义”进入唯一函数本体。返回调用点和继续其他
  函数都保留 ProgramPin；显示调用的真实有序Port与实参表达式，不复制源。源码
  path当前版本内有效，不冒称持久OpID；完整原始定义可只读展开（保留精确JSON）。
- 真实 checked flow 概要/分支/数据/效果的详细定位来自已有公共 query；未知节点或未知
  动态调用不猜测。异常/取消边表示可能，不冒充真实trap。绿色返回操作不是成功业务状态。
- 右侧并排看独立目标（G06）与已记录真实运行（G07），同 ProgramPin 与 checked SHA
  才关联。目标作者合成本机审批示例醒目标明不是真实用户批准；显示未知端点/关系，
  具体批准用例未选时绝不把空统计当通过。抽象分支推导与实际观察分层，未观察不等于
  不可达；不从旧revision搬运实际轨迹。
- 修改共享函数区域可新增稳定输入槽。显式提供新PortID、沿用的现有端口类型来源与
  每个原调用使用的 JSON 缺省值（例如文本 `""`，绝不猜默认值）。实际服务器重读
  同Pin和fingerprint，调用现有 `bind preview` / compact delta 生成真实迁移和依赖，
  不从展示词汇转换源码。预览标注 `unvalidated_proposal`、影响和待重新验收，不写DB。
  原库存只读示例不允许提交。既有公共CLI仍是已验证的权威提交入口；Studio保留可写
  工作区主机显式 `--allow-commit` 后委托同一 `bind commit` 的路径（精确preview token、
  原规范重新验收、CAS），但上述早期只读版本未做正向Studio提交验收（V7 已有实际点击连线发布验收），**不得把这部分当已验收图形编辑功能**。

## V8 大型母本导航和历史比较

主机选定只读母本、--navigation-only 查看大函数、分页高扇入引用、展开上游调用树；--historical-pin 只读固定历史版本，--compare-pins 比较同authority实际版本与影响。新 composed-v1 同一语义编辑核。具体命令见 RELEASE-V8.md。真实 HTTP/最小DOM，不冒称浏览器拖拽或截图。

## V7 点击连线

工作台实现实际输入端口和局部值的点击连接、调用重接、展开共享函数后返回原位置。
同一个源Program、同一语义节点/路径fingerprint、小提交、独立批准及实际检查/CAS。
新 schema1 `semantic-edit-v1` 可写工作区需主机显式 `--allow-commit`，旧工作区不自动迁移，
普通文件和跨包bundle的线目前只读。真实 HTTP+Node最小DOM验收，不冒称浏览器拖拽、
自由画布、真实触屏或浏览器渲染。详见 RELEASE-V7.md 和 bind-visual-editor-next/RESULT.md。

## 旧版本实证和边界

`evidence/studio/test.log` 是本次实际测试：固定原库存rev4同一程序，HTTP读取和Node最小DOM
真实执行原服务脚本。点击Batch→Apply展开、真支观察1次/假支此运行未观察、返回Batch，
导航stock Move后编辑显式新槽，真实预览列出2条调用迁移，目标未伪装成实际实现，
原数据库与源码SHA前后一致。确证readonly提交拒绝、错Origin/token/Host、过时Pin、
卡片指纹变化和额外路径字段拒绝。普通guard示例显示两条真实源约束且拒无保真flow。

`evidence/studio/batch-readable-preview.png` 与 `evidence/studio/apply-readable-preview.png` 是**从
这次真实HTTP返回直接排版的静态中文版阅读预览**，已肉眼检查，不是浏览器截图。
当前容器虽有Chromium启动脚本和Playwright，但真实浏览器二进制不存在（实际启动报
127）；没有安装/下载大软件、没有公开本地服务来绕过。Node的最小DOM测试验证实际
按钮状态/文字与HTTP联动，不验证浏览器排版、拖拽、触屏、键盘、无障碍或真实渲染。

重现实测运行：

~~~sh
python3 bind-public-cli-release-v12-next/tests/test_studio.py
# 可选：已安装Pillow及Noto CJK字体时生成静态预览，不是运行时依赖。
python3 bind-public-cli-release-v12-next/tests/render_readable_snapshot.py
~~~

G13和G05仍是阶段部分完成。欠缺真正浏览器交互验收、完整任意节点/连线/拖拽编辑、
跨版本持久OpID、注释与编辑冲突一体化、独立目标编辑审批与通用纠错进入同一工作台。
G07实际trace为当前已记录公共core/输入，不能冒称完整动态预测/外部平台执行。当前能
真正读、展开同一真实程序、预览明确受控delta，而不是完整Scratch/IDE。

## V11 evidence workbench
See RELEASE-V11.md and the exact stored evidence profile in bind-studio-evidence-next/RESULT.md. Real loopback HTTP/DOM, not visual-browser verification. No automatic business approval or commit.

## V12 independent goal drafts
Host explicitly selects a private GoalStore and --allow-goal-edit. See RELEASE-V12.md and bind-goal-studio-next/RESULT.md; no approval route and no automatic business permission.
