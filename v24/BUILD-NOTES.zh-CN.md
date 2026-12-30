# Bind 0.1 V103 具体局部浮点闭包：源码重建提案

V103 完整安装已经真实验证具体 Float32/Float64 局部闭包原生执行。但这里的 build-closed-float-runtime-v103.py 只是静态语法验证过的精确源重建扩展，尚未从全新源码 checkout 重编、未验收一键安装。旧 V80 原源码安装路线保持不变，最新 V103 CLI 另目录，不偷换旧 pin。

## 源码与构建输入

SOURCE-INVENTORY.json 列出正式 V103 实际核验的112项：C / D 两套完整源码锁（50 + 51）、相关 adapter 及现有码生成器、精确 runtime/toolchain hash 锁和三个自有例文件。没有选择 runtime 二进制、.o、vendor、私有审批、DB、Pin 或原测试回执供发布。REBUILD-LOCK.json 包含实际 C/D 核心构建的原固定链接顺序和目标哈希，另记录 V80 历史源构建树82个原索引成员准确 SHA（这些历史源码不需要重复发布）。原 V80 worktree 的部分文件已回收，但原 git index 真实可读，`git show :v24/build-standard-pure-v55.sh`、`git show :v24/core-source/Makefile` 及82个历史源码全部读取、逐 SHA 核验；并非旧 starter 缺源码的结论。

需要完整官方源码 checkout 的 v24 目录、V80 原 build-standard-pure-v55.sh 和旧 patches/core-source/Makefile/providers、精确 Debian Linux x86-64 GCC/G++14 cc1/cc1plus/ld/binutils 和系统开发库 libz.a。V103 原共享 adapter、当前 CLI 及整个标准初学者安装目录的依赖收敛由发布组负责。新脚本不创建用户工程、不迁移旧权限、不执行网络下载。

## 待实际验证的源码扩展命令

~~~sh
python3 v24/build-closed-float-runtime-v103.py v24 /unused/path/bind-v103-runtime --rebuild-lock v24/REBUILD-LOCK.json
~~~

脚本只在新目录内部从原 V80 源码真实恢复 provider 源，然后重新编译11个 exact 历史共享单元。V102 C 独立 verifier 与 V103 D matching compiler 逐 TU 全量重编，D 另重编 host_driver.cpp。采用实际原冻结 GCC14 C++20 -O1 -pipe -g0 -Wall -Wextra -Werror -Iinclude -Isrc。两份核心的26项原固定链接输入逐 SHA 匹配才链接，D core e4957b43...、C core c5b4797a...、D driver 26833404... 完全匹配才生成本地可用 runtime 目录；任何重建差异明确拒绝，不能降级运行。原旧 provider `.o` 不从安装包复制，只从当前源码重编生成；系统 libz.a 只从本机真实开发库准确读取并安装到本地，不随源码仓库发布。所有现行安装路径与 artifact hash 保持原锁。

这个扩展只构建本地 runtime，不是完整 beginner CLI 安装器；不得独立宣称新 checkout 已有可用编译入口。下一步必须由最新 V103 源码安装器整合实际 active CLI/module、标准编译/检查/源解析依赖和自有示例，真实执行 canonical check/run/compile + standalone ELF + 重复覆盖拒绝 + 旧入口不变。实际安装已经验证的例：Float64 2.0 bits 4000000000000000，13步，实际5 native regions，无解释器 fallback。该样例不是业务批准，不支持 generic、nested capture、host、async 或自动迁移既有工作区。
