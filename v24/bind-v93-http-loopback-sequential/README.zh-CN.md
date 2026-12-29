# Bind.Http.LocalServer@2：有界顺序本机 HTTP 服务

保留 V92 的单请求版本 @1 及原权限不变。@2 的普通 Bind receive/reply 函数签名和函数体与 @1 完全相同，只显式选择另一个受审查的 C ABI provider（Bind.HttpTransport.LoopbackSequence@1）。新增的是外围 host 生命周期，不是语言积木。原有 activate keep 和普通调用/变量就能处理依次到来的请求。

- 只绑定固定 127.0.0.1，调用者显式允许 stdlib-http-loopback-sequential，并指定实际端口、总 I/O 时间、每请求及响应字节上限、最多接受多少条请求。默认无权限、不开端口。
- 只接受 1..32 个独立 TCP 连接；每个连接只处理一条 HTTP 消息并关闭，之后才接受下一条。内核可能暂时排队后来的连接，并不表示多个请求并发处理。没有 keep-alive、并发 handler、公网/DNS/TLS、任意 graph endpoint。
- 所有连接共享首次 receive 开始的 monotonic I/O deadline（1..10000ms），第二次接收不重置；每个 request/response 上限1..4096B，总量因此受 req_cap×max_requests、response_cap×max_requests 限制，图计算另用原有限步数预算。每条真实已接受的连接有局部序号、接收/发送计数、是否完成 frame/reply、关闭和失败信息，不会重新使用前一个连接的缓冲或序号。
- 图上的计划请求数是普通业务参数，不自动等于 host cap。计划小于授权上限时，正常结束关闭监听端口；超过授权上限时，下一个 receive 在任何额外 accept 之前停止。0 次或尚有未回复请求而结束是 E_INCOMPLETE。连续两次 receive、连续两次 reply、先 reply、运行异常、传输失败均关闭资源。已发送的响应不具备事务回滚。
- 原 V92 CRLF+严格单 Content-Length 帧边界实现逐字节复用（SHA 006b744078208f0196cad5e28a5d809eee278709ff01ef8801de62283417d0c6），真正的 HTTP 语义仍由普通 Bind.HttpMessage@1 独立解析和生成。不能保证发现晚到 pipelined 字节，但从不处理同一连接上的第二请求。

## 实际示例

准备已安装的本库 @2 及精确依赖组成的本地 LIBRARY、示例 app.json 和原 lock.json。BIND 为当前主入口；确认自己有权监听的本机空闲端口。示例计划三个请求，授权上限也是三：

    "$BIND" run --package app.json --package-entry run --library-dir "$LIBRARY" --library-lock lock.json --args '{"count":3}' --allow-host stdlib-http-loopback-sequential --listen-port 8123 --listen-timeout-ms 10000 --listen-max-request 4096 --listen-max-response 4096 --listen-max-requests 3

在另一个终端，明确本机服务已实际运行时，依次测试三个普通 HTTP 请求：

    printf '\001\002\003' | curl --noproxy '*' --data-binary @- http://127.0.0.1:8123/accumulate
    printf '\004\005' | curl --noproxy '*' --data-binary @- http://127.0.0.1:8123/accumulate
    curl --noproxy '*' http://127.0.0.1:8123/sequence

实际初值0，普通 Bind 局部业务 total 经两个请求更新6→15，第三个返回 sequence=3。/sum 只计算此请求体、/echo 原样返回当前请求体、/health 返回 healthy、未知路径404、清晰帧边界但 HTTP 语义非法返回400，均不会错误覆盖累计变量。三次完成后程序退出、监听和已接受连接全部关闭。

## 原生 Linux AMD64

CORE 为 bind-v93-http-loopback-sequential/bind-core-sequential。编译不自动监听、不授权：

    "$BIND" compile --package app.json --package-entry run --library-dir "$LIBRARY" --library-lock lock.json --core "$CORE" --core-sha256 b91fa83216ddc754eb21e6a2e7fc1e0743fa890bbf90f59a35ae513e301711d8 --target x86_64 --emit shared-native-executable --output sequential-http
    ./sequential-http --args '{"count":3}' --allow-host stdlib-http-loopback-sequential --listen-port 8123 --listen-timeout-ms 10000 --listen-max-request 4096 --listen-max-response 4096 --listen-max-requests 3

独立 loader 核对同一 checked schema5 wire；实际 NativeFrame site 和独立 native marker 绑定原 checked IR SHA，无解释执行回退。此能力目前限普通独立 source/锁定 package，未声称支持工作区业务批准。服务不是生产公网软件。

## 实证

23组三路真实执行，共69次：7请求业务状态和错误隔离、32请求上限（692703 ticks、2625 native regions）、计划小于/超过授权、累积 deadline、请求级异常、真实 curl、多 client 排队但不并发、显式权限拒绝、异常关闭等。第二个客户端在第一条未完整请求期间实际150ms无回应，完成第一条之后才获得 sequence=2，三路均43814 ticks。第二次未完整请求从进入到超时约435–439ms，而不是重新得到1500ms。20个重新计算SHA的伪造IR拒绝、缺/错原生 marker 拒绝、错误 native kit/target 无产物。旧 V92 单次服务、V90/V91 客户端和 V44 文件行为按旧 checked wire 验证不变。所有业务样例为独立合成测试，不是用户实际业务批准。
