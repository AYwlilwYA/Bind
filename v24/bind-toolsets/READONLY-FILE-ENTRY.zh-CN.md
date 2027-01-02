# 同一 bindlang 入口：只读文件项目

不需要再选语言版本或迁移图。此入口仅转交给已经独立验证的 readonly v3，并要求明确 current521 学习环境和真实文件Core构建收据；没有默认文件授权，不自动选择项目或Pin。

    REPO="$(pwd -P)"
    "$REPO/bindlang" context --repo "$REPO" --learning "$LEARN" > "$CTX"
    bf() {
      "$REPO/bindlang" --context "$CTX" file --directory "$DEMO" \
        --build-receipt "$RECEIPT" --build-receipt-sha256 "$(sha256sum "$RECEIPT" | cut -d' ' -f1)" "$@"
    }

LEARN 是自己真实准备好的固定 current521 学习目录，RECEIPT 是独立源码构建的文件Core收据，DEMO 是自己明确指定的新项目目录或已有v3目录；CTX应为新的路径。按公开v3指南准备输入草案和独立规则后：

    bf plan --text-source "$DRAFT" --policy "$RULES" --review "$REVIEW"
    bf start --text-source "$DRAFT" --policy "$RULES" --review "$REVIEW" \
      --review-sha256 "$(sha256sum "$REVIEW" | cut -d' ' -f1)" --accept-reviewed-rules

已接受项目中，先查HEAD和稳定节点，不改文件投影：

    bf head
    bf nodes --pin pin.json --definition Local.FileTextFields@1::parse_file
    bf run --pin pin.json --case long-cross-chunk --input long.input --grant stdlib-readonly

根据真实当前Pin选择名字；旧Pin不能运行。输入必须是该项目 work 目录中的明确直接文件名，且字节符合已批准的独立规则。修改仍采用原 v3 preview/commit 的节点请求、真实Gate、CAS及独占新Pin；recover-pin仅从真实HEAD恢复一个新名字，不覆盖旧文件。其他原bindlang默认操作保持不变。

该薄入口候选在真实公开v3源码和既有独立r3项目上经过实际 head/nodes/run 与旧直接命令逐字节对比，结果相同；旧r2 E_STALE同样逐字节，非法Pin/输入路径被原工具拒绝，缺明确grant在参数入口拒绝。候选测试用指定实际checkout作为根位置，未替换已公开根launcher或旧dispatcher；待正式合并固定新dispatcher SHA后再从真实bindlang入口回归，不应误称现有Git已注册本子命令。

**已公开后的真实回归：** [实际根入口验证](PUBLISHED-ENTRY-REGRESSION.zh-CN.md)，真实同一 r3 项目 head/nodes/run 与原命令逐字一致，两个旧工具集及库查询仍通过。
