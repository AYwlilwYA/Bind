# 从已有 Bind 项目检查业务是否正确
这是正常项目开发的只读诊断入口，不是另一门语言，也不是另一套源代码。
它接收已有工程文件 WORKSPACE 和当前版本文件 PIN（已有工程通常已保存，
拿它们即可，不要自行编造版本号/哈希）。以下用 bind 的实际命令名说明；
将大写占位符替换为本机已有文件或新输出目录。

1. 看当前有哪些已经批准的业务案例、哪些能够真正诊断。
   bind standard-goal-diagnose catalog --workspace WORKSPACE --pin PIN
   下一页：追加 --offset 8 --limit 8（按返回的 next_offset）。
2. 选择目录中的已有案例名作为分支覆盖起点，例如发票工程的 one。
   bind standard-goal-diagnose analyze --workspace WORKSPACE --pin PIN --seed one --output NEW_RESULT_DIR
   工具自动选择已批准目录中的补充见证，真实运行并核对原独立结果，
   生成 diagnostic.json、实际完整报告及 coverage.svg。
3. 对已有锁定收货工程，需要宿主明确给原独立目标目录文件。
   在上述命令加 --independent-goal-catalog LOCAL_GOAL_CATALOG；
   不用手输节点/哈希/函数位置。若目录没有提供或不适用，显示未知，
   不运行未授权的目标；原业务规则通过不等于期望流程已批准。
4. 对已有闭合签名修改草案，如果已经确定允许尝试有限候选，
   使用原编辑工具保存的完整错误草案与明确候选目录文件：
   bind standard-goal-diagnose repair --workspace WORKSPACE --pin PIN --repair-request EXISTING_REPAIR_REQUEST --output NEW_REPAIR_DIR
   只在实际有限候选唯一满足独立规则且完整原 Gate 确实通过时提出修复草案；
   不要求用户手输节点/哈希或正确值。没有草案/候选、弱目标、轨迹不全、歧义，
   都不会自动猜。若用户决定采用，仍经正常原 preview、独立授权、Gate/CAS。

看懂结果：原Gate收据案例数不是本轮执行数量；实际PATH与独立期望值是两回事。
UNKNOWN不是程序错误，也不是正确，意味着证据不足或工具范围不支持。
真实捕获槽/闭包对象身份未保留时也明确未知；有限候选结论不代表无限域。
本命令只读，不授予批准、不提交、不发布、不运行native；不声称当前所有语言组合均支持。

给AI：首先读取 catalog/准确当前Pin，而非从源码猜支持范围；优先复用机器结果
中的稳定身份、实际运行回执与独立批准摘要。不要重新从实现生成目标，
不要在未知时改目标以让候选通过，不得将诊断草案当成已接受版本。
