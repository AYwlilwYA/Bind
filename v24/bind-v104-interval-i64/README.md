# Bind.Interval.I64@1（普通 Bind 0.1 纯库）

处理工作时间、重叠的日志时段、文件区间和资源窗口时，不能简单累加每个区间的长短，因为重叠会重复计算，也不能把两端点同时当成含尾边界。

本库使用 i64 半开区间 {start,end} 表示 [start,end)。start<=end；相同端点是空区间；反向区间错误，不暗中交换。负端点及 i64 MIN/MAX 可作为明确坐标；因 end 不含在内，不能用 MAX 表示包含最大整数点的右边界 MAX+1。区间单位由调用者定义（分钟、秒、字节等），不得混用。本库不是时区/当前时间/文件读取器，不授予权限。

| 函数 | 结果 Result |
|---|---|
| normalize(items) | 排序、去空、合并重叠或相邻区间；canonical 输出按 start 升序且严格不重叠、不相邻 |
| union(left,right) | 并集 |
| intersection(left,right) | 交集 |
| subtract(left,right) | 左集合减去右集合（不是对称差） |
| covered(items,query) | 是否完整覆盖 query；空 query 在源有效时为 true |
| measure(items) | 去重后总区间长度，若任一长度或总和超 i64 MAX 则 typed Length error |

全部输入先验证，单批最多4096个原始区间，二元函数两批合计<=4096；空区间也计入输入 cap。错误包含 Limit(kind,actual,limit)，Range(side,index,start,end)，Length(index,total,start,end)（规范化后索引及已累计长度），Order(原已审核排序库错误)。不会返回半个集合，区间端点比较不进行冒险减法；只有 measure 在证明减法、累加安全后计算。normalize 直接复用 exact Bind.Ordered.I64@1，按 i64 复合键 [start,end] 排序，原库无 host grant。所有操作会真实验证/规范化输入；二元运算在规范化后进行有限线性扫描，不声称整体 O(n) 或持久索引。复用冻结语言的既有 prim、typed Result、普通包依赖锁；底层不增规则。

示例：工作日 [540,1020) 分钟，即 09:00–17:00，排除 10:00–10:30 和 12:00–13:00 两段预约。明确业务规则在应用自身的独立 Gate，而不是假称通用库批准了这些时段。输入是手动示例数据，不访问真实日历。

    bind run --package examples/availability.json --package-entry run \
      --library-dir library --library-lock examples/availability.lock.json \
      --language-profile pure-typed-exits-v37 \
      --args '{"booked":[{"start":600,"end":630},{"start":720,"end":780}]}'

结果 [540,600), [630,720), [780,1020)。另外两个样例：收到的块可能越过文件声明范围，求缺失 byte ranges 仅给出该 extent 内的未接收区间；两源 uptime 日志先取并集再计长度。无需额外权限。
