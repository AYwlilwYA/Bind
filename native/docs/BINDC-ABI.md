# BindC: 本地 C 能力库，不是第二个语言执行器

Bind 的结构、稳定端口、局部执行、上下文/激活及版本事务不变。**Bind 声明与原生 provider 是两回事**：

- Bind graph 的 import 稳定 ID 声明 package/version/operation/ABI/stable PortID/types；普通 call 连接槽。它不指定路径、symbol、裸指针、布局偏移或如何安装代码。源语言迁移器可按独立、版本固定的 BindC/BindCpp 规则把合法源调用转成同一稳定 ID/槽边，不需要重新翻译库函数。
- 真 C provider 提供 C 实现的底层能力；现版本 src/c_provider.c 是 gcc C11 编译的数值/布局/字节/opaque resource 实现，不是 Python 或 Bind interpreter。C adapter 按**已知确定的 C 签名**调用真实 typed C 函数（Pair by-value、pointer+length、Counter*），不猜任意函数指针签名。已编译、受信任的相同 ABI provider 也可作为链接输入；当前实际验收使用静态 C object；未加入任意动态 DSO 装载。
- HostRegistry 与 provider manifest 是独立可信宿主授权。只有显式注册/命令参数 --allow-host builtin-c 授权已知 BindC@1 某些 operation；默认拒绝。manifest 固定 magic、ABI/version、平台结构尺寸、导出名、稳定槽、类型、layout/resource class，匹配 exact import。VM/AOT 复用相同 provider/adapter ABI 和 native 实现，链接同一已编译对象或编译同一 C 源码；若后者，不宣称机器码逐字节相同。Bind 不变成 C 业务包装器，也不为每个库重做一套语言。

## C ABI v1 最小边界

include/bind_c_abi.h 定义确定的 C11 可编译 descriptor、Arg/Result 和一个 adapter 函数签名 int(const BindCArg*,size_t,BindCResult*)。同一个清晰边界支持：

| Bind | C ABI |
|---|---|
| i64 / bool / unit | int64_t、规范0/1、无数据；C status错误返回，signed溢出明确拒 |
| record{x:i64,enabled:bool,y:i64} | 可信 manifest 声明实际 C Pair 的 sizeof/alignof/offsetof 和字段 scalar width；宿主按字段拷贝并检查重叠、范围、对齐及精确字段；输出padding不当业务数据；实际C函数接收by-value struct并产生struct结果 |
| list<i64> bytes | 每元素0..255；有界 pointer+length；输出宿主先分配固定容量，检查adapter返回size≤capacity及pointer/capacity不变，不读取任意返回地址，含NUL/255 |
| {resource:"BindC.Counter"} | Heap上的封闭typed Ref及专属registry ticket，实际 C Counter*只存在宿主ticket；检查包版本/类/heap/是否活跃。C create malloc、使用后 close 精确free一次，重复close/use拒。逻辑GC回收未释放的ticket调用同一真实C destructor。 |

C ABI能力均保守标为 external。即使纯数值示例，也不以未经验证的purity假设放进atomic重试。ForeignCall静态及运行时拒atomic，宿主无grant/签名/范围错误明确拒；暂停结果只能从真正受权host完成，不能用任意resume伪造。Native C status在边界变错误，不重试可能发生外部效果的失败。C/C++ adapter 必须在自己边界捕获异语言异常并返回状态；不能允许任意外部语言抛异常穿过 C ABI。此版本不支持任意 C variadic、任意平台指针布局、未声明函数指针/裸指针、跨模块自动C++ABI/模板/GC对象、可重入异步callback、动态加载未知库、运行时向不受信任C代码提供权限；受信任 native provider 无内存隔离，不是防恶意C任意写越界的沙箱。Host可以直接用同一 HostRegistry/Import 调用确切能力，不需要转换整个Bind程序或C++ ABI。

## 已实现的 provider/示例

BindC@1：
- i64_add(a,b)
- pair_adjust(value)
- bytes_reverse(bytes)
- counter_new(initial)
- counter_add(handle,delta)
- counter_close(handle)

examples/bindc_demo.json 普通 Bind 结构顺序连接六能力，期望 sum=42、pair{x:12,y:5,enabled:true}、reversed=[128,17,255,0]、counter=15；明确close未把裸handle送入JSON。程序业务关系没有编进C provider。provider诊断 bind_builtin_c_live_counters() 只给测试/可信宿主检查真正C malloc/free 次数，不是图内操作。

未来 BindCpp/BindRust 用固定 C ABI adapter 或明确独立宿主协议复用机器码，翻译源语言语法规则另由库声明版本化，不承诺任意已有C++/Rust ABI自动兼容。
