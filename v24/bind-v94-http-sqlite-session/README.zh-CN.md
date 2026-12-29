# Bind.DB.MemorySession@1：独立 SQLite 内存会话与有界 HTTP 顺序服务的明确组合

这是两个已有外围能力的组合，不是新的底层语言规则。旧 Bind.DB.Typed@1 的 graph-managed opaque Connection 和旧运行权限保持不变；现有 schema5 独立 loader 不支持 opaque resource 形状，故本库在明确限定的新外围会话内由 host 持有一个实际内存 SQLite 连接。仍是原已审核、静态链接、sealed SQLite 3.46.1 provider 及其原 SQL authorizer/事务行为；不复制 SQL 引擎、不开放任意混用 provider。普通 Bind 包复用旧 DB.Typed@1 的15个原 cell/参数编码/结果解码等函数定义，只将 execute/query 的连接 port 改为这个明确会话角色，增加绑定 BDS1 请求 envelope。原 BDB1 绑定参数与 BQR1 查询结果字节未改。连接是实际旧 provider 的 opaque handle，仅 host 内部持有，并非隐藏的第二份业务数据或模型。

## 可用接口

- null(), integer(value:i64), text(value:text), blob(value:list<i64>) 构造普通 Cell。
- execute(sql:text, params:list<Cell>) -> {ok:bool, sqlite_code:i64, wrapper_error:text, changes:i64}
- query(sql:text, params:list<Cell>) -> {ok:bool, sqlite_code:i64, wrapper_error:text, columns:list<text>, rows:list<list<Cell>>}

同一运行内所有 SQL 共享一个独立的实际内存连接；首次合法 DB 操作才打开，退出/异常时实际释放。默认不授权。旧 provider 仍禁止 ATTACH、graph 自行 BEGIN/COMMIT/ROLLBACK、PRAGMA、扩展等权限，单个 execute 仍由原 provider BEGIN/COMMIT/失败 ROLLBACK；不存在跨 HTTP 请求的通用事务或后续 Bind 异常时撤回已发生的外部效果。SQL 不开放文件路径或远程数据库，仍旧最大32参数/行/列，SQL≤8192B，参数 frame≤16384B，结果≤65536B，其他原 provider 约束不变。旧 SQLite 按原语义产生的约束失败是 recoverable 结果，错误外部 frame/FFI 调用才是 trap。

## 独立 DB 程序

已安装本库及相应 demo/db-app.json、demo/db-app.lock.json 在本地可读；BIND 为当前主入口，LIBRARY 为精确锁库目录：

    "$BIND" run --package db-app.json --package-entry run --library-dir "$LIBRARY" --library-lock db-app.lock.json --allow-host sqlite-memory-session

实际输出包含 qty=15，SQLite CHECK 失败275、已拒绝且读回仍15；原内存连接实际释放。此授权没有监听端口。

## HTTP 库存业务组合

示例以真实普通 Bind 函数处理 GET /stock/alpha 或 /stock/beta、POST 同一路径（正文为有界十进制调整数量）、DELETE 同一路径。初始化 alpha=10、beta=3；通过参数化 SQL 实际修改/查询，qty 非负 CHECK 失败返回409并原 SQLite 单语句回滚，非法输入400，条目不存在404。独立 Python SQLite oracle 验证每次响应以及最终合计。业务示例是合成测试，非用户业务批准。

从一个终端，用两个分开的明确授权运行。count 是程序计划处理的数量，listen-max-requests 是独立 host 上限。只绑定自己有权占用的 127.0.0.1 空闲端口，例如8123：

    "$BIND" run --package app.json --package-entry run --library-dir "$LIBRARY" --library-lock app.lock.json --args '{"count":4}' --allow-host sqlite-memory-session --allow-host stdlib-http-loopback-sequential --listen-port 8123 --listen-timeout-ms 10000 --listen-max-request 4096 --listen-max-response 4096 --listen-max-requests 4

另一个终端依次请求：

    curl --noproxy '*' http://127.0.0.1:8123/stock/alpha
    curl --noproxy '*' --data-binary '5' http://127.0.0.1:8123/stock/alpha
    curl --noproxy '*' --data-binary '-100' http://127.0.0.1:8123/stock/alpha
    curl --noproxy '*' http://127.0.0.1:8123/stock/alpha

预期10、15、409 constraint rollback、15；最终总18。每请求仍独立 socket、严格顺序、独立序号；单一总 I/O deadline，最多32连接、每端4096B、不可任意地址/公网/DNS/TLS/keepalive或并发处理。程序退出关闭监听、连接和 DB。无持久 DB、无用户工作区业务批准。若任何声明、grant、端点、角色不匹配，拒绝执行。

## Linux AMD64 独立原生

CORE 为当前安装中的 bind-v94-http-sqlite-session/bind-core-session：

    "$BIND" compile --package app.json --package-entry run --library-dir "$LIBRARY" --library-lock app.lock.json --core "$CORE" --core-sha256 c444d1b710bc943e4244cf2ab1b6a608dbc0f6a2b2804eaff488c10544863714 --target x86_64 --emit shared-native-executable --output stock-http
    ./stock-http --args '{"count":4}' --allow-host sqlite-memory-session --allow-host stdlib-http-loopback-sequential --listen-port 8123 --listen-timeout-ms 10000 --listen-max-request 4096 --listen-max-response 4096 --listen-max-requests 4

另可用同一 core 对独立 DB demo 编译并仅授 DB session。原 independent schema5 wire 完整加载、同一静态 C provider、实际机器码 region/NativeFrame 严格验证及专用 marker，不通过解释器回退。仅完整精确两对能力可有8192总 machine-site上限，其他旧4096总界维持；每函数4096、最大64函数、checked IR≤1MiB、机器object≤8MiB、执行预算和运行 frame 限制未放宽。原4096对真实6068 ops拒绝保留；新独立验证8190真实source/native可执行，8194总数及4204单函数不能生成 ELF。该额外容量是新 kit 的实现界限，不是语言规则。

14组三路真实运行（42次，含库存9请求243918步同值、schema5 DB-only、错误权限、生命周期、容量）、21个重新计算摘要的伪造 wire 拒绝、2个缺/错 native marker拒绝、2个错误原生目标拒绝。旧 SQL authorizer 真拒绝代码、旧 V93/V92/V91网络与 V44 文件/DB resource 实际回归均保留。SQL 错误、HTTP frame 错误、graph trap 后已提交单语句及所有资源关闭的证据分别记录，不把外部效果说成可事务回滚。
