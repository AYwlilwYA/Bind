# 同一 C 研究入口的混合宽度记录反向

第七显式 route mixed-record-reverse-manifest 的真实原 manifest、checked base、detached new 与新外部输出规则不变，固定 child SHA d8c201913436e948365c0d0ce8a603964a19b5a0ef5cbe9f14980866d9a1cb05。不推断、不 fallback，manifest schema/重复键由统一入口检查，真实重建原图和原严格同宽 i32 字段 literal 编辑范围由 child 保持。

    export PYTHONDONTWRITEBYTECODE=1
    R="$(realpath hosted-research)"
    KIT="/actual/exact-kit"
    T="$(mktemp -d /tmp/bind-mixed-reverse.XXXXXX)"
    S="$R/mixed-record/src"
    python3 -B "$R/c_research_entry_v2.py" mixed-record-manifest "$KIT" "$S/project.json" Mixed.Record 1 "$T/base"
    mkdir "$T/edit"
    python3 -B "$R/mixed-record/edit_mixed_demo.py" "$T/base/standard.json" "$T/base/origin.json" "$T/edit/standard.json"
    python3 -B "$R/c_research_entry_v2.py" mixed-record-reverse-manifest "$KIT" "$S/project.json" Mixed.Record 1 "$T/base/standard.json" "$T/edit/standard.json" "$T/derived"

真实普通CLI使用公开 Mixed 原 manifest、既有实际 checked base 和 detached new 重新完整 GCC/libclang、原checker、独立IR及生成自然 C 真实再导入。全部四个 C 项目成员及研究 receipt 与上一次真实成功逐字相同；新标准 SHA cfa89152b7f6ce8f4c94752e036adad00b638d164d7b2cd1da2a3e272ee04965、新IR d8aac9751e524559f113f8de14467eeca3606eeca0369b98ce967f9f5a1e986d。真实 CLI 对同数值错误 i64 赋值拒绝，无输出目录。现有六路真实参数委托 argv 全部逐字不变；此次不重复1296运行。参见 MIXED-RECORD-REVERSE.zh-CN.md；非任意 C、非正式注册、非业务接受。
