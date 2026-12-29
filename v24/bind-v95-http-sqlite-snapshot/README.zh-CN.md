# Bind.DB.SnapshotSession@1：显式独立的持久 SQLite 库存与顺序 HTTP 服务

这是已有 SQLite 快照能力的普通 Bind 会话适配，而非新的数据库引擎或语言原语。原 V42 受审查 provider / manifest 源码未改，按原精确工具链重新构建出完全相同的原 V42 ELF（SHA 201aa4aa98c9600cb08b6487451c5aecb19088d9a961da9437c7b212ed6ead75），新 core 直接链接该原 provider object。V94 的普通 DB MemorySession 函数定义原样复用，只显式选择不同快照 API role，并提供 publish()。内存会话、旧 opaque resource 快照/SQLite、旧 source/native kit 维持独立，不被覆盖。

## 使用边界

只接受调用者明确给出的已有不可变 SQLite 输入，或明确不同的、尚不存在的新输出；无默认路径、无 graph 路径或 socket/DB句柄。原 provider 沿目录组件 O_NOFOLLOW 验证、拒绝 symlink/sidecar/WAL、不完整或超限 image；输入最大1MiB、SQLite 4KiB页，旧 SQL authorizer 与 bounded query/exec 原语义保持。SQLite 实际处理私有内存工作副本。每条普通 execute 仍由旧 SQLite provider 事务化并回滚失败语句；整个 HTTP 会话不是数据库跨请求事务。

- 仅 query role：必须指定旧输入且不能指定输出；不允许 execute/publish（相同普通 query API，实际 query-only import）。
- 写入 role：完整 execute/query/publish 三操作，必须显式新的输出，旧输入可选；execute/query 类型同 MemorySession。
- publish() -> {ok:bool,status:i64,bytes:i64}。通过原 SQLite serialize、匿名 inode 写入、文件 fsync、exclusive link、父目录 fsync 之后，才以 status0 返回实际持久新快照。Status2 输出已存在，永不覆盖；status7 链接已发生但耐久性不确定，不能宣称未生成文件，也不能自动当作成功。其它原 V42 status 含义不改。
- 新外围 session 在一次 publish 尝试完成后即终止 DB 会话并释放 opaque 连接，禁止继续 DB 操作或重复发布；未显式 publish 的私有更改不会生成新快照。已经 durable 的新文件不因随后 Bind trap 或 HTTP 失败而撤回。旧输入始终独立、不可原位更新。
- 原 snapshot provider 持有父目录描述符和输入内存直到原进程退出的 atexit 清理；本新适配显式释放 DB 连接，网络服务显式关闭全部 socket。不是持久多写者共享数据库，也没有新增任意文件访问权限。

## 三个程序：新建、HTTP 更新、独立只读

BIND 为当前主入口，LIBRARY 为本地精确依赖库目录（本库、Bind.Http.LocalServer@2、原 HTTP/URL/Percent/Std）；demo 中有各自锁。先在明确有权限的新路径创建初始真实库存：

    "$BIND" run --package seed-app.json --package-entry run --library-dir "$LIBRARY" --library-lock seed-app.lock.json --allow-host sqlite-snapshot-session --sqlite-output "$PWD/stock-v1.sqlite"

结果 alpha10、beta3、total13。使用不同新文件，在一个终端运行四请求的本机服务：

    "$BIND" run --package app.json --package-entry run --library-dir "$LIBRARY" --library-lock app.lock.json --args '{"count":4}' --allow-host sqlite-snapshot-session --sqlite-input "$PWD/stock-v1.sqlite" --sqlite-output "$PWD/stock-v2.sqlite" --allow-host stdlib-http-loopback-sequential --listen-port 8123 --listen-timeout-ms 10000 --listen-max-request 4096 --listen-max-response 4096 --listen-max-requests 4

以上两独立能力必须分别授权。仅绑定明确的 127.0.0.1 空闲端口，在另一个终端依次请求：

    curl --noproxy '*' --data-binary '5' http://127.0.0.1:8123/stock/alpha
    curl --noproxy '*' --data-binary '-100' http://127.0.0.1:8123/stock/alpha
    curl --noproxy '*' http://127.0.0.1:8123/stock/alpha
    curl --noproxy '*' -X POST http://127.0.0.1:8123/commit

结果15、409 constraint rollback、15、最后200 committed total=18。前3条只是私有工作状态，输出不存在；只有最后一个空正文 POST /commit 才发布新文件（commit 过早或非空 body 明确409，未提交则不生成输出）。真实 SQL 约束失败回滚该语句；仍可依用户明确决定提交其它成功语句。旧 stock-v1.sqlite 不变。

独立新进程重新打开新图像：

    "$BIND" run --package read-app.json --package-entry run --library-dir "$LIBRARY" --library-lock read-app.lock.json --allow-host sqlite-snapshot-session --sqlite-input "$PWD/stock-v2.sqlite"

返回 alpha15、beta3。再运行 app，输入 stock-v2.sqlite、输出新 stock-v3.sqlite，可继续独立下一次更新；旧输入两份均保持不变。新输出路径必须是不存在的本机路径，不能同输入。无 SQLite 路径/角色/权限的任何自动授权。

## Linux AMD64 直接原生

CORE 为安装内 bind-v95-http-sqlite-snapshot/bind-core-snapshot-session。编译不自动联网或打开 SQLite 输入输出端点：

    "$BIND" compile --package app.json --package-entry run --library-dir "$LIBRARY" --library-lock app.lock.json --core "$CORE" --core-sha256 e221be26149e3f7067dcc3da11a3f2688ae14f34cf9d49b4ef2963d368ed2d9b --target x86_64 --emit shared-native-executable --output stock-snapshot-http
    ./stock-snapshot-http --args '{"count":4}' --allow-host sqlite-snapshot-session --sqlite-input "$PWD/stock-v1.sqlite" --sqlite-output "$PWD/stock-v2.sqlite" --allow-host stdlib-http-loopback-sequential --listen-port 8123 --listen-timeout-ms 10000 --listen-max-request 4096 --listen-max-response 4096 --listen-max-requests 4

seed/read 同样可编译，运行只给明确 snapshot grant 和各所需端点。原工具链完全独立 loader / marker / NativeFrame 原有严格执行 gate；同一 checked wire，实际直接 native region，无解释器回退。组合仍使用已实证的 8192 总机器 site、每函数4096、最多64函数、IR≤1MiB、机器object≤8MiB；独立 snapshot 仍4096。仅支持普通独立 source/精确锁 package，不是已批准工作区。网络仍只本机显式有界顺序请求(1..32)/I/O总deadline/每请求1..4096 bytes；没有公网、DNS/TLS、并发handler、跨请求事务或持久多写者原位更新。

## 实际证据

三路新建、两代独立 HTTP 持久更新、九个独立只读 process，真实文件字节 source/IR/native 相同；最终 v1 alpha10/beta3、v2 alpha15/beta3、v3 beta1。实际两个独立进程竞争同一不存在的新输出，先各自验证并私下更新再同时 commit，每一路恰好一个 status0、一个 status2，原输入和胜者图像哈希不变，竞争不会覆盖。前置权限/端点拒绝39次，23个重新计算摘要的伪造 checked IR 拒绝、2个真实 native marker 拒绝，旧 native kit/标量目标不兼容明确拒绝；无提交/提前提交/请求异常/数量先耗尽时无新输出。已持久发布后的 arithmetic trap 和第二次 publish trap 实际留存首个耐久新文件，明确不把外部效果伪称自动事务。只读 HTTP 查询 role 也实际三路读取，并对 POST 返回405，无写入/publish。旧 V94 内存组合、V93/V92/V91 网络、V44 文件和原 V42 持久 snapshot 重新实际验证。样例均为独立合成测试，不声称用户业务批准。
