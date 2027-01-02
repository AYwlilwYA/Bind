## 公开统一入口26实际回归

公开 Git 42f86d773dacdf8df7b2c1a295790576c490a251/tree21542023ae7964db4ca780d90ca2fd58166e2c5d 已真实 clean 检出。真实根 bindlang SHA cc6af610…f699，dispatcher SHA f3491336…20f4，current/unified-525 helper SHA432219af…ccf5/9108ff8…ffbc。

直接使用该公开根和原真实 current521 context：默认17项7305B、显式radix-25完整25项10782B、显式radix-26完整26项11158B、精确ParseRadix唯一行551B，均与此前独立候选实际查询逐字节一致。唯一包SHA796b6150…cb89。四次库查询均明确approval_granted=false、workspace_created=false。原 branch verify --help 和 file --help 输出也逐字节相同。仅真实只读公开查询，未执行prepare/Gate、未建Store、未迁移或修改任何已有工程。
