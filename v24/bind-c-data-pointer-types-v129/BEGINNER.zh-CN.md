# 怎样读懂 C 库的复杂函数声明？

先只看类型，不运行它。下面是一个 C 函数声明的等价简明类型表达：

C：
    typedef void (*handler)(int);
    extern handler signal(int number, handler action);

Bind 类型视图：
    signal(number: i32, action: CFn(i32)->unit)->CFn(i32)->unit

图：
    number: i32 ─────→ [signal] ─────→ 原 handler: CFn(i32)->unit
    action: CFn(i32)->unit ──↑

这里 CFn 表示外部 C 函数引用的签名。返回的是另一份同签名的外部函数引用，不是普通函数体，也不表示可以注册系统信号。

另一个常见例子，排序函数的比较回调：

C（仅用于声明检查的精简片段）：
    typedef unsigned long size_t;
    typedef int (*comparator)(const void *, const void *);
    extern void qsort(void *base, size_t count, size_t size, comparator compare);

Bind 类型视图：
    qsort(base: CPtr<void>, count: u64, size: u64,
          compare: CFn(CPtr<const void>, CPtr<const void>)->i32)->unit

图：
    base: CPtr<void> ─────────────────┐
    count: u64 ──────────────────────┤
    size: u64 ───────────────────────┼──→ [qsort] → unit
    compare: ┌───────────────────┐───┘
             │ 两个只读类型指针输入 │
             │ CFn → i32           │
             └───────────────────┘

CPtr 只是 C 外部数据指针的类型描述。const 是 C 被指向类型的限定，不是 Bind 已授予的访问权限；没有证明地址有效、长度、所有权、别名、线程和指针生命周期。qsort 原地修改内存且可能调用比较函数，目前仅检查声明，不表示已可执行。

操作：将精简声明保存为 header-cut.c，执行
    bind inspect-c-declaration --source header-cut.c --namespace demo.sort --abi lp64-signed-char

这是 V129/V106 候选新增的数据指针声明范围；V105 已恢复 signal 原功能，但 qsort 当前正式 V105 仍正确拒绝。正式 V106 需实装复验。原始 C 类型、外部符号和各参数 PortID 独立保存在描述符中：改显示名称不会自动改变真实 C 连接或 ABI。实际调用要使用已审核的库适配器和明确权限，不能把声明检查输出当可执行程序。
