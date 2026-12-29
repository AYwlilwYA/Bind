# Bind V24：可视化签名草案

本包是在已准确安装 V23 的基础上生成**独立新目录**的小更新，不改V23或其以前的文件、目标文档、实际工作区或批准。需要已安装 V23 完整文件，活跃清单 SHA256 af78f2842164a634100c638ec7c186e2fff1feed7526d1913ed913c01f91f7ba。按更新包 README 运行 apply_update.py。默认解释/原生核心5ffbc不变，无新增G++、真实浏览器或新版语言核心声明。

## 1. 真正的图形 add(a,b) → add(a,a1,b)

在受支持的现有 flat semantic-edit-v1 工作区，启动：

    python studio.py --workspace YOUR.workspace.json --allow-commit

只需查看／预览时去掉 `--allow-commit`。在本机浏览器打开进程打印的 loopback 地址。展开共享定义，进入「新增端口·逐调用补线」，明确新 PortID、类型和显示位置。草案中的关联调用点全部先留空；旧调用求值次序保留，新显式表达式放在旧边之后。未补齐的草案不能生成提交token；类型静态通过也不是业务批准。全部连接仍须实际原 Project Gate 与 CAS，失败或过期无源码发布。跨模块/动态/不支持profile不得冒称自动迁移。

本次冻结组件实际通过25次localhost HTTP/Node最小DOM交互，包括真实5调用点、未补齐拒、独立业务错误拒、原Gate/CAS新版本、过期与只读拒、原history/approved保留、原b,a求值先后保持。关于可重现的独立合成工作区（并非用户批准）见 evidence/v24/components/signature-studio/README.md。真实图形浏览器未安装，不声称实际鼠标或浏览器渲染已验证。V23其他CLI、便签、目标、旧业务证据等保持原样。

## 2. 有限比较运算候选（只读诊断）
 
 `repair diagnose` 增加 `search_comparison_operator` 请求。限制为现有精确文件视图、明确输入有限域、独立批准目标、实际同一候选和计算预算。选项由现有有限比较运算语义明确列举；事前可证明唯一条件候选之后进行实际选点复验。仍不能外推全部输入、推断未知业务意图、自动审批或发布。原独立实际组件完整命令和范围见 evidence/v24/components/comparison-repair/README.md。
