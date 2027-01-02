# bindlang：图优先的一个命令入口

本入口是可选的原 Bind 命令转发器，不是新编译器，不直接读取程序数据库，也不获得审批或提交权限。它保留原 V180 和新组合521源码学习工具的真实路径，不自动迁移任何工程，不搜索当前目录或猜测 HEAD。

## 1. 只准备一次

从完整公共 Git 仓库的根目录执行。Linux x86-64 / 合适的 WSL2、实际 Core 与原工具构建依赖见 [当前学习工具](../bind-current-learning/README.zh-CN.md)。已有真实 V180 学习环境可以直接用，不需重建；想使用新组合源码工具时在独立新目录准备：

    REPO="$(pwd -P)"
    LEARN="$HOME/BindCurrent-New"
    ENTRY="$REPO/v24/bind-current-learning/learn-current.py"
    python3 -I -S -B "$ENTRY" --directory "$LEARN" setup --checkout "$REPO" --cc /usr/bin/gcc-14 --cxx /usr/bin/g++-14

已经有本人实际验证的 V180 学习根，则可选择下面这条代替上面一条；没有新编 Core，仍自动执行三真实源码投影：

    python3 -I -S -B "$ENTRY" --directory "$LEARN" setup --checkout "$REPO" --legacy-learning "$HOME/BindLearn180"

如果只维护旧项目，不必运行上述 setup，直接把 LEARN 设置为该项目实际原 V180 学习根。两个学习目录和工程不要合并。使用实际脚本路径，避免 Bash 的 bind 内建命令冲突：

    WRAPPER="$REPO/v24/bind-current-wrapper/bindlang"
    "$WRAPPER" --help
    DEMO="$HOME/BindWrapper-Demo"
    mkdir "$DEMO"
    "$WRAPPER" context --repo "$REPO" --learning "$LEARN" > "$DEMO/tools.json"
    "$WRAPPER" --context "$DEMO/tools.json" tool-info

context 是原 v1 的路径配置，不是授权文件。它只写明确给出的 checkout / learning 路径和可选真实 locator / 当前 Pin。每次操作都对指定学习目录检查唯一真实描述符：旧 learning.json 或新 learning-current.json；按精确来源选择已经公开的原 tool-info，验证实际执行器，不使用输出里的命令字符串。两个描述符同时存在、未知、缺失或配置不符直接拒绝，不自动切换工具。

## 2. 写草案，明确业务规则，运行

下面是新组合工具的公开三模块练习，实际可观察稳定调用关系。将项目放在新目录，不复制旧数据库或旧 Pin：

    cp "$REPO/v24/bind-affected-definitions-research/examples/"*.bind "$DEMO/"
    PROJECT="$DEMO/project"
    "$WRAPPER" --context "$DEMO/tools.json" plan --module-manifest "$DEMO/modules.bind" --rules-text "$DEMO/rules.bind" --directory "$PROJECT" --review "$DEMO/review.json"

打开 rules.bind，独立规则规定输入0得到8，输入3得到20，输入-2得到0。确认这正是你希望的行为后才明确接受：

    REVIEW_SHA="$(sha256sum "$DEMO/review.json" | cut -d' ' -f1)"
    "$WRAPPER" --context "$DEMO/tools.json" start --module-review --directory "$PROJECT" --review "$DEMO/review.json" --review-sha256 "$REVIEW_SHA" --accept-reviewed-rules
    "$WRAPPER" --locator "$PROJECT/locator.json" --pin "$PROJECT/pin.json" context --repo "$REPO" --learning "$LEARN" > "$DEMO/project.json"
    bl() { "$WRAPPER" --context "$DEMO/project.json" "$@"; }
    bl check
    printf '%s\n' 'args(a=9)' > "$DEMO/input.bind"
    bl run --args-text "$DEMO/input.bind"

实际得到44。接受之后主体是具有稳定身份的程序图，而不是上面那些可读草案文件。以后从图查询、预览、再经完整原 Gate 提交，而不是把整个文本文件覆盖。

## 3. 图上局部定位并检查潜在影响

    bl graph defs
    bl graph ports 'App.Local@1::leaf'
    bl graph affected --definition-id 'App.Local@1::leaf'
    bl graph refs 'App.Local@1::leaf'

新组合工具的 affected 实际显示 leaf → 两个直接调用者 left、right → 上层 main，并报告真实稳定调用位置。可以重复传入多个明确的 --definition-id 或 --node-id，最多16个目标。后者必须从真实节点查询得到：

    bl graph find 'App.Local@1::leaf' '{"op":"const","value":2}'
    bl graph affected --node-id ACTUAL_NODE_ID

把 ACTUAL_NODE_ID 换成上一条真正给出的 NodeID。不猜节点，不猜函数名。可用 `bl graph --max-bytes 16384 affected ...` 明确提高这一条查询的输出上限。

**旧 V180** 原工具不支持 affected，此命令会原样返回 E_SCOPE。不会让旧工程隐式改用新 CLI。旧工程应使用原 context；即使新 context 显式选了其保留的 legacy 根内的旧 locator/Pin，也会拒绝。其他位置的项目仍应由用户明确选择适配它的原工具、真实 locator 和当前 Pin；原 CLI 决定身份是否匹配，不承诺跨工具迁移。

修改时仍按 [图编辑指南](../bind-graph-guide/README.zh-CN.md) 从实际 NodeID/旧指纹构造具体请求：

    bl preview --request-file edit.json

这不是提交。独立审查候选和规则确实认可之后，才可明确 `bl commit --request-file edit.json --preview-token ACTUAL_TOKEN --next-pin pin-next.json --accept-reviewed-edit`。没有批准或旧 Pin 都不能由包装器自动补齐。成功后显式使用新 Pin；被原 Gate 拒绝时不生成新 Pin。affected 查询只用于规划，不裁剪完整业务 Gate。

## 已验证边界

本入口不增加新的语言语义，不改变根 learn.py 默认、不修改旧 bindlang 版本。新旧两类学习根均实际验证，旧原乘法练习 check/run 与原规则一致；新隔离合成工程的实际 plan/start、3条原 Gate、check/run、query、stable affected 与原 refs 一致，以及错误2→3修改的原 E_VALIDATOR 拒绝见实际验证记录。原 locator/Pin/数据库和业务审核保持原样。暂无全语言成熟、全兼容迁移、增量编译或性能结论。
