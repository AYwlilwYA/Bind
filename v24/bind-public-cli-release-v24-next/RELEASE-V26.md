# Bind V26 开发版
继承精确 V25。任何语言的 AST/语义分析由成熟解析器负责，Bind 仅维护单一权威对象、类型及业务约束；目标代码是可重新生成的执行产物。所有不支持的语义明确失败，不能偷偷换成另一份权威或降低原规则。
- JS 目标支持闭合 Sum/Result/Map 和嵌套组合、typed endpoint、严格 UTF8：92 例实际 VM/独立 IR/Node 一致，旧46重跑；尚不支持一般泛型函数、外部资源、完整异步/浮点。
- C 独立目标编译普通 Bind（GNU C11 LP64、8整数宽/Bool、显式溢出与求值顺序）：60例/120次真实 GCC/UBSan 对照；不支持业务约束/资源/不适合的聚合时拒绝。没有其他语言导入前置要求。
- C 函数指针声明：直接复用 pycparser AST，结构化输入输出。如 signal(sig:i32,handler:CFn(i32)->unit)->CFn(i32)->unit；外部 CFn 描述并非已可执行的 Bind closure，平台特殊值、异步回调执行未支持。
- V26 备用核心：完整业务角色、Map/Sum witness 与泛型不能跨分支合流退为 Any；已知空列表可继承准确类型，不猜普通未知列表。实际9个旧错误通过的源码与旧独立IR被新Core拒绝，15组合法和11原程序回归通过。默认核心和旧 V25 备用核心不变，未验证新备用核心 native。
- 同一独立业务目标、实际输入和虚拟环境下跨版本流差异：actual retained/regression/recovery/unknown；不把分支差异称因果证明，不改批准目标。
- Studio 派生参数规则编辑：明确旧PortID、纯运算一次配置并在已知安全的直接调用迁移，原独立门禁和实际执行；动态和不安全上下文拒绝。真实HTTP/DOM，未声明真实Chromium视觉。

公共命令：
    bind compile-target --target c --source ordinary.bind.json -o NEWDIR/program.c
    gcc -std=gnu11 -O2 NEWDIR/program.c -o NEWDIR/app
    bind inspect-c-declaration --source signal.c --namespace libc --abi lp64-signed-char
    bind goal-diff --help
C输出完整三件 portable C/checked-width头/manifest，独立真实23次GCC UBSan执行公共CLI通过。信号声明actual AST且不授予回调执行。V25原入口仍保留。
集成后 Studio 严格CLI身份重钉195ae8ec…；根真实重跑派生UI HTTP/DOM，独立业务门禁、旧历史、运行、便签以及拒绝控制通过。根还实际重跑JS闭合类型92用例、C公共19生成/23 UBSan执行与旧回归、跨版本目标3回归4保持6未知、类型共用Sum两支和静态不合法角色拒绝、公开C声明。原始14目标仍完全相同。
