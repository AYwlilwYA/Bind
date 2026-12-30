# Bind 0.1：从已冷建的 V103 源码 Starter 增量安装 V105 浮点闭包组合

这个准确 V105 有限源码入口已实际增量重建：本机先真实冷构建 V103，再使用已公开 V105 源码，重新编译六个 C/C++ 单元并链接两套核心、验证匹配原生 driver。26项未改变的原运行时输入仅复用本机精确冷构建结果；旧 V103 的576个文件前后哈希、模式、inode均不变。验证机器耗时132.81秒（不含此前V103全冷构建），实际新源码、独立IR、原生编译和独立运行一致。这不是完整 V105/V106 工具包从零冷安装的声明。

## 1. 先完成真实 V103 源码安装

需要完整仓库源码 checkout，Linux x86-64、Python3、原锁定 Debian GCC/G++14、GNU binutils、make/patch和系统 libz 开发库，不自动下载、不更换 ABI、不批准任何业务。若尚未安装 V103，先完成已独立验证的原入口（查看对应 V103 源码入门文档）：

~~~sh
python3 v24/install-closed-float-starter-v103.py v24 "$HOME/bind-v103-closed-float"
~~~

不能用任意不同版本的对象文件代替。下列程序会核验这个本机旧安装的精确对象/源和工具链锁；它不能仅从字节身份独立断定其他人提供的相同安装来自冷构建，因此请用自己真实从原源码建立的 V103 Starter。

## 2. 从公开 V105 源码重建新运行时

仓库中新增两套精确源码，只修改原独立 `load_v5.cpp` 的具体按值 callable capture 证明。新独立 C/D loader、两套 core_main、原 C vm 和matching D driver共六个单元必须本机独立重编。其余对象从上一步真实本机 V103 cold-built Starter逐 SHA 与38个TU旧新实际依赖比较证明不变，绝不借用预编好的 V105 新生成结果。

~~~sh
python3 v24/build-v105-nested-float-from-v103.py v24 "$HOME/bind-v103-closed-float" --verify-inputs-only
python3 v24/build-v105-nested-float-from-v103.py v24 "$HOME/bind-v103-closed-float" "$HOME/bind-v105-runtime" --link-verified-local-inputs
~~~

`--link-verified-local-inputs` 是经过实际验证的同盘不可变硬链模式（已存在的精确冷建对象/源码只读共享，不修改老文件或模式；新的对象和核心仍独立生成）。如果不要共享旧文件inode，可省略该选项使用完整复制，需更多本机磁盘；独立增量重建实测采用硬链模式。建议至少128MiB自由空间；初次V103冷构建按其文档另准备空间。准确锁不匹配时立即停止，不改pin、不降级。

## 3. 组装最新有限源码 Starter

~~~sh
python3 v24/assemble-v105-closed-float-starter.py v24 "$HOME/bind-v103-closed-float" "$HOME/bind-v105-runtime" "$HOME/bind-v105-closed-float" --link-verified-local-inputs
~~~

该助手已实际组装587个准确的新旧源码/运行时路径并运行真实source/IR结果；只组装新目录，绝不自动执行原生业务。只读取已重建的新运行时和原本机冷建旧对象，有完整锁；可省略链接选项来复制。旧目标目录存在则拒绝，不覆盖。完整V105源码增量重建和下列原生样例也已真实独立验证。

## 4. 用自己的普通 Bind 对象图运行和编译

~~~sh
R="$HOME/bind-v105-closed-float"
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

示例：两个具体闭包被按值捕获，先乘后加（8×0.5+1）。原程序唯一 canonical 对象图，真实机器码输出 Float64 5.0，精确位串 `4014000000000000`、22步、7实际原生区域。原生输出覆盖已实际拒绝，错误输入宽度也拒绝、没有产生误认的程序。实际新生成 ELF 与先前正式 V105 artifact 逐字节一致。没有批准用户业务或建立/迁移任何 Store、数据库、ProgramPin；严格无宿主授权。此最小 starter 未安装旧默认核心，未显式选择准确新核心时原门禁 E_ENGINE/no fallback；V103 旧源码starter仍可单独正常使用。任意泛型、返回/逃逸 callable、宿主/并发、跨平台及完整V106全量冷源码重建仍在其他独立范围验证。
