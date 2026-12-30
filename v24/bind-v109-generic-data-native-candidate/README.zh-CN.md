# Bind 0.1 原生泛型数据辅助函数
延续 V108 同一 std 选择，不迁移原有默认核心/Pin 或业务权威。闭包内数据值可由一个纯 generic pack<T> 在 Bool/Float32/Float64 几种独立具体调用生成结构化 Record/List。原生目标真正链接独立批准的 checked Program 和新可信 driver，通过实际源码/独立IR/原生结果复验后才输出。示例：
```sh
bind compile --standard bind-0.1 --source bind-v108-generic-data-interpreted-candidate/example/canonical-source.json --core bind-v108-generic-data-interpreted-candidate/bind-core --core-sha256 50be087831ee0a05ad69ba856cc58ae74f598d9d57f831f7568f1f5a6e3a34e7 --target amd64 --emit executable --output pack.elf --native-check-args-file bind-v108-generic-data-interpreted-candidate/example/args.json
./pack.elf --args-file bind-v108-generic-data-interpreted-candidate/example/args.json
```
只支持当前明确验证的纯泛型数据构造/本地控制，不含泛型 callable、泛型转发、任意宿主/异步、Map/Sum、接受业务 Store。解释入口不变。旧 V108 原生 region gate 仍为该组合拒绝。新原生目标检查器只使用不可伪造独立 proof 最新 Program 中已经检查的 stable Call 数据 seed，并再次核具体类型与限制；所有原有 gate 审计和隔离保持。实际独立 native6 和旧 concrete1 验证完成；外层 CLI 新分支尚待正式整合后的实际回放，不是已验证全量冷装。
