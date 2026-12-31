# Writer 形状的可独立复用捕获提取器（研究源码）

这是已审阅的自有 Python 纯转换组件，不是能独立编译任意 C 的工具。已保留37个原受审内部函数的字节，另有一个显式脱离态入口 lower_captured；没有原真实代码的输入捕获、结果样例、运行回执或历史程序图。

## 调用边界

调用形状为 lower_captured(raw_bytes, ssa_bytes, metadata_bytes, Raw)，四项由调用者实际提供：

- 真实编译器产生的 GCC raw tree dump（bytes，最多2MiB）与 SSA dump（bytes，最多1MiB）；仅支持该 Writer 证明形状的函数段。
- 调用者提供的 Clang 类型/对齐/字段元数据 JSON（bytes，最多1MiB），严格 UTF-8；本组件对实际提供数据做有限结构一致性审查，不取得编译器或原文件来源证明。
- 可调用的 Raw reader factory，例如本目录上一级现有 [自有 GCC 布局读取组件 Raw](../gcc_structured_layout.py)。本模块不会身份认证这个 factory；调用者应独立选择核验其实现。仅在自己可信编排中传入 callable；不能将未知 callable 视作安全受限解析器。

输入包含 write_bytes、write_le、query_header 的固定 Writer 形状。已审范围包括明确 u8/u16/u32 等固定宽度与受限写入/复制、结构体布局、静态闭合的调用与控制证明；不支持任意 C、宏扩展、一般指针/别名、系统调用或任意可移植平台。模块自己不打开输入文件，不运行编译器，不读取参考预期值，也不接受 trusted-origin 布尔、令牌或调用者自称批准的参数。结构不满足则拒绝，不自动改写输入迎合结果。

返回两项：三入口的未核验 detached wire 草案和结构证明报告。报告明确 origin_status=UNVERIFIED_ORIGIN、compiler_origin_verified=false、raw_reader_authenticated=false、original_check_executed=false、runtime_executed=false、authority_created=false。即使合法形状通过，也不等于输入真实来自编译器、checked Bind 图、原独立规则通过或实际运行。真实编译器来源与工具身份须在另一个受审监督器中独立核证，随后真实原 Bind check/translate/check-ir 和运行验证；本目录不含 该监督器、独立安装/CLI 或可以直接重现本次真实来源捕获的完整材料。

## 实际验证范围

先前独立真实来源工作已经对这三个入口的原定138项进行了原 C normal/UBSan、Bind 源码与独立 IR 的完整有界状态对照（276次实际 Bind 执行，55项业务成功、83项预期业务失败）；见 [现有目标记录](../../docs/GOAL-MAP-V145.zh-CN.md)。本次新纯接口另对先前保留的同一编译器捕获做实际重放，三份输出草案各47,993字节，与此前独立真实静态形成的草案逐字节一致；这只是同一捕获的纯转换重验，非新编译器捕获、非新 Bind check/translate/check-ir、非新业务运行/批准。不能将旧138项计为这个新 wrapper 的新运行。没有一般 C/SQLite/任意 ABI/直接原生、整 Linux 或当前正式安装的新通过声明。

沿用原 Bind 0.1 与 MITNC 许可。仅公开自有纯组件源码；不公开第三方原代码、私有原始捕获或由其形成的程序图、二进制、历史回执/权限。本组件始终显式标记来源未验证，后续需真实独立监督和验证。
