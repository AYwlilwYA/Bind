# 从普通 Bind 输出真正的 C ABI 库（V73）

独立可选源入门。普通 Bind 原权威保持不动，输出真实 GCC C11 机器 `.so`/`.a` 和 `.h`/派生 `.c`，不是解释VM，也不是Bind独立原生后端。当前仅实际已受检 i64/Bool、明确静态导出、有限普通计算，无动态回调、一般资源、任意宿主、通用结构或未知ABI。输入按稳定PortID，原求值顺序保留。实际外部调用为 `int32_t` 状态与调用者有效输出指针，错误不会改原输出，非法悬挂/未对齐指针不在保证内。没有自动批准业务。只验证 Linux x86-64 GCC14 C和C++，不声称Rust、Android或Windows运行。

先选择尚不存在的新安装目录：

```sh
python3 v24/install-pure-starter-v73.py "$HOME/bind-cabi-learn" --c-abi-target
```

实际安装器核对原编译工具、普通Bind源核和派生机器库，实际分别编译独立C静态消费者及C++动态消费者；各166独立oracle案例+4 ABI拒绝/恢复控制，共170/170。未装完整native kit或宿主grant。无需另安装Java工具；共享原普通类型与参数顺序生成器数据。

重复示例，选择新输出目录：

```sh
B="$HOME/bind-cabi-learn/bind-public-cli-release-v24-next/bind"
python3 "$HOME/bind-cabi-learn/cabi-target-verify.py" --bind "$B" \
 --fixtures "$HOME/bind-cabi-learn/bind-c-abi-target-v89/tests" \
 --directory "$HOME/cabi-demo-v73"
```

在输出目录查看libsettlement.so、libsettlement.a、bind_cabi.h、bind_cabi.c、原机器验证manifest和两个独立实际消费者。静态旧消费者重新链接新archive，固定ABI旧动态消费者可受控选择新库；不是自动升级/业务批准。真实业务/宿主权限另按原独立门禁。

V70 已有独立 direct-native `--target c-abi-native`，不是此可选源入门器。它需要原精确历史独立检查器以及原native组件，公开源码不包含该二进制，且未独立从公开源重建，不应替换pin。使用经验证的对应精简/完整工具链和原README。

V71 已有 `c-abi-native-product` 固定 POD，仍需原独立二进制校验器与精确产品链接闭包。该可选源码安装不含此闭包，保留原 pin 和失败行为。

V72 已有可选原生标量新路径 `--c-abi-native-source` 另见 [独立源校验器入门](CABI-NATIVE-SOURCE-STARTER-V73.zh-CN.md)；本页仍是 GCC 派生旧选项。
