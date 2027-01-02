# Bind 现在能做什么、还差什么

**Bind 已经可以写、运行和局部修改真实的多模块程序；尚不是成熟的通用语言。** 核心方向没有变：程序本体是带版本的对象图，文字只是投影。AI 查清实际节点、端口和调用关系后再小提交，而不是重写源文件。我们的目标是保证修改的结构、类型和明确业务约束，而不只是省 token。

## 普通入口已经真实可用

- **查图、改图：** 用 `bindlang graph` 查局部节点、指纹、参数端口和反向调用；支持受限常量、比较符、表达式与签名迁移。预览后过原规则与版本门禁，再明确接受并取得新 Pin。实测两 AI 同一图分别提案，一方提交后旧 Pin 拒绝；不同节点可重新审查后提交，同一节点冲突拒绝。[日常操作](AI-START.md) · [同图协作](v24/bind-g03-same-graph/README.zh-CN.md)
- **核对业务流程：** `flow catalog/observe` 将静态调用边与实际运行区分。真实六模块订单中，八条数值规则全过，但有三种报价情景选错来源；独立流程约束能发现错误。[六模块例子](v24/bind-g06-flow-collaboration/README.zh-CN.md)
- **预测并验证：** `branch predict` 从真实根条件和明确有限输入域反推见证，不必枚举每个输入；`branch verify` 真实执行 Source 与独立 IR，比较独立业务期望，输出 MATCH、CONFLICT 或 UNKNOWN。预测本身不是运行结果。[预测](v24/bind-root-prediction/GRAPH-PREDICT.zh-CN.md) · [验证](v24/bind-root-prediction/VERIFY-WITNESS.zh-CN.md)
- **定位修复：** `flow repair-hypothesis` 从给定独立目标和真实观察自动定位两个错误根，取得当前稳定节点与类型正确的修改模板。目标不唯一则拒绝。它只输出待审查假设，不预览、不批准、不提交。[实际工具](v24/bind-causal-auto-propose-research/README.zh-CN.md)

- **库和普通项目：** 默认目录17项不变，明确可选27项源码目录已真实查询；整数双向进制普通工程 Gate7、订单批次稳定去重普通工程 Gate6，实际保存图和独立 IR 均与各自独立规则一致。[第二课](SECOND-PROGRAM.zh-CN.md) · [订单批次工程](v24/bind-public-library-current-stage-research/examples-order-batch/README.zh-CN.md)

## 有真实证据，但尚未进入普通正式路线

两个表达式的原子联合修复，已在独立只读实验中通过完整原 Gate、独立实际流程八项及静态三项检查，旧图未改变；正规批次接入仍 HOLD，尚未通过新的真实学习环境和新工程批次提交验收。不能拼接两个令牌或绕过当前 Pin 来使用。[原子实验](v24/bind-expression-batch-preview/README.zh-CN.md) · [正式接入状态](v24/bind-expression-batch-registration/README.zh-CN.md)

独立业务检查、节点便签、可读目标及工作台后端已有实际例子，但最新统一浏览器交互尚未完整实测。[业务冲突](v24/bind-semantic-collaboration-impact/README.zh-CN.md) · [目标与图形接口](v24/bind-intent-text/README-STUDIO.zh-CN.md)

限定 C 记录、局部数组等双向转换候选有实际 C/Bind/IR 对照；最新 int32 字段算术操作数反向已实际再导入，非任意 C。原生五级优化只在限定实例真实通过；新 i64 下沉的独立机器码673→517B、8.799→7.467ms，与同保护 GCC 7.272ms接近，但没有普遍性能结论，也未替换正式编译器。[真实编译入口与边界](COMPILE.zh-CN.md) · [优化对比](v24/bind-llvm-checked-add-intrinsic-research/README.zh-CN.md) · [C 研究入口](v24/bind-v188-static-typed-leaf/hosted-research/C-ENTRY-V2.zh-CN.md)

## 尚不能承诺

有限 Gate 通过不证明所有输入正确，静态目录不是实际轨迹，未知分支和未知效果不能当作安全。统一的复杂所有权/资源/并发语义、通用分支求解、全语言原生优化及增量编译、完整标准库和工具链、任意 C/C++/Python 双向转换、Android/Windows/Rust 生态、完整 Linux 内核启动（[下一条真实内核闭包与缺口](v24/bind-v179-linux-compatibility-boundary/DUPFD-NEXT.zh-CN.md)）、大型软件长期维护均未达到成熟标准。自举和内核移植是能力验证而非最终目标。

**下一步最重要：** 把已验证的复合编辑走通同一正规入口和真实新工程的原子提交、拒绝与回滚；随后用独立中大型真实项目长期维护，把每项缺口转成普通开发者能直接使用的能力，而不是增加演示版本。原 [14 项冻结语言目标](v24/bind-v120-docs/LANGUAGE-GOALS.md) 不变，[完整缺口表](v24/bind-v186-cli-studio-guard-repair/GOAL-MATRIX.zh-CN.md) 可查。

[真实大型 Mother 编译器局部维护查询](v24/bind-direct-wire-index-research/MOTHER-MAINTENANCE.zh-CN.md) 补充：118定义原工程两个跨模块调用及下游调用可准确定位，但有界局部查询仍约24–28秒，传递影响查询 E_SCOPE。必须解决真实局部索引与调用闭包，不能当作长期大型软件维护完成。
