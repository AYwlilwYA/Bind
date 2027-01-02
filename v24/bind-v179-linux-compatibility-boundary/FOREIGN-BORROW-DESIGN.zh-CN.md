# 从纯 ILP32 到真实 dupfd：外部借用对象设计边界

当前没有已经验证的 external raw C global pointer capability 组合。真实 GNU89/ILP32 纯值入口拒绝 pointer/global；`sys_dup→dupfd` 不能以复制全局为纯输入代替其实际状态访问。以下是基于现有公开源码与已有实际证据的下一阶段设计，未实现或验收。

可复用的现有能力（不新增语言底层语法）：

- [整数位宽](../core-source/include/integer_width.hpp) 与 [C promotion](../bind-c-width-bidir-next/c_integer_promotion.py) 已有8/16/32/64位规则；原 ILP32 研究 guard 仍限定 i32/u32/Bool 并拒绝有符号左移，不擅自打开更宽范围。[真实 dupfd 语义清单](DUPFD-NEXT.zh-CN.md) 提供 u16 f_count 和动态 shift 的精确边界，未来需验证其原始 promotion/存储。
- [现有 C 字节内存 SSA](../bind-c-gcc14-byte-memory/memory_ssa.py) 有 region+offset、alive/init/bounds 和局部同 slot；但只支持私有 root 栈等限定范围，不能当作外部 C global。
- [可变数组原候选](../bind-c-mutable-array-next/src/mutable_array.py) 已有显式 linked module state/DataID、读写 footprint；不是内核物理地址或任意 C alias。核心 [value/Ref](../core-source/include/value.hpp) 有内部 heap identity；内部 cell 写入的 atomic 约束也不能直接替换原 Linux 的调度和同步语义。
- [已有 C ABI](../../native/docs/BINDC-ABI.md) 与 [核心 C ABI](../core-source/include/bind_c_abi.h) 使用明确宿主授权和不透明 resource/ticket。当前受支持的 owned handle 不能直接当借用且可空的 `file*`（释放所有权与复用身份语义不同）。[CPtr 类型研究](../bind-c-data-pointer-types-v129/README.md) 也不是地址、生命周期或访问权限的授权。

## 最小下一层设计

以可信外部 adapter 明确绑定原 C symbol `current`、真实 ILP32 source-set/layout 和受限对象目录/借用 lease。每次真实 SSA 中的 global load 仍获取对应 task 对象身份，不能冻结 `current` 为一次纯值。对已获得权限的 slot 做一次可空观察，再在同次观察下取 identity；复制 slot 必须保留原同一 file identity 及真实写回，随后按原 SSA 重新读取。mask/f_count 分别按已验证的 u32/u16 宽度从真实对象读取或写回，检查 index、offset、layout、lifetime、alias 与适用的同步前提。身份 token 不能伪造，不能访问未授予的任意地址；清理借用包装只结束 lease，不释放外部 file/task。仍需实际证明对并发 `current` 切换、失效、写入时序的处理，未知即拒绝。

不能把整个 dupfd 都藏进一个 C callback，否则只验证了 C。图应表示原循环、条件、位操作、计数及具体 typed load/store effect，独立比较完整状态和返回；只有实际可信 adapter 执行边界负责真实外部布局/权限。这个设计不是现有正式 primitive 或已可用的 capability。

## 真实验收顺序

1. 保持原已证 GCC GNU89/ILP32 SSA/ELF 身份，先在合法 i386 执行环境测未修改的真实 descriptor 闭包（本环境尚未有可用 i386 emulator，旧宿主 Exec format errno8）。
2. 独立真实 C 小闭包验证同一 alias、不同 alias、null/bounds、lifetime、未授权负例及状态访问次序；不运行普通 C UB，不偷加事务或隐含所有权。
3. 再映射原 dupfd 的真实 SSA，与原 C reference、Bind Source/独立 IR 比较返回值、位置、mask、count、同对象 identity、重复调用、错误及状态效果；当前无法证明并发变化时必须显式 UNKNOWN/拒绝。
4. 在合法 system emulator 先验真正未修改的 Linux reference 进入用户态 marker，再做已证明替换对象、重链和真实启动；用户态模拟器不是系统启动。未迁移的其他内核模块继续标为没有转换。
