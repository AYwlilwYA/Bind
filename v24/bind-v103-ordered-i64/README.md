# Bind.Ordered.I64@1（普通 Bind 0.1 纯库）

已有 Std@9 `list.sort_by` 支持通用比较函数，Table@1 `order_by_key` 支持单文本键。本库补充一个更容易静态检查的有序数据工作流：行有显式 i64 复合键、任意同类型 payload，调用方明确每列方向，不需要动态回调。用于优先级队列、有序事件批次合并、按复合索引查找相等区间。

一行 `{key:[i64,...],value:T}`；方向 `descending:[bool,...]`，false 升序，true 降序。固定宽度 1..8，每一行键与方向宽度完全相同。字典式比较第一处不同的列；不对 i64 取反或相减，MIN/MAX 不发生算术溢出。不比较 payload。

- `sort(rows,descending)` → Result<rows,Error>。稳定 bottom-up merge sort；相等复合键保留原始行顺序。
- `merge(left,right,descending)` → Result<rows,Error>。先验证两个输入已有序且形状正确，线性归并，相等键先左后右，保留各自原顺序。
- `equal_ranges(rows,descending,queries)` → Result<list<{lower:i64,upper:i64}>,Error>。先逐行校验排序与键宽一次，随后每个查询两次二分。返回半开索引 [lower,upper)，没找到时是相同的插入位置，不是假造一个元素；同键重复全部覆盖。

上限：每批4096行（merge合并总数同样4096），最多128个查询，键宽1..8。Error 的 Direction(width)、Key(side,index,expected,actual)、Unsorted(side,index)（首个逆序行）、Limit(kind,actual,limit)；不会在异常输入时返回部分结果或暗中排序。sort 比较次数 O(n log n × k)，merge O(n × k)，equal_ranges 一次 O(n × k) 真实检查加 q 次 O(log n × k) 二分；每次调用仍会验证数据，不谎称整体 O(log n)，复杂度只描述算法比较关系，运行时分配和列表搬运成本另计。没有持久索引/数据库权限、任意 comparator 一致性证明、字符串/语言地区排序或浮点特殊值排序；这些仍使用其他明确的原库或调用者定义键。

实际样例 `examples/priority.json`：任务优先级降序，入队时间升序，同键稳定 FIFO。示例目录和锁在本产品；库自身无依赖。不需要任何 host grant。
```sh
bind run --package examples/priority.json --package-entry run \
  --library-dir library --library-lock examples/priority.lock.json \
  --language-profile pure-typed-exits-v37 \
  --args '{"jobs":[{"key":[1,2],"value":{"id":"a","owner":"dev"}},{"key":[3,2],"value":{"id":"b","owner":"ops"}},{"key":[3,1],"value":{"id":"c","owner":"ops"}}]}'
```
输出按 c、b、a 排。独立业务规则明确决定方向，库不会推断用户优先级，实际标准工作区另有原目标 Gate。
