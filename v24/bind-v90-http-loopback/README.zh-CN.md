# Bind.Http.Loopback@1：明确授权的本机 HTTP 收发（V90）

目前是已有Bind 0.1普通包+现有静态 `bind-c-v1` HostRegistry的最小Linux外围transport实现。**不是新语言规则、不是通用网络栈，也不是原生编译支持。** 纯消息处理仍由原 `Bind.HttpMessage@1`（format/parse）完成，实际连接与收发由一个新的可信静态C provider完成。

`Bind.Http.Loopback@1::request(method:text,target:text,body:list<i64>) -> Result<Response,Error>`：普通包构造显式 Host=127.0.0.1、Connection=close、Content-Type=application/octet-stream、Content-Length；格式化完全使用已有纯 HTTP message 库，拒绝非法target/body后无连接；返回真正接收并经过原解析器验证的状态、reason、headers、binary body。Host头只是协议数据，不是网络目的地。HTTP失败状态（例如404、302）是实际响应而非调用失败；没有自动跳转。

使用已验证本地包源/精确锁的普通运行（示例待本机服务已明确由用户启用）：

```sh
bind run --package app.json --package-entry run --library-dir library --library-lock library.lock.json \
  --allow-host stdlib-http-loopback --loopback-port <明确本机端口> \
  --loopback-timeout-ms 1000 --loopback-max-response 4096 \
  --args '{"method":"GET","target":"/ping","body":[]}'
```

程序图不提供网络地址、端口、超时或权限。显式grant选择精确已安装解释核心，默认无授权，必须每次同时明确实际port1..65535、总deadline 1..10000 ms、max-response 1..4096字节。无DNS/其他IP/IPv6/公网/TLS、无监听、无自动重试/跳转、无文件或其他混合grant、无scheduler/trace/guarded state、无任意动态provider。仅同步解释、单个独立checked schema5确切外部ABI import和根。旧核心/旧schema/旧权限都保留不变。要静态创建普通依赖锁，可显式选已提供新core及其SHA；锁和静态check不授权网络。

传输每进程只允许一次 TCP exchange：非阻塞连接到固定127.0.0.1，显式总单调时钟deadline涵盖连接/发送/接收，发送后关闭发送方向，等待服务关闭其响应方向，资源在所有返回/错误路径关闭。原纯HTTP library限制整个消息4096B、body2048B等、只支持其既有明确HTTP/1.1子集；不支持keep-alive多请求、分块编码、代理、隧道、任意headers、通用HTTP parser等。Transport底层仅验证限长bytes而非HTTP语义；绕过普通HTTP wrapper的确切受信import意味着调用者授权该本机端口的bounded原始bytes，不可声称所有bytes都是安全HTTP。收到超限时只额外读最多1字节确定超限，不返回部分响应；连接拒绝/超时/IO失败为现有 `E_FFI_CALL`，实际host receipt有精确status及socket打开/关闭/发送/接收计数。外部请求已经发送的副作用不可回滚；不要自动重试。该provider固定loopback并不意味着本机服务可信/业务授权，实际user端口需明确允许。

## 证据和边界

旧V44对该foreign import的typed `translate`/独立IR check实际拒绝，不能假设其他签名可用。新source emitter和独立loader仅增加同一既有ABI单一固定精确签名的bounded外部队列准入；输入输出类型从验证的import signature派生，保持旧cursor约束。没有新增解释指令、Value、语法、VM、Linker或业务规则。真实新C调用provider+driver/emit_v5/load_v5四对象，余22历史runtime/link对象逐SHA不改；新解释核心独立身份 `6064c4c634bc0030d08c2fc25cc75a1bddb0738c14dbd732d0b9bec3277cbfc9`，旧V44核心不覆盖。实际独立schema5 wire 22可达定义及1确切external import，source/IR实际相同checked SHA，旧包锁字节完全相同。18项forge每次重算不同IR hash仍被独立loader拒（错误签名、ABI、effect、slot、operand、重复/混合provider等）。

独立合成本地服务真实监听仅127.0.0.1随机端口，测试实际网路收发、请求bytes与Python独立HTTP响应解析/期望一致，真实GET/POST binary/404/302、错误framing和意外request、超限/timeout/connection-refused、非法request/过大body无连接、缺grant/endpoint/mixed/越界/scheduler拒绝。真实source和independent IR每例同结果/steps，完整请求、实际服务connection与EOF、打开/关闭socket及live0保留证据。实际第二次调用同一图被provider单次门限拒绝而无第二socket。旧V44 input/output原文件业务真实回归同checked digest、steps、bytes与host计数。**没有原生执行**：实际compile未产生ELF，public明确E_TARGET_UNSUPPORTED。当前是detached普通调用和独立合成测试oracle，未增加任何标准Project网络scope或声称现有独立审批可授权真实新网络调用，不是成熟所有网络应用支持。

## 集成

将 `bind-core-loopback` 放到安装根 `bind-v90-http-loopback/bind-core-loopback`，普通库 `library/Bind.Http.Loopback@1.json` (raw SHA `a0061dcb92043f3da323c802e4e764122e1f082c562f0992dd27670cc2c98c4b`, canonical `fa4a97aff95612f3aefe179cdbc271fbdc7b7cfe00534ccaf40f7a9778700b45`) 可登记为明确host能力（不能标纯库或已发布远端）。使用既有 `Bind.HttpMessage@1`,`Bind.Std@9` 及原 transitive Url/Percent exact locks。仅追加活动CLI `patch/PATCH-bind-v66.diff` 的三个小hunk，已对真实V66 compact物理版本零fuzz验证，保V89/V88等原用户入口。历史版本/原native kits不可改。新源码/已用历史头依赖、link原runtime SHA记录和测试证据随冻结文件保存。核心实物为新的解释ELF宿主，不是用户程序原生compiled ELF。
