# 当前学习工具的独立一键准备候选

**状态：独立源码学习入口已在全新目录实际 setup、复验并运行新工程（复用原真实本机 Core 的路线）。** 不是本轮新编译 Core 或正式安装。 现有根目录 `learn.py` 和所有旧工程不变。本候选只有 setup / tool-info 两个命令，不替代原 V180 的 hello/sum/edit 教学子命令，不是新的语言标准或正式安装。

Bind 的程序主体是已接受的稳定对象图，不是普通文本源码文件。新建草案后，先独立规则审查，再显式接受，之后用真实 locator + 当前 Pin 查询图、预览局部节点修改、完整原 Gate 提交。不能用工具更新偷换旧程序身份或批准范围。

## 1. 准备工具

需要 Linux x86-64 或 WSL、完整公开 Git 仓库，Python 3.11+；初次构建原 Core 仍须原 V180 教程指定的 GCC/G++ 14.2 和全部原构建依赖。原 2GiB/TTY 检查与各投影 256MiB 余量检查保留。以下 `ENTRY` 设为这个独立候选脚本的实际绝对路径：

    REPO="$PWD"
    ENTRY="$REPO/v24/bind-current-learning/learn-current.py"
    LEARN="$HOME/BindCurrent-New"
    python3 -I -S -B "$ENTRY" --directory "$LEARN" setup --checkout "$REPO" --cc /usr/bin/gcc-14 --cxx /usr/bin/g++-14

也可显式复用真正已通过原 `learn.py tool-info` 的 V180 学习根（不是任意 study/source projection），不会改旧根：

    python3 -I -S -B "$ENTRY" --directory "$LEARN" setup --checkout "$REPO" --legacy-learning "$HOME/BindLearn180"

新根中自动串联真正旧学习工具、V181、原始 V183、组合521源码。新鲜原 Core 或显式已有真实本机 attestation 的构建路径仍由原 learn 执行，原 97 inputs 和二库安全检查不变。输出失败保留新目录以排查，绝不覆盖旧目录。新目录全部阶段都实际产生回执并通过核验之后才写自己的 `learning-current.json`；Git commit/tree 是外层固定公开来源，不写入原组合 projector receipt。旧 `learning.json` 不迁移。每次 tool-info 重新检查真正的旧学习工具、所有投影回执/源码和当前实际 Core。不要修改这些受保护工具文件，包括生成 Python 缓存。

    python3 -I -S -B "$ENTRY" --directory "$LEARN" tool-info

## 2. 运行第一个新程序，并从图上定位修改

下列命令在同一个终端中继续。将真实工具输出字段取出，不执行任何输出中的命令字符串，也不要用 Bash 的内建 bind。先用公共示例学习多个函数如何连接，再自己写新草案。

    INFO="$(python3 -I -S -B "$ENTRY" --directory "$LEARN" tool-info)"
    field() {
      printf '%s' "$INFO" | python3 -B -c 'import json,sys; d=json.load(sys.stdin); assert d["ok"] and not d["official_install"] and not d["authority_granted"]; print(d[sys.argv[1]])' "$1"
    }
    BIND="$(field bind_executable)"
    LIB="$(field library_dir)"
    ATT="$(field attestation)"
    ASHA="$(field attestation_sha256)"
    GUIDE="$(field graph_guide)"
    STUDIO="$(field source_local_studio)"
    DEMO="$HOME/BindCurrent-Demo"
    mkdir "$DEMO"
    cp "$REPO/v24/bind-affected-definitions-research/examples/"*.bind "$DEMO/"
    PROJECT="$DEMO/project"
    "$BIND" project source-local plan --module-manifest "$DEMO/modules.bind" --rules-text "$DEMO/rules.bind" --library-dir "$LIB" --attestation "$ATT" --attestation-sha256 "$ASHA" --review "$DEMO/review.json" --directory "$PROJECT"

这还只是草案。打开 rules.bind，它独立规定输入0得到8，输入3得到20，输入-2得到0。新练习者本人认可这些规则后，再明确接受：

    REVIEW_SHA="$(sha256sum "$DEMO/review.json" | cut -d' ' -f1)"
    "$BIND" project source-local start --module-review --review "$DEMO/review.json" --review-sha256 "$REVIEW_SHA" --accept-reviewed-rules --directory "$PROJECT"
    LOC="$PROJECT/locator.json"
    PIN="$PROJECT/pin.json"
    "$BIND" project source-local check --locator "$LOC" --local-pin "$PIN"
    printf '%s\n' 'args(a=9)' > "$DEMO/input.bind"
    "$BIND" project source-local run --locator "$LOC" --local-pin "$PIN" --args-text "$DEMO/input.bind"

实际运行得到44。此后程序属于已接受图，保持 locator 和当前 Pin；写文本草案不是再把整个程序当普通文本文件覆盖。通过 graph-guide 只查询真正的定义、节点和调用：

    guide() { python3 -I -S -B "$GUIDE" --bind "$BIND" --locator "$LOC" --pin "$PIN" "$@"; }
    guide defs
    guide affected --definition-id 'App.Local@1::leaf'

真实显示 leaf 的直接调用者 left 和 right，以及上层 main。四个真实稳定调用位置可用原 refs 交叉确认。affected 仅用于定位，完整原静态 checker + Gate 不裁剪。实际小修改按 [图编辑指南](../bind-graph-guide/README.zh-CN.md) 从当前 NodeID 生成具体 preview，独立审查后才提交。

原 bindlang 仍固定调用根 learn.py，尚未改为此入口，也未增加 affected 转发。

## 3. 打开当前图的工作台

沿用刚实际接受的 LOC / PIN，明确新建会话目录，终端保持前台运行：

    mkdir "$DEMO/studio"
    python3 -B "$STUDIO" --bind "$BIND" --locator "$LOC" --local-pin "$PIN" --session-dir "$DEMO/studio/view" --port 0

复制实际显示的本机地址到同一台电脑的浏览器，Ctrl+C 结束会话。工作台默认只有只读导航和预览，没有提交权限。专用 source-local Studio 使用仓库自己的 html/js/css 及三项固定 Python 模块，不需要往521源码树添加 detached Studio 的23个静态资源；两条路线不可混称。

更大的双库仓库练习和独立流程目标对齐参见 [原流程观察指南](../bind-v180-source-local-flow-reference/README.zh-CN.md)。用同一套 BIND、LIB、ATT、ASHA，替换为那个新接受工程的真实 LOC 和 PIN，启动 Studio 时另加 `--flow-observation-only`。此模式故意拒绝图编辑，也不会自动提交。

已接受的旧 V180 工程继续用原 `learn.py` 和原 `bindlang`/实际原 CLI。不要替换旧 locator/Pin 或变造旧 review/token；还未实测新工具对旧已接受工程的兼容范围。任何工具拒绝旧图都留给原工具处理。

## 轻量只读检查

    python3 -I -S -B "$REPO/v24/bind-current-learning/verify-light.py" --checkout "$REPO"

可额外明确传入本人真实旧学习根 `--legacy-learning` 及已由真正投影器实际创建的 `--v181-receipt`、`--v183-receipt` 和 `--combined-receipt`，仅比较实际回执与固定公开元数据，不写任何回执。通过这项检查不是新的投影或正式安装。

## 已验证与还未验证

- 复用自己真实旧学习根的实际 setup 已执行。三个原投影器真实输出518、520、521源码文件，终点8,026,913字节，aggregate `09323715f697dce7248789717c8419b815e7865ce937f5d059abb259f8370345`。全部原回执、实际 Core、97构建输入、两个公开库均核验。三原回执 SHA256 分别为 `4a0371304d841da964ab72965a1975ed1f0179bddbe7a39d87052e968427f229`、`99dcc29509fb2f3d5588af600d0225d6043ec2c18827670f1fcca53658d01040`、`91d05cd719a1f383252a46ad3227cdb684714a396e027d0e8ccf8d12d97b0a48`。不分发本机实际回执或任何 Pin。
- 全新三模块练习原3条 Gate 通过；实际输入9得到44；四个稳定调用位置与原 refs 一致。错误业务更新常数2改3被原完整 Gate 拒绝 E_VALIDATOR，没有写新 Pin。
- 全新七模块双库仓库原15条 Gate 和原完整 check 通过。原专用 Studio 实际通过本机 HTTP 读出全部三项公开静态资源、图节点导航和完整 check；未授权 POST 及 preview-only 提交审查被拒。独立流程正确顺序 MATCH、明确反向目标 CONFLICT，真实源码和独立 IR 的111个事件逐项一致。未确认的比较和 flow-only 编辑请求被拒。会话用 SIGINT 正常退出。未做实际浏览器渲染。
- 旧 V180 已接受的乘法练习由旧 CLI 再次 check/run，23×19得到437；旧 DB、Pin、locator、规则、WAL、SHM、review 等固定文件字节不变。不是新工具迁移旧工程的证明。
- 本候选尚未实际新构建 Core，尚未替换默认 root learn.py、原 lesson 命令或 bindlang。无通用语言成熟、全输入正确、原生正式安装或性能结论。
