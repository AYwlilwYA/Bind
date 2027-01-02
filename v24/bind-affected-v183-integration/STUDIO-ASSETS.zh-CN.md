# 补齐公开源码投影的网页资源：第一次打开只读 Bind Studio

这是可选的网页资源补充，不是正式安装包，也不是新版 GUI 全能力声明。默认学习工具仍为 V180，原 V183 单独的源码投影只含 Python/CLI 等后端源码，默认没有 static 目录。这里只从确切公开 Git 源码获取 V122/V142/V147/V161 的 23 个公开网页文件，不从私有正式包复制，不改程序数据库、业务规则、权限或编译器。

## 1. 第一次准备

需要 Linux（例如 Windows 中的 WSL2）、完整 Git 和 Python 3.11+；若按原入门教程同时编译本机运行器，需要对应 GCC/G++ 14.2、make、patch、zlib 开发库以及至少 2GiB 可用空间。参考仓库根目录 LEARN.zh-CN.md（手工准备依赖，不自动安装）。已获得本机 V180/V181/V183 公开源码工具时无需再编译或重复下载。

在终端进入一个新的工作区域。下面示例里的目录必须是未使用过的路径；如果已存在，另选新目录，不覆盖旧学习/正式程序：

    git clone https://github.com/AYwlilwYA/Bind.git
    cd Bind
    REPO="$PWD"
    LEARN="$HOME/BindLearn180-StudioDemo"
    python3 -I -S -B "$REPO/learn.py" --directory "$LEARN" setup --cc /usr/bin/gcc-14 --cxx /usr/bin/g++-14
    python3 -I -S -B "$REPO/learn.py" --directory "$LEARN" tool-info

先确认原学习工具准备成功。V180 真实投影目录为成功 setup 的 $LEARN/tool；它保持原版本，不修改。接下来得到新的 V181、V183 独立源码树，不碰旧的程序或安装：

    V180="$LEARN/tool"
    V181="$HOME/BindStudio181Projection"
    V183="$HOME/BindStudio183Projection"
    python3 -I -S -B "$REPO/v24/bind-v181-source-local-order-repair/project-current-source.py" --checkout "$REPO" --base-projection "$V180" --overlay-commit 493b6d21dfe06e77cfe68ab4c36b7d9b9e210d0d --directory "$V181"
    python3 -I -S -B "$REPO/v24/bind-v183-source-local-reviewed-order-commit/project-current-source.py" --checkout "$REPO" --base-projection "$V181" --overlay-commit 0474351532c8eed6c60bd91d4168f18a005533cc --directory "$V183"

这里得到原公开 V183。若要局部图影响查询和固定引用修复，推荐使用[组合521源码投影教程](README.zh-CN.md)中的独立路线：

    ADDON="$REPO/v24/bind-affected-v183-integration"
    COMBINED="$HOME/BindStudio183-combined"
    python3 -I -S -B "$ADDON/project-combined-source.py" --base-projection "$V183" --directory "$COMBINED"

另有 [只修固定引用的520源码路线](../bind-v186-cli-studio-guard-repair/README.zh-CN.md)，同样从**原始** V183 开始；它和组合521是替代路线，不是先后升级。不要将 dualguard520 作为521投影的输入。本可选23资产投影器明确只准许精确原V183（520个源码的原聚合）或者本页组合521文件聚合，未核验 dualguard520 的资产组合，因此它会拒绝该 hash。不要手工改旧 Pin、审查文件或放宽版本锁。

## 2. 给新源码投影补齐公开网页文件

当前公开目录中已准备 studio_assets_projector.py、studio-demo.json、STUDIO-ASSET-MANIFEST.json。请选择自己实际生成的新独立源码投影；以下使用推荐的组合521。若仅需要原公开 V183 的只读源码导航，可选择 SRC="$V183/source"（不拥有新增 affected 查询）。

    ADDON="$REPO/v24/bind-affected-v183-integration"
    SRC="$COMBINED/source"
    ASSET_LOCK="$HOME/BindStudio183-assets-lock.json"
    python3 -I -S -B "$ADDON/studio_assets_projector.py" --checkout "$REPO" --source "$SRC" --manifest "$ASSET_LOCK"

投影器只读现有完整本地 Git，固定公开 commit d95349541c36d0cfb510a8992dce548bcba1b0c8，核实逐项旧/新 SHA、Git blob、文件模式、长度、HTML 路由闭包及后端源库存。必须是确切原独立 V183 520 文件，或已真实核验的组合候选521文件（不同后端版本不要混用）；缺失则拒绝，没有网络下载、没有替代私有资源。它只新建该投影的 static 目录与新的外部 lock 文件，不覆盖任何已有资产。若已经装过，用另一个新 lock 文件并传 --verify-only 来核验，避免重复安装：

    python3 -I -S -B "$ADDON/studio_assets_projector.py" --checkout "$REPO" --source "$SRC" --verify-only --manifest "$HOME/BindStudio183-assets-recheck.json"

资源锁与原520/521后端源锁分开：23项、573,056B，独立 aggregate SHA256 为 65ee68451a97da0419df19cc7e306f2b6ab177eb083c0ad7336a235fa543eb0b。原后端每个文件的 SHA、mode 和聚合均保持不动；额外资产在 manifest 里逐项列出，包括公开对象路径、Git blob、SHA、大小、版本来源链。当前没有 V183 正式安装 GUI 全资产锁定证明，所以此处准确称为公开历史资产闭包的可选 addon。

## 3. 打开示例界面（只读）

随附的 studio-demo.json 是独立演示程序的图数据，两个函数 main 和 plus_one，非真实工作区、非当前 Pin。你不用手写它。使用实际 SRC 的 Studio：

    python3 -B "$SRC/bind-public-cli-release-v169-next/studio.py" --source "$ADDON/studio-demo.json" --navigation-only --port 0

终端打印一个 http://127.0.0.1:实际端口 地址；用本机浏览器打开该地址查看源码导航，停止时在终端按 Ctrl+C。此模式默认没有运行、编辑、审批或提交权限，不开放外网监听。它不生成已检查流程或执行轨迹，也不承诺独立业务正确性。

如果你是要真正使用 graph-first 的当前 source-local 项目（locator+Pin、独立流程比较等），请使用公开已有专门入口 v24/bind-v181-source-local-flow-studio/README.zh-CN.md，其网页资源和真实本机 source-local 路由独立于这里的原 Studio detached navigation。修改当前项目始终必须走实际图、明确独立规则以及当前真实 Pin，不要编辑数据文件或把 detached source 导航当作已批准工程。

## 本次实际证据和范围

- 已真实从公开 Git 组装完整23个服务端静态路由，逐项 SHA 完全等同于公开选定资产锁。以实际组合521文件后端+addon 启动本机只读测试，GET /、/app.js 和其余所有23个资源 HTTP200，组件/导航 API GET /api/session 及认证只读 POST /api/navigation HTTP200，两真实定义及 Pin 一致；run、commit E_READONLY，无token E_ORIGIN，演示源原字节没改。
- 21个 JavaScript 文件 node --check 语法通过。没有运行浏览器或执行渲染，不证明所有历史界面、复杂按钮、工作台项目编辑或完整跨系统 GUI 已可用。
- 原521后端源码聚合保持09323715f697dce7248789717c8419b815e7865ce937f5d059abb259f8370345。锁中仍明确非正式安装，不将未来commit伪装成已发布。
- 原始 V183 未装资产时实际工作台可启动、API可导航，但 / 与 /app.js 400（static 目录确实缺失），不能把该失败归咎为网络代理。这个可选补充修正的是实际对外资源加载体验，不降低任何权限或规则。
