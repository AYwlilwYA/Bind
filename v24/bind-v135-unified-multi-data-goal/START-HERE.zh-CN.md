# 同一个项目有多个入口，怎样检查业务？
先找到已有工作区文件 WORKSPACE 和当前版本文件 PIN。它们由正常工程操作生成，
不用手填哈希、节点编号，勿把其他项目的版本复制过来。

    bind standard-goal-diagnose catalog --workspace WORKSPACE --pin PIN

目录列出实际已批准入口、各自独立规则案例，以及每个案例预先批准的结果标签。
例如计算可用时间、累计正常时间和缺失字节区段三个入口，各自可能有 Ok 和 Error。
这不是工具猜测程序应该做什么，而且不是已运行全部案例。
若目录较长，按返回的 next_offset 下一页，例如 --offset 8 --limit 8。

    bind standard-goal-diagnose analyze --workspace WORKSPACE --pin PIN --output NEW_RESULT_DIR

工具自动选每个已批准入口、每种独立预期结果标签中的第一个原案例，
最多六个；不用手工拼接入口列表。不够的更大目录要求明确收窄案例。
也可以追加 --case EXISTING_CASE_ID 多次，选择目录内已有案例；实际根自动分组。
三项说明必须区分：
- 独立预期标签：独立业务规则已批准的结果种类（Ok/Error），不是路径。
- 实际结果及流程：实际运行源码和独立 IR，核对完整结果、真实分支访问；
  actual 报告的每例目录有 flow.svg，可据稳定入口/节点查图。
- 未来分支预测：当前此范围不支持，显示 UNKNOWN。没有独立批准的预期控制路径
  也显示 UNKNOWN，不从实际访问倒推期望。

真实工程原33案例中本次自动选6，27未重新验证。未选根 NOT_REVALIDATED，
轨迹截断但完整结果仍正确，也只能将实际流程标 UNKNOWN。
这是一条只读诊断路线，不重新定义需求、不批准候选、不自动提交或运行 native；
当前多数据入口的自动纠错尚未支持，不能因为结果正确就声明全工程正确。
