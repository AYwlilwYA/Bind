# Linux AMD64：同一 Bind.Http.Loopback@1 的独立原生程序

V90 原语言、纯 HTTP 消息库与原有已验证解释器不变。V91 扩展原有 shared-native-executable 的能力分区：同一经独立 loader 完整校验的 schema5 wire，原有机器码区域、NativeFrame、HostRegistry、同一 loopback C provider；新 ELF 使用绑定 checked IR SHA 的独立 loopback marker，实际严格消费原有 ForeignCall site，无解释器回退。

先用 V90 原有 package-lock 为 bind-v90-http-loopback/demo/app.json 及本地精确库建锁（见 V90 README）。设 BIND 为当前主入口，CORE 为安装内 bind-v90-http-loopback/bind-core-loopback：

    "$BIND" compile --package app.json --package-entry run --library-dir library --library-lock lock.json --core "$CORE" --core-sha256 6064c4c634bc0030d08c2fc25cc75a1bddb0738c14dbd732d0b9bec3277cbfc9 --target x86_64 --emit shared-native-executable --output http-local
    ./http-local --args '{"method":"GET","target":"/ping","body":[]}' --allow-host stdlib-http-loopback --loopback-port 8123 --loopback-timeout-ms 1000 --loopback-max-response 4096

示例仅在用户已获授权的 127.0.0.1:8123 服务监听时运行；编译不会联网、不会授权端口。端口 1..65535、总时间 1..10000ms、响应上限 1..4096B 均需显式提供；缺权不执行、不自动选择端点。仅一个同步交换，关闭连接资源、不重试、不重定向、不支持任意 IP/DNS/TLS、监听、混合 provider、调度/状态/trace、原生宽整数混合或工作区业务批准。外部网络效果不能回滚。本能力不是完整网络库，也不宣称自动通过用户业务约束。

原 V44 文件/native kit 和 V90 解释执行不覆盖、不重签。实际同 checked IR 11组独立本地服务对照、真实双交换拒绝、6项权限/调用负控、2项机器 marker 负控、2项错误编译目标拒绝，及原 V44 文件工作流1004086 ticks/5083 native regions 实际回归。此版本仅明确普通独立源/已锁包入口；工作区审批仍拒绝。
