# Bind V145：普通项目查看目标与有限引用修复

语言仍为 Bind 0.1。当前物理候选只有在实际匹配的 SCOPED-RECEIPT.json 存在时才显示本次真实验证范围；没有收据不宣称实际通过。原 V144 历史证据不算当前执行。不要覆盖旧项目、审批、核心或 Pin。

## 从普通项目开始

先在精确安装目录核对身份：

    export KIT="$PWD"
    export BIND="$KIT/bind-public-cli-release-v145-next/bind"
    python3 "$KIT/verify-scoped-kit.py"
    "$BIND" project doctor
    "$BIND" project guide --topic start

继承 [V144 新手和多文件入口](../bind-v144-docs/START-HERE-V144.zh-CN.md)，用实际当前版本的入口。程序图是唯一权威；独立业务规则来自用户判断，不能从程序输出反推审批。旧项目不迁移。

## 查看当前独立目标

持有真实的工作区和实际接受的精确 Pin 时：

    "$BIND" project goal catalog --workspace workspace.json --pin pin.json
    "$BIND" project guide --topic goal
    "$BIND" project goal --help

普通 project goal catalog / analyze / repair 是原诊断路径的明确菜单；原裸命令保留。catalog 不执行、修改、批准；analyze 的实际执行需选择原支持的明确输入与限额。没有独立已批准目标、观察不足或多解，结论保留 UNKNOWN，不用实现值猜原因。此菜单不是源码树的已安装能力，也不自动打开其他 profile 或核心。

## 有限错引用候选

只有精确当前普通 locked direct-large 单根原范围及原真实独立目标/同值错误观察成立时，明确的新 repair 请求才可能进入有限引用候选；请求需要原被拒绝隔离草案的实际 workflow/typed/branch 请求及报告等六证据引用，和同一独立已批准目标引用。原工作区、Pin、原请求内容和原审阅保持真实；不能输入答案节点或从程序反推目标，不手工伪造证据。原 GraphMove order repair 与旧 const/add/sub 等范围不变。先看真实帮助和实际导出的精确证据，单独明确审核完整请求，再选择原 route：

    "$BIND" project goal repair --workspace workspace.json --pin pin.json \
      --repair-request actual-reviewed-request.json \
      --repair-request-sha256 <实际审核过的原请求字节SHA256> --output new-evidence-directory

上面尖括号为说明占位，不能原样执行。最多16个候选、48个候选/输入对，仅实际完整目标唯一匹配才调用原独立完整 Gate；歧义或预算不足不猜。成功仅是隔离建议，若源码恢复当前接受版则可放弃错误草案，不产生新 Pin、提交或批准；原业务错值 fail-fast 不等于完整 Gate。不要重复提交或把未确认结果当新头。任何实际通过程度以本次匹配收据为准；不宣称任意引用、动态/宿主、完整目标流程、并发文件隔离或生产迁移。

原 V144 浏览器、本机、普通工具及原独立规则路线保留；本页不把过去的具体测试计作本次实测。
