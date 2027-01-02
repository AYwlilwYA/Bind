# 统一可选库入口：Unicode 标量 @2

现有21项原地不变，新增一个可选坐标 Bind.Unicode.Scalar@2。旧17/21目录及原工具默认候选仍然支持；旧Unicode.Scalar@1和旧锁保持不变。新版依赖默认已有的小库 Bind.Bytes.Pure@1，不再依赖超512KiB的完整Std@9。此次没有放宽资源限制或改动语言核心。

在完整公开Git仓库中：

    export PYTHONDONTWRITEBYTECODE=1
    REPO="$(pwd -P)"
    DIR="$REPO/v24/bind-public-library-current-stage-research"
    python3 -I -S -B "$DIR/public-libraries-current.py" --repo "$REPO" --manifest "$DIR/catalog-extended-unicode.json" --manifest-sha256 ba9d0d17df3b0f26a56432b772d031e7de74ad6025ce27e3d73b68da77006780 find Bind.Unicode.Scalar

返回明确的版本@2及其5个导出；如需准备新工程，在原同一个 prepare 子命令明确传入 --require-coordinate Bind.Unicode.Scalar@2，并在草案通过 use 选择该版本，按独立规则规划所得实际精确锁审核。Bytes.Pure@1仍是原默认候选，依赖由原规划器解析，不是假设自动接受项目。

原校验器实际读取固定Git commit 061433a617a9234556bf0524ef565c2cf94b2270、tree 9a4641bdf72e141afae6455405918d0e7e1aec46：22项总867898字节。真实find验证@2及Bytes.Pure@1；旧/新工具查询旧21、旧17时输出逐字节完全一致。真实原521 CLI使用已公开@2原源码、公开锁及逐字节相等的Bytes.Pure依赖，实际执行两组有效/无效UTF-8 decode完全符合独立参考，原checked IR transport验证为真、effect0。此前新旧实现17项各跑共34次另有实测。

本22候选入口尚未新建Store，也未补跑其整个双plan：原prepare至少要重新复制220150字节默认候选和所选库，当前实测阶段未执行这一较大复制。真实已通过的旧21双plan仍有效；不能把新22 find/直接包执行冒称为已通过新22双plan、正式注册或安装。

详细Unicode使用见 v24/bind-unicode-scalar-pure-v2/README.zh-CN.md。
