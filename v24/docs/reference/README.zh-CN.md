# Bind 语言能力查询（V26 语言 + V27 纯值原生）

**V31 增量能力：** [updates-v31.json](updates-v31.json) 为实际最终版本补充，原机器字典和早期补充仍各自保留。

**V30 增量能力：** [updates-v30.json](updates-v30.json) 记录准确交付的纯集合命名 profile、稀疏索引、限定独立目标修复、实际 C++ 反向投影和实验模块 AOT。旧字典继续保留版本区分。

**V29 增量能力：** [updates-v29.json](updates-v29.json) 记录实际交付的命名 profile、持久 Map、认证派生索引、声明自有包的签名、受限提取与 C++ 语义导入。基础字典和V28补充仍保留版本区分。

**V28 增量能力：** [updates-v28.json](updates-v28.json) 是实际交付的明确补充，包含 node-edit-v1、break/continue、精确常量记录字段与可选统一纯值原生 profile。下文原 V26/V27 字典保持原版本语义；请勿把 V28 可选核心冒称旧默认。

[返回新手指南](../START-HERE.zh-CN.md) · [给 AI 的开发操作](../AI-GUIDE.md)。GitHub 源码预览内可直接查询字典与例子；这里的 selfcheck 需要独立安装对应记录的 V27 完整开发 kit，不是旧 V26 入门包或任意重编核心。字典区分默认核心、显式替代核心与 V27 纯值原生，不等于所有 profile 都在当前源码预览可运行。
这是程序员、AI 都能直接查的语言说明。它不是语言设计愿望清单：以真实编译器、检查器、实际库文件和已有运行证据为准。

## AI 先查，不必翻编译器源码
在本目录直接运行（输出是 JSON）：

    python reference.py syntax
    python reference.py operation bind
    python reference.py primitive add
    python reference.py primitive select
    python reference.py type sum
    python reference.py profile invariant_native_v27
    python reference.py library Bind.Std@9 list.map
    python reference.py library Bind.Std@9 map.lookup
    python reference.py extension-operation float_binary
    python reference.py example stable_call
    python reference.py search 加法
    python reference.py unknown

capabilities.json 是完整字典：primitives 按内建运算名、operations 按表达式或激活名、types 按类型名、libraries 按包版本与导出函数名、profiles 按真实后端查询。每条有可写字段、精确声明签名（包括参数数量）、语义、求值次序、作用、常见拒绝码、支持边界及版本身份；signature 是解释性的类型规则，declared_signature 是真实前端注册的类型接口（any 只是动态边界，不能当任意语义都正确）。

## 最小语言规则
- 程序是一个权威对象图，不是多份互相同步的代码。可执行平面源码是 JSON：schema=1，entry 选入口定义，defs 存定义；每个定义有 params、returns、body，可选 type_params、exits。组件级源码可经版本化包和 lock 解析为有唯一身份的程序。
- 新变量：bind，target 是局部名，value 是表达式；ref 用于读取。bind 的 value=null 表示解除绑定，用 const(null) 才是绑定 unit 值。记录、列表、Map 中 put/append/remove 等返回新值；需要真正可变资源时使用显式 cell/状态等，不能依靠别处自动猜。
- 加减乘除是内建 prim，不用额外库。例：{"op":"prim","name":"add","args":[{"op":"const","value":2},{"op":"const","value":3}]} 返回 5。
- 条件：activate once；循环：activate keep，每轮先检查布尔条件。and/or 短路；select 是值选择，三个实参先求值，故不能用它代替惰性 if。
- 函数：call target 指稳定 DefID，args 是有顺序的 {port,value} 数组。1个函数只有1份本体。实参的先后由数组决定，不是参数名、显示位置或 ABI 排列。例：先给 b=7、再给 a=4，subtract(a,b) 仍为 -3；见 examples/stable_call.json。
- 类型：i64、bool、text、unit、明确宽符号整数、list、record、Map、Sum、词法泛型。Map 不是任意 record；Sum 是明确列出的带标签分支，match 必须穷尽。V26 alternate 精确角色类型不能被分支合流偷偷退成 Any；完整同一见证可复用，确知空列表可继承准确类型，普通未知列表仍未知。不同业务角色可用不同单分支 Sum 表示，完整通用名义类型描述符尚未支持。Float 是独立解释核心，不是 V27 native 的已有能力。
- 业务约束：单独的 typed Bool predicate 观察指定输入、正常返回值或受支持事务的 before/tentative 状态；字段明确列在 JSON 中。编译通过不是业务正确。真实 Project 更新必须独立批准旧规则、实际 Gate 与精确小提交 CAS；目标不清楚不能自动更改。
- 任务、事件及事务：spawn、emit、wait、join、atomic 是激活语义，资源权限和 scheduler 配置必须是运行环境显式授予。不能因为某个导入存在就声称已授权。

## 三类能力不要混淆
1. 内建积木：上述构造与注册 primitive，由真实编译器检查并组成程序。列表排序并不是新语法。
2. 普通标准库/兼容库：Bind.Std@9 提供普通版本化定义（list.map、CSV/JSON、Base64、UTF8、Map 等），Bind.Percent@1 等组合这些定义。包版本和 lock 精确，不默认发放 host 权限。部分老 option.* 是 record 表示；不要与新 finite Sum Option 混用，查询真实签名。Bind.IO/DB/Native/Cpp 是受控宿主接口，须显式 grant，非所有平台都可用。
3. 编译器/开发工具：check/run/compile、C/Python 受限互转、C/JS 独立目标、签名同步、业务目标、流程图、预测、纠错、Studio；这些不是执行语言新增语法。自动派生签名可在已知安全调用点捕获旧实参一次并计算新端口，动态引用、未知、效果冲突拒绝。预测与纠错仍有明确有限证据范围。

## 版本与编译
默认真核心是旧稳定 pin；V26 的更强类型核心需要明确选择。V27 的匹配 native kit 已真实直出 Linux AMD64 PIE，限定当下纯普通值及直接泛型/record/Sum/Map；其余约束、并发、资源仍按各自旧核心的独立匹配 profile 使用，不能把 V27 的纯值机器码称完整生态。
可运行简单程序：

    bind run --source examples/add.json

对更强替代核心，精确路径和 SHA 请查 profile invariant_alternate_v26；对机器码编译查 profile invariant_native_v27，不能换成未知 core。自检如下：

    python selfcheck.py --release RELEASE_ROOT --bind RELEASE_ROOT/bind-public-cli-release-v27-next/bind --output NEW_EVIDENCE --native

没有 V27 native kit 就省略 --native。自检不编辑源文件；它核对真实注册名、库包版本哈希和导出签名，并运行实际公共入口/可用的独立 checked IR/明确的原生例。若新版本改变某项规则或 pin，自检会明确失败，不能把旧说明继续当真。
