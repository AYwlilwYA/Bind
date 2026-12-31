# 五函数 checked graph 的直接 C 值目标（独立研究）

基于冻结 Bind 0.1 的有界纯值图；原 V137 导出器与 C 宽度工具未修改。这份独立源码包含实际使用的改进 renderer、typed CFG 验证辅助、同类型不相交存活储存证明及原 typed C stdin/stdout 协议。不是 V145 当前实物的一部分，不是完整独立安装器、反编译器或原 C ABI 兼容层。程序本体仍为经原独立检查的 Bind 图。

## 实际结果

此前[真实五函数 C 参数帧研究](../bind-c-statement-args-five-function-research/README.zh-CN.md)的原165组正常 C、UBSan C、Bind VM、独立 checked IR 完整状态一致，44成功、121正常失败（75失败含部分写入）。本次将其精确原已检查 IR 直接生成 typed C，没有读取原 C 函数体来复制答案。控制流保留直接标签、类型、运算、检查顺序及实际调用；不含 runtime opcode 分派器。原 static 渲染因1 MiB 局部值储存上限拒绝，保留原限制。新 renderer 按原 checked CFG 独立重计算每个同类型局部量的活跃区间；原同时活动、使用或定义的不同逻辑值互不复用，原 by-value 参数对象保持不同。静态 frame 模型最大517736B、调用链772352B；不是编译器真实栈报告。

真实 GCC14 正常和 UBSan 构建分别对原输出与有界编辑版各跑165个输入，共660个真实生成 C 运行，全部与独立事前冻结对应完整状态相等。原44成功、121失败、75部分写入失败；编辑43成功、122失败、74部分写入失败。修改仅原生成 C 内 selected valid_sql 的两行（长度最小值从1到2，使用对应原 typed 比较）；仅两个边界输入实际发生预期变化，其余163完整结果不变。16个实际有界输入拒绝。这里没有重跑原 VM/IR；编辑 C 不是编辑已接受 Bind 图或新批准。没有执行原始地址输入。

实际编译器 stack-usage 对该精确编译/布局报告：最大帧106144B，局部路径133936B，保守合计138776B，仍在原1 MiB / 2 MiB 上限之内。实际进程使用8 MiB栈限制。外部库栈未证明，没有 C 燃料、时间、任意架构或性能优势声明。

## 源码与复现边界

历史实际 renderer、typed_cfg、storage_proof、value_protocol 精确源码保留；其中一些文件头仍为当初 source-only 设计的说明，真实后续测试结果以本页为准，未为更新文字重改被验证代码。源码自身不是业务授权或独立原 checker 的替代品。value_protocol 与原 V137 公共模块字节相同，原 width header 从既有合法项目路径取得，依赖表列其准确哈希。

实际研究使用原先合法完整工具链独立检查的精确 canonical schema5 IR，再调用 renderer.render 与 value_protocol.emit，在隔离工作区组成普通 C 源并使用该 exact header。共享的 storage_proof.analyze 由 renderer 从实际 IR/CFG 重算；不需要也不信任外部传入的 allocation map。原 storage_proof 的历史 main 针对私有的已冻实验记录，**不是公开自助入口**；原 renderer CLI 仅生成 program.c（及本地结构 map）、不包含完整 value protocol。任何本地 map 仍非 Bind 权威，勿发布私有图或结果。

公开的前置五函数导入 portable 包装尚未实际重放。这次不分发私有旧 checked IR、原/改生成 C、编译工具链/系统文件、原运行证据、完整测试 harness 或预冻模型原始输出。若需复现，先在合法精确原工具链中由上述公开 source 重新取得未检查候选，经原 canonical inverse、check、translate、独立 check-ir，再验证完整真实依赖闭包与实际类型范围；不能通过伪造输入摘要、手补图或直接运行未经核验的 IR。这里提供实际 renderer 组件，并不声称一个全新 portable 命令已复跑完整660矩阵。

范围仅先前五函数验证路径及已证合法 caller backing、逻辑区域/偏移与固定 by-value 描述符；原 C 不调用 SQLite，本输出不宣称任意指针、别名、原始 ABI、完整 Linux、Bind 直接原生机器码或逆向 C→Bind。反向重新导入须另做真实 compiler 元数据和完整独立运行验证，本阶段尚不声称。
