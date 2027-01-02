# 普通文件图候选：精确四小库，只读输入

此前普通 file project 固定四包（包括完整Std9），明确拒绝两个新纯文本库。此处提供独立、并存的本地只读项目入口，不改变原 file provider 的默认包、原授权、原语言核心、原正式安装、旧Store或Pin。它不是默认 bindlang 注册命令，也不是通用文件包注册器。

新 profile 为 bind-0.1-local-readonly-pure-file-project-v1。明确只允许固定公开四个包：Bind.IO.InputCursor@1（原精确已有的输入载体）、Bind.Bytes.Pure@1、Bind.Text.Partition@1、Bind.Text.Delimiter@1。真实 grant 命令名是 stdlib-readonly；不允许输出端点或宿主泛化。源文件与独立案例分别提供，完整锁从固定公开Git读取。底层复用原文本解析器、已注册原标准file source formation、实际PortID inverse、原FileEngine.prepare、原Project和CAS、原合法只读文件 provider；独立双Source/checkedIR Gate 由已实际源码构建的文件Core执行，不冒充正式native安装。

## 1. 准备真实工具与独立新目录

先按公开文件core说明完成已有文件Core源码构建，按公开学习工具说明准备实际 current 521。需要真实已准备的 BIND 学习身份、真实本地文件Core构建回执（BUILD/local-file-build.json），不要猜路径。

    export PYTHONDONTWRITEBYTECODE=1
    REPO="$(pwd -P)"
    T="$REPO/v24/bind-file-readonly-pure-project"
    CTX="$HOME/BindReadonly-context-New.json"
    DEMO="$HOME/BindReadonly-Project-New"
    (set -C; "$REPO/bindlang" context --repo "$REPO" --learning "$LEARN" > "$CTX")
    RECEIPT="$BUILD/local-file-build.json"
    pf() {
      python3 -B "$T/project-file-readonly.py" --repo "$REPO" --context "$CTX"         --build-receipt "$RECEIPT" --build-receipt-sha256 "$(sha256sum "$RECEIPT" | cut -d' ' -f1)"         --directory "$DEMO" "$@"
    }

DEMO和下面 REVIEW 必须事先不存在。计划真实读取精确源和独立规则并执行原静态检查，但尚未建立Store或许可现场。

    REVIEW="$HOME/BindReadonly-Review-New.json"
    pf plan --text-source "$T/file-text-fields.bind" --policy "$T/rules.json" --review "$REVIEW"

原合成文件规则：Unicode输入 "名称=中,🙂," 应保留字段尾空值；无等号应返回 MissingEquals；非法UTF8应返回 Encoding。原实际plan的effect64与checked IR固定、明确3条预期；没有授予真实文件输入权限。

## 2. 明确接受自己的规则，再读自己的文件

读完自己的独立规则和实际review，确实接受时通过精确当前review摘要创建新Store：

    pf start --text-source "$T/file-text-fields.bind" --policy "$T/rules.json"       --review "$REVIEW" --review-sha256 "$(sha256sum "$REVIEW" | cut -d' ' -f1)" --accept-reviewed-rules

真实实现重新推导并逐字节验证同一review，在原独立Gate通过后独占发布新工程。新r1内已有真实SQLite图和自己的Pin。只把自造有限输入写进 work，明确允许只读后再运行：

    printf '名称=中,🙂,' > "$DEMO/work/unicode.input"
    pf run --pin pin.json --case unicode --input unicode.input --grant stdlib-readonly

实际结果 Ok({key:"名称",values:["中","🙂",""]})；现场调用再次执行全部已批准独立Gate，并各运行原Source和独立checkedIR；没有输出能力。缺少grant真实 E_SCOPE；文件字节与所选独立案例不同真实 E_POLICY。仅提供完全匹配自己批准的有限输入；不提供任意文件路径，不宣称适用于任意生产文件。

## 3. 已接受图上的小修改

草案不再是程序主体，按真实当前Pin查稳定节点：

    pf nodes --pin pin.json --definition Local.FileTextFields@1::parse_file

在自己合成示例实际定位唯一 "=" 常量，以同一旧指纹和新同型 ":" 形成 standard_replace_leaf_v1 请求后，原preview接受静态检查并明确 runtime_cases=not_run_in_preview。对这条已知破坏独立规则的合成负控制，原Project.commit真实 E_VALIDATOR，无新Pin，数据库/原Pin/locator/policy/lock字节完全保持。只有已获允许的自造示例才做这种负控制。这次未实测正向commit发布，不宣称所有编辑路径或跨文件事务已覆盖。

现有入口实际核验：新只读项目真实plan、start Gate3（Source与独立IR）、新现场重新Gate3及实际Source/独立IR两次读取、自造错输入和无grant拒绝、原稳定节点预览及Gate拒绝。该固定四小包入口验证了新并存权限/锁边界，不会使旧普通file wrapper自动兼容所有纯包。资源限1024字节独立输入、有限规则；不提供写文件、任意网络、动态宿主、无边界IO或自动批准业务。

**版本说明：** v1 只作为已验证的只读开发与负提交对照，不能用于实际正向提交。其后发现的结构编辑与 Pin 竞争边界见 [POSITIVE-BOUNDARY](POSITIVE-BOUNDARY.zh-CN.md)。新独立合成项目的真实正向小提交请使用 [v2 候选](../bind-file-readonly-pin-v2/README.zh-CN.md)，不迁移旧 v1 工程。
