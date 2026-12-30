# Bind 的兼容与目标后端
## 只有一个权威程序
Bind 自身的程序对象（定义、稳定 DefID/PortID、输入顺序、类型、业务目标和依赖）是权威。网页、IDE、文本和流程图是同一对象的视图。修改任何视图都经同一实际检查及小提交机制，绝不维护多份互相翻译的可变源码。

## 两条独立路径
```text
既有项目 -> 原语言成熟 AST / 类型 / 符号分析 -> 受支持的 Bind 程序对象
                                                   |
                                             结构与业务规则
                                                   |
                                               直接解释
                                               直接机器码编译
                                               目标语言生成 -> C / JavaScript 等原工具链
```
源语言导入用于兼容，并非 Bind 自身编译的前置要求。输出目标代码用于复用现有生态，是可重新生成的派生产物；如果需要在目标端保留 Bind 特有规则，必须生成相应约束表达或明确拒绝，不能删除规则以求编译通过。导入后再重新导出原语言，需要同时保留类型、求值顺序、错误、数据布局（若实际必要）、运行效果和稳定引用映射；未能证明的情况显式保留未知或拒绝。不能承诺任意语言、任意动态行为都能完全自动等价转换。

## 函数作为参数
C 标准信号声明：
```c
void (*signal(int sig, void (*handler)(int)))(int);
```
已用成熟 C AST 解析成接口：
```text
signal
  sig      : i32
  handler  : CFn
               input  i32
               output unit
  returns  : CFn
               input  i32
               output unit
```
CFn 目前是 foreign declaration descriptor，不是自动可执行的 Bind closure，也不是安全异步信号回调运行时。真实系统 signal.h 与生成类型已由 GCC 检查兼容。显示名可改善可读性，但稳定ID和ABI位置分别记载。

## 已实证的工具
- Python 使用官方 ast；C 使用已有 pycparser C AST；TypeScript 5.9.3 使用官方解析器、严格 TypeChecker 和符号解析。不是重写语法解析器。当前 TypeScript 导入只针对显式 checked-i64-sdk profile；任意无界 bigint 和 JS number 不得被悄悄解释为 i64。
- C 与 JS 均有从普通 Bind 对象出发的直接目标生成器；用真实 GCC/UBSan、Node 对照独立 checked IR/VM。当前不是任意高级 Bind 程序都能经每种目标生成，具体支持见 release/profile。
- 一个新增稳定端口可由已有端口的明确表达式推导，支持的调用点自动迁移且旧求值顺序保留；实际独立业务门禁仍决定能否提交。目标产物不再独立维护。
