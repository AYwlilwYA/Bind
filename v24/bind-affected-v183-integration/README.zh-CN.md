# Bind：一次查清修改影响，再由原规则把关

写软件时，改一个函数往往影响许多调用者。Bind 的程序主体是带稳定节点、端口、函数身份的接受图，不是要改写的整个文本文件。本页提供可复现的公开源码投影，将当前图的静态反向调用查询接入原工具：一次选择一个或多个真实 NodeID/DefID，查出所有静态传递调用者、稳定调用位置、最短跳数与潜在受影响的已批准规则入口。

这是独立本机源码投影，包含两处普通 readable-run helper 固定引用修复、Studio 的 CLI 固定引用修复，以及一次性局部依赖索引。它不修改语言核心，不是正式安装或跨 revision 持久增量编译器；不获得业务授权，不跳过静态 checker、完整原 Gate 或独立流程目标。

## 1. 第一次准备工具

需要 Linux x86-64（Windows 可用 WSL2），完整 Git，Python 3.11+。首次构建本机核心要有 GCC/G++ 14.2、make、patch、zlib 开发文件、至少2GiB可用空间。按仓库根目录的 [零基础教程](../../LEARN.zh-CN.md) 手动准备依赖。下面的所有新目录请选择未用过的路径，不能覆盖旧项目或旧工具。

    git clone https://github.com/AYwlilwYA/Bind.git
    cd Bind
    REPO="$PWD"
    LEARN="$HOME/BindLearn180-Affected"
    python3 -I -S -B "$REPO/learn.py" --directory "$LEARN" setup --cc /usr/bin/gcc-14 --cxx /usr/bin/g++-14

如果 gcc/g++ 实际安装路径不同，依原入门教程明确指定。看到 setup 成功后再继续。本教程不改变默认 V180 学习入口；已有成功的 V180 学习环境可直接使用其 LEARN 路径。

得到独立 V181、原始 V183 公开源码投影：

    V180="$LEARN/tool"
    V181="$HOME/BindAffected181"
    V183="$HOME/BindAffected183-original"
    python3 -I -S -B "$REPO/v24/bind-v181-source-local-order-repair/project-current-source.py" --checkout "$REPO" --base-projection "$V180" --overlay-commit 493b6d21dfe06e77cfe68ab4c36b7d9b9e210d0d --directory "$V181"
    python3 -I -S -B "$REPO/v24/bind-v183-source-local-reviewed-order-commit/project-current-source.py" --checkout "$REPO" --base-projection "$V181" --overlay-commit 0474351532c8eed6c60bd91d4168f18a005533cc --directory "$V183"

本页的组合投影器实际从原精确 V183 输入生成新的521源码文件，两个公开库另行核验。无需再次编译原 Core，也不复制 Core、attestation、旧数据库、Pin、旧审查文件或私有正式工具包。

    ADDON="$REPO/v24/bind-affected-v183-integration"
    COMBINED="$HOME/BindAffected183-combined"
    python3 -I -S -B "$ADDON/project-combined-source.py" --base-projection "$V183" --directory "$COMBINED"
    BIND="$COMBINED/source/bind-public-cli-release-v169-next/bind"
    LIBRARY_DIR="$COMBINED/work/libraries"

成功应看到 source_files=521、source_bytes=8026913、source_aggregate_sha256=09323715f697dce7248789717c8419b815e7865ce937f5d059abb259f8370345。输出的 source-learning-v183-combined.json 是真实源码投影回执，不是正式安装证明。

**两个替代的独立 source-only 路径：** [只修 readable-run/Studio 固定引用](../bind-v186-cli-studio-guard-repair/README.zh-CN.md) 的 520 文件版和本页组合521文件版，都以**原始**精确520文件 V183 为基底。若仅需固定引用修复可选前者；若需要局部依赖查询，直接选本页。不要把已经修复的520文件版当成本页521的输入，两者是替代路线而非串行升级。已接受程序的真实 Pin 和规则保持不变；未提交的旧 review/token 必须在新工具中重新生成、独立审查，不能调整哈希以强行使用旧批准。

## 2. 建一个新练习项目

从实际学习环境取得本机构建的 attestation 及 SHA，不伪造。下面只写在新的练习目录：

    DEMO="$HOME/BindAffectedDemo"
    mkdir "$DEMO"
    python3 -I -S -B "$REPO/learn.py" --directory "$LEARN" tool-info > "$DEMO/tool-info.json"
    ATT="$(python3 -B -c 'import json,sys;print(json.load(open(sys.argv[1]))["attestation"])' "$DEMO/tool-info.json")"
    ATT_SHA="$(python3 -B -c 'import json,sys;print(json.load(open(sys.argv[1]))["attestation_sha256"])' "$DEMO/tool-info.json")"
    EXAMPLE="$REPO/v24/bind-affected-definitions-research/examples"
    cp "$EXAMPLE/app.bind" "$EXAMPLE/business.bind" "$EXAMPLE/common.bind" "$EXAMPLE/modules.bind" "$EXAMPLE/rules.bind" "$DEMO/"
    PROJECT="$DEMO/project"
    "$BIND" project source-local plan --module-manifest "$DEMO/modules.bind" --rules-text "$DEMO/rules.bind" --library-dir "$LIBRARY_DIR" --attestation "$ATT" --attestation-sha256 "$ATT_SHA" --review "$DEMO/review.json" --directory "$PROJECT"

打开 rules.bind，查看独立规则：输入0得到8，3得到20，-2得到0。plan 仅生成草案。本人确实同意这些练习规则后，使用真实 review SHA 明确接受：

    REVIEW_SHA="$(sha256sum "$DEMO/review.json" | cut -d' ' -f1)"
    "$BIND" project source-local start --module-review --review "$DEMO/review.json" --review-sha256 "$REVIEW_SHA" --accept-reviewed-rules --directory "$PROJECT"

成功后真实 locator 和当前 Pin 位于 PROJECT/locator.json 与 PROJECT/pin.json。这才是接受的程序图；text 草案不再是编辑权威。如果已有适合此 source-local 模式的真实正常项目，不要重建或复制数据库，显式传实际当前 locator/Pin。

## 3. 一次查清潜在影响

    LOC="$PROJECT/locator.json"
    PIN="$PROJECT/pin.json"
    guide() { python3 -I -S -B "$REPO/v24/bind-graph-guide/graph-guide.py" --bind "$BIND" --locator "$LOC" --pin "$PIN" "$@"; }
    guide defs
    guide affected --definition-id 'App.Local@1::leaf'

真实预期：leaf 的两个直接调用者 left、right，二者的调用者 main。使用实际返回的 stable NodeID/DefID，可多选最多16项：

    guide affected --definition-id 'App.Local@1::leaf' --definition-id 'App.Local@1::unrelated'

如要查节点而非整函数，先用原 guide find/node 查真实 NodeID，再使用 affected --node-id；不要写死其他项目 ID。也可直接使用原 query，示例请求：

    {"relation":"standard-affected-definitions","targets":[{"definition_id":"App.Local@1::leaf"}],"max_bytes":8192}

保存到新 request.json 后通过同一 BIND project source-local query --locator LOC --local-pin PIN --request-file 请求文件 查询。此路由确认真实当前 Pin、稳定图及原只读数据库；旧 V180 默认工具缺少该 relation，原错误原样返回，不自动切换工具。

静态反向可达不是实际执行结果；潜在 Gate 列表只是规划。gate_cases_to_skip 始终空。未知动态调用、闭包、宿主、不可支持类型依赖拒绝；锁库只看不修改；超预算整个失败，不把半张图冒充完整闭包。添加或删除边会改变图，旧闭包更不能排除新候选的测试。

下一步仍用原 [图编辑快捷引导](../bind-graph-guide/README.zh-CN.md) 查当前节点、生成小型具体 preview 请求；原全量 checker、独立审核、完整 Gate 和事务 CAS 不变。实际被拒的修改不得改规则绕过。

可以直接检查、运行已接受的小程序（不自动修改）：

    "$BIND" project source-local check --locator "$LOC" --local-pin "$PIN"
    printf '%s\n' 'args(a=9)' > "$DEMO/input.bind"
    "$BIND" project source-local run --locator "$LOC" --local-pin "$PIN" --args-text "$DEMO/input.bind"

示例输入9得到44。源图影响查询不能替代独立 [checked IR 函数边界](../bind-v186-static-function-boundary/README.zh-CN.md)（前向允许调用、效果和出口）或原 [V183 独立因果流程比较](../bind-v183-source-local-reviewed-order-commit/README.zh-CN.md)。

## 4. 可选网页资源

源码型投影不复制 static 资产，不能直接声称完整 GUI。另有 [补全公开网页资源的零基础教程](STUDIO-ASSETS.zh-CN.md)，23项公开 Git 历史资产及独立锁，原521源码不变。它开启原 Studio detached source 只读导航，不是当前 source-local 事务式工作台。已有真实正常工程，请按仓库专用 [source-local 图与流程工作台](../bind-v181-source-local-flow-studio/README.zh-CN.md) 操作。

## 真实结果与边界

- 原 V183 精确520文件输入已用本页通用 projector 在另一个新的独立目录重放；521源文件逐字节与实际测试候选完全相同，两公开库另复制，不含 Core、attestation、Store 或 Pin。原97个 builder 输入不变。六源 manifest SHA256 为 706d038a28979e8007024df201ffd3924222e02ea23c8426951f5599c73f20d7，其中列出前驱/后继 SHA、Git blob、字节数与模式，原 projector/原版本不被覆盖。
- 三模块合成图真实3条 Gate；新查询多层四个稳定调用点与原 refs 一致；多目标、不可达、NodeID、陈旧 Pin、预算和不存在目标实际验证。原完整 checker 回执一致、9→44；错误2→3静态合法但原 Gate E_VALIDATOR 拒绝，原程序/Pin/Gate/DB未变。两 ordinary helper 引用及 Studio CLI 引用已精确修正，活动源码没有悬挂的旧引用。普通 top-level readable guard 实际越过旧 hash 错误进入原 E_SCOPE 拒绝非官方作用域，未声称该正式运行路径成功。
- 原 flow 全量检查仅准许特定 schema5，小标量例实际正确拒绝。另一全新七模块双库仓库例原15 Gate 全部通过；111个真实源/独立IR事件逐项相同，独立目标 MATCH、反向独立要求 CONFLICT（原 Gate 结果仍相同）。
- 未实现跨 revision 的持久 checker 缓存，没有全语言编译器提速结论。原独立规则/流程约束没有被裁剪。没有正式安装、宿主授权、全输入证明或浏览器实际渲染声明。
