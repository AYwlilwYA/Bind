# Bind 0.1：具体浮点可调用对象的按值组合

现在已真实验证已有普通的具体闭包可以按值捕获另两个具体闭包，组成一个可调用对象。例：`compose(scale(slope), shift(offset))(x)`，先乘再加，两个浮点运算各自原既有 IEEE 舍入，无新原语、无新语言方言。普通 canonical graph 仍是唯一源码；新独立 checked schema5 IR 从原图派生，生成真实 AMD64 机器码。冻结旧 V103 显式核心与原默认入口不变。实际 20 个 Float32/64 边界案例和 12,000 次组合 GC 压力全部 source、独立IR、实际 native 相同。一般泛型、返回/逃逸 callable、宿主/并发/已批准工作区尚不属于此严格候选。

## 在含这个准确组件的 V105 安装中使用

~~~sh
R=/your/bind-install
B="$R/bind-public-cli-release-v105-next/bind"
P="$R/bind-v105-nested-float-native-candidate"
C="$P/bind-core"
H=dd133259c2698513f7028ddf5c2e8675aae47ceea9ce267c50a2eed099f93901
mkdir my-composition
cd my-composition
cp "$P/example/canonical-source.json" main.bind.json
cp "$P/example/args.json" args.json
"$B" check --standard bind-0.1 --source main.bind.json --core "$C" --core-sha256 "$H"
"$B" run --standard bind-0.1 --source main.bind.json --core "$C" --core-sha256 "$H" --args-file args.json
"$B" compile --standard bind-0.1 --source main.bind.json --core "$C" --core-sha256 "$H" --target amd64 --emit executable --native-check-args-file args.json --output composition.elf
./composition.elf --args-file args.json
~~~

示例是 x=8、slope=.5、offset=1，预期 Float64 5.0 (`4014000000000000`)，22 steps、7个真实 native regions。真实机器程序与独立 IR、源码运行同样结果，输出覆盖拒绝。标准源码 check/run/compile 都必须明确选择这个准确的实现核心；未选择的新旧默认和原旧 V103 checker 不被悄悄替换。结果是 detached canonical source，非业务许可、未创建 Store 或保留/迁移任何批准；一个例子验证不代表证明所有可能输入，精确外部/资源/Gate仍保持拒绝。不宣称完整 V105 可由本组件全冷源码安装；只公开自有核心/独立检查器/真实机器码 emitter/CLI adapter/source sample/哈希锁，原准确 V103 源码 starter 已另行验证，保持不变。
