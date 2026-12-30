# Bind 0.1 有限高阶泛型原生
同一个 apply<T,U>，三种实际具体调用 Float64→Bool、Float64→Float64、Float32→Float32。延续 V110 同一显式 core，不迁移默认核心/业务权威。原生目标检查仅支持独立检查器证明的具体纯闭包直接创建、一个不可变 callable formal、一个直接 Invoke、完整 T/U 数据见证和已验证 capture provenance。原生实际样本为 immutable input alias 捕获，V110 另有 by-value source/IR 验证（本轮未单独原生执行）；不能泛型转发、递归、逃逸、任意宿主/异步、Map/Sum、接受业务 Store。不支持的调用控制流/直接来源投影明确拒绝。
```sh
bind compile --standard bind-0.1 --source bind-v110-generic-callable-interpreted-candidate/example/canonical-source.json --core bind-v110-generic-callable-interpreted-candidate/bind-core --core-sha256 e264308532870509c1dca45812665499ff6454ca5164017105428b3ddef65a5d --target amd64 --emit executable --output apply.elf --native-check-args-file bind-v110-generic-callable-interpreted-candidate/example/args.json
./apply.elf --args-file bind-v110-generic-callable-interpreted-candidate/example/args.json
```
新的可信 native gate 验证实际独立 Program/digest 和每个真实 Call 创建 PC/具体 target/签名/稳定端口，不将 target union 当作每实例证据。真实 6 独立原生样本等于源码和独立 IR 38步13 regions，旧 pack 和旧 concrete 实际兼容。旧 V109 driver 对新形态仍拒绝。新外层 CLI 正式合并回放尚待实证；不是全量冷装验证。实际验证参数不等于证明所有未来输入，也不是业务审批。
