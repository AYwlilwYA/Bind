# Bind.Http.LocalServer@1：只处理一条请求的本机 HTTP/1.1 服务

使用现有普通 Bind 库、已验证的 schema5 ForeignCall 和 C ABI。图中不存端口、IP、socket 句柄或授权。实际监听只在显式授权后第一个 receive 调用发生；只绑定 127.0.0.1，最多接受一个连接，接受后立即关闭监听 socket；在响应、拒绝、运行异常或提前退出时关闭连接。禁止公网地址、DNS、TLS、并发服务、持久连接、重定向或自动权限。独立的 HTTP 消息库 Bind.HttpMessage@1 解析和生成完整 HTTP 数据；C provider 只确定无歧义的单请求帧边界，不能替代该纯值校验。

## 普通库接口

- receive(max: i64) -> Result<Request, ParseError|UnexpectedResponse>：返回独立解析后的实际请求。请求体为 list<i64> 的字节序列。
- reply(status: i64, reason: text, body: list<i64>) -> Result<i64, HttpMessage.Error>：普通 Bind 格式化准确的 HTTP 响应，再通过原 capability 发送；成功值为实际响应字节数，底层 I/O 失败为原生 trap。
- receive/reply 必须显式顺序执行，不能重复接收或重复发送；编译器拒绝任意其它外部 provider 混合此 scope。源图中无需增加语言积木。实际返回而没回复是 E_INCOMPLETE；陷阱或已发送数据无法回滚。

示例 app.json 支持 GET /health、POST /echo（二进制原样返回）、POST /sum（真正累加请求体各字节数值）、其它路径 404；已确定帧边界但 HTTP 语义无效返回 400。模糊长度、重复 Content-Length、Transfer-Encoding、Expect、非法头折行、超限、未收到完整请求及即时可见的多请求/尾随数据在传输层拒绝且不发回应。之后才到达的下一请求不保证检测到，但绝不执行第二次。无 Content-Length 的请求只能零 body。最长头 2048B，最长单行 512B，最多32头，body≤2048B，marker 及每次总请求与响应≤4096B。响应按 Connection: close 结束。普通 curl 无需半关闭发送方向。

## 实际运行

在安装的主入口 BIND、已安装的本库及其依赖库目录 LIBRARY、示例 app.json 和 lock.json 可见的目录中，选择一个自己有权限占用的本机空闲端口。例如 8123：

    "$BIND" run --package app.json --package-entry run --library-dir "$LIBRARY" --library-lock lock.json --allow-host stdlib-http-loopback-server --listen-port 8123 --listen-timeout-ms 10000 --listen-max-request 4096 --listen-max-response 4096

在另一个终端，在以上实际授权服务运行时：

    curl --noproxy '*' http://127.0.0.1:8123/health

一次请求完成后程序退出，并关闭全部网络资源。再次运行需再次显式授权。参数范围：port 1..65535；total I/O timeout 1..10000ms，由首次 receive 起算，accept/read/reply 共用同一 monotonic deadline；两端上限 1..4096B。程序计算另受 Bind 执行步数预算约束，并在回复前复查 I/O deadline。默认拒绝所有网络权限。编译不会打开端口。

## Linux AMD64 原生执行

CORE 是当前安装目录中的 bind-v92-http-loopback-server/bind-core-server：

    "$BIND" compile --package app.json --package-entry run --library-dir "$LIBRARY" --library-lock lock.json --core "$CORE" --core-sha256 3873bd4e632ec262a206cbee9b68e4a6ec9f73fb47624efe056da51104d6956a --target x86_64 --emit shared-native-executable --output local-http
    ./local-http --allow-host stdlib-http-loopback-server --listen-port 8123 --listen-timeout-ms 10000 --listen-max-request 4096 --listen-max-response 4096

同一个完整独立校验 schema5 checked wire；原有 native machine regions/NativeFrame 与相同静态 C provider，专用 marker 绑定 checked IR SHA 并验证真实 site，非解释器回退。V90/V91 旧客户端和 V44 文件能力不替换，不扩权。当前仅 detached 普通 source/锁定 package；不是工作区业务批准，更不是生产级或公网 HTTP 服务。库源码的业务示例仅独立合成测试。

## 实证

36组真实三路运行（包括正常/格式错误/超限/无 grant、curl、后续请求不处理、生命周期异常），19个重新计算摘要的伪造 wire 拒绝、2个无/错 marker 原生 ELF 拒绝、2个错误原生目标拒绝。实际 native 与 IR 成功及执行错误步数一致。独立 Python HTTP 解码对照实际响应字节；socket 统计和退出后真实连接拒绝确认资源关闭。原 V90 旧源/新解释器源/new IR/原 V91 ELF 客户端23444 ticks一致；原 V44 文件工作流原1004086 ticks/相同输入输出及计数保持。
