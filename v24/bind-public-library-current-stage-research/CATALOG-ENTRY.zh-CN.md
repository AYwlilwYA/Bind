# 从统一入口明确选择新纯库

原普通入口的默认目录一直是17个候选。保持原默认不变，不迁移任何已有图或锁。候选新增明确选项（固定已公开目录SHA，不接受任意清单文件）：values-21、unicode-22、text-24、radix-25。例：

    bindlang --context "$CTX" libraries --catalog radix-25 find Bind.Int.Radix
    bindlang --context "$CTX" libraries --catalog radix-25 prepare \
      --text-source "$DRAFT" --rules-text "$RULES" --output "$NEW" \
      --package App.Identifier --entry identifier --require-coordinate Bind.Int.Radix@1

库依然需要草案中明确 use 和选择具体版本，原工具验证完整依赖、独立规则和精确锁。prepare只是规划，不会批准或建Store。

本次真实根默认 find Radix为空，默认prepare明确E_INPUT（候选中缺少精确坐标），无stage。薄候选逐一实际调用固定公开原helper，17原结果逐字节同，21/22/24/25各一个实际明确匹配和原helper逐字节同；尚未从更新公开根验证候选。候选prepare完整运行需要复制原六候选220150字节，再加实际Radix、文件系统块、草案和review，超过本轮192KiB预算，因此没有执行该新prepare或创建Store。

同一当前公开根已经真实用唯一公开Radix库目录进行普通合成草案plan，从实际use自动发现唯一库，第二次以同一精确锁重新plan；12项关键字段逐项完全相等，3条独立规则真实读入，checked IR SHA dbdbace4f89fc9acb0c0cea3fb3d33ab3d523daefd1df50a58c65ba3f032d8b2，effect0、原独立transport验真。没有执行业务Gate/运行/批准。也没有改变旧默认和旧项目。

[精确合并候选复验](CATALOG-REBASE-REGRESSION.zh-CN.md)；普通双 plan 的真实原创草案和规则在 [radix-plan-example](radix-plan-example/)。

**已公开后的真实回归：** [公开根实际目录查询](PUBLISHED-CATALOG-REGRESSION.zh-CN.md)，默认17与原根逐字一致，显式25与原固定 helper 逐字一致；文件图原 head 与旧入口相同。完整新 prepare/Gate 未执行。

**真实单库普通项目：** [Radix 从草案到 Gate3 与保存图运行](RADIX-ORDINARY.zh-CN.md)，无需复制完整25项目录，独立三规则及三次 Source/checked IR 均一致。

新增明确可选 [radix-26 目录](CATALOG26.zh-CN.md)，包含原25项和 ParseRadix；[真实根候选回归](CANDIDATE-64-REGRESSION.zh-CN.md) 已完成，默认17及旧25保持原输出。

[新增明确可选 extended-27 目录](CATALOG27.zh-CN.md) 保留原26，含稳定ID分组库，实际候选根回归已通过。
