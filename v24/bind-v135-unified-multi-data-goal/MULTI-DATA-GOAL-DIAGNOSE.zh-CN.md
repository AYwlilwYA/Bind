# 同一业务诊断入口：已有多数据出口项目
已有普通具体数据多入口工程可直接使用此前统一命令：
    bind standard-goal-diagnose catalog --workspace WORKSPACE --pin PIN
按实际原接受检查的根目录列出每根原独立规则、原批准案例和期望结果类型标签。
分页仍按 next_offset。无需人工填NodeID、根名/哈希或重写目标。
    bind standard-goal-diagnose analyze --workspace WORKSPACE --pin PIN --output NEW_DIR
自动按原独立policy顺序，每个实际已批准根、每种显式原期望Result标签选第一个
案例（最大3根6案例、单根4案例），如目录更大提示显式选择。可重复 --case ID
选择原批准案例，工具自动分组到其实际根，不执行错误ID或未知根。
真实source/IR运行产生实际控制流/branch访问和完整独立类型结果对照，
每例实际SVG在实际报告对应目录。原33有效案例中6实际运行、另27未重验，
不冒称整个Gate本轮运行，也不将原期望Ok/Error分类当未来branch可达预测。
当前未有独立批准的具体控制时序目标，不从实施生成；future_branch_prediction UNKNOWN。
未选根NOT_REVALIDATED、截断flow UNKNOWN（完整结果可仍MATCH）。
无自动纠错（需原明确候选及支持范围）、native、额外权限、批准或提交。
