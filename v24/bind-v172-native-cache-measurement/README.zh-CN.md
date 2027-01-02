# 原生编译的增量机器码缓存：当前可用路线（V169 / Bind 0.1）

对已经使用正式安装工具的普通纯值型项目，Bind 有一条显式的原生增量编译路线。缓存的是已检查程序图中的机器码区域（函数）和分区，不是源码文件、业务规则的判断结果或整个最终可执行文件。

在项目目录里，先确认当前接受的 Pin。以下例子中的 BIND 必须是你实际安装的可执行文件的绝对路径，不要误调用 Bash 内置的 bind。

```sh
BIND=/absolute/path/to/bind
BUILD="$(mktemp -d /tmp/bind-native-build.XXXXXX)"

# 第一次编译
"$BIND" compile-large-workspace --workspace workspace.json \
  --pin pin.json --cache --output "$BUILD/cold.elf"

# 同一个 Pin，重新检查和链接，尝试复用机器码
"$BIND" compile-large-workspace --workspace workspace.json \
  --pin pin.json --cache --output "$BUILD/warm.elf"
```

如果随后通过正常图节点编辑流程接受了新版本，保留旧 Pin，并使用真实返回并保存的新 Pin，例如：

```sh
"$BIND" compile-large-workspace --workspace workspace.json \
  --pin pin2.json --cache --output "$BUILD/edited.elf"

# 同一个新版本，不使用缓存，作为新编译对照
"$BIND" compile-large-workspace --workspace workspace.json \
  --pin pin2.json --output "$BUILD/edited-fresh.elf"
```

不要覆盖已有输出；每次同时得到机器码 ELF 与对应构建清单。用新 Pin 编译，旧 Pin 不会被默认当作当前程序。普通工作区的权限、库锁和独立业务规则并没有被升级或自动批准。

## 实际测量（一个有限样本，不是性能保证）

在原正式 V169 工具链的一个独立合成仓库项目（9 个应用模块、2 个库、27 个函数、645 条检查后指令）中：

| 构建 | 重用机器码区域 | 实测完整耗时 |
|---|---:|---:|
| 第一次缓存构建 | 0/27 | 5.675 秒 |
| 相同 Pin 再构建 | 27/27 | 5.017 秒 |
| 一次图节点修改后 | 25/27 | 5.720 秒 |
| 修改后的同一 Pin，无缓存 | 0/27 | 5.514 秒 |

相同 Pin 的首次和再次构建得到相同机器码；新 Pin 的增量结果也与真实无缓存重新构建的机器码完全一致。四次构建都实际重新核对原 14 条独立业务规则并执行生成的机器码，包括 256 项库存、64 条订单的有限用例。

这次图修改后两个库分区直接复用，应用分区内也只需重新生成 2 个函数区域。然而本次修改后的完整增量编译反而比无缓存约慢 3.7%。缓存本身也有校验和读取成本，完整源码检查、业务规则执行、原生测试和重新链接仍然要做。因此这里验证的是确切的增量机器码复用能力，而不是宣称它必然更快。

适用范围：原正式 Linux AMD64 工具中明确支持的纯同步 checked schema5 typed 路线，最多 128 个检查后函数；超过此范围的旧四分区路线当前不支持持久缓存。其他原生后端（checked schema1/4 等）可以不走机器码缓存，须查看实际构建回执中是否出现 authenticated_cache 以及真实命中、未命中数量。此缓存不等于 LLVM -O0/-O1/-O2/-O3/-Os 的优化，也不是任意 C++ AOT 编译器的通用增量编译。每次实际完整验证都保留，不能把缓存或有限 Gate 测试等同于业务正确性或全输入证明。

本地认证缓存属于同一操作系统账号的可信边界，不应作为可共享源码、项目附件、远程机器码仓库或他人授权的一部分。公开源码不包含个人缓存、项目 Store、Pin、验收原始记录或密钥。
