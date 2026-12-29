# 从公开源码得到真正直接机器 C ABI（V75 限定标量）

实测 Debian Linux x86-64，固定 GCC/G++14.2，精确系统依赖；WSL、Windows、macOS、Android、Rust 未单独验证。用未存在的目录，以下分别是源码安装和独立重做。

```sh
python3 v24/install-pure-starter-v75.py "$HOME/bind-native-cabi-source" --c-abi-native-source
B="$HOME/bind-native-cabi-source/bind-public-cli-release-v24-next/bind"
python3 "$HOME/bind-native-cabi-source/cabi-native-source-verify.py" --bind "$B" \
 --fixtures "$HOME/bind-native-cabi-source/bind-source-independent-checker-v92/tests" \
 --directory "$HOME/native-cabi-test"
```

成功会生成 `.so`、`.a`、`.o`、仅C声明的 `bind_cabi.h`，及独立C静态和C++动态消费者。新路线用原 Wave1 独立 IR 校验源码＋窄启动器和准确本机工具链/头/链接输入哈希，构建新 checker，每个 checked root 原独立验证，仍用原 V90 直接 AMD64 机器生成器，不生成C/汇编实现，不用解释器。不同环境安全拒绝，不下载工具、不绕过或代换原pin。

`--c-abi-target` 仍是旧 GCC C11 派生路径。新的是 `compile-target --target c-abi-native-source`，另一个原 `c-abi-native` 继续要求原历史独立checker；POD `c-abi-native-product` 仍需要原历史 checker 与原V19载体。本源码入门不含后两种旧binary闭包或完整宿主运行时。新源校验器本身不等于旧历史binary。普通纯i64/Bool，固定原静态DefID和PortID，16端口、64定义及原有限fuel、调用方有效输出内存、明确错误状态；不承诺任意结构/动态调用/宿主权限/平台。业务仍需原独立Gate，不将衍生机器库视为业务批准。

V72已实际独立冷构建通过，V75 保留原入口：实际新构建 checker SHA `5a46dffa0ecfe4dcc8f3472eeb03b3dd604a4227fc7cd27cd3019c83311417c5`，六个原真实checked root；独立静态C和动态C++各170例（166 oracle+4 ABI控制），产物 `.so` SHA `ef933ef2b80a2d00c082808ad7b64275e46bba34ad0ebea64efb18fc1c86e462` 与原直接路径完全相同，`.a`亦精确同。另独立剥离所有旧可选项后，仅新范围源闭包＋精确冷构建普通核再次通过。旧 `c-abi-native` 和 `c-abi-native-product` 在此source投影真实 E_ENGINE、无输出；不放宽原pin。

如果想单独验证真实原 Wave1 IR checker，选择新的输出目录：

```sh
Q="$HOME/bind-native-cabi-source/bind-source-independent-checker-v92"
python3 "$Q/source_checker_build.py" --output "$HOME/source-checker-demo"
"$HOME/source-checker-demo/build/checker" check-ir "$Q/tests/actual-primary-ir.json"
```

实际确认 `Biz.Report@1::report`、19函数、0 imports、`source_built_wave1_independent_ir`。已检查的示例不等于任何真实业务批准。
