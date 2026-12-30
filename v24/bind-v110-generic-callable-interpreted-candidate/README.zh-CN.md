# Bind 0.1：有限高阶泛型解释运行实验
同一个稳定 apply<T,U> 定义，三次实际调用分别 Float64→Bool、Float64→Float64、Float32→Float32。只有直接从调用者创建的已检查具体纯闭包、明确 immutable 输入别名或 by-value 捕获、一个不可变 callable formal、一个本地 Invoke、完整具体类型参数证明。既有普通纯泛型数据构造保持，不能任意泛型转发/返回闭包/递归/宿主。新解释器显式选择，原默认核心和原 Pin 不迁移，不支持该组合原生编译/接受业务 Store。原生门禁尚未实现此组合，不以解释器冒称。
```sh
bind check --standard bind-0.1 --source bind-v110-generic-callable-interpreted-candidate/example/canonical-source.json --core bind-v110-generic-callable-interpreted-candidate/bind-core --core-sha256 e264308532870509c1dca45812665499ff6454ca5164017105428b3ddef65a5d
bind run --standard bind-0.1 --source bind-v110-generic-callable-interpreted-candidate/example/canonical-source.json --core bind-v110-generic-callable-interpreted-candidate/bind-core --core-sha256 e264308532870509c1dca45812665499ff6454ca5164017105428b3ddef65a5d --args-file bind-v110-generic-callable-interpreted-candidate/example/args.json
```
独立 checked IR 与实际源码运行一致。precise reader 只对支持的 straight-line caller 检查静态逐 Call 直接创建 PC、具体目标、解析后的签名和实际剩余签名、T/U 与捕获端口；不证明运行时观测或业务批准，不支持的 provenance 投影拒绝。实际新核心6场景×4路径、额外 by-value 样例，旧闭包和泛型数据回归已通过。尚未完整从公开源码冷装；外层 CLI 正式组合回放待核验。
