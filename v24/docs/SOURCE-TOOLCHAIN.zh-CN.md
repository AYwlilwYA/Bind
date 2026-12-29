# 源码入门：准备系统工具及排查问题

实际冷构建成功的环境为 Debian GNU/Linux 13 (trixie), x86-64。观察到 GCC/G++ 14.2.0-19、GNU binutils 2.44、GNU make 4.4.1、GNU patch 2.8、Python 3.12.16。系统包数据库并非完整可读，不能据此承诺任何某个安装包版本或容器镜像的字节相同。脚本逐件验证实际所需编译器和 zlib 静态库的哈希；最终还核对每个历史运行对象与 ELF。

## 第一次准备 Debian 工具

推荐在新建 Debian 13 x86-64 环境中通过官方仓库安装（这只是准备依赖步骤，不是保证字节相同的安装验收）。先看可用版本：

~~~sh
apt-cache policy gcc-14 g++-14 zlib1g-dev binutils
~~~

若没有工具，可以在你自己的 Debian 环境明确同意后运行：

~~~sh
sudo apt update
sudo apt install gcc-14 g++-14 libc6-dev zlib1g-dev binutils make patch python3
~~~

不要在不熟悉的主机上强行降级整个系统；用额外的干净开发环境尝试。官方 [GCC-14 amd64](https://packages.debian.org/trixie/amd64/gcc-14)、[G++-14 amd64](https://packages.debian.org/trixie/amd64/g%2B%2B-14) 列出 14.2.0-19；[zlib 开发包](https://packages.debian.org/trixie/amd64/zlib1g-dev) 和 [Debian Snapshot](https://snapshot.debian.org/) 可了解官方提供的版本和历史归档。不要下载来路不明的编译器，不修改源代码中的历史 pin。

## 在构建之前先检查

在 Bind 仓库根目录运行：

~~~sh
python3 v24/check-source-toolchain.py
~~~

它不下载文件、不安装依赖、不写入或授予任何权限。返回 JSON 中的 exact_locked_inputs 会逐项显示 exact / missing / different，以及预期和实际 SHA。构建前检查只是必要条件，不等于已经通过原构建；最终安装器仍会从源码生成核心、核逐对象/ELF、实际执行独立示例。若有 different，换成相应经过审核的环境，不要运行改哈希、跳过验证或不同来源二进制。实测 Linux x86-64；WSL 尚未单独实测，macOS、原生 Windows、ARM 未验证。

## 该怎么选

普通 Hello/Add/Graph 用默认源码入门安装器。想编译已支持的固定入口混合标量普通程序，可独立选 --native-scalars。其他原生代码可能需要完整 SDK、历史精确验证器或授权外部工具。两种功能范围都明确检查，不自动降低约束。

可选 `--cpp-projects` 需另查同一 [官方 libclang19](CPP-SOURCE-STARTER-V78.zh-CN.md) 的实际字节、路径和 GCC 系统头。
