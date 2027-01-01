# V159：普通 Bind 工程直接使用 LLVM 五档优化

语言标准仍为 Bind 0.1。真正从当前已接受的普通图、原 checked schema1 IR 转入 LLVM IR 和实际 ELF 机器码对象，不转写业务 C 代码、不借宿主 GCC 优化、不改实际 revision。

## 在正常已接受工程中使用

~~~bash
mkdir optimized
"$BIND" project compile --pin pin.json --target freestanding-object -O2 --output optimized/app.o
~~~

实际支持 -O0/-O1/-O2/-O3/-Os；省略 -O 沿用已有路线。当前限一个普通独立包、支持的纯 signed i64 函数调用、比较分支、加减乘；不支持的形状拒绝。生成 .o 和清单，按实际返回 ABI 入口及燃料/状态规则调用，不覆盖原文件，不自动迁移原项目或扩大权限。这不是 V158 固定嵌套记录产品 C ABI 的任意优化。

## 实际有限验证

原独立 Gate3 一致，真实 r2 已接受图；五档各1750个输入及3个无效载体控制，225正常/512溢出/1013预算，共五档8,750实际对照。原错误不改输出、原燃料规则保留，过期 Pin/已有输出拒绝。第一版 O0 原机器堆栈验证拒绝实际 SETLE；新版只接纳确切观察的寄存器编码 0f 9e c0 %al，旧验证器和其他档原规则保持。

一个相同 checked arithmetic + fuel 约束的合成工作负载，100万调用各五次计时中位数，Bind O2 约9.25ms、C/GCC O2 约8.85ms；O3 分别9.97ms/9.10ms。Bind O2 机器指令段517B，对比其 O0 1708B。结果仅本算例和实际本机；C 库实现/内联、测量顺序等影响数值，不声称整语言性能或普遍优于 C。

[实际工具零基础入门](START-HERE-V159.zh-CN.md) · [十四个目标](GOAL-STATUS.md) · [AI 图操作](../../AI-START.md)

V158→V159 私下全新安装17,071文件。公开本页为审查过的源码增量和使用文档，不是完整公开二进制安装包。
