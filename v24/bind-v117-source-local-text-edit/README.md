# 本地从源码构建的 Bind 核心：查看、改文字、预览和提交

先照[源码冷启动入门](../bind-v116-source-local-text/README.md)从普通 Bind 程序文字、独立业务规则和库目录建立新工程。取得真实返回的 locator 及本地 Pin 文件，记下应用自有函数的实际 DefID。

1. 生成当前图的可读文字：

    bind project source-local text view --locator <locator.json> --local-pin <pin.json> --definition <应用自有函数ID> --output edit.bind

2. 在编辑器里打开 edit.bind，修改一个已存在的同型标量字面值。目前仅限这个精确编辑范围，不支持任意结构词法修改或编辑锁定库的函数。例：对整数 subtotal < 0 改为 < 1，仍保持零值返回零的语义。
3. 建立原门禁预览和真实审核：

    bind project source-local text preview --locator <locator.json> --local-pin <pin.json> --definition <应用自有函数ID> --text-file edit.bind --review review.json --next-pin pin-r2.json

    原权威没有更新，审核显示原稳定 NodeID、原完整依赖锁、候选及原检查。确认这确实是你想要的修改后，再复制返回的提交命令。预览时 head_program 为空，base_program 是原版本。

4. 复制该命令中的准确审核路径和返回令牌，执行 bind project source-local text commit。如果原 Gate 或规则拒绝，不产生新接受版本。成功回执的 head_program 与已有原规则下新产生的 pin-r2.json 一致；旧 pin.json 保留但不得用于当前提交。若晚期输出失败，应使用原 recovery reader 检查已接受状态，不盲重试。

实测使用先前本地 GCC 14.2 构建的独立核心和 Interval/Ordered 两个现有真实库：原 Gate3 r1→r2，同一 Store、同一稳定节点 N1453、原依赖锁及规则不变，整数零值运行 0/Ok0、重叠运行 8/Ok10。错误业务返回、过期 Pin、修改后的审核草稿、错误令牌、多处改动、锁定库范围、已存在输出均被拒绝。最终累计 CLI 的原 Gate/CAS 成功后，另一个仅测试用工程实际注入新 Pin 发布迟到冲突：原接受 r2 未回滚，明确禁止重试，原只读恢复命令取得同一 head，冲突文件保留。未宣称 native/通用任意文本修改，也未实测 GCC 12.2。

V116 普通安装工作区的紧凑回执仍保留；本地源码 source-local text 暂使用原完整回执。
