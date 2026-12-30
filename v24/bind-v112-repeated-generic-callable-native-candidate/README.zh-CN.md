# Bind 0.1 有限高阶泛型重复调用
同一个 apply_twice<T> 定义，单个不可变 callable formal，直接创建的已检查具体纯闭包，按既有数据流顺序调用两次。当前样本 i64/Bool/Float64/Float32 四种独立类型实例。原生与解释采用同一个显式新核心选择，不迁移旧默认/业务权威。底层语义不变，范围只允许现有 Load/Invoke/End 的直线泛型 helper 1..16 个已证明调用点，禁止泛型转发、递归、逃逸、任意宿主/异步、Map/Sum、接受工作区。未核定的 caller 控制流/直接来源投影明确拒绝。
```sh
bind check --standard bind-0.1 --source bind-v112-repeated-generic-callable-native-candidate/example/canonical-source.json --core bind-v112-repeated-generic-callable-verifier/bind-core --core-sha256 6e0f4578d6f10eeb134a8a558a285ea9b12349079f43918f2758ebd7e376b59e
bind run --standard bind-0.1 --source bind-v112-repeated-generic-callable-native-candidate/example/canonical-source.json --core bind-v112-repeated-generic-callable-verifier/bind-core --core-sha256 6e0f4578d6f10eeb134a8a558a285ea9b12349079f43918f2758ebd7e376b59e --args-file bind-v112-repeated-generic-callable-native-candidate/example/args.json
bind compile --standard bind-0.1 --source bind-v112-repeated-generic-callable-native-candidate/example/canonical-source.json --core bind-v112-repeated-generic-callable-verifier/bind-core --core-sha256 6e0f4578d6f10eeb134a8a558a285ea9b12349079f43918f2758ebd7e376b59e --target amd64 --emit executable --output repeated.elf --native-check-args-file bind-v112-repeated-generic-callable-native-candidate/example/args.json
./repeated.elf --args-file bind-v112-repeated-generic-callable-native-candidate/example/args.json
```
实际7独立正常样本71步25原生区域，以及第一次/第二次调用溢出分别11步/16步，均同独立源码与IR；原生实际机器执行而非解释。旧 V111 原生 gate 对重复形态仍拒绝，新 gate 逐调用 PC 和具体目标重新检查精确独立证明。静态 reader 的 ordered invoke PCs 不是运行时激活观察；失败路径不执行后续调用。没有自动批准业务。旧核心与 pin 保持，正式外层 CLI 合并回放待实证，非全量冷安装证明。
