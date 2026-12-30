# Bind 0.1：普通泛型数据函数实验
同一泛型 pack<T> 由 Float32、Float64、Bool 调用，闭包计算后的值可参与 List/Record 构造。仅明确选择的独立源码解释运行入口，不是默认核心迁移，不支持一般泛型高阶函数/返回闭包/宿主/业务工作区。原生链接实际执行被旧原生区域门禁拒绝，故此版本不提供该组合原生编译。
使用已安装候选：
```sh
bind check --standard bind-0.1 --source bind-v108-generic-data-interpreted-candidate/example/canonical-source.json --core bind-v108-generic-data-interpreted-candidate/bind-core --core-sha256 50be087831ee0a05ad69ba856cc58ae74f598d9d57f831f7568f1f5a6e3a34e7
bind run --standard bind-0.1 --source bind-v108-generic-data-interpreted-candidate/example/canonical-source.json --core bind-v108-generic-data-interpreted-candidate/bind-core --core-sha256 50be087831ee0a05ad69ba856cc58ae74f598d9d57f831f7568f1f5a6e3a34e7 --args-file bind-v108-generic-data-interpreted-candidate/example/args.json
```
原始源码→独立IR→实际解释结果及 checker 派生每次调用的具体 T 证明，均无授权含义。安装的 proof reader 可独立读真实 schema5 IR 及 exact raw/canonical SHA，拒绝未证明的类型。源构建基于先前 V105 精确源码锁，仅重新编译 loader 与 proof reader，链接旧已验证 ABI unchanged objects；本次并非从公开源码全冷构建。
