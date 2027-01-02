# V183 Python 兼容源码：一次投影，不手拼历史组件

这不是主仓库默认 learn 的新内置功能，也不是正式安装包。它把 [本次 Python 源码候选](README.zh-CN.md) 使用的准确历史依赖集中起来。**只有公开 Git clone 而没有相应原核心执行文件时，当前可以完整重建兼容源码，但不能直接运行这个精确兼容转换器。**

## 1. 从完整公开 Git clone 重建精确源码

建议在完整、非 shallow、非 partial clone 的 Bind 仓库中操作。无需手动拼装历史模块。projector 不自己联网，不下载或安装编译器。

```sh
REPO="$(realpath .)"
PROJ="$REPO/v24/bind-v183-python-conditional-assignment/projector.py"
OVERLAY="$(git log -1 --format=%H -- v24/bind-v183-python-conditional-assignment/source-overlay)"
python3 -I -S -B "$PROJ" --checkout "$REPO" \
  --overlay-commit "$OVERLAY" --directory "$HOME/bind-python-v183-source"
```

要求目标目录事先不存在、独立于源码仓库且至少有 64 MiB 可用空间（这里仅为 source materialization，不运行完整核心构建，也没有降低原核心构建的 2 GiB 门槛）。

它复用原已公开 V169 projector 的真实 512 源成员，并从明确的不可变公开 Git 对象读取 27 个既有依赖和 V183 指定 feature 5 个文件，按原路径、mode 和 SHA 验证。中间的 V177 源集合精确为 533 个文件，最终 V183 source-only 集合为 536 个文件、8,282,492 字节，完整 inventory SHA-256（路径、大小、mode、digest 的 canonical JSON）为：

    8a727e9d6eec46bbccafc0ade64816f42a3966803974a17c90046fd5680b9fb6

基础公开 Git commit 493b6d21dfe06e77cfe68ab4c36b7d9b9e210d0d、tree 14488110c09dee59c585e22715189be64410f130；V183 feature commit 是上面明确提供的完整公开提交，逐一核对固定源码摘要。不从当前工作树猜测历史文件。默认只在新目录生成 kit/ 源码和报告，source_only:true，不声称安装或编译完成。

如果已拥有真实 V169 公开源码投影下的 512 文件 source 目录，可额外提供 --base-source /path/to/materialized-V169/source，脚本仍完整校验固定 inventory。

## 2. 若已有匹配的、已获授权的原工具核心

此前真实兼容测试使用两个原精确执行文件。当前公开 Git 源码不含这些二进制；普通 learn 自己构建的 attested core 也不是同一固定 pin。已有匹配 V169 工具集者可选择明确提供其根目录：

```sh
python3 -I -S -B "$PROJ" --checkout "$REPO" \
  --overlay-commit "$OVERLAY" \
  --core-root /path/to/existing-exact-V169-toolkit-root \
  --directory "$HOME/bind-python-v183-with-cores"
```

仅从你明确指定的现有目录读取这两个固定路径，不查找其他目录，不自动下载、不更改原工具：

- bind-v37-flow-fix/bind-core-flow-fix（SHA-256 72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8）
- bind-native-v19-gc-resource-runtime-kit/shared/bind-core（SHA-256 5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73）

必须逐字相同、普通可执行文件；缺失、不同或不能验证就拒绝。不会复制官方 PACK/SCOPED manifest、工作区、Store 或 host 授权，不会把本地核心冒充正式安装。两个已有核心读入后，完整 detached 测试集合为 538 个文件、12,828,228 字节，inventory SHA-256：

    dc448592e852680131e6d16367c148eb53952d59b6673420e306a4dc0e54536c

这时可将 [兼容使用说明](README.zh-CN.md) 里的 BIND 指向新目录 kit/bind-public-cli-release-v169-next/bind，使用绝对路径执行原 Python import/reverse。既有标准检查仍执行；这不建立 workspace、不批准业务规则，也不提供额外宿主/原生权限。

## 3. 实际核验与剩余边界

本次新投影器已实际从公开 Git 的 V169 基线和 27 个历史对象重建基础，合并发布前精确 5 个 V183 feature 源文件验证两个 inventory：536 source-only 与显式已有核心的 538 都与目标一致。新 538 kit 实际运行这次 Python 示例，图、来源记录、全部反向 Python 文件逐字节匹配之前的真实测试。错误的已有核心字节被拒绝，不生成 kit。

上述发布前 feature bytes 只是准确候选；公开 CLI 会要求新的不可变 feature commit，不能把本地预览说成已从公开 Git 验证。发布后采用同一 projector 从真实 feature commit 获取并重新核验，不需要再次拼装历史文件。没有声明仅从公开 Git 就能得到这两个原 fixed-SHA 核心，也没有修改或重建原正式安装。若没有原核心，请停在 source-only，不能用任意另外的可执行文件来凑 pin。
