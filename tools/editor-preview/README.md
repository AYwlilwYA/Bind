# Bind 对象便签与本地积木编辑器（可运行小版本）

先打开 **sum-notes.html**（11 KiB，实际求和流程）和
**master-notes.html**（约292 KiB，49个真实编译器定义/207张具体便签）。
这两个文件无服务器、无网络、内联 CSS/展开导航 JS；它们是自动查看投影，
**不是**可写程序来源。master-notes-full.html 可另行导出全部对象。

## 真正本地编辑：运行后用同机浏览器打开

要求 Python 3.10+（标准库 SQLite）和兼容 Linux x86-64 的实际
`tooling/bind-seed`（已打包原生 checker/VM）。不需要 npm、Python 第三方包、
网络账户或外部服务；其他操作系统需要对应的可信 native checker/VM，
当前没验证 Windows/Android 直接运行这个 Linux ELF。

在此目录：

```sh
python3 editor/seed_demo.py
python3 editor/backend.py --port 8765 --demo editor-demo.sqlite --master editor-master.sqlite --checker tooling/bind-seed --contract editor/business-contract.json
```

**同一个机器**浏览器打开 http://127.0.0.1:8765 。仅绑定 loopback，不公网
监听，不部署站点；关闭终端服务即停止编辑。服务器只接受启动时固定的
两个项目路径、固定 checker 和独立求和业务用例。随机会话 token、同源
Origin/Host 校验、请求大小限制；不允许图、编辑 API 指定 shell 命令、
任意 checker 或文件路径。不声称它是公众互联网多用户安全服务。

## 类似 Scratch 的第一版操作

- 左边项目/模块/函数树，中间按实际源顺序组织的彩色中文积木，
  输入/返回稳定端口，右边选择对象的便签和检查回执。
- 默认真实入口 main：输入 source=5 点运行，结果15。点“展开 sum_to”
  打开**同一个**被调 DefID，不复制实现。两个独立初始化积木可拖动交换
  或选中用上移/下移。操作实际更改程序顺序，不改变画布坐标冒充语义。
- 插入真实绑定/调用/算术/条件/循环/返回积木，删除语句，加入新函数，
  修改常量，点击调用节点选择稳定端口和具体值/变量连接，或断开。
- main 末尾调用 add 的 right 端口改为常量1：语言类型正确，但独立
  求和测试预期15/实际16，交易拒绝，旧版本留存；断开必需 right
  的交易也拒绝，真实显示未对齐端口。probe 的常量2改3合法且实际返回3
  （probe 明确不属于求和合同）。删 probe 的未使用 tag 参数并勾选
  同步断开静态调用边：原有调用仍合法。真实调用边被删除，其便签保留 orphan。
- 选中任意已索引对象，右侧添加/改/删独立便签。顶部可查看实际权威源图。
- 切换49定义编译器项目，沿 compile → check/lower/codegen 展开，
  看具体207张便签。该编译器复制项目只开放导航和便签，**语义编辑禁用**，
  因为未为整个编译器配置独立业务准入合同。原 master-notes.sqlite
  不被服务器改动。editor-master.sqlite 和 editor-demo.sqlite 是独立编辑
  示例数据库，不与原项目同步。

第一版直接对象级编辑、同列表真实拖动排序、点击式 typed port 接线，
不是无限制 Scratch 自由画布、拖线可视布局、任意跨块移动或完整动态
调用/泛型签名级自动迁移。签名编辑包括显式删除端口及其静态调用边，
新增必需端口若缺绑定保守拒绝；更强稳定端口事务探针是其他组件后续整合，
本 UI 不声称已经使用其全能力。源图当前仍为 flat schema-1，模块仅明确分组。
所有语义提交由现有原生 checker 和固定独立业务测试判定，不通过头不变；
业务验证只是明确有限六用例，不是任意程序全域证明。便签不执行，不改变
语义图/IR/目标代码。这一版本只交付实际有限功能，不把代码图排版称成编程。

桌面用三栏和拖动；CSS 小屏在650px以下堆叠面板，提供按钮替代拖动。
未实际在 Chromium/移动设备绘制验证：本地 Chromium wrapper 的真实
可执行文件缺失，云浏览器与本地127.0.0.1网络隔离。已实跑生产页面 JS
事件逻辑接真实 backend（最小DOM adapter，不是浏览器渲染），以及实际
loopback HTTP/SQLite/native checker；需要后续同机真实浏览器视觉、触控、
键盘和响应式复验，不伪称屏幕截图或实机体验。原失败日志保留。

## 复现门槛（不会修改已冻结 master）

```sh
python3 -m unittest test_annotations -v
(cd editor && python3 -m unittest test_backend -v)
python3 editor/test_http.py
node editor/test_events.js
```

- 注释事务 6/6
- 编辑器后端对象/业务/CAS 5/5
- 真 HTTP 集成 12/12
- 实际页面 JS 事件接真实后端 7/7（非浏览器绘制；电脑有 Chromium 时运行
  `python3 editor/test_browser.py`，需本地 Playwright 和正确浏览器安装）

独立证据位于 evidence/，详细身份/原始字节、真实 IR、实际 Bind 生成目标 C++、
两份完全相同目标 ELF 对照见 docs/ANNOTATIONS.md。前端只做显示和用户指令
组装；没有手工第二份代码地图或自造编译结果。


### Windows / WSL

在 Windows 的 WSL Linux (x86-64) 中解压本包，进入目录运行上述 Python
命令；如果解压工具没有保留执行位，先 `chmod +x tooling/bind-seed`。
从**同一可访问该 loopback 服务的浏览器环境**打开地址。WSL 具体网络映射
依本机设置而定，未实测 Windows/WSL；绝不要用公开端口或隧道替代。
本包不是 Android APK，Android/手机可先打开两个静态 HTML 预览。
包内包含原始 master 便签项目及干净 demo。seed_demo.py 首次自动建立
editor-master.sqlite 编辑预览副本，不改原 master-notes.sqlite。
