# 统一业务诊断：目录、实际预测、有限修复
在已有工程及已批准业务规则下，先看目录：
    bind standard-goal-diagnose catalog --workspace WORKSPACE --pin PIN
下一页可加 --offset 8 --limit 8。仅显示原批准案例、根、期望摘要和当前
适用性；不是执行或新批准。每页仍执行原权限及当前Pin检查。
闭合高阶现有发票类工程，从目录选已有 seed：
    bind standard-goal-diagnose analyze --workspace WORKSPACE --pin PIN --seed one --output NEW_DIR
自动选原policy中符合现有 checked 有界结构的案例，调用既有预测、
实际source/IR和原独立全结果核验。可重复 --case ID 明确收窄目录。
锁定普通收货类工程须宿主明确提供已有独立目标引用目录（既有
bind.standard-locked-catalog-classification-v1 request 文件）：
两命令皆加 --independent-goal-catalog LOCAL_FILE；自动核实际当前批准
GoalStore、完整案例和原独立期望，按当前源码发现唯一分类器交由原IR
检查，不手输NodeID、摘要或函数位置。缺明确目录UNKNOWN不执行。
实际观察路径不是独立已批准期望路径；未证明为UNKNOWN。
analyze 输出 diagnostic.json、原实际报告和实际 SVG 到新目录。
区分原Gate收据案例数、有界目录、实际运行案例、独立全结果与实际路径；
不重跑整个Gate、不声称全局覆盖、既有未知不当通过。

## 同一入口的明确修复（当前仅已验证的闭合签名捕获）
    bind standard-goal-diagnose repair --workspace WORKSPACE --pin PIN --repair-request EXISTING_LOCAL_REQUEST --output NEW_DIR
使用原签名编辑工作流产生的完整错误草案和宿主明确允许的有限标量候选，
以及已有独立批准policy/明确有限case目录（原V132 request schema）。
不要指定所谓正确答案；工具不从现有程序、命名、历史猜意图。
沿既有V132 planner与独立实际source/IR和原完整独立Gate试真候选。
只有实际有限候选唯一符合且完整原Gate实际成功才提出新草案。
目录缺失/弱证据/截断/多解UNKNOWN；错误独立批准拒绝。
真实运行未记录的捕获值与闭包对象身份仍UNKNOWN，与静态常量干预区分。
返回的草案没有提交token，采用还须正常原preview、授权、Gate/CAS。
不自动批准、提交、发布、运行native或迁移任何原授权。
